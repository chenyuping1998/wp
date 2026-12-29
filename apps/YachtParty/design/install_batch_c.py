"""Install Starboard Sweetheart art batch C (2026-12-08): painted small parts for what the board still draws in code
(the respin track's cell frame, chevrons and row lamps; the FREE GAME ladder's dots and flying spark; the late seats'
frames; the last-respin counter plate; the reel-in line and hook; the spin face's glyphs).

    /Applications/anaconda3/bin/python3 -I design/install_batch_c.py

Source: new-games/yacht-party/art/2026-12-08-batch-c/keyed/ (the Codex deliveries keyed off their magenta by
tools/key_batch.py; Claude's picks, one of each pair, recorded in that folder's 收圖紀錄.md). Nothing is redrawn:
each part is cut out of its sheet and scaled; the frames and plates are brought to their proportions by batch B's
refit() (a stretch of the plain run whose two ends match is cut out or duplicated; nothing is stretched), and the
line is cut to a seamless repeat. The states of one part (lamp, dot, frame, plate) are cut with one shared box and
scale, and the report gives the share of pixels where their alpha differs.

Only registers files; the components are wired by the frontend. Writes design/art_batch_c_1208.json (sha256 of
every file written, its source and its numbers: size, nine-slice insets, anchors).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from install_batch_b import crop, fit, parts, plate, resize, tile_strip  # noqa: E402  (batch B's helpers)

APP = Path(__file__).resolve().parents[1]
ART = Path('/Users/stone/stake-engine/new-games/yacht-party/art/2026-12-08-batch-c')
KEYED = ART / 'keyed'
OUT = APP / 'static/assets/yacht'
REC: dict = {}

# the picks (收圖紀錄.md)
PICK = {
    'cell-frame': 'cell-frame-a',
    'chevron': 'chevron-a',
    'deck-lamp': 'deck-lamp-a',
    'dots': 'dots-b',
    'hook': 'hook-a',  # retake 1; hook-line's hooks read as a capital letter
    'line': 'hook-line-a',
    'respins-plate': 'respins-plate-a',
    'bar-glyphs': 'bar-glyphs-a',
}


def load(name: str) -> np.ndarray:
    return np.asarray(Image.open(KEYED / f'{name}.png').convert('RGBA'))


def save(img: np.ndarray, rel: str, src: str, info: dict | None = None) -> None:
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(img)
    if p.suffix == '.webp':
        im.save(p, 'WEBP', quality=90, method=6)
    else:
        im.save(p, optimize=True)
    REC[rel] = {'sha': hashlib.sha256(p.read_bytes()).hexdigest()[:16], 'from': src, 'size': list(im.size),
                'bytes': p.stat().st_size, **(info or {})}


def trim(a: np.ndarray, t: int = 8) -> np.ndarray:
    m = a[..., 3] > t
    ys, xs = np.where(m)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def states(a: np.ndarray, boxes, W: int, H: int, pad: float = 0.05) -> tuple[list[np.ndarray], float]:
    """the states of one part at W x H: all at the first state's scale (scaling each to its own box made their
    outlines disagree by 1-2 %), each placed centred and then nudged up to 3 px to sit on the first one's outline;
    returns them and the share of the union of their opaque pixels where they disagree (0 = one outline)"""
    ts = [trim(crop(a, b)) for b in boxes]
    s = min(W * (1 - 2 * pad) / ts[0].shape[1], H * (1 - 2 * pad) / ts[0].shape[0])
    rs = [resize(t, max(1, round(t.shape[1] * s)), max(1, round(t.shape[0] * s))) for t in ts]

    def place(r: np.ndarray, dx: int = 0, dy: int = 0) -> np.ndarray:
        c = np.zeros((H, W, 4), np.uint8)
        y0, x0 = (H - r.shape[0]) // 2 + dy, (W - r.shape[1]) // 2 + dx
        c[y0:y0 + r.shape[0], x0:x0 + r.shape[1]] = r
        return c
    out = [place(rs[0])]
    m0 = out[0][..., 3] > 128
    for r in rs[1:]:
        best = None
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                c = place(r, dx, dy)
                m = c[..., 3] > 128
                x = (m ^ m0).sum() / max(1, (m | m0).sum())
                if best is None or x < best[0]:
                    best = (x, c)
        out.append(best[1])
    ms = [o[..., 3] > 128 for o in out]
    union = np.logical_or.reduce(ms)
    diff = np.logical_or.reduce([m ^ ms[0] for m in ms[1:]])
    return out, round(float(diff.sum()) / max(1, union.sum()), 4)


def straighten(c: np.ndarray) -> tuple[np.ndarray, float]:
    """a strip drawn a little off the horizontal: each column shifted (sub-pixel) by the fitted slope of its top and
    bottom edges, so its two ends sit at the same height and a repeat joins without a step"""
    m = c[..., 3] > 128
    xs = np.where(m.any(0))[0]
    top = np.array([np.where(m[:, x])[0].min() for x in xs], float)
    bot = np.array([np.where(m[:, x])[0].max() for x in xs], float)
    slope = float((np.polyfit(xs, top, 1)[0] + np.polyfit(xs, bot, 1)[0]) / 2)
    pad = int(np.ceil(abs(slope) * c.shape[1] / 2)) + 2
    f = np.pad(c.astype(np.float32), ((pad, pad), (0, 0), (0, 0)))
    f[..., :3] *= f[..., 3:4] / 255.0
    out = np.zeros_like(f)
    ys = np.arange(f.shape[0], dtype=np.float32)
    mid = c.shape[1] / 2
    for x in range(c.shape[1]):
        src = ys + slope * (x - mid)
        for k in range(4):
            out[:, x, k] = np.interp(src, ys, f[:, x, k], left=0, right=0)
    al = out[..., 3:4]
    out[..., :3] = np.where(al > 0.5, out[..., :3] * 255.0 / np.maximum(al, 1e-3), 0)
    out = np.clip(out, 0, 255).astype(np.uint8)
    return trim(out), slope


def frames() -> None:
    name = PICK['cell-frame']
    a = load(name)
    ps = parts(a)
    sq = [p for p in ps if p[2] / p[3] < 1.3]
    wide = [p for p in ps if p[2] / p[3] >= 1.3][0]
    rest, info = plate(trim(crop(a, sq[0])), 512, 512, (0, 0, 0, 0))
    lit, info_l = plate(trim(crop(a, sq[1])), 512, 512, (0, 0, 0, 0), like=info)
    ms = [rest[..., 3] > 128, lit[..., 3] > 128]
    xor = round(float((ms[0] ^ ms[1]).sum()) / max(1, (ms[0] | ms[1]).sum()), 4)
    sl = safe_slice(slice_of(rest), slice_of(lit), info['reach_scaled'])
    save(rest, 'ypCellFrame.webp', f'{name}#0', {**info, 'slice': sl})
    save(lit, 'ypCellFrameLit.webp', f'{name}#1', {**info_l, 'slice': sl, 'alpha_xor_vs_rest': xor})
    w = trim(crop(a, wide))
    img, info_w = plate(w, 640, 362, (0, 0, 0, 0))
    save(img, 'ypCellFrameWide.webp', f'{name}#2', {**info_w, 'slice': safe_slice(slice_of(img), info_w['reach_scaled'])})


def safe_slice(*cands) -> list[int]:
    """one set of nine-slice insets for all states: per side the largest of the measured knot reach (+4 px) and
    batch B's reach() of the drawn ends, so no corner knot is ever stretched"""
    return [max(c[i] + (4 if len(cands) and c is cands[-1] else 0) for c in cands) for i in range(4)]


