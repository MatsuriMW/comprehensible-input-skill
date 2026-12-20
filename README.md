# comprehensible-input-skill

把 Krashen 的「**可理解输入（`i+1`）**」与 **仿生阅读（Bionic Reading）** 结合起来的开源阅读辅助套件。

核心思路不是「看感兴趣的东西就行」，也不是把文章拍扁成小学生英语，而是**先量化控制材料难度落在 95%–98.4% 已知词甜点区**，再做「保留思想深度的降维改写」或「不打断心流的原文脚手架」，并用确定性的仿生排版降低眼动阻力。

---

## 两种版本（按场景选）

| 版本 | 适合谁 | 怎么用 | 依赖 |
| --- | --- | --- | --- |
| **Agent Skill 完整版** | 使用 Claude Code / Codex / Cursor / Antigravity 等本地 Agent 的用户 | 见下方「安装」 | Python 3.9+（**零第三方依赖**，跨平台 macOS / Windows / Linux） |
| **网页 AI 免安装版** | 只用 ChatGPT / Claude 网页版 / Gemini Gems / Kimi / 豆包等的用户 | 直接复制 [web-prompt.md](./web-prompt.md) 作为系统提示词或开场消息 | 零安装、零代码 |

> **给学生发材料？** 学生不用装任何东西——直接把 Agent Skill 产出的单个离线 `.html` 阅读器（双击即开，可调仿生强度、点词先英英再中文、记录卡壳词）或 A4 `.pdf` 讲义发过去即可。

---

## 版本一：Agent Skill 完整版安装

```bash
git clone https://github.com/MatsuriMW/comprehensible-input-skill.git
cd comprehensible-input-skill

# Claude Code 全局
./install.sh

# Codex
./install.sh --codex

# Google Antigravity
./install.sh --antigravity

# 仅安装到某个项目
./install.sh /path/to/your/project
```

装完直接发一段英文、文章链接或主题提示，比如：
- 「按 B2 / 雅思 6.5 帮我用可理解输入 + 仿生阅读处理这篇文章」
- 「给中考水平的学生生成一篇 300 词关于 AI 的 `i+1` 阅读材料」

首次使用会问你 **① 谁读 & 大致等级**，以及 **② 短文（≤ 400 词）/ 长文（> 400 词）各自偏好的输出形态**，之后自动记住。

### 核心能力

1. **客观 `i+1` 难度体检（`scripts/analyze.py`）**：离线内置 35,000 条 Zipf 词频表（`assets/en_zipf.tsv.gz`，158 KB），计算 `FRE`、`FK Grade`、已知词覆盖率，支持轻量词形还原、英美拼写回退、专有名词过滤、历史卡壳词复现检测，以及改写稿闭环回测。
2. **多学习者档案与偏好记忆（`scripts/profile_mgr.py`）**：支持自学 + 多学生档案切换；分开记住短文与长文的默认输出格式；追踪已知词与反复卡壳词，支持一键导出标准 **Anki CSV**（`export-anki`）。
3. **四形态确定性仿生渲染（`scripts/render.py`）**：
   - **独立离线 HTML 阅读器**：零 CDN，暖纸 / 羊皮 / 夜间三主题、衬线/无衬线、仿生开关 / 强度 / 眼跳间隔实时调整且不破坏弹窗事件、点词先英英后按需展开中文、自由点词标卡壳、一键复制反馈给 AI。
   - **可打印 A4 PDF 讲义**：自动探测本机 Chrome / Chromium / Edge 无头导出（未安装时自动降级为带 `@media print` 样式的 `.print.html`，浏览器 `Cmd/Ctrl+P` 另存为 PDF）；macOS 下支持 Swift `PDFKit` 自动校验中英文可提取性。
   - **Obsidian Markdown**：使用 `<b>` 和 `<u><sup>n</sup>`，不生成 `==...==` 挖空误触，不写随意 `#标签`，词汇表与微巩固默认折叠在 callout 中。
   - **对话内直出 Markdown**：标点严格留在 `**...**` 外侧，适合短文快速开读。
4. **无 Shell 自动降级**：若把 `SKILL.md` 放进无法执行 Python 的宿主环境，会自动退化为纯对话版流程，不会报错卡死。

---

## 版本二：网页 AI 免安装版

打开 [web-prompt.md](./web-prompt.md)，整段复制为 ChatGPT Custom Instructions / Claude Project 指令 / Gemini Gem / 新对话第一条消息即可。

- 覆盖冷启动建档、诚实难度估算、保留深度的 `i+1` 改写、干净的仿生阅读排版（长文按 ~300 词分段防截断）、English-First 词块表、1–2 个轻量复述题。
- 文末生成可复制的 `【我的阅读档案卡】`，换新对话时贴回去即可继续。

---

## 仓库结构

```text
comprehensible-input-skill/
├── README.md
├── LICENSE                     # 代码/提示词 MIT；词频表来自 wordfreq (CC BY-SA 4.0)
├── install.sh                  # 一键安装到 Claude Code / Codex / Antigravity / 项目
├── sync.sh                     # 维护者同步脚本
├── web-prompt.md               # 网页 AI 免安装单页提示词（同步自 skill 目录）
└── comprehensible-input/       # Agent Skill 本体
    ├── SKILL.md
    ├── README.md
    ├── web-prompt.md
    ├── assets/en_zipf.tsv.gz
    ├── references/
    │   ├── level-guide.md
    │   └── flashcard-bridge.md
    └── scripts/
        ├── profile_mgr.py
        ├── analyze.py
        ├── render.py
        └── test_suite.py
```

## 个人配置（与仓库解耦）

学习档案与个人路径保存在 `~/.config/comprehensible-input/`（可通过 `CI_CONFIG_DIR` 或 `--config-dir` 覆盖）：

```bash
python3 comprehensible-input/scripts/profile_mgr.py config \
  --out-dir "~/Documents/Comprehensible-Input" \
  --obsidian-dir "<你的 Obsidian 目录>" \
  --obsidian-wikilinks "英语学习,可理解输入" \
  --flashcard-adapter "generic"
```

## 自检测试

```bash
python3 comprehensible-input/scripts/test_suite.py
```

## License

- 代码、脚本与提示词：**MIT License**（见 [LICENSE](./LICENSE)）。
- 内置词频表 `comprehensible-input/assets/en_zipf.tsv.gz` 派生自 [`wordfreq`](https://github.com/rspeer/wordfreq)（Robyn Speer / Luminoso Technologies, Inc.），遵循 **CC BY-SA 4.0**。
