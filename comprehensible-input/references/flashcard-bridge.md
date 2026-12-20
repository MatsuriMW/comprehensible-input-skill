# 高频卡壳词 → 复习卡 / Anki 导出桥接

阅读的核心是**大量流畅输入**，不是一边读一边背单词。因此只有**多次复现、反复卡壳**的词，才值得进入长期复习流。

## 触发红线

- **绝不静默制卡或写文件**。只在用户明确说「把这几个词做成卡 / 导出到 Anki / 制卡」时执行。
- 平时只用 `profile_mgr.py mark` 默默累加 `stumbled_words` 的出现次数；在合适时机用 `profile_mgr.py candidates --min-count 2` 查看候选词并轻轻提一句。

## 制卡共同原则

- **每日上限 1–2 张**，宁缺毋滥。
- **语境挖空，禁止孤立背「英文 → 中文」**：尽量使用真实阅读原句或贴近语境的一句话，只挖掉目标词或核心词块。
- **English First + 禁止露题**：目标词本身不能在提示/注释里重复出现第二次；先给简短英英定义和搭配提示。

## 路径 A：通用默认（Anki CSV 导出）

当 `config.flashcard_adapter` 为 `"generic"`（默认值）时，直接导出标准 UTF-8 CSV（字段：`Word,Context,StumbleCount,LastSeen`），Anki / 各类闪卡工具开箱即导入：

```bash
python3 "$SKILL_DIR/scripts/profile_mgr.py" candidates --profile <id> --min-count 2
python3 "$SKILL_DIR/scripts/profile_mgr.py" export-anki --profile <id> --min-count 2 --out ~/Documents/Comprehensible-Input/anki-export.csv
```

若用户只要直接在对话里看 1–2 张草稿卡片，直接按「正面：挖空原句 + 简短英英提示 / 背面：目标词 + 搭配 + 短中文」输出。

## 路径 B：可选专用制卡 Skill 桥接

当 `config.flashcard_adapter` 配置了专用制卡 skill（例如本地已安装的笔记库制卡工具，如 `vault-flashcard`）时：
1. 先用 `profile_mgr.py candidates --profile <id> --min-count 2` 挑出 1–2 个高频卡壳词及其原句上下文。
2. 遵循该制卡 skill 自身的格式、草稿候诊室、去重与校验规范来落盘；**绝不绕过它的核对步骤，也绝不静默直入正式复习牌组**。