def slice_of(img: np.ndarray) -> list[int]:
    """nine-slice insets [l, t, r, b]: from each edge to just past the corner knot, measured as the first row
    (column) from the edge whose opaque run is the plain rope (the knots stand out from the rope's line)"""
    m = img[..., 3] > 128
    h, w = m.shape
    out = []
    for axis, n in ((0, w), (1, h)):
        # thickness of the frame's band on each line across: the plain rope has a constant one
        prof = m.sum(axis=axis)  # opaque count per column (axis 0) or per row (axis 1)
        mid = np.median(prof[n // 3: 2 * n // 3])
        busy = np.where(np.abs(prof - mid) > 0.08 * mid + 2)[0]
        lo = int(busy[busy < n // 2].max()) + 1 if (busy < n // 2).any() else 0
        hi = int(n - busy[busy > n // 2].min()) if (busy > n // 2).any() else 0
        out.append((lo, hi))
    (l, r), (t, b) = out
    return [l + 4, t + 4, r + 4, b + 4]


def small() -> None:
    a = load(PICK['chevron'])
    c = trim(crop(a, parts(a)[0]))
    s = 160 / c.shape[1]
    save(resize(c, 160, round(c.shape[0] * s)), 'ypChevron.webp', PICK['chevron'] + '#0')

    a = load(PICK['deck-lamp'])
    ps = parts(a)
    t0 = trim(crop(a, ps[0]))
    H = 128
    W = round(H * t0.shape[1] / t0.shape[0] / 0.96)
    lamps, xor = states(a, ps[:3], W, H)
    for key, img, i in zip(('ypLampOff', 'ypLampWhite', 'ypLampGold'), lamps, range(3)):
        save(img, f'{key}.webp', f"{PICK['deck-lamp']}#{i}", {'alpha_xor_states': xor})

    a = load(PICK['dots'])
    ps = parts(a)
    dots, xor = states(a, ps[:3], 64, 64)
    for key, img, i in zip(('ypDot', 'ypDotOn', 'ypDotNext'), dots, range(3)):
        save(img, f'{key}.webp', f"{PICK['dots']}#{i}", {'alpha_xor_states': xor})
    save(fit(crop(a, ps[3]), 128), 'ypDotSpark.webp', f"{PICK['dots']}#3")


def line_hook() -> None:
    a = load(PICK['hook'])
    hook = max(parts(a), key=lambda p: p[2] / p[3])
    h = trim(crop(a, hook))
    s = 256 / h.shape[0]
    img = resize(h, round(h.shape[1] * s), 256)
    save(img, 'ypHook.webp', PICK['hook'] + '#0', {'eye': eye_of(img)})
    # the cord, turned to run along x like ypRope (WinRope's MeshRope repeats it along the path), cut to a seamless
    # repeat and brought to 32 px thick; ypLineV is the same strip upright, for a vertical TilingSprite
    a = load(PICK['line'])
    cord = min(parts(a), key=lambda p: p[2] / p[3])
    c = trim(crop(a, cord, pad=0))
    c, slope = straighten(np.ascontiguousarray(np.rot90(c, 1)))
    strip, x0, x1, err = tile_strip(c)
    strip = resize(strip, round(strip.shape[1] * 32 / strip.shape[0]), 32)
    save(strip, 'ypLine.webp', PICK['line'] + f'#1 y {x0}..{x1}', {'seam_error': round(float(err), 2), 'straightened_slope': round(slope, 5)})
    save(np.ascontiguousarray(np.rot90(strip, -1)), 'ypLineV.webp', PICK['line'] + f'#1 y {x0}..{x1}')


def eye_of(img: np.ndarray) -> list[float]:
    """the hook's eye (where the line ties on): the centre of the topmost hole, as a 0..1 anchor"""
    m = img[..., 3] > 128
    h, w = m.shape
    from scipy import ndimage
    holes, n = ndimage.label(~m)
    # holes not touching the border
    edge = set(np.unique(np.concatenate([holes[0], holes[-1], holes[:, 0], holes[:, -1]])))
    best = None
    for i in range(1, n + 1):
        if i in edge:
            continue
        ys, xs = np.where(holes == i)
        if len(ys) < 10:
            continue
        if best is None or ys.mean() < best[1]:
            best = (xs.mean(), ys.mean())
    if best is None:
        ys, xs = np.where(m[: h // 8])
        best = (xs.mean(), 0.0)
    return [round(best[0] / w, 3), round(best[1] / h, 3)]


def respins() -> None:
    name = PICK['respins-plate']
    a = load(name)
    ps = parts(a)
    top, bottom = ps[0], ps[1]
    coral, info = plate(trim(crop(a, top)), 768, 128, (0, 0, 0, 0))
    navy, info_n = plate(trim(crop(a, bottom)), 768, 128, (0, 0, 0, 0), like=info)
    ms = [coral[..., 3] > 128, navy[..., 3] > 128]
    xor = round(float((ms[0] ^ ms[1]).sum()) / max(1, (ms[0] | ms[1]).sum()), 4)
    sl = [max(64, info['reach_scaled'][0] + 4), 0, max(64, info['reach_scaled'][2] + 4), 0]
    save(coral, 'ui/ypRespinsPlateCoral.webp', f'{name}#0', {**info, 'slice': sl})
    save(navy, 'ui/ypRespinsPlateNavy.webp', f'{name}#1', {**info_n, 'slice': sl, 'alpha_xor_vs_coral': xor})


def glyphs() -> None:
    name = PICK['bar-glyphs']
    a = load(name)
    ps = parts(a)
    keys = ['ypGlyphStop', 'ypGlyphInfinity', 'ypGlyphNote', 'ypGlyphInfinityRed', 'ypGlyphPlay']
    for i, (key, p) in enumerate(zip(keys, ps)):
        save(fit(crop(a, p), 256), f'{key}.webp', f'{name}#{i}')


def main() -> None:
    frames()
    small()
    line_hook()
    respins()
    glyphs()
    rec = APP / 'design/art_batch_c_1208.json'
    rec.write_text(json.dumps({'source': str(KEYED), 'picks': PICK, 'files': REC}, indent=1, ensure_ascii=False))
    total = 0
    for k, v in REC.items():
        total += v['bytes']
        extra = {x: v[x] for x in ('slice', 'alpha_xor_states', 'alpha_xor_vs_rest', 'alpha_xor_vs_coral', 'eye', 'seam_error') if x in v}
        print(f"{k:30s} {v['size']}  {v['bytes']:7d} B  {extra}")
    print('total', total, 'bytes')


if __name__ == '__main__':
    main()
