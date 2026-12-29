"""Knees over their real range of bend (2026-12-23). The thigh runs on under the shin; that hidden end was a straight strip,
so past ~11 deg it stood out beside the shin (a flap with a cut corner) and the shin's own top edge showed as a line.
The measure is the leg bent smoothly (its drawing turned gradually from the thigh's angle to the shin's over the knee):
  1. the shin is cut from the joint to the nearest outline point on each side; its top edge fades into the thigh, which holds the same drawing there (wide inside the leg, 3 px at its outline);
  2. hidden thigh that some bend of the range uncovers outside the smooth outline goes; what it uncovers inside stays (it fills the wedge);
  3. the new hidden edge is inked like the rest of the outline.
At rest nothing changes: the assembled leg is compared pixel for pixel (it stops if not). It always starts
from the split's own files (layers_split/, copied by build_*.sh after a split), so running it again gives the same.
  python3 -I tools/knees.py digger|bruiser"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

D = Path(__file__).resolve().parents[1]
# thigh, shin, joint, bend range in degrees (canvas, clockwise +): measured over every shipped clip at 60 fps, plus 3
KNEES = {'digger': [('leg_l_upper', 'leg_l_lower', 'kneeL', -20, 7), ('leg_r_upper', 'leg_r_lower', 'kneeR', -8, 20)],
         'bruiser': [('leg_back_upper', 'leg_back_lower', 'kneeB', -16, 10), ('leg_front_upper', 'leg_front_lower', 'kneeF', -19, 15)]}
ANKLE = {'kneeL': (390, 1395), 'kneeR': (602, 1395), 'kneeB': (185, 1358), 'kneeF': (682, 1350)}      # split_*.py
FADE, ZONE, DEEP = 18, 16, 50      # px: widest fade; half length of the stretch that bends; how far the thigh runs on


HIP = (440, 880)      # split_digger.py hipL
ANKLES = {'kneeL': (-9, 9), 'kneeR': (-9, 9)}      # shoe against trouser leg, same measure


def turn(img, k, deg, order=1):
    """img turned by deg (clockwise in the canvas) about k"""
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); m = np.array([[c, -s], [s, c]])      # (y, x) output -> input
    p = np.array([k[1], k[0]], float)
    return ndi.affine_transform(img, m, offset=p - m @ p, order=order, mode='constant')


def over(*ls):
    o = np.zeros(ls[0].shape, float)
    for L in ls:
        a = L[..., 3:] / 255.; A = a + o[..., 3:] / 255. * (1 - a)
        o[..., :3] = np.where(A > 0, (L[..., :3] * a + o[..., :3] * (o[..., 3:] / 255.) * (1 - a)) / np.maximum(A, 1e-6), 0); o[..., 3:] = A * 255
    return o


def trim(U, L, body, k, axis, lo, hi):
    """U runs on under L: what a bend uncovers outside the smoothly bent outline goes, the new hidden edge is inked (U in place)"""
    H, W = body.shape; yy, xx = np.mgrid[0:H, 0:W].astype(float); dx, dy = xx - k[0], yy - k[1]; near = np.hypot(dx, dy) < 150
    hid = near & (L[..., 3] > 254.5) & (U[..., 3] > 0); bad = np.zeros((H, W), bool); mask = body.astype(float)
    for b in np.arange(lo, hi + .1, 1.):
        c, s_ = np.cos(np.radians(b / 2)), np.sin(np.radians(b / 2)); ax = (axis[0] * c - axis[1] * s_, axis[0] * s_ + axis[1] * c)
        w = np.clip((dx * ax[0] + dy * ax[1]) / (2 * ZONE) + .5, 0, 1); t = np.radians(b) * w * w * (3 - 2 * w); c, s_ = np.cos(t), np.sin(t)
        smooth = ndi.map_coordinates(mask, [k[1] - dx * s_ + dy * c, k[0] + dx * c + dy * s_], order=1)
        bad |= hid & (turn(L[..., 3], k, b) < 200) & (smooth < .5)
    U[ndi.binary_dilation(bad, iterations=1) & hid] = 0
    m = U[..., 3] > 127; m = np.where(hid, ndi.gaussian_filter(m.astype(float), 1.2) > .5, m); m &= (U[..., 3] > 0); e = ndi.distance_transform_edt(m) - .5
    ink = np.clip(3.4 - e, 0, 1) * hid; U[..., :3] = U[..., :3] * (1 - ink[..., None]) + np.array([14., 9, 8]) * ink[..., None]
    U[..., 3] = np.where(hid, np.where(m, np.minimum(255, np.clip(e + .5, 0, 1) * 255), 0), U[..., 3])
    return bad


def soften(B, F, fmax):
    """front F's edge fades into back B, which takes the same drawing there (B, F in place)"""
    rest = over(B, F); inside = ndi.distance_transform_edt(rest[..., 3] >= 128)
    seen = (B[..., 3] > 250) & (F[..., 3] < 8); lab, n = ndi.label(seen); seen = lab == 1 + np.argmax(ndi.sum(seen, lab, range(1, n + 1)))
    d = ndi.distance_transform_edt(~seen); f = np.clip(inside * .7, 2, fmax); a = np.clip((d - .5) / f, 0, 1); a = a * a * (3 - 2 * a)
    z = (d < f + 2) & (d > 0) & (F[..., 3] > 0) & (rest[..., 3] > 254.5); B[z] = rest[z]; F[z] = rest[z]; F[z, 3] = 255 * a[z]; F[z & (a <= 0)] = 0


