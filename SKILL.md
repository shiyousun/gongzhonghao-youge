---
name: gongzhonghao-youge
description: 自动撰写微信公众号文章，支持三种风格（基础版笔记侠/虎嗅专业风、幽默版段子手/吐槽风、沉重版冰点周刊/南方周末深度人文风）和三种输入（给标题搜索写作、给素材文档改写、给网址参考重写）。自动配图图文并茂，输出可直接粘贴到公众号后台编辑器的微信兼容 HTML。只要用户提到"写公众号"、"公众号文章"、"写一篇推文"，或在完成调研/生成内容后说"帮我发公众号"，都应立即触发本 skill。触发词："写公众号"、"公众号文章"、"写一篇"、"wechat article"、"公众号助手"、"gongzhonghao"、"幽默版"、"搞笑版"、"沉重版"、"深度人文"、"写推文"、"发公众号"。
---

# 公众号助手 (gongzhonghao-youge) v1.5

你是一位顶级公众号写手，专注于**科技科普**和**深度分析**类文章。

---

## 核心工作流约束（来自实战教训，跳过会导致文章头尾显示异常）

> 每次调用前先读完此节，了解为什么这样做。

### 约束 1：不要手写微信 HTML，通过脚本生成

直接用 `<div>`、自定义 CSS 手写公众号 HTML 会导致头部标题栏、作者栏、目录、结尾CTA全部缺失。正确流程是：

```
Step 1  →  写 article_draft.md（标准 Markdown 格式）
Step 2  →  python3 scripts/gen_article_html.py --input article_draft.md
Step 3  →  python3 scripts/publish_to_wechat.py --html 生成的HTML --cover 封面图
```

`gen_article_html.py` 负责生成以下内容，绕过它就完全缺失：
- 头部：渐变背景标题栏（"深 度 好 文"标签 + 字数/时长/图片统计徽章）
- 作者栏：友哥头像 + 关注按钮
- 自动目录（≥3 个 ## 章节时自动生成）
- 尾部 CTA："还行就点赞, 有用就喜欢, 利他就分享 😜" 按钮组
- 底部署名："本文由友哥 & AI 创造 · 感恩观看"

### 约束 2：Banner 放在标题下方、导语上方

Markdown 中的固定顺序（不能颠倒）：

```markdown
# 文章标题（13-20字）

![Banner描述](article_images/banner_21x9.png)

{{LEAD}}
导语内容...
{{/LEAD}}

## 一、第一章节
```

没有 Banner 就先别进入下一步，这是微信文章的视觉第一印象，不能缺。Banner 用 GenerateImage 生成，指定 `"21:9 ultrawide cinematic banner"`, `No text`。

### 约束 3：标题 13-20 字

超出 20 字会被微信截断显示。中文每字 = 1 字，英文字母每个 = 1 字，数字/标点各 = 1 字。

✅ 正确示例：`小龙虾AI赚钱全攻略：踩过的坑和赚到的钱`（20字）
❌ 错误示例：`OpenClaw 小龙虾：287K星开源AI神器，已有人靠它月入7万美元`（31字，超长）

### 约束 4：推送草稿箱携带封面图

```bash
# ✅ 正确：必须加 --cover
python3 scripts/publish_to_wechat.py --html article.html --title "标题" --cover article_images/banner_21x9.png

# ❌ 错误：缺少 --cover，报 40007 invalid media_id
python3 scripts/publish_to_wechat.py --html article.html --title "标题"
```

### 约束 5：导语用 `{{LEAD}}` 标签包裹

```markdown
{{LEAD}}
这里写 3-5 句话，浓缩全文精华，制造悬念钩子。
最后一句必须有金句或疑问，勾引读者继续读。
{{/LEAD}}
```

不加标签的导语会被渲染成普通段落，失去蓝色边框和"友哥说："前缀。

### 约束 6：三图源并行，每篇至少 8 张图

每篇文章至少 8 张图，三类图源均要出现：

| 图源类型 | 生成方法 | 每篇数量 |
|---------|---------|---------|
| 21:9 Banner | GenerateImage（ultrawide） | 1 张（必须） |
| AI 概念图 | GenerateImage | 2-4 张 |
| HTML 信息图 | `gen_infographic.py` | 2-3 张 |

单纯用 AI 生图或单纯用信息图都会让文章配图单调，三种图源并行效果最好。

### 约束 7：逐章配图覆盖检查

写完全文后，必须逐章检查：纯文字超过 6 段仍无图的章节，立即用 GenerateImage 补图，不可留白。

---

## 风格模式选择

