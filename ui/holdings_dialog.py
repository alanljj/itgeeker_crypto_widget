from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QPushButton,
    QHeaderView,
    QComboBox,
    QDoubleSpinBox,
    QCheckBox,
    QWidget,
    QAbstractItemView,
    QMessageBox,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
import requests

from core.config import resolve_emphasized_font_weight, resolve_font_size
from ui.ui_style import apply_dialog_style, apply_messagebox_style, create_font


class HoldingsDialog(QDialog):
    coins_changed = Signal()

    def __init__(self, holdings_manager, config_manager, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Manage Holdings")

        self.manager = holdings_manager
        self.config = config_manager
        self.current_prices = {}

        fs = resolve_font_size(self.config)
        self.resize(max(750, round(fs * 54)), max(500, round(fs * 34)))

        layout = QVBoxLayout(self)

        self.summary_label = QLabel()
        self.summary_label.setStyleSheet("padding: 5px;")
        layout.addWidget(self.summary_label)

        self.table = QTableWidget(0, 10)
        self.table.setHorizontalHeaderLabels(
            [
                "Symbol",
                "Amount",
                "Avg Cost",
                "Current Price",
                "Market Value",
                "P/L",
                "P/L %",
                "Today P/L",
                "Today P/L %",
                "Weight %",
            ]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setAlternatingRowColors(True)
        # 整行高亮选中
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        btn_add = QPushButton("Add Holding")
        btn_add.clicked.connect(self.on_add)
        btn_edit = QPushButton("Edit Holding")
        btn_edit.clicked.connect(self.on_edit)
        btn_remove = QPushButton("Remove Holding")
        btn_remove.clicked.connect(self.on_remove)
        btn_refresh = QPushButton("Refresh Prices")
        btn_refresh.clicked.connect(self.load_data)
        btn_save = QPushButton("Save && Close")
        btn_save.clicked.connect(self.on_save)

        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_edit)
        btn_layout.addWidget(btn_remove)
        btn_layout.addWidget(btn_refresh)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_save)
        layout.addLayout(btn_layout)

        apply_dialog_style(self, self.config)
        bold_weight = resolve_emphasized_font_weight(
            self.config.get("font_weight", "normal")
        )
        self.summary_label.setFont(create_font(fs, bold_weight))

        self.load_data()

    def load_data(self):
        try:
            resp = requests.get(
                "https://api.binance.com/api/v3/ticker/24hr", timeout=10
            )
            self.current_prices = {}
            if resp.status_code == 200:
                tickers = resp.json()
                for t in tickers:
                    sym = t.get("symbol", "")
                    self.current_prices[sym] = float(t.get("lastPrice", 0))
        except:
            pass

        data = self.manager.load()
        holdings = self.config.get("coins")

        self.table.setRowCount(0)

        total_market_value = 0.0
        total_cost = 0.0
        total_today_pnl = 0.0

        for coin in holdings:
            sym = coin["symbol"]
            hold = data.get(sym, {})
            amount = hold.get("amount", 0.0)
            cost = hold.get("cost", 0.0)
            current_price = self.current_prices.get(sym, 0.0)

            market_value = amount * current_price
            total_cost += cost
            total_market_value += market_value

            row = self.table.rowCount()
            self.table.insertRow(row)

            item_sym = QTableWidgetItem(sym)
            item_sym.setFlags(item_sym.flags() ^ Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, 0, item_sym)

            self.table.setItem(row, 1, QTableWidgetItem(f"{amount:.8f}"))
            self.table.setItem(row, 2, QTableWidgetItem(f"{cost:.2f}"))
            self.table.setItem(row, 3, QTableWidgetItem(f"{current_price:.4f}"))
            self.table.setItem(row, 4, QTableWidgetItem(f"{market_value:.2f}"))

            pl = market_value - cost
            pl_pct = (pl / cost * 100) if cost > 0 else 0
            self.table.setItem(row, 5, QTableWidgetItem(f"{pl:.2f}"))
            self.table.setItem(row, 6, QTableWidgetItem(f"{pl_pct:.2f}%"))

            today_pl = 0
            today_pl_pct = 0
            self.table.setItem(row, 7, QTableWidgetItem(f"{today_pl:.2f}"))
            self.table.setItem(row, 8, QTableWidgetItem(f"{today_pl_pct:.2f}%"))

            weight = (
                (market_value / total_market_value * 100)
                if total_market_value > 0
                else 0
            )
            self.table.setItem(row, 9, QTableWidgetItem(f"{weight:.2f}%"))

            total_today_pnl += today_pl

        total_pl = total_market_value - total_cost
        total_pl_pct = (total_pl / total_cost * 100) if total_cost > 0 else 0

        self.summary_label.setText(
            f"Total Market Value: ${total_market_value:.2f} | Total Cost: ${total_cost:.2f} | "
            f"Total P/L: ${total_pl:.2f} ({total_pl_pct:.2f}%) | Today P/L: ${total_today_pnl:.2f}"
        )

    def on_add(self):
        top_coins = self.config.fetch_top_coins(20)
        if not top_coins:
            top_coins = [{"symbol": "BTCUSDT", "name": "Bitcoin"}]

        add_dialog = QDialog(self)
        add_dialog.setWindowTitle("Add Holding")
        fs = resolve_font_size(self.config)
        add_dialog.setMinimumWidth(max(380, round(fs * 26)))
        dl = QVBoxLayout(add_dialog)

        dl.addWidget(QLabel("Select Coin:"))
        coin_combo = QComboBox()
        existing = set()
        for c in self.config.get("coins") or []:
            existing.add(c.get("symbol", ""))
        for coin in top_coins:
            if coin["symbol"] not in existing:
                coin_combo.addItem(f"{coin['name']} ({coin['symbol']})", coin["symbol"])
        dl.addWidget(coin_combo)

        dl.addWidget(QLabel("Amount Owned:"))
        amount_input = QDoubleSpinBox()
        amount_input.setRange(0, 1e15)
        amount_input.setDecimals(8)
        dl.addWidget(amount_input)

        dl.addWidget(QLabel("Average Cost (USDT):"))
        cost_input = QDoubleSpinBox()
        cost_input.setRange(0, 1e15)
        cost_input.setDecimals(8)
        dl.addWidget(cost_input)

        show_widget_check = QCheckBox("Show in widget")
        show_widget_check.setChecked(True)
        dl.addWidget(show_widget_check)

        btn_h = QHBoxLayout()
        btn_ok = QPushButton("Add")
        btn_cancel = QPushButton("Cancel")
        btn_h.addWidget(btn_ok)
        btn_h.addWidget(btn_cancel)
        dl.addLayout(btn_h)

        btn_ok.clicked.connect(add_dialog.accept)
        btn_cancel.clicked.connect(add_dialog.reject)

        apply_dialog_style(add_dialog, self.config)
        add_dialog.adjustSize()

        if add_dialog.exec() == QDialog.DialogCode.Accepted:
            sym = coin_combo.currentData()
            amt = amount_input.value()
            cost = cost_input.value()
            show_widget = show_widget_check.isChecked()

            coin_name = coin_combo.currentText().split(" (")[0]
            existing_coins = self.config.get("coins") or []
            if not any(c["symbol"] == sym for c in existing_coins):
                self.config.add_coin(sym, coin_name)

            if show_widget:
                visible = self.config.get("visible_coins") or []
                if sym not in visible:
                    visible.append(sym)
                    self.config.set("visible_coins", visible)
                    self.coins_changed.emit()
            else:
                visible = self.config.get("visible_coins") or []
                if sym in visible:
                    visible.remove(sym)
                    self.config.set("visible_coins", visible)
                    self.coins_changed.emit()

            self._update_holding(sym, amt, cost)
            self.load_data()

    def on_edit(self):
        row = self.table.currentRow()
        if row < 0:
            return

        sym = self.table.item(row, 0).text()
        hold_data = self.manager.load()
        hold = hold_data.get(sym, {"amount": 0.0, "cost": 0.0})

        visible = self.config.get("visible_coins") or []
        is_shown = sym in visible

        edit_dialog = QDialog(self)
        edit_dialog.setWindowTitle(f"Edit {sym}")
        fs = resolve_font_size(self.config)
        edit_dialog.setMinimumWidth(max(340, round(fs * 24)))
        dl = QVBoxLayout(edit_dialog)

        dl.addWidget(QLabel("Amount Owned:"))
        amount_input = QDoubleSpinBox()
        amount_input.setRange(0, 1e15)
        amount_input.setDecimals(8)
        amount_input.setValue(hold.get("amount", 0.0))
        dl.addWidget(amount_input)

        dl.addWidget(QLabel("Average Cost (USDT):"))
        cost_input = QDoubleSpinBox()
        cost_input.setRange(0, 1e15)
        cost_input.setDecimals(8)
        cost_input.setValue(hold.get("cost", 0.0))
        dl.addWidget(cost_input)

        show_widget_check = QCheckBox("Show in widget")
        show_widget_check.setChecked(is_shown)
        dl.addWidget(show_widget_check)

        btn_h = QHBoxLayout()
        btn_ok = QPushButton("Save")
        btn_cancel = QPushButton("Cancel")
        btn_h.addWidget(btn_ok)
        btn_h.addWidget(btn_cancel)
        dl.addLayout(btn_h)

        btn_ok.clicked.connect(edit_dialog.accept)
        btn_cancel.clicked.connect(edit_dialog.reject)

        apply_dialog_style(edit_dialog, self.config)
        edit_dialog.adjustSize()

        if edit_dialog.exec() == QDialog.DialogCode.Accepted:
            self._update_holding(sym, amount_input.value(), cost_input.value())

            show_widget = show_widget_check.isChecked()
            visible = self.config.get("visible_coins") or []
            if show_widget and not is_shown:
                if sym not in visible:
                    visible.append(sym)
                    self.config.set("visible_coins", visible)
                    self.coins_changed.emit()
            elif not show_widget and is_shown:
                if sym in visible:
                    visible.remove(sym)
                    self.config.set("visible_coins", visible)
                    self.coins_changed.emit()

            self.load_data()

    def on_remove(self):
        row = self.table.currentRow()
        if row < 0:
            return

        sym = self.table.item(row, 0).text()

        # 确认弹窗
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Icon.Question)
        msg_box.setWindowTitle("Confirm Remove")
        msg_box.setText(
            f"Are you sure you want to remove <b>{sym}</b>?<br>"
            f"This will also remove it from the widget display."
        )
        msg_box.setTextFormat(Qt.TextFormat.RichText)
        msg_box.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        msg_box.setDefaultButton(QMessageBox.StandardButton.No)
        apply_messagebox_style(msg_box, self.config)
        if msg_box.exec() != QMessageBox.StandardButton.Yes:
            return

        # 从持仓数据中删除
        hold_data = self.manager.load()
        if sym in hold_data:
            del hold_data[sym]
            self.manager.save(hold_data)

        # 从 visible_coins 中移除
        visible = self.config.get("visible_coins") or []
        if sym in visible:
            visible.remove(sym)
            self.config.set("visible_coins", visible)

        # 从 coins 列表中彻底移除
        self.config.remove_coin(sym)

        # 通知主窗口重建
        self.coins_changed.emit()

        self.load_data()

    def _update_holding(self, sym, amount, cost):
        data = self.manager.load()
        data[sym] = {"amount": amount, "cost": cost}
        self.manager.save(data)

    def on_save(self):
        self.accept()
