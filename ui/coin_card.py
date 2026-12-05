from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QHBoxLayout,
    QVBoxLayout,
    QFrame,
    QSizePolicy,
)
from PySide6.QtGui import (
    QPainter,
    QColor,
    QPen,
    QPainterPath,
    QLinearGradient,
    QFontMetrics,
)
from PySide6.QtCore import Qt, QSize

from core.config import (
    resolve_emphasized_font_weight,
    resolve_font_size,
    resolve_font_weight,
)
from ui.ui_style import create_font


class SparklineWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.points = []
        self.change = 0
        self.setMinimumHeight(20)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)

    def set_data(self, points, change):
        self.points = points
        self.change = change
        self.update()

    def paintEvent(self, event):
        if not self.points or len(self.points) < 2:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        color = QColor("#ff3333") if self.change >= 0 else QColor("#00ff66")
        color_fill = QColor(color)
        color_fill.setAlpha(60)

        path = QPainterPath()
        w, h = self.width(), self.height()
        if w <= 1 or h <= 1:
            return

        min_p = min(self.points)
        max_p = max(self.points)
        diff = max_p - min_p if max_p != min_p else 1

        step_x = w / (len(self.points) - 1)
        pad_y = max(3.0, min(8.0, h * 0.1))

        def get_y(val):
            return pad_y + (h - 2.0 * pad_y) * (1 - (val - min_p) / diff)

        y0 = get_y(self.points[0])
        path.moveTo(0, y0)
        for i, val in enumerate(self.points[1:], 1):
            path.lineTo(i * step_x, get_y(val))

        pen_dotted = QPen(color, 1)
        pen_dotted.setStyle(Qt.PenStyle.DotLine)
        painter.setPen(pen_dotted)
        painter.drawLine(0, int(y0), int(w), int(y0))

        pen_w = max(1.5, min(3.5, h / 24.0))
        pen = QPen(color, pen_w)
        painter.setPen(pen)
        painter.drawPath(path)

        path.lineTo(w, h)
        path.lineTo(0, h)
        path.closeSubpath()

        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0, color_fill)
        grad.setColorAt(1, QColor(0, 0, 0, 0))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad)
        painter.drawPath(path)


