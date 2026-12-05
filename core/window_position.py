"""
多显示器硬件标识识别、工作区归一化相对坐标换算、原生 Win32 窗口定位与系统消息解析。
用于解决显示器休眠唤醒、热插拔或重启后窗口漂移到相邻屏幕的问题。
"""

from dataclasses import dataclass
import ctypes
from ctypes import wintypes
import re
import sys
from typing import Optional

from PySide6.QtGui import QGuiApplication

# Win32 消息与常量
WM_SETTINGCHANGE = 0x001A
WM_DISPLAYCHANGE = 0x007E
WM_POWERBROADCAST = 0x0218
WM_DPICHANGED = 0x02E0

SPI_SETWORKAREA = 0x002F

PBT_APMSUSPEND = 0x0004
PBT_APMRESUMESUSPEND = 0x0007
PBT_APMRESUMEAUTOMATIC = 0x0012

EDD_GET_DEVICE_INTERFACE_NAME = 0x00000001
DISPLAY_DEVICE_ACTIVE = 0x00000001
MONITOR_DEFAULTTONEAREST = 0x00000002
MONITORINFOF_PRIMARY = 0x00000001

SWP_NOSIZE = 0x0001
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010


@dataclass(frozen=True)
class MonitorInfo:
    """单个显示器的硬件标识与物理像素工作区信息。"""

    monitor_id: str
    hardware_key: str
    device_name: str
    work_left: int
    work_top: int
    work_width: int
    work_height: int
    is_primary: bool = False


@dataclass(frozen=True)
class RestoreOutcome:
    """窗口位置恢复执行结果。"""

    applied: bool
    matched_target: bool
    needs_initial_capture: bool = False
    target_x: Optional[int] = None
    target_y: Optional[int] = None


def extract_hardware_key(device_id: str) -> str:
    """从 Win32 DeviceID 中提取稳定的显示器 EDID 硬件前缀（用于接口微调时降级匹配）。"""
    if not device_id:
        return ""
    text = device_id.strip().upper()
    # 例如 \\?\DISPLAY#DELA1B2#5&12345...#{guid} -> DELA1B2
    m = re.search(r"DISPLAY#([^#\\]+)#", text)
    if m:
        return m.group(1)
    # 例如 MONITOR\DELA1B2\{...}\0001 -> DELA1B2
    m = re.search(r"MONITOR\\([^\\]+)\\", text)
    if m:
        return m.group(1)
    return text


def compute_relative_position(
    win_x: int, win_y: int, monitor: MonitorInfo
) -> tuple[float, float]:
    """计算窗口左上角相对于显示器 WorkArea 的归一化比例坐标。"""
    w = max(1, int(monitor.work_width))
    h = max(1, int(monitor.work_height))
    rel_x = (int(win_x) - int(monitor.work_left)) / float(w)
    rel_y = (int(win_y) - int(monitor.work_top)) / float(h)
    return round(rel_x, 6), round(rel_y, 6)


def resolve_absolute_position(
    rel_x: float, rel_y: float, monitor: MonitorInfo
) -> tuple[int, int]:
    """根据目标显示器当前的 WorkArea 与归一化比例还原绝对坐标。"""
    abs_x = round(int(monitor.work_left) + float(rel_x) * max(1, int(monitor.work_width)))
    abs_y = round(int(monitor.work_top) + float(rel_y) * max(1, int(monitor.work_height)))
    return int(abs_x), int(abs_y)


def find_target_monitor(
    monitors: list[MonitorInfo],
    monitor_id: Optional[str],
    hardware_key: Optional[str] = None,
) -> Optional[MonitorInfo]:
    """优先按精确硬件唯一标识查找目标显示器，必要时按硬件型号前缀降级匹配。"""
    if not monitors:
        return None
    if monitor_id:
        for m in monitors:
            if m.monitor_id == monitor_id:
                return m
    if hardware_key:
        for m in monitors:
            if m.hardware_key and m.hardware_key == hardware_key:
                return m
    return None


# ---------------------------------------------------------------------------
# Win32 原生结构体与 API 绑定
# ---------------------------------------------------------------------------

