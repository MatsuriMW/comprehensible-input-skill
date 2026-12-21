---
name: comprehensible-input
slug: comprehensible-input
version: 1.2.0
displayName: "无痛英文阅读 · 可理解输入（Comprehensible Input）"
summary: "写给大学生与职场成年人的 i+1 英文阅读工具：把英文博客、外刊、技术文档量化调到 95%–98.4% 刚好顺滑读懂的甜点区，内置 71,000+ 词频表、句法门控、离线语音朗读、HTML/PDF/Obsidian/档案卡 PNG 输出与单文件网页版。"
tags: [english-learning, comprehensible-input, bionic-reading, cefr, reading, adults]
license: MIT
homepage: https://github.com/MatsuriMW/comprehensible-input-skill
description: "Krashen Comprehensible Input (i+1) English reading coach for returning adult learners with optional Bionic Reading (仿生阅读): diagnoses lexical/syntactic difficulty, adapts articles/docs to i+1 without dumbing down ideas, outputs HTML/PDF/Obsidian/chat, and exports Anki CSV. Triggers: 可理解输入、comprehensible input、i+1、仿生阅读、bionic reading、英文分级/降维/外刊改写、英文文章太难、测英语难度。Not for plain full-text translation."
---

# 无痛英文阅读 · 可理解输入（`comprehensible-input`）

专为**大学生与职场成年人**（尤其是很久没碰英语、看到英文博客/外刊/技术文档就下意识点全篇机翻的人）设计：**把阅读难度精准稳在 95.0%–98.4% 已知词甜点区 + 舒适句长**，再用确定性脚本配好渐进提示、离线朗读与可选仿生排版。

下文中 `<SKILL_DIR>` 指本 `SKILL.md` 所在目录的**真实绝对路径**（运行命令时直接替换为绝对路径，**不要假设宿主导出了 `$SKILL_DIR` 环境变量**）。脚本仅依赖 Python 3.9+ 标准库（Windows 请使用 `python` / `py -3` 并用 `--file <路径>` 代替 Bash heredoc）。若当前宿主环境**无法执行命令行 / Python**，直接跳到文末 **No-Shell Fallback**。

> **首屏快路径（First-Run Fast Path）**：如果用户首次使用就同时给了英文材料和大致水平（如「按日常重启 / 3200 词 / 四级上下处理这段」），**不要先连问好几个建档问题阻塞阅读**！直接用默认偏好（短文 `<= 400` 词走 `chat`，长文 `> 400` 词走 `html`；仿生默认开启，若用户说「不要加粗 / 关闭仿生」传 `--no-bionic`）在第一轮交付可读成品，末尾补一句「如需改默认格式、微调词汇档或单独建档（如工作技术 / 睡前外刊）随时说」。

> **成人零羞耻 & 反教材原则（全程遵守）**：
> - **绝不居高临下、绝不画红叉挑语法错、绝不把成年人感兴趣的话题改写成幼态教材文**。工作久了词汇退化完全正常，先顺滑读完第 1 篇比硬背词表重要 10 倍。
> - **没带文章时主动选题**：如果用户说「我想重启英语阅读，但不知道读什么」，直接给出 **3 个成年人感兴趣的方向**（AI/科技观察、职场/商业决策、心理/习惯/生活随笔），或直接按其水平现写一篇 350–450 词的 Substack 专栏风 `i+1` 短文开读。

---

## Step 0 — 加载全局配置、阅读档案 & 输出偏好

1. **查档案与配置**：先运行（支持多档案切换，如工作技术/日常外刊分档，或帮朋友/伴侣建档）：
   ```bash
   python3 "<SKILL_DIR>/scripts/profile_mgr.py" config --json
   python3 "<SKILL_DIR>/scripts/profile_mgr.py" get --json
   python3 "<SKILL_DIR>/scripts/profile_mgr.py" list --json
   ```
   - 若返回 `"exists": false` 且用户未提供水平：用轻松语气问 **1 个简短问题**：
     - 报个**大概体感**（支持直接传成人别名：`重启入门` ~2,000 / `日常重启` ~3,200 / `流畅起步` ~4,500 / `外刊门槛` ~6,500 / `原版进阶` ~10,000 / `深度原版` ~16,000；也兼容 CEFR / 四六级 / 雅思等参考锚点）
     - 或直接报大概词汇量（如 `3200` 词）
     - 拿不准就回「**测一下**」——发 [references/level-guide.md](./references/level-guide.md) 里的 **12 词速测（10 个阶梯真词 + 2 个防虚报干扰词）**，30 秒定位
   - 建档（`--role` 支持 `self` / `reader` / `student`，默认 `self`）：
     ```bash
     python3 "<SKILL_DIR>/scripts/profile_mgr.py" init --profile <id> --name "<名称>" --role <self|reader|student> --level "<体感别名或等级>" --activate
     # 或按词汇量连续定标：
     python3 "<SKILL_DIR>/scripts/profile_mgr.py" init --profile <id> --name "<名称>" --role <self|reader|student> --vocab-size <n> --activate
     ```
   - 其他常用档案管理：`rename` / `delete` / `unmark` / `unlog` / `export-json` / `import-json` / `import-card`（与网页版 `read.matsuri.site` 互通）。
