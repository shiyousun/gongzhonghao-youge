# ✍️ 公众号助手 | WeChat Official Account AI Assistant

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.6+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/Playwright-Chromium-orange.svg" alt="Playwright">
  <img src="https://img.shields.io/badge/WeChat-MP%20API-brightgreen.svg" alt="WeChat">
  <img src="https://img.shields.io/badge/AI-Skill-green.svg" alt="AI Skill">
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License">
</p>

<p align="center"><b>📖 <a href="#中文">中文</a> | <a href="#english">English</a></b></p>

---

<a name="中文"></a>

## 🇨🇳 中文

> **AI 驱动的微信公众号文章全流程生成工具。** 从素材搜索 → 三风格撰写 → 8 种信息图 → 微信兼容 HTML → 一键推送草稿箱，一条龙自动化。

### ✨ 核心功能

- 🎨 **三种风格**：
  - **基础版**：笔记侠/虎嗅专业风，数据翔实、逻辑清晰
  - **幽默版**：段子手/硬核半佛风，金句频出、笑点密集
  - **沉重版**：冰点周刊/南方周末风，深度人文、触动心灵
- 📝 **三种输入**：给标题搜索写作 / 给素材文档改写 / 给网址参考重写
- 🖼️ **三图源并行**：HTML 信息图 + AI 概念图 + 网络真实图，每篇 8+ 张配图
- 📊 **8 种信息图类型**：

| 类型 | 参数 | 适用场景 |
|------|------|---------|
| 对比图 | `comparison` | A vs B 核心差异对照 |
| 时间线 | `timeline` | 发展历程 / 里程碑 |
| 能力图谱 | `hub` | 功能 / 特性放射展示 |
| 数据面板 | `datapanel` | 关键大数字汇总 |
| 流程图 | `flowchart` | 步骤 / 工作流程 |
| 矩阵图 | `matrix` | 多维象限分析 |
| 金字塔 | `pyramid` | 层级 / 优先级 |
| 百分比 | `percentage` | 评分 / 占比进度条 |

- 📱 **微信兼容**：全内联样式 HTML，直接粘贴到公众号后台即可
- 🚀 **一键推送**：通过微信 MP API 直接推送到草稿箱（含封面图上传）
- 🎯 **统一结尾**：「还行就点赞 / 有用就喜欢 / 利他就分享」互动区 + 感恩观看署名

### 🚀 快速开始

#### 安装依赖

```bash
pip install playwright requests
playwright install chromium
```

#### 配置

创建 `secret_youge_claude/profile.json`：
```json
{
  "tavily_api_key": "your-key",
  "wechat_official_account": {
    "appid": "your-appid",
    "appsecret": "your-secret"
  }
}
```

#### 作为 AI Skill 使用

1. 将本目录放入 `~/.cursor/skills/gongzhonghao-youge/`
2. 对 AI 说："写一篇关于 AI Agent 的公众号文章"
3. AI 自动执行：搜索素材 → 撰写文章 → 生成配图 → 转换 HTML → 推送草稿箱

#### 单独使用脚本

```bash
# 1. 搜索素材
python3 scripts/search_material.py --topic "AI Agent 2026"

# 2. 生成信息图
python3 scripts/gen_infographic.py --type comparison \
  --data '{"title":"GPT vs Claude","items":[...]}' \
  --output article_images/compare.png

# 3. 下载配图
python3 scripts/fetch_images.py --queries "AI Agent" --output article_images/

# 4. Markdown → 微信 HTML
python3 scripts/gen_article_html.py --input article_draft.md --style basic

# 5. 推送到草稿箱
python3 scripts/publish_to_wechat.py --html article.html --title "标题" --thumb banner.png
```

### 📁 项目结构

```
gongzhonghao-youge/
├── SKILL.md                        # AI Skill 定义（完整工作流）
├── STYLE_GUIDE.md                  # 基础版风格指南
├── STYLE_GUIDE_HUMOR.md            # 幽默版风格指南
├── STYLE_GUIDE_HEAVY.md            # 沉重版风格指南
├── PROMPT_TEMPLATES.md             # 基础版提示词模板
├── PROMPT_TEMPLATES_HUMOR.md       # 幽默版提示词模板
├── PROMPT_TEMPLATES_HEAVY.md       # 沉重版提示词模板
├── requirements.txt                # Python 依赖清单
├── README.md                       # 本文件
├── LICENSE                         # MIT License
└── scripts/
    ├── search_material.py          # 多轮素材搜索与整理
    ├── gen_infographic.py          # 8 种信息图生成器（HTML+CSS → PNG）
    ├── fetch_images.py             # 网络图片搜索 / 下载 / 验证
    ├── gen_article_html.py         # Markdown → 微信兼容 HTML
    └── publish_to_wechat.py        # 微信 MP API 推送草稿箱
```

### 🔧 工作流程

