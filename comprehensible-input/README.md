# 无痛英文阅读 · 可理解输入（`comprehensible-input`）

写给**大学生与职场成年人**：很久没碰英语、看到英文博客 / 外刊 / 技术文档就下意识点全篇机翻的人。先用离线 **71,000+ 词频表 + 基础具体词兜底**把文章量化稳在 **95.0%–98.4% 已知词甜点区**且**句法清爽不绕**，再用确定性脚本配好英英优先词块弹窗、离线语音朗读和可选仿生排版。

## 30 秒选入口（全版本开箱即用）

| 你想怎么用 | 入口 | 依赖 |
| --- | --- | --- |
| **先 3 秒体感什么是 97% 顺滑读** | **[`#demo-ai`](https://read.matsuri.site/#demo-ai)** · [`#demo-biz`](https://read.matsuri.site/#demo-biz) · [`#demo-psy`](https://read.matsuri.site/#demo-psy)（3 大成人方向） | 零安装、零 Key |
| **在线直玩 Skill 完整版成品** | [`交互式 HTML 阅读器`](https://read.matsuri.site/examples/demo-reader.html) · [`A4 阅读单 PDF`](https://read.matsuri.site/examples/demo-sheet.pdf) | 零安装 |
| **平时用手机 / 电脑离线网页版** | [`https://read.matsuri.site/`](https://read.matsuri.site/) 或单文件 `docs/index.html`（~544 KB，兼容旧微信 WebView） | 零安装、零服务器 |
| **平时用豆包 / DeepSeek / Kimi** | 照 [doubao-setup.md](./doubao-setup.md) + [web-prompt.md](./web-prompt.md) 30 秒建「英语无痛阅读搭子」智能体 | 零安装、零代码 |
| **平时用 Claude Code / Codex / Antigravity** | `./install.sh`（macOS/Linux）或 `.\install.ps1`（Windows）安装本 Skill | Python 3.9+（**零第三方依赖**） |

### 一句话让 AI 帮你安装 / 升级

- **Agent Skill 完整版**（发给 Claude Code / Codex / Antigravity / Cursor）：
  > 帮我运行 `skillhub install comprehensible-input --namespace user_1e879f9b` 安装或升级到最新 `v1.2.0`；若无 `skillhub` CLI，请从 `https://github.com/MatsuriMW/comprehensible-input-skill` 浅克隆后按我的系统与客户端运行 `./install.sh`（或 `.\install.ps1`），验证 `scripts/analyze.py --help` 正常并清理临时目录。
- **纯网页 AI 免安装版**（发给支持联网的豆包 / DeepSeek / Kimi / ChatGPT）：
  > 请读取 `https://raw.githubusercontent.com/MatsuriMW/comprehensible-input-skill/main/web-prompt.md` 中两条虚线之间的完整人设提示词，并立即严格按照该人设作为我的「英语无痛阅读搭子」开始工作。

## 核心能力（v1.2）

- **零羞耻成人定位**：预设按成人重启体感设计（`重启入门 ~2,000` → `日常重启 ~3,200` → `流畅起步 ~4,500` → `外刊门槛 ~6,500` → `原版进阶 ~10,000` → `深度原版 ~16,000`），不幼态化、不做阅读理解考试、读后只留轻松的「读后随记」。
- **双门控难度体检（`scripts/analyze.py`）**：
  - 71,369 条清洗后 `wordfreq` 词频（Zipf `2.20`–`7.73`）+ `assets/cefr_core.json` 日常具体词兜底；
  - 覆盖率 + **`句法体感`（`轻松` / `适中` / `偏长难` · FK / 平均句长门控）**；
  - 自动剥离外层 ```` ``` ```` 代码块、AI 寒暄、`</>` 与 `**` 仿生标记；识别 `U.S.`/`e.g.`/`MIT`/`NASA`、跨句专有名词记忆、多词词块匹配、防过拟合词形还原。
- **多档案与跨端同步（`scripts/profile_mgr.py`）**：
  - 可按场景分档（如工作技术 / 睡前外刊）或给朋友/伴侣建档（`--role self|reader|student`），完整 CRUD（`rename`/`delete`/`unmark`/`unlog`）；
  - **12 词 30 秒防虚报速测**（10 阶梯真词 + 2 伪词）+ 永久 `lifetime_stats`（不受 100 条历史截断）+ `log-reading` 去重；
  - 支持 `export-json` / `import-json` / `import-card` 与网页版互通，导出含 `{{c1::word}}` 挖空原句与释义的 **Anki CSV**（含表格公式注入防护）。
- **四形态确定性渲染 + 档案卡 PNG（`scripts/render.py`）**：
  1. **交互式离线 HTML 阅读器**：零 CDN、**专注模式**、**全局阅读偏好跨文章持久化**、**离线 Web Speech API 朗读**、默认折叠「对照原文」抽屉、XSS/链接安全防护、微信可长按保存 `1080×1440` PNG 档案卡。
  2. **杂志感 A4 PDF 英文沉浸阅读单**：自动探测 macOS / Windows（含 `%LOCALAPPDATA%`）/ Linux 的 Chrome/Chromium/Edge，无浏览器降级 `.print.html`。
  3. **Obsidian Markdown**：`<b>` 与 `<u><sup>n</sup>`，零 `==...==` 挖空误触，安全转义。
  4. **对话内直出 Markdown**：标点留在 `**...**` 外侧，解包原有 `**bold**` 防嵌套冲突。
  5. **离线网页版构建器（`scripts/build_webapp.py`）**：纯 ASCII 前缀编码词表（无 `DecompressionStream`）、3 大成人方向一键样例（AI/商业/心理）+ 过难体检演示、剪贴板粘贴、覆盖率前后对比庆祝、自动解析 `---GLOSSES---` 与编号词块表。

## 运行测试与基准

```bash
python3 scripts/test_suite.py
python3 scripts/benchmark.py
```
