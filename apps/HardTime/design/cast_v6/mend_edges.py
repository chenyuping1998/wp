"""Three small faults on the boss's own cut edges, seen frame by frame in the clips that lift the chest (12-23; the published v31 has them too):
  arms_upper  a margin of cloth 3-6 px wide was left OUTSIDE the sleeve's ink line, from the shoulder down to the elbow
  fore_under  a black tick under the forearm and a row of loose specks beside the elbow
  body        under the forearm the painted (hidden) outline ran 9 px inside the drawn one: a step when the arms lift
The untouched originals stay beside them as *.edge.png. Run after mend_cuff.py, before build_v6.py:
  /Applications/anaconda3/bin/python3 design/cast_v6/mend_edges.py"""
from pathlib import Path
import shutil
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.interpolate import CubicSpline
SRC = Path(__file__).resolve().parent / 'src/prisoner'; H, W = 2048, 1024; y, x = np.mgrid[:H, :W].astype(np.float32)
load = lambda p: np.asarray(Image.open(p).convert('RGBA')).astype(np.float32); save = lambda a, n: Image.fromarray(a.round().clip(0, 255).astype(np.uint8)).save(SRC / f'{n}.png', optimize=True)


def orig(n):                                             # fore_under / full are rewritten by mend_cuff each time; the others only here
    keep = SRC / f'{n}.edge.png'
    if n in ('fore_under', 'full'): return load(SRC / f'{n}.png')
    if not keep.exists(): shutil.copy2(SRC / f'{n}.png', keep)
    return load(keep)


# sleeve: follow the ink line's own centre, keep it whole, drop what lies outside it
arms = orig('arms_upper'); lum = arms[..., :3].mean(-1)
TOP = [(435, 356.5), (440.2, 350), (441.5, 346), (445, 341), (450, 336.6), (457, 334)]     # by hand where a second, false line runs beside it
cy, cx = [t[0] for t in TOP], [t[1] for t in TOP]; prev = 334.
for r in range(460, 640, 3):
    win = np.arange(int(prev) - 6, int(prev) + 5); w = np.clip(70 - lum[r, win], 0, None) * (arms[r, win, 3] > 200)
    if w.sum() < 20: break
    prev = float((win * w).sum() / w.sum()); cy.append(r); cx.append(prev)
last = cy[-1]; cx = np.r_[cx[:6], ndi.gaussian_filter1d(np.array(cx[6:]), 1.5, mode='nearest')]; f = CubicSpline(cy, cx); slope = f(y[:, 0], 1)
line, s = f(y[:, 0])[:, None], np.sqrt(1 + slope ** 2)[:, None]; gone = np.where((y >= 435) & (y <= last), np.clip(3.1 - (line - x) / s, 0, 1), 1)
arms[..., 3] *= gone; 
# the other sleeve kept a second, older black edge outside its line, ending in a square cut above the crossed arm; its own line goes on to that arm instead
RIGHT = np.array([(441, 722), (447, 730), (452.5, 737), (457, 742.5), (463, 746.7), (476, 752), (494, 757.7), (509, 762), (524, 765.3), (544, 769), (561, 771.3), (574, 772.2), (584, 771.6), (594, 769.8), (604, 767.6), (616, 764.5)])
g = CubicSpline(RIGHT[:, 0], RIGHT[:, 1]); out_r = (x - g(y[:, 0])[:, None]) / np.sqrt(1 + g(y[:, 0], 1) ** 2)[:, None]; gone_r = np.where((y > 453) & (y < 616) & (x > 735), np.clip(3.1 - out_r, 0, 1), 1)
arms[..., 3] *= gone_r; im = Image.new('L', (70 * 8, 80 * 8)); ImageDraw.Draw(im).line([((g(v) - 730) * 8, (v - 545) * 8) for v in np.arange(552, 616.5, 1)], fill=255, width=36, joint='curve'); m = np.zeros((H, W), np.float32); m[545:625, 730:800] = np.asarray(im.resize((70, 80), Image.BOX)) / 255.; m *= np.clip((y - 552) / 8, 0, 1)
al = arms[..., 3] / 255; o = m + al * (1 - m); arms[..., :3] = np.where(o[..., None] > 0, (np.array([6, 5, 4]) * m[..., None] + arms[..., :3] * (al * (1 - m))[..., None]) / np.maximum(o, 1e-3)[..., None], 0); arms[..., 3] = o * 255
save(arms, 'arms_upper'); print('sleeve: rows 435 to', last, 'px removed', int((gone < .5).sum() and ((gone < .5) & (orig('arms_upper')[..., 3] > 90)).sum()))