```
输入（标题/素材/网址）
    ↓
多源素材搜索（Tavily/Brave/WebFetch）
    ↓
AI 撰写文章（选风格：基础/幽默/沉重）
    ↓
三图源并行生成
┌──────────────┬──────────────┬──────────────┐
│ HTML 信息图   │ AI 概念图    │ 网络真实图    │
│ gen_infographic│ GenerateImage│ fetch_images │
└──────┬───────┴──────┬───────┴──────┬───────┘
       └──────────────┼──────────────┘
                      ↓
              Markdown → 微信 HTML
              (gen_article_html.py)
                      ↓
              推送到公众号草稿箱
              (publish_to_wechat.py)
```

---

<a name="english"></a>

## 🇬🇧 English

> **AI-powered WeChat Official Account article creation pipeline.** From material research → 3-style writing → 8 infographic types → WeChat-compatible HTML → one-click draft publishing. Fully automated end-to-end.

### ✨ Key Features

- 🎨 **Three Writing Styles**:
  - **Professional**: Data-rich, logically structured (like notesmith/Huxiu style)
  - **Humorous**: Witty one-liners, dense punchlines (like comedian/hardcore commentary style)
  - **Serious**: Deep humanistic storytelling (like investigative journalism style)
- 📝 **Three Input Modes**: Topic search → write / Document → rewrite / URL → reference rewrite
- 🖼️ **Triple Image Sources**: HTML infographics + AI concept art + real web images, 8+ images per article
- 📊 **8 Infographic Types**:

| Type | Parameter | Use Case |
|------|-----------|----------|
| Comparison | `comparison` | A vs B side-by-side |
| Timeline | `timeline` | Development milestones |
| Hub/Radar | `hub` | Feature/capability radial display |
| Data Panel | `datapanel` | Key big-number summary |
| Flowchart | `flowchart` | Steps/workflow |
| Matrix | `matrix` | Multi-dimensional quadrant analysis |
| Pyramid | `pyramid` | Hierarchy/priority levels |
| Percentage | `percentage` | Scores/progress bars |

- 📱 **WeChat Compatible**: Fully inline-styled HTML, directly paste into WeChat editor
- 🚀 **One-Click Publish**: Push to draft box via WeChat MP API (including cover image upload)
- 🎯 **Unified Ending**: Interactive engagement section + "Created by YooGe & AI" signature

### 🚀 Quick Start

#### Install Dependencies

```bash
pip install playwright requests
playwright install chromium
```

#### Configuration

Create `secret_youge_claude/profile.json`:
```json
{
  "tavily_api_key": "your-key",
  "wechat_official_account": {
    "appid": "your-appid",
    "appsecret": "your-secret"
  }
}
```

#### Use as AI Skill

1. Place this directory in `~/.cursor/skills/gongzhonghao-youge/`
2. Tell AI: "Write a WeChat article about AI Agents"
3. AI auto-executes: Search materials → Write article → Generate images → Convert HTML → Push to draft box

#### Use Individual Scripts

```bash
# 1. Search materials
python3 scripts/search_material.py --topic "AI Agent 2026"

# 2. Generate infographic
python3 scripts/gen_infographic.py --type comparison \
  --data '{"title":"GPT vs Claude","items":[...]}' \
  --output article_images/compare.png

# 3. Fetch images
python3 scripts/fetch_images.py --queries "AI Agent" --output article_images/

# 4. Markdown → WeChat HTML
python3 scripts/gen_article_html.py --input article_draft.md --style basic

# 5. Push to draft box
python3 scripts/publish_to_wechat.py --html article.html --title "Title" --thumb banner.png
```

### 📁 Project Structure

```
gongzhonghao-youge/
├── SKILL.md                        # AI Skill definition (full workflow)
├── STYLE_GUIDE.md                  # Professional style guide
├── STYLE_GUIDE_HUMOR.md            # Humorous style guide
├── STYLE_GUIDE_HEAVY.md            # Serious style guide
├── PROMPT_TEMPLATES.md             # Professional prompt templates
├── PROMPT_TEMPLATES_HUMOR.md       # Humorous prompt templates
├── PROMPT_TEMPLATES_HEAVY.md       # Serious prompt templates
├── requirements.txt                # Python dependencies
├── README.md                       # This file
├── LICENSE                         # MIT License
└── scripts/
    ├── search_material.py          # Multi-round material search
    ├── gen_infographic.py          # 8-type infographic generator (HTML+CSS → PNG)
    ├── fetch_images.py             # Web image search/download/validation
    ├── gen_article_html.py         # Markdown → WeChat-compatible HTML
    └── publish_to_wechat.py        # WeChat MP API draft publishing
```

---

## 📄 License

MIT License - 自由使用 | Free to use

## 👨‍💻 Author / 作者

**友哥 (YooGe)** · 友哥 & AI 创造 | Created by YooGe & AI
