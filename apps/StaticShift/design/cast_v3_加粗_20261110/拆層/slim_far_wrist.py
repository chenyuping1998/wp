"""slim_far_wrist.py <dj|host> [--preview]
→ <who>/layers/arm_l_lower_open.png (new), hand_l_point.png and hand_l_open.png (rewritten from the split's copies)

Static Shift 2026-11-20, Stone「手平舉的手好像有點怪怪的 主遊戲跟免費遊戲都是」.
Two things made the pointing hand look wrong besides the timing (that one is the kit's `pointWithin`):
1. The pointing drawing's index finger sits 20° (DJ) / 9° (host) below the forearm line: a drooping wrist.
   POINT_TURN turns the drawing about the wrist joint, baked into the layer (the gaze's handTilt stays 0).
2. The far forearm ends in a wrist drawn bent into the hand on the hip: as wide as the forearm, with the wrist-fold
   ink. The pointing and open hands are narrower, so on a pointing arm the forearm's end stood out as a step above
   the hand (hand 0.67× the forearm width at the wrist, check_limb_pose.py).

So: a second far forearm, shown only with those two hands (stand34 `arm_l_lower_open`, presets34 swapFarHand); the
rest forearm and the hand on the hip are untouched, the idle is pixel-identical.
- Forearm: a liquify warp in forearm-local coordinates (u along elbow→wrist from the wrist joint, v across). Each
  side's outline band (ink + a little skin, BAND px) shifts inward rigidly, so the ink keeps its weight; the core
  stretches. The shift ramps in with a smoothstep from U0 to the wrist, so the new outline leaves the drawn one
  tangentially. Past UC (the drawn wrist fold and end cap) the forearm is rebuilt straight, skin mirrored from just
  before UC, out to UEND under the hand.
- Wrist: the forearm and each hand are composited and, over JA…JB, one new silhouette is drawn: a Hermite curve per
  side from the slim forearm's edge (matching its slope) to the hand's edge (matching its slope), with an ink band
  whose width goes from the forearm's ink to the hand's. Inside the curve the composite is kept (the hand's straight
  cut feathered into the forearm, the old outline ink that is now inside removed); outside it nothing. That patch
  goes into the hand layer, and the forearm is trimmed to stay inside every hand's curve, so whatever is on top the
  wrist reads as one drawn outline.
The split's hands are kept in <who>/_wrist_src: a rerun starts from them, a newer split refreshes them.
Run after split_<who>.py (and hands_host.py for the host); then rig.sh.
"""
import json, sys, hashlib, os
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage

WHO = sys.argv[1]
PREVIEW = '--preview' in sys.argv
BAND = 9.0       # px of outline (ink + edge skin) moved rigidly by the taper
MARGIN = 1.0     # px the tapered forearm edge sits inside the hand's edge just past the wrist
FEATHER = 6.0    # px over which the hand's straight wrist cut fades into the forearm
CFG = {
    # POINT_TURN: degrees the pointing drawing turns about the wrist (+ = counter-clockwise on screen = Spine sense)
    # U0: the taper starts here (px from the wrist toward the elbow); TARGET_U: hand width measured over this u range
    # UC / UEND: the forearm is rebuilt straight past UC, out to UEND under the hand
    # JA / JB: the redrawn wrist outline runs from JA (on the forearm) to JB (on the hand)
    'dj': dict(POINT_TURN=-15, U0=-62, TARGET_U=(2, 9), UC=-16, UEND=14, JA=-22, JB=10),
    'host': dict(POINT_TURN=-5, U0=-58, TARGET_U=(2, 9), UC=-16, UEND=16, JA=-22, JB=14),  # the hand's own top ink starts at u≈13
}[WHO]

params = json.load(open(f'spine/{WHO}.motion.params.json'))
if params['gaze'].get('handTilt', 0):
    sys.exit(f'{WHO}: gaze.handTilt must be 0 — the turn is baked into hand_l_point by this script (POINT_TURN)')