def knee(U, L, k, axis, lo, hi, free=True, rim_=(.7, 3)):
    """axis: unit vector (x, y) down the leg at rest"""
    U, L = U.astype(float), L.astype(float); H, W = U.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(float)
    dx, dy = xx - k[0], yy - k[1]; near = (np.hypot(dx, dy) < 150) & free; rest = over(U, L); body = (rest[..., 3] >= 128) & free
    inside = ndi.distance_transform_edt(body)
    # 1. the cut: from the joint straight to the nearest point of the outline on each side. Only there does the outline run
    #    square to the radius, so that a turn slides it along itself instead of opening a step
    across = dx * axis[1] - dy * axis[0]; along = dx * axis[0] + dy * axis[1]; r = np.hypot(dx, dy); d = np.zeros((H, W)); pts = []
    edge = body & ~ndi.binary_erosion(body) & (np.abs(along) < 60)
    for side in (1, -1):
        e = edge & (across * side > 8) & (np.abs(along) < np.abs(across) * 1.2); iy, ix = np.nonzero(e); q = np.argmin(r[iy, ix] + np.abs(along[iy, ix]) * .02)
        v = np.array([ix[q] - k[0], iy[q] - k[1]], float); v /= np.hypot(*v); pts.append((int(ix[q]), int(iy[q]))); z = across * side >= 0; d[z] = (side * (v[1] * -dx + v[0] * dy))[z]
    # the thigh holds the drawing itself down to DEEP px, the shin fades in over it; at the outline each pixel has one owner
    f = np.clip(inside * rim_[0], rim_[1], FADE); a = np.clip((d - .5) / f, 0, 1); a = a * a * (3 - 2 * a); leg = near & (rest[..., 3] > 0); full = rest[..., 3] > 254.5
    U[leg & (d < DEEP) & full] = rest[leg & (d < DEEP) & full]; z = leg & full & (d >= f); L[z] = rest[z]
    z = leg & full & (d < f); L[z] = rest[z]; L[z, 3] = 255 * a[z]; L[z & (a <= 0)] = 0; U[leg & (d >= DEEP)] = 0
    rim = leg & ~full; up = rim & (d < f / 2); U[up] = rest[up]; L[up] = 0; dn = rim & ~up; L[dn] = rest[dn]; U[dn] = 0
    bad = trim(U, L, body, k, axis, lo, hi)
    new = over(U, L); vis = np.abs(new * (new[..., 3:] > 0) - rest * (rest[..., 3:] > 0)).max(-1)
    return U, L, dict(at=pts, cut=int(bad.sum()), rest_changed=int((vis > 2).sum()), worst=round(float(vis.max()), 2))


