"""2026-12-19: closed-eye drawings for the eight monkey cards (Fang Frenzy symbol-motion direction needs a blink).
Writes design/qa_symbols/cuts/<body>_blink.png: the body drawing with both eyes closed, pixel-identical
elsewhere, so the rig can swap it on the body mesh (linkedmesh, same UVs and weights).
The eye openings are found on the colour drawings (the sclera is the whitest thing in the face) and reused on
the gold Wild redraws, which share the colour drawing's geometry. Usage: python cut_blink.py [--sheet out.png]"""
import sys, numpy as np, cv2
from pathlib import Path
from PIL import Image
ART = Path(__file__).resolve().parents[2] / 'static/assets/artBriefSymbols'
# outputs stay out of static/ (and so out of the build) until the rigs use them
OUT = Path(__file__).resolve().parent / 'cuts'
# per character: (main eye box, far eye box) in 512 canvas px, loose boxes around each eye opening
EYES = {
    'h1': [(258, 140, 316, 176), (314, 142, 336, 164)],
    'h2': [(200, 132, 246, 170), (166, 140, 186, 168)],
    'h3': [(208, 142, 260, 180), (178, 144, 199, 170)],
    'h4': [(258, 126, 320, 166), (320, 130, 344, 154)],
}
SOURCES = {f'h{i}': f'h{i}_body' for i in range(1, 5)}
SOURCES.update({f'w_h{i}': f'w_h{i}_subject' for i in range(1, 5)})

def openings(color):
    """eye-opening masks from the colour drawing: the white of the eye plus the iris. The iris is told from the
    outline by thickness: eroding the dark pixels removes the ~4 px ink lines and leaves the iris core, which is
    grown back inside the dark pixels. Nothing outside the white + iris is ever touched."""
    rgb = color[..., :3].astype(int); lum = rgb.mean(-1); sat = rgb.max(-1) - rgb.min(-1); solid = color[..., 3] > 200
    out = []
    for (x0, y0, x1, y1) in EYES_CUR:
        box = np.zeros(lum.shape, bool); box[y0:y1, x0:x1] = True
        thr = max(200, np.percentile(lum[box & solid], 92))
        m = (box & (lum >= thr - 30) & (sat < 90) & solid).astype(np.uint8)
        k, lab, st, _ = cv2.connectedComponentsWithStats(m)
        if k < 2: raise SystemExit(f'no sclera in {x0, y0, x1, y1}')
        keep = [i for i in range(1, k) if st[i, 4] >= .15 * st[1:, 4].max()]
        sclera = np.isin(lab, keep)
        hull = np.zeros(lum.shape, np.uint8)
        cv2.fillConvexPoly(hull, cv2.convexHull(np.argwhere(sclera)[:, ::-1].astype(np.int32)), 1)
        dark = ((lum < 120) & solid & box).astype(np.uint8)
        core = cv2.erode(dark, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
        core &= cv2.erode(hull, np.ones((3, 3), np.uint8))
        iris = cv2.dilate(core, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) & dark
        # the soft half-tone between white and ink (anti-aliasing, the eye's own shading) inside the hull
        mid = hull.astype(bool) & ~dark.astype(bool)
        opening = sclera | iris.astype(bool) | mid
        opening = cv2.morphologyEx(opening.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
        out.append(opening)
    return out

def close_eyes(img, masks):
    """the opening becomes lid (its own skin colour), crossed by one gently sagging lash line, corner to corner"""
    a = img.astype(float); rgb = a[..., :3]; lum = rgb.mean(-1)
    for mask in masks:
        m8 = mask.astype(np.uint8); ys, xs = np.nonzero(mask); top, bot = ys.min(), ys.max()
        ring = cv2.dilate(m8, np.ones((11, 11), np.uint8)).astype(bool) & ~mask & (a[..., 3] > 200)
        lower = ring.copy(); lower[:int((top + bot) / 2), :] = False
        skin = rgb[lower & (lum > 120)]
        if len(skin) < 10: skin = rgb[ring & (lum > 120)]
        lid = np.median(skin, 0)
        dk = rgb[ring]; ink = dk[np.argsort(dk.mean(-1))[:max(5, len(dk) // 8)]].mean(0)
        cover = cv2.GaussianBlur(m8.astype(float), (0, 0), .6); cover = np.maximum(cover, m8)
        a[..., :3] = rgb * (1 - cover[..., None]) + lid * cover[..., None]
        L = xs.argmin(); R = xs.argmax()
        p0 = np.array([xs[L], ys[xs == xs[L]].mean()]); p1 = np.array([xs[R], ys[xs == xs[R]].mean()])
        sag = top + (bot - top) * .72
        u = np.linspace(0, 1, 48)
        base = p0[None] * (1 - u[:, None]) + p1[None] * u[:, None]
        mid_y = (p0[1] + p1[1]) / 2
        pts = base.copy(); pts[:, 1] += (sag - mid_y) * np.sin(np.pi * u)
        S = 4; H, W = mask.shape; big = np.zeros((H * S, W * S), np.uint8)
        thick = max(2.4, (bot - top) * .15)
        cv2.polylines(big, [np.round(pts * S).astype(np.int32).reshape(-1, 1, 2)], False, 255, int(round(thick * S)), cv2.LINE_AA)
        line = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA).astype(float) / 255
        a[..., :3] = a[..., :3] * (1 - line[..., None]) + ink * line[..., None]
    return np.clip(a, 0, 255).astype(np.uint8)

EYES_CUR = None
def main():
    global EYES_CUR
    sheet = []
    for cid, src in SOURCES.items():
        base = cid[2:] if cid.startswith('w_') else cid
        EYES_CUR = EYES[base]
        color = np.array(Image.open(ART / f'{base}_body.png').convert('RGBA'))
        masks = openings(color)
        img = np.array(Image.open(ART / f'{src}.png').convert('RGBA'))
        out = close_eyes(img, masks)
        Image.fromarray(out).save(OUT / f'{src}_blink.png', optimize=True)
        sheet.append((src, img, out))
        print(cid, src, 'eyes', [int(m.sum()) for m in masks])
    if '--sheet' in sys.argv:
        p = sys.argv[sys.argv.index('--sheet') + 1]
        x0, y0, x1, y1, S = 150, 100, 370, 200, 2
        tiles = []
        for name, a, b in sheet:
            for im in (a, b):
                bg = Image.new('RGBA', (512, 512), (60, 60, 70, 255)); bg.alpha_composite(Image.fromarray(im))
                tiles.append(bg.crop((x0, y0, x1, y1)).resize(((x1 - x0) * S, (y1 - y0) * S), Image.LANCZOS))
        W, H = tiles[0].size
        out = Image.new('RGB', (W * 2, H * len(sheet)))
        for i, t in enumerate(tiles): out.paste(t.convert('RGB'), ((i % 2) * W, (i // 2) * H))
        out.save(p)

if __name__ == "__main__":
    main()
