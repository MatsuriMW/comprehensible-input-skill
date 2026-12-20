---
name: comprehensible-input
slug: comprehensible-input
version: 1.0.0
displayName: "可理解输入 + 仿生阅读（Comprehensible Input）"
summary: "把英文文章量化调到 95%–98% 已知词甜点区的可理解输入（i+1）与确定性仿生阅读闭环，内置 35,000 词离线词频表、HTML/PDF/Obsidian/档案卡 PNG 四形态输出、单文件莫兰迪离线网页版与豆包零门槛配置。"
tags: [english-learning, comprehensible-input, bionic-reading, cefr, reading]
license: MIT
homepage: https://github.com/MatsuriMW/comprehensible-input-skill
description: Assist Krashen Comprehensible Input (i+1) English reading paired with deterministic Bionic Reading (仿生阅读). Diagnoses text difficulty (Flesch-Kincaid / FRE + lexical coverage against 95%–98% sweet spot), adapts overly hard authentic material down to i+1 without dumbing down ideas, scaffolds sweet-spot originals with non-intrusive English-first glosses, tracks multiple learner profiles (self + students), remembers separate short/long output preferences (interactive HTML reader, printable PDF, Obsidian Markdown, or chat rendering), exports recurring stumbled words to Anki CSV (or optional flashcard adapter), and falls back cleanly in no-shell chat environments. Make sure to use this skill whenever the user mentions 可理解输入, comprehensible input, i+1, i+1 改写, 仿生阅读, bionic reading, 英文分级阅读, 降维改写, 外刊改写, 英文文章太难, 读不下去, 给学生改英文阅读材料, 原版文章脚手架, 测英语文章难度, or pastes/links an English article asking to read it comfortably at their level — even if they don't name all parts at once. Do NOT use for plain full-text translation or general Socratic concept tutoring (`socratic-tutor`).
---

# Comprehensible Input + Bionic Reading (`comprehensible-input`)

把 Krashen 的「**可理解输入（i+1）**」真正落地：**先量化控制难度（95%–98% 已知词甜点区）**，再用**确定性脚本**生成不打断心流的渐进提示与仿生排版，把读英文从「查词典受刑」变成「持续有获得感的阅读」。

下文中 `$SKILL_DIR` 指本 `SKILL.md` 所在的目录，脚本位于 `$SKILL_DIR/scripts/`（仅依赖 Python 3.9+ 标准库，跨平台兼容 macOS / Windows / Linux）。若当前宿主环境**无法执行命令行 / Python**，直接跳到文末 **No-Shell Fallback**。

---

## Step 0 — 加载全局配置、学习者画像 & 输出偏好

1. **查档案与配置**：先运行（用户点名给某个学生/他人准备时，先 `list` 看现有档案）：
   ```bash
   python3 "$SKILL_DIR/scripts/profile_mgr.py" config --json
   python3 "$SKILL_DIR/scripts/profile_mgr.py" get --json
   # 多学习者列表：
   python3 "$SKILL_DIR/scripts/profile_mgr.py" list --json
   ```
   - 若返回 `"exists": false`：只问 **2 个问题**建档：
     - **① 谁读 & 当前阅读水平**（三选一，哪种方便给哪种）：
       - 报考试 / CEFR（如中考、高考、四级、六级、雅思 6.5、B2）
       - 直接报测过的阅读词汇量（如 `4500` 词 / `7000` 词，脚本会连续插值更准）
       - 拿不准就回「**测一下**」——发 [references/level-guide.md](./references/level-guide.md) 里的 **10 个阶梯词**，30 秒按秒懂个数定初始词汇量
   - 建档（`--level` 与 `--vocab-size` 可任选其一，或同时提供）：
     ```bash
     python3 "$SKILL_DIR/scripts/profile_mgr.py" init --profile <id> --name "<名称>" --role <self|student> --level "<等级或中文别名>" --activate
     # 或按词汇量连续定标：
     python3 "$SKILL_DIR/scripts/profile_mgr.py" init --profile <id> --name "<名称>" --role <self|student> --vocab-size <n> --activate
     ```
2. **输出形态偏好（必须区分短文与长文）**：
   - 先由 Step 1 得出 `length_class`：`short`（`<= 400` 词）或 `long`（`> 400` 词）；若用户要求生成指定字数的短文，按目标字数预判。
   - 检查档案里 `output_prefs.short` / `output_prefs.long`：
     - **若是 `null`（首次遇到该篇幅）**：把以下 **4 种选项全部列出来**请用户选，并说明选择后会自动记住（也可一次同时设好短文和长文默认值）：
       1. `html` — 独立交互式 HTML 阅读器（真字重渐变、滑块调仿生强度/间隔、点词先英英再中文、记录卡壳词）
       2. `pdf` — 可打印 A4 PDF（自动调用本机 Chrome/Chromium/Edge 无头打印，找不到浏览器时自动降级为可打印 `.print.html`）
       3. `obsidian` — Obsidian Markdown 笔记（折叠式词汇表与微巩固，`<b>` 排版兼容 Obsidian 与各类 Markdown 编辑器）
       4. `chat` — 对话内直接渲染（适合几百词短文快速开读）
     - 用户选定后**立即保存**：
       ```bash
       python3 "$SKILL_DIR/scripts/profile_mgr.py" set-prefs --profile <id> --short <fmt[,fmt]> --long <fmt[,fmt]>
       ```
     - 若用户选了 `obsidian` 且 `config.obsidian_dir` 为 `null`，顺带问一次保存目录并用 `profile_mgr.py config --obsidian-dir "<路径>"` 记住（可选配 `--obsidian-wikilinks "词1,词2"`）。
     - **若已有保存偏好**：直接按偏好输出，只在回复开头用一句话提示「按 `<名称>`（`<等级>`）· `<短/长文>` 默认格式 `<偏好>` 处理，如需临时更换或修改默认随时说」。

