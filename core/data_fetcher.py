import json
import time
import requests
from PySide6.QtCore import QThread, Signal

class DataFetcher(QThread):
    data_updated = Signal(dict) # {symbol: {'price': 123, 'change': -1.2, 'rmb_price': 800, 'sparkline': [1,2,3...]}}
    error_occurred = Signal(str)

    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config = config_manager
        self._is_running = True
        self.usdcny = 7.20 # Fallback rate
        self.sparklines_cache = {}
        self.last_sparkline_fetch = 0

    def run(self):
        while self._is_running:
            try:
                self.fetch_usdcny()
                self.fetch_crypto_data()
            except Exception as e:
                self.error_occurred.emit(str(e))
                
            # Sleep based on config, but check self._is_running frequently
            interval = self.config.get("refresh_interval")
            for _ in range(max(1, int(interval * 10))):
                if not self._is_running:
                    break
                time.sleep(0.1)

    def stop(self):
        self._is_running = False
        self.wait()

    def fetch_usdcny(self):
        try:
            # We fetch from Sina Finance. If it fails, keep the last known rate.
            headers = {"Referer": "https://finance.sina.com.cn"}
            resp = requests.get("https://hq.sinajs.cn/list=fx_susdcny", headers=headers, timeout=5)
            if resp.status_code == 200:
                data = resp.text.split(",")
                if len(data) > 8:
                    self.usdcny = float(data[1])
        except Exception:
            pass

    def fetch_crypto_data(self):
        symbols = [c["symbol"] for c in self.config.get("coins")]
        if not symbols:
            return

        binance_symbols = [s for s in symbols if s != "USDT"]
        tickers = []

        if binance_symbols:
            # Fetch 24hr ticker
            url_ticker = "https://data-api.binance.vision/api/v3/ticker/24hr"
            params = {"symbols": json.dumps(binance_symbols).replace(" ", "")}
            resp = requests.get(url_ticker, params=params, timeout=10)
            
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict):
                    tickers = [data]
                else:
                    tickers = data
        
        # Determine if we should refresh sparklines (every 5 minutes or missing)
        now = time.time()
        should_fetch_sparklines = (now - self.last_sparkline_fetch > 300)
        if should_fetch_sparklines:
            self.last_sparkline_fetch = now

        result = {}

        for t in tickers:
            symbol = t["symbol"]
            price = float(t["lastPrice"])
            change = float(t["priceChangePercent"])
            rmb_price = price * self.usdcny

            # Fetch sparklines
            if should_fetch_sparklines or symbol not in self.sparklines_cache:
                sparkline = self.fetch_sparkline(symbol)
                self.sparklines_cache[symbol] = sparkline
            
            result[symbol] = {
                "price": price,
                "change": change,
                "rmb_price": rmb_price,
                "sparkline": self.sparklines_cache.get(symbol, [])
            }

        if "USDT" in symbols:
            result["USDT"] = {
                "price": 1.0,
                "change": 0.0,
                "rmb_price": self.usdcny,
                "sparkline": [1.0] * 24
            }

        self.data_updated.emit(result)

    def fetch_sparkline(self, symbol):
        if symbol == "USDT":
            return [1.0] * 24

        # Fetch last 24 hours of 1h candles
        url = "https://data-api.binance.vision/api/v3/uiKlines"
        params = {"symbol": symbol, "interval": "1h", "limit": 24}
        try:
            resp = requests.get(url, params=params, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                # Close price is index 4
                return [float(candle[4]) for candle in data]
        except Exception:
            pass
        return []
