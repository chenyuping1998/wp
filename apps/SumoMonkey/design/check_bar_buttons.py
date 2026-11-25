"""Build gate: the bar's round controls read at their real size (Stone 2026-11-25, 「UI Bar這樣讓按鈕都看不到了」).

Measured, not assumed:
  1. every drawn icon's ink stays inside the small plate's paper face with a margin: ink radius (measured on the icon
     sprite) x its scale (uiTheme 11-25 block `iconScales`) <= face radius (measured on button_disc.png) - MARGIN;
  2. Spin's arrows (UiButton geometry: outer edge 1.32 x radius, radius = betIconScale x width) stay inside the copper
     face measured on spin_disc.png;
  3. contrast icon : face >= 4.5 enabled, and >= 1.8 disabled (plate x buttonPlateDisabledTint, icon faded to
     buttonIconDisabledAlpha) — a disabled control is dim, never gone.
    /Applications/anaconda3/bin/python3 design/check_bar_buttons.py"""
import re, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

APP = Path(__file__).resolve().parents[1]
UI = APP / 'static/assets/sprites/sumoUi'
ICONS = APP / 'static/assets/sprites/sumoIcons'
THEME = (APP / 'src/game/uiTheme.ts').read_text()
MARGIN = .03
INK = 40
fails = []


def face_radius(path, paper=True):
    a = np.asarray(Image.open(path).convert('RGBA')).astype(float)
    h, w = a.shape[:2]
    lum = a[..., :3].mean(2)
    if paper:
        m = (lum > 200) & (a[..., 3] > 200)
    else:                                                   # copper
        m = (np.abs(a[..., 0] - 196) < 30) & (np.abs(a[..., 1] - 125) < 30) & (np.abs(a[..., 2] - 96) < 30)
    lab, _ = ndi.label(m)
    c = lab[h // 2, w // 2]
    if not c:
        return 0, 0
    ys, xs = np.nonzero(lab == c)
    r = np.hypot(xs - (w - 1) / 2, ys - (h - 1) / 2)
    yy, xx = np.mgrid[:h, :w]
    rim = ndi.binary_dilation(lab == c) & ~(lab == c)
    inner = np.hypot(xx[rim] - (w - 1) / 2, yy[rim] - (h - 1) / 2).min() / w   # first non-face pixel from the centre
    return inner, float(np.median(lum[lab == c]))


def num(key, block):
    m = re.search(rf'\b{key}:\s*(0x[0-9a-fA-F]+|[\d.]+)', block)
    if not m:
        fails.append(f'{key} not found in the 11-25 uiTheme block')
        return None
    v = m.group(1)
    return int(v, 16) if v.startswith('0x') else float(v)


block = THEME[THEME.index('11-25 the controls must read at their real size'):]
block = block[:block.index('});')]
scales = {k: float(v) for k, v in re.findall(r'(\w+):\s*([\d.]+),?\n', block[block.index('iconScales'):block.index('}', block.index('iconScales'))])}
icon_keys = dict(re.findall(r"(\w+): '(\w+)'", THEME[THEME.rindex('icons: {'):THEME.index('}', THEME.rindex('icons: {'))]))
asset_src = dict(re.findall(r"(\w+): \{ type: 'sprite', src: new URL\('\.\./\.\./assets/sprites/sumoIcons/(\w+)\.png'", (APP / 'src/game/assets.ts').read_text()))
asset_src.update(dict(re.findall(r"(gbIcon\w+): \{\s*type: 'sprite',\s*src: new URL\('\.\./\.\./assets/sprites/sumoIcons/(\w+)\.png'", (APP / 'src/game/assets.ts').read_text())))

face, face_lum = face_radius(UI / 'button_disc.png')
print(f'small plate: paper face radius {face:.3f} of the button, face luminance {face_lum:.0f}')
for icon, key in sorted(icon_keys.items()):
    file = asset_src.get(key)
    if not file:
        fails.append(f'icon {icon}: asset {key} not found')
        continue
    a = np.asarray(Image.open(ICONS / f'{file}.png').convert('RGBA'))
    ys, xs = np.nonzero(a[..., 3] > 40)
    r = np.hypot(xs - (a.shape[1] - 1) / 2, ys - (a.shape[0] - 1) / 2).max() / a.shape[1]
    s = scales.get(icon)
    if s is None:
        fails.append(f'icon {icon}: no iconScales entry (the 0.62 fallback was tuned for another plate)')
        continue
    ok = r * s <= face - MARGIN
    print(f'  {icon:9s} ink radius {r:.3f} x {s:.2f} = {r * s:.3f}  (limit {face - MARGIN:.3f})  {"ok" if ok else "FAIL"}')
    if not ok:
        fails.append(f'icon {icon} ink {r * s:.3f} > {face - MARGIN:.3f}')

copper, _ = face_radius(UI / 'spin_disc.png', paper=False)
bet = num('betIconScale', block)
if bet is not None:
    outer = 1.32 * bet
    ok = outer <= copper - MARGIN / 2
    print(f'spin: copper face {copper:.3f}, arrows reach {outer:.3f}  {"ok" if ok else "FAIL"}')
    if not ok:
        fails.append(f'spin arrows {outer:.3f} > copper face {copper:.3f}')


def lumin(v):
    v = v / 255
    v = np.where(v <= .03928, v / 12.92, ((v + .055) / 1.055) ** 2.4)
    return v


def ratio(a, b):
    la, lb = sorted((lumin(a), lumin(b)), reverse=True)
    return (la + .05) / (lb + .05)


tint = num('buttonPlateDisabledTint', block)
alpha = num('buttonIconDisabledAlpha', block)
en = ratio(face_lum, INK)
print(f'contrast enabled {en:.1f} (>= 4.5)')
if en < 4.5:
    fails.append(f'enabled contrast {en:.1f}')
if tint is not None and alpha is not None:
    t = ((tint >> 16) & 255) / 255                          # grey tint: one channel
    df = face_lum * t
    di = INK * alpha + df * (1 - alpha)
    dis = ratio(df, di)
    print(f'contrast disabled {dis:.1f} (>= 1.8): face {df:.0f}, icon {di:.0f}')
    if dis < 1.8:
        fails.append(f'disabled contrast {dis:.1f}')

if fails:
    print('FAIL check_bar_buttons:', *fails, sep='\n  ')
    sys.exit(1)
print('check_bar_buttons: ok')