2. **输出形态偏好（区分短文与长文）**：
   - 先由 Step 1 得出 `length_class`：`short`（`<= 400` 词）或 `long`（`> 400` 词）。
   - 若已有保存偏好：直接按偏好输出；若走快路径未设偏好：短文默认 `chat`、长文默认 `html`，文末一句话说明可切换为 `html` / `pdf` / `obsidian` / `chat` 并长期记住：
     ```bash
     python3 "<SKILL_DIR>/scripts/profile_mgr.py" set-prefs --profile <id> --short <fmt[,fmt]> --long <fmt[,fmt]>
     ```

---

## Step 1 — 获取素材 & i+1 双门控体检

支持四种输入：粘贴英文段落/博客/文档、本地文件、网页 URL（用当前宿主抓取工具获取正文）、或主题提示（原创专栏风短文）。

对**已有英文素材**（支持直接粘贴带 `**` / `<b>` 仿生标记或外层 ```` ``` ```` 代码块的文本，脚本会自动无损剥离），先运行体检脚本：

```bash
python3 "<SKILL_DIR>/scripts/analyze.py" --file <path> --profile <id> --json
```

简洁汇报体检结果（尽量说人话，少堆术语）：
- 词数与篇幅分类（`short` / `long`）、句数、**句法体感**（`syntax_label`：`轻松` / `适中` / `偏长难`，括号附 `FK` 与平均句长）
- **已知词覆盖率 %** 及判定区间（**95.0%–98.4% 甜点区**）
- 重点 `i+1` 新表达、超纲难词、已排除的专有名词/缩写、**本次命中的历史卡壳词（支持多词词块）**

按判定路由（若用户明确指定模式则以用户为准）：
- `sweet_spot`（95.0%–98.4%）→ **原文轻量脚手架**（Mode B）：保留原汁原味，只做轻提示 + 可选仿生。
- `too_hard`（< 90%）→ **i+1 降维改写**（Mode A）：保留思想深度、冷幽默和细节，拆长难句并替换 `i+2+` 词。
- `stretch`（90.0%–94.9%）→ 给用户一句话二选一：原文加注直接读，还是轻度降维到 96% 左右。
- `too_easy`（≥ 98.5%）→ 提示已在舒适泛读区，直接开读或提议上调 `+500` 词 / 换更深文章。

---

## Step 2 — 改写 / 生成 & 构造 i+1 词块注释

需要**降维改写**或**原创生成**时，先读 [references/level-guide.md](./references/level-guide.md)。

- **双门控闭环校验**：任何改写稿或原创稿完成后，**必须重跑 `analyze.py`** 确认：
  1. 词汇覆盖率落在 **`95.0% <= known_coverage_pct < 98.5%`**；
  2. 句法门控通过 **`syntax_ok == true`**（防止“词都常见但句子 30 词长”）。
- **保留原文对照**：降维改写时，把原稿段落放进 `session.json` 的 `original_paragraphs`（HTML 阅读器会自动在正文下方渲染默认折叠的「对照原文」抽屉，不剧透、读完随时核对）。
- **挑选词块**：每 500 词挑 **8–18 个**高迁移价值的 `i+1` 词或短语（短语优先），**优先包含 `recycled_stumbled_words`**。
- **反翻译腔注释**：`en_gloss` 用不高于学习者当前水平 `i` 的简明英语写；`note` 给 1 条具体搭配或语域提示；`zh_gloss` 控制在 2–6 字兜底。
- **读后随记引子（`reflection`）**：留 **1 个**成年人真正愿意聊一句的观点钩子（而非阅读理解考试题），中英文回复都接受。
- 写入临时会话 JSON：

```json
{
  "title": "标题",
  "subtitle": "副标题或来源简注（可选）",
  "source": "原始链接或出处（可选）",
  "date": "YYYY-MM-DD",
  "learner": { "profile_id": "self", "name": "我的阅读档案", "level": "B1" },
  "mode": "adapt",
  "diagnosis": {
    "word_count": 420,
    "fk_grade": 7.6,
    "fre": 66.2,
    "known_coverage_pct": 96.8,
    "syntax_ok": true,
    "syntax_label": "轻松",
    "syntax_warning": null,
    "verdict": "sweet_spot",
    "note": "落在 95%–98.4% 理想 i+1 甜点区"
  },
  "paragraphs": ["Adapted paragraph 1..."],
  "original_paragraphs": ["Optional original paragraph 1..."],
  "glosses": [
    {
      "term": "friction",
      "forms": ["friction"],
      "tier": "i+1",
      "pos": "n.",
      "ipa": "/ˈfrɪk.ʃən/",
      "en_gloss": "the small effort or resistance that slows something down",
      "zh_gloss": "阻力、摩擦",
      "note": "常搭配 productive ~ / remove ~",
      "recycled": false
    }
  ],
  "reflection": [
    "Which part of this argument rings truest to your own work or daily life?"
  ]
}
```

---

## Step 3 — 确定性渲染（严禁手写加粗标签！）

在可执行脚本的环境下，**一律**调用 `render.py` 渲染——不要在回复里手敲 `**Bio**nic` 或 `<b>`。若用户不喜欢仿生加粗，传 `--no-bionic`。

```bash
python3 "<SKILL_DIR>/scripts/render.py" \
  --input <session.json> \
  --profile <id> \
  --formats <html,pdf,obsidian,chat,card> \
  --fixation <profile.bionic.fixation> \
  --saccade <profile.bionic.saccade> \
  --verify-pdf
