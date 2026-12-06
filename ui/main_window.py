import math
import os
from PySide6.QtWidgets import (
    QWidget,
    QGridLayout,
    QMenu,
    QSystemTrayIcon,
    QApplication,
    QStyle,
    QMessageBox,
)
from PySide6.QtCore import Qt, QPoint, QRect, QEvent, QTimer
from PySide6.QtGui import QIcon, QPainter, QColor, QPen, QGuiApplication

from core.config import resolve_bg_opacity, resolve_font_size
from core.version import __version__
from core.window_position import (
    MIN_VISIBLE_PX,
    PBT_APMRESUMEAUTOMATIC,
    PBT_APMRESUMESUSPEND,
    PBT_APMSUSPEND,
    SNAP_THRESHOLD_PX,
    SPI_SETWORKAREA,
    WM_DISPLAYCHANGE,
    WM_POWERBROADCAST,
    WM_SETTINGCHANGE,
    WindowPositionManager,
    clamp_window_position,
    extract_win32_message_id,
    qt_screen_bounds,
    snap_position_to_edges,
    union_bounds,
)
from .coin_card import CoinCard
from .settings_dialog import SettingsDialog
from .holdings_dialog import HoldingsDialog
from .ui_style import (
    _sanitize_hex_color,
    apply_app_font,
    apply_menu_style,
    apply_messagebox_style,
)


