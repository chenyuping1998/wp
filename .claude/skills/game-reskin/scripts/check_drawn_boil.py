#!/usr/bin/env python3
"""Hand-drawn frame moves must not boil (house-rules H1c, Tunnel Teller front v37 rejected 2026-12-20 for
"Poor animations" + "Low quality assets": every drawing of a move was generated on its own, so the planted legs,
the skirt and the boots were redrawn slightly differently in every frame - they crawled 25-40 % per frame while
only an arm was meant to move. Fixed by rebuilding the drawings as held cels from the rig's layers,
new-games/tunnel-teller/review-1220-fix).

For every drawn clip in <app>/src/game/castDrawnData.ts (CAST_DRAWN_DATA: per character, per rig clip, the drawings
in play order with their anchor and scale; webps under static/assets/castDrawn/), each pair of consecutive different
drawings is placed on one canvas in rig units, and the LOWER BODY (bottom 30 % of the character's rest height: legs,
skirt, boots - the part that stands still in every move) is compared: the share of it that was redrawn, not moved: split into 16 px blocks, a block counts when no shift within +-2 px (4 rig units) brings its mean |dR|+|dG|+|dB| under 25 (a leg leaning a little moves its pixels; a regenerated one changes them).

  python3 check_drawn_boil.py <app dir> [--json] [--fail 2] [--pair 12] [--warn 1] [--pair-warn 6]
  exit 0 = PASS (or WARN only), 1 = FAIL, 2 = nothing to check

FAIL: a clip's mean > --fail % or any single pair > --pair %. WARN: mean > --warn % or a pair > --pair-warn %.
Unresolved drawing keys (no file in the asset table) are a FAIL: a clip that cannot be measured is not a pass.
A clip whose whole body moves by design (a jump, a crouch: Tan Lines' spike and serve) is declared in
<app>/design/drawn_boil_overrides.json {"clips": {"<who>/<clip>": "why"}} and reported as INFO with that reason;
declare one only after looking at its drawings, and check it frame by frame (house-rules B8) instead.
Measured 12-21 at texture resolution: rejected v37 miner 20-67 % mean, teller 2.7-6.0 % (max pair 6.9-23.5 %);
held-cel rebuild 0.0-1.6 % (max pair 5.1 %).
"""
import argparse, json, re, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

RES = 0.5          # canvas px per rig unit
X0, X1, Y0, Y1 = -900, 900, -1700, 60


def load_data(app: Path):
    f = app / 'src' / 'game' / 'castDrawnData.ts'
    if not f.exists():
        return None
    s = f.read_text()
    m = re.search(r'CAST_DRAWN_DATA[^=]*=\s*(\{.*\})\s*;\s*$', s, re.S)
    if not m:
        return None
    return json.loads(m.group(1))


def key_files(app: Path):
    """asset key -> file, read from the app's asset table (src/game/assets.ts: `key: { ... src: new URL('../../assets/x.webp' ...`)"""
    out = {}
    for f in (app / 'src').rglob('assets.ts'):
        for m in re.finditer(r"(\w+)\s*:\s*\{[^}]*?new URL\('([^']+)'", f.read_text()):
            p = (f.parent / m.group(2)).resolve()
            if not p.exists():
                p = (app / 'static' / m.group(2).split('assets/', 1)[-1]).resolve() if 'assets/' in m.group(2) else p
            if not p.exists():
                p = app / 'static' / 'assets' / m.group(2).split('/assets/', 1)[-1]
            out[m.group(1)] = p
    return out


def place(fr, path, cache):
    if fr['key'] in cache:
        return cache[fr['key']]
    im = Image.open(path).convert('RGBA').filter(ImageFilter.GaussianBlur(1))
    w, h = im.size
    sc = fr['scale'] * RES                                   # canvas px per texture px
    im = im.resize((max(1, round(w * sc)), max(1, round(h * sc))), Image.LANCZOS)
    ox = (-X0) * RES - fr['ax'] * w * sc
    oy = (-Y0) * RES - fr['ay'] * h * sc
    can = Image.new('RGBA', (int((X1 - X0) * RES), int((Y1 - Y0) * RES)), (0, 0, 0, 0))
    can.alpha_composite(im, (int(round(ox)), int(round(oy))))
    a = np.asarray(can).astype(np.int16)
    cache[fr['key']] = a
    return a


