# -*- coding: utf-8 -*-
"""打包脚本：归档上一版 EXE 后调用 PyInstaller 构建新版本。

用法:
    uv run --extra build python build.py   # 推荐（自动装 PyInstaller）
    python build.py                        # 需自行安装 PyInstaller
    python build.py --no-archive           # 只打包，不归档上一版
    python build.py --spec                 # 使用本地 .spec（默认忽略）

打包产物:
    dist/ITGeekerCryptoWidget.exe            ← 最新构建
    dist/ITGeekerCryptoWidget_v{版本号}.exe  ← 上一版归档（自动重命名保留）
"""

import argparse
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from core.version import __version__ as APP_VERSION

ROOT = Path(__file__).resolve().parent
DIST_DIR = ROOT / "dist"
APP_NAME = "ITGeekerCryptoWidget"
EXE_NAME = APP_NAME + ".exe"
SPEC_FILE = ROOT / "ITGeekerCryptoWidget.spec"
VERSION_FILE = ROOT / "version_info.txt"
APP_ICON = ROOT / "assets" / "app_icon.ico"
APP_ICON_PNG = ROOT / "assets" / "app_icon.png"
VERSION_MARKER = DIST_DIR / ".last_build_version"


def parse_version() -> str:
    """从 version_info.txt 解析版本号（如 1.4.0.0），失败返回空串。"""
    try:
        text = VERSION_FILE.read_text(encoding="utf-8")
    except OSError:
        return ""
    m = re.search(r"FileVersion',\s*u'([\d.]+)'", text)
    if m:
        return m.group(1)
    m = re.search(
        r"filevers=\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", text
    )
    if m:
        return ".".join(m.groups())
    return ""


def _read_exe_version(exe: Path) -> str:
    """读取 Windows EXE 文件属性中的真实版本号；非 Windows 或失败返回空串。"""
    if os.name != "nt" or not exe.exists():
        return ""
    try:
        import ctypes
        from ctypes import wintypes

        path = str(exe)
        size = ctypes.windll.version.GetFileVersionInfoSizeW(path, None)
        if not size:
            return ""
        buffer = ctypes.create_string_buffer(size)
        if not ctypes.windll.version.GetFileVersionInfoW(path, 0, size, buffer):
            return ""
        pointer = ctypes.c_void_p()
        length = wintypes.UINT()
        if not ctypes.windll.version.VerQueryValueW(
            buffer, "\\", ctypes.byref(pointer), ctypes.byref(length)
        ):
            return ""
        if not pointer.value:
            return ""

        class VS_FIXEDFILEINFO(ctypes.Structure):
            _fields_ = [
                ("dwSignature", wintypes.DWORD),
                ("dwStrucVersion", wintypes.DWORD),
                ("dwFileVersionMS", wintypes.DWORD),
                ("dwFileVersionLS", wintypes.DWORD),
                ("dwProductVersionMS", wintypes.DWORD),
                ("dwProductVersionLS", wintypes.DWORD),
                ("dwFileFlagsMask", wintypes.DWORD),
                ("dwFileFlags", wintypes.DWORD),
                ("dwFileOS", wintypes.DWORD),
                ("dwFileType", wintypes.DWORD),
                ("dwFileSubtype", wintypes.DWORD),
                ("dwFileDateMS", wintypes.DWORD),
                ("dwFileDateLS", wintypes.DWORD),
            ]

        info = ctypes.cast(pointer, ctypes.POINTER(VS_FIXEDFILEINFO)).contents
        ms, ls = info.dwFileVersionMS, info.dwFileVersionLS
        return f"{ms >> 16}.{ms & 0xFFFF}.{ls >> 16}.{ls & 0xFFFF}"
    except Exception:
        return ""