J = json.load(open(f'spine/{WHO}.joints.layout.json'))
E = np.array([J['elbowL']['x'], J['elbowL']['y']], float)
W = np.array([J['wristL']['x'], J['wristL']['y']], float)
fu = (W - E) / np.hypot(*(W - E))
nv = np.array([-fu[1], fu[0]])

SRC_DIR = f'{WHO}/_wrist_src'
DONE = f'{SRC_DIR}/written.json'
sha = lambda p: hashlib.sha1(open(p, 'rb').read()).hexdigest()
os.makedirs(SRC_DIR, exist_ok=True)


def pristine(name):
    """a hand as the split drew it: this script's own earlier output is swapped for the copy it kept"""
    cur = f'{WHO}/layers/{name}.png'
    keep = f'{SRC_DIR}/{name}.png'
    done = json.load(open(DONE)) if os.path.exists(DONE) else {}
    if os.path.exists(keep) and done.get(name) == sha(cur):
        return keep
    Image.open(cur).save(keep)  # first run, or the split wrote a new hand: that one is the pristine copy
    return keep


fore = np.array(Image.open(f'{WHO}/layers/arm_l_lower.png').convert('RGBA'))
H, Wd = fore.shape[:2]
hands = {
    'hand_l_point': np.array(Image.open(pristine('hand_l_point')).convert('RGBA').rotate(CFG['POINT_TURN'], resample=Image.BICUBIC, center=tuple(W))),
    'hand_l_open': np.array(Image.open(pristine('hand_l_open')).convert('RGBA')),
}

yy, xx = np.mgrid[0:H, 0:Wd].astype(np.float64)
U = (xx + 0.5 - W[0]) * fu[0] + (yy + 0.5 - W[1]) * fu[1]
V = (xx + 0.5 - W[0]) * nv[0] + (yy + 0.5 - W[1]) * nv[1]


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def edges(alpha, u0, u1):
    """per 1-px u bin: (min v, max v) of the opaque pixels"""
    m = alpha >= 128
    out = {}
    for u in range(int(u0), int(u1) + 1):
        s = m & (U >= u) & (U < u + 1)
        if s.sum() >= 2:
            out[u] = (V[s].min(), V[s].max())
    return out


