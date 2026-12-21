"""KO Arcade 12-19 上機回饋: the KO wild tile's letters jump. Splits each fighter's tile (mech/w_<who>.png, 64x42) into
  w_<who>_base.png   the tile with the letters lifted out and the hole filled from the pixels around it
  w_<who>_k.png / _o.png   each letter (fill + its dark outline and drop shadow) on the full 64x42 canvas
The letters are found by colour (the two largest blocks of the letter fill inside the middle band, left = K), then
grown by the dark outline / shadow pixels touching them. HeroStage lays K and O over the base and hops them."""
from collections import deque
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
MECH = ROOT / 'static/assets/sprites/koArcade/mech'
FILL = {
    'master': {(252, 209, 172), (250, 238, 231)},
    'robot': {(53, 244, 245)},
    'wrestler': {(240, 61, 138), (249, 101, 197)},
}
BAND = (9, 37)
# the letters' own drop-shadow colours (taken along with the dark outline)
SHADOW = {'master': {(249, 101, 197), (250, 238, 231), (252, 209, 172)}, 'robot': set(), 'wrestler': set()}  # rows the letters live in (the wrestler's pink stripes are outside)

def lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]

for who, fill in FILL.items():
    im = Image.open(MECH / f'w_{who}.png').convert('RGBA')
    W, H = im.size
    px = im.load()
    inside = lambda x, y: 3 <= x < W - 3 and BAND[0] <= y <= BAND[1]
    seen = set()
    comps = []
    for x in range(W):
        for y in range(H):
            if (x, y) in seen or not inside(x, y) or px[x, y][:3] not in fill:
                continue
            comp = []
            q = deque([(x, y)])
            seen.add((x, y))
            while q:
                p = q.popleft()
                comp.append(p)
                for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    n = (p[0] + d[0], p[1] + d[1])
                    if n not in seen and inside(*n) and px[n][:3] in fill:
                        seen.add(n)
                        q.append(n)
            comps.append(comp)
    comps.sort(key=len, reverse=True)
    letters = sorted(comps[:2], key=lambda c: min(p[0] for p in c))
    masks = []
    for comp in letters:
        m = set(comp)
        # grow twice through dark pixels (outline, then the drop shadow under it)
        for _ in range(3):
            grow = set()
            for (x, y) in m:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        n = (x + dx, y + dy)
                        if n not in m and 0 <= n[0] < W and 0 <= n[1] < H and px[n][3] and (lum(px[n]) < 75 or px[n][:3] in SHADOW[who]):
                            grow.add(n)
            m |= grow
        masks.append(m)
    hole = masks[0] | masks[1]
    for name, m in zip(('k', 'o'), masks):
        out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        o = out.load()
        for p in m:
            o[p] = px[p]
        out.save(MECH / f'w_{who}_{name}.png')
    # the base: fill the hole by repeatedly taking the most common colour of filled neighbours
    base = im.copy()
    b = base.load()
    todo = set(hole)
    while todo:
        done = []
        for (x, y) in todo:
            ns = [b[x + dx, y + dy] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1))
                  if 0 <= x + dx < W and 0 <= y + dy < H and (x + dx, y + dy) not in todo]
            if ns:
                done.append(((x, y), max(set(ns), key=ns.count)))
        if not done:
            break
        for p, c in done:
            b[p] = c
            todo.discard(p)
    base.save(MECH / f'w_{who}_base.png')
    print(who, [len(m) for m in masks])
