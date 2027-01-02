"""VALKISS board props and effect cels (2026-12-27): VK-F -> static/assets/sprites/bloomFx.

  potion_2/3/5   the multiplier shields, 320 px square, value written on the boss
  vk_spear       the molten spear, point to the right
  vk_lane        the gate over a held reel: arch, posts stretched to five cells, sill
  vk_link        clasp between two shields of a wall
  vk_c_*         4x4 cel atlases (Cel.svelte): trail, impact, slam, lock, flame, burst (cloud), wings (the left wing alone)
usage: python design/build_valkiss_fx.py
"""
import cv2
import numpy as np
from PIL import Image
from vk_art import TMP, load, rs, save, shield, solid, trim, wide

O = "bloomFx/"; sheet = Image.new("RGBA", (1600, 1000), (96, 92, 92, 255))
for i, v in enumerate((2, 3, 5)):
    b = rs(shield(v), 314, 314); q = Image.new("RGBA", (320, 320)); q.alpha_composite(b, (3, 3)); save(q, f"{O}potion_{v}"); sheet.alpha_composite(q.resize((180, 180)), (i * 185, 0))
sp = trim(solid(load("F-spear"))); print("spear shaft row", [round(float(np.where(np.asarray(sp)[:, x, 3] > 128)[0].mean() / sp.height), 3) for x in (900, 1200)]); sp = wide(sp, 900); save(sp, f"{O}vk_spear"); sheet.alpha_composite(wide(sp, 560), (0, 190))
im = wide(trim(solid(load("F-wall-link"))), 200); save(im, f"{O}vk_link"); sheet.alpha_composite(im, (180, 360))

# gate: post centres 340 and 785 stand on the reel's borders (200 px a cell). 78 px above the board, 62 below
g = solid(load("F-gate-lane"), 150); k = 200 / 445; x0, x1 = 262, 863; W = round((x1 - x0) * k); H = 1140
lane = Image.new("RGBA", (W, H)); T, B = 215, 130
lane.paste(rs(g.crop((x0, 600, x1, 960)), W, H - T - B + 4), (0, T - 2)); lane.paste(rs(g.crop((x0, 0, x1, 600)), W, T), (0, 0)); lane.paste(rs(g.crop((x0, 960, x1, 1402)), W, B), (0, H - B))
save(lane, f"{O}vk_lane"); print("lane centre", (562.5 - x0) / (x1 - x0)); sheet.alpha_composite(rs(lane, W * .8, H * .8), (1330, 20))


def cells(name, size=192, foot=0):
    im = np.asarray(load(f"F-cel-{name}")).astype(np.float32); n = im.shape[0] / 4; im[..., :3] *= im[..., 3:] / 255; out = []
    for i in range(16):
        r, c = divmod(i, 4); f = im[round(r * n):round((r + 1) * n), round(c * n):round((c + 1) * n)].copy()
        for ax in (0, 1):
            e = np.clip(np.arange(f.shape[ax]) / 7, 0, 1); e = np.minimum(e, e[::-1]); f *= e[:, None, None] if ax == 0 else e[None, :, None]
        out.append(cv2.resize(f * np.clip((f[..., 3:] - 8) / 18, 0, 1), (size, size), interpolation=cv2.INTER_AREA))
    return out


def atlas(fr, name, q=90):
    h, w = fr[0].shape[:2]; A = np.zeros((h * 4, w * 4, 4), np.float32)
    for i, f in enumerate(fr): A[i // 4 * h:i // 4 * h + h, i % 4 * w:i % 4 * w + w] = f
    A = A.clip(0, 255); al = A[..., 3:].clip(1, 255); A[..., :3] = (A[..., :3] * 255 / al).clip(0, 255); im = Image.fromarray(A.round().astype(np.uint8)); save(im, f"{O}vk_c_{name}", q); return im


prev = [atlas(cells("spear-trail"), "trail"), atlas(cells("spear-impact"), "impact"), atlas(cells("shield-land"), "slam")]
lk = cells("wall-lock"); lk[14] = lk[13] * .5; lk[15] = lk[13] * 0; prev.append(atlas(lk, "lock"))      # its last two cells hold only grey specks
fl = cells("flame-loop"); base = max(np.where(f[..., 3].sum(1) > 255)[0].max() for f in fl); print("flame foot", round(base / 192, 3))
print("loop step", [round(float(np.abs(fl[i] - fl[(i + 1) % 16]).mean()), 1) for i in range(16)])
prev.append(atlas([f * np.clip((base + 1 - np.arange(192)) / 14, 0, 1)[:, None, None] ** 1.2 for f in fl], "flame"))
prev.append(atlas(cells("cloud-burst", 256), "burst", 86))
wg = []
im = np.asarray(load("F-cel-bigwin")).astype(np.float32); n = im.shape[0] / 4; im[..., :3] *= im[..., 3:] / 255
for i in range(16):
    r, c = divmod(i, 4); f = im[round(r * n) + 2:round(r * n) + 312, round(c * n) + 2:round(c * n) + 157].copy(); f *= np.clip((f[..., 3:] - 12) / 24, 0, 1); f = cv2.resize(f, (232, 464), interpolation=cv2.INTER_CUBIC)
    f = (f + .6 * (f - cv2.GaussianBlur(f, (0, 0), 2.2))).clip(0, 255); f[..., :3] = np.minimum(f[..., :3], f[..., 3:]); wg.append(f)
prev.append(atlas(wg, "wings"))
for i, p in enumerate(prev): z = p.copy(); z.thumbnail((330, 330)); sheet.alpha_composite(z, (580 + i % 2 * 345, i // 2 * 335) if i < 6 else (0, 540))
sheet.convert("RGB").save(TMP / "fx.jpg", quality=90)