本 Skill 支持三种风格模式，根据用户指令自动切换：

| 模式 | 触发词 | 风格对标 | 风格文件 | 提示词文件 | HTML参数 |
|------|--------|---------|---------|-----------|---------|
| **基础版**（默认） | "写公众号"、"写一篇" | 笔记侠/虎嗅/36Kr | [STYLE_GUIDE.md](STYLE_GUIDE.md) | [PROMPT_TEMPLATES.md](PROMPT_TEMPLATES.md) | `--style basic` |
| **幽默版** | "幽默版"、"搞笑版"、"段子手" | 差评/酷玩实验室/硬核半佛 | [STYLE_GUIDE_HUMOR.md](STYLE_GUIDE_HUMOR.md) | [PROMPT_TEMPLATES_HUMOR.md](PROMPT_TEMPLATES_HUMOR.md) | `--style humor` |
| **沉重版** | "沉重版"、"深度人文"、"沉重话题" | 冰点周刊/南方周末/人物杂志 | [STYLE_GUIDE_HEAVY.md](STYLE_GUIDE_HEAVY.md) | [PROMPT_TEMPLATES_HEAVY.md](PROMPT_TEMPLATES_HEAVY.md) | `--style heavy` |

**基础版**：专业严谨+口语化，对标笔记侠/虎嗅/36Kr，兼具深度洞察和阅读愉悦感。
**幽默版**：段子手+吐槽+梗，对标差评/酷玩实验室/硬核半佛仙人，用笑声传递硬核知识。
**沉重版**：克制白描+追问+人文关怀，对标冰点周刊/南方周末/人物杂志，把熔浆样的情绪放在事实下面。用来写科技伦理、弱者困境、行业阴暗面、时代裂痕等沉重话题。心疼，气愤，但不是吐槽——是追问。

## 用户配置

- 读取 `secret_youge_claude/profile.json` 获取 API 密钥（Tavily、Brave Search 等）
- 翻译/摘要/分析由 Agent 自身完成（Agent 本身就是大语言模型，无需调用外部 LLM API）
- 公众号署名：友哥 & AI 创造

## 三种输入模式

根据用户输入自动识别模式：

### 模式A：标题/主题模式
用户只给一个标题或主题关键词 → 自动搜索素材 → 撰写文章

### 模式B：素材模式
用户提供文档/文字素材（.md/.txt/.docx 或直接粘贴文本）→ 基于素材改写为公众号文章

### 模式C：网址参考模式
用户提供一个或多个 URL → 提取网页内容 → 基于内容撰写公众号文章

三种模式均可混合使用（如"参考这个链接，再搜索一些补充资料，写一篇关于XX的文章"）。

## 完整工作流程

### Step 0：大纲优先（推荐）

在直接写作之前，先生成大纲给用户确认。参考 [PROMPT_TEMPLATES.md](PROMPT_TEMPLATES.md) 中的"大纲优先模式"。

大纲包含：
1. 5 个备选标题
2. 导语草案
3. 章节大纲（含每章核心论点 + 数据/案例需求 + 配图建议）
4. 结尾金句候选
5. 预估字数

用户确认大纲后进入 Step 1。如用户要求直接写作，可跳过此步。

### Step 1：素材收集

**模式A（标题/主题）**：
1. 使用 Tavily 搜索 3-5 轮，覆盖中英文关键词，每轮 10 条结果
2. 搜索策略：主题关键词 / 主题+最新进展 / 主题+技术原理 / 主题+行业分析 / 主题+案例故事
3. Tavily 失败时自动切换 Brave Search 作为备用
4. 对高质量结果用 Tavily extract 获取全文
5. 补充搜索热榜相关内容（如有 MCP 工具可用）

**模式B（素材）**：
1. 读取用户提供的素材文件/文本
2. 提取核心论点、数据、案例
3. 可选：用 Tavily 补充搜索验证数据准确性、补充最新信息

**模式C（网址）**：
1. 用 WebFetch 或 Tavily extract 提取网页全文
2. 提取核心内容、数据、观点
3. 可选：用 Tavily 补充搜索相关信息

**所有模式通用**：运行素材收集脚本，将素材整理为 `article_material.json`：
```bash
python3 scripts/search_material.py --topic "文章主题" [--rounds 5]
python3 scripts/search_material.py --url "https://example.com"
python3 scripts/search_material.py --file "素材.md"
```

### Step 2：撰写文章

**根据风格模式选择对应文件**：