if __name__ == '__main__':
    who = sys.argv[1]; src = D / who / 'layers_split'; J = json.load(open(D / who / 'joints.json'))
    X = {}
    def layer(n): return X.setdefault(n, np.array(Image.open(src / f'{n}.png').convert('RGBA')).astype(float))
    stack = {'digger': ['leg_l_upper', 'leg_l_lower', 'foot_l', 'pelvis', 'leg_r_upper', 'leg_r_lower', 'foot_r'],
             'bruiser': ['leg_back_upper', 'leg_back_lower', 'leg_front_upper', 'leg_front_lower', 'pelvis']}[who]
    before = over(*[layer(n) for n in stack])
    for th, sh, j, lo, hi in KNEES[who]:
        k = (J[j]['x'], J[j]['y']); q = J.get(j.replace('knee', 'ankle')) or dict(x=ANKLE[j][0], y=ANKLE[j][1]); v = np.array([q['x'] - k[0], q['y'] - k[1]], float)
        X[th], X[sh], rep = knee(layer(th), layer(sh), k, v / np.hypot(*v), lo, hi); print(who, th, rep); assert not rep['rest_changed'], 'the leg at rest changed'
        if who == 'digger':      # trouser leg behind the shoe
            ft = 'foot' + th[3:5]; f_ = layer(ft)[..., 3] > 0; stray = f_ & ~ndi.binary_dilation(ndi.binary_opening(f_, np.ones((3, 3)), iterations=2), iterations=2)
            stray &= ndi.distance_transform_edt(~((X[sh][..., 3] > 250) & ~f_)) < 2.5; X[sh][stray] = over(X[sh], X[ft])[stray]; X[ft][stray] = 0      # the hem's own soft rim, given to the shoe by the split
            full = over(X[sh], layer(ft)); body = full[..., 3] >= 128
            z = (X[sh][..., 3] > 0) & (X[ft][..., 3] > 0) & (X[ft][..., 3] < 255) & (ndi.distance_transform_edt(body) < 3); X[ft][z] = full[z]; X[sh][z] = 0      # its soft rim is the shoe's
            b = trim(X[sh], layer(ft), body, (q['x'], q['y']), v / np.hypot(*v), *ANKLES[j]); print(who, sh, 'behind the shoe:', int(b.sum()))
    if who == 'digger':          # hip seams: jacket-side trousers over the far thigh, near thigh over them
        X['leg_l_upper'], X['pelvis'], rep = knee(layer('leg_l_upper'), layer('pelvis'), HIP, (.2, -.98), -14, 6, layer('leg_r_upper')[..., 3] < 1, (1.5, 6)); print(who, 'far thigh under the hips', rep)
        g = X['leg_l_upper']; lab, n = ndi.label(g[..., 3] > 0); g[(lab != 1 + np.argmax(ndi.sum(lab > 0, lab, range(1, n + 1)))) & (X['pelvis'][..., 3] > 254)] = 0; g[:900, 506:] = 0      # nothing past the crotch
        soften(layer('pelvis'), layer('leg_r_upper'), 14)
    after = over(*[layer(n) for n in stack]); vis = np.abs(after * (after[..., 3:] > 0) - before * (before[..., 3:] > 0)).max(-1); print(who, 'legs at rest: changed', int((vis > 2).sum()), 'worst', round(float(vis.max()), 2)); assert vis.max() <= 2
    for n, a in X.items():
        a = np.clip(a.round(), 0, 255).astype(np.uint8); a[a[..., 3] == 0] = 0; Image.fromarray(a).save(D / who / 'layers' / f'{n}.png')
