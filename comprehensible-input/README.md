# Comprehensible Input + Bionic Reading (`comprehensible-input`)

把 Krashen 的「**可理解输入（`i+1`）**」与 **仿生阅读（Bionic Reading）** 结合起来的开源阅读辅助工具：先量化检查材料是否落在 **95%–98% 已知词甜点区**，再做「保留深度的降维改写」或「不打断心流的原文脚手架」，并用确定性排版生成顺滑的阅读体验。

## 两种用法（按需选择）

| 人群 | 用哪个 | 依赖 |
| --- | --- | --- |
| **使用 Agent 工具**（Claude Code / Codex / Cursor / Antigravity 等） | 把整个目录装进你的 Skills 目录，直接对话调用 | Python 3.9+（**零第三方依赖**，跨平台 macOS / Windows / Linux） |
| **只用网页版 AI**（ChatGPT / Claude 网页版 / Gemini Gems / Kimi 等） | 复制 [web-prompt.md](./web-prompt.md) 作为系统提示词或新对话开场 | 零安装、零代码 |

> 给**学生**分发阅读材料时，学生不需要安装任何东西——直接把生成的单个离线 `.html`（双击即开，可调仿生强度与点词查英英）或 A4 `.pdf` 讲义发给学生即可。

## 核心能力（Agent Skill 版）

- **客观 `i+1` 难度体检（`scripts/analyze.py`）**：离线内置 35,000 条 Zipf 词频表（`assets/en_zipf.tsv.gz`，158 KB），计算 `FRE`、`FK Grade`、已知词覆盖率，支持轻量词形还原、英美拼写回退、专有名词过滤与历史卡壳词复现检测。
- **多学习者档案与偏好记忆（`scripts/profile_mgr.py`）**：支持自学 + 多学生档案切换；支持 **考试/CEFR、直接报词汇量连续 Zipf 插值、或 10 词 30 秒速测** 三选一建档（读完可 `--adjust-vocab ±500` 动态微调）；分开记住短文（≤ 400 词）与长文（> 400 词）各自的默认输出形态；追踪已知词与反复卡壳词，支持一键导出标准 **Anki CSV**（`export-anki`）。
- **确定性仿生渲染（`scripts/render.py`）**：
  1. **交互式离线 HTML 阅读器**：零 CDN，暖纸 / 羊皮 / 夜间三主题、衬线/无衬线、仿生开关 / 强度 / 眼跳间隔实时调整、点击词块先英英后按需展开中文、自由点词标卡壳、一键复制反馈给 AI。
  2. **可打印 A4 PDF 讲义**：自动探测本机 Chrome / Chromium / Edge 无头导出（找不到浏览器时自动降级为带 `@media print` 样式的 `.print.html`，浏览器 `Cmd/Ctrl+P` 另存为 PDF）；macOS 下支持 Swift `PDFKit` 自动校验中英文可提取性与导出预览图。
  3. **Obsidian Markdown**：使用 `<b>` 和 `<u><sup>n</sup>`，不产生 `==...==` 挖空误触，不写随意 `#标签`，词汇表与微巩固默认折叠在 callout 里。
  4. **对话内直出 Markdown**：标点严格留在 `**...**` 外侧，适合短文快速开读。

## 目录结构

```text
comprehensible-input/
├── SKILL.md                  # Agent Skill 主指令（支持无 Shell 环境自动降级）
├── README.md                 # 使用与分享说明
├── web-prompt.md             # 网页 AI 免安装单页提示词
├── assets/
│   └── en_zipf.tsv.gz        # 离线 35,000 词 Zipf 词频表
├── references/
│   ├── level-guide.md        # A1–C2 ↔ 考试对照与 i+1 改写校验原则
│   └── flashcard-bridge.md   # 高频卡壳词导出 Anki CSV / 可选制卡桥接
├── scripts/
│   ├── profile_mgr.py        # 档案、输出偏好、配置与 Anki 导出
│   ├── analyze.py            # 可读性与词频覆盖率分析
│   ├── render.py             # 四形态确定性渲染器
│   ├── benchmark.py          # 量化基准（分级单调性、仿生精确率、Agent vs Web 对照）
│   └── test_suite.py         # 自包含单元测试与可移植性检查
└── evals/
    ├── corpus_levels.json    # 12 篇 A1–C2 语料 + 18 条对抗归一化用例
    ├── cases.json            # 3 组 Agent vs Web 对照改写用例
    ├── runs/                 # 对照评测记录
    └── results.json          # 最新基准跑分
```

## 常用触发词

- 中文：`可理解输入`、`i+1`、`i+1 改写`、`仿生阅读`、`英文分级阅读`、`降维改写`、`外刊改写`、`英文文章太难`、`读不下去`、`给学生改英文阅读材料`、`原版文章脚手架`、`测英语文章难度`
- 英文：`comprehensible input`、`bionic reading`

## 运行测试与基准

```bash
python3 scripts/test_suite.py
python3 scripts/benchmark.py
```
