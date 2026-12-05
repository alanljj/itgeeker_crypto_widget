# 使用手册

> ITGeeker Crypto Widget 操作手册：安装、配置、日常使用与常见问题。
> 项目背景与特性总览见 [README](../README.md)；版本变更历史见 [更新日志](changelog.md)。

## 1. 环境要求

| 项目 | 要求 |
| :--- | :--- |
| 操作系统 | Windows 10 / 11（完整功能；macOS / Linux 可运行界面，但托盘自启等不可用） |
| Python | 3.14+（由 `.python-version` 锁定） |
| 包管理器 | [uv](https://docs.astral.sh/uv/)（推荐）或 pip |

## 2. 安装与启动

### 方式 A：uv（推荐）

```powershell
git clone https://gitee.com/itgeeker/itgeeker_crypto_widget.git
cd itgeeker_crypto_widget
uv run main.py
```

uv 会依据 `pyproject.toml` 与 `uv.lock` 自动创建 `.venv` 并安装依赖（PySide6、requests），无需手动安装。

### 方式 B：pip

```powershell
git clone https://gitee.com/itgeeker/itgeeker_crypto_widget.git
cd itgeeker_crypto_widget
python -m venv .venv
.venv\Scripts\activate
pip install PySide6 requests
python main.py
```

### 首次启动

1. 自动在用户目录创建配置：`~/itgeeker_widget_config/config_crypto.json` 与 `holdings_crypto.csv`（项目内旧版 `holdings.csv` 会自动迁移）
2. 默认显示 BTC 一张卡片
3. 系统托盘出现应用图标；**关闭窗口不会退出程序**，窗口驻留托盘

## 3. 窗口操作

| 操作 | 方式 |
| :--- | :--- |
| 移动窗口 | 按住卡片区域左键拖动 |
| 贴边吸附 | 窗口贴近屏幕边缘（≤24px）自动吸附贴合，拖到角落两轴同时吸附；可在设置中关闭 |
| 缩放窗口 | 拖动窗口任意边缘/角落（光标会变为缩放形状），右下角有缩放指示线 |
| 右键菜单 | About / Always on Top / Settings / Manage Holdings / Show / Quit |
| 恢复显示 | 托盘图标右键 → Show |

> 🛡️ **窗口不会丢失**：无论怎么拖，窗口始终保留至少 60px 在屏幕范围内，不可能被完全拖出屏幕。
>
> 🖥️ **多显示器记忆**：窗口位置按显示器硬件标识记忆。显示器休眠唤醒、热插拔、分辨率变化后，窗口自动回到原来的屏幕和位置。

## 4. 设置说明

右键 → **Settings** 打开设置窗口，点 **OK** 后生效：

| 设置项 | 说明 |
| :--- | :--- |
| Refresh Interval | 数据刷新间隔，1–300 秒 |
| Background Opacity | 卡片背景不透明度，10%–100% |
| Background Color | 背景色选择器 |
| Font Size | 全局字号，8–32 px |
| Font Weight | 字重，Light (300) – Bold (700) |
| Window Size | 手动指定窗口宽高；勾选 **Auto-fit Window Size** 则按卡片数量自动适应 |
| Edge Snap | 窗口贴边吸附开关（默认开启） |
| Start with Windows | 开机自启，写入注册表 `HKEY_CURRENT_USER\...\Run` |

## 5. 持仓管理

右键 → **Manage Holdings** 打开持仓窗口：

- **Add Holding**：选择币种，填写持仓数量与平均成本
- **Edit**：修改已有持仓的数量与成本
- **Delete**：确认后删除持仓，同时移除桌面对应卡片
- 表格自动汇总市值、盈亏与占比（计算口径详见 README 免责声明一节）
- 持仓数据保存在 `~/itgeeker_widget_config/holdings_crypto.csv`，可自行备份

## 6. 价格预警

编辑 `~/itgeeker_widget_config/config_crypto.json` 的 `alerts` 列表：

```json
{
  "alerts": [
    { "symbol": "BTCUSDT", "upper": 70000, "lower": 58000 }
  ]
}
```

价格突破 `upper` 或跌破 `lower` 时，弹出 Windows 原生通知。修改后重启应用生效。

## 7. 数据源与隐私

| 数据 | 提供方 |
| :--- | :--- |
| 价格 / 24h 涨跌幅 / Sparkline 走势 / Top 20 热门币 | Binance |
| USD/CNY 汇率 | 新浪财经（获取失败时使用回退值 7.20） |

- 所有配置与持仓数据**仅保存在本机**用户目录，无登录、无埋点、无云端同步。
- 行情数据仅供参考，不构成投资建议。

## 8. 常见问题

**Q：价格停止更新？**
A：多为数据源在当前网络环境不可达。价格会停留在最后一次成功刷新的值，恢复网络后自动更新。

**Q：窗口位置乱了，想重置？**
A：编辑 `config_crypto.json`，删除 `window_x`、`window_y`、`window_monitor_id`、`window_rel_x`、`window_rel_y` 等 `window_*` 键，重启后窗口回到默认位置。

**Q：想恢复全部默认设置？**
A：退出程序，删除 `~/itgeeker_widget_config/` 目录后重新启动。

**Q：卡片太小/太大？**
A：拖动窗口边缘自由缩放，或在设置中调整 Font Size；勾选 Auto-fit Window Size 可让窗口随卡片数量自动适应。

## 9. 打包自己的 EXE

安装 PyInstaller 后运行打包脚本：

```powershell
uv run --extra build python build.py
```

- 上一版 `dist/ITGeekerCryptoWidget.exe` 会自动重命名归档为 `ITGeekerCryptoWidget_v{版本号}.exe`，历史版本得以保留
- 随后构建新版本，产物为 `dist/ITGeekerCryptoWidget.exe`
- 更多细节见 README「自行打包 EXE」一节