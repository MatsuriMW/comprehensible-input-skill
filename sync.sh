#!/bin/zsh
# 维护者用：正本在作者本机的 skillshare 源，改完跑这个，把 skill 同步进仓库、重建离线网页版、提交、推送。
# 用法：./sync.sh "改了什么"
set -e
R="${0:A:h}"
SRC="${CI_SKILL_SRC:-$HOME/.config/skillshare/skills/learn/comprehensible-input}"
rsync -a --delete --exclude .DS_Store --exclude __pycache__ --exclude '*.pyc' "$SRC/" "$R/comprehensible-input/"
cp "$SRC/web-prompt.md" "$R/web-prompt.md"
cp "$SRC/doubao-setup.md" "$R/doubao-setup.md"
python3 "$SRC/scripts/build_webapp.py" --out "$R/docs/index.html" > /dev/null
cd "$R"
git add -A
git diff --cached --quiet && { echo "没有改动"; exit 0; }
git commit -q -m "${1:-同步 skill}"
git push -q
echo "已推送：$(git log -1 --format='%h %s')"
