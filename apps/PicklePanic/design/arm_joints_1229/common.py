"""Arm joints of the two rigs, repainted (2026-12-29). Shared by pepper.py and cook.py; rest.py afterwards.

Both characters' arms were cut into an upper arm and a forearm with the cut in plain sight: an inked cap, pointed corners and a flat
edge at the elbow, and the lower end of the upper arm hung on the wobbling cuff bone, so every bend opened it. The elbow is painted
once, as one arm that narrows, and written into both layers; the lower end of the upper-arm mesh follows the forearm, the bend
spread over UP + DOWN so that the inner line does not fold. Bones, curves, physics and picture sizes stay as they were.
"""
import json, math, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.interpolate import PchipInterpolator, CubicSpline

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
N, Z = 124, 6                                                    # the painted window (rig units = pixels) and its supersampling
UP, DOWN = 60, 12                                                # the bend is spread from UP above the elbow to DOWN below it


def grain(shape, seed, size):
    """soft noise -1..1, for the dry-brush edge the drawing has"""
    r = np.random.default_rng(seed).random(shape); g = np.asarray(Image.fromarray((r * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(size)), np.float32)
    return np.clip((g - g.mean()) / (g.std() * 2 + 1e-6), -1, 1)


def curve(pts, n=400):
    """a smooth line through the points; every column is interpolated along it"""
    p = np.array(pts, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]; q = np.linspace(0, d[-1], n)
    return np.column_stack([CubicSpline(d, p[:, k])(q) if k < 2 else PchipInterpolator(d, p[:, k])(q) for k in range(p.shape[1])])


def area(T, pts, ss=8):
    """coverage 0..1 of a filled outline, on the grid of layer T"""
    h, w = T.shape[:2]; im = Image.new('L', (w * ss, h * ss)); ImageDraw.Draw(im).polygon([(float(x) * ss, float(y) * ss) for x, y in np.array(pts)[:, :2]], fill=255)
    return np.asarray(im.resize((w, h), Image.BOX), np.float32) / 255


def stroke(T, pts, ss=8):
    """coverage of a brush line through x, y, width"""
    h, w = T.shape[:2]; im = Image.new('L', (w * ss, h * ss)); D = ImageDraw.Draw(im)
    for x, y, r in curve(pts, 900): r = max(r, 0) / 2; D.ellipse([(x - r) * ss, (y - r) * ss, (x + r) * ss, (y + r) * ss], fill=255)
    return np.asarray(im.resize((w, h), Image.BOX), np.float32) / 255


def over(T, m, rgb):
    m = m[..., None]; a = T[..., 3:] / 255; al = m + a * (1 - m); T[..., :3] = (np.array(rgb, np.float32) * m + T[..., :3] * a * (1 - m)) / np.maximum(al, 1e-4); T[..., 3:] = al * 255


def under(T, behind):
    """lay the picture `behind` under what is in T (straight alpha: a soft edge keeps its own colour)"""
    a, b = T[..., 3:] / 255, behind[..., 3:] / 255; al = a + b * (1 - a); rgb = T[..., :3] * a + behind[..., :3] * b * (1 - a)
    T[..., :3] = np.where(al > 0, rgb / np.maximum(al, 1e-4), T[..., :3]); T[..., 3:] = al * 255


def erase(T, m): T[..., 3] *= 1 - m


class Rig:
    def __init__(self, name, ink, shade, flesh):
        self.name, self.ink, self.shade, self.flesh = name, ink, shade, flesh
        self.src, self.out = HERE / 'before' / name, APP / 'static/assets/spines' / name
        self.rig = json.loads((self.src / 'cast.json').read_text()); self.names = [b['name'] for b in self.rig['bones']]
        self.bones = {b['name']: b for b in self.rig['bones']}; self.skin = self.rig['skins'][0]['attachments']
        self.atlas = {m[0]: tuple(map(int, m[1].split(','))) for m in re.findall(r'\n(\S+)\nbounds:([\d,]+)', (self.src / 'cast.atlas').read_text())}
        self.sheet = Image.open(self.src / 'cast.png').convert('RGBA'); self.new = np.asarray(self.sheet, np.float32).copy()

    def mat(self, n):
        if not n: return np.eye(3)
        b = self.bones[n]; r = math.radians(b.get('rotation', 0)); c, s = math.cos(r), math.sin(r)
        return self.mat(b.get('parent')) @ np.array([[c, -s, b.get('x', 0)], [s, c, b.get('y', 0)], [0, 0, 1.]])

    def rest_points(self, a):
        v, u = a['vertices'], a['uvs']; i = 0; out = []
        for _ in range(len(u) // 2):
            n = int(v[i]); i += 1; p = np.zeros(2); w = {}
            for _ in range(n):
                b = self.names[int(v[i])]; p += (self.mat(b) @ np.array([v[i + 1], v[i + 2], 1.]))[:2] * v[i + 3]; w[b] = v[i + 3]; i += 4
            out.append((p, w))
        return out

    def corner(self, slot):
        """rig-space top left of the layer's picture at rest"""
        a = self.skin[slot][slot]; w, h = self.atlas[slot][2:]
        if 'uvs' not in a:
            b = self.mat('armL_fore' if slot.startswith('left') else 'armR_fore'); return b[0, 2] + a['x'] - w / 2, b[1, 2] + a['y'] + h / 2
        P = np.array([p for p, _ in self.rest_points(a)]); return P[:, 0].min(), P[:, 1].max()

    def layer(self, slot):
        """the layer's pixels in the sheet being written (a view)"""
        x, y, w, h = self.atlas[slot]; return self.new[y:y + h, x:x + w]

    def save(self):
        Image.fromarray(np.clip(np.round(self.new), 0, 255).astype(np.uint8)).save(self.out / 'cast.png', optimize=True)
        (self.out / 'cast.json').write_text(json.dumps(self.rig, separators=(',', ':'), ensure_ascii=False)); print('written', self.out)

    def paint(self, side, s, old, fore):
        """the window with one continuous elbow; `old` is the two layers as they stood, `fore` the forearm alone"""
        H = N * Z; yy, xx = np.mgrid[0:H, 0:H] / Z
        def line(pts, k): p = np.array(pts, float); return CubicSpline(p[:, 1], p[:, k], bc_type='natural')(yy[:, 0]) if k == 0 else PchipInterpolator(p[:, 1], p[:, k], extrapolate=True)(yy[:, 0])
        def half(pts):                                               # half the width measured along x: the stroke's own width over its slope
            x = line(pts, 0); return line(pts, 2) / 2 * np.sqrt(1 + np.gradient(x, 1 / Z) ** 2)
        o, i, ho, hi = line(s['outer'], 0), line(s['inner'], 0), half(s['outer']), half(s['inner'])
        sh = PchipInterpolator([p[1] for p in s['shade']], [p[0] for p in s['shade']], extrapolate=True)(yy[:, 0])
        sign = 1 if side == 'left' else -1                           # left arm: outer line on the left, shade on the right
        rough, fine = grain((H, H), 7, 5), grain((H, H), 11, 2.2)
        do = sign * (xx - o[:, None]); di = sign * (i[:, None] - xx); ds = sign * (xx - sh[:, None])
        # the flesh keeps the drawing's own faint mottling
        k = np.asarray(old.convert('RGB'), np.float32); flesh = k[(abs(k - self.flesh).max(-1) < 26)]
        base = np.median(flesh, 0); rgb = np.ones((H, H, 3), np.float32) * base + grain((H, H), 3, 14)[..., None] * 4
        rgb[ds + rough * 2.2 > 0] = self.shade
        rgb[(do - ho[:, None] + fine * .7 < 0) | (di - hi[:, None] + fine * .9 < 0)] = self.ink
        alpha = ((do + ho[:, None] + fine * .45 > 0) & (di + hi[:, None] + fine * .45 > 0)).astype(np.float32) * 255
        art = np.dstack([rgb * (alpha[..., None] / 255), alpha]).reshape(N, Z, N, Z, 4).mean((1, 3))
        art[..., :3] = np.where(art[..., 3:] > 0, art[..., :3] * 255 / np.maximum(art[..., 3:], 1e-3), 0)
        y0, yl, yr = s['paint']; y, x = (v[..., None].astype(np.float32) for v in np.mgrid[0:N, 0:N])
        y1 = yl + (yr - yl) * np.clip((x - 58) / 10, 0, 1)                                 # where the painting ends, left and right of the arm
        m = np.clip((y - y0) / 7, 0, 1) * np.clip((y1 - y) / 7, 0, 1)                      # hand over to the drawing at both ends
        a, b = np.where(y < (y0 + y1) / 2, np.asarray(old, np.float32), np.asarray(fore, np.float32)), art; al = a[..., 3:] * (1 - m) + b[..., 3:] * m
        col = (a[..., :3] * a[..., 3:] * (1 - m) + b[..., :3] * b[..., 3:] * m) / np.maximum(al, 1e-3)
        return np.dstack([col, al]), base

    def reweight(self, slot, s):
        """from the elbow down the upper arm's mesh goes with the forearm (it hung on the cuff bone); above it nothing changes"""
        a = self.skin[slot][slot]; ey = self.mat(s['fore'])[1, 2]; out = []; up, down = s.get('bend', (UP, DOWN))
        for p, w in self.rest_points(a):
            t = float(np.clip((ey + up - p[1]) / (up + down), 0, 1)); f = t * t * (3 - 2 * t); new = {}
            for b, x in w.items(): b = s['arm'] if b == s['cuff'] else b; new[b] = new.get(b, 0) + x * (1 - f)
            new[s['fore']] = new.get(s['fore'], 0) + f; new = {b: x for b, x in new.items() if x > .004}; tot = sum(new.values())
            out.append(len(new))
            for b, x in new.items():
                q = np.linalg.inv(self.mat(b)) @ np.array([p[0], p[1], 1.]); out += [self.names.index(b), round(float(q[0]), 3), round(float(q[1]), 3), round(x / tot, 4)]
        a['vertices'] = out

    def elbow(self, side, s):
        """s: at (window corner in rig space), the two outlines and the shade edge as x, y, width in the window, fade, paint.
        Without outlines the two layers already meet at rest: that picture is used as it is (start: where the forearm begins)"""
        X0, Y1 = s['at']; old = Image.new('RGBA', (N, N), (0, 0, 0, 0)); spot = {}
        for slot in (f'{side}_arm_2_hand', f'{side}_arm_0_upper_arm'):
            x, y, w, h = self.atlas[slot]; cx, cy = self.corner(slot); spot[slot] = (round(cx - X0), round(Y1 - cy))
            layer = Image.new('RGBA', (N, N), (0, 0, 0, 0)); layer.paste(Image.fromarray(np.clip(np.round(self.layer(slot)), 0, 255).astype(np.uint8)), spot[slot])
            if slot.endswith('hand') and 'start' in s: layer.paste((0, 0, 0, 0), (0, 0, N, s['start']))
            old.alpha_composite(layer)
            if slot.endswith('hand'): fore = layer.copy()
        art, base = self.paint(side, s, old, fore) if 'outer' in s else (np.asarray(old, np.float32), np.array(self.flesh, np.float32)); b = self.mat(s['fore']); ex, ey = b[0, 2] - X0, Y1 - b[1, 2]
        yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); f0, f1 = s['fade']; y0, y1 = (s['paint'][0], max(s['paint'][1:])) if 'paint' in s else (0, N)
        # upper arm: the painted elbow, thinning out where the same painting lies under it
        up = art.copy(); up[..., 3] *= np.clip((f1 - yy) / (f1 - f0), 0, 1)
        # forearm: the same painting from below the elbow; above it only an unlined round end that stays inside the arm
        fo = art.copy(); cap = np.clip(17.5 - np.hypot(xx - ex, yy - ey), 0, 1) * 255; top = yy < s.get('start', ey + 9)
        fo[top] = np.dstack([np.ones((N, N, 3)) * base, cap])[top]
        for slot, pic, rows in ((f'{side}_arm_0_upper_arm', up, (y0, N)), (f'{side}_arm_2_hand', fo, (0, y1))):
            x, y, w, h = self.atlas[slot]; dx, dy = spot[slot]
            for j in range(max(rows[0], dy), min(rows[1], dy + h)):
                a0, a1 = max(0, dx), min(N, dx + w); self.new[y + j - dy, x + a0 - dx:x + a1 - dx] = pic[j, a0:a1]
        self.reweight(f'{side}_arm_0_upper_arm', s)
