import json
import os
from pathlib import Path
import requests


def get_user_config_dir():
    """Return the user-level config directory, creating it if needed."""
    config_dir = Path.home() / "itgeeker_widget_config"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir


class ConfigManager:
    def __init__(self, config_path=None):
        if config_path is None:
            config_path = get_user_config_dir() / "config_crypto.json"
        else:
            config_path = Path(config_path)
        self.config_path = str(config_path)
        self.default_config = {
            "coins": [
                {"symbol": "BTCUSDT", "name": "Bitcoin"},
                {"symbol": "ETHUSDT", "name": "Ethereum"},
                {"symbol": "BNBUSDT", "name": "BNB"},
            ],
            "refresh_interval": 60,
            "bg_opacity": 0.85,
            "bg_color": "#121212",
            "font_size": 14,
            "alerts": [],
            "top_coins_cache": [],
            "window_x": 100,
            "window_y": 100,
            "visible_coins": [],
        }
        self.config = self._migrate_and_load()

    def _migrate_and_load(self):
        """Migrate config from project directory to user config dir if needed."""
        project_config = Path(__file__).resolve().parent.parent / "config.json"
        target_config = Path(self.config_path)

        # If old project-level config exists but new location doesn't, migrate
        if project_config.exists() and not target_config.exists():
            try:
                import shutil
                target_config.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(project_config), str(target_config))
                print(f"Migrated config from {project_config} to {target_config}")
            except Exception as e:
                print(f"Failed to migrate config: {e}")

        return self.load()

    def load(self):
        if not os.path.exists(self.config_path):
            self.save(self.default_config)
            return self.default_config.copy()
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
                # Merge with defaults for any missing keys
                for k, v in self.default_config.items():
                    if k not in config:
                        config[k] = v
                return config
        except Exception as e:
            print(f"Error loading config: {e}")
            return self.default_config.copy()

    def save(self, config=None):
        if config is not None:
            self.config = config
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=4)

    def get(self, key):
        return self.config.get(key)

    def set(self, key, value):
        self.config[key] = value
        self.save()

    def add_coin(self, symbol, name):
        coins = self.get("coins")
        if not any(c.get("symbol") == symbol for c in coins):
            coins.append({"symbol": symbol, "name": name})
            self.save()

    def remove_coin(self, symbol):
        coins = self.get("coins")
        coins = [c for c in coins if c.get("symbol") != symbol]
        self.set("coins", coins)

    def fetch_top_coins(self, limit=20):
        try:
            resp = requests.get(
                "https://api.binance.com/api/v3/ticker/24hr", timeout=10
            )
            if resp.status_code == 200:
                tickers = resp.json()
                usdt_pairs = []
                for t in tickers:
                    symbol = t.get("symbol", "")
                    if (
                        symbol.endswith("USDT")
                        and not symbol.endswith("UPUSDT")
                        and not symbol.endswith("DOWNUSDT")
                    ):
                        if "USDC" not in symbol and "USDD" not in symbol:
                            usdt_pairs.append(
                                {
                                    "symbol": symbol,
                                    "name": symbol.replace("USDT", ""),
                                    "volume": float(t.get("quoteVolume", 0)),
                                }
                            )
                usdt_pairs.sort(key=lambda x: x["volume"], reverse=True)
                top = usdt_pairs[:limit]
                self.set("top_coins_cache", top)
                return top
        except Exception as e:
            print(f"Error fetching top coins: {e}")
        return self.get("top_coins_cache") or []
