#!/bin/bash
# Fishnet Fatale math v2 (2026-12-14, SPEC 3.1b): full books of the three new/changed modes, one mode at a time
# (4 threads x batch 1250), then the optimizer on each (SKIP_STATS=1). base / matinee / bonus / super_bonus / gala
# are NOT simulated or optimised: their published files must stay v1's bytes. The stat sheet and format checks run
# once at the very end, after the last optimizer call (the optimizer is not reproducible run to run).
#   bash full_v2.sh > logs/full_v2.log 2>&1
set -e
cd "$(dirname "$0")"
PY=/Applications/anaconda3/envs/math-sdk/bin/python
export PYTHONPATH=../..
echo "start $(date)"
for m in ante ante_vip revue; do
  env PROBE=1 THREADS=4 BATCH=1250 MODES=$m SIMS=100000 $PY run.py   # revue runs sims // 2 = 50k
  echo "books $m done $(date)"
done
for m in ante ante_vip revue; do
  env MODES=$m SKIP_STATS=1 RUST_THREADS=6 $PY run_opt.py
  echo "optimised $m $(date)"
done
echo "exit 0 at $(date)"