def archive_previous_exe():
    """把 dist 中上一版 EXE 重命名为「原文件名_v版本号.exe」保留。

    归档版本号优先读取上一版 EXE 自身的文件版本，失败时依次回退到
    dist/.last_build_version 与 version_info.txt；同版本重复打包时追加
    时间戳，避免覆盖已归档文件。返回归档文件名，无旧 EXE 时返回 None。
    """
    old_exe = DIST_DIR / EXE_NAME
    if not old_exe.exists():
        return None

    version = _read_exe_version(old_exe)
    if not version and VERSION_MARKER.exists():
        version = VERSION_MARKER.read_text(encoding="utf-8").strip()
    if not version:
        version = parse_version()
    if not version:
        version = "unknown"

    target = DIST_DIR / f"{APP_NAME}_v{version}.exe"
    if target.exists():
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        target = DIST_DIR / f"{APP_NAME}_v{version}_{stamp}.exe"
    old_exe.rename(target)
    return target.name


def resolve_icon() -> Path | None:
    """返回 PyInstaller 可用图标：优先 ICO，其次 PNG（需 Pillow 自动转换）。"""
    if APP_ICON.exists():
        return APP_ICON
    if APP_ICON_PNG.exists():
        print("[!] 未找到 app_icon.ico，回退到 PNG（需要 Pillow 才能自动转换）")
        return APP_ICON_PNG
    return None


def record_build_version(version: str) -> None:
    """记录本次构建版本，供下次归档命名使用。"""
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    VERSION_MARKER.write_text(version or "unknown", encoding="utf-8")


def check_version_consistency() -> bool:
    """校验 core/version.py 与 version_info.txt 的版本号一致。"""
    info_version = parse_version()
    if not info_version:
        print("[!] 未能从 version_info.txt 读取版本号，EXE 将缺少文件版本信息")
        return True
    if info_version != APP_VERSION:
        print(
            f"[错误] 版本号不一致: core/version.py={APP_VERSION}, "
            f"version_info.txt={info_version}"
        )
        print("       请先同步版本号再打包。")
        return False
    return True


def build_exe(use_spec: bool = False) -> int:
    """调用 PyInstaller 打包；--spec 时使用本地 .spec，否则用等效参数。"""
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("[错误] 未安装 PyInstaller，请使用: uv run --extra build python build.py")
        return 1

    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm"]
    if use_spec and SPEC_FILE.exists():
        cmd.append(str(SPEC_FILE))
        print(f"[i] 使用 spec 配置: {SPEC_FILE.name}")
    else:
        if use_spec:
            print(f"[!] 未找到 {SPEC_FILE.name}，改用等效命令行参数打包")
        else:
            if SPEC_FILE.exists():
                print(f"[i] 检测到本地 {SPEC_FILE.name}，默认忽略；如需使用请加 --spec")
            print("[i] 使用等效命令行参数打包")
        cmd += [
            "--onefile",
            "--windowed",
            "--clean",
            "--name", APP_NAME,
            "--add-data", f"{ROOT / 'assets'}{os.pathsep}assets",
            "--hidden-import", "PySide6",
            "--hidden-import", "requests",
        ]
        icon = resolve_icon()
        if icon:
            cmd += ["--icon", str(icon)]
        if VERSION_FILE.exists():
            cmd += ["--version-file", str(VERSION_FILE)]
        cmd.append(str(ROOT / "main.py"))
    return subprocess.call(cmd, cwd=str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="打包 ITGeeker Crypto Widget EXE（自动归档上一版）"
    )
    parser.add_argument(
        "--no-archive", action="store_true", help="跳过归档上一版 EXE"
    )
    parser.add_argument(
        "--spec",
        action="store_true",
        help="使用本地 ITGeekerCryptoWidget.spec（默认忽略，避免旧配置覆盖）",
    )
    args = parser.parse_args()

    version = parse_version()
    print(f"[i] 当前版本: {version or '(未知)'}")

    if not check_version_consistency():
        return 1

    if not args.no_archive:
        archived = archive_previous_exe()
        if archived:
            print(f"[✓] 上一版已归档: dist/{archived}")
        else:
            print("[i] dist/ 中没有上一版 EXE，跳过归档")
    else:
        print("[i] --no-archive: 跳过归档")

    code = build_exe(args.spec)
    if code != 0:
        print(f"[错误] PyInstaller 打包失败 (exit={code})")
        return code

    record_build_version(version)
    print(f"[✓] 打包完成: dist/{EXE_NAME}（版本 {version or '未知'}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())