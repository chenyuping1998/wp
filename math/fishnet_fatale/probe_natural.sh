#!/bin/bash
# Fishnet Fatale (2026-12-13): natural (un-optimised) averages of the buy tiers, to price MATINEE / MIDNIGHT GALA
# (SPEC 3.1). One run at a time; each LUT is copied to probe/ before the next run overwrites it.
#   bash probe_natural.sh
set -e
cd "$(dirname "$0")"
PY=/Applications/anaconda3/envs/math-sdk/bin/python
export PYTHONPATH=../..
mkdir -p probe
run() {  # tag, env...
  local tag=$1; shift
  env "$@" PROBE=1 THREADS=4 BATCH=1250 $PY run.py > probe/$tag.log 2>&1
  for m in matinee bonus super_bonus gala base ante; do
    f=library/lookup_tables/lookUpTable_$m.csv
    [ -f $f ] && [ $f -nt probe/$tag.log.start ] && cp $f probe/${tag}_$m.csv || true
  done
}
for m in matinee bonus gala; do cp library/lookup_tables/lookUpTable_$m.csv probe/fr0_$m.csv; done  # first run (12-13 03:5x) died in generate_configs after the LUTs were written
touch probe/frs.log.start; run frs MODES=gala SIMS=20000 GALA_REELS=FRS
$PY - <<'EOF'
import csv, glob, statistics
for f in sorted(glob.glob("probe/*_*.csv")):
    pays = [int(r[2]) / 100 for r in csv.reader(open(f))]
    n = len(pays)
    mean = sum(pays) / n
    sd = statistics.pstdev(pays)
    med = sorted(pays)[n // 2]
    cap = sum(p >= 25000 for p in pays)
    nat = [p for p in pays if p < 25000]  # forced wincap books (0.2%) left out: natural shape only
    print(f"{f}: n={n} mean_all={mean:.1f} mean_nocap={sum(nat)/len(nat):.1f} median={med:.1f} sd={sd:.1f} "
          f">=1000x={sum(p>=1000 for p in pays)} cap={cap}")
EOF
