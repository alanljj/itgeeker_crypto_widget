# 📚 文档中心

本目录存放 ITGeeker Crypto Widget 的项目文档。

## 目录结构

| 路径 | 用途 |
| :--- | :--- |
| [changelog.md](changelog.md) | **更新日志**：按版本/日期记录所有重要变更 |
| [manual.md](manual.md) | **使用手册**：安装、配置、日常操作、常见问题 |
| [blog/](blog/) | **博客文章**：一篇一个 Markdown 文件 |

## 编写约定

1. **文件名用英文，正文用中文**。
   注意：根目录 `.gitignore` 忽略了 `*更新日志*.md`、`*使用说明*.md`、`*推广介绍*.md`、`*免责声明*.md` 等中文命名文件（用于本地草稿，不入库）。本目录文件使用英文名才能被 Git 跟踪。
2. **更新日志**：遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/) 格式。发布新版本时，将 `[未发布]` 小节的内容移入以版本号命名的新小节，并同步更新 `core/version.py`（唯一版本源）、`version_info.txt`、`pyproject.toml` 与 README 版本徽章；应用内"关于"对话框和托盘提示会从 `core/version.py` 自动读取。
3. **博客文章**：命名格式 `YYYY-MM-DD-标题拼音或英文.md`，首行为一级标题；发布后在下方"博客索引"登记。
4. **使用手册**：功能变更时同步更新。README 负责项目介绍与概览，本手册负责操作细节，二者互为引用、避免大段重复。

## 博客索引

（暂无文章）