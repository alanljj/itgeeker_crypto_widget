import sys
import os
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QMenu,
    QSystemTrayIcon,
    QApplication,
    QStyle,
    QMessageBox,
)
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QIcon, QAction, QDesktopServices
from .coin_card import CoinCard
from .settings_dialog import SettingsDialog
from .holdings_dialog import HoldingsDialog


class MainWindow(QWidget):
    def __init__(self, config_manager, holdings_manager, data_fetcher):
        super().__init__()
        self.config = config_manager
        self.holdings = holdings_manager
        self.data_fetcher = data_fetcher

        self.cards = {}  # symbol: CoinCard obj
        self.is_dragging = False
        self.drag_pos = QPoint()

        self.setup_ui()
        self.setup_tray()
        self.restore_position()

        self.data_fetcher.data_updated.connect(self.update_cards)
        self.data_fetcher.error_occurred.connect(self.show_error)
        self.data_fetcher.start()

    def closeEvent(self, event):
        self.save_position()
        super().closeEvent(event)

    def save_position(self):
        self.config.set("window_x", self.x())
        self.config.set("window_y", self.y())

    def restore_position(self):
        x = self.config.get("window_x") or 100
        y = self.config.get("window_y") or 100
        self.move(x, y)

    def setup_ui(self):
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.main_layout = QHBoxLayout(self)  # Flow layout for cards
        self.main_layout.setContentsMargins(10, 10, 10, 10)
        self.main_layout.setSpacing(10)

        self.rebuild_cards()

    def rebuild_cards(self):
        # Clear existing cards
        while self.main_layout.count():
            item = self.main_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        self.cards.clear()

        # Build new
        opacity = self.config.get("bg_opacity")
        bg_col = self.config.get("bg_color")
        visible = self.config.get("visible_coins") or []
        all_coins = self.config.get("coins") or []

        for coin in all_coins:
            sym = coin["symbol"]
            if sym not in visible:
                continue
            card = CoinCard(sym, coin["name"])

            # Apply styling
            card.setStyleSheet(f"""
                #CoinCard {{
                    background-color: {self.hex_to_rgba(bg_col, opacity)};
                    border-radius: 15px;
                }}
            """)
            self.cards[sym] = card
            self.main_layout.addWidget(card)

        # Resize to fit contents
        self.adjustSize()

        # Sync tray tooltip with current coin count
        if hasattr(self, "tray_icon"):
            self._update_tray_tooltip()

    def _update_tray_tooltip(self):
        """Build tray tooltip: app name + version + visible coin count."""
        version = "v1.3.0.0"
        visible = self.config.get("visible_coins") or []
        coin_count = len(visible)
        tooltip = (
            f"ITGeeker Crypto Widget\n"
            f"Version: {version}\n"
            f"Displaying: {coin_count} coin{'s' if coin_count != 1 else ''}"
        )
        self.tray_icon.setToolTip(tooltip)

    def hex_to_rgba(self, hex_color, opacity):
        hex_color = hex_color.lstrip("#")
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

        tray_menu = QMenu()

        about_action = tray_menu.addAction("About")
        about_action.triggered.connect(self.show_about)

        tray_menu.addSeparator()

        toggle_top = tray_menu.addAction("Always on Top")
        toggle_top.triggered.connect(self.toggle_always_on_top)

        settings_act = tray_menu.addAction("Settings")
        settings_act.triggered.connect(self.open_settings)

        holdings_act = tray_menu.addAction("Manage Holdings")
        holdings_act.triggered.connect(self.open_holdings)

        tray_menu.addSeparator()

        restore_action = tray_menu.addAction("Show")
        restore_action.triggered.connect(self.showNormal)

        quit_action = tray_menu.addAction("Quit")
        quit_action.triggered.connect(QApplication.instance().quit)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()

    def show_about(self):
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("About ITGeeker Crypto Widget")
        msg_box.setText(
            "<h3>ITGeeker Crypto Widget</h3>"
            "<p>Version: v1.3.0.0</p>"
            "<p>Author: <a href='https://www.itgeeker.net'>技术奇客ITGeeker.net</a></p>"
            "<p>A simple crypto price tracking widget.</p>"
        )
        msg_box.setTextFormat(Qt.RichText)
        msg_box.exec()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_dragging = True
            self.drag_pos = (
                event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            )
        if event.button() == Qt.RightButton:
            self.show_context_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        if self.is_dragging and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_pos)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_dragging = False

    def show_context_menu(self, pos):
        menu = QMenu(self)

        about_action = menu.addAction("About")
        about_action.triggered.connect(self.show_about)

        menu.addSeparator()

        toggle_top = menu.addAction(
            "Remove Always on Top"
            if self.windowFlags() & Qt.WindowStaysOnTopHint
            else "Always on Top"
        )
        toggle_top.triggered.connect(self.toggle_always_on_top)

        settings_act = menu.addAction("Settings")
        settings_act.triggered.connect(self.open_settings)

        holdings_act = menu.addAction("Manage Holdings")
        holdings_act.triggered.connect(self.open_holdings)

        quit_act = menu.addAction("Quit")
        quit_act.triggered.connect(QApplication.instance().quit)

        menu.exec(pos)

    def toggle_always_on_top(self):
        flags = self.windowFlags()
        if flags & Qt.WindowStaysOnTopHint:
            self.setWindowFlags(flags & ~Qt.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(flags | Qt.WindowStaysOnTopHint)
        self.show()

    def open_settings(self):
        dlg = SettingsDialog(self.config, self)
        if dlg.exec():
            self.rebuild_cards()

    def open_holdings(self):
        dlg = HoldingsDialog(self.holdings, self.config, self)
        dlg.coins_changed.connect(self.rebuild_cards)
        dlg.exec()

    def update_cards(self, data):
        # We need to detect price alerts here.
        alerts = self.config.get("alerts") or []
        for symbol, info in data.items():
            if symbol in self.cards:
                mode = (
                    "RMB" if "USD" not in symbol else "USD"
                )  # Simplified: in a real app user could toggle mode globally
                self.cards[symbol].update_data(
                    info["price"],
                    info["rmb_price"],
                    info["change"],
                    info["sparkline"],
                    mode,
                )

                # Check alerts
                for alert in alerts:
                    if alert["symbol"] == symbol:
                        if info["price"] >= alert["upper"]:
                            self.tray_icon.showMessage(
                                "Crypto Alert",
                                f"{symbol} went above {alert['upper']}",
                                QSystemTrayIcon.Information,
                                5000,
                            )
                        elif info["price"] <= alert["lower"]:
                            self.tray_icon.showMessage(
                                "Crypto Alert",
                                f"{symbol} dropped below {alert['lower']}",
                                QSystemTrayIcon.Warning,
                                5000,
                            )

    def show_error(self, message):
        pass  # print(f"Error fetching data: {message}")
