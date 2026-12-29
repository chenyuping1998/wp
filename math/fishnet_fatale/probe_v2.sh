#!/bin/bash
# Fishnet Fatale math v2 (2026-12-14, SPEC 3.1b): 10k-book probes of the three new/changed modes, one at a time,
# then the optimizer on each probe (SKIP_STATS=1: configs only). Writes into library/ like a real run; the v1 ante
# files are in _backup_v1_modes_1214/. The full run (full_v2.sh) overwrites these probe books.
#   bash probe_v2.sh > logs/probe_v2.log 2>&1
set -e
cd "$(dirname "$0")"
PY=/Applications/anaconda3/envs/math-sdk/bin/python
export PYTHONPATH=../..
echo "start $(date)"
env PROBE=1 THREADS=4 BATCH=1250 MODES=ante SIMS=10000 $PY run.py
env PROBE=1 THREADS=4 BATCH=1250 MODES=ante_vip SIMS=10000 $PY run.py
env PROBE=1 THREADS=4 BATCH=1250 MODES=revue SIMS=20000 $PY run.py   # revue runs sims // 2 = 10k
echo "sims done $(date)"
env MODES=ante SKIP_STATS=1 RUST_THREADS=6 $PY run_opt.py
env MODES=ante_vip SKIP_STATS=1 RUST_THREADS=6 $PY run_opt.py
env MODES=revue SKIP_STATS=1 RUST_THREADS=6 $PY run_opt.py
echo "exit 0 at $(date)"