class CoinCard(QFrame):
    def __init__(
        self,
        symbol,
        name,
        font_size: int = 14,
        font_weight: object = "normal",
        parent=None,
    ):
        super().__init__(parent)
        self.symbol = symbol
        self.name = name
        self.cur_mode = "USD"  # USD or RMB
        self.cur_change = 0.0
        self._font_size = resolve_font_size(font_size)
        self._font_weight = font_weight
        self._last_layout_state = None

        self.setObjectName("CoinCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(14, 12, 14, 6)
        self._layout.setSpacing(4)

        # Header
        self._header_layout = QHBoxLayout()
        self._header_layout.setSpacing(6)

        self.icon_lbl = QLabel(name[0] if name else "?")
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_lbl.setMouseTracking(True)

        self.title_lbl = QLabel(name)
        self.title_lbl.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.title_lbl.setMinimumWidth(0)
        self.title_lbl.setMouseTracking(True)

        self._header_layout.addWidget(self.icon_lbl)
        self._header_layout.addWidget(self.title_lbl, 1)
        self._layout.addLayout(self._header_layout)

        # Mode and Change %
        self._mid_layout = QHBoxLayout()
        self._mid_layout.setSpacing(4)
        self.mode_lbl = QLabel(self.cur_mode)
        self.mode_lbl.setMouseTracking(True)
        self.change_lbl = QLabel("0.00%")
        self.change_lbl.setMouseTracking(True)
        self._mid_layout.addWidget(self.mode_lbl)
        self._mid_layout.addStretch()
        self._mid_layout.addWidget(self.change_lbl)
        self._layout.addLayout(self._mid_layout)

        # Price
        self.price_lbl = QLabel("0.0")
        self.price_lbl.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.price_lbl.setMinimumWidth(0)
        self.price_lbl.setStyleSheet("color: white;")
        self.price_lbl.setMouseTracking(True)
        self._layout.addWidget(self.price_lbl)

        # Sparkline fills remaining vertical space
        self.sparkline = SparklineWidget()
        self._layout.addWidget(self.sparkline, 1)

        self.setStyleSheet(
            """
            #CoinCard {
                background-color: rgba(20, 20, 30, 0.9);
                border-radius: 15px;
            }
            """
        )

        self.apply_appearance(self._font_size, self._font_weight)

    @staticmethod
    def calc_default_size(font_size: int = 14) -> tuple[int, int]:
        """Return default preferred card (width, height) scaled for font_size."""
        fs = resolve_font_size(font_size)
        side = max(110, round(160 * (fs / 14.0)))
        return side, side

    @staticmethod
    def calc_min_size(font_size: int = 14) -> tuple[int, int]:
        """Return minimum usable card (width, height) for font_size."""
        fs = resolve_font_size(font_size)
        side = max(96, round(105 * (0.5 + 0.5 * (fs / 14.0))))
        return side, side

    def sizeHint(self) -> QSize:
        w, h = self.calc_default_size(self._font_size)
        return QSize(w, h)

    def apply_appearance(self, font_size: int, font_weight: object) -> None:
        """Update configured base font size and weight and refresh layout."""
        self._font_size = resolve_font_size(font_size)
        self._font_weight = font_weight
        min_w, min_h = self.calc_min_size(self._font_size)
        self.setMinimumSize(min_w, min_h)
        self._last_layout_state = None
        self._update_responsive_metrics()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_responsive_metrics()

    def _fit_font_size(
        self, text: str, start_px: int, min_px: int, weight: int, max_width: int
    ) -> int:
        """Shrink pixel size if needed so text fits inside max_width."""
        if max_width <= 0 or not text:
            return max(min_px, start_px)
        px = max(min_px, start_px)
        fm = QFontMetrics(create_font(px, weight))
        text_w = fm.horizontalAdvance(text)
        if text_w > max_width:
            scaled = int(px * (max_width / text_w))
            px = max(min_px, min(px, scaled))
            while px > min_px:
                if QFontMetrics(create_font(px, weight)).horizontalAdvance(text) <= max_width:
                    break
                px -= 1
        return px

    def _update_badge_styles(self, icon_sz: int, mode_px: int) -> None:
        color = "#ff3333" if self.cur_change >= 0 else "#00ff66"
        bg_color = "#331111" if self.cur_change >= 0 else "#113311"

        icon_radius = max(4, icon_sz // 2)
        self.icon_lbl.setStyleSheet(
            f"background-color: #f7931a; color: white; border-radius: {icon_radius}px;"
        )
        self.title_lbl.setStyleSheet("color: white;")
        self.change_lbl.setStyleSheet(f"color: {color};")
        self.price_lbl.setStyleSheet("color: white;")

        pad_v = max(1, round(mode_px * 0.2))
        pad_h = max(3, round(mode_px * 0.4))
        badge_r = max(3, round(mode_px * 0.35))
        self.mode_lbl.setStyleSheet(
            f"background-color: {bg_color}; color: {color}; "
            f"border-radius: {badge_r}px; padding: {pad_v}px {pad_h}px;"
        )

    def _update_responsive_metrics(self) -> None:
        w = max(1, self.width())
        h = max(1, self.height())
        if w <= 1 or h <= 1:
            w, h = self.calc_default_size(self._font_size)

        price_text = self.price_lbl.text()
        change_text = self.change_lbl.text()
        state = (
            w,
            h,
            self._font_size,
            str(self._font_weight),
            price_text,
            change_text,
            self.cur_mode,
        )
        if state == self._last_layout_state:
            return
        self._last_layout_state = state

        base_weight = resolve_font_weight(self._font_weight)
        bold_weight = resolve_emphasized_font_weight(self._font_weight)

        ref_side = max(1.0, 160.0 * (self._font_size / 14.0))
        ratio = max(0.55, min(w / ref_side, h / ref_side))

        pad_h = max(6, min(28, round(w * 0.09)))
        pad_top = max(6, min(24, round(h * 0.08)))
        pad_bottom = max(4, min(14, round(h * 0.03)))
        spacing = max(2, min(12, round(h * 0.03)))
        header_gap = max(4, round(pad_h * 0.45))

        self._layout.setContentsMargins(pad_h, pad_top, pad_h, pad_bottom)
        self._layout.setSpacing(spacing)
        self._header_layout.setSpacing(header_gap)

        avail_w = max(24, w - 2 * pad_h)

        icon_sz = max(14, round(self._font_size * 1.45 * ratio))
        icon_sz = min(icon_sz, max(14, round(h * 0.20)))
        self.icon_lbl.setFixedSize(icon_sz, icon_sz)
        self.icon_lbl.setFont(create_font(max(8, round(icon_sz * 0.55)), bold_weight))

        mode_px = max(7, round(self._font_size * 0.72 * ratio))
        change_px = max(8, round(self._font_size * 0.86 * ratio))

        title_start = max(9, round(self._font_size * ratio))
        avail_title_w = max(20, avail_w - icon_sz - header_gap)
        title_px = self._fit_font_size(
            self.name, title_start, max(8, mode_px), bold_weight, avail_title_w
        )

        # Ensure mode + change fit side-by-side in mid row
        avail_mid_w = max(20, avail_w - 8)
        mode_w = QFontMetrics(create_font(mode_px, base_weight)).horizontalAdvance(
            self.cur_mode
        ) + max(8, round(mode_px * 0.9))
        change_px = self._fit_font_size(
            change_text,
            change_px,
            max(7, mode_px - 1),
            bold_weight,
            max(16, avail_mid_w - mode_w),
        )

        price_start = max(12, round(self._font_size * 1.85 * ratio))
        price_start = min(price_start, max(13, round(h * 0.30)))
        price_px = self._fit_font_size(
            price_text, price_start, max(9, mode_px), bold_weight, avail_w
        )

        self.title_lbl.setFont(create_font(title_px, bold_weight))
        self.mode_lbl.setFont(create_font(mode_px, base_weight))
        self.change_lbl.setFont(create_font(change_px, bold_weight))
        self.price_lbl.setFont(create_font(price_px, bold_weight))

        self._update_badge_styles(icon_sz, mode_px)

        spark_min_h = max(18, round(h * 0.24))
        self.sparkline.setMinimumHeight(spark_min_h)

    def update_data(self, price, rmb_price, change, sparkline, mode="USD"):
        self.cur_mode = mode
        self.cur_change = change
        self.sparkline.set_data(sparkline, change)

        sign = "+" if change > 0 else ""
        self.change_lbl.setText(f"{sign}{change:.2f}%")
        self.mode_lbl.setText(self.cur_mode)

        display_price = price if mode == "USD" else rmb_price
        if display_price > 1000:
            price_text = f"{display_price:,.1f}"
        else:
            price_text = f"{display_price:.4g}"

        self.price_lbl.setText(price_text)
        self._last_layout_state = None
        self._update_responsive_metrics()
