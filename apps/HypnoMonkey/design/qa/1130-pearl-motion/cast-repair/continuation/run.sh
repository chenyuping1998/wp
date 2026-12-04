#!/bin/sh
set -eu
cd "$(dirname "$0")"
PY=${CAST_REPAIR_PYTHON:-/Applications/anaconda3/bin/python3}
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
if [ "$#" -ne 0 ]; then
  echo "run.sh uses defaults; use individual Python --dest/--candidate options for custom output." >&2
  exit 2
fi
"$PY" repair.py
"$PY" native_wrists.py
"$PY" summarize.py
"$PY" stage_integration.py
"$PY" audit_runtime.py
"$PY" audit_runtime.py --app "$PWD/integration-candidate" --out "$PWD/integration-audit.json"
"$PY" validate.py
