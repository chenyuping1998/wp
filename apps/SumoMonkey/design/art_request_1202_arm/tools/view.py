"""view helpers: on-paper conversion of magenta renders; 1:1 + 2x seam/cuff sheet for built candidates.
usage: python3 tools/view.py <out.jpg> <cast>-<letter> ..."""
import sys, json
import numpy as np
from PIL import Image, ImageDraw
PAPER = np.array([236, 228, 212.])
def onpaper(p):
    a = np.asarray(Image.open(p).convert('RGB')).astype(float)
    d = np.linalg.norm(a - [255, 0, 255], axis=-1); al = np.clip((d - 60) / 140, 0, 1)[..., None]
    Mag = np.array([255, 0, 255.]); col = np.where(al > 0.02, (a - (1 - al) * Mag) / np.maximum(al, 0.02), a)
    return Image.fromarray(np.clip(col * al + PAPER * (1 - al), 0, 255).astype(np.uint8))
if __name__ == '__main__':
    out, items = sys.argv[1], sys.argv[2:]
    rows = []
    for it in items:
        c, k = it.split('-')
        geo = json.load(open(f'inputs/{c}-geom.json')); S = np.array(geo['shoulder']); E = np.array(geo['elbow']); u = (E - S) / np.linalg.norm(E - S)
        B = S + u * 0.4 * geo['upper_len']
        hole = np.load(f'inputs/{c}-hole.npy'); ys, xs = np.nonzero(hole)
        im = onpaper(f'review/build/{c}-{k}/hold.png' if k != 'now' else f'inputs/{c}-render.png')
        full = im.crop((xs.min() - 90, ys.min() - 70, xs.max() + 60, ys.max() + 50))
        full = full.resize((int(full.width * 360 / full.height), 360))
        seam = im.crop((int(B[0]) - 70, int(B[1]) - 110, int(B[0]) + 70, int(B[1]) + 70)).resize((280, 360), Image.LANCZOS)
        cx = int(xs[ys < np.percentile(ys, 8)].max()); cy = int(np.percentile(ys, 8))
        cuff = im.crop((cx - 90, cy - 40, cx + 50, cy + 140)).resize((280, 360), Image.LANCZOS)
        el = im.crop((int(E[0]) - 90, int(E[1]) - 90, int(E[0]) + 50, int(E[1]) + 90)).resize((280, 360), Image.LANCZOS)
        tiles = [full, seam, el, cuff]
        row = Image.new('RGB', (sum(t.width for t in tiles) + 15, 360), 'white'); x = 0; d = ImageDraw.Draw(row)
        for t, lab in zip(tiles, ['1:1', 'shoulder seam 2x', 'elbow 2x', 'cuff 2x']):
            row.paste(t, (x, 0)); d.text((x + 4, 4), f'{it} {lab}', fill='red'); x += t.width + 5
        rows.append(row)
    W = max(r.width for r in rows); sheet = Image.new('RGB', (W, 365 * len(rows)), 'white')
    for i, r in enumerate(rows): sheet.paste(r, (0, i * 365))
    sheet.save(out, quality=92); print(sheet.size)
