# MEMORY.md - Long-term Memory

## Project: ITGeeker Crypto Widget
- **Type**: PySide6 desktop widget for crypto price tracking
- **Stack**: Python, PySide6, Binance API
- **Key files**: `main.py`, `core/config.py`, `core/csv_manager.py`, `core/data_fetcher.py`, `ui/main_window.py`

## Architecture Decisions
- **Config location** (2026-04-10): Moved from project directory to `~/itgeeker_widget_config/config_crypto.json`. Added `get_user_config_dir()` in `core/config.py`. Holdings CSV also moved to same dir as `holdings_crypto.csv`. Auto-migration from old project-level files on first run.
- All widgets in the `geeker_*` family share the same `~/itgeeker_widget_config/` directory.

## User Preferences
- Config files should be stored in user home directory, not in the project directory