# forearm: the tick, the specks
fore = orig('fore_under'); a = fore[..., 3]; box = (x > 350) & (x < 385) & (y > 744) & (y < 762)
base = np.clip(np.interp(x, [335, 440], [748.2, 746.8]) - y + .5, 0, 1); n0 = int((a[box] > 90).sum()); a = np.where(box, a * base, a)
lab, n = ndi.label(a > 0, np.ones((3, 3))); size = ndi.sum(a > 0, lab, np.arange(n + 1)); a = np.where(size[lab] < size.max(), 0, a); fore[..., 3] = a; save(fore, 'fore_under'); print('forearm: tick', n0 - int((a[box] > 90).sum()), 'px, loose pieces', n - 1)

# jacket: the hidden outline moves out until it meets the drawn one, with the cloth beside it
body = orig('body'); shift = 11.4 * np.clip((y - 672) / 80, 0, 1) ** 1.6; shift = np.where(y < 757, shift, 0); fall = np.clip(1 - (x - 372) / 70, 0, 1); fall = fall * fall * (3 - 2 * fall)
pm = body.copy(); pm[..., :3] *= pm[..., 3:] / 255; zone = (y > 671) & (y < 757) & (x < 445)
src = pm * ~((y < 758) & (x < 371.5))[..., None]                                     # the drawn line's own soft top end would travel along and smear
moved = np.dstack([ndi.map_coordinates(src[..., k], [y, x + shift * fall], order=1) for k in range(4)]); mix = np.where(x < 366, 1, np.clip((757 - y) / 6, 0, 1))[..., None]
out = np.where(zone[..., None], moved * mix + pm * (1 - mix), pm); out[..., :3] = np.where(out[..., 3:] > 0, out[..., :3] * 255 / np.maximum(out[..., 3:], 1e-3), 0)


def ink(a):                                              # the shoulder line fades out 4 px before it reaches the sleeve's: close it
    im = Image.new('L', (60 * 8, 40 * 8)); ImageDraw.Draw(im).line([((px - 320) * 8, (py - 415) * 8) for px, py in ((343, 441.8), (349, 439.4), (354, 437), (360, 434.2), (366, 431.6))], fill=255, width=35, joint='curve')
    m = np.zeros((H, W), np.float32); m[415:455, 320:380] = np.asarray(im.resize((60, 40), Image.BOX)) / 255.; al = a[..., 3] / 255; o = m + al * (1 - m)
    a[..., :3] = np.where(o[..., None] > 0, (np.array([6, 5, 4]) * m[..., None] + a[..., :3] * (al * (1 - m))[..., None]) / np.maximum(o, 1e-3)[..., None], 0); a[..., 3] = o * 255; return a


out = ink(out); save(out, 'body')

# the assembled rest pose, for whoever draws from it
# the assembled picture is what the game draws: the mended drawings on top of each other (mending it separately once left a bite above the elbow)
full = Image.new('RGBA', (W, H))
for n in ('body', 'towel', 'arms_upper', 'fore_under', 'fore_over', 'head'): full.alpha_composite(Image.open(SRC / f'{n}.png').convert('RGBA'))
full.save(SRC / 'full.png', optimize=True)

# --- the warden, same day: two leftovers of the cut
WRD = SRC.parent / 'warden'


def ward(n):
    keep = WRD / f'{n}.edge.png'
    if not keep.exists(): shutil.copy2(WRD / f'{n}.png', keep)
    return load(keep)


def soft(poly):                                          # 1 inside the polygon, 4x supersampled
    im = Image.new('L', (W * 4, H * 4)); ImageDraw.Draw(im).polygon([(px * 4, py * 4) for px, py in poly], fill=255); return np.asarray(im.resize((W, H), Image.BOX)).astype(np.float32) / 255


spike = soft([(268, 336), (300, 340.4), (310.5, 348), (307, 353.4), (302, 357.8), (296.4, 361), (291.5, 361.5), (276, 349)])      # a flat-topped black corner between the club and the fist
tail = np.where((y > 650) & (x > 651), 1 - np.clip(np.interp(y, [650, 668, 684, 696], [667, 665.5, 662.8, 661]) - x + .5, 0, 1), 0)      # the jacket's old outline hanging free below the arm
for n, m in (('bat_fore', spike), ('cord', tail), ('full', None)):
    a = ward(n)
    if n == 'full':                                      # only the pieces themselves leave the assembled picture, nothing under them
        b, c = ward('bat_fore')[..., 3] / 255, ward('cord')[..., 3] / 255; arm = ward('free_arm')[..., 3] / 255; bod = ward('body')[..., 3] / 255; m = np.maximum(spike * (b > 0), tail * (c > 0) * (1 - arm) * (1 - bod))
    a[..., 3] *= 1 - m; Image.fromarray(a.round().clip(0, 255).astype(np.uint8)).save(WRD / f'{n}.png', optimize=True); print('warden', n, 'px removed', int(((m > .5) & (ward(n)[..., 3] > 90)).sum()))
for n in ('free_arm', 'body'): (WRD / f'{n}.edge.png').unlink()      # read only, not changed