if sys.platform == "win32" and hasattr(ctypes, "windll"):

    class _RECT(ctypes.Structure):
        _fields_ = [
            ("left", ctypes.c_long),
            ("top", ctypes.c_long),
            ("right", ctypes.c_long),
            ("bottom", ctypes.c_long),
        ]

    class _MONITORINFOEXW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("rcMonitor", _RECT),
            ("rcWork", _RECT),
            ("dwFlags", wintypes.DWORD),
            ("szDevice", ctypes.c_wchar * 32),
        ]

    class _DISPLAY_DEVICEW(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("DeviceName", ctypes.c_wchar * 32),
            ("DeviceString", ctypes.c_wchar * 128),
            ("StateFlags", wintypes.DWORD),
            ("DeviceID", ctypes.c_wchar * 128),
            ("DeviceKey", ctypes.c_wchar * 128),
        ]

    class _WIN32_MSG(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("message", wintypes.UINT),
            ("wParam", wintypes.WPARAM),
            ("lParam", wintypes.LPARAM),
            ("time", wintypes.DWORD),
            ("pt", wintypes.POINT),
        ]

    _MONITORENUMPROC = ctypes.WINFUNCTYPE(
        wintypes.BOOL,
        wintypes.HMONITOR,
        wintypes.HDC,
        ctypes.POINTER(_RECT),
        wintypes.LPARAM,
    )

    _user32 = ctypes.windll.user32

    _user32.EnumDisplayMonitors.argtypes = [
        wintypes.HDC,
        ctypes.POINTER(_RECT),
        _MONITORENUMPROC,
        wintypes.LPARAM,
    ]
    _user32.EnumDisplayMonitors.restype = wintypes.BOOL

    _user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(_MONITORINFOEXW)]
    _user32.GetMonitorInfoW.restype = wintypes.BOOL

    _user32.EnumDisplayDevicesW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        ctypes.POINTER(_DISPLAY_DEVICEW),
        wintypes.DWORD,
    ]
    _user32.EnumDisplayDevicesW.restype = wintypes.BOOL

    _user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    _user32.MonitorFromWindow.restype = wintypes.HMONITOR

    _user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(_RECT)]
    _user32.GetWindowRect.restype = wintypes.BOOL

    _user32.SetWindowPos.argtypes = [
        wintypes.HWND,
        wintypes.HWND,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.UINT,
    ]
    _user32.SetWindowPos.restype = wintypes.BOOL

    def _win32_device_id_for_adapter(adapter_name: str) -> str:
        """通过 EnumDisplayDevicesW 获取指定逻辑显示适配器下活动显示器的硬件 DeviceID。"""
        fallback_id = ""
        for dev_num in range(4):
            dd = _DISPLAY_DEVICEW()
            dd.cb = ctypes.sizeof(_DISPLAY_DEVICEW)
            if not _user32.EnumDisplayDevicesW(
                adapter_name, dev_num, ctypes.byref(dd), EDD_GET_DEVICE_INTERFACE_NAME
            ):
                break
            dev_id = (dd.DeviceID or "").strip()
            if dev_id:
                if dd.StateFlags & DISPLAY_DEVICE_ACTIVE:
                    return dev_id
                if not fallback_id:
                    fallback_id = dev_id
        if fallback_id:
            return fallback_id

        dd_fallback = _DISPLAY_DEVICEW()
        dd_fallback.cb = ctypes.sizeof(_DISPLAY_DEVICEW)
        if _user32.EnumDisplayDevicesW(adapter_name, 0, ctypes.byref(dd_fallback), 0):
            if dd_fallback.DeviceID and dd_fallback.DeviceID.strip():
                return dd_fallback.DeviceID.strip()
        return adapter_name

    def _build_monitor_info_from_hmonitor(hmonitor) -> Optional[MonitorInfo]:
        mi = _MONITORINFOEXW()
        mi.cbSize = ctypes.sizeof(_MONITORINFOEXW)
        if not _user32.GetMonitorInfoW(hmonitor, ctypes.byref(mi)):
            return None

        adapter_name = mi.szDevice.strip()
        device_id = _win32_device_id_for_adapter(adapter_name)
        hw_key = extract_hardware_key(device_id)
        work = mi.rcWork
        return MonitorInfo(
            monitor_id=device_id or adapter_name,
            hardware_key=hw_key,
            device_name=adapter_name,
            work_left=int(work.left),
            work_top=int(work.top),
            work_width=max(1, int(work.right - work.left)),
            work_height=max(1, int(work.bottom - work.top)),
            is_primary=bool(mi.dwFlags & MONITORINFOF_PRIMARY),
        )

    def win32_enumerate_monitors() -> list[MonitorInfo]:
        monitors: list[MonitorInfo] = []

        def _cb(hmon, hdc, lprc, lparam):
            info = _build_monitor_info_from_hmonitor(hmon)
            if info is not None:
                monitors.append(info)
            return True

        cb_ref = _MONITORENUMPROC(_cb)
        _user32.EnumDisplayMonitors(None, None, cb_ref, 0)
        return monitors

    def win32_get_window_rect(hwnd: int) -> Optional[tuple[int, int, int, int]]:
        if not hwnd:
            return None
        rect = _RECT()
        if _user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect)):
            return int(rect.left), int(rect.top), int(rect.right), int(rect.bottom)
        return None

    def win32_get_monitor_for_window(hwnd: int) -> Optional[MonitorInfo]:
        if not hwnd:
            return None
        hmon = _user32.MonitorFromWindow(wintypes.HWND(hwnd), MONITOR_DEFAULTTONEAREST)
        if not hmon:
            return None
        return _build_monitor_info_from_hmonitor(hmon)

    def win32_set_window_pos(hwnd: int, x: int, y: int) -> bool:
        """直接调用底层 Win32 SetWindowPos，绕过 UI 框架的屏幕边界自动钳制与吸附。"""
        if not hwnd:
            return False
        flags = SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE
        hwnd_obj = wintypes.HWND(hwnd)
        ok = bool(_user32.SetWindowPos(hwnd_obj, None, int(x), int(y), 0, 0, flags))
        if ok:
            # 跨 DPI 显示器移动时第一次 SetWindowPos 可能触发 WM_DPICHANGED，再校验校正一次左上角
            rect = win32_get_window_rect(hwnd)
            if rect is not None and (rect[0] != int(x) or rect[1] != int(y)):
                _user32.SetWindowPos(hwnd_obj, None, int(x), int(y), 0, 0, flags)
        return ok

    def extract_win32_message_id(event_type, message_ptr) -> Optional[tuple[int, int]]:
        """从 Qt nativeEvent 参数安全解析 Win32 MSG 的 (message, wParam)。"""
        try:
            etype = bytes(event_type)
        except Exception:
            etype = b""
        if b"windows" not in etype.lower():
            return None
        try:
            addr = int(message_ptr)
            if not addr:
                return None
            msg = ctypes.cast(addr, ctypes.POINTER(_WIN32_MSG)).contents
            return int(msg.message), int(msg.wParam)
        except Exception:
            return None

