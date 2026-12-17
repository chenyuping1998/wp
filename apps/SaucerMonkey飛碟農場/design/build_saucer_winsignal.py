"""Saucer win signal textures (2026-12-05, Stake: "The symbol win animations
could be improved").

Replaces the ways light Saucer shared with Putt (bloom / pulse / flare from
wp/library/wins/ways) with its own set, made from Effekseer sample textures
(CC0, credited in design/CREDITS_EFFEKSEER.md) and the library's neon line:

  signal.webp   the signal ring that leaves a winning symbol on its beat.
                Effekseer NextSoft01 Sonic_wave_ring005 (a strip: angle along
                x, radius along y) wrapped round a circle: a soft leading edge
                with fine streaks trailing inward. White on transparent, the
                game tints it.
  shock.webp    the flat ring pressed under a symbol as it lands from its
                leap. Effekseer AndrewFM01 Shock_wave_ring002 wrapped the same
                way; drawn squashed (an ellipse on the ground).
  neon_*.webp   wp/library/wins/lines/styles/neon beam + head, copied as is
                (the thin trace along the way and its running head; the
                neon node squiggle is not used).

Both rings are single frames: the game grows them and fades them, the way the
Effekseer samples drive these textures. Run from the app folder:
    python design/build_saucer_winsignal.py
"""
from pathlib import Path
import shutil
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
LIB = APP.parents[1] / 'library'
FX = LIB / 'Effekseer' / 'Release' / 'Sample'
OUT = APP / 'static' / 'assets' / 'sprites' / 'winSignal'
SIZE = 512


def luminance_alpha(path: Path) -> np.ndarray:
    """0..1 light amount of an Effekseer texture (LA images: L times A)."""
    im = Image.open(path)
    if im.mode in ('LA', 'L'):
        im = im.convert('LA')
        l, a = (np.asarray(c, dtype=np.float32) / 255 for c in im.split())
        return l * a
    im = im.convert('RGBA')
    arr = np.asarray(im, dtype=np.float32) / 255
    return arr[..., :3].max(axis=2) * arr[..., 3]


def wrap(strip: np.ndarray, inner: float, outer: float, outer_is_top: bool, repeat: int) -> np.ndarray:
    """Polar-wrap a strip (x = angle, y = radius) into a SIZE x SIZE ring."""
    h, w = strip.shape
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    c = (SIZE - 1) / 2
    dx, dy = xx - c, yy - c
    r = np.hypot(dx, dy) / c                       # 0 centre .. 1 edge
    ang = (np.arctan2(dy, dx) / (2 * np.pi) + 0.5) * repeat % 1.0
    t = (r - inner) / (outer - inner)              # 0 inner .. 1 outer
    inside = (t >= 0) & (t <= 1)
    v = (1 - t) if outer_is_top else t
    sy = np.clip(v * (h - 1), 0, h - 1)
    sx = np.clip(ang * (w - 1), 0, w - 1)
    # bilinear sample
    x0, y0 = np.floor(sx).astype(int), np.floor(sy).astype(int)
    x1, y1 = np.minimum(x0 + 1, w - 1), np.minimum(y0 + 1, h - 1)
    fx, fy = sx - x0, sy - y0
    val = (strip[y0, x0] * (1 - fx) * (1 - fy) + strip[y0, x1] * fx * (1 - fy)
           + strip[y1, x0] * (1 - fx) * fy + strip[y1, x1] * fx * fy)
    # feather both rims so no hard circle edge survives (user rule: no hard rings)
    feather = np.clip(t / 0.08, 0, 1) * np.clip((1 - t) / 0.14, 0, 1) ** 1.5
    return np.where(inside, val * feather, 0.0)


def save_white(alpha: np.ndarray, name: str) -> None:
    a = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
    rgba = np.dstack([np.full_like(a, 255)] * 3 + [a])
    Image.fromarray(rgba, 'RGBA').save(OUT / name, 'WEBP', quality=92, method=6)
    print(f'{name}: peak alpha {a.max()}, coverage {(a > 8).mean():.3f}')


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    # signal ring: bright leading edge outside, streaks trailing in
    sonic = luminance_alpha(FX / '01_NextSoft01' / 'Texture' / 'Sonic_wave_ring005.png')
    signal = wrap(sonic, inner=0.52, outer=0.98, outer_is_top=True, repeat=2)
    # thin it: keep the leading third bright, the streaks soft
    save_white(np.power(signal, 1.25) * 0.95, 'signal.webp')

    # ground shock ring: a soft band, densest just inside the rim
    ring = luminance_alpha(FX / '01_AndrewFM01' / 'Texture' / 'Shock_wave_ring002.png')
    shock = wrap(ring, inner=0.80, outer=0.98, outer_is_top=False, repeat=1)
    save_white(np.power(shock, 1.6) * 0.9, 'shock.webp')

    neon = LIB / 'wins' / 'lines' / 'styles' / 'neon'
    for f in ('neon_beam', 'neon_beam_glow', 'neon_head', 'neon_head_glow'):
        shutil.copyfile(neon / f'{f}.webp', OUT / f'{f}.webp')
    print('neon copied')


if __name__ == '__main__':
    main()
