# -*- coding: utf-8 -*-
"""Pickle Panic: re-register the frame-act drawings (registered drawings kept, for the size check), with this folder's
own keying, and a taller working canvas where the act leaves the delivered one (H3's toss).

Why a re-run at all: process.py saved only the COMPOSED drawings (static parts already replaced by the game art's
pixels), which cannot be measured for size, and H3's rings were cut by its 1024 px canvas (rings reach -85 game px,
the canvas edge). The library is called exactly as process.py calls it (same sheets, fixed masks, candidate it picked).

Keying: wp/.claude/skills/game-reskin/scripts/frame_anim.py key() changed at 21:14 on 2026-11-19 (after process.py ran
at 19:25): a magenta-ish pixel more than 3 px from pure background is now kept as drawn, which leaves a pink halo
where the generator's edge blend is wider than 3 px. None of these seven subjects is magenta, so here every visible
pixel with min(R,B) - G > 25 is de-tinted to the nearest clean colour, and an opaque magenta pocket enclosed by the
subject (not reached by the outer background, so key() keeps it when it is not pure) is cleared. The shared script is
not edited: symbol_frames.key is replaced from here.

    /Applications/anaconda3/bin/python3 prep_frames.py register H4 [--margin 64]   # -> work/reg_<SYM>.npz
    /Applications/anaconda3/bin/python3 prep_frames.py control H4                  # re-run vs delivered final_<SYM>.npz
"""
import os, sys, json
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
import symbol_frames as sf
import frame_anim
from symbol_frames import Symbol, rects, outside_circle

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, 'work')
G = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'static/assets/pickle')
STATS = {}


def detint(rgba):
    """visible magenta-tinted pixels take the colour of the nearest clean opaque pixel; returns (image, count)"""
    a = rgba.astype(np.int32); r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    tint = (np.minimum(r, b) - g > 25) & (al > 0)
    n = int(tint.sum())
    if not n:
        return rgba, 0
    clean = (al > 200) & ~tint
    _, (iy, ix) = ndi.distance_transform_edt(~clean, return_indices=True)
    out = rgba.copy(); out[tint, :3] = rgba[iy[tint], ix[tint], :3]
    return out, n


def pockets(rgba):
    """opaque strongly-magenta blobs (>= 6 px) are background the keyer kept: clear them"""
    a = rgba.astype(np.int32)
    mag = (np.minimum(a[..., 0], a[..., 2]) - a[..., 1] > 90) & (a[..., 3] > 0)
    lab, k = ndi.label(mag)
    out = rgba.copy(); n = 0
    if k:
        sizes = ndi.sum(mag, lab, range(1, k + 1))
        big = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= 6])
        big = ndi.binary_dilation(big, iterations=1) & (a[..., 3] > 0)
        n = int(big.sum()); out[big] = 0
    return out, n


def my_key(path):
    k = frame_anim.key(path)
    k, p = pockets(k)
    k, t = detint(k)
    STATS.setdefault(os.path.basename(path), {'pocket_px': p, 'tinted_px': t})
    return k


sf.key = my_key           # symbol_frames.load() looks `key` up in its own module namespace


def sheets(stem, cand): return {cand: [os.path.join(HERE, f'{stem}-1to4-{cand}.png'), os.path.join(HERE, f'{stem}-5to8-{cand}.png')]}


# as in process.py
SPEC = {'H1': ('h1', 'h1-burger-pop', rects((0, 0.78, 1, 1))),
        'H2': ('h2', 'h2-hotdog-squeeze', rects((0, 0.66, 1, 1))),
        'H3': ('h3', 'h3-rings-toss', rects((0.05, 0.84, 0.95, 1))),
        'H4': ('h4', 'h4-spears-fan', rects((0, 0.68, 1, 1))),
        'W': ('w', 'w-wild-chomp', outside_circle(0.38)),
        'S': ('s', 's-bell-ding', rects((0, 0.72, 1, 1))),
        'P': ('p', 'p-jar-pop', rects((0.08, 0.40, 0.92, 0.80)))}


def register(code, margin=64):
    low, stem, fixed = SPEC[code]
    pick = json.load(open(os.path.join(WORK, 'report.json')))[code]['picked']
    sym = Symbol(code, f'{G}/{low}.png', f'{HERE}/ref-{low}.png', sheets(stem, pick), fixed)
    tmp = os.path.join(WORK, '_reg_tmp'); os.makedirs(tmp, exist_ok=True)
    orig, results, rep, regs = sf.process_symbol(sym, tmp, margin=margin, card_colour=(216, 210, 237))
    fin = results[pick]; rg = regs[pick]
    # what the exported frames would still carry after the library's composition (it lerps; tint can survive there)
    np.savez_compressed(os.path.join(WORK, f'reg_{code}.npz'), orig=orig, margin=margin,
                        **{f'r{n}': rg[n] for n in range(1, 9)}, **{f'f{n}': fin[n] for n in range(2, 8)})
    info = {'pick': pick, 'margin': margin, 'canvas': int(orig.shape[0]), 'touches_canvas_edge': rep['candidates'][pick]['touches_canvas_edge'],
            'scales': {n: round(d['scale'], 4) for n, d in rep['candidates'][pick]['drawings'].items()}, 'keying': STATS}
    print(code, json.dumps(info))
    log = os.path.join(WORK, 'reg_log.json'); old = json.load(open(log)) if os.path.exists(log) else {}
    old[code] = info; json.dump(old, open(log, 'w'), indent=1)


def control(code):
    """the re-run (margin 64) against the delivered npz: same registration? (only keying may differ)"""
    z = np.load(os.path.join(WORK, f'reg_{code}.npz')); d = np.load(os.path.join(WORK, f'final_{code}.npz'))
    off = (int(z['margin']) - 64) * 2; S = d['orig'].shape[0]
    out = {}
    for n in range(2, 8):
        A = z[f'f{n}'][off:off + S, off:off + S].astype(int); B = d[f'f{n}'].astype(int)
        cover = (A[..., 3] > 0) | (B[..., 3] > 0)
        diff = np.abs(A - B).max(-1)[cover]
        out[n] = dict(mean=round(float(diff.mean()), 3), p99=round(float(np.percentile(diff, 99)), 1), share_over_8=round(float((diff > 8).mean()), 4))
    o = np.abs(z['orig'][off:off + S, off:off + S].astype(int) - d['orig'].astype(int)).max()
    print(code, 'orig max diff', int(o), json.dumps(out))
    return out


if __name__ == '__main__':
    cmd, code = sys.argv[1], sys.argv[2]
    m = int(sys.argv[sys.argv.index('--margin') + 1]) if '--margin' in sys.argv else 64
    if cmd == 'register':
        register(code, m)
    elif cmd == 'control':
        control(code)