else:

    def win32_enumerate_monitors() -> list[MonitorInfo]:
        return []

    def win32_get_window_rect(hwnd: int) -> Optional[tuple[int, int, int, int]]:
        return None

    def win32_get_monitor_for_window(hwnd: int) -> Optional[MonitorInfo]:
        return None

    def win32_set_window_pos(hwnd: int, x: int, y: int) -> bool:
        return False

    def extract_win32_message_id(event_type, message_ptr) -> Optional[tuple[int, int]]:
        return None


# ---------------------------------------------------------------------------
# 跨平台 Qt Screen 兜底（用于 Linux/非 Windows 环境及测试）
# ---------------------------------------------------------------------------


def _screen_to_monitor_info(screen, primary_screen) -> MonitorInfo:
    manufacturer = (screen.manufacturer() or "").strip()
    model = (screen.model() or "").strip()
    serial = (screen.serialNumber() or "").strip()
    name = (screen.name() or "").strip()

    hw_parts = [p for p in (manufacturer, model, serial) if p]
    hw_key = "|".join(hw_parts) if hw_parts else name
    monitor_id = f"{hw_key}:{name}" if hw_key and name and hw_key != name else (hw_key or name)

    avail = screen.availableGeometry()
    return MonitorInfo(
        monitor_id=monitor_id or "default-screen",
        hardware_key=hw_key or name,
        device_name=name or "screen",
        work_left=int(avail.x()),
        work_top=int(avail.y()),
        work_width=max(1, int(avail.width())),
        work_height=max(1, int(avail.height())),
        is_primary=(screen == primary_screen),
    )


def qt_enumerate_monitors() -> list[MonitorInfo]:
    screens = QGuiApplication.screens()
    primary = QGuiApplication.primaryScreen()
    return [_screen_to_monitor_info(s, primary) for s in screens]


def qt_get_monitor_for_widget(widget) -> Optional[MonitorInfo]:
    screen = widget.screen() if hasattr(widget, "screen") else None
    if screen is None:
        screen = QGuiApplication.screenAt(widget.frameGeometry().topLeft())
    if screen is None:
        screen = QGuiApplication.primaryScreen()
    if screen is None:
        return None
    return _screen_to_monitor_info(screen, QGuiApplication.primaryScreen())