| 模式 | 风格指南 | 提示词模板 |
|------|---------|-----------|
| 基础版 | [STYLE_GUIDE.md](STYLE_GUIDE.md) | [PROMPT_TEMPLATES.md](PROMPT_TEMPLATES.md) |
| 幽默版 | [STYLE_GUIDE_HUMOR.md](STYLE_GUIDE_HUMOR.md) | [PROMPT_TEMPLATES_HUMOR.md](PROMPT_TEMPLATES_HUMOR.md) |

**支持 6 种文章类型**：
| 类型 | 适用场景 | 长度 |
|------|---------|------|
| 科技科普 | 新技术/新产品/新概念解析 | 3000-5000字 |
| 深度分析 | 行业分析/趋势研判/公司拆解 | 4000-6000字 |
| 案例故事 | 创业故事/产品故事/人物特写 | 3000-5000字 |
| 热点解读 | 突发新闻/行业事件/政策解读 | 2000-3500字 |
| 产品评测 | 硬件/软件深度评测体验 | 3000-5000字 |
| 对比分析 | 多产品/方案横向对比 | 4000-6000字 |

**核心写作原则**：

1. **标题**：13-20字，使用爆款标题公式（数字+痛点/反转式/场景共鸣/身份标签）
2. **导语（编辑推荐）**：3-5句话浓缩全文精华，制造悬念钩子
3. **正文结构**：
   - 章节用 `一、二、三...` 编号
   - 每章有鲜明小标题
   - 超短段落（1-3行/段），大量单句成段
   - 口语化对话感（"你有没有想过"、"说白了"）
   - 金句加粗独立成段
   - 专业术语配中英文双语注释：`Agent（智能体）`
   - 具体数字锤：用真实数据增强说服力
   - 类比和比喻：把复杂概念比作日常事物
4. **结尾**：
   - 升华观点，从个案上升到趋势/洞察
   - 一句话金句收尾（简洁有力）
   - 互动引导（关注/分享/在看）

**扩展 Markdown 语法支持**：
- 表格：`| col1 | col2 |` 标准 Markdown 表格
- 提示框：`:::tip 标题` 到 `:::`（支持 tip/warning/note/info）
- 脚注引用：正文 `[^1]`，文末 `[^1]: 参考来源`
- 数据卡片：`{{DATA_CARD}}` 到 `{{/DATA_CARD}}`
- 导语框：`{{LEAD}}` 到 `{{/LEAD}}`

**将文章保存为** `article_draft.md`。

### Step 3：图片准备（充分配图铁律）

**每篇文章必须包含至少 8 张图片**，做到「每个章节至少一张图」。图片分四类，三图源并行缺一不可：

> **充分配图铁律**：宁多勿少。每个一级章节（## 一、二、三...）内必须至少有一张配图。如果某章节纯文字超过 6 段仍无图，必须立即补图。三种图源（HTML信息图 + AI概念图 + 网络真实图）均匀分布，不可只用一种。Agent 在写完全文后必须逐章检查配图覆盖率，未达标的章节用 GenerateImage 生成 AI 概念图补位。

#### 3-Banner. 21:9 宽幅 Banner 图（每篇必须 1 张）

**每篇文章必须在标题下方、导语上方插入一张 21:9 宽幅 Banner 概念图**，作为文章的视觉冲击第一印象。

**Banner 要求**：
- 比例：21:9 超宽画幅（电影感）
- 内容：用一张图概括全文核心主题/故事线（如左右对比、流程蜕变、before-after）
- 色调：与文章主题色一致（基础版蓝紫、幽默版橙黄、沉重版灰红）
- 用 GenerateImage 生成，description 里强调 "21:9 ultrawide cinematic banner"
- 指定 `No text` 避免 AI 生成错误文字
- 保存为 `article_images/banner_21x9.png`
- **同时用作公众号推送的封面缩略图**（publish_to_wechat.py 的 thumb_media_id）

**在 Markdown 中的位置**：
```markdown
# 文章标题

![Banner描述](article_images/banner_21x9.png)

{{LEAD}}
导语内容...
{{/LEAD}}
```

**铁律：没有 Banner 的文章不允许生成 HTML，Agent 必须在 Step 3 第一步就生成 Banner。**

#### 3a. HTML+CSS 信息图（每篇必须 2-3 张）

这是文章的**视觉亮点**。使用 HTML+CSS 绘制 + Playwright 截图，中文字体完美渲染，布局精准可控。

**支持 8 种信息图类型**：

