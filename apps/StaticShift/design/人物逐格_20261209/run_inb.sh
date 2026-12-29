#!/bin/zsh
# 12-15: 42 in-betweens, one Codex call at a time, pump first (played on most wins)
cd "${0:A:h}"
G=/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/codex_imagegen.py
for k in dj_pump host_pump dj_trigger host_trigger dj_collect host_collect; do
  echo "=== $k $(date +%H:%M:%S)"
  CODEX_IMAGEGEN_NO_NOTIFY=1 /Applications/anaconda3/bin/python3 $G batch inb/$k/items.md --out-dir inb/$k
done
echo "=== all done $(date +%H:%M:%S)"