BLK, SH, THR = 16, 2, 25   # 16 px blocks; a shift of up to 2 px (4 rig units) is allowed, so a leg that leans a little
                           # with the body moves its pixels without counting; a regenerated one changes them


UP = 2   # shifts in 1/UP px steps


def redrawn_share(A, B, both):
    """% of lower-body blocks that no shift within +-SH px (in half-pixel steps) makes match: mean |dR|+|dG|+|dB| > THR
    at the best shift.
    12-21 measured on Tunnel Teller at texture resolution: old v37 miner 30-67 %, teller 2.7-6.0 % (max pair 6.9-23.5 %:
    the rest -> first drawing pop); held-cel rebuild 0.0-1.6 % (max 5.1 %). The plain per-pixel share (no shift) was
    16-37 % / 8-9 % old vs 0-2.3 % new; a 6 px shift with threshold 60 let the old drawings pass.
    12-21 half-pixel shifts: with whole-pixel shifts the rebuilt miner FAILED on the exported webps (3-6 %, max 9.5 %)
    and every flagged block was a boot lace of one and the same drawing: a fine high-contrast pattern whose resampling
    phase differs per drawing (own crop origin, legs scaled by the body sink) plus per-file webp noise. Half-pixel steps:
    rebuilt Tunnel 0.0-0.5 % (max 4.2 %), old v37 still FAIL 12 of 13 clips (miner 19-62 %, teller 4-8 %), Yacht Party
    host still FAIL 6 of 7; only clips under ~3.5 % (old teller win_big_loop 3.4 -> 0.7 %) drop out."""
    import cv2
    H, W = both.shape
    A2 = cv2.resize(A[..., :3].astype(np.float32), None, fx=UP, fy=UP, interpolation=cv2.INTER_LINEAR)
    B2 = cv2.resize(B[..., :3].astype(np.float32), None, fx=UP, fy=UP, interpolation=cv2.INTER_LINEAR)
    S2, b = SH * UP, BLK * UP
    Bp = np.pad(B2, ((S2, S2), (S2, S2), (0, 0)))
    n = bad = 0
    for y in range(0, H - BLK + 1, BLK):
        for x in range(0, W - BLK + 1, BLK):
            if both[y:y + BLK, x:x + BLK].mean() < 0.9:
                continue
            a = A2[y * UP:y * UP + b, x * UP:x * UP + b]
            best = min(np.abs(a - Bp[y * UP + dy:y * UP + dy + b, x * UP + dx:x * UP + dx + b]).sum(-1).mean()
                       for dy in range(2 * S2 + 1) for dx in range(2 * S2 + 1))
            n += 1
            bad += best > THR
    return bad / max(1, n) * 100


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('app')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail', type=float, default=2.0)
    ap.add_argument('--warn', type=float, default=1.0)
    ap.add_argument('--pair', type=float, default=12.0)
    ap.add_argument('--pair-warn', type=float, default=6.0)
    a = ap.parse_args()
    app = Path(a.app)
    data = load_data(app)
    if not data:
        print('nothing to check: no castDrawnData.ts with CAST_DRAWN_DATA')
        sys.exit(2)
    files = key_files(app)
    # 12-24 (Tunnel Teller v41): the drawings are no longer shown as figures - the body is the rig's own layers, only the arms and the
    # heads are drawn (castLive.ts). It holds only if every move is there, no full-figure drawing ships and the body has one drawing a layer.
    live = app / 'static' / 'assets' / 'castLive'
    if (app / 'src' / 'game' / 'castLive.ts').exists() and live.exists():
        rows, bad = [], []
        for who, clips in data.items():
            keys = {fr['key'] for c in clips.values() for fr in c['frames']}
            shipped = sorted(k for k in keys if k in files and files[k].exists())
            f = live / who / 'live.json'
            d = json.loads(f.read_text()) if f.exists() else {'moves': {}, 'pieces': {}}
            legs = sorted(k for k in d['pieces'] if re.search(r'(leg|thigh|shin|boot|foot|pelvis|skirt)', k, re.I))
            if shipped: bad.append(f'{who}: {len(shipped)} full-figure drawings still ship ({shipped[0]})')
            if not d['moves']: bad.append(f'{who}: no castLive/{who}/live.json moves')
            if legs: bad.append(f'{who}: drawn lower-body pieces {legs[:4]}')
            rows.append(dict(who=who, clip=f"{len(d['moves'])} moves", status='PASS', mean=0.0, max=0.0, max_pair=['rig layers', 'rig layers'], pairs=len(d['moves'])))
        if bad: rows = [dict(who='-', clip='-', status='FAIL', mean=0, max=0, max_pair=['', ''], pairs=0, note='; '.join(bad))]
        print(json.dumps(dict(status='FAIL' if bad else 'PASS', clips=rows, live=True), indent=1) if a.json else '\n'.join(r.get('note') or f"PASS {r['who']}: {r['clip']}, the lower body is the rig's own layers" for r in rows))
        sys.exit(1 if bad else 0)
    ov_f = app / 'design' / 'drawn_boil_overrides.json'
    overrides = json.loads(ov_f.read_text()).get('clips', {}) if ov_f.exists() else {}
    rows, worst, unresolved = [], 'PASS', set()
    for who, clips in data.items():
        cache = {}
        rest = next((fr for c in clips.values() for fr in c['frames'] if fr['key'].endswith('_rest')), None)
        top = rest['top'] if rest else min(fr['top'] for c in clips.values() for fr in c['frames'])
        ly = int((0.3 * top - Y0) * RES)                     # canvas row where the lower body starts
        for clip, c in clips.items():
            seq = [fr for i, fr in enumerate(c['frames']) if i == 0 or fr['key'] != c['frames'][i - 1]['key']]
            if c.get('loop') and len(seq) > 2 and seq[-1]['key'] != seq[0]['key']:
                seq = seq + [seq[0]]
            vals = []
            for p, q in zip(seq, seq[1:]):
                miss = [k for k in (p['key'], q['key']) if k not in files or not files[k].exists()]
                if miss:
                    unresolved.update(miss)
                    continue
                A, B = place(p, files[p['key']], cache), place(q, files[q['key']], cache)
                both = (A[..., 3] > 200) & (B[..., 3] > 200)
                both[:ly] = False
                if both.sum() < 500:
                    continue
                vals.append((redrawn_share(A, B, both), p['key'], q['key']))
            if not vals:
                continue
            mean = float(np.mean([v[0] for v in vals]))
            mx = max(vals)
            st = 'FAIL' if mean > a.fail or mx[0] > a.pair else 'WARN' if mean > a.warn or mx[0] > a.pair_warn else 'PASS'
            why = overrides.get(f'{who}/{clip}')
            if why and st != 'PASS':
                st = 'INFO'
            if st == 'FAIL' or (st == 'WARN' and worst == 'PASS'):
                worst = st
            rows.append(dict(who=who, clip=clip, status=st, mean=round(mean, 1), max=round(mx[0], 1), max_pair=[mx[1], mx[2]], pairs=len(vals), **({'why': why} if st == 'INFO' else {})))
    if unresolved:
        worst = 'FAIL'
        rows.append(dict(who='-', clip='-', status='FAIL', mean=0, max=0, max_pair=sorted(unresolved)[:2], pairs=0,
                         note=f'{len(unresolved)} drawing keys have no file in the asset table: ' + ', '.join(sorted(unresolved)[:6])))
    if a.json:
        print(json.dumps(dict(status=worst, clips=rows), indent=1))
    else:
        for r in rows:
            if r.get('note'):
                print('FAIL', r['note']); continue
            print(f"{r['status']:4} {r['who']}/{r['clip']}: lower-body boil mean {r['mean']}% max {r['max']}% ({r['max_pair'][0]} -> {r['max_pair'][1]}, {r['pairs']} pairs)")
        print(worst)
    if not rows:
        sys.exit(2)
    sys.exit(1 if worst == 'FAIL' else 0)


if __name__ == '__main__':
    main()
