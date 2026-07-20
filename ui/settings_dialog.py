from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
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


class SettingsDialog(QDialog):
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.resize(350, 300)
        self.config = config_manager

        layout = QVBoxLayout(self)

        # Data Refresh Settings
        refresh_group = QGroupBox("Data Refresh")
        rl = QVBoxLayout(refresh_group)

        refresh_h = QHBoxLayout()
        refresh_h.addWidget(QLabel("Refresh Interval:"))
        self.spin_refresh = QSpinBox()
        self.spin_refresh.setRange(1, 300)
        self.spin_refresh.setValue(self.config.get("refresh_interval"))
        self.spin_refresh.setSuffix(" sec")
        refresh_h.addWidget(self.spin_refresh)
        rl.addLayout(refresh_h)

        layout.addWidget(refresh_group)

        # UI Settings
        ui_group = QGroupBox("UI Appearance")
        ul = QVBoxLayout(ui_group)

        # Opacity
        op_h = QHBoxLayout()
        op_h.addWidget(QLabel("Opacity:"))
        self.slider_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_opacity.setRange(10, 100)
        self.slider_opacity.setValue(int(self.config.get("bg_opacity") * 100))
        op_h.addWidget(self.slider_opacity)
        ul.addLayout(op_h)

        # Background Color
        bg_h = QHBoxLayout()
        self.btn_color = QPushButton("Set Background Color")
        self.btn_color.clicked.connect(self.on_color_pick)
        self.current_color = self.config.get("bg_color")
        self.lbl_color_preview = QLabel()
        self.lbl_color_preview.setFixedSize(20, 20)
        self.lbl_color_preview.setStyleSheet(
            f"background-color: {self.current_color}; border: 1px solid gray;"
        )

        bg_h.addWidget(self.btn_color)
        bg_h.addWidget(self.lbl_color_preview)
        bg_h.addStretch()
        ul.addLayout(bg_h)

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

    def on_color_pick(self):
        col = QColorDialog.getColor(
            QColor(self.current_color), self, "Select Background"
        )
        if col.isValid():
            self.current_color = col.name()
            self.lbl_color_preview.setStyleSheet(
                f"background-color: {self.current_color}; border: 1px solid gray;"
            )

    def save_and_accept(self):
        self.config.set("refresh_interval", self.spin_refresh.value())
        self.config.set("bg_opacity", self.slider_opacity.value() / 100.0)
        self.config.set("bg_color", self.current_color)

        if self.chk_autostart.isChecked():
            enable()
        else:
            disable()

        self.accept()
