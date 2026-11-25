"""Bar buttons that read at their real size (Stone 2026-11-25, screenshot of the v38 bar: 「UI Bar這樣讓按鈕都看不到了」).

Why v34-v38 failed: every round control was the whole Prize Medallion plate (button_medallion.png). Its paper face is only
0.45 of the button and the plate art only 0.81 of the button box, so the icons (0.62-0.82 of the button, in the same
ink as the plate's band) landed on the black floral ring: the autoplay arc read as part of the ring, the turbo bolt as an
outline lost in the flowers, the spin's white arrows ran onto the ivory flowers. At ~42 px the flowers are noise too.

  sumoUi/button_disc.png     small controls (menu, -, +, autoplay, turbo, drawer, replay): the medallion's OWN rings
                             with the floral band left out — paper face 0, .345 <- plate face 0, .22; copper line
                             .345, .37 <- .22, .255; ink band .37, .415 <- .26, .275 (x3, so the disc keeps its dark ring
                             on the pale beam); ink / ivory / ink rim .415, .47 <- .355, .405. The rings are the plate's
                             radial median (lathe-clean: flower tips that reach into them drop out). Face 0.69 of the
                             button; the art fills 0.94 of the box (was 0.81).
  sumoUi/button_disc_on.png  the same, copper face (a toggle that is ON)
  sumoUi/spin_disc.png       Spin: the whole medallion, flowers kept (80+ px reads), scaled 1.16 about its centre so it
                             fills 0.94 of the box (no distortion), copper face 0 .. .27; the arrows are sized into it by
                             uiTheme.betIconScale
    /Applications/anaconda3/bin/python3 design/build_bar_buttons_1125.py"""
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

APP = Path(__file__).resolve().parents[1]
SP = APP / 'static/assets/sprites'
OUT = SP / 'sumoUi'
COPPER = np.array([196, 125, 96], float)
plate = np.asarray(Image.open(SP / 'sumoSymbols/p.png').convert('RGBA')).astype(np.float32)
PW = plate.shape[1]
PC = (PW - 1) / 2


# the plate's rings as a clean radial profile: per radius, the median over every angle (the flowers that reach into a
# ring are a minority at any radius, so they drop out; the ring's own ink / copper / ivory stays)
_yy, _xx = np.mgrid[:PW, :PW].astype(np.float32)
_rr = np.hypot(_xx - PC, _yy - PC) / PW
PROFILE_R = np.arange(0, .5, .5 / PW)
PROFILE = np.array([np.median(plate[(_rr >= r) & (_rr < r + 1.5 / PW)], axis=0) if ((_rr >= r) & (_rr < r + 1.5 / PW)).any()
                    else np.zeros(4) for r in PROFILE_R], np.float32)


def polar_remap(size, zones, clean=()):
    """zones: [(new r0, new r1, old r0, old r1)] in fractions of the image width; linear in r inside a zone, the
    angle kept. Supersampled x2 then reduced."""
    S = size * 2
    c = (S - 1) / 2
    yy, xx = np.mgrid[:S, :S].astype(np.float32)
    dx, dy = xx - c, yy - c
    rn = np.hypot(dx, dy) / S
    ro = np.full_like(rn, -1)
    for n0, n1, o0, o1 in zones:
        m = (rn >= n0) & (rn < n1)
        ro[m] = o0 + (rn[m] - n0) * (o1 - o0) / (n1 - n0)
    k = np.where(rn > 1e-6, ro / np.maximum(rn, 1e-6), 0)
    mx = (PC + dx / S * PW * k).astype(np.float32)
    my = (PC + dy / S * PW * k).astype(np.float32)
    out = cv2.remap(plate, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    for n0, n1 in clean:                                 # lathe-clean rings: the radial profile, no flower fragments
        m = (rn >= n0) & (rn < n1)
        for ch in range(4):
            out[..., ch][m] = np.interp(ro[m], PROFILE_R, PROFILE[:, ch])
    out[ro < 0] = 0
    out = np.clip(out, 0, 255)
    return cv2.resize(out, (size, size), interpolation=cv2.INTER_AREA), rn[::2, ::2]


def copper_face(a, rn, face_r):
    """copper over the paper face only (its own paper pixels): the rings' ink stays"""
    centre = (rn < face_r) & (a[..., :3].mean(2) > 150)      # paper only: the copper line (~139) and ink stay
    lum = a[..., :3].mean(2, keepdims=True) / 232
    a = a.copy()
    a[..., :3] = np.where(centre[..., None], np.clip(COPPER * lum, 0, 255), a[..., :3])
    return a


def save(a, name):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT / name, optimize=True)


# small controls: rings only
# face; copper line; the ink band widened x3 (so the disc keeps a dark ring against the pale beam); ink / ivory / ink rim
ZONES = [(0, .345, 0, .22), (.345, .37, .22, .255), (.37, .415, .26, .275), (.415, .47, .355, .405)]
disc, rn = polar_remap(256, ZONES, clean=[(.345, .47)])
save(disc, 'button_disc.png')
save(copper_face(disc, rn, .355), 'button_disc_on.png')

# spin: the whole medallion, isotropic x1.16 (outer .405 -> .47)
K = .47 / .405
spin, rn = polar_remap(512, [(0, .47, 0, .405)])
save(copper_face(spin, rn, .232 * K + .008), 'spin_disc.png')
print('ok: face small .345, spin copper face %.3f (of the button width)' % (.232 * K))