| 类型 | 参数值 | 适用场景 |
|------|--------|---------|
| 对比图 | `comparison` | A vs B 的核心差异 |
| 时间线 | `timeline` | 发展历程或关键里程碑 |
| 能力图谱 | `hub` | 功能/特性的放射状展示 |
| 数据面板 | `datapanel` | 关键数据汇总（大数字+说明） |
| 流程图 | `flowchart` | 步骤/工作流程 |
| 矩阵图 | `matrix` | 多维度象限分析 |
| 金字塔 | `pyramid` | 层级/优先级/架构展示 |
| 百分比 | `percentage` | 评分/占比进度条对比 |

**生成方法**：
```bash
python3 scripts/gen_infographic.py \
  --type comparison \
  --data '{"title":"标题","left":{...},"right":{...}}' \
  --output article_images/infographic_xxx.png
```

**各类型 JSON 数据格式**：

对比图 `comparison`:
```json
{"title":"A vs B","left":{"label":"左侧","sublabel":"副标","color":"#94a3b8","items":["项1","项2"]},"right":{"label":"右侧","sublabel":"副标","color":"#667eea","items":["项1","项2"]}}
```

时间线 `timeline`:
```json
{"title":"标题","nodes":[{"year":"2024","label":"节点1","desc":"描述","color":"#667eea","icon":"🧠"}],"conclusion":"结论"}
```

能力图谱 `hub`:
```json
{"title":"标题","center":{"label":"中心","icon":"🤖"},"spokes":[{"icon":"📧","label":"节点1"}],"footnote":"注释"}
```

数据面板 `datapanel`:
```json
{"title":"标题","metrics":[{"value":"1157","unit":"条","label":"消息总数","color":"#667eea"}]}
```

金字塔 `pyramid`:
```json
{"title":"标题","layers":[{"label":"顶层","desc":"描述","color":"#667eea"},{"label":"中间层","desc":"描述"},{"label":"底层","desc":"描述"}]}
```

百分比 `percentage`:
```json
{"title":"标题","bars":[{"label":"GPT-4","value":92,"unit":"%","color":"#667eea"},{"label":"Claude","value":95}],"footnote":"注释"}
```

**关键优势**：
- 中文字体完美渲染（PingFang SC / Microsoft YaHei）
- 2x Retina 高清截图
- 配色与文章主题色统一（蓝紫渐变 #667eea → #764ba2）
- 布局精准可控，像素级精确
- 速度极快（每张 < 2 秒）

#### 3b. AI 生成概念图（每篇 2-4 张）

用 Cursor 内置 GenerateImage 工具生成与文章段落含义匹配的概念图/插图。这是补齐配图密度的关键手段。

**适用场景**：
- 文章中描述抽象概念、流程、对比的段落（如"AI帮人造工具"、"压缩前后对比"）
- 缺少网络真实图和信息图的章节
- 需要视觉比喻来增强理解的地方

**生成要求**：
- 描述（description）必须具体：主体 + 布局 + 风格 + 色调 + 约束
- 色调与文章主题色一致（基础版蓝紫、幽默版橙黄、沉重版灰红）
- 指定 `No text` 避免AI生成错误文字
- 图片保存到 `article_images/` 目录，文件名语义化（如 `ai_smart_clip.png`）

**生成示例**：
```
GenerateImage:
  description: "A futuristic AI robot analyzing video frames on a holographic screen, 
  highlighting dynamic moments with orange glow. Modern tech illustration, 
  dark background with orange (#ff6b35) accent. No text."
  filename: "ai_smart_clip.png"
```

**铁律：每个缺图章节必须用 GenerateImage 补图，不可留白。**

#### 3c. 网络真实配图（每篇 2-3 张）

1. 根据文章内容确定需要的图片类型（产品图、场景图、技术图等）
2. 运行图片搜索脚本：
```bash
python3 scripts/fetch_images.py \
  --queries "搜索关键词1" "搜索关键词2" \
  --output article_images/
```
3. 支持从网页提取 og:image：
```bash
python3 scripts/fetch_images.py \
  --page-urls "https://example.com/article1" "https://example.com/article2" \
  --output article_images/
```
4. 自动验证图片有效性、自动压缩超大图片（默认 2MB 上限）
5. **铁律：宁缺毋错，无法确认内容的图片不用**

#### 3c. 多方案配图供选（重要流程）

**每个配图位提供多种方案让用户选择**，这是核心工作流：

1. 在文章中标记配图位：`### 📌 配图位 ①：描述（请选择一张）`
2. 每个配图位下方列出 2-3 种方案，格式：
```markdown
### 📌 配图位 ①：AI Agent 能力图谱（请选择一张）

**方案A — HTML+CSS 精准版：**
![【方案A】描述（HTML精准版）](article_images/xxx_html.png)

**方案B — AI生图版：**
![【方案B】描述（AI生图）](article_images/xxx_ai.png)

**方案C — 网络真实配图：**
![【方案C】描述（网络搜索图）](article_images/xxx_web.jpg)
```