```

说明：
- 交互式 HTML 阅读器已内置：**全局偏好跨文章持久化**、**专注模式**、**离线 Web Speech API 朗读（单词 + 整段跟读）**、点词先英英再中文、默认折叠的「对照原文」抽屉、**微信长按保存 `1080×1440` PNG 档案卡预览**。
- `pdf` 渲染为杂志感「英文沉浸阅读单」，找不到本机 Chrome/Chromium/Edge 时优雅降级为 `.print.html`。
- `obsidian` 绝不包含 `==...==` 和随意 `#标签`，安全转义 HTML 与链接。
- `chat` 单独输出（未显式传 `--out-dir`）时直接打印到 stdout，**原样贴进对话**。
- **此时不要调用 `log-reading`**——等用户读完反馈后再入账（Step 4）。

---

## Step 4 — 读后 30 秒轻收获卡 + 入账 + 档案卡 PNG

> **红线：绝不在发阅读材料时附带中文全文大意剧透**。只有用户说「读完了」、聊了一句感想或贴回反馈后，才入账并生成收获卡。

1. **记录本次阅读（去重安全 + 永久累计统计）**：
   ```bash
   python3 "<SKILL_DIR>/scripts/profile_mgr.py" log-reading --profile <id> --title "<标题>" --word-count <n> --coverage <pct> --mode <mode>
   ```
2. **回收生词反馈（自动补全释义供 Anki CSV 挖空导出）**：
   ```bash
   python3 "<SKILL_DIR>/scripts/profile_mgr.py" mark --profile <id> --known "<w1,w2>" --stumbled "<w3,w4>" --context "<原句>" --gloss-json <session.json>
   python3 "<SKILL_DIR>/scripts/profile_mgr.py" stats --profile <id> --json
   ```
   若用户顺口说「**整体偏难 / 偏简单**」，平滑微调：
   ```bash
   python3 "<SKILL_DIR>/scripts/profile_mgr.py" set-prefs --profile <id> --adjust-vocab -500   # 或 +500
   ```
3. **输出「30 秒读后收获卡」（不超过 10 行）**：
   - **内容回应**：如果用户写了想法（哪怕只有一句中文吐槽或磕绊的英文），先真诚接住观点；如果用了英文，顺带示范一句更自然的表达（不挑错），再用 1 句凝练核心洞察。
   - **语言增量**：`今日拿下`（突出 `graduated_from_stumbled`）· `核心词块`（2–3 个高迁移搭配）· `下篇待复现`（本次卡壳词，不用硬背）。
   - **累计进度**：引用 `stats` 真实数据。
4. **生成 3:4 阅读档案卡 PNG（`1080×1440`）**：
   ```bash
   python3 "<SKILL_DIR>/scripts/render.py" --input <session.json> --profile <id> --formats card --out-dir <out-dir> --slug <slug>
   ```
5. **可选导出 Anki CSV**：当 `profile_mgr.py candidates --min-count 2` 出现反复卡壳词时，**轻轻提一句**是否要导出；用户确认后按 [references/flashcard-bridge.md](./references/flashcard-bridge.md) 执行。

---

## No-Shell Fallback（纯对话 / 无脚本环境自动降级）

如果当前客户端无法运行 Python 脚本（如网页版 ChatGPT / Claude Projects / Gemini）：
1. 跳过脚本，按 [references/level-guide.md](./references/level-guide.md) 诚实估算覆盖率与句长（明确标注「估算」）。
2. 默认渲染仿生阅读（前 ~40% 字母加粗，标点留在 `**` 外侧，用户说关闭则不加粗）；超过 350 词时按 ~300 词分段。
3. 末尾附精简「English First」词块表、1 个成年人值得聊的读后随记引子，以及可复制的 `【我的阅读档案卡】`（后续可导入 `read.matsuri.site` 或 CLI `import-card`）。
