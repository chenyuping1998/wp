#!/bin/bash
# 12-16 run the four plan groups one after another, never alongside another session's headless Chrome
cd "$(dirname "$0")"
busy() { pgrep -f "Contents/MacOS/Google Chrome --headless" >/dev/null; }
wait_clear() { while true; do if ! busy; then sleep 30; busy || return 0; fi; sleep 20; done; }
for g in ${AUDIT_GROUPS:-errors social replay sizes extra}; do
  wait_clear
  echo "== $g start $(date +%H:%M:%S) swap: $(sysctl -n vm.swapusage | awk '{print $6}')" >> run_all.log
  node pkg_audit.mjs --plan plan_$g.json --out out_$g > out_$g.log 2>&1
  echo "== $g rc=$? end $(date +%H:%M:%S)" >> run_all.log
done
