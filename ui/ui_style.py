"""
Shared font, menu, dialog, and message-box styling utilities.
Ensures consistent font size and weight across all menus, dialogs, and popups.
"""

import sys
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QGroupBox,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QTableWidget,
)
from PySide6.QtGui import QFont

from core.config import (
    _cfg_get,
    resolve_font_size,
    resolve_font_weight,
    resolve_emphasized_font_weight,
)

APP_FONT_FAMILY = "Microsoft YaHei UI" if sys.platform == "win32" else ""


def create_font(size_px: int, weight: int = 400) -> QFont:
    """Create a QFont with unified pixel size and weight."""
    font = QFont()
    if APP_FONT_FAMILY:
        font.setFamily(APP_FONT_FAMILY)
    font.setPixelSize(max(6, int(size_px)))
    font.setWeight(QFont.Weight(max(100, min(900, int(weight)))))
    return font


def _resolve_font_params(cfg) -> tuple[int, int, int]:
    """Return (font_size_px, base_weight, emphasized_weight) from config."""
    size_px = resolve_font_size(cfg)
    raw_weight = _cfg_get(cfg, "font_weight", "normal")
    base_weight = resolve_font_weight(raw_weight)
    bold_weight = resolve_emphasized_font_weight(raw_weight)
    return size_px, base_weight, bold_weight


def apply_app_font(cfg) -> QFont:
    """Synchronize QApplication global font with configured size and weight."""
    size_px, base_weight, _ = _resolve_font_params(cfg)
    font = create_font(size_px, base_weight)
    app = QApplication.instance()
    if app is not None:
        app.setFont(font)
    return font


def _sanitize_hex_color(value: object, default: str = "#121212") -> str:
    """Return a valid #RRGGBB hex string, falling back to default."""
    if isinstance(value, str):
        s = value.strip()
        if s.startswith("#") and len(s) in (4, 7):
            hex_part = s[1:]
            if all(c in "0123456789abcdefABCDEF" for c in hex_part):
                if len(hex_part) == 3:
                    return "#" + "".join(c * 2 for c in hex_part)
                return "#" + hex_part
    return default


def build_menu_stylesheet(cfg) -> str:
    """Build unified QMenu stylesheet for both main context menu and tray menu."""
    bg = _sanitize_hex_color(_cfg_get(cfg, "bg_color", "#121212"), "#121212")
    size_px, base_weight, _ = _resolve_font_params(cfg)
    v_pad = max(4, round(size_px * 0.38))
    h_pad = max(12, round(size_px * 1.2))
    return f"""
        QMenu {{
            background-color: {bg};
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 8px;
            padding: 4px;
            font-size: {size_px}px;
            font-weight: {base_weight};
        }}
        QMenu::item {{
            padding: {v_pad}px {h_pad}px;
            border-radius: 5px;
            font-size: {size_px}px;
            font-weight: {base_weight};
        }}
        QMenu::item:selected {{
            background-color: rgba(255, 255, 255, 0.14);
        }}
        QMenu::item:disabled {{
            color: rgba(255, 255, 255, 0.4);
        }}
        QMenu::separator {{
            height: 1px;
            background: rgba(255, 255, 255, 0.12);
            margin: 3px 8px;
        }}
    """


def apply_menu_style(menu: QMenu, cfg) -> None:
    """Apply consistent font and stylesheet to a QMenu."""
    size_px, base_weight, _ = _resolve_font_params(cfg)
    menu.setFont(create_font(size_px, base_weight))
    menu.setStyleSheet(build_menu_stylesheet(cfg))


