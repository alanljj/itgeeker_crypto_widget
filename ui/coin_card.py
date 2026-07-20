from PySide6.QtWidgets import QWidget, QLabel, QHBoxLayout, QVBoxLayout, QFrame, QSizePolicy
from PySide6.QtGui import QPainter, QColor, QPen, QPainterPath, QLinearGradient, QFont
from PySide6.QtCore import Qt, QRect

class SparklineWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.points = []
        self.change = 0
        self.setMinimumHeight(50)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_data(self, points, change):
        self.points = points
        self.change = change
        self.update()

    def paintEvent(self, event):
        if not self.points or len(self.points) < 2:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        color = QColor("#ff3333") if self.change >= 0 else QColor("#00ff66")
        color_fill = QColor(color)
        color_fill.setAlpha(60)

        path = QPainterPath()
        w, h = self.width(), self.height()
        
        min_p = min(self.points)
        max_p = max(self.points)
        diff = max_p - min_p if max_p != min_p else 1

        step_x = w / (len(self.points) - 1)
        
        def get_y(val):
            return 5 + (h - 10) * (1 - (val - min_p) / diff)

        y0 = get_y(self.points[0])
        path.moveTo(0, y0)
        for i, val in enumerate(self.points[1:], 1):
            path.lineTo(i * step_x, get_y(val))

        pen_dotted = QPen(color, 1)
        pen_dotted.setStyle(Qt.DotLine)
        painter.setPen(pen_dotted)
        painter.drawLine(0, int(y0), int(w), int(y0))

        pen = QPen(color, 2)
        painter.setPen(pen)
        painter.drawPath(path)

        path.lineTo(w, h)
        path.lineTo(0, h)
        path.closeSubpath()
        
        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0, color_fill)
        grad.setColorAt(1, QColor(0, 0, 0, 0))
        
        painter.setPen(Qt.NoPen)
        painter.setBrush(grad)
        painter.drawPath(path)

class CoinCard(QFrame):
    def __init__(self, symbol, name, parent=None):
        super().__init__(parent)
        self.symbol = symbol
        self.name = name
        self.cur_mode = "USD" # USD or RMB
        
        self.setFixedSize(160, 160)
        self.setObjectName("CoinCard")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 5)
        layout.setSpacing(5)

        # Header
        header_layout = QHBoxLayout()
        # (A placeholder for the icon)
        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(20, 20)
        
        # Use initial letter for icon placeholder
        self.icon_lbl.setText(name[0] if name else "?")
        self.icon_lbl.setAlignment(Qt.AlignCenter)
        self.icon_lbl.setStyleSheet("background-color: #f7931a; color: white; border-radius: 10px; font-weight: bold;")
        
        self.title_lbl = QLabel(name)
        self.title_lbl.setStyleSheet("color: white; font-weight: bold; font-size: 14px;")
        
        header_layout.addWidget(self.icon_lbl)
        header_layout.addWidget(self.title_lbl)
        header_layout.addStretch()
        layout.addLayout(header_layout)

        # Mode and Change %
        mid_layout = QHBoxLayout()
        self.mode_lbl = QLabel(self.cur_mode)
        self.mode_lbl.setStyleSheet("background-color: #331111; color: #ff3333; border-radius: 4px; padding: 2px 4px; font-size: 10px;")
        self.change_lbl = QLabel("0.00%")
        self.change_lbl.setStyleSheet("color: #ff3333; font-weight: bold; font-size: 12px;")
        mid_layout.addWidget(self.mode_lbl)
        mid_layout.addStretch()
        mid_layout.addWidget(self.change_lbl)
        layout.addLayout(mid_layout)

        # Price
        self.price_lbl = QLabel("0.0")
        font = QFont()
        font.setPointSize(20)
        font.setBold(True)
        self.price_lbl.setFont(font)
        self.price_lbl.setStyleSheet("color: white;")
        layout.addWidget(self.price_lbl)

        layout.addStretch()

        # Sparkline
        self.sparkline = SparklineWidget()
        layout.addWidget(self.sparkline)

        self.setStyleSheet("""
            #CoinCard {
                background-color: rgba(20, 20, 30, 0.9);
                border-radius: 15px;
            }
        """)

    def update_data(self, price, rmb_price, change, sparkline, mode="USD"):
        self.cur_mode = mode
        self.sparkline.set_data(sparkline, change)
        
        color = "#ff3333" if change >= 0 else "#00ff66"
        bg_color = "#331111" if change >= 0 else "#113311"
        sign = "+" if change > 0 else ""
        
        self.change_lbl.setText(f"{sign}{change:.2f}%")
        self.change_lbl.setStyleSheet(f"color: {color}; font-weight: bold; font-size: 12px;")
        
        self.mode_lbl.setText(self.cur_mode)
        self.mode_lbl.setStyleSheet(f"background-color: {bg_color}; color: {color}; border-radius: 4px; padding: 2px 4px; font-size: 10px;")

        display_price = price if mode == "USD" else rmb_price
        
        # Trim decimals if large number
        if display_price > 1000:
            price_text = f"{display_price:,.1f}"
        else:
            price_text = f"{display_price:.4g}"

        self.price_lbl.setText(price_text)
