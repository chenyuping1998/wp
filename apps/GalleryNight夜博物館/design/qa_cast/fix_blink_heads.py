"""Make the blink a blink, not a different drawing (2026-11-28, user: the blink shows an obvious picture cut).

    python design/qa_cast/fix_blink_heads.py

The cast's `head_blink` is a separately painted head: besides the closed eyes its outline, brows and position
all differ a little from `head_idle`, so the swap made the whole head jump. For each figure this aligns the
blink drawing onto the idle one (ECC affine on the alpha), keeps the idle head everywhere and takes only the
closed-eye region from the aligned blink, feathered. The rim-light twin (`rim_head_blink`) gets the same
transform and mask. Written back into cast_atlas.png in place (same frame rectangles), so the rig is unchanged.
"""
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CAST = ROOT / 'static/assets/castSpine43'
PREFIX = {'alchemist': 'wa43mg_', 'homunculus': 'wa43fg_'}

for who, pre in PREFIX.items():
    atlas_json = json.loads((CAST / who / 'cast_atlas.json').read_text(encoding='utf-8'))
    frames = atlas_json.get('frames', atlas_json)
    atlas = np.asarray(Image.open(CAST / who / 'cast_atlas.png').convert('RGBA')).copy()

    def rect(name):
        f = frames[pre + name]
        f = f.get('frame', f)
        return f['x'], f['y'], f['w'], f['h']

    def crop(name):
        x, y, w, h = rect(name)
        return atlas[y:y + h, x:x + w].astype(np.float32) / 255

    idle, blink = crop('head_idle'), crop('head_blink')
    h, w = idle.shape[:2]
    # align blink → idle on the alpha (+ a little luminance for the inner lines)
    def feat(im):
        a = im[..., 3]
        lum = im[..., :3].mean(2) * a
        return cv2.GaussianBlur((0.6 * a + 0.4 * lum).astype(np.float32), (5, 5), 1.2)
    warp = np.eye(2, 3, dtype=np.float32)
    try:
        _, warp = cv2.findTransformECC(feat(idle), feat(blink), warp, cv2.MOTION_AFFINE,
                                       (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6), None, 5)
    except cv2.error as e:
        print(who, 'ECC failed, using identity', e)
    def align(im):
        return cv2.warpAffine(im, warp, (w, h), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    ab = align(blink)
    # the closed-eye region: where the aligned drawings still differ, in the face's upper-middle band
    diff = np.abs(ab[..., :3] - idle[..., :3]).max(2) * np.minimum(ab[..., 3], idle[..., 3])
    band = np.zeros_like(diff)
    band[int(h * 0.25):int(h * 0.72), int(w * 0.12):int(w * 0.92)] = 1
    m = ((diff * band) > 0.18).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    big = sorted(range(1, n), key=lambda i: -stats[i, cv2.CC_STAT_AREA])[:3]
    for i in big:
        if stats[i, cv2.CC_STAT_AREA] > 25:
            keep[lab == i] = 1
    ys, xs = np.where(keep)
    if len(xs):
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        # an ellipse round the eyes (and the brows that close over them), feathered
        mask = np.zeros((h, w), np.float32)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2 + w * 0.05, (y1 - y0) / 2 + h * 0.06
        cv2.ellipse(mask, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1)
        mask = cv2.GaussianBlur(mask, (0, 0), max(2.0, w * 0.025))
    else:
        mask = np.zeros((h, w), np.float32)
    print(who, 'warp', np.round(warp, 3).tolist(), 'eye box', (int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())) if len(xs) else None)
    for name in ['head_blink', 'rim_head_blink']:
        src = 'head_idle' if name == 'head_blink' else 'rim_head_idle'
        if pre + name not in frames or pre + src not in frames:
            continue
        base, raw = crop(src), crop(name)
        bh, bw = base.shape[:2]
        if (bh, bw) == (h, w):
            other, msk = align(raw), mask
        else:
            # the rim twin is drawn at another size: the same warp in its pixels
            k = np.array([[1, 1, bw / w], [1, 1, bh / h]], np.float32)
            other = cv2.warpAffine(raw, warp * k, (bw, bh), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            msk = cv2.resize(mask, (bw, bh), interpolation=cv2.INTER_LINEAR)
        m4 = msk[..., None]
        out = base * (1 - m4) + other * m4
        x, y, ww, hh = rect(name)
        atlas[y:y + hh, x:x + ww] = np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(atlas).save(CAST / who / 'cast_atlas.png')
print('done')
