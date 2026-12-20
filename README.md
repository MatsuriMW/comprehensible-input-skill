# 可理解输入 + 仿生阅读 Skill（comprehensible-input）

> 「可理解输入」不是找感兴趣的内容硬啃；核心是把**已知词覆盖率稳在 95%–98% 的甜点区**，再用最少的视觉阻力让你一路读下去。

很多谈 Krashen 二语习得的内容把「可理解输入」讲成了「看自己感兴趣的东西」，却绕开了最关键的工程问题：**到底多难才算 `i+1`？遇到超纲词怎么处理才不打断心流？**

这个开源套件把这件事做成了可量化、可复现的闭环：**先用离线 35,000 词频表给文章体检** → 过难就**保留深度降维改写**（并重跑脚本回测直到真落进 95%–98.4%）→ 刚好就**只加轻量英英优先脚手架** → 最后用**确定性脚本**渲染成仿生阅读成品。Claude Code、Codex、Antigravity 等本地 Agent 能跑完整闭环；只用网页版 AI 的人，也有零安装的 [`web-prompt.md`](./web-prompt.md)。

[English summary](#english)

---

## 同一篇文章，处理前后

![交互式 HTML 阅读器预览：暖纸主题、仿生强度/眼跳间隔实时调整、折叠难度体检卡片、词块虚线标注](docs/html-reader.png)

<details open>
<summary>改前 vs 改后（真实 B1 / 高考用例，完整跑分见下文 Benchmark）</summary>

| | 原文（节选） | 闭环改写到 B1 `i+1`（复现卡壳词 `cognitive`） |
| --- | --- | --- |
| **文本** | Contemporary pedagogical discourse routinely conflates mere emotional engagement with genuine linguistic acquisition, overlooking the rigorous calibration required to sustain cognitive momentum. When learners confront recalcitrant passages saturated with arcane terminology, convoluted subordinate clauses, and elliptical idioms, their finite working memory becomes inundated long before semantic synthesis can occur. | Many teachers talk about language learning as if feeling excited is enough by itself. They often tell teenagers to jump straight into full-length novels, fast podcasts, or famous magazines, hoping that strong interest will make hard words disappear. Interest certainly helps lower stress and keeps you opening the page. Still, excitement alone cannot turn confusing writing into something a growing reader can truly understand. |
| **词数** | `426` 词（整篇） | `407` 词（整篇） |
| **FRE / FK Grade** | `-24.7` / `22.0` | `52.9` / `10.3` |
| **B1 已知词覆盖率** | **`62.21%`**（`too_hard` → 降维改写） | **`97.54%`**（`sweet_spot` → 轻量脚手架） |

</details>

**可打印 A4 PDF 讲义 & 3:4 阅读档案卡 PNG**（左/中：Chrome/Chromium/Edge 无头导出 2 页 A4 讲义；右：读完后自动生成的 `1080×1440` 莫兰迪淡雅风阅读档案卡 PNG，支持在 CLI 或交互式 HTML 阅读器底部一键离线下载）：

<table>
  <tr>
    <td><img src="docs/pdf-page1.png" alt="PDF 第 1 页：仿生阅读正文与角标" width="100%"></td>
    <td><img src="docs/pdf-page2.png" alt="PDF 第 2 页：双栏词块表与读后微巩固书写栏" width="100%"></td>
    <td><img src="docs/profile-card.png" alt="3:4 阅读档案卡 PNG 预览（1080×1440）" width="100%"></td>
  </tr>
</table>

---

## 三种零门槛用法（手机 / 电脑 / 豆包全覆盖）

| 版本 | 适合谁 | 入口 | 依赖 |
| --- | --- | --- | --- |
| **手机 / 电脑离线网页版** | 国内普通用户、微信/Safari/安卓/电脑（**无需翻墙、无需装插件**） | **在线直开：[`https://read.matsuri.site/`](https://read.matsuri.site/)**（[快速体验 `#demo`](https://read.matsuri.site/#demo)）；断网备份：单文件 [`docs/index.html`](./docs/index.html)（269 KB） | 零安装、零 Key、零服务器 |
| **豆包 / DeepSeek / Kimi / 元宝 提示词版** | 习惯直接打开国产 AI App 聊天的人 | 30 秒建智能体：[`doubao-setup.md`](./doubao-setup.md) + [`web-prompt.md`](./web-prompt.md) | 零安装、零代码 |
| **Agent Skill 完整版** | Claude Code / Codex / Cursor / Antigravity 用户 | `./install.sh` 安装 `comprehensible-input/` | Python 3.9+（**零第三方依赖**，macOS / Windows / Linux） |

> **最推荐的国内手机「黄金闭环」**：打开 [`https://read.matsuri.site/`](https://read.matsuri.site/)（或离线 `docs/index.html`）粘贴原文 → 0 秒实测覆盖率并点「复制精准改写指令」→ 粘进 **豆包 / DeepSeek / Kimi** 改写 → 粘回网页确认落在 `95%–98.4%` → 莫兰迪仿生阅读 + 微信**长按保存 `1080×1440` 档案卡 PNG**！

<table>
  <tr>
    <td width="66%"><img src="docs/webapp-desktop.png" alt="离线单文件网页版桌面端预览" width="100%"></td>
    <td width="34%"><img src="docs/webapp-mobile.png" alt="离线单文件网页版手机 390px 预览" width="100%"></td>
  </tr>
</table>

> **给学生发材料？** 学生不用装任何东西——直接把单个离线 `docs/index.html` 或 Agent 版产出的 `.html` / 2 页 A4 `.pdf` 讲义发到微信就行。

---

## 触发词与常用说法

装好 Agent Skill 后，不用记命令，正常说话即可触发：

| 类型 | 触发词 |
| --- | --- |
| 中文 | `可理解输入`、`i+1`、`i+1 改写`、`仿生阅读`、`英文分级阅读`、`降维改写`、`外刊改写`、`英文文章太难`、`读不下去`、`给学生改英文阅读材料`、`原版文章脚手架`、`测英语文章难度` |
| 英文 | `comprehensible input`、`bionic reading` |

也可以直接这样开口：
- 「帮我测一下这篇英文适不适合高考/B1 水平读，太难就帮我降维到 `i+1`」
- 「按 B2 / 雅思 6.5 帮我用可理解输入 + 仿生阅读处理下面这段外刊」
- 「给初三中考学生写一篇 300 词关于 AI 的 `i+1` 仿生阅读材料」
- 「把这段链接拉下来，保留核心观点改写到 96% 左右覆盖率」
- 「导出最近卡壳 2 次以上的生词到 Anki CSV」

> 首次使用只会问你两件事：**① 谁读 & 阅读水平**（三选一：报考试/CEFR 如四级/六级/雅思 6.5、直接报测过的词汇量如 `5000` 词做连续 Zipf 插值、或回「测一下」用 **10 个阶梯词 30 秒速测**），**② 短文（≤ 400 词）与长文（> 400 词）各自偏好哪种输出形态**，之后长期记住（读完嫌偏难/偏简单可随时 `±500` 词动态微调，支持自学 + 多学生档案切换）。

---

## 它管什么（四步闭环 + 四种输出）

1. **难度体检（`scripts/analyze.py`）**：离线 35,000 条 Zipf 词频表（448 KB 纯文本），输出 `FRE`、`FK Grade`、已知词覆盖率、`i+1` 与 `i+2+` 词表、专有名词过滤与历史卡壳词命中。
2. **智能路由与闭环改写**：
   - `≥ 98.5%`（泛读区）：直接仿生开读或建议升半档。
   - `95.0%–98.4%`（**理想甜点区**）：保留原文，只给 `i+1` 词块做轻量渐进提示。
   - `90.0%–94.9%`（挑战区）：二选一（硬啃脚手架 / 轻度改写）。
   - `< 90%`（过难）：保留思想深度、细节和幽默感，降维改写后**必须重跑 `analyze.py` 回测进甜点区**。
3. **四形态确定性仿生渲染（`scripts/render.py`）**：绝不让大模型逐词手敲加粗，自动跳过中文、数字、URL、邮箱与代码块。
   - **独立离线 HTML 阅读器**：零 CDN，暖纸 / 羊皮 / 夜间三主题、衬线/无衬线、仿生开关/强度/眼跳间隔实时滑块（不破坏弹窗事件）、点词先看英英与搭配再按需展开中文、自由点词标卡壳、一键复制反馈给 AI。
   - **可打印 A4 PDF 讲义**：自动探测 macOS / Windows / Linux 的 Chrome / Chromium / Edge 无头导出；找不到浏览器时自动降级输出 `.print.html`（`Cmd/Ctrl+P` 存 PDF）；macOS 下支持 Swift `PDFKit` 自动校验中英文可提取性。
   - **Obsidian Markdown**：用 `<b>` 与 `<u><sup>n</sup>` 排版，**零 `==...==`**（不误触挖空卡插件）、**零随意 `#标签`**，词块表与微巩固默认折叠在 callout 中。
   - **对话内直出 Markdown**：标点严格留在 `**...**` 外侧，适合短文快速开读。
4. **读后 30 秒轻收获卡 & 可下载 PNG 档案卡（`scripts/profile_mgr.py stats` + `render.py --formats card`）**：
   - **绝不读前中文剧透**；只有读完或回答复述后，才生成不超过 10 行的轻收获卡（地道化润色 + 1 句洞察 + `今日拿下` / `核心词块` / `下篇待复现` + 累计进度）。
   - 同时支持导出 **`1080×1440` 莫兰迪淡雅风 PNG 阅读档案卡**（CLI `--formats card` / `--card-only --profile <id>`，以及 HTML 阅读器底部的一键离线 Canvas 下载按钮）。
   - 后续阅读优先自然复现历史卡壳词；支持一键导出标准 **Anki CSV**（`export-anki`），也可在个人配置里挂接本地笔记库制卡工具。
5. **无 Shell 自动降级**：若把 `SKILL.md` 放进无法执行 Python 的宿主环境，会自动退化为纯对话版流程，不报错卡死。

---

## 量化基准与实测评测（Benchmark）

所有数字均可一键复现（原始数据在 [`comprehensible-input/evals/results.json`](comprehensible-input/evals/results.json)）：

```bash
python3 comprehensible-input/scripts/benchmark.py
python3 comprehensible-input/scripts/test_suite.py
```

### Suite 1：分级体检校准度（12 篇 A1–C2 语料 + 18 条对抗归一化用例）

| 指标 | 实测结果 | 说明 |
| --- | ---: | --- |
| 分级单调性（`A1 ≤ … ≤ C2`） | **12/12 (100.0%)** | 同一篇文章，目标等级越高覆盖率严格不降 |
| Spearman ρ（难度档 vs 生词率） | **B1 = `0.9537` · B2 = `0.9527`** | 语料真实档位与引擎测出的生词负担高度正相关 |
| 对抗归一化测试 | **18/18 (100.0%)** | 词形还原、不规则变形、英美拼写、缩写、所有格、连字符、句中专有名词排除 |

平均覆盖率矩阵（行 = 文章真实档位，列 = 学习者等级）：

| 文章档位 | A1 | A2 | B1 | B2 | C1 | C2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **A1** | 88.8% | 99.5% | 100.0% | 100.0% | 100.0% | 100.0% |
| **A2** | 83.2% | **95.2%** | 99.4% | 100.0% | 100.0% | 100.0% |
| **B1** | 67.6% | 81.3% | **93.1%** | 97.2% | 97.8% | 99.4% |
| **B2** | 42.9% | 62.3% | 75.3% | **91.6%** | 98.0% | 99.3% |
| **C1** | 41.2% | 54.3% | 76.2% | 85.8% | **94.2%** | 96.8% |
| **C2** | 32.2% | 40.0% | 49.9% | 64.8% | 77.7% | **87.0%** |

### Suite 2：确定性仿生渲染器（504 词中英/代码/URL/邮箱/连字符压力文本）

| 指标 | 实测结果 |
| --- | ---: |
| 仿生加粗锚点精确匹配率（`fixation = 0.4`） | **100.0%** |
| 去除排版标记后的原文保真率 | **100.0%** |
| 排除项安全率（中文 / URL / 邮箱 / 数字 / 代码块零误伤） | **100.0%** |
| Obsidian `==...==` 挖空零误触 | **True** |
| 渲染耗时（5 次均值） | Chat `3.72 ms` · Obsidian `2.67 ms` · HTML `6.86 ms` |
| 若让 LLM 手敲 `**` 的额外开销 | 字符 `+45.65%`（约 **`+828` 额外 BPE token / 500 词**） |

### Suite 3：正面实测对照 — Agent Skill 闭环 vs 网页 AI 免安装版（3 组真实高难短文）

同一批 3 篇高难原稿（学术 SLA → B1、AI 推荐算法 → A2、宏观经济学评论 → B2），分别走 **Agent Skill 闭环** 与 **零工具纯对话 `web-prompt.md`（Gemini Flash）**，再用 `analyze.py` 和仿生校验器用同一把尺子打分：

| 用例 | 原文覆盖率 | 版本 | 自估覆盖率 | 实测覆盖率 | 校准偏差 (pp) | 命中甜点区 (95%–98.4%) | 仿生精确率 | 卡壳词复现 | 交付完整度 |
| --- | ---: | --- | ---: | ---: | ---: | :---: | ---: | :---: | :---: |
| `case1_academic_b1` (B1) | 58.0% | **Agent** | 96.8% | **96.84%** | **0.00** | ✅ | **100.0%** | ✅ | 4/4 |
| `case1_academic_b1` (B1) | 58.0% | Web | 95.0% | 89.62% | 5.38 | ❌ | 98.1% | ✅ | 5/5 |
| `case2_tech_a2` (A2) | 38.0% | **Agent** | 97.2% | **97.17%** | **0.00** | ✅ | **100.0%** | ✅ | 4/4 |
| `case2_tech_a2` (A2) | 38.0% | Web | 96.0% | 92.44% | 3.56 | ❌ | 100.0% | ✅ | 5/5 |
| `case3_economist_b2` (B2) | 70.7% | **Agent** | 97.8% | **97.85%** | **0.00** | ✅ | **100.0%** | ✅ | 4/4 |
| `case3_economist_b2` (B2) | 70.7% | Web | 95.5% | 90.91% | 4.59 | ❌ | 96.5% | ✅ | 5/5 |

- **核心结论**：纯网页版 AI 在结构完整度（`5/5`，含可复制档案卡）和卡壳词复现（`3/3`）上表现很好，但在没有脚本兜底的情况下，**3 次全部高估了自己改写稿的简单程度**（平均偏差 **`4.51 pp`**，甜点区命中 **`0/3`**），且手打仿生偶有漏词（平均精确率 `98.22%`）。**Agent Skill 闭环版**则实现 **`3/3 (100%)` 甜点区命中、`0.00 pp` 偏差、`100.0%` 仿生精确率**，同时省掉手写加粗的额外输出 token。

### 这些评测不能说明的

- **词表是近似，不是真实大脑词汇量**：`en_zipf.txt` 用 `35,000` 个表层词形 + 轻量词形还原近似词族，无法精确区分熟词僻义（如 *bank* / *address*）、高频短语动词组合或领域专有高频词。
- **没有覆盖真实人类阅读理解测试**：指标衡量的是「文本难度分布与排版保真」，并没有做真人眼动或阅读理解速度对照实验；仿生阅读本身在学术界也因人而异，所以 HTML 阅读器里保留了随时一键开关和强度滑块。
- **只覆盖英文阅读输入**：暂不包含听力、口语输出或其他语种。
- **Suite 3 样本量较小（`n=3`）且 Web 侧仅测了一款模型**：换用不同底模（如更强或更弱的推理模型）时，Web 版的自估偏差与手打仿生准确率会有波动。

---

## 信源与理论依据

- Stephen Krashen（1982, 1985）：*The Input Hypothesis*（`i+1` 可理解输入与低情感过滤）。
- Paul Nation（2006）、Hu & Nation（2000）：无辅助流畅阅读所需的 **95%–98%** 已知词覆盖率区间。
- Flesch Reading Ease / Flesch-Kincaid Grade Level：句长与音节复杂度可读性公式。
- Robyn Speer / Luminoso Technologies：[`wordfreq`](https://github.com/rspeer/wordfreq) 英语 Zipf 词频表（CC BY-SA 4.0）。

---

## 安装与配置

### Agent Skill 完整版

**方式 A：SkillHub 一键安装（`v1.0.0` 已提交审核，过审后可用）**

```bash
skillhub install comprehensible-input --namespace user_1e879f9b
```

**方式 B：从 GitHub 克隆安装**

```bash
git clone https://github.com/MatsuriMW/comprehensible-input-skill.git
cd comprehensible-input-skill

./install.sh                # Claude Code 全局 (~/.claude/skills)
./install.sh --codex        # Codex (~/.codex/skills)
./install.sh --antigravity  # Google Antigravity (~/.gemini/config/skills)
./install.sh /path/to/proj  # 仅装到某个项目
```

个人路径与适配器保存在仓库外的 `~/.config/comprehensible-input/config.json`（可通过 `CI_CONFIG_DIR` 或 `--config-dir` 覆盖）：

```bash
python3 comprehensible-input/scripts/profile_mgr.py config \
  --out-dir "~/Documents/Comprehensible-Input" \
  --obsidian-dir "<你的 Obsidian 目录>" \
  --obsidian-wikilinks "英语学习,可理解输入" \
  --flashcard-adapter "generic"
```

### 豆包 / DeepSeek / Kimi / 元宝 免安装版

1. **豆包 30 秒建智能体**：照 [`doubao-setup.md`](./doubao-setup.md) 粘贴名称、简介、开场白和 [`web-prompt.md`](./web-prompt.md) 人设即可在手机上点开即用。
2. **其他国产/海外网页 AI**：直接把 [`web-prompt.md`](./web-prompt.md) 虚线内正文发成新对话第一条（换对话时贴回 `【我的阅读档案卡】` 即可续读）。

## 目录结构

```text
comprehensible-input-skill/
├── README.md
├── LICENSE                     # 代码/提示词 MIT；词频表来自 wordfreq (CC BY-SA 4.0)
├── install.sh                  # 一键安装脚本
├── sync.sh                     # 维护者同步 + 重建离线网页版脚本
├── web-prompt.md               # 豆包 / DeepSeek / Kimi / 网页 AI 通用提示词
├── doubao-setup.md             # 国内手机/电脑 30 秒配置指南（含豆包智能体模板）
├── docs/                       # 离线单文件网页版 + README 真实渲染预览图
│   ├── index.html              # 269 KB 零依赖离线莫兰迪网页版（内置 35k 词库）
│   ├── webapp-desktop.png
│   ├── webapp-mobile.png
│   ├── html-reader.png
│   ├── pdf-page1.png
│   ├── pdf-page2.png
│   └── profile-card.png
└── comprehensible-input/       # Agent Skill 本体
    ├── SKILL.md
    ├── README.md
    ├── web-prompt.md
    ├── doubao-setup.md
    ├── assets/en_zipf.txt
    ├── references/
    │   ├── level-guide.md
    │   └── flashcard-bridge.md
    ├── evals/
    │   ├── corpus_levels.json
    │   ├── cases.json
    │   ├── runs/
    │   └── results.json
    └── scripts/
        ├── profile_mgr.py
        ├── analyze.py
        ├── render.py
        ├── build_webapp.py
        ├── benchmark.py
        └── test_suite.py
```

## 许可

- 代码、脚本、评测与提示词：**MIT License**（见 [LICENSE](./LICENSE)）。
- 内置词频表 `comprehensible-input/assets/en_zipf.txt` 派生自 [`wordfreq`](https://github.com/rspeer/wordfreq)，遵循 **CC BY-SA 4.0**。

---

<a id="english"></a>

## English

**comprehensible-input** is an open-source Agent Skill (for Claude Code, Codex, Cursor, Antigravity), a live zero-install Morandi web app ([`https://read.matsuri.site/`](https://read.matsuri.site/) · offline backup [`docs/index.html`](./docs/index.html)), and a web-AI prompt ([`web-prompt.md`](./web-prompt.md)) that operationalizes Krashen's **`i+1` Comprehensible Input** hypothesis with deterministic **Bionic Reading**.

Instead of relying on vague advice like "just read what interests you," the Agent Skill uses a zero-dependency Python 3.9+ stdlib pipeline backed by an offline 35,000-entry Zipf frequency table to keep texts inside the **95%–98.4% known-word sweet spot**:
- **`scripts/analyze.py`**: computes `FRE`, `FK Grade`, lexical coverage, `i+1` / `i+2+` word lists, proper-noun exclusions, and recycled stumbled words — with closed-loop verification after rewriting.
- **`scripts/render.py`**: deterministically renders **4 formats** (offline interactive HTML reader with live fixation/saccade sliders & English-first popovers, A4 printable PDF with cross-platform Chromium detection + `.print.html` fallback, Obsidian Markdown with zero `==` cloze collision, and clean chat Markdown).
- **`scripts/profile_mgr.py`**: manages multiple learner profiles (self + students), separate short/long output preferences, stumbled-word tracking, and universal Anki CSV export.
- **`scripts/benchmark.py`**: reproducible 3-suite evaluation. Highlights: `12/12` level monotonicity (`Spearman ρ = 0.9537` at B1), `18/18` adversarial normalization checks, `100.0%` deterministic bionic exact-match (`~+828` BPE tokens/500w saved vs LLM hand-bolding), and a 3-case head-to-head showing closed-loop Agent adaptations hitting the sweet spot **`3/3 (100%)`** vs **`0/3 (0%)`** for unassisted zero-tool web-AI estimates (mean `|error|` **`4.51 pp`**).

License: MIT for code & prompts; `en_zipf.txt` derived from `wordfreq` under CC BY-SA 4.0.
