#!/bin/zsh
# usage: run_set.sh <outdir> — the same dev books and paces before and after the port
out=$1; mkdir -p $out
for b in baseWin baseThrowHeavy baseDeadHeavy baseMassThrow baseThrowWasted; do node timeline_cdp.mjs --book $b --out $out --quiet 5 --timeout 120 > /dev/null 2>&1; echo "$b $?"; done
for b in baseMultiThrow baseWin; do node timeline_cdp.mjs --book $b --out $out --quiet 5 --timeout 120 --turbo > /dev/null 2>&1; echo "$b turbo $?"; done
for b in baseTrigger bonusMultiThrow bonusBigTotal; do node timeline_cdp.mjs --book $b --out $out --quiet 9 --timeout 400 > /dev/null 2>&1; echo "$b $?"; done
