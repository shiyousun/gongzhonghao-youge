# ✍️ 公众号助手 (gongzhonghao-youge)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.6+](https://img.shields.io/badge/Python-3.6+-blue.svg)](https://www.python.org/downloads/)
[![Playwright](https://img.shields.io/badge/Playwright-Chromium-orange.svg)](https://playwright.dev/python/)

> AI 驱动的微信公众号文章全流程生成工具。从素材搜索 → 撰写 → 配图 → HTML 生成 → 推送草稿箱，一条龙。

## ✨ 特色

- 🎨 **三种风格**：基础版（笔记侠/虎嗅）、幽默版（段子手/硬核半佛）、沉重版（冰点周刊/南方周末）
- 📝 **三种输入**：给标题搜索写作、给素材改写、给网址参考重写
- 🖼️ **三图源并行**：HTML 信息图 + AI 概念图 + 网络真实图，每篇 8+ 张
- 📊 **8 种信息图**：对比图、时间线、能力图谱、数据面板、流程图、矩阵图、金字塔、百分比
- 📱 **微信兼容**：全内联样式，直接粘贴到公众号后台
- 🚀 **一键推送**：通过微信 MP API 直接推送到草稿箱

## 🚀 快速开始

### 安装依赖

```bash
pip install playwright requests
playwright install chromium
```

### 配置 API Key

创建配置文件 `secret_youge_claude/profile.json`：

```json
{
  "tavily_api_key": "your-tavily-api-key",
  "brave_search_api_key": "your-brave-search-key (optional)"
}
```

微信推送功能还需要在配置文件中添加微信公众号 AppID 和 AppSecret。

### 作为 AI Skill 使用

1. 将本目录放入 `~/.claude/skills/gongzhonghao-youge/`（或对应 IDE 的 skills 目录）
2. 在 AI 对话中说："写一篇关于 AI Agent 的公众号文章"
3. AI 会自动执行完整工作流

### 单独使用各脚本

```bash
# 1. 搜索素材
python3 scripts/search_material.py --topic "AI Agent 2026"

# 2. 生成 HTML 信息图
python3 scripts/gen_infographic.py --type comparison --data '{"title":"A vs B",...}' --output article_images/info.png

# 3. 搜索/下载配图
python3 scripts/fetch_images.py --queries "AI Agent 图片" --output article_images/

# 4. Markdown → 微信 HTML
python3 scripts/gen_article_html.py --input article_draft.md --style basic

# 5. 推送到公众号草稿箱
python3 scripts/publish_to_wechat.py --html article.html --title "文章标题" --cover banner.png
```

## 📊 信息图类型

| 类型 | 命令参数 | 适用场景 |
|------|---------|---------|
| 对比图 | `comparison` | A vs B 核心差异 |
| 时间线 | `timeline` | 发展历程/里程碑 |
| 能力图谱 | `hub` | 功能/特性放射展示 |
| 数据面板 | `datapanel` | 关键数据大数字汇总 |
| 流程图 | `flowchart` | 步骤/工作流程 |
| 矩阵图 | `matrix` | 多维象限分析 |
| 金字塔 | `pyramid` | 层级/优先级展示 |
| 百分比 | `percentage` | 评分/占比进度条 |

## 📁 项目结构

```
gongzhonghao-youge/
├── SKILL.md                    # AI Skill 定义（完整 prompt + 工作流）
├── STYLE_GUIDE.md              # 基础版风格指南
├── STYLE_GUIDE_HUMOR.md        # 幽默版风格指南
├── STYLE_GUIDE_HEAVY.md        # 沉重版风格指南
├── PROMPT_TEMPLATES.md         # 基础版提示词模板
├── PROMPT_TEMPLATES_HUMOR.md   # 幽默版提示词模板
├── PROMPT_TEMPLATES_HEAVY.md   # 沉重版提示词模板
├── requirements.txt            # Python 依赖
├── README.md                   # 本文件
├── LICENSE                     # MIT License
└── scripts/
    ├── gen_article_html.py     # Markdown → 微信兼容 HTML
    ├── gen_infographic.py      # HTML+CSS 信息图生成器 + 截图
    ├── fetch_images.py         # 网络图片搜索/下载/验证
    ├── search_material.py      # 素材多轮搜索与整理
    └── publish_to_wechat.py    # 微信 MP API 推送草稿箱
```

## ⚙️ 配置说明

| 配置项 | 必需 | 说明 |
|--------|------|------|
| Tavily API Key | ✅ 是 | 素材搜索、图片搜索 |
| Brave Search API Key | ❌ 否 | 备用搜索引擎 |
| 微信 AppID + AppSecret | ❌ 否 | 仅推送草稿箱时需要 |
| Playwright + Chromium | ✅ 是 | 信息图截图 |

## 📄 License

MIT License - 自由使用，欢迎 Star ⭐

## 👨‍💻 作者

**友哥** · 友哥 & AI 创造
