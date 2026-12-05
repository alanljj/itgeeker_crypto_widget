from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QSlider,
    QColorDialog,
    QDialogButtonBox,
    QGroupBox,
    QSpinBox,
    QCheckBox,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from core.autostart import is_enabled, enable, disable
from core.config import (
    FONT_WEIGHT_OPTIONS,
    resolve_bg_opacity,
    resolve_font_size,
    resolve_font_weight,
)
from ui.ui_style import apply_dialog_style, create_font


class SettingsDialog(QDialog):
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.config = config_manager

        fs = resolve_font_size(self.config)
        self.setMinimumWidth(max(380, round(fs * 26)))

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        # Data Refresh Settings
        refresh_group = QGroupBox("Data Refresh")
        rl = QFormLayout(refresh_group)
        rl.setSpacing(10)

        self.spin_refresh = QSpinBox()
        self.spin_refresh.setRange(1, 300)
        self.spin_refresh.setValue(int(self.config.get("refresh_interval", 60) or 60))
        self.spin_refresh.setSuffix(" sec")
        rl.addRow("Refresh Interval:", self.spin_refresh)

        layout.addWidget(refresh_group)

        # UI Appearance Settings
        ui_group = QGroupBox("UI Appearance")
        ul = QFormLayout(ui_group)
        ul.setSpacing(10)

        # Opacity
        op_h = QHBoxLayout()
        opacity_pct = round(resolve_bg_opacity(self.config) * 100)
        self.slider_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_opacity.setRange(10, 100)
        self.slider_opacity.setValue(opacity_pct)
        self.lbl_opacity_val = QLabel(f"{opacity_pct}%")
        self.lbl_opacity_val.setMinimumWidth(max(42, round(fs * 3.0)))
        self.slider_opacity.valueChanged.connect(
            lambda v: self.lbl_opacity_val.setText(f"{v}%")
        )
        op_h.addWidget(self.slider_opacity)
        op_h.addWidget(self.lbl_opacity_val)
        ul.addRow("Background Opacity:", op_h)

        # Background Color
        bg_h = QHBoxLayout()
        self.btn_color = QPushButton("Set Background Color")
        self.btn_color.clicked.connect(self.on_color_pick)
        self.current_color = self.config.get("bg_color", "#121212") or "#121212"
        swatch_sz = max(22, round(fs * 1.5))
        self.lbl_color_preview = QLabel()
        self.lbl_color_preview.setFixedSize(swatch_sz, swatch_sz)
        self._update_color_preview()

        bg_h.addWidget(self.btn_color)
        bg_h.addWidget(self.lbl_color_preview)
        bg_h.addStretch()
        ul.addRow("Background Color:", bg_h)

        # Font Size
        self.spin_font_size = QSpinBox()
        self.spin_font_size.setRange(8, 32)
        self.spin_font_size.setValue(fs)
        self.spin_font_size.setSuffix(" px")
        ul.addRow("Font Size:", self.spin_font_size)

        # Font Weight
        self.combo_font_weight = QComboBox()
        for key, label, _ in FONT_WEIGHT_OPTIONS:
            self.combo_font_weight.addItem(label, key)
        current_weight_key = self._resolve_weight_key(
            self.config.get("font_weight", "normal")
        )
        weight_idx = self.combo_font_weight.findData(current_weight_key)
        self.combo_font_weight.setCurrentIndex(weight_idx if weight_idx >= 0 else 1)
        ul.addRow("Font Weight:", self.combo_font_weight)

        # Window Size / Auto-fit
        cfg_w = self.config.get("window_width")
        cfg_h = self.config.get("window_height")
        is_auto_size = not (
            isinstance(cfg_w, (int, float))
            and isinstance(cfg_h, (int, float))
            and cfg_w > 0
            and cfg_h > 0
        )

        default_w = parent.width() if parent is not None else 480
        default_h = parent.height() if parent is not None else 172

        size_v = QVBoxLayout()
        size_v.setSpacing(6)
        self.chk_auto_size = QCheckBox("Auto-fit Window Size")
        self.chk_auto_size.setChecked(is_auto_size)
        size_v.addWidget(self.chk_auto_size)

        dim_h = QHBoxLayout()
        dim_h.setSpacing(8)
        self.spin_win_w = QSpinBox()
        self.spin_win_w.setRange(96, 3840)
        self.spin_win_w.setSuffix(" px")
        self.spin_win_w.setValue(int(default_w if is_auto_size else cfg_w))

        self.spin_win_h = QSpinBox()
        self.spin_win_h.setRange(96, 2160)
        self.spin_win_h.setSuffix(" px")
        self.spin_win_h.setValue(int(default_h if is_auto_size else cfg_h))

        dim_h.addWidget(QLabel("W:"))
        dim_h.addWidget(self.spin_win_w)
        dim_h.addWidget(QLabel("H:"))
        dim_h.addWidget(self.spin_win_h)
        size_v.addLayout(dim_h)

        self.chk_auto_size.toggled.connect(self._on_auto_size_toggled)
        self._on_auto_size_toggled(is_auto_size)
        ul.addRow("Window Size:", size_v)

        # Edge Snap
        self.chk_snap_edges = QCheckBox("Snap window to screen edges")
        self.chk_snap_edges.setChecked(bool(self.config.get("snap_to_edges", True)))
        ul.addRow("Edge Snap:", self.chk_snap_edges)

        layout.addWidget(ui_group)

        # Startup Settings
        startup_group = QGroupBox("System")
        sl = QVBoxLayout(startup_group)

        self.chk_autostart = QCheckBox("Start with Windows")
        self.chk_autostart.setChecked(is_enabled())
        sl.addWidget(self.chk_autostart)

        layout.addWidget(startup_group)
        layout.addStretch()

        # Dialog Buttons
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.accepted.connect(self.save_and_accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

        apply_dialog_style(self, self.config)
        self.adjustSize()

    def _on_auto_size_toggled(self, checked: bool) -> None:
        self.spin_win_w.setEnabled(not checked)
        self.spin_win_h.setEnabled(not checked)

    @staticmethod
    def _resolve_weight_key(weight_val: object) -> str:
        target = resolve_font_weight(weight_val)
        for key, _, value in FONT_WEIGHT_OPTIONS:
            if value == target:
                return key
        return "normal"

    def _update_color_preview(self):
        self.lbl_color_preview.setStyleSheet(
            f"background-color: {self.current_color}; "
            f"border: 1px solid rgba(255, 255, 255, 0.35); border-radius: 4px;"
        )

    def on_color_pick(self):
        size_px = resolve_font_size(self.config)
        base_weight = resolve_font_weight(self.config.get("font_weight", "normal"))
        dlg = QColorDialog(QColor(self.current_color), self)
        dlg.setWindowTitle("Select Background")
        dlg.setFont(create_font(size_px, base_weight))
        if dlg.exec() == QDialog.DialogCode.Accepted:
            col = dlg.selectedColor()
            if col.isValid():
                self.current_color = col.name()
                self._update_color_preview()

    def save_and_accept(self):
        if self.chk_auto_size.isChecked():
            win_w, win_h = None, None
        else:
            win_w, win_h = self.spin_win_w.value(), self.spin_win_h.value()

        self.config.set_many(
            {
                "refresh_interval": self.spin_refresh.value(),
                "bg_opacity": round(self.slider_opacity.value() / 100.0, 2),
                "bg_color": self.current_color,
                "font_size": self.spin_font_size.value(),
                "font_weight": self.combo_font_weight.currentData() or "normal",
                "window_width": win_w,
                "window_height": win_h,
                "snap_to_edges": self.chk_snap_edges.isChecked(),
            }
        )

        if self.chk_autostart.isChecked():
            enable()
        else:
            disable()

        self.accept()