---

## Step 1 — 获取素材 & i+1 难度体检

支持四种输入：粘贴英文段落、本地文件、网页 URL（用当前宿主提供的网页抓取工具获取正文）、或主题提示（原创生成）。

对**已有英文素材**，先运行体检脚本：

```bash
python3 "$SKILL_DIR/scripts/analyze.py" --file <path> --profile <id> --json
# 或 stdin：
python3 "$SKILL_DIR/scripts/analyze.py" --profile <id> --json <<'EOF'
<英文正文>
EOF
```

向用户简洁汇报体检结果：
- 词数与篇幅分类（`short` / `long`）、句数、平均句长
- 可读性：`FRE` 与 `FK Grade`
- **已知词覆盖率 %** 及判定区间（标出是否落在 **95%–98.4% 甜点区**）
- 重点 `i+1` 目标词、`i+2+` 高难生词、已排除的专有名词、**本次命中的历史卡壳词（`recycled_stumbled_words`）**

按判定路由（若用户明确指定模式则以用户为准）：
- `sweet_spot`（95%–98.4%）→ **原文轻量脚手架**（Mode B）：保留原汁原味，只做仿生 + 轻提示。
- `too_hard`（< 90%）→ **i+1 降维改写**（Mode A）：保留思想深度与趣味，拆长难句并替换 `i+2+` 词。
- `stretch`（90%–94.9%）→ 给用户一句话二选一：原文硬啃加脚手架，还是轻度降维到 96% 左右。
- `too_easy`（≥ 98.5%）→ 提示已接近泛读区，直接仿生开读或提议升半档 / 换更难素材。

---

## Step 2 — 改写 / 生成 & 构造 i+1 词块注释

需要**降维改写**或**原创生成**时，先读 [references/level-guide.md](./references/level-guide.md)。

- **闭环校验**：任何改写稿或原创稿完成后，**必须重跑 `analyze.py`** 确认最终覆盖率落在 `95%–98.5%`（不够就继续压 `i+2+`，太简单就补回 2–4 个真实 `i+1` 表达）。
- **挑选词块**：每 500 词挑 **8–18 个**最值得记的 `i+1` 词或短语（短语优先于拆开的单字），**优先包含 `recycled_stumbled_words`**。
- **反翻译腔注释**：`en_gloss` 用不高于学习者当前等级 `i` 的简明英语写；`note` 给 1 条具体搭配或语域提示；`zh_gloss` 控制在 2–6 字兜底。
- 把结果写进临时会话 JSON：

```json
{
  "title": "标题",
  "subtitle": "副标题或来源简注（可选）",
  "source": "原始链接或出处（可选）",
  "date": "YYYY-MM-DD",
  "learner": { "profile_id": "self", "name": "我（自学）", "level": "B2" },
  "mode": "scaffold",
  "diagnosis": {
    "word_count": 480,
    "fk_grade": 9.2,
    "fre": 59.1,
    "known_coverage_pct": 96.5,
    "verdict": "sweet_spot",
    "note": "落在 95%–98.4% 理想 i+1 甜点区"
  },
  "paragraphs": [
    "Paragraph 1...",
    "## Subheading (optional)",
    "Paragraph 2..."
  ],
  "glosses": [
    {
      "term": "ubiquitous",
      "forms": ["ubiquitous"],
      "tier": "i+1",
      "pos": "adj.",
      "ipa": "/juːˈbɪk.wɪ.təs/",
      "en_gloss": "seeming to be everywhere at once",
      "zh_gloss": "无处不在的",
      "note": "常搭配 become ~ / ~ in modern life",
      "recycled": false
    }
  ],
  "reflection": [
    "Summarize the core idea in 1–2 short English sentences."
  ]
}
```

---

## Step 3 — 确定性仿生渲染（严禁手写加粗标签！）

在可执行脚本的环境下，**一律**调用 `render.py` 渲染仿生阅读排版——不要在回复里手敲 `**Bio**nic` 或 `<b>`，避免位置漂移、漏词或误伤 URL/代码块/中文。

```bash
python3 "$SKILL_DIR/scripts/render.py" \
  --input <session.json> \
  --profile <id> \
  --formats <html,pdf,obsidian,chat,card> \
  --fixation <profile.bionic.fixation> \
  --saccade <profile.bionic.saccade> \
  --verify-pdf
```

