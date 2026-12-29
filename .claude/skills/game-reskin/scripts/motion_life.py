#!/usr/bin/env python3
"""How alive is the staged package? (house-rules H1c; Tunnel Teller v40, sixth rejection 2026-12-24: "The character animation frame rate
is too low. ... The background is too static.") Films the package itself at an exact 60 fps (film60.mjs) and measures two things:

  cast        jumps: single frames after Spin that carry a change of the figure's box while the frames on both sides hardly do (> 2 % of the
              box and > 2.5 x both neighbours). A figure made of drawings swapped one after another is a row of them, however the held
              drawing is wobbled in between (rejected v40, change per frame: 0 10 1 2 12 1 0 ... 7 0 1 1 11 1); a figure posed every
              frame has none (v41: 0 4 7 7 6 5 5 7 4 3 1).
  background  share of the free background (outside the solid boxes: board, cast, bar, sign) that changes inside 2 s, idle.

  motion_life.py <app> --upload upload/<Game> --stub dist/<game>-playtest [--book-key space] [--out dir]
Boxes come from <app>/design/motion_boxes.json:
  {"size": "1440x900", "cast": [x0, y0, x1, y1], "solid": [[x0, y0, x1, y1], ...], "tap": "720,560", "query": "&x=y", "settle": 2500}
Writes <app>/design/qa/motion-life.json with the package's tree hash (preflight B22 reads it). One headless Chrome, about a minute and a half.
"""
import argparse, functools, glob, http.server, json, subprocess, sys, tempfile, threading, time, shutil
from pathlib import Path
import cv2, numpy as np
HERE = Path(__file__).resolve().parent
JUMP_FAIL, JUMP_WARN, GAP_FAIL, BG_FAIL, BG_WARN = 4, 2, 60, 13, 20      # calibrated 12-24, see house-rules H1c B22
MOVING_MIN = 20                                                         # frames with the figure moving after Spin; fewer = nothing was measured, not "smooth"


def film(url, out, size, secs, every, tap, settle, key, warm=30, skip=0):
    cmd = ['arch', '-arm64', 'node', str(HERE / 'film60.mjs'), '--raw', url, '--out', out, '--size', size, '--secs', str(secs), '--every', str(every), '--skip', str(skip), '--key', key, '--warm', str(warm),
           '--settle', str(settle), '--ready', "!!document.querySelector('canvas')", '--limit', '170'] + (['--tap', tap, '--tap-steps', '300'] if tap else [])
    r = subprocess.run(cmd, capture_output=True, text=True); F = sorted(glob.glob(out + '/f*.jpg'))
    if r.returncode or not F: raise SystemExit('film60: ' + (r.stdout + r.stderr)[-600:])
    return [cv2.imread(f, 0) for f in F]


def cast_motion(g, b):
    c = [cv2.GaussianBlur(x[b[1]:b[3], b[0]:b[2]], (3, 3), 0).astype(np.int16) for x in g]
    d = np.array([100 * (np.abs(c[i + 1] - c[i]) > 14).mean() for i in range(len(c) - 1)])
    n = np.maximum(np.r_[0, d[:-1]], np.r_[d[1:], 0])
    jumps = [i for i in range(1, len(d) - 1) if d[i] > 2 and d[i] > 2.5 * n[i]]                 # one frame carries the change, the ones beside it do not
    k = [100 * (np.abs(c[i + 6] - c[i]) > 14).mean() for i in range(0, len(c) - 6, 6)]; run = m = 0
    for x in k: run = run + 1 if x < 1 else 0; m = max(m, run)
    gap = [(b - a) * 1000 / 60 for a, b in zip(jumps, jumps[1:]) if b - a < 15]
    return dict(jumps=len(jumps), gap_ms=round(float(np.median(gap))) if gap else 0, at_ms=[round(i * 1000 / 60) for i in jumps][:20], moving_frames=int((d > .3).sum()), longest_still_ms=m * 100)


def background(g, solid):
    s = [cv2.GaussianBlur(cv2.resize(x, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), (3, 3), 0).astype(np.int16) for x in g]
    keep = np.ones(s[0].shape, bool)
    for x0, y0, x1, y1 in solid: keep[max(0, int(y0 / 2)):int(y1 / 2), max(0, int(x0 / 2)):int(x1 / 2)] = False
    a = np.stack(s); return dict(free=round(100 * float(keep.mean()), 1), moving_2s=round(100 * float(((a.max(0) - a.min(0)) > 14)[keep].mean()), 1))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('app', type=Path); ap.add_argument('--upload', type=Path); ap.add_argument('--stub', type=Path, required=True); ap.add_argument('--boxes', type=Path)
    ap.add_argument('--out', type=Path); ap.add_argument('--no-write', action='store_true'); ap.add_argument('--secs', type=float, default=5.5); o = ap.parse_args()
    B = json.loads((o.boxes or o.app / 'design/motion_boxes.json').read_text())
    if o.upload:                                             # the shell must be the package: same code bundle
        n = lambda d: sorted(p.name for p in d.rglob('bundle.*.js'))
        if n(o.upload / 'frontend') != n(o.stub): raise SystemExit(f"{o.stub} is not this package: {n(o.stub)} / {n(o.upload / 'frontend')}")
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(o.stub)); H.func.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en" + B.get('query', '')
    tmp = o.out or Path(tempfile.mkdtemp(prefix='motion-life-')); st = B.get('settle', 2500)
    try:
        idle = film(url, str(tmp / 'idle'), B['size'], 2, 4, B.get('tap', ''), st, 'none', 90)
        play = film(url, str(tmp / 'play'), B['size'], o.secs, 1, B.get('tap', ''), st, B.get('key', 'space'), 90)
    finally:
        srv.shutdown()
    r = dict(at=time.strftime('%Y-%m-%d %H:%M:%S'), size=B['size'], cast=cast_motion(play, B['cast']), background=background(idle, B['solid']), limits=dict(jump_fail=JUMP_FAIL, jump_warn=JUMP_WARN, gap_fail=GAP_FAIL, bg_fail=BG_FAIL, bg_warn=BG_WARN))
    if o.upload:
        sys.path.insert(0, str(HERE)); from phone_memory_probe import tree_hash; r["frontend_tree_sha256"] = tree_hash(o.upload / 'frontend')
    print(json.dumps(r, ensure_ascii=False))
    if not o.no_write: q = o.app / 'design/qa/motion-life.json'; q.parent.mkdir(parents=True, exist_ok=True); q.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    if not o.out: shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
