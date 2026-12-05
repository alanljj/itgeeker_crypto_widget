import sys
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon

from core.config import ConfigManager
from core.csv_manager import HoldingsManager
from core.data_fetcher import DataFetcher
from ui.main_window import MainWindow
from ui.ui_style import apply_app_font


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("ITGeeker Crypto Widget")
    app.setApplicationDisplayName("ITGeeker Crypto Widget")
    app.setQuitOnLastWindowClosed(False)  # Keep running when minimized to tray

    # Load settings and core features
    config_mgr = ConfigManager()
    apply_app_font(config_mgr)

    visible = config_mgr.get("visible_coins")
    if not visible or not isinstance(visible, list):
        coins = config_mgr.get("coins") or []
        visible = [c["symbol"] for c in coins]
        config_mgr.set("visible_coins", visible)

    holdings_mgr = HoldingsManager()
    data_fetcher = DataFetcher(config_mgr)

    # Build Window
    window = MainWindow(config_mgr, holdings_mgr, data_fetcher)

    # Set App Icon
    icon_path = os.path.join(os.path.dirname(__file__), "assets", "app_icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    window.show()

    # Run
    ret = app.exec()

    # Clean up
    data_fetcher.stop()
    sys.exit(ret)


if __name__ == "__main__":
    main()
