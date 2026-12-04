#!/bin/zsh
# advisor follow-ups: turbo FG, super buy, live-RGS latency, and the watch reconcile log
out=extra; mkdir -p $out
node timeline_cdp.mjs --book bonusMultiThrow --out $out --quiet 9 --timeout 400 --turbo > /dev/null 2>&1; echo "bonusMultiThrow turbo $?"
node timeline_cdp.mjs --book superBuy --out $out --quiet 9 --timeout 500 > /dev/null 2>&1; echo "superBuy $?"
node timeline_cdp.mjs --book baseMassThrow --out $out --quiet 5 --timeout 120 > /dev/null 2>&1; echo "baseMassThrow $?"
node timeline_cdp.mjs --book baseWin --out $out/lat --quiet 5 --timeout 120 --url 'http://127.0.0.1:3047' --latency 600 > /dev/null 2>&1; echo "latency $?"
node timeline_cdp.mjs --book baseThrowHeavy --out $out --quiet 12 --timeout 120 --turbo > /dev/null 2>&1; echo "baseThrowHeavy turbo $?"
