#!/usr/bin/env bash
# 安装 comprehensible-input（可理解输入 i+1 + 仿生阅读）skill
#   ./install.sh                装到 ~/.claude/skills（Claude Code 全局）
#   ./install.sh --codex        装到 ~/.codex/skills（Codex）
#   ./install.sh --antigravity  装到 ~/.gemini/config/skills（Antigravity）
#   ./install.sh <项目目录>      装到 <项目目录>/.claude/skills（仅该项目）
# 已经装过的会先挪到 skills 目录外面备份，不会直接覆盖。
set -e
here="$(cd "$(dirname "$0")" && pwd)"
case "${1:-}" in
  --codex)       dest="${CODEX_HOME:-$HOME/.codex}/skills" ;;
  --antigravity) dest="$HOME/.gemini/config/skills" ;;
  "")            dest="$HOME/.claude/skills" ;;
  *)             dest="$1/.claude/skills" ;;
esac
mkdir -p "$dest"
if [ -e "$dest/comprehensible-input" ]; then
  bak="$(dirname "$dest")/comprehensible-input.bak-$(date +%Y%m%d-%H%M%S)"
  mv "$dest/comprehensible-input" "$bak"
  echo "已有旧版本，备份到 $bak"
fi
cp -R "$here/comprehensible-input" "$dest/"
echo "已安装：$dest/comprehensible-input"
echo "试试发一段英文，说「按我的等级用可理解输入 + 仿生阅读帮我处理这段材料」。"
