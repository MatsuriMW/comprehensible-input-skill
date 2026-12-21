# 无痛英文阅读 · 可理解输入 + 仿生阅读（comprehensible-input）

> **写给大学生与职场成年人**：工作几年、很久没碰英语、一看到英文博客 / 外刊 / 技术文档就发怵想点全篇机翻？核心不是硬背词表，而是把**已知词覆盖率稳在 95.0%–98.4% 的甜点区**、让句子清爽不绕，像读中文专栏一样无痛读下去。

很多谈 Krashen 二语习得的内容把「可理解输入」讲成了「看自己感兴趣的东西」，却绕开了最关键的工程问题：**到底多难才算 `i+1`？遇到超纲词怎么处理才不打断心流？**

这个开源套件把这件事做成了开箱即用的闭环：**先用离线 71,000+ 词频表（含日常具体词兜底）做「词汇覆盖率 + 句法体感（FK/句长）」双门控体检** → 过难就**保留成年人深度降维改写**（绝不幼态化，回测进 95.0%–98.4% 且句法达标）→ 刚好就**只加轻量英英优先脚手架** → 最后用**确定性脚本**渲染成可选仿生阅读成品（内置离线语音朗读 TTS）。

[English summary](#english)

---

## 30 秒选入口（直接就能用 / 发给朋友）

| 你想怎么用 | 入口 | 依赖 |
| --- | --- | --- |
| **先 3 秒体感「97% 顺滑读」** | **[`https://read.matsuri.site/#demo`](https://read.matsuri.site/#demo)**（直跳阅读页，点实线词查英英 + 听发音） | 零安装、零 Key |
| **手机 / 电脑离线网页版** | 在线直开 [`https://read.matsuri.site/`](https://read.matsuri.site/)；断网备份单文件 [`docs/index.html`](./docs/index.html)（兼容旧微信 WebView） | 零安装、零服务器 |
| **豆包 / DeepSeek / Kimi / 元宝** | 30 秒建「**英语无痛阅读搭子**」智能体：[`doubao-setup.md`](./doubao-setup.md) + [`web-prompt.md`](./web-prompt.md) | 零安装、零代码 |
| **Agent Skill 完整版** | **[一句话发给 AI 自动安装](#ai-install)**，或 `./install.sh` / `.\install.ps1` | Python 3.9+（**零第三方依赖**） |

**3 大成人方向 · 一键在线体验**：
- 🤖 **AI 科技**（`63.0%` 原文 → `95.8%` 降维 + 折叠原文对照）：[`https://read.matsuri.site/#demo-ai`](https://read.matsuri.site/#demo-ai)
- 💼 **商业职场**（`72.0%` 原文 → `97.0%` 降维 + 折叠原文对照）：[`https://read.matsuri.site/#demo-biz`](https://read.matsuri.site/#demo-biz)
- 🧠 **心理成长**（`~6,500 词` 外刊门槛 · `96.3%` Mode B 原文直读）：[`https://read.matsuri.site/#demo-psy`](https://read.matsuri.site/#demo-psy)
- 🔬 **测硬核原文**（看 `63.0%` 过难诊断报告 + 一键复制精准指令）：[`https://read.matsuri.site/#demo-hard`](https://read.matsuri.site/#demo-hard)

**✨ 在线直玩 Skill 完整版真实成品**（由 v1.2 脚本直接生成，零人工修饰）：
[`交互式 HTML 阅读器`](https://read.matsuri.site/examples/demo-reader.html) · [`A4 沉浸阅读单 PDF`](https://read.matsuri.site/examples/demo-sheet.pdf) · [`Obsidian 笔记`](./docs/examples/demo-obsidian.md) · [`对话直出 Markdown`](./docs/examples/demo-chat.md) · [`3:4 档案卡 PNG`](./docs/examples/demo-card.png) · [`挖空 Anki CSV`](./docs/examples/demo-anki.csv)

> **最推荐的手机「黄金闭环」**：打开 [`https://read.matsuri.site/`](https://read.matsuri.site/) 点「📋 粘贴剪贴板」粘入英文博客/外刊 → 0 秒看到真实覆盖率和句法体感，点「复制精准指令」→ 粘进 **豆包 / DeepSeek / Kimi** 拿回**纯英文正文 + `---GLOSSES---` 结构化词表** → 粘回网页弹出「🎉 覆盖率从 68% 校准至 97%」+ **点词英英弹窗 + 离线语音朗读 + 对照原文抽屉** → 读完微信**长按保存 `1080×1440` 档案卡 PNG** 或导出带挖空原句的 **Anki CSV**！

---

## 三版本能力与工作流对比（我该用哪一版？）

| 维度 | 纯豆包 / 网页 AI | 网页版 + 豆包黄金闭环 | Agent Skill 完整版 |
| --- | --- | --- | --- |
| **上手成本** | 30 秒建智能体，零安装 | 点开即用，零安装 | 一条 `./install.sh` / `.\install.ps1` |
| **每篇操作步数** | 粘贴发问（1 步） | 粘原文 → 复制指令 → 问 AI → 粘回（3–4 步） | **丢链接/文章一句话搞定（1 步）** |
| **覆盖率 + 句法双门控** | ❌ AI 自估（实测偏高 4.21 pp） | ✅ 离线 71k+ 词库脚本实测 | ✅ **自动回测循环直到进甜点区 + 句法达标** |
| **直接丢 URL 抓取正文** | 视平台而定 | ❌ 需手动复制正文 | ✅ **Agent 自动抓网页/长文再体检** |
| **交互成品与 TTS 朗读** | 仅对话内文字 | HTML 网页 + 离线朗读 + 档案卡 | ✅ **HTML 阅读器 + 2 页 A4 PDF + Obsidian + 对话 + PNG** |
| **长期卡壳词复现 & Anki** | 换对话需贴文本档案卡 | 浏览器本地多档案 + CSV 导出 | ✅ **本地持久 JSON 跨篇自动复现 + 含 IPA 挖空 Anki CSV** |

> **一句话选择**：想先花 30 秒试试体感 → 点 [`#demo-ai`](https://read.matsuri.site/#demo-ai)；平时只在手机碎片阅读 → **网页版 + 豆包黄金闭环**足够好用；经常读英文博客/文档/外刊、希望**一键出 HTML/PDF/Obsidian 且长期自动复现卡壳词** → 强烈建议装 **Agent Skill 完整版**。

<details>
<summary>🎬 1 分钟看懂 Agent Skill 真实对话体验（点击展开）</summary>

1. **你发一句话**：「*工作几年英语退化了，按日常重启（~3,200 词）帮我处理这篇 AI 评论：`<链接或正文>`*」
2. **Agent 后台自动跑脚本**（零手猜）：
   - `analyze.py` 体检：`195 词` · 覆盖率 **`73.85%`**（过难）· `FK 18.3`（偏长难）· 命中历史卡壳词 `cognitive`、`friction`、`constraints`、`superficial`。
   - 保留成年人深度降维改写，并重跑 `analyze.py` 验收：`294 词` · 覆盖率 **`96.59%`**（甜点区 ✅）· `FK 6.8`（轻松 ✅）。
3. **一次性交付成品**：打开即读的 [`demo-reader.html`](https://read.matsuri.site/examples/demo-reader.html)、2 页杂志感 A4 [`demo-sheet.pdf`](https://read.matsuri.site/examples/demo-sheet.pdf)、零 `==` 冲突的 [`demo-obsidian.md`](./docs/examples/demo-obsidian.md)，或直接在对话里渲染 [`demo-chat.md`](./docs/examples/demo-chat.md)（**读前绝不中文剧透**）。
4. **你读完回 1 句感受**（中英文都行，比如「*AI 让写得像样太容易，确实更耗读的人*」）：
   - 自动入账 `log-reading`（累计 `5 篇 / 2,150 词`）→ 生成 `1080×1440` [`demo-card.png`](./docs/examples/demo-card.png) → 顺手把高频卡壳词导出为 [`demo-anki.csv`](./docs/examples/demo-anki.csv)（含 `{{c1::...}}` 挖空原句 + 英英 + 中文 + IPA）。

</details>

---

## 同一篇文章，处理前后

![交互式 HTML 阅读器预览：暖纸主题、仿生强度/眼跳间隔实时调整、离线语音朗读、折叠难度体检卡片、词块虚线标注](docs/html-reader.png)

<details open>
<summary>改前 vs 改后（旗舰示例：Why AI Makes 'Average' Work Harder to Spot，即上方 HTML / 下方 PDF 与档案卡的同一篇文章）</summary>

| | 原文（节选，195 词整篇） | 闭环改写到 B1 `i+1`（294 词整篇，复现 `cognitive` / `friction` / `constraints`） |
| --- | --- | --- |
| **文本** | Generative artificial intelligence has precipitated a subtle paradox across knowledge-intensive workplaces: producing syntactically immaculate memos, analytical briefs, and boilerplate code has become virtually frictionless, yet discerning genuine rigor beneath that polished veneer has grown markedly harder. When fluent prose can be synthesized instantaneously, superficial plausibility routinely masquerades as substantive insight… | New AI tools have created a quiet paradox in modern offices. Writing clean memos, neat summaries, and basic code now takes almost no effort. Yet learning to distinguish real thinking from polished noise has become much harder. When software creates fluent paragraphs in seconds, weak ideas easily hide behind confident wording… |
| **词数** | `195` 词（整篇） | `294` 词（整篇） |
| **FK Grade / 平均句长** | `18.3` / `21.7` 词（`偏长难`） | **`6.8` / `13.4` 词（`轻松`）** |
| **B1 (~3,200 词) 覆盖率** | **`73.85%`**（`too_hard` → 降维改写） | **`96.59%`**（`sweet_spot` → 轻量脚手架） |

</details>

**可打印 A4 英文沉浸阅读单 & 3:4 阅读档案卡 PNG**（左/中：Chrome/Chromium/Edge 无头导出 2 页 A4 杂志感阅读单；右：读完后自动生成的 `1080×1440` 莫兰迪淡雅风阅读档案卡 PNG，支持在 CLI 或交互式 HTML 阅读器底部一键离线下载 / 微信长按保存）：

<table>
  <tr>
    <td><img src="docs/pdf-page1.png" alt="PDF 第 1 页：仿生阅读正文与角标" width="100%"></td>
    <td><img src="docs/pdf-page2.png" alt="PDF 第 2 页：双栏词块表与读后随记栏" width="100%"></td>
    <td><img src="docs/profile-card.png" alt="3:4 阅读档案卡 PNG 预览（1080×1440）" width="100%"></td>
  </tr>
</table>

---

## 网页版桌面 / 手机预览

<table>
  <tr>
    <td width="66%"><img src="docs/webapp-desktop.png" alt="离线单文件网页版桌面端预览" width="100%"></td>
    <td width="34%"><img src="docs/webapp-mobile.png" alt="离线单文件网页版手机 390px 预览" width="100%"></td>
  </tr>
</table>

> **发给朋友 / 共读搭子？** 对方不用装任何东西——把 [`https://read.matsuri.site/#demo`](https://read.matsuri.site/#demo)、单个离线 `docs/index.html`，或 Agent 版产出的 `.html` / 2 页 A4 `.pdf` 阅读单直接发微信就行。

---

## 触发词与常用说法

装好 Agent Skill 后，不用记命令，正常说话即可触发：

| 类型 | 触发词 |
| --- | --- |
| 中文 | `可理解输入`、`i+1`、`i+1 改写`、`仿生阅读`、`英文分级阅读`、`降维改写`、`外刊改写`、`英文文章太难`、`读不下去`、`重启英语阅读`、`原版文章脚手架`、`测英语文章难度` |
| 英文 | `comprehensible input`、`bionic reading` |

也可以直接这样开口：
- 「工作几年英语退化了，按日常重启（~3200 词）帮我把这段英文博客降维到 `i+1`」
- 「按外刊门槛（~6500 词 / 雅思 6.5）帮我处理下面这段 *The Economist* 节选，保留原有洞察」
- 「我想重启英语阅读，不知道读什么，帮我推荐 3 个职场/AI 方向或直接写一篇 350 词专栏短文」
- 「把这篇技术文档链接拉下来，改写到 96% 左右覆盖率，顺便留个原文对照抽屉」
- 「导出最近反复卡壳 2 次以上的词到 Anki CSV」

> 如果首次使用直接给出文章和大概水平（支持 `重启入门` / `日常重启` / `流畅起步` / `外刊门槛` / `原版进阶` / `深度原版` 等零羞耻别名，也兼容四六级/CEFR/词汇量），Agent 会第一轮直接给可读成品；否则只问 1 个轻松问题（含 **12 词 30 秒防虚报速测**）。读完嫌偏难/偏简单可随时 `±500` 词微调。

---

## 它管什么（四步闭环 + 四种输出）

1. **双门控难度体检（`scripts/analyze.py`）**：离线 **71,369** 条清洗后 Zipf 词频表（`2.20`–`7.73`）+ `assets/cefr_core.json` A1/A2 基础具体词兜底，输出 `FRE`、`FK Grade`、句法复杂度告警（`syntax_ok` / `syntax_warning`）、已知词覆盖率、`i+1` 与 `i+2+` 词表、专有名词/缩写过滤（跨句记忆、`U.S.`/`e.g.`、`MIT`/`NASA`）与多词词块/历史卡壳词命中；支持直接粘贴带 `**`/`<b>` 仿生标记的文本自动剥离。
2. **智能路由与闭环改写**：
   - `≥ 98.5%`（泛读区）：直接开读或建议升半档。
   - `95.0%–98.4%`（**理想甜点区**）：保留原文，只给 `i+1` 词块做轻量渐进提示（同步核对 `syntax_ok`）。
   - `90.0%–94.9%`（挑战区）：二选一（硬啃脚手架 / 轻度改写）。
   - `< 90%`（过难）：保留思想深度、细节和幽默感，降维改写后**必须重跑 `analyze.py` 回测进甜点区且句法达标**。
3. **四形态确定性渲染（`scripts/render.py`）**：绝不让大模型逐词手敲加粗，仿生阅读支持随时开关（`--no-bionic`），自动跳过中文、数字、URL、邮箱、图片与代码块，并完成 `<script>` 与 `javascript:` 链接安全防护。
   - **独立离线 HTML 阅读器**：零 CDN，**专注模式**、**全局阅读偏好跨文章持久化**、**离线 Web Speech API 朗读（单词 + 整段跟读）**、默认折叠「对照原文」抽屉、轻松的「读后随记」、手机可折叠顶栏、暖纸 / 羊皮 / 夜间三主题、衬线/无衬线、仿生开关/强度/眼跳间隔实时调整、点词先英英再中文（支持键盘 `Enter/Space`）、底部一键下载并展示微信可长按保存的 `1080×1440` PNG 档案卡。
   - **可打印 A4 英文沉浸阅读单**：杂志感排版，自动探测 macOS / Windows（含 `%LOCALAPPDATA%`）/ Linux 的 Chrome / Chromium / Edge 无头导出；找不到浏览器时自动降级为 `.print.html`。
   - **Obsidian Markdown**：用 `<b>` 与 `<u><sup>n</sup>` 排版，**零 `==...==`**（不误触挖空卡插件）、**零随意 `#标签`**，HTML 与链接安全转义，词块表与微巩固默认折叠在 callout 中。
   - **对话内直出 Markdown**：标点严格留在 `**...**` 外侧，自动解包原有 `**bold**` 防嵌套冲突。
4. **读后 30 秒轻收获卡 & 可下载 PNG 档案卡（`scripts/profile_mgr.py` + `render.py --formats card`）**：
   - **绝不读前中文剧透**；读完反馈后再入账 `log-reading`（含去重保护与不受 100 条截断影响的永久 `lifetime_stats`）并生成轻收获卡。
   - 支持 **`1080×1440` 莫兰迪淡雅风 PNG 阅读档案卡**（英文按词折行不劈词、自动防溢出）；
   - 支持 **12 词 30 秒防虚报速测**（10 阶梯真词 + 2 伪词）、档案完整 CRUD（`rename`/`delete`/`unmark`/`unlog`）、`export-json`/`import-json`/`import-card` 跨端同步，以及导出含 `{{c1::word}}` 挖空原句与英英/中文/IPA 的标准 **Anki CSV**（含表格公式注入防护）。
5. **无 Shell 自动降级**：若把 `SKILL.md` 放进无法执行 Python 的宿主环境，会自动退化为纯对话版流程，不报错卡死。

---

## 量化基准与实测评测（Benchmark）

所有数字均可一键复现（原始数据在 [`comprehensible-input/evals/results.json`](comprehensible-input/evals/results.json)）：

```bash
python3 comprehensible-input/scripts/benchmark.py
python3 comprehensible-input/scripts/test_suite.py
```

### Suite 1：分级体检校准度（12 篇 A1–C2 语料 + 30 条对抗断言）

| 指标 | 实测结果 | 说明 |
| --- | ---: | --- |
| 分级单调性（`A1 ≤ … ≤ C2`） | **12/12 (100.0%)** | 同一篇文章，目标等级越高覆盖率严格不降 |
| Spearman ρ（难度档 vs 生词率） | **B1 = `0.9497` · B2 = `0.9527`** | 语料真实档位与引擎测出的生词负担高度正相关 |
| 对抗归一化与边界测试 | **30/30 (100.0%)** | 词形还原防过拟合、A1/A2 基础具体词兜底、C2 `i+1` 非空、仿生 `**`/`<b>` 粘贴不变性、`U.S.` 缩写、专有名词跨句排除 |

平均覆盖率矩阵（行 = 文章真实档位，列 = 学习者等级）：

| 文章档位 | A1 | A2 | B1 | B2 | C1 | C2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **A1** | **100.0%** | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| **A2** | 89.9% | **100.0%** | 100.0% | 100.0% | 100.0% | 100.0% |
| **B1** | 69.3% | 82.5% | **93.7%** | 97.2% | 97.8% | 99.4% |
| **B2** | 42.9% | 62.3% | 75.3% | **91.6%** | 98.0% | 99.3% |
| **C1** | 41.2% | 54.3% | 76.2% | 86.5% | **94.2%** | 96.8% |
| **C2** | 32.2% | 40.7% | 49.9% | 64.8% | 77.7% | **89.1%** |

### Suite 2：确定性仿生渲染器（504 词中英/代码/URL/邮箱/连字符压力文本）

| 指标 | 实测结果 |
| --- | ---: |
| 仿生加粗锚点精确匹配率（`fixation = 0.4`） | **100.0%** |
| 去除排版标记后的原文保真率 | **100.0%** |
| 排除项安全率（中文 / URL / 邮箱 / 数字 / 代码块零误伤） | **100.0%** |
| Obsidian `==...==` 挖空零误触 | **True** |
| 渲染耗时（5 次均值） | Chat `1.73 ms` · Obsidian `1.41 ms` · HTML `1.65 ms` |
| 若让 LLM 手敲 `**` 的额外开销 | 字符 `+45.65%`（约 **`+828` 额外 BPE token / 500 词**） |

### Suite 3：正面实测对照 — Agent Skill 闭环 vs 网页 AI 免安装版（3 组标准 ~90 词节选）

同一批 3 篇高难原稿（学术 SLA → B1、AI 推荐算法 → A2、宏观经济学评论 → B2），分别走 **Agent Skill 闭环**（`agent-closed-loop`，v1 脚本测量）与 **零工具纯对话 `web-prompt.md`**（`gemini-flash`），再用升级后的 `analyze.py`（71k 词表 + 句法门控）用同一把尺子打分：

| 用例 | 原文覆盖率 | 版本（底模） | 自估覆盖率 | 实测覆盖率 | 偏差 (pp) | 甜点区 (95%–98.4%) | FK | 句法门控 | 仿生精确率 | 交付 |
| --- | ---: | --- | ---: | ---: | ---: | :---: | ---: | :---: | ---: | :---: |
| `case1_academic_b1` (B1) | 58.0% | **Agent** (`agent-closed-loop`) | 96.8% | **96.84%** | 0.00 | ✅ | 11.4 | ⚠️ | **100.0%** | 4/4 |
| `case1_academic_b1` (B1) | 58.0% | Web (`gemini-flash`) | 95.0% | 89.62% | 5.38 | ❌ | 14.1 | ⚠️ | 98.1% | 5/5 |
| `case2_tech_a2` (A2) | 39.4% | **Agent** (`agent-closed-loop`) | 97.2% | **97.17%** | 0.00 | ✅ | 7.6 | ⚠️ | **100.0%** | 4/4 |
| `case2_tech_a2` (A2) | 39.4% | Web (`gemini-flash`) | 96.0% | 92.44% | 3.56 | ❌ | 8.5 | ⚠️ | 100.0% | 5/5 |
| `case3_economist_b2` (B2) | 72.0% | **Agent** (`agent-closed-loop`) | 97.8% | **97.85%** | 0.00 | ✅ | 14.5 | ⚠️ | **100.0%** | 4/4 |
| `case3_economist_b2` (B2) | 72.0% | Web (`gemini-flash`) | 95.5% | 91.82% | 3.68 | ❌ | 14.8 | ⚠️ | 96.5% | 5/5 |

- **核心结论**：纯网页版 AI 在没有脚本兜底时，**3 次全部高估了自己改写稿的简单程度**（平均偏差 **`4.21 pp`**，甜点区命中 **`0/3`**），且手打仿生偶有漏词（平均精确率 `98.22%`）。**Agent Skill 闭环版**则实现 **`3/3 (100%)` 甜点区命中、`100.0%` 仿生精确率**。更重要的是，新版**句法门控（`syntax_ok`）**精准标出了这 3 组旧改写稿虽然词汇达标但句子仍然偏长（如 B2 稿 `FK 14.5`）——v1.1 起闭环会同时约束词汇与句法！

### 这些评测不能说明的

- **词表是近似，不是真实大脑词汇量**：尽管已扩充至 `71,369` 条并叠加 A1/A2 基础具体词兜底，仍无法精确区分熟词僻义（如 *bank* / *address*）或领域专有高频词。
- **没有覆盖真实人类阅读理解测试**：指标衡量的是「文本难度分布与排版保真」，并没有做真人眼动或阅读理解速度对照实验；仿生阅读本身在学术界因人而异，所以已提供一键开关与 `--no-bionic` 参数。
- **Suite 1 语料为合成短文，单调性接近数学性质**：未来计划引入公开真实 CEFR 分级语料库（如 CEFR-SP）做外部校验。
- **Suite 3 样本量较小（`n=3`）且 Agent 与 Web 侧未锁定同一底模**：Agent 侧 `0.00 pp` 来自脚本实测而非 LLM 猜数；后续重跑时将补充同底模对照。

---

## 信源与理论依据

- Stephen Krashen（1982, 1985）：*The Input Hypothesis*（`i+1` 可理解输入与低情感过滤）。
- Paul Nation（2006）、Hu & Nation（2000）：无辅助流畅阅读所需的 **95%–98%** 已知词覆盖率区间。
- Flesch Reading Ease / Flesch-Kincaid Grade Level：句长与音节复杂度可读性公式。
- Robyn Speer / Luminoso Technologies：[`wordfreq`](https://github.com/rspeer/wordfreq) 英语 Zipf 词频表（CC BY-SA 4.0）。

---

## 安装与配置

<a id="ai-install"></a>

### 方式 A：一句话让 AI 帮你一键安装（推荐，按版本/客户端直接复制）

#### 1. Agent Skill 完整版 · 通用自适应提示词（自动识别系统与客户端）

适合 **Claude Code / Codex / Google Antigravity / Cursor / OpenCode** 等带终端的 AI 助手，直接整段发给它：

```text
请帮我安装 GitHub 仓库 https://github.com/MatsuriMW/comprehensible-input-skill 中的 comprehensible-input skill：
1. 自动识别我的操作系统（macOS/Linux 或 Windows）以及你当前所属的 AI 客户端 skills 目录（Claude Code 用 ~/.claude/skills，Codex 用 ${CODEX_HOME:-~/.codex}/skills，Google Antigravity 用 ~/.gemini/config/skills，Cursor 用 ~/.cursor/skills；如果我指定只装当前项目，则装到当前项目 .claude/skills）。
2. 若本机已有 skillhub CLI 且目录匹配，可直接运行 `skillhub install comprehensible-input --namespace user_1e879f9b`；否则将仓库浅克隆到临时目录，macOS/Linux 执行 `./install.sh`（Codex 加 `--codex`，Antigravity 加 `--antigravity`），Windows 执行 `.\install.ps1`（对应 `-Codex` / `-Antigravity`），其他客户端则在备份旧目录后复制 `comprehensible-input/` 到目标 skills 目录。
3. 运行 `python3`（Windows 用 `python` 或 `py -3`）执行 `<安装目录>/scripts/analyze.py --help` 验证 Python 3.9+ 环境正常，然后清理临时克隆目录。
4. 安装完成后告诉我实际安装路径，并顺便问我一句是否需要配置 Obsidian 目录或默认导出路径。
```

<details>
<summary>2. Agent Skill 完整版 · 分客户端极简一行版（点击展开）</summary>

- **Claude Code**：`帮我把 https://github.com/MatsuriMW/comprehensible-input-skill 的 comprehensible-input skill 安装到我的 Claude Code（macOS/Linux 用 ./install.sh，Windows 用 .\install.ps1；如需仅装当前项目则传当前目录），验证 scripts/analyze.py --help 正常后清理临时目录。`
- **Codex**：`帮我把 https://github.com/MatsuriMW/comprehensible-input-skill 的 comprehensible-input skill 安装到 Codex（macOS/Linux 用 ./install.sh --codex，Windows 用 .\install.ps1 -Codex），验证 scripts/analyze.py --help 正常后清理临时目录。`
- **Google Antigravity**：`帮我把 https://github.com/MatsuriMW/comprehensible-input-skill 的 comprehensible-input skill 安装到 Antigravity（macOS/Linux 用 ./install.sh --antigravity，Windows 用 .\install.ps1 -Antigravity），验证 scripts/analyze.py --help 正常后清理临时目录。`
- **Cursor / OpenCode / 其他支持 `SKILL.md` 的客户端**：`帮我从 https://github.com/MatsuriMW/comprehensible-input-skill 下载 comprehensible-input/ 目录并安装到你当前客户端的 skills 目录（如有旧版先备份），验证 Python 3.9+ 可运行 scripts/analyze.py --help 后清理临时文件。`
- **已装 `skillhub` CLI**：`帮我运行 skillhub install comprehensible-input --namespace user_1e879f9b 安装或升级 comprehensible-input，确认已到 v1.2.0 且 scripts/analyze.py --help 可正常运行。`

</details>

#### 3. 纯网页对话免安装版（豆包 / DeepSeek / Kimi / ChatGPT / 元宝）

- **支持联网读链接的网页 AI**（直接复制这一句发过去就能开读）：

```text
请读取 https://raw.githubusercontent.com/MatsuriMW/comprehensible-input-skill/main/web-prompt.md 中两条虚线之间的完整人设提示词，并立即严格按照该人设作为我的「英语无痛阅读搭子」开始工作。先用简短口语跟我打个招呼，等我发英文材料或选话题。
```

- **不支持联网 / 想建豆包固定智能体**：照 [`doubao-setup.md`](./doubao-setup.md) 复制 [`web-prompt.md`](./web-prompt.md) 虚线内正文保存即可（换对话时贴回 `【我的阅读档案卡】` 无缝续读）。

#### 4. 离线单文件网页版（手机 / 电脑 / 断网备用）

- **在线直开**：[`https://read.matsuri.site/`](https://read.matsuri.site/)（无需下载，兼容旧微信 WebView）
- **一句话让带终端的 AI 下载离线版并打开**：

```text
请帮我把 https://raw.githubusercontent.com/MatsuriMW/comprehensible-input-skill/main/docs/index.html 下载到 ~/Downloads/comprehensible-input-reader.html（约 544 KB，完全离线可用）并用默认浏览器打开。
```

### 方式 B：SkillHub CLI 一键安装（已上线，支持 `v1.2.0`）

```bash
skillhub install comprehensible-input --namespace user_1e879f9b
```

### 方式 C：手动从 GitHub 克隆安装

```bash
git clone https://github.com/MatsuriMW/comprehensible-input-skill.git
cd comprehensible-input-skill

./install.sh                # Claude Code 全局 (~/.claude/skills)
./install.sh --codex        # Codex (~/.codex/skills)
./install.sh --antigravity  # Google Antigravity (~/.gemini/config/skills)
./install.sh /path/to/proj  # 仅装到某个项目
# Windows PowerShell：
.\install.ps1               # Claude Code（支持 -Codex / -Antigravity / -ProjectDir）
```

个人路径与适配器保存在仓库外的 `~/.config/comprehensible-input/config.json`（可通过 `CI_CONFIG_DIR` 或 `--config-dir` 覆盖）：

```bash
python3 comprehensible-input/scripts/profile_mgr.py config \
  --out-dir "~/Documents/Comprehensible-Input" \
  --obsidian-dir "<你的 Obsidian 目录>" \
  --obsidian-wikilinks "英语学习,可理解输入" \
  --flashcard-adapter "generic"
```

## 目录结构

```text
comprehensible-input-skill/
├── README.md
├── LICENSE                     # 代码/提示词 MIT；词频表来自 wordfreq (CC BY-SA 4.0)
├── install.sh                  # macOS / Linux 一键安装脚本
├── install.ps1                 # Windows PowerShell 一键安装脚本
├── sync.sh                     # 维护者同步 + 重建离线网页版脚本
├── web-prompt.md               # 豆包 / DeepSeek / Kimi / 网页 AI 通用提示词
├── doubao-setup.md             # 国内手机/电脑 30 秒配置指南（含豆包智能体模板）
├── docs/                       # 离线单文件网页版 + 可交互成品示例 + 真实渲染预览图
│   ├── index.html              # ~544 KB 零依赖离线莫兰迪网页版（前缀编码 71k+ 词库 + TTS）
│   ├── examples/               # Skill 完整版真实生成示例（HTML / PDF / Obsidian / Chat / PNG / Anki）
│   │   ├── demo-reader.html
│   │   ├── demo-sheet.pdf
│   │   ├── demo-obsidian.md
│   │   ├── demo-chat.md
│   │   ├── demo-card.png
│   │   └── demo-anki.csv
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
    ├── assets/
    │   ├── en_zipf.txt         # 71,369 条清洗后英语 Zipf 词频表 (2.20–7.73)
    │   └── cefr_core.json      # A1/A2 基础具体词兜底表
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

**comprehensible-input** is an open-source reading toolkit built for **college students and working adults**—especially readers returning to English after years away who reflexively hit full-page translate. It pairs Krashen's **`i+1` Comprehensible Input** hypothesis with optional deterministic **Bionic Reading**, offline **Web Speech TTS**, a live zero-install Morandi web app ([`https://read.matsuri.site/`](https://read.matsuri.site/) · 3-second 97% demo [`#demo`](https://read.matsuri.site/#demo) · offline backup [`docs/index.html`](./docs/index.html)), a Doubao/DeepSeek/Kimi prompt ([`web-prompt.md`](./web-prompt.md)), and an Agent Skill (`comprehensible-input/`).

Instead of relying on vague advice like "just read what interests you," the Agent Skill uses a zero-dependency Python 3.9+ stdlib pipeline backed by a **71,369-entry cleaned Zipf frequency table (2.20–7.73)** plus an **A1/A2 concrete vocabulary floor** (`cefr_core.json`) to keep texts inside the **95.0%–98.4% known-word sweet spot** and under target syntactic ceilings:
- **`scripts/analyze.py`**: dual-gated analyzer (`known_coverage_pct` + `FK Grade` / ASL `syntax_ok`), bionic paste stripping, dotted abbreviation & acronym handling, cross-sentence proper noun memory, and multi-word chunk matching.
- **`scripts/render.py`**: deterministically renders **4 formats + PNG card** (offline interactive HTML reader with global prefs persistence, offline `speechSynthesis` TTS, XSS/URL guards, and WeChat-ready PNG preview; A4 printable PDF; Obsidian Markdown with zero `==` cloze collision; and clean chat Markdown).
- **`scripts/profile_mgr.py`**: full profile CRUD, 12-word (10+2 pseudoword) placement scoring, lifetime reading stats surviving 100-item history caps, JSON/`【我的阅读档案卡】` sync, and cloze-ready Anki CSV export with formula-injection protection.
- **`scripts/build_webapp.py`**: single-source offline web app builder (front-coded ASCII wordlist, zero `DecompressionStream`, `---GLOSSES---` auto-parsing into tap-to-define popovers, offline TTS).
- **`scripts/benchmark.py`**: reproducible 3-suite evaluation (`12/12` monotonicity, `30/30` adversarial checks, `Spearman ρ = 0.9497` at B1 / `0.9527` at B2, `100.0%` bionic exact-match, Suite 3 transparent `model` + `fk_grade` + `syntax_ok` comparison).

**One-Prompt AI Install** (paste into Claude Code / Codex / Antigravity / Cursor):
```text
Install the comprehensible-input skill from https://github.com/MatsuriMW/comprehensible-input-skill: detect my OS and your client's skills directory (Claude Code: ~/.claude/skills, Codex: ${CODEX_HOME:-~/.codex}/skills, Antigravity: ~/.gemini/config/skills, Cursor: ~/.cursor/skills), shallow-clone to a temp dir and run ./install.sh (or .\install.ps1 on Windows; pass the matching client flag, or copy comprehensible-input/ after backing up any existing folder), verify scripts/analyze.py --help works with Python 3.9+, remove the temp dir, and report the installed path.
```

License: MIT for code & prompts; `en_zipf.txt` derived from `wordfreq` under CC BY-SA 4.0.
