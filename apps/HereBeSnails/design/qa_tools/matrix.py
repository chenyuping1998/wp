#!/usr/bin/env python3
"""The whole scenario matrix at the fastest speed: 8 key rounds at every window size, every other round once.

    /Applications/anaconda3/bin/python3 design/qa_tools/matrix.py [--lanes 2] [--out design/qa/matrix-final]

Needs `pnpm dev` (port 3071). Do not touch src/ or static/ while it runs. What has passed is not played again (done.json in
--out; delete the folder to start over). Exit code 1 and a list when a round did not match its book.
"""
import json, re, subprocess, sys, threading
from pathlib import Path
arg = lambda n, d: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
APP = Path(__file__).resolve().parents[2]; OUT = APP / arg("--out", "design/qa/matrix-final"); OUT.mkdir(parents=True, exist_ok=True)
SIZES = ["1600x900", "1280x800", "1024x768", "430x932", "932x430", "400x225"]
KEY = ["base.longTumble", "base.strikeOut", "base.bothBosses", "base.maxWin", "salted.dead", "headcount.seasonAddSpins", "gilt.goldTypical", "base.trigSeason"]
books = [b for b in json.loads((APP / "src/dev/devBooks.json").read_text()) if "." in b]
rest = [b for b in books if b not in KEY]
plan = [(s, b) for s in SIZES for b in KEY] + [(SIZES[i % 6], b) for i, b in enumerate(rest)]
DONE = OUT / "done.json"; done = json.loads(DONE.read_text()) if DONE.exists() else {}
todo = {}
for s, b in plan:
    if f"{s} {b}" not in done: todo.setdefault(s, []).append(b)
jobs = [(s, bs[i:i + 4]) for s, bs in todo.items() for i in range(0, len(bs), 4)]
print(f"{len(plan)} rounds, {sum(len(j[1]) for j in jobs)} to play", flush=True); lock = threading.Lock(); bad = []
def lane():
    while True:
        with lock:
            if not jobs: return
            size, bs = jobs.pop(0)
        r = subprocess.run(["arch", "-arm64", "node", "design/qa_tools/play.mjs", "--turbo", "2", "--timeout", "200", "--max", "2", "--size", size, "--books", ",".join(bs), "--out", str(OUT / size)], cwd=APP, capture_output=True, text=True); text = r.stdout + r.stderr
        with lock:
            (OUT / "log.txt").open("a").write(f"== {size} {bs} exit {r.returncode}\n{text}\n")
            ok = set(re.findall(r"^done (\S+) .*table matches$", text, re.M)) if r.returncode == 0 or "MISMATCH" not in text else set()
            for b in bs:
                if b in ok and r.returncode == 0: done[f"{size} {b}"] = int(re.search(rf"^done {re.escape(b)} \S+ (\d+) texts", text, re.M).group(1))
                else: bad.append(f"{size} {b}")
            DONE.write_text(json.dumps(done, indent=0)); print(f"{len(done)}/{len(plan)} {size} {' '.join(bs)}" + ("" if r.returncode == 0 else "  <-- LOOK"), flush=True)
lanes = [threading.Thread(target=lane) for _ in range(int(arg("--lanes", "2")))]; [t.start() for t in lanes]; [t.join() for t in lanes]
print(f"{len(done)} rounds match, {sum(done.values())} texts read" + (f"; NOT PASSED: {', '.join(bad)}" if bad else "")); sys.exit(bool(bad))