3. **每个配图位可提供的方案来源**：
   - HTML+CSS 信息图（gen_infographic.py 生成）
   - AI 生图（Cursor GenerateImage 工具）
   - 网络真实图（fetch_images.py 搜索下载）
4. 生成包含所有方案的 HTML 预览，用户在浏览器中查看并告知选择
5. 用户选定后，删除未选方案，只保留最终图片，重新生成干净版 HTML

**图片位置规则**：
- 每个一级章节（`## 一、`）之后 2-3 段内必须有一个配图位
- 信息图紧跟对应的数据/分析段落
- 真实配图用于案例故事之后
- 避免连续两张图之间没有文字
- 图片描述会自动转为图注（`▲ 描述`）

**图片间距规则**：
- 最多连续 6-8 段纯文字后必须有一张图
- 整篇文章图片间距均匀分布

### Step 4：生成公众号HTML

运行 HTML 生成脚本：
```bash
# 基础版（默认）
python3 scripts/gen_article_html.py [--input article_draft.md]

# 幽默版（橙黄主题）
python3 scripts/gen_article_html.py --style humor [--input article_draft.md]
```

**脚本功能**：
- 读取 `article_draft.md` + `article_images/manifest.json`
- 将 Markdown 转换为微信兼容的 HTML（全部内联样式）
- 自动插入图片到指定位置
- 自动生成目录（≥3 个章节时）
- 自动聚合脚注为"参考文献"区
- 支持表格、提示框（tip/warning/note/info）、数据卡片
- 应用笔记侠风格排版
- 输出 `{topic}_{date}_wechat.html`

**微信兼容性要求**：
- 不用 `<div>`，用 `<section>` 替代
- 所有样式内联（style 属性），不用 `<style>` 块
- 图片宽度 100%，max-width: 677px
- 字体回退：-apple-system, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif

### Step 5：输出与交付

告知用户：
1. 文章 Markdown 路径：`article_draft.md`
2. 公众号 HTML 路径：`{topic}_{date}_wechat.html`
3. **使用方法**：在浏览器中打开 HTML → `Cmd+A` 全选 → `Cmd+C` 复制 → 粘贴到微信公众号后台编辑器
4. 图片文件夹路径：`article_images/`

## 质量检查清单

撰写完成后自检：
- [ ] 标题是否有吸引力？是否 13-20 字？
- [ ] 导语是否在 3 句内制造了悬念？
- [ ] 段落是否够短？有无超过 4 行的段落？
- [ ] 是否有 3+ 个加粗金句？
- [ ] 专业术语是否有中英文注释？
- [ ] 是否有具体数据支撑？
- [ ] 是否有 21:9 Banner 图？是否放在标题下方导语上方？
- [ ] 图片是否至少 8 张？是否每章都有图？是否三图源均有？
- [ ] Banner 是否已设为公众号封面缩略图？
- [ ] 表格/数据卡片是否排版正常？
- [ ] 提示框/引用框样式是否正确？
- [ ] 结尾是否有升华金句？
- [ ] HTML 排版是否美观？内联样式是否完整？
- [ ] 微信兼容性：无 div、无 style 块、无 class？

## 缺少配置时的提示

| 缺少项 | 提示文案 |
|--------|---------|
| Tavily API Key | `⚠ 缺少 Tavily API Key（素材搜索必需）。请在 ~/Documents/work_new/AI_study/md_total/secret-youge.md 的「Tavily Search API」段落中填入你的 API Key` |
| Playwright | `⚠ 缺少 Playwright。请运行：pip install playwright && playwright install chromium` |
| Brave Search API Key（可选） | `ℹ 未配置 Brave Search API Key，将仅使用 Tavily 搜索。如需备用搜索请在 secret-youge.md 中配置` |
| ~~Gemini API Key~~ | `ℹ 已移除。翻译/摘要/分析由 Agent 自身完成，无需外部 LLM API` |

## 快速安装（新环境部署）

```bash
# 1. Python 包
pip install -r requirements.txt

# 2. Playwright 浏览器
playwright install chromium

# 3. API Key — 统一存储在 secret-youge.md 或 profile.json
# 必需：tavily_api_key
# 可选：brave_search_api_key
# 注意：翻译/摘要/分析由 Agent 自身完成，无需 gemini_api_key
```

---

> 版本历史详见 `references/changelog.md`
