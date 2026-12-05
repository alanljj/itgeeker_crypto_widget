import json
import os
from pathlib import Path
import requests


def get_user_config_dir():
    """Return the user-level config directory, creating it if needed."""
    config_dir = Path.home() / "itgeeker_widget_config"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir


# Font weight options: (config_key, display_label, CSS/Qt numeric weight)
FONT_WEIGHT_OPTIONS = [
    ("light", "Light (300)", 300),
    ("normal", "Normal (400)", 400),
    ("medium", "Medium (500)", 500),
    ("semibold", "SemiBold (600)", 600),
    ("bold", "Bold (700)", 700),
]

_FONT_WEIGHT_MAP = {key: value for key, _, value in FONT_WEIGHT_OPTIONS}


def _cfg_get(cfg, key, default=None):
    """Read a key from either a ConfigManager instance or a plain dict."""
    if cfg is None:
        return default
    if hasattr(cfg, "get"):
        val = cfg.get(key)
        return default if val is None else val
    return default


def resolve_font_size(cfg, default: int = 14) -> int:
    """Resolve and clamp configured font size (8..32 px)."""
    if isinstance(cfg, (int, float)):
        raw = cfg
    else:
        raw = _cfg_get(cfg, "font_size", default)
    try:
        size = int(raw)
    except (TypeError, ValueError):
        size = default
    return max(8, min(32, size))


def resolve_font_weight(weight_key: object) -> int:
    """Resolve configured font weight key or number to CSS/Qt weight (100..900)."""
    if isinstance(weight_key, int):
        return max(100, min(900, weight_key))
    if isinstance(weight_key, str):
        key = weight_key.strip().lower()
        if key in _FONT_WEIGHT_MAP:
            return _FONT_WEIGHT_MAP[key]
        if key.isdigit():
            return max(100, min(900, int(key)))
    return 400


def resolve_emphasized_font_weight(weight_key: object) -> int:
    """Compute emphasized weight for titles/prices relative to base weight."""
    base = resolve_font_weight(weight_key)
    if base <= 300:
        return 400
    if base <= 600:
        return 700
    return min(900, base + 100)


def resolve_bg_opacity(cfg, default: float = 0.85) -> float:
    """Resolve background opacity as a float in [0.1, 1.0]."""
    raw = _cfg_get(cfg, "bg_opacity", default)
    try:
        val = float(raw)
    except (TypeError, ValueError):
        val = default
    if val > 1.0:
        # Support 0..100 or 0..255 style values defensively
        val = val / 255.0 if val > 100.0 else val / 100.0
    return max(0.1, min(1.0, val))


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
            "font_weight": "normal",
            "alerts": [],
            "top_coins_cache": [],
            "window_x": 100,
            "window_y": 100,
            "window_width": None,
            "window_height": None,
            "window_monitor_id": None,
            "window_monitor_name": None,
            "window_rel_x": None,
            "window_rel_y": None,
            "always_on_top": False,
            "snap_to_edges": True,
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

    def get(self, key, default=None):
        return self.config.get(key, default)

    def set(self, key, value):
        self.config[key] = value
        self.save()

    def set_many(self, updates: dict):
        """Update multiple config keys and persist once."""
        self.config.update(updates)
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