class MainWindow(QWidget):
    RESIZE_MARGIN = 12
    LAYOUT_MARGIN = 6
    RESTORE_DEBOUNCE_MS = 800
    POWER_RESUME_DEBOUNCE_MS = 1200

    def __init__(self, config_manager, holdings_manager, data_fetcher):
        super().__init__()
        self.config = config_manager
        self.holdings = holdings_manager
        self.data_fetcher = data_fetcher
        self.pos_manager = WindowPositionManager()

        self.cards = {}  # symbol: CoinCard obj
        self._card_order = []  # ordered list of CoinCard
        self._current_grid_dims = None
        self._last_data = {}

        self._is_suspending = False
        self._needs_initial_capture = False
        self._first_show_done = False
        self._connected_screens = set()

        self._restore_timer = QTimer(self)
        self._restore_timer.setSingleShot(True)
        self._restore_timer.timeout.connect(self._on_restore_timer_timeout)

        self.is_dragging = False
        self.drag_pos = QPoint()

        self.is_resizing = False
        self.resize_edges = Qt.Edge(0)
        self.resize_start_pos = QPoint()
        self.resize_start_geom = QRect()

        self.setup_ui()
        self.setup_tray()
        self._setup_screen_listeners()
        self.restore_position()

        self.data_fetcher.data_updated.connect(self.update_cards)
        self.data_fetcher.error_occurred.connect(self.show_error)
        self.data_fetcher.start()

    def _setup_screen_listeners(self) -> None:
        """监听屏幕增删与工作区变化信号，配合 Win32 消息做跨平台防抖恢复。"""
        gui_app = QGuiApplication.instance()
        if gui_app is None:
            return
        gui_app.screenAdded.connect(self._on_screen_added)
        gui_app.screenRemoved.connect(self._on_screen_topology_changed)
        gui_app.primaryScreenChanged.connect(self._on_screen_topology_changed)
        for screen in gui_app.screens():
            self._bind_screen_signals(screen)

    def _bind_screen_signals(self, screen) -> None:
        if screen is None:
            return
        sid = id(screen)
        if sid in self._connected_screens:
            return
        self._connected_screens.add(sid)
        screen.availableGeometryChanged.connect(self._on_screen_topology_changed)
        screen.geometryChanged.connect(self._on_screen_topology_changed)

    def _on_screen_added(self, screen) -> None:
        self._bind_screen_signals(screen)
        self._schedule_position_restore(self.RESTORE_DEBOUNCE_MS)

    def _on_screen_topology_changed(self, *args) -> None:
        self._schedule_position_restore(self.RESTORE_DEBOUNCE_MS)

    def _schedule_position_restore(self, delay_ms: int = RESTORE_DEBOUNCE_MS) -> None:
        """防抖调度位置恢复，等待操作系统完成多屏布局切换后再还原坐标。"""
        self._restore_timer.start(max(100, int(delay_ms)))

    def _on_restore_timer_timeout(self) -> None:
        if self.is_dragging or self.is_resizing:
            self._schedule_position_restore(400)
            return
        self.restore_position()

    def nativeEvent(self, eventType, message):
        parsed = extract_win32_message_id(eventType, message)
        if parsed is not None:
            msg_id, wparam = parsed
            if msg_id == WM_POWERBROADCAST:
                if wparam == PBT_APMSUSPEND:
                    self._is_suspending = True
                elif wparam in (PBT_APMRESUMESUSPEND, PBT_APMRESUMEAUTOMATIC):
                    self._is_suspending = False
                    self._schedule_position_restore(self.POWER_RESUME_DEBOUNCE_MS)
            elif msg_id == WM_DISPLAYCHANGE:
                self._is_suspending = False
                self._schedule_position_restore(self.RESTORE_DEBOUNCE_MS)
            elif msg_id == WM_SETTINGCHANGE and wparam == SPI_SETWORKAREA:
                self._schedule_position_restore(self.RESTORE_DEBOUNCE_MS)
        return super().nativeEvent(eventType, message)

    def showEvent(self, event):
        super().showEvent(event)
        if not self._first_show_done:
            self._first_show_done = True
            self.restore_position()
            if self._needs_initial_capture:
                self._needs_initial_capture = False
                self.save_position(force=True)

    def closeEvent(self, event):
        self.save_position()
        super().closeEvent(event)

    def save_position(self, force: bool = False):
        if not force:
            if (
                self._is_suspending
                or self._restore_timer.isActive()
                or not self.pos_manager.is_on_saved_monitor(self, self.config)
            ):
                return
        payload = self.pos_manager.capture_position(self)
        self.config.set_many(payload)

    def restore_position(self):
        outcome = self.pos_manager.restore_position(self, self.config)
        if outcome.needs_initial_capture:
            self._needs_initial_capture = True
        elif outcome.matched_target:
            self._needs_initial_capture = False

    def setup_ui(self):
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window
        if self.config.get("always_on_top"):
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setMouseTracking(True)

        self.main_layout = QGridLayout(self)
        self.main_layout.setContentsMargins(
            self.LAYOUT_MARGIN,
            self.LAYOUT_MARGIN,
            self.LAYOUT_MARGIN,
            self.LAYOUT_MARGIN,
        )
        self.main_layout.setSpacing(10)

        self.rebuild_cards()

    def _layout_spacing(self) -> int:
        font_size = resolve_font_size(self.config)
        return max(6, round(font_size * 0.6))

    def _choose_grid_dims(self, count: int, width: int, height: int) -> tuple[int, int]:
        """Choose (cols, rows) that best fits count cards in (width, height)."""
        if count <= 1:
            return 1, 1

        font_size = resolve_font_size(self.config)
        spacing = self._layout_spacing()
        min_cw, min_ch = CoinCard.calc_min_size(font_size)

        avail_w = max(1, width - 2 * self.LAYOUT_MARGIN)
        avail_h = max(1, height - 2 * self.LAYOUT_MARGIN)

        max_rows = max(1, min(count, (avail_h + spacing) // (min_ch + spacing)))
        min_cols = math.ceil(count / max_rows)

        best_dims = (min_cols, math.ceil(count / min_cols))
        best_score = None

        for cols in range(min_cols, count + 1):
            rows = math.ceil(count / cols)
            cw = (avail_w - (cols - 1) * spacing) / cols
            ch = (avail_h - (rows - 1) * spacing) / rows
            if cw < min_cw or ch < min_ch:
                continue
            ratio = max(cw / max(1.0, ch), ch / max(1.0, cw))
            score = (ratio, rows)
            if best_score is None or score < best_score:
                best_score = score
                best_dims = (cols, rows)

        return best_dims

    def _relayout_cards(self, force: bool = False) -> None:
        """Arrange cards into QGridLayout based on current window dimensions."""
        count = len(self._card_order)
        if count == 0:
            self._current_grid_dims = None
            return

        cols, rows = self._choose_grid_dims(count, self.width(), self.height())
        if not force and self._current_grid_dims == (cols, rows):
            return
        self._current_grid_dims = (cols, rows)

        while self.main_layout.count():
            self.main_layout.takeAt(0)

        for idx, card in enumerate(self._card_order):
            r = idx // cols
            c = idx % cols
            self.main_layout.addWidget(card, r, c)

        for c in range(cols + 1):
            self.main_layout.setColumnStretch(c, 1 if c < cols else 0)
        for r in range(rows + 1):
            self.main_layout.setRowStretch(r, 1 if r < rows else 0)

    def _install_hover_filter(self, widget: QWidget) -> None:
        widget.setMouseTracking(True)
        widget.installEventFilter(self)
        for child in widget.findChildren(QWidget):
            child.setMouseTracking(True)
            child.installEventFilter(self)

    def rebuild_cards(self):
        # Clear existing cards
        while self.main_layout.count():
            item = self.main_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        self.cards.clear()
        self._card_order.clear()
        self._current_grid_dims = None

        opacity = resolve_bg_opacity(self.config)
        bg_col = _sanitize_hex_color(self.config.get("bg_color"), "#121212")
        font_size = resolve_font_size(self.config)
        font_weight = self.config.get("font_weight", "normal")
        spacing = self._layout_spacing()
        self.main_layout.setSpacing(spacing)

        visible = self.config.get("visible_coins") or []
        all_coins = self.config.get("coins") or []

        for coin in all_coins:
            sym = coin["symbol"]
            if sym not in visible:
                continue
            card = CoinCard(
                sym,
                coin["name"],
                font_size=font_size,
                font_weight=font_weight,
            )
            card.setStyleSheet(
                f"""
                #CoinCard {{
                    background-color: {self.hex_to_rgba(bg_col, opacity)};
                    border-radius: 15px;
                }}
                """
            )
            self._install_hover_filter(card)
            self.cards[sym] = card
            self._card_order.append(card)

        count = len(self._card_order)
        min_cw, min_ch = CoinCard.calc_min_size(font_size)
        self.setMinimumSize(
            min_cw + 2 * self.LAYOUT_MARGIN,
            min_ch + 2 * self.LAYOUT_MARGIN,
        )

        def_cw, def_ch = CoinCard.calc_default_size(font_size)
        n = max(1, count)
        auto_w = n * def_cw + (n - 1) * spacing + 2 * self.LAYOUT_MARGIN
        auto_h = def_ch + 2 * self.LAYOUT_MARGIN

        cfg_w = self.config.get("window_width")
        cfg_h = self.config.get("window_height")
        if (
            isinstance(cfg_w, (int, float))
            and isinstance(cfg_h, (int, float))
            and cfg_w > 0
            and cfg_h > 0
        ):
            target_rect = self._clamp_resize_rect(
                QRect(self.x(), self.y(), int(cfg_w), int(cfg_h)),
                Qt.Edge.RightEdge | Qt.Edge.BottomEdge,
            )
            self.resize(target_rect.width(), target_rect.height())
        else:
            self.resize(auto_w, auto_h)

        self._relayout_cards(force=True)

        # Replay latest fetched data so cards don't reset to 0.0 after UI changes
        if self._last_data:
            self._apply_card_data(self._last_data, check_alerts=False)

        if hasattr(self, "tray_icon"):
            self._update_tray_tooltip()

    def _clamp_resize_rect(self, rect: QRect, edges: Qt.Edge) -> QRect:
        """Clamp resize rectangle so cards never shrink below minimum usable size."""
        count = max(1, len(self._card_order))
        font_size = resolve_font_size(self.config)
        spacing = self._layout_spacing()
        min_cw, min_ch = CoinCard.calc_min_size(font_size)

        max_rows = max(
            1,
            min(count, (rect.height() - 2 * self.LAYOUT_MARGIN + spacing) // (min_ch + spacing)),
        )
        min_cols = math.ceil(count / max_rows)
        req_min_w = min_cols * min_cw + (min_cols - 1) * spacing + 2 * self.LAYOUT_MARGIN

        if rect.width() < req_min_w:
            if edges & Qt.Edge.LeftEdge:
                rect.setLeft(rect.right() - req_min_w + 1)
            else:
                rect.setWidth(req_min_w)

        fit_cols = max(
            1,
            min(count, (rect.width() - 2 * self.LAYOUT_MARGIN + spacing) // (min_cw + spacing)),
        )
        min_rows = math.ceil(count / fit_cols)
        req_min_h = min_rows * min_ch + (min_rows - 1) * spacing + 2 * self.LAYOUT_MARGIN

        if rect.height() < req_min_h:
            if edges & Qt.Edge.TopEdge:
                rect.setTop(rect.bottom() - req_min_h + 1)
            else:
                rect.setHeight(req_min_h)

        return rect

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._relayout_cards()

    def paintEvent(self, event):
        super().paintEvent(event)
        # Subtle bottom-right resize grip indicator
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(255, 255, 255, 65), 1.4)
        painter.setPen(pen)
        w, h = self.width(), self.height()
        m = self.LAYOUT_MARGIN + 3
        for offset in (4, 8):
            painter.drawLine(w - m - offset, h - m, w - m, h - m - offset)

    def _update_tray_tooltip(self):
        """Build tray tooltip: app name + version + visible coin count."""
        version = f"v{__version__}"
        visible = self.config.get("visible_coins") or []
        coin_count = len(visible)
        tooltip = (
            f"ITGeeker Crypto Widget\n"
            f"Version: {version}\n"
            f"Displaying: {coin_count} coin{'s' if coin_count != 1 else ''}"
        )
        self.tray_icon.setToolTip(tooltip)

    def hex_to_rgba(self, hex_color, opacity):
        hex_color = _sanitize_hex_color(hex_color, "#121212").lstrip("#")
        lv = len(hex_color)
        r, g, b = tuple(
            int(hex_color[i : i + lv // 3], 16) for i in range(0, lv, lv // 3)
        )
        return f"rgba({r}, {g}, {b}, {opacity})"

    def setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        icon_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "assets", "app_icon.png"
        )
        if os.path.exists(icon_path):
            self.tray_icon.setIcon(QIcon(icon_path))
        else:
            self.tray_icon.setIcon(
                self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
            )

        self._update_tray_tooltip()

        self.tray_menu = QMenu()

        about_action = self.tray_menu.addAction("About")
        about_action.triggered.connect(self.show_about)

        self.tray_menu.addSeparator()

        is_on_top = bool(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        self.tray_toggle_top_action = self.tray_menu.addAction(
            "Remove Always on Top" if is_on_top else "Always on Top"
        )
        self.tray_toggle_top_action.triggered.connect(self.toggle_always_on_top)

        settings_act = self.tray_menu.addAction("Settings")
        settings_act.triggered.connect(self.open_settings)

        holdings_act = self.tray_menu.addAction("Manage Holdings")
        holdings_act.triggered.connect(self.open_holdings)

        self.tray_menu.addSeparator()

        restore_action = self.tray_menu.addAction("Show")
        restore_action.triggered.connect(self.showNormal)

        quit_action = self.tray_menu.addAction("Quit")
        quit_action.triggered.connect(QApplication.instance().quit)

        apply_menu_style(self.tray_menu, self.config)
        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.show()

    def show_about(self):
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("About ITGeeker Crypto Widget")
        msg_box.setText(
            "<h3>ITGeeker Crypto Widget</h3>"
            f"<p>Version: v{__version__}</p>"
            "<p>Author: <a style='color: #66b3ff;' href='https://www.itgeeker.net'>技术奇客ITGeeker.net</a></p>"
            "<p>A simple crypto price tracking widget.</p>"
        )
        msg_box.setTextFormat(Qt.TextFormat.RichText)
        apply_messagebox_style(msg_box, self.config)
        msg_box.exec()

    def _hit_test_edges(self, local_pos: QPoint) -> Qt.Edge:
        """Return Qt.Edge flags for cursor near window edges/corners."""
        edges = Qt.Edge(0)
        m = self.RESIZE_MARGIN
        if local_pos.x() <= m:
            edges |= Qt.Edge.LeftEdge
        elif local_pos.x() >= self.width() - m:
            edges |= Qt.Edge.RightEdge

        if local_pos.y() <= m:
            edges |= Qt.Edge.TopEdge
        elif local_pos.y() >= self.height() - m:
            edges |= Qt.Edge.BottomEdge
        return edges

    def _update_cursor_for_edges(self, edges: Qt.Edge) -> None:
        if (edges & Qt.Edge.LeftEdge and edges & Qt.Edge.TopEdge) or (
            edges & Qt.Edge.RightEdge and edges & Qt.Edge.BottomEdge
        ):
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif (edges & Qt.Edge.RightEdge and edges & Qt.Edge.TopEdge) or (
            edges & Qt.Edge.LeftEdge and edges & Qt.Edge.BottomEdge
        ):
            self.setCursor(Qt.CursorShape.SizeBDiagCursor)
        elif edges & (Qt.Edge.LeftEdge | Qt.Edge.RightEdge):
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif edges & (Qt.Edge.TopEdge | Qt.Edge.BottomEdge):
            self.setCursor(Qt.CursorShape.SizeVerCursor)
        else:
            self.unsetCursor()

    def eventFilter(self, watched, event):
        if not self.is_dragging and not self.is_resizing:
            if event.type() in (QEvent.Type.MouseMove, QEvent.Type.HoverMove):
                if hasattr(event, "globalPosition"):
                    local_pos = self.mapFromGlobal(event.globalPosition().toPoint())
                else:
                    local_pos = self.mapFromGlobal(self.cursor().pos())
                self._update_cursor_for_edges(self._hit_test_edges(local_pos))
        return super().eventFilter(watched, event)

    def leaveEvent(self, event):
        if not self.is_dragging and not self.is_resizing:
            self.unsetCursor()
        super().leaveEvent(event)

    def _resolve_drag_position(self, x: int, y: int) -> tuple[int, int]:
        """对拖拽目标位置执行贴边吸附与虚拟桌面边界安全钳制。"""
        areas = qt_screen_bounds()
        desktop = union_bounds(areas)
        if desktop is None:
            return x, y
        width, height = self.width(), self.height()
        if bool(self.config.get("snap_to_edges", True)):
            x, y = snap_position_to_edges(x, y, width, height, areas, SNAP_THRESHOLD_PX)
        return clamp_window_position(x, y, width, height, desktop, MIN_VISIBLE_PX)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            local_pos = event.position().toPoint()
            edges = self._hit_test_edges(local_pos)
            if edges:
                self.is_resizing = True
                self.resize_edges = edges
                self.resize_start_pos = event.globalPosition().toPoint()
                self.resize_start_geom = QRect(self.geometry())
                self._update_cursor_for_edges(edges)
            else:
                self.is_dragging = True
                self.drag_pos = (
                    event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                )
        elif event.button() == Qt.MouseButton.RightButton:
            self.show_context_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        if self.is_resizing and (event.buttons() & Qt.MouseButton.LeftButton):
            delta = event.globalPosition().toPoint() - self.resize_start_pos
            rect = QRect(self.resize_start_geom)

            if self.resize_edges & Qt.Edge.LeftEdge:
                rect.setLeft(rect.left() + delta.x())
            if self.resize_edges & Qt.Edge.RightEdge:
                rect.setRight(rect.right() + delta.x())
            if self.resize_edges & Qt.Edge.TopEdge:
                rect.setTop(rect.top() + delta.y())
            if self.resize_edges & Qt.Edge.BottomEdge:
                rect.setBottom(rect.bottom() + delta.y())

            rect = self._clamp_resize_rect(rect, self.resize_edges)
            self.setGeometry(rect)
            return

        if self.is_dragging and (event.buttons() & Qt.MouseButton.LeftButton):
            target = event.globalPosition().toPoint() - self.drag_pos
            self.move(*self._resolve_drag_position(target.x(), target.y()))
            return

        self._update_cursor_for_edges(self._hit_test_edges(event.position().toPoint()))

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.is_resizing:
                self.is_resizing = False
                self.resize_edges = Qt.Edge(0)
                self._restore_timer.stop()
                self._is_suspending = False
                payload = self.pos_manager.capture_position(self)
                payload["window_width"] = self.width()
                payload["window_height"] = self.height()
                self.config.set_many(payload)
                self._update_cursor_for_edges(
                    self._hit_test_edges(event.position().toPoint())
                )
            elif self.is_dragging:
                self.is_dragging = False
                self._restore_timer.stop()
                self._is_suspending = False
                self.save_position(force=True)

    def show_context_menu(self, pos):
        menu = QMenu(self)

        about_action = menu.addAction("About")
        about_action.triggered.connect(self.show_about)

        menu.addSeparator()

        toggle_top = menu.addAction(
            "Remove Always on Top"
            if self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
            else "Always on Top"
        )
        toggle_top.triggered.connect(self.toggle_always_on_top)

        settings_act = menu.addAction("Settings")
        settings_act.triggered.connect(self.open_settings)

        holdings_act = menu.addAction("Manage Holdings")
        holdings_act.triggered.connect(self.open_holdings)

        quit_act = menu.addAction("Quit")
        quit_act.triggered.connect(QApplication.instance().quit)

        apply_menu_style(menu, self.config)
        menu.exec(pos)

    def toggle_always_on_top(self):
        flags = self.windowFlags()
        if flags & Qt.WindowType.WindowStaysOnTopHint:
            self.setWindowFlags(flags & ~Qt.WindowType.WindowStaysOnTopHint)
            on_top = False
        else:
            self.setWindowFlags(flags | Qt.WindowType.WindowStaysOnTopHint)
            on_top = True
        self.config.set("always_on_top", on_top)
        if hasattr(self, "tray_toggle_top_action"):
            self.tray_toggle_top_action.setText(
                "Remove Always on Top" if on_top else "Always on Top"
            )
        self.show()
        self.restore_position()

    def open_settings(self):
        dlg = SettingsDialog(self.config, self)
        if dlg.exec():
            apply_app_font(self.config)
            if hasattr(self, "tray_menu"):
                apply_menu_style(self.tray_menu, self.config)
            self.rebuild_cards()

    def open_holdings(self):
        dlg = HoldingsDialog(self.holdings, self.config, self)
        dlg.coins_changed.connect(self.rebuild_cards)
        dlg.exec()

    def _apply_card_data(self, data: dict, check_alerts: bool = True) -> None:
        alerts = self.config.get("alerts") or []
        for symbol, info in data.items():
            if symbol in self.cards:
                mode = "RMB" if "USD" not in symbol else "USD"
                self.cards[symbol].update_data(
                    info["price"],
                    info["rmb_price"],
                    info["change"],
                    info["sparkline"],
                    mode,
                )

                if check_alerts:
                    for alert in alerts:
                        if alert["symbol"] == symbol:
                            if info["price"] >= alert["upper"]:
                                self.tray_icon.showMessage(
                                    "Crypto Alert",
                                    f"{symbol} went above {alert['upper']}",
                                    QSystemTrayIcon.MessageIcon.Information,
                                    5000,
                                )
                            elif info["price"] <= alert["lower"]:
                                self.tray_icon.showMessage(
                                    "Crypto Alert",
                                    f"{symbol} dropped below {alert['lower']}",
                                    QSystemTrayIcon.MessageIcon.Warning,
                                    5000,
                                )

    def update_cards(self, data):
        self._last_data = data or {}
        self._apply_card_data(self._last_data, check_alerts=True)

    def show_error(self, message):
        pass