def build_dialog_stylesheet(cfg) -> str:
    """Build unified dark stylesheet for dialogs and their child controls."""
    size_px, base_weight, bold_weight = _resolve_font_params(cfg)
    top_space = max(8, round(size_px * 0.7))
    min_ctrl_h = max(24, round(size_px * 1.75))
    btn_pad_v = max(5, round(size_px * 0.35))
    btn_pad_h = max(12, round(size_px * 1.0))
    return f"""
        QDialog {{
            background-color: #1a1a22;
            color: #ffffff;
            font-size: {size_px}px;
            font-weight: {base_weight};
        }}
        QGroupBox {{
            color: rgba(255, 255, 255, 0.9);
            border: 1px solid rgba(255, 255, 255, 0.16);
            border-radius: 8px;
            margin-top: {top_space}px;
            padding-top: {top_space}px;
            font-size: {size_px}px;
            font-weight: {bold_weight};
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 4px;
        }}
        QLabel {{
            color: rgba(255, 255, 255, 0.9);
            background: transparent;
            font-size: {size_px}px;
            font-weight: {base_weight};
        }}
        QCheckBox {{
            color: #ffffff;
            background: transparent;
            font-size: {size_px}px;
            font-weight: {base_weight};
            spacing: 8px;
        }}
        QPushButton {{
            background: rgba(255, 255, 255, 0.10);
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 6px;
            padding: {btn_pad_v}px {btn_pad_h}px;
            font-size: {size_px}px;
            font-weight: {bold_weight};
        }}
        QPushButton:hover {{
            background: rgba(255, 255, 255, 0.18);
        }}
        QPushButton:pressed {{
            background: rgba(255, 255, 255, 0.06);
        }}
        QSpinBox, QDoubleSpinBox, QComboBox, QLineEdit {{
            background: rgba(255, 255, 255, 0.08);
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 5px;
            padding: 3px 8px;
            font-size: {size_px}px;
            font-weight: {base_weight};
            min-height: {min_ctrl_h}px;
        }}
        QComboBox QAbstractItemView {{
            background-color: #1a1a22;
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.22);
            selection-background-color: rgba(255, 255, 255, 0.16);
            font-size: {size_px}px;
            font-weight: {base_weight};
        }}
        QTableWidget {{
            background-color: #15151c;
            alternate-background-color: #1d1d27;
            color: #ffffff;
            gridline-color: rgba(255, 255, 255, 0.10);
            border: 1px solid rgba(255, 255, 255, 0.16);
            border-radius: 6px;
            selection-background-color: rgba(82, 168, 255, 0.30);
            font-size: {size_px}px;
            font-weight: {base_weight};
        }}
        QHeaderView::section {{
            background-color: #23232f;
            color: rgba(255, 255, 255, 0.92);
            border: none;
            border-bottom: 1px solid rgba(255, 255, 255, 0.16);
            border-right: 1px solid rgba(255, 255, 255, 0.08);
            padding: 5px 6px;
            font-size: {size_px}px;
            font-weight: {bold_weight};
        }}
        QSlider::groove:horizontal {{
            height: 4px;
            background: rgba(255, 255, 255, 0.22);
            border-radius: 2px;
        }}
        QSlider::handle:horizontal {{
            background: #f7931a;
            border: none;
            width: 14px;
            height: 14px;
            margin: -5px 0;
            border-radius: 7px;
        }}
        QSlider::sub-page:horizontal {{
            background: #f7931a;
            border-radius: 2px;
        }}
        QToolTip {{
            background-color: #1a1a22;
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.22);
            padding: 4px 8px;
            font-size: {size_px}px;
            font-weight: {base_weight};
        }}
    """


def apply_dialog_style(dialog: QDialog, cfg) -> None:
    """Apply consistent font and stylesheet to a QDialog and its subwidgets."""
    size_px, base_weight, bold_weight = _resolve_font_params(cfg)
    base_font = create_font(size_px, base_weight)
    bold_font = create_font(size_px, bold_weight)

    dialog.setFont(base_font)
    dialog.setStyleSheet(build_dialog_stylesheet(cfg))

    for lbl in dialog.findChildren(QLabel):
        lbl.setFont(base_font)
    for chk in dialog.findChildren(QCheckBox):
        chk.setFont(base_font)
    for grp in dialog.findChildren(QGroupBox):
        grp.setFont(bold_font)
    for btn in dialog.findChildren(QPushButton):
        btn.setFont(bold_font)
    for spin in dialog.findChildren(QAbstractSpinBox):
        spin.setFont(base_font)
    for edit in dialog.findChildren(QLineEdit):
        edit.setFont(base_font)

    for combo in dialog.findChildren(QComboBox):
        combo.setFont(base_font)
        combo.view().setFont(base_font)

    for table in dialog.findChildren(QTableWidget):
        table.setFont(base_font)
        table.horizontalHeader().setFont(bold_font)
        table.verticalHeader().setFont(base_font)
        table.verticalHeader().setDefaultSectionSize(max(24, round(size_px * 2.0)))


def build_messagebox_stylesheet(cfg) -> str:
    """Build unified stylesheet for QMessageBox popups."""
    size_px, base_weight, bold_weight = _resolve_font_params(cfg)
    return f"""
        QMessageBox {{
            background-color: #1a1a22;
            color: #ffffff;
            font-size: {size_px}px;
            font-weight: {base_weight};
        }}
        QMessageBox QLabel {{
            color: #ffffff;
            background: transparent;
            font-size: {size_px}px;
            font-weight: {base_weight};
        }}
        QMessageBox QPushButton {{
            background: rgba(255, 255, 255, 0.10);
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 6px;
            padding: 6px 18px;
            font-size: {size_px}px;
            font-weight: {bold_weight};
        }}
        QMessageBox QPushButton:hover {{
            background: rgba(255, 255, 255, 0.18);
        }}
        QMessageBox QPushButton:pressed {{
            background: rgba(255, 255, 255, 0.06);
        }}
    """


def apply_messagebox_style(msg_box: QMessageBox, cfg) -> None:
    """Apply consistent font and stylesheet to a QMessageBox popup."""
    size_px, base_weight, bold_weight = _resolve_font_params(cfg)
    base_font = create_font(size_px, base_weight)
    bold_font = create_font(size_px, bold_weight)

    msg_box.setFont(base_font)
    msg_box.setStyleSheet(build_messagebox_stylesheet(cfg))
    for lbl in msg_box.findChildren(QLabel):
        lbl.setFont(base_font)
    for btn in msg_box.findChildren(QPushButton):
        btn.setFont(bold_font)
