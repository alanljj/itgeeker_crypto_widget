# Development of a Custom Crypto Widget using PySide6

## Overview

Based on the [attached reference image](/d:/git_geeker/geeker_dev/python_dev/py_fin/crypto_coin_widget_antigravity), the objective is to build a sleek, Windows desktop widget that monitors cryptocurrency prices in real-time. It will be built from scratch using Python and `PySide6`, incorporating custom components, styling, and background transparency settings.

### Key Goals & Features
1. **Dynamic Coin List**: Supports adding/removing coins (e.g., Bitcoin, Ethereum, BNB, USDT, FDUSD).
2. **Pricing**: Display quotes in both USD and RMB (CNY).
3. **UI Customization**: Right-click menu for 'Always on Top', with configurable transparency & background color.
4. **App Branding**: A single designed application icon for both the taskbar and the system tray.
5. **Layout Matching**: A card-style design similar to the provided reference demonstrating real-time price, 24h change %, and mini-charts (sparklines).
6. **Alerts**: Price change alerts with Windows Desktop Notifications.
7. **Holdings Management**: Import and export personal holdings data via CSV.
8. **Settings**: Centralized configuration panel (Refresh Rate, Font Sizes).
9. **Tray Mode**: System tray integration + minimize to tray functionality.

## Proposed Architecture

### 1. Project Structure
The project will be organized into the following structure inside `d:\git_geeker\geeker_dev\python_dev\py_fin\crypto_coin_widget_antigravity`:

- `main.py` - Application entry point.
- `ui/`
  - `main_window.py` - Main widget layout anchoring the active cards.
  - `coin_card.py` - A custom widget mimicking the reference image (Icon, Name, Price, Change %, Mini-Chart).
  - `settings_dialog.py` - Settings UI for configurations and adding/deleting coins.
  - `holdings_dialog.py` - Dedicated view/handler for the CSV Import/Export feature.
- `core/`
  - `api_manager.py` - Handles threading `QThread` and requests to fetch real-time data & sparklines.
  - `config.py` - Handles `.json` serialization of user settings (coins list, refresh interval, bounds, UI preferences).
  - `csv_manager.py` - CSV operations.
- `assets/`
  - `app_icon.png` - The custom generated application icon.
- `requirements.txt` - Project dependencies (PySide6, requests).

### 2. Data Provider & API
For robustness without requiring complex API keys:
- **Crypto Prices & Sparklines**: We will utilize the public **Binance API**. 
  - `GET /api/v3/ticker/24hr` for instantaneous 24-hr percentage change and latest price.
  - `GET /api/v3/klines` for fetching the recent candles to draw the responsive sparkline.
- **RMB (CNY) Exchange Rate**: We can fetch the live USD-CNY exchange rate via a lightweight public finance API (e.g., Sina finance) and dynamically calculate the RMB equivalent for the user interface.

### 3. UI Implementation Details
- **Coin Cards**: We will use custom painted widgets (`paintEvent`) or `QtCharts` / `QPainter` within PySide6 to render the smooth gradient under the sparklines.
- **Window Behaviors**: By overriding the default flags (`Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint`), applying `setAttribute(Qt.WA_TranslucentBackground)` and handling custom mouse events (`mousePressEvent`, `mouseMoveEvent`), we achieve the fluid drag capability and custom window shape capabilities.
- **Notifiers**: `QSystemTrayIcon` has a built-in `showMessage` method which beautifully utilizes standard Windows Toast Notifications natively.

## User Review Required

> [!CAUTION]
> **API Selection**
> I am proposing to use the Binance API (`api.binance.com`) for crypto prices as it is stable, free, and does not require an API key for basic endpoint usage. Does this work for you, or do you have a preferred data source (e.g., OKX, CoinGecko)? 

> [!TIP]
> **App Icon Design**
> I've generated a sleek, modern, neon-futuristic crypto icon and saved it to the project files. We will use this shared icon for the taskbar and system tray. Let me know if you would like me to modify its theme. You can see it here: ![generated icon](C:\Users\alanl\.gemini\antigravity\brain\32ef7c4e-8044-401d-8b49-b2c8f55be7c1\crypto_app_icon_1774947235547.png) 

## Verification Plan

### Automated/Unit Verification
- Test all API endpoint connections (`Binance` + Exchange rate).
- Dry-run validation of reading/writing settings and handling malformed CSV inputs for holdings.

### Manual Verification
- Will ask you to run the widget locally (`python main.py`) to confirm:
  - Frameless resizing and dragging are smooth.
  - Transparency controls function correctly.
  - Price/Chart visually match the aesthetic standard you attached.
  - Add/Remove coin flows work perfectly.
  - Pushed simulated price alerts trigger valid Windows Desktop notifications.