class WindowPositionManager:
    """统一管理窗口的跨屏硬件识别、相对坐标保存与原生无吸附恢复。"""

    @staticmethod
    def _is_win32_active() -> bool:
        return sys.platform == "win32" and hasattr(ctypes, "windll")

    def enumerate_monitors(self) -> list[MonitorInfo]:
        if self._is_win32_active():
            monitors = win32_enumerate_monitors()
            if monitors:
                return monitors
        return qt_enumerate_monitors()

    def get_current_window_pos_and_monitor(
        self, widget
    ) -> tuple[int, int, Optional[MonitorInfo]]:
        if self._is_win32_active():
            hwnd = int(widget.winId())
            rect = win32_get_window_rect(hwnd)
            monitor = win32_get_monitor_for_window(hwnd)
            if rect is not None and monitor is not None:
                return rect[0], rect[1], monitor

        return int(widget.x()), int(widget.y()), qt_get_monitor_for_widget(widget)

    def move_window_native(self, widget, target_x: int, target_y: int) -> None:
        if self._is_win32_active():
            hwnd = int(widget.winId())
            if win32_set_window_pos(hwnd, target_x, target_y):
                return
        widget.move(int(target_x), int(target_y))

    def capture_position(self, widget) -> dict:
        """读取当前窗口物理坐标及所属显示器 WorkArea，生成可持久化的配置字典。"""
        win_x, win_y, monitor = self.get_current_window_pos_and_monitor(widget)
        payload = {
            "window_x": int(win_x),
            "window_y": int(win_y),
        }
        if monitor is not None:
            rel_x, rel_y = compute_relative_position(win_x, win_y, monitor)
            payload.update(
                {
                    "window_monitor_id": monitor.monitor_id,
                    "window_monitor_name": monitor.hardware_key or monitor.device_name,
                    "window_rel_x": rel_x,
                    "window_rel_y": rel_y,
                }
            )
        return payload

    def is_on_saved_monitor(self, widget, config_mgr) -> bool:
        """判断当前窗口是否仍位于已保存的目标显示器上（防止休眠/断屏漂移时误覆盖配置）。"""
        saved_id = config_mgr.get("window_monitor_id")
        if not saved_id:
            return True
        _, _, current_mon = self.get_current_window_pos_and_monitor(widget)
        if current_mon is None:
            return False
        if current_mon.monitor_id == saved_id:
            return True
        saved_hw = config_mgr.get("window_monitor_name")
        if saved_hw and current_mon.hardware_key == saved_hw:
            return True
        return False

    def restore_position(self, widget, config_mgr) -> RestoreOutcome:
        """根据硬件标识与相对比例坐标恢复窗口位置；目标屏暂未就绪时不覆盖配置。"""
        saved_id = config_mgr.get("window_monitor_id")
        saved_hw = config_mgr.get("window_monitor_name")
        rel_x = config_mgr.get("window_rel_x")
        rel_y = config_mgr.get("window_rel_y")

        has_relative = (
            bool(saved_id)
            and isinstance(rel_x, (int, float))
            and isinstance(rel_y, (int, float))
        )

        if has_relative:
            monitors = self.enumerate_monitors()
            target_mon = find_target_monitor(monitors, saved_id, saved_hw)
            if target_mon is None:
                # 目标显示器可能尚在休眠唤醒/重连中，不移动也不覆写配置
                return RestoreOutcome(applied=False, matched_target=False)

            target_x, target_y = resolve_absolute_position(
                float(rel_x), float(rel_y), target_mon
            )
            self.move_window_native(widget, target_x, target_y)
            return RestoreOutcome(
                applied=True,
                matched_target=True,
                target_x=target_x,
                target_y=target_y,
            )

        # 兼容旧版配置或首次启动：使用 window_x / window_y 定位并标记需要补全相对坐标
        raw_x = config_mgr.get("window_x")
        raw_y = config_mgr.get("window_y")
        fallback_x = 100 if raw_x is None else int(raw_x)
        fallback_y = 100 if raw_y is None else int(raw_y)
        self.move_window_native(widget, fallback_x, fallback_y)
        return RestoreOutcome(
            applied=True,
            matched_target=False,
            needs_initial_capture=True,
            target_x=fallback_x,
            target_y=fallback_y,
        )
