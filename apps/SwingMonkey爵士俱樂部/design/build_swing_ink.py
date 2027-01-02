"""The printed ink of the collection and the meter (2026-12-26): static/assets/sprites/swingInk.webp, white, tinted in pixi.

Row 1: the four splashes of Effekseer's Splash.png (Pierre01), row 2: its zigzag sound line Line02.png (NextSoft01).
Both CC0, see CREDITS_EFFEKSEER.md. The soft photographic edges are cut to one flat ink with a clean edge, so they sit
with the club's two-colour print instead of glowing over it.
"""
import os
import numpy as np
from PIL import Image
LIB = 'E:/stake/wp/library/Effekseer/Release/Sample'
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def flat(im, size, lo, hi):
    a = np.asarray(im.convert('RGBA')).astype(np.float32) / 255
    v = Image.fromarray((a[..., :3].mean(-1) * a[..., 3] * 255).astype(np.uint8)).resize(size, Image.LANCZOS)
    v = np.asarray(v).astype(np.float32) / 255
    k = np.clip((v - lo) / (hi - lo), 0, 1); k = k * k * (3 - 2 * k)
    e = np.minimum.outer(np.minimum(np.arange(size[1]), np.arange(size[1])[::-1]), np.full(size[0], 1e9))
    return k * np.clip(e / 3, 0, 1) * np.clip(np.minimum(np.arange(size[0]), np.arange(size[0])[::-1]) / 3, 0, 1)

out = np.zeros((256 + 64, 1024, 4), np.uint8); out[..., :3] = 255
s = Image.open(f'{LIB}/01_Pierre01/Texture/Splash.png')
for i in range(4):
    x, y = (i % 2) * 256, (i // 2) * 256
    out[:256, i * 256:(i + 1) * 256, 3] = flat(s.crop((x, y, x + 256, y + 256)), (256, 256), .16, .30) * 255
line = Image.open(f'{LIB}/01_NextSoft01/Texture/Line02.png')
out[256:, :512, 3] = flat(line.crop((0, 40, 128, 88)), (512, 64), .2, .36) * 255
Image.fromarray(out).save(f'{APP}/static/assets/sprites/swingInk.webp', quality=90, alpha_quality=95, method=6)
print(os.path.getsize(f'{APP}/static/assets/sprites/swingInk.webp') // 1024, 'KB', [round(float((out[:256, i*256:(i+1)*256, 3] > 128).mean()), 3) for i in range(4)])
if os.environ.get('SHEET'):
    b = Image.new('RGBA', (1024, 320), (243, 233, 210, 255)); ink = Image.fromarray(out); r = Image.new('RGBA', ink.size, (142, 41, 54, 255)); b.paste(r, (0, 0), ink); b.convert('RGB').save(os.environ['SHEET'])