def remap(img, Xs, Ys):
    pm = img.astype(np.float32) / 255
    pm[..., :3] *= pm[..., 3:4]
    w = cv2.remap(pm, Xs.astype(np.float32), Ys.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    a = w[..., 3:4]
    rgb = np.where(a > 1e-4, w[..., :3] / np.maximum(a, 1e-4), 0)
    return np.concatenate([rgb, a], -1)  # float, straight alpha


# ------------------------------------------------------------------ 1. the slim forearm (taper warp)
UC, UEND, U0 = CFG['UC'], CFG['UEND'], CFG['U0']
fe = edges(fore[..., 3], U0 - 10, 40)
tu = range(CFG['TARGET_U'][0], CFG['TARGET_U'][1] + 1)
hand_e = [edges(h[..., 3], tu.start, tu.stop - 1) for h in hands.values()]
T_plus = min(np.median([e[u][1] for u in tu if u in e]) for e in hand_e) - MARGIN
T_minus = max(np.median([e[u][0] for u in tu if u in e]) for e in hand_e) + MARGIN
fit_u = [u for u in fe if U0 <= u <= -16]
pp = np.polyfit(fit_u, [fe[u][1] for u in fit_u], 1)
pm = np.polyfit(fit_u, [fe[u][0] for u in fit_u], 1)
D_plus = max(0.0, np.polyval(pp, 0) - T_plus)
D_minus = max(0.0, T_minus - np.polyval(pm, 0))
print(f'{WHO}: point turned {CFG["POINT_TURN"]}°; forearm edges at the wrist {np.polyval(pm, 0):.1f} … {np.polyval(pp, 0):.1f}, '
      f'hands {T_minus - MARGIN:.1f} … {T_plus + MARGIN:.1f}: taper +side {D_plus:.1f} px, −side {D_minus:.1f} px')

ramp = smooth((U - U0) / (0 - U0))
us = np.array(sorted(fe))
k = 5
ep_s = np.array([np.median([fe[u][1] for u in us[max(0, i - k):i + k + 1]]) for i in range(len(us))])
em_s = np.array([np.median([fe[u][0] for u in us[max(0, i - k):i + k + 1]]) for i in range(len(us))])
Usrc = np.where(U <= UC, U, UC - (U - UC))  # past UC: skin mirrored back from before it
Eo_p = np.where(U <= UC, np.interp(U, us, ep_s), np.polyval(pp, U)) - D_plus * ramp    # output edge magnitudes
Eo_m = np.where(U <= UC, -np.interp(U, us, em_s), -np.polyval(pm, U)) - D_minus * ramp
Es_p = np.interp(Usrc, us, ep_s)                                                         # source edge magnitudes
Es_m = -np.interp(Usrc, us, em_s)


def src_mag(a, Eo, Es):
    """output |v| → source |v| on one side: the outline band moves rigidly, the core stretches"""
    Eo = np.maximum(Eo, BAND + 1)
    core = a < Eo - BAND
    return np.where(core, a * (Es - BAND) / np.maximum(Eo - BAND, 1e-3), a + (Es - Eo))


Vs = np.where(V >= 0, src_mag(V, Eo_p, Es_p), -src_mag(-V, Eo_m, Es_m))
Uu = np.where(U < U0, U, Usrc)
Vs = np.where(U < U0, V, Vs)
slim = remap(fore, W[0] - 0.5 + Uu * fu[0] + Vs * nv[0], W[1] - 0.5 + Uu * fu[1] + Vs * nv[1])
slim[..., 3] *= np.clip((UEND - U) / 1.5, 0, 1)
# the slim forearm's outer edge per side, as the warp drew it (for the wrist curve's start)
fo_edge = {+1: np.maximum(Eo_p, 0), -1: np.maximum(Eo_m, 0)}

# ------------------------------------------------------------------ 2. one drawn outline across the wrist
JA, JB = CFG['JA'], CFG['JB']
ink_px = (fore[..., 3] > 200) & ((fore[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)) < 70)
INK_RGB = np.median(fore[ink_px][:, :3], 0) / 255
ue = np.arange(JA - 4, JB + 6)


def ink_width(alpha, rgb, side, u):
    """ink thickness at the outer edge on one side, at u (dark run length inward from the edge)"""
    sel = (U >= u - 1.5) & (U < u + 1.5) & (alpha >= 0.5) & ((np.where(V >= 0, 1, -1) == side))
    if sel.sum() < 3:
        return 3.0
    vv = np.abs(V[sel]); lum = rgb[sel] @ np.array([0.299, 0.587, 0.114])
    edge = vv.max()
    dark = vv[(lum < 0.3)]
    return float(np.clip(edge - dark.min() + 1, 2.0, 6.0)) if len(dark) and edge - dark.min() < 8 else 3.0


def hermite(u, u0, y0, m0, u1, y1, m1):
    t = (u - u0) / (u1 - u0)
    h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t
    h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
    return h00 * y0 + h10 * (u1 - u0) * m0 + h01 * y1 + h11 * (u1 - u0) * m1


def side_edge(alpha, side, u):
    sel = (U >= u) & (U < u + 1) & (alpha >= 0.5) & ((np.where(V >= 0, 1, -1) == side))
    return float(np.abs(V[sel]).max()) if sel.any() else np.nan


curves = {}
patches = {}
for name, hand in hands.items():
    h = hand.astype(np.float32) / 255
    # composite: hand (its straight cut feathered into the forearm) over the slim forearm
    backed = slim[..., 3] >= 0.98
    seeds = (h[..., 3] < 0.5) & backed
    dist = ndimage.distance_transform_edt(~seeds)
    lum = h[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    fz = (h[..., 3] >= 0.5) & backed & (dist < FEATHER) & (lum > 0.47)
    ha = np.where(fz, h[..., 3] * smooth(dist / FEATHER), h[..., 3])
    comp_a = ha + slim[..., 3] * (1 - ha)
    comp_rgb = (h[..., :3] * ha[..., None] + slim[..., :3] * slim[..., 3:4] * (1 - ha[..., None])) / np.maximum(comp_a[..., None], 1e-4)
    C = np.zeros_like(U); INKW = np.zeros_like(U)
    curves[name] = {}
    for side in (+1, -1):
        # start: the slim forearm's edge and slope at JA; end: the hand's edge and slope at JB
        fa0 = side_edge(slim[..., 3], side, JA); fa1 = side_edge(slim[..., 3], side, JA - 4)
        hb0 = side_edge(h[..., 3], side, JB); hb1 = side_edge(h[..., 3], side, JB + 4)
        if np.isnan(fa0) or np.isnan(hb0):
            sys.exit(f'{WHO} {name}: no edge at the wrist curve ends (side {side})')
        m0 = (fa0 - fa1) / 4; m1 = (hb1 - hb0) / 4
        wa = ink_width(slim[..., 3], slim[..., :3], side, JA); wb = ink_width(h[..., 3], h[..., :3], side, JB)
        uu = np.clip(U, JA, JB)
        cs = hermite(uu, JA, fa0, m0, JB, hb0, m1)
        iw = wa + (wb - wa) * smooth((uu - JA) / (JB - JA))
        sel = (np.where(V >= 0, 1, -1) == side)
        C = np.where(sel, cs, C); INKW = np.where(sel, iw, INKW)
        curves[name][side] = (fa0, m0, hb0, m1, wa, wb)
    zone = (U >= JA) & (U <= JB) & (np.abs(V) < 90)
    d = C - np.abs(V)                          # + inside the new outline
    sil = np.clip(d + 0.5, 0, 1)               # anti-aliased silhouette
    inkk = np.clip(INKW - d + 0.5, 0, 1)       # 1 in the ink band
    # old outline ink now inside the curve (the forearm's shifted band where the curve swings out past it, the hand's
    # cut-corner hooks) and bare spots: repaint as skin. The skin comes from a normalized blur of the clean skin
    # around (never from ink, so no dark smear); the forearm's hair away from the old edges stays.
    lum_c = comp_rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    skin_med = np.median(lum_c[zone & (comp_a > 0.9) & (d > INKW + 3)])
    fo_side = np.where(V >= 0, fo_edge[+1], fo_edge[-1])
    hand_in = ndimage.distance_transform_edt(h[..., 3] >= 0.5)
    near_old = ((ha < 0.5) & (np.abs(V) > fo_side - 8)) | ((ha >= 0.5) & (hand_in < 6))
    stale = zone & (d > INKW + 1.0) & (comp_a > 0.5) & (lum_c < 0.85 * skin_med) & near_old
    stale = ndimage.binary_dilation(stale, iterations=1) & zone & (d > INKW)
    bare = zone & (d > INKW) & (comp_a < 0.98)
    redo = stale | bare | (zone & (inkk > 0.05) & (inkk < 1))  # also the skin side of the new band's soft edge
    clean = (comp_a > 0.9) & ~stale & (lum_c > 0.85 * skin_med) & (np.abs(U) < 120)
    num = np.stack([ndimage.gaussian_filter(comp_rgb[..., c] * clean, 3.0) for c in range(3)], -1)
    den = ndimage.gaussian_filter(clean.astype(np.float32), 3.0)[..., None]
    skin = num / np.maximum(den, 1e-4)
    fill = np.where(redo[..., None], skin, comp_rgb)
    rgb = fill * (1 - inkk[..., None]) + INK_RGB[None, None, :] * inkk[..., None]
    # the hand layer over the wrist zone: the patch, faded in over 2 px at JA (the forearm under it is the same
    # picture there) and handing over to the hand's own pixels over 2 px at JB
    e0 = smooth((U - JA) / 2.0)
    e1 = smooth((JB - U) / 2.0)
    a1 = e1 * sil + (1 - e1) * ha
    rgb1 = e1[..., None] * rgb + (1 - e1[..., None]) * h[..., :3]
    new_a = np.where(zone, e0 * a1, ha)
    new_rgb = np.where(zone[..., None], rgb1, h[..., :3])
    out = np.concatenate([np.clip(new_rgb, 0, 1), np.clip(new_a, 0, 1)[..., None]], -1)
    out8 = (out * 255 + 0.5).astype(np.uint8)
    out8[out8[..., 3] < 8] = 0
    patches[name] = (out8, C, zone)
    print(f'  {name}: wrist outline ' + ', '.join(f'{"+" if s > 0 else "−"}side {curves[name][s][0]:.0f}→{curves[name][s][2]:.0f} px, ink {curves[name][s][4]:.1f}→{curves[name][s][5]:.1f}' for s in (+1, -1))
          + f'; feathered {int(fz.sum())} px, repainted {int(stale.sum())} px of stale ink, filled {int(bare.sum())} px')

# the slim forearm stays inside every hand's wrist curve, and past the wrist inside every hand
inside_all = np.ones_like(U, bool)
for name, (out8, C, zone) in patches.items():
    # inside the patch the forearm stops at the middle of the new ink band, so none of its skin shows outside the
    # line (a 1-px light rim, 11-20 review); at the JA end, where the patch fades in, it keeps its own edge
    lim = np.where(U < JA + 2, C + 0.5, C - 1.5)
    inside_all &= np.where(zone, np.abs(V) <= lim, True)
    inside_all &= np.where(U > JB, out8[..., 3] >= 128, True)
slim[..., 3] *= inside_all
slim8 = (np.concatenate([np.clip(slim[..., :3], 0, 1), slim[..., 3:4]], -1) * 255 + 0.5).astype(np.uint8)
slim8[slim8[..., 3] < 8] = 0
Image.fromarray(slim8).save(f'{WHO}/layers/arm_l_lower_open.png')
written = {}
for name, (out8, _, _) in patches.items():
    p = f'{WHO}/layers/{name}.png'
    Image.fromarray(out8).save(p)
    written[name] = sha(p)
json.dump(written, open(DONE, 'w'))
for name, (out8, _, _) in patches.items():
    bare = (slim8[..., 3] >= 128) & (out8[..., 3] < 128) & (U > 0)
    print(f'  slim forearm past the wrist outside {name}: {int(bare.sum())} px')
print(f'  wrote {WHO}/layers/arm_l_lower_open.png, hand_l_point.png, hand_l_open.png')

if PREVIEW:
    cx, cy = W
    R = 60
    tiles = []
    for name in hands:
        for bg in ((0x56, 0x54, 0x8c, 255), (0xe5, 0xe2, 0xd6, 255)):
            for layers in ([fore, hands[name]], [slim8, patches[name][0]]):
                t = Image.new('RGBA', (Wd, H), bg)
                for l in layers:
                    t.alpha_composite(Image.fromarray(l))
                tiles.append(t.crop((int(cx - R), int(cy - R), int(cx + R), int(cy + R))).resize((R * 6, R * 6), Image.NEAREST))
    s = Image.new('RGB', (R * 6 * 4, R * 6 * 2))
    for i, t in enumerate(tiles):
        s.paste(t.convert('RGB'), ((i % 4) * R * 6, (i // 4) * R * 6))
    s.save(f'{WHO}/_slim_wrist_preview.jpg', quality=92)
    print(f'  preview {WHO}/_slim_wrist_preview.jpg (per background: before, after)')