说明：
- 传入 `--profile <id>` 会自动把累计阅读统计注入交互式 HTML 阅读器（供页底「**下载阅读档案卡 PNG**」按钮离线生成 `1080×1440` 卡片），以及 `card` 格式 PNG。
- 输出目录与 Obsidian 路径默认自动从 `config.json` 读取（`default_out_dir`、`obsidian_dir`、`obsidian_wikilinks`）；需要临时覆盖时可传 `--out-dir` / `--obsidian-dir` / `--wikilinks`。
- `obsidian` 输出**仅当用户选了 `obsidian`** 时才写入；输出中绝不包含 `==...==`（防误触发挖空卡插件）和随意 `#标签`。
- `pdf` / `card` 会自动探测本机 Chrome/Chromium/Edge（找不到时分别优雅降级为 `.print.html` 与 `.card.html`）；macOS 下 `pdf` 带 `--verify-pdf` 自动用 Swift `PDFKit` 校验。
- `chat` 单独输出（未显式传 `--out-dir`）时直接打印到 stdout，**原样贴进对话**。
- 完成后记录本次阅读：
  ```bash
  python3 "$SKILL_DIR/scripts/profile_mgr.py" log-reading --profile <id> --title "<标题>" --word-count <n> --coverage <pct> --mode <mode>
  ```

---

## Step 4 — 读后 30 秒轻收获卡 + 可下载档案卡 PNG

> **红线：绝不在发阅读材料时附带中文全文大意剧透**。只有用户说「读完了」、写完 1–2 句复述或贴回反馈后，才生成收获卡。

1. **轻量收尾**：发文章时只留 1–2 个理解或 1–2 句英文复述题，绝不把阅读变成刷题考试。
2. **回收反馈与统计**：用户粘贴 HTML 阅读器的反馈块、或说出「这次认识 X、卡壳 Y」时，运行：
   ```bash
   python3 "$SKILL_DIR/scripts/profile_mgr.py" mark --profile <id> --known "<w1,w2>" --stumbled "<w3,w4>" --context "<来源或原句>"
   python3 "$SKILL_DIR/scripts/profile_mgr.py" stats --profile <id> --json
   ```
   若用户顺口反馈「**整体偏难 / 偏简单**」，微调 `vocab_size`（比跳整档更顺滑）：
   ```bash
   python3 "$SKILL_DIR/scripts/profile_mgr.py" set-prefs --profile <id> --adjust-vocab -500   # 或 +500
   ```
3. **输出「30 秒读后收获卡」（控制在 10 行以内）**：
   - **内容收获**：若用户写了英文复述，先示范一句更自然地道的说法（不画红叉挑语法错），再用 1 句中文凝练本文最核心的观点/洞察。
   - **语言增量**：`今日拿下`（尤其突出 `graduated_from_stumbled` 曾卡壳今标熟的词）· `核心词块`（挑 2–3 个高迁移搭配）· `下篇待复现`（本次卡壳词，不用硬背）。
   - **累计进度**：直接引用 `stats` 真实数据（`累计 N 篇 · X,XXX 词 · 当前标定 ~XXXX 词`），并留无压力下一步（微调 `±500` 词 / 导 Anki / 下一篇）。
4. **生成可下载的 3:4 阅读档案卡 PNG（`1080×1440`）**：
   - 在临时 `session.json` 写入 `takeaway`、`graduated_words`、`key_chunks`、`stumbled_words`，运行：
     ```bash
     python3 "$SKILL_DIR/scripts/render.py" --input <session.json> --profile <id> --formats card --out-dir <out-dir> --slug <slug>
     # 或直接从档案一键出卡（无需 session.json）：
     python3 "$SKILL_DIR/scripts/render.py" --card-only --profile <id> --out-dir <out-dir> --slug <slug>
     ```
   - 同时提醒用户：在交互式 HTML 阅读器底部也可以随时点「**下载阅读档案卡 PNG**」离线保存。
5. **可选制卡 / 导出 Anki**：当 `profile_mgr.py candidates --min-count 2` 出现反复卡壳的高频词时，**轻轻提一句**是否要导出复习；用户确认后，先读 [references/flashcard-bridge.md](./references/flashcard-bridge.md)（默认通用 Anki CSV，或按 `config.flashcard_adapter` 交给已安装的制卡 skill）。

---

## No-Shell Fallback（纯对话 / 无脚本环境自动降级）

如果当前客户端无法运行 Python 脚本（如网页版 ChatGPT / Claude Projects / Gemini）：
1. 跳过 `profile_mgr.py` / `analyze.py` / `render.py`，改用 [references/level-guide.md](./references/level-guide.md) 里的等级词汇范围做**诚实估测**（明确标注为「估算」）。
2. 在对话里直接渲染仿生阅读：只加粗英文词前 ~40% 字母（` **Bio**nic`），标点符号严格放在 `**` 外侧，跳过中文、数字、URL 与代码块；超过 350 词时主动按 ~300 词分段输出以免截断。
3. 末尾附精简「English First」词块表、1–2 个复述问题，以及一块可复制的 `【我的阅读档案卡】`（记录等级、短/长文偏好与卡壳词）方便下次贴回继续。
