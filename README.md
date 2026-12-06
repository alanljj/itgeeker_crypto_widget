<div align="center">

# ITGeeker Crypto Widget

> 一款基于 Python + PySide6 的开源桌面加密货币行情小组件，把实时行情、24h 走势、持仓盈亏贴在你 Windows 桌面上。

[![License](https://img.shields.io/badge/license-MulanPSL--2.0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.4.0.0-green.svg)](version_info.txt)
[![Python](https://img.shields.io/badge/python-3.14+-blue.svg)](.python-version)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6.svg)]()
[![GUI](https://img.shields.io/badge/GUI-PySide6-41CD52.svg)]()
[![Build](https://img.shields.io/badge/build-PyInstaller-orange.svg)](build.py)

[🇨🇳 中文](./README.md) · [📦 Gitee](https://gitee.com/itgeeker/itgeeker_crypto_widget) · [📚 文档](./docs/README.md) · [🌐 作者主页](https://www.itgeeker.net)

</div>

---

## 📖 项目简介

**ITGeeker Crypto Widget** 是 [技术奇客 ITGeeker](https://www.itgeeker.net) 出品的一款面向 Windows 桌面的轻量级加密货币行情小组件。它**不是交易终端，也不是行情网页的简单封装**，而是把"看一眼就知道今天的关键数字"这件事，做到最顺手的位置——**你的桌面角落**。

> 💡 **痛点共鸣**：关注加密货币的人，工作两分钟就想掏手机看一眼；用网页看，又得开浏览器、找收藏夹、面对满屏图表。原本只想知道"现在多少钱、今天涨没涨"，结果像为了看天气，先打开了一间气象指挥中心。

**它能做什么**：把 BTC、ETH、BNB 等行情常驻在桌面边缘或副屏角落，像桌面时钟一样自然——抬眼即看、不打扰工作。配合 CSV 持仓管理与 Windows 原生通知提醒，做到"**无需主动盯盘，重要变化自然会进入视线**"。

**项目亮点**：

- ✨ **极简透明卡片**：无边框、半透明、圆角卡片，像"贴纸"一样浮在桌面。
- 💼 **隐私优先**：所有数据存本地 CSV/JSON，无登录、无埋点、无云端同步。
- 🔓 **完全开源**：完整 Python 源码 + PyInstaller 打包脚本，可审计、可改造、可商用。
- 🎯 **贴近桌面**：可拖拽、可置顶、可调节透明度，像系统组件一样嵌入工作流。

---

## ✨ 核心特性

| Emoji | 特性 | 简述 |
| :---: | :--- | :--- |
| 📊 | **实时行情卡片** | 每张卡片 160×160，包含币种名、当前价、24 小时涨跌幅、Sparkline 迷你走势 |
| 💱 | **USD/RMB 双币种** | 按币种符号自动显示美元或人民币价格，汇率基于新浪财经实时换算，含 USDT 稳定币特例 |
| 📈 | **24h Sparkline 自绘** | 最近 24 小时 1h K 线收盘价，Qt `QPainter` 自定义绘制，涨绿跌红 |
| 💰 | **CSV 持仓管理** | 维护持仓数量与平均成本，自动计算市值、盈亏金额、盈亏百分比、占比 |
| 🔔 | **价格预警通知** | 上下限阈值突破时，Windows 原生 Toast 推送，无需第三方依赖 |
| 🖥️ | **系统托盘常驻** | 关闭窗口不退出，右键菜单"显示/设置/持仓/置顶/退出" |
| 📌 | **可置顶 + 可拖拽** | 任意位置拖动；一键切换"始终在最前"，不被遮挡 |
| 🧲 | **贴边吸附 + 防拖出** | 拖动贴近屏幕边缘自动吸附贴合；窗口始终保留最小可见区域，无法被完全拖出屏幕 |
| 🎨 | **个性化外观** | 自定义背景色、透明度（10%–100%）、刷新间隔（1–300 秒） |
| 🚀 | **Top 20 热门币种** | 按 24h 成交量自动缓存 Binance 热门币列表，方便一键添加 |
| ⚡ | **开机自启** | 设置中勾选，自动写入 `HKEY_CURRENT_USER\...\Run` 注册表项 |
| 📦 | **一键打包 EXE** | 提供 `build.py` 打包脚本，自动归档旧版、单文件 EXE 发行，UPX 压缩、版本信息完整 |
| 🧵 | **异步数据线程** | `QThread` + Qt `Signal/Slot`，数据拉取与 UI 渲染完全解耦，不卡界面 |

---

## 🖼️ 效果演示

> 📌 **占位说明**：下方为桌面运行截图。

<div align="center">

![ITGeeker Crypto Widget 桌面效果](static/screenshot.png)

*BTC 主卡片 + USD/RMB 双币种模式 + Sparkline 24h 走势*

</div>

> 📸 更多截图（持仓管理、托盘菜单、Toast 通知、打包后 EXE 属性）请参考 [`ITGeekerCryptoWidget使用说明_2026-07-26.md`](ITGeekerCryptoWidget使用说明_2026-07-26.md)。

---

## 🚀 快速上手

### 1️⃣ 环境准备

| 项目 | 要求 |
| :--- | :--- |
| **操作系统** | Windows 10 / Windows 11（依赖 `winreg` 与系统托盘） |
| **Python** | **3.14+**（已通过 `.python-version` 锁定） |
| **Git** | 用于克隆仓库 |
| **磁盘空间** | 源码运行约 200 MB（含 `.venv`），打包后 EXE 约 30–50 MB |

> ⚠️ **平台提示**：macOS / Linux 理论上可运行 PySide6 部分，但自启动与托盘功能**仅在 Windows 上提供完整体验**。

### 2️⃣ 安装步骤

#### 方式 A：从源码运行（推荐开发者）

```bash
# 1. 克隆仓库
git clone https://gitee.com/itgeeker/itgeeker_crypto_widget.git
cd itgeeker_crypto_widget

# 2. 创建并激活虚拟环境
python -m venv .venv
.venv\Scripts\activate            # Windows PowerShell / CMD

# 3. 安装依赖
pip install PySide6 requests
```

#### 方式 B：直接使用预打包 EXE（推荐最终用户）

1. 进入 [`dist/`](dist/) 目录
2. 双击 `ITGeekerCryptoWidget.exe` 即可运行
3. 首次运行会在 `~/itgeeker_widget_config/` 生成配置文件

> 🍃 **打包说明**：EXE 已使用 PyInstaller + UPX 压缩，无控制台窗口（`console=False`），文件属性包含完整版本信息（v1.4.0.0）。

### 3️⃣ 使用示例

#### 启动应用

```bash
python main.py
```

启动后会自动完成以下动作：

1. 📁 在 `~/itgeeker_widget_config/` 下创建/迁移 `config_crypto.json` 与 `holdings_crypto.csv`
2. 💎 默认显示 BTC 一张卡片（首次可在设置中批量添加 ETH、BNB 等）
3. 🖥️ 主窗口出现在屏幕左上区域，可拖到任意位置
4. 🔔 系统托盘出现应用图标，关闭窗口后仍驻留

#### 常用操作快捷路径

| 你想做的事 | 操作路径 |
| :--- | :--- |
| 添加新币种 | 右键 → **Manage Holdings** → **Add Holding** |
| 修改刷新频率 | 右键 → **Settings** → **Refresh Interval** |
| 调节透明度 | 右键 → **Settings** → **Background Opacity** |
| 开关贴边吸附 | 右键 → **Settings** → **Edge Snap** |
| 开启开机自启 | 右键 → **Settings** → 勾选 **Start with Windows** |
| 设置价格预警 | 编辑 `config_crypto.json` 的 `alerts` 列表 |
| 一键退出 | 右键 → **Quit** |

---

## ⚙️ 配置说明

### 配置文件位置

首次运行后，项目内的 `config_crypto.json` 与 `holdings.csv` 会被**自动迁移**至用户目录：

```text
~/itgeeker_widget_config/
├── config_crypto.json    # 全局配置（币种、刷新间隔、外观、预警）
└── holdings_crypto.csv   # 持仓数据
```

### `config_crypto.json` 字段说明

```json
{
  "coins": [
    { "symbol": "BTCUSDT", "name": "Bitcoin" }
  ],
  "refresh_interval": 15,          // 刷新间隔（秒），建议 10–60
  "bg_opacity": 0.74,              // 背景透明度（0.10 – 1.00）
  "bg_color": "#121212",           // 背景色（HEX）
  "font_size": 14,                 // 字体大小
  "alerts": [                      // 价格预警
    { "symbol": "BTCUSDT", "upper": 70000, "lower": 58000 }
  ],
  "window_x": 100,                 // 主窗口 X 坐标（自动记忆）
  "window_y": 100,                 // 主窗口 Y 坐标（自动记忆）
  "visible_coins": ["BTCUSDT"]     // 当前显示的卡片
}
```

### 价格预警示例

```json
{
  "alerts": [
    { "symbol": "BTCUSDT", "upper": 70000, "lower": 58000 },
    { "symbol": "ETHUSDT", "upper": 4000,  "lower": 2800  }
  ]
}
```

---

## 🛠️ 项目结构

```text
itgeeker_crypto_widget/
├── main.py                       # 应用入口：装配 Config / Holdings / DataFetcher / MainWindow
├── build.py                      # 打包脚本：归档上一版 EXE + PyInstaller 构建
├── core/                         # 核心逻辑层
│   ├── data_fetcher.py           # QThread 异步拉取行情、汇率、Sparkline
│   ├── config.py                 # 配置管理器：默认配置、迁移、Top 币种缓存
│   ├── csv_manager.py            # CSV 持仓读写
│   ├── window_position.py        # 多显示器位置记忆、贴边吸附与防拖出校验
│   └── autostart.py              # Windows 注册表自启动开关
├── ui/                           # 界面层
│   ├── main_window.py            # 主窗口：拖拽、吸附、缩放、右键菜单、托盘
│   ├── coin_card.py              # 币种卡片 + Sparkline 自绘
│   ├── settings_dialog.py        # 刷新间隔 / 透明度 / 背景色 / 字号 / 窗口尺寸 / 开机自启
│   ├── holdings_dialog.py        # 10 列持仓表、添加 / 编辑 / 删除 / 刷新价格
│   └── ui_style.py               # 统一字体与暗色样式
├── docs/                         # 项目文档：更新日志、使用手册、博客文章
├── assets/
│   ├── app_icon.png              # 应用图标（任务栏 + 托盘共用）
│   └── app_icon.ico              # Windows 打包图标（多尺寸）
├── static/                       # 静态图片素材
│   └── screenshot.png            # 桌面效果截图（README 引用）
├── config_crypto.json            # 默认配置（首启动自动迁移至用户目录）
├── holdings.csv                  # 默认持仓文件
├── build.py                      # PyInstaller 打包脚本（自动归档旧版 EXE）
├── version_info.txt              # Windows 文件版本信息
├── pyproject.toml                # 项目元数据
├── LICENSE                       # 木兰宽松许可证，第2版
└── README.md                     # 你正在阅读的文档
```

---

## 🏗️ 自行打包 EXE

```bash
# 一键打包（自动归档上一版 EXE，再构建新版本）
uv run --extra build python build.py
# 或已安装 PyInstaller 时：python build.py
```

打包脚本自动完成：

1. 🗂️ 若 `dist/` 中存在上一版 `ITGeekerCryptoWidget.exe`，重命名归档为 `ITGeekerCryptoWidget_v{版本号}.exe`（如 `ITGeekerCryptoWidget_v1.4.0.0.exe`）。版本号优先读取旧 EXE 自身的文件版本（在 Windows 上），读不到时回退到上次构建记录/`version_info.txt`；同版本重复打包自动追加时间戳，不会互相覆盖。
2. 📦 调用 PyInstaller 构建新版本：默认使用等效命令行参数（自动使用 `assets/app_icon.ico`）；本地存在旧的 `ITGeekerCryptoWidget.spec` 时默认忽略，确需使用请加 `--spec`。
3. 🏷️ 构建成功后记录当前版本号，供下次归档命名。

不需要归档时可用 `python build.py --no-archive`。

打包产物：

- `dist/ITGeekerCryptoWidget.exe` —— 最新构建
- `dist/ITGeekerCryptoWidget_v*.exe` —— 历史版本归档
- `build/ITGeekerCryptoWidget/` —— 中间构建目录

打包产物特性：

- ✅ 单文件 EXE，UPX 压缩
- ✅ 包含版本信息（v1.4.0.0 / ITGeeker Crypto Widget）
- ✅ 应用图标注入（任务栏 + 托盘）
- ✅ 无控制台窗口（GUI 程序）

---

## 🧪 数据源说明

| 数据维度 | 提供方 | 用途 |
| :--- | :--- | :--- |
| 加密货币价格 / 24h 涨跌幅 | **Binance** | 获取每个币种的最新成交价与当日变化百分比 |
| 24h 迷你走势（Sparkline） | **Binance** | 拉取最近 24 根 1h K 线收盘价，自定义绘制 |
| USD/CNY 汇率 | **新浪财经** | 实时换算 RMB 价格；失败时使用回退值 `7.20` |
| Top 热门币种 | **Binance** | 按 24h 成交量排序，缓存 Top 20 |

> 💡 **二次开发提示**：如需替换数据源（CoinGecko / OKX / 自建代理），只需修改 `core/data_fetcher.py` 中的请求地址即可。

---

## 🤝 贡献指南

我们欢迎一切形式的贡献！无论是提交 Issue、发起 PR、改进文档，还是分享你的衍生作品。

### 提交流程

```bash
# 1. Fork 本仓库到你的账号
# 2. 克隆你的 Fork
git clone https://gitee.com/<your-name>/itgeeker_crypto_widget.git
cd itgeeker_crypto_widget

# 3. 创建特性分支
git checkout -b feature/amazing-feature

# 4. 提交变更
git add .
git commit -m "feat: add amazing feature"

# 5. 推送到你的 Fork
git push origin feature/amazing-feature

# 6. 在 Gitee 上发起 Pull Request
```

### 推荐改造方向

| 改造点 | 涉及文件 | 难度 |
| :--- | :--- | :---: |
| 替换数据源为 CoinGecko / OKX | `core/data_fetcher.py` | ⭐ |
| 增减行情字段（成交量、Funding Rate） | `core/data_fetcher.py`、`ui/coin_card.py` | ⭐⭐ |
| 支持股票 / 外汇 / 自选指数 | `core/data_fetcher.py`、`core/config.py` | ⭐⭐ |
| 增加窗口吸附 / 多屏幕记忆 | `ui/main_window.py` | ⭐⭐ |
| 把持仓存储换成 SQLite | `core/csv_manager.py` | ⭐⭐ |
| 自定义主题（白天模式 / 多套配色） | `ui/coin_card.py`、`ui/settings_dialog.py` | ⭐⭐⭐ |

### 代码规范

- 🐍 遵循 [PEP 8](https://peps.python.org/pep-0008/) 与 [PEP 257](https://peps.python.org/pep-0257/)
- 📝 关键函数必须有中文 docstring
- ✅ 提交前请在本地运行并确保无报错
- 🚫 禁止引入跟踪、广告、闭源加密模块

---

## 📜 开源协议

本项目采用 **[木兰宽松许可证，第 2 版 (Mulan PSL v2)](LICENSE)** 开源。

```
木兰宽松许可证，第2版
2020年1月 http://license.coscl.org.cn/MulanPSL2
```

你可以在遵守许可证的前提下自由地：

- ✅ 阅读、审计、修改源码
- ✅ 二次打包成自己的私有版本
- ✅ 商业使用与分发
- ✅ 在团队内部分发

---

## ⚠️ 免责声明

> **重要提示：请仔细阅读本节后再使用本工具。**

1. **数据准确性**：本工具展示的行情来自 Binance / 新浪财经等第三方公开接口，**仅供参考**，不构成任何投资建议。实际交易请以交易所官方终端为准。
2. **地区可用性**：不同国家/地区的数据源可访问性不同，若数据源在你所在的网络环境下不可达，价格会停在上一次成功刷新的值。
3. **平台限制**：自启动与托盘依赖 Windows 平台 API（`winreg`、`QSystemTrayIcon`），目前**仅在 Windows 上提供完整体验**。
4. **持仓计算口径**：盈亏金额 = `当前价 × 持仓数量 − 平均成本`，占比 = `该币种市值 / 总市值`。CSV 中的 `cost` 是你自行维护的"平均成本"，请按需校准。
5. **隐私**：所有配置、持仓数据仅保存在本机用户目录下，不上传任何服务端。
6. **风险提示**：加密资产价格波动剧烈，本工具**不具备止损/止盈/自动交易**能力，请勿将本工具用于程序化交易。

---

## 🙏 致谢

- 📊 行情数据：[Binance Public API](https://data-api.binance.vision/)
- 💱 实时汇率：[新浪财经](https://finance.sina.com.cn/)
- 🎨 GUI 框架：[Qt for Python (PySide6)](https://wiki.qt.io/Qt_for_Python)
- 📦 打包工具：[PyInstaller](https://pyinstaller.org/)

---

<div align="center">

**作者**：[技术奇客 ITGeeker](https://www.itgeeker.net) · **版本**：v1.4.0.0 · **发布日期**：2026-12-06

如果这个项目对你有帮助，欢迎 ⭐ Star 或在 Gitee 上点个赞 👍

[⬆ 回到顶部](#itgeeker-crypto-widget)

</div>
