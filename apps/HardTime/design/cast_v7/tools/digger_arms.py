"""Hard Time digger, round 6 (12-22, Stone 修): what is under his arms, and the hands' contact shadows.

The hand with the spoon travels 7-25 px over the jacket in idle, the elbow turns +-6 deg. Three faults came from hidden paint:
 1. the forearm carried a copy of the sleeve and cuff under the cuff (master_under), which stuck out when the elbow turned (black
    block on the jacket, doubled jagged cuff edge) -> `forearm_end`: skin, with its outline running on under the cuff;
 2. the jacket's paint under the hand was the hand's own contact shadow smeared inwards (edge_continue), so the shadow, half a
    button and cut pocket lines stayed behind when the hand moved -> `plate`: the armless delivery, matched to the jacket round it;
 3. the contact shadow on the jacket stayed where it was painted -> it is lifted off the jacket into a dark translucent piece on
    the hand's bone (layers_extra/shadow_*.png, slot added after the kit by add_shadows.py), faded out before the jacket's edge.
Piece and outline edges are smooth: no cloth grain, no stub of a placket / pocket line travels with a hand. So at rest the 6-14 px beside
the hands differ from the master by the cloth's grain (`rest_rim` in the report); they go into approved/full_b3.png."""
import numpy as np
from scipy import ndimage as ndi, sparse
from scipy.interpolate import splprep, splev
from scipy.sparse.linalg import spsolve
import fills as FL
from splitlib import poly, composite, W, H

yy, xx = np.mgrid[0:H, 0:W]
INK = np.array([10, 7, 7], np.float32)
SHADE = np.array([14, 10, 8], np.float32)
LUM = np.array([.299, .587, .114], np.float32)
lum = lambda a: a[..., :3].astype(np.float32) @ LUM
dist = ndi.distance_transform_edt


def curve(pts, n=400):
    p = np.array(pts, float); t, _ = splprep(p.T, s=0, k=3)
    return np.stack(splev(np.linspace(0, 1, n), t), 1)


def front_alpha(S, n):
    return np.max([S.L[m][..., 3] for m in S.ORDER[S.idx[n] + 1:]], 0)


def smooth_rgb(L, z, src, sig):
    w = ndi.gaussian_filter(src.astype(np.float32), sig) + 1e-5
    out = L.copy()
    for c in range(3):
        out[..., c][z] = np.clip(ndi.gaussian_filter(L[..., c].astype(np.float32) * src, sig) / w, 0, 255).round()[z]
    return out


def forearm_end(S, n, pts, inner, band=3.6):
    """Hidden end of a forearm under its cuff: skin inside the closed outline `pts` (+ `inner`, points inside the visible arm),
    a 3.6 px ink line inside the curve, anti-aliased. Writes only pixels the sleeve covers solidly at rest."""
    c = curve(pts); big = 4
    from PIL import Image, ImageDraw
    im = Image.new('L', (W * big, H * big), 0)
    ImageDraw.Draw(im).polygon([(x * big, y * big) for x, y in np.vstack([c, np.array(inner, float)])], fill=255)
    cov = np.asarray(im.resize((W, H), Image.BOX)).astype(np.float32) / 255
    z = (cov > 0) & S.covered(n) & (S.L[n][..., 3] == 0) & (front_alpha(S, n) >= 250)
    skin = (S.RGB[..., 0] - S.RGB[..., 1] > 34) & (S.lum > 72) & S.own(n)
    L = FL.nearest_fill(S.L[n], z, skin)
    L = smooth_rgb(L, z, z | skin, 2.0)
    dc = np.full((H, W), 99.0, np.float32); y0, x0 = int(c[:, 1].min()) - 8, int(c[:, 0].min()) - 8
    y1, x1 = int(c[:, 1].max()) + 8, int(c[:, 0].max()) + 8
    q = np.stack([xx[y0:y1, x0:x1] + .5, yy[y0:y1, x0:x1] + .5], -1)[:, :, None]
    dc[y0:y1, x0:x1] = np.sqrt(((q - c[None, None]) ** 2).sum(-1)).min(-1)
    k = np.clip(band + .5 - dc, 0, 1)[..., None]
    L = L.astype(np.float32); L[..., :3] = np.where(z[..., None], L[..., :3] * (1 - k) + INK * k, L[..., :3])
    L[..., 3] = np.where(z, cov * 255, L[..., 3])
    S.L[n] = L.round().astype(np.uint8); S.report.setdefault('forearm_end', {})[n] = int(z.sum())


def membrane(dom, bnd, val):
    """Harmonic fill of val (H, W, 3) over dom, fixed on bnd (a subset of dom); free where dom ends elsewhere."""
    out = np.zeros(val.shape, np.float32)
    lab, n = ndi.label(dom); keep = np.unique(lab[bnd & dom]); dom = dom & np.isin(lab, keep[keep > 0])
    ys, xs = np.nonzero(dom); N = len(ys); ix = np.full((H, W), -1); ix[ys, xs] = np.arange(N)
    b = bnd[ys, xs]; free = np.nonzero(~b)[0]; r, c = [], []; deg = np.zeros(N)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        j = ix[np.clip(ys[free] + dy, 0, H - 1), np.clip(xs[free] + dx, 0, W - 1)]; ok = j >= 0
        r.append(free[ok]); c.append(j[ok]); deg[free] += ok
    r, c = np.concatenate(r), np.concatenate(c); deg[b] = 1; deg[deg == 0] = 1
    A = sparse.csc_matrix((np.concatenate([deg, -np.ones(len(r))]), (np.concatenate([np.arange(N), r]), np.concatenate([np.arange(N), c]))), (N, N))
    for k in range(3):
        rhs = np.where(b, val[ys, xs, k], 0); out[ys, xs, k] = spsolve(A, rhs)
    return out


def low(a, m, sig):
    """log of the masked gaussian mean of a, per channel; also its weight."""
    w = ndi.gaussian_filter(m.astype(np.float32), sig)
    g = np.stack([ndi.gaussian_filter(a[..., c].astype(np.float32) * m, sig) for c in range(3)], -1) / (w[..., None] + 1e-6)
    return np.log(np.maximum(g, 2)), w


def level(g, lo, hi):
    """one gain for brightness, colour only +-0.08 off it (a line crossing the edge tinted a patch orange)"""
    m = g @ LUM; return np.clip(m, lo, hi)[..., None] + np.clip(g - m[..., None], -.08, .08)


def plain(a, m):
    """pixels of a flat cloth area: no ink line, no button (within 24 levels of their 11 px median)"""
    l = lum(a); return m & ~ndi.binary_dilation(m & (np.abs(l - ndi.median_filter(l, 11)) >= 24), iterations=2)


def build(S, used, D, hole):
    S.L['leg_l_upper'][(xx > 512) & (yy > 850) & (yy < 990) & (S.owner != S.idx['leg_l_upper'])] = 0   # black slab behind the near thigh
    # ------------------------------------------------------------------ 1. forearms
    for n in ('arm_r_lower', 'arm_l_lower'):       # whatever else is hidden there under the sleeve goes
        up = n.replace('lower', 'upper'); S.L[n][(S.owner == S.idx[up]) | (S.owner == S.idx['torso'])] = 0
    forearm_end(S, 'arm_r_lower', [(622, 594.8), (630, 598), (636, 600.3), (641, 601), (645, 597), (648, 587), (653, 575), (665, 567), (683, 566), (699, 575), (710, 592), (716, 610), (719, 628),
                                   (719, 643), (716, 657), (709, 669), (697, 682), (680, 688), (667, 688), (658, 687), (651, 684), (645, 680), (640, 673)],
                [(640, 650), (640, 620)], band=6 - 3 * np.clip((656 - xx) / 8, 0, 1) * (yy < 615))      # a thin line on top: 6 px there was a black notch in the arm (idle 84)
    forearm_end(S, 'arm_l_lower', [(281, 648), (273, 641), (264, 628), (261, 612), (268, 598), (288, 590), (306, 588), (320, 594), (326, 606), (330.5, 620), (336, 632)],
                [(320, 640), (300, 645)], band=8)      # 5 px wide of the arm with 8 px of ink: the dark inside of the cuff when the elbow turns
    # the forearm's own top line beside the crease (at rest it was the crease's dark that drew it: bare skin edge when the arm rises)
    sk = S.own('arm_r_lower') & S.core; ring = ~sk & (dist(~sk) <= 3.2) & (xx >= 604) & (xx <= 634) & (yy >= 580) & (yy <= 611) & (S.lum < 75)
    S.L['arm_r_lower'][ring, :3] = INK; S.L['arm_r_lower'][ring, 3] = (np.clip(3.4 - dist(~sk), 0, 1) * 255).round()[ring]; S.report['forearm_top_ink'] = int(ring.sum())
    # ------------------------------------------------------------------ 2. the jacket under the arms
    M = S.M[..., :3].astype(np.float32); T = S.L['torso']; own = S.own('torso')
    HANDS = {'shadow_r': ('hand_r_pinch', 'arm_r_lower'), 'shadow_l': ('hand_l_hip', 'arm_l_lower')}
    under = np.isin(S.owner, [S.idx[n] for v in HANDS.values() for n in v]) & S.SOLID
    d = D[..., :3].astype(np.float32).copy()
    # the top button sits 4 px higher in the delivery than on the master (its upper half shows above the spoon): moved
    fx = np.clip((26 - np.hypot(xx - 524, yy - 452)) / 10, 0, 1); fx = fx * fx * (3 - 2 * fx)
    for c in range(3):
        d[..., c] = ndi.map_coordinates(d[..., c], [yy - 4.0 * fx, xx + 1.7 * fx], order=1, mode='nearest')
    # the delivery's middle button (525, 531) would show on both sides of the spoon's neck, where the master has plain cloth: cloth
    # from 34 px further down the same placket instead
    fb = np.clip((21 - np.hypot((xx - 530) / 1.25, yy - 531)) / 6, 0, 1)[..., None]
    d = d * (1 - fb) + np.roll(d, -34, 0) * fb
    din = dist(D[..., 3] == 255)
    ok = hole & (din > 5) & ~((xx > 611) & (yy > 560) & (yy < 690)) & ~((xx < 416) & (yy > 680))       # cloth, without its own outline
    # 2a. delivery -> level of the jacket round the hole
    vis_out = own & ~hole
    lo, wo = low(M, plain(M, vis_out), 3.0); ld, wd = low(d, plain(d, ok), 3.0)
    b = ok & ndi.binary_dilation(vis_out, iterations=2) & (wo > .06) & (wd > .06)
    J = d * np.exp(level(membrane(ok, b, lo - ld), -.9, .4))
    jz = hole & ~ok & (own | under); J8 = np.dstack([np.clip(J, 0, 255), np.full((H, W), 255)]).round().astype(np.uint8)
    J = np.where(jz[..., None], smooth_rgb(FL.nearest_fill(J8, jz, ok), jz, jz | ok, 3.0)[..., :3].astype(np.float32), J)
    # 2b. contact shadow in the visible band, lifted off the jacket
    clean = (S.edge[0] <= 0) & (S.edge[1] <= 0)
    okj = ok | jz; band = own & okj; Mp, Jp = plain(M, band) & clean, plain(J, okj)
    lm, wm = low(M, Mp, 2.0); lj, _ = low(J, Jp & (ndi.gaussian_filter(Mp.astype(np.float32), 2.0) > .02), 2.0)
    a = np.clip(1 - np.exp((lm - lj) @ LUM), 0, .85) * (wm > .02)
    edge = dist(ndi.binary_fill_holes(S.A & ~np.isin(S.owner, [S.idx['arm_l_upper'], S.idx['arm_r_upper']]) & (S.has('torso') | under | S.has('pelvis')) & (xx > 408) & (xx < 627)))
    Tn = T[..., :3].astype(np.float32); extra = []
    q = J.copy(); q[~hole] = M[~hole]; jline = hole & ndi.binary_dilation(lum(q) < ndi.median_filter(lum(q), 15) - 26, iterations=3); S.jline = jline
    dh = dist(hole); inner = (xx > np.interp(yy, S_Y, S_LEFT) + 5) & (xx < 621)     # not the jacket's own side outline
    for name, parts in HANDS.items():
        part = np.isin(S.owner, [S.idx[n] for n in parts]); dp = dist(~part)
        fade = np.clip((edge - (10 if name == 'shadow_r' else 3)) / 8, 0, 1)
        z = own & hole & inner & (dp <= 14)
        s = np.clip((a - .03) / .97, 0, 1) * np.clip((14 - dp) / 5, 0, 1) * np.clip((dh - 1) / 5, 0, 1) * z * (okj | (dp < 3)) * ((yy > 466) | (name == 'shadow_l'))
        w = ndi.gaussian_filter(z.astype(np.float32), 1.2)
        s0 = ndi.gaussian_filter(s, 1.2) / (w + 1e-5) * z; s = s0 * fade
        r = ((s0 - s) / (1 - s))[..., None]; Jr = J * (1 - r) + SHADE * r      # shade that is not lifted (near the jacket's edge) stays on the plate
        t0 = np.clip((M - s[..., None] * SHADE) / np.maximum(1 - s[..., None], .1), 0, 255)
        # next to the outline (its soft edge, 3 px) and in the deepest shade the jacket is the plate; further out its own drawing
        mixw = (np.clip((.72 - s) / .22, 0, 1) * np.clip((dp - 2.5) / 2.5, 0, 1))[..., None]
        t = mixw * t0 + (1 - mixw) * Jr
        Tn = np.where(z[..., None], t, Tn)
        al = np.where(z, s, 0); al[al < .012] = 0
        E = np.dstack([np.broadcast_to(SHADE, (H, W, 3)), al * 255]).round().astype(np.uint8)
        src = E[..., 3] > 0
        u = part & (dist(~src) <= 4) & S.covered('torso') if src.any() else src
        _, (iy, ix) = dist(~src, return_indices=True); E[u, :3] = SHADE; E[u, 3] = E[iy[u], ix[u], 3]
        E[..., 3][u] = ndi.gaussian_filter(E[..., 3].astype(np.float32), 1.5).round()[u]
        extra.append(('torso', name, E)); S.report.setdefault('shadow_piece', {})[name] = [int(src.sum()), round(float(al.max()), 2)]
    # beside the jacket's own two edges there is no plate: the 4 px next to the arm take the jacket just outside them
    da = dist(~under); zs = own & hole & ~ok & (da <= 4) & (xx > np.interp(yy, S_Y, S_LEFT) + 4) & (xx < 622); so = own & (da > 4) & (da < 14) & (S.lum > 18)
    Tn[zs] = FL.nearest_fill(np.dstack([np.clip(Tn, 0, 255), np.full((H, W), 255)]).round().astype(np.uint8), zs, so)[..., :3][zs]
    # 2c. hidden jacket: the plate, level-matched to the lifted jacket at the arm's edge
    lt, wt = low(Tn, plain(Tn, own), 2.0); lj, wj = low(J, Jp, 2.0)
    zh = under & ok; b = zh & ndi.binary_dilation(own, iterations=2) & (wt > .05) & (wj > .05)
    al0 = S.covered('torso') & hole & (D[..., 3] < 128) & (xx > 600) & (yy < 560); T[al0 | S.crease] = 0      # old filler past the jacket's own outline
    fz = S.covered('torso') & (xx >= S.sb) & (xx <= 660) & (yy >= 498) & (yy <= 606); T[..., 3][fz] = (T[..., 3] * np.clip((522 - yy) / 22, 0, 1)).round()[fz]      # fades into the crease piece
    Jh = J * np.exp(level(membrane(zh, b, lt - lj), -1.2, .25))
    Tn = np.where(zh[..., None], Jh, Tn); al = T[..., 3].copy(); al[zh] = 255
    # 2d. the jacket's right side behind the forearm: one line from its visible outline above (x 626 at y 597) to the one below
    #     (x 626.5 at y 661); its left side behind the hip hand; above the forearm the crease's dark goes on under the sleeve
    lb, _ = ndi.label(al > 0, np.ones((3, 3))); al[(lb > 0) & (np.bincount(lb.ravel())[lb] < 12)] = 0      # single pixels left in the crease
    S.L['torso'] = np.dstack([np.clip(Tn.round(), 0, 255).astype(np.uint8), al]); extra.append(('neck', 'crease_r', side(S, under, ok)))
    used |= zh
    return extra


def outline(S, parts, core):
    """The outer edge of the hand's ink where it lies on the jacket, as one smooth anti-aliased line. Along the part's present border the
    drawing is sampled inwards: skin / metal, the ink in front of it (darkest within 4.5 px), the ink's half-way point to the cloth
    outside. Offsets are the median over 9 px of border with the same direction, so a jacket line that runs into the hand, a missing
    reading in deep shade or cloth grain does not move the edge. Sets the owner map (cloth outside goes back to the jacket) and
    returns the coverage of the edge pixels (-1 = not touched)."""
    from scipy.spatial import cKDTree
    P0 = np.isin(S.owner, [S.idx[n] for n in parts]); sd = ndi.gaussian_filter(np.where(P0, dist(P0) - .5, .5 - dist(~P0)), 1.2)
    gy, gx = np.gradient(sd); g = np.hypot(gx, gy) + 1e-6; gx, gy = gx / g, gy / g                   # inwards
    py, px = np.nonzero(np.abs(sd) < .71); ny, nx = gy[py, px], gx[py, px]; y0, x0 = py - sd[py, px] * ny, px - sd[py, px] * nx
    ts = np.arange(-3, 9.01, .25); at = lambda a, o: ndi.map_coordinates(a, [y0[:, None] + ny[:, None] * ts, x0[:, None] + nx[:, None] * ts], order=o)
    L_, C_ = at(S.lum.astype(np.float32), 1), at(core.astype(np.float32), 0) > .5
    out = np.clip((y0 - 1.6 * ny).round().astype(int), 0, H - 1), np.clip((x0 - 1.6 * nx).round().astype(int), 0, W - 1)
    face = S.owner[out] == S.idx['torso']; d = np.full(len(y0), np.nan)
    for k in np.nonzero(face)[0]:
        c = np.nonzero(C_[k] & (ts > .5))[0]
        c = [q for q in c if C_[k][q:q + 5].all()]                      # solid for a pixel, not a rust spot of the cloth
        if not c: continue
        lo = max(0, c[0] - 18); m = lo + int(np.argmin(L_[k][lo:c[0] + 1])); cloth = np.median(L_[k][ts <= 0])
        if L_[k][m] > 70 or cloth - L_[k][m] < 18: continue
        half = (L_[k][m] + cloth) / 2; q = m
        while q > 0 and L_[k][q] < half: q -= 1
        if 0 < q < m and ts[m] - ts[q] < 3.2: d[k] = ts[q] + .25 * (half - L_[k][q]) / min(-1e-3, L_[k][q + 1] - L_[k][q])
    ok = np.isfinite(d); tr = cKDTree(np.c_[y0, x0]); s1 = np.full(len(d), np.nan)
    for rad in (9, 16, 30, 60):
        for k in np.nonzero(face & ~np.isfinite(s1))[0]:
            q = np.array(tr.query_ball_point((y0[k], x0[k]), rad)); q = q[ok[q] & (ny[q] * ny[k] + nx[q] * nx[k] > .4)]
            if len(q) >= 6: s1[k] = np.median(d[q])
    s1 = np.where(np.isfinite(s1), s1, np.nanmedian(d)); s2 = s1.copy()
    nk = ndi.binary_dilation(S.nook, iterations=2)[np.clip(y0.round().astype(int), 0, H - 1), np.clip(x0.round().astype(int), 0, W - 1)]; s1[nk] = .8
    for k in np.nonzero(face)[0]:
        q = np.array(tr.query_ball_point((y0[k], x0[k]), 5)); q = q[face[q] & (ny[q] * ny[k] + nx[q] * nx[k] > .4)]; s2[k] = s1[q].mean()
    zy, zx = np.nonzero((sd > -2) & (sd < 9)); _, near = tr.query(np.c_[zy, zx]); keep = face[near]; zy, zx, near = zy[keep], zx[keep], near[keep]
    A = np.full((H, W), -1.0, np.float32); A[zy, zx] = np.clip(sd[zy, zx] - s2[near] + .5, 0, 1)
    A[~P0 & (S.owner != S.idx['torso'])] = -1
    S.owner[P0 & (A >= 0) & (A < .5)] = S.idx['torso']; S.owner[~P0 & (A >= .5) & (S.owner == S.idx['torso'])] = S.idx[parts[0]]
    S.report.setdefault('outline', {})[parts[0]] = dict(read=int(ok.sum()), of=int(face.sum()), offset=[round(float(v), 2) for v in np.percentile(s2[face], [5, 50, 95])])
    return A


def side(S, under, ok):
    """the jacket's two side outlines behind the arms; returns the crease piece"""
    L = S.L['torso']; xr = np.interp(yy, [560, 597, 630, 661], [626.5, 626.5, 626.6, 626.8])
    xl = np.interp(yy, S_Y, S_LEFT)
    sr = under & (xx > 611) & (yy >= 560) & (yy <= 668); sl = under & (xx < 416) & (yy >= 684) & (yy <= 775)
    hid = sr | sl; dr = np.where(sr, xr - (xx + .5), (xx + .5) - xl)      # > 0 inside the jacket
    src = (L[..., 3] == 255) & ~hid & ((under & ok) | (S.own('torso') & ((S.lum > 40) | ((xx < 430) & (xx > xl + 6)))))
    g, w = low(L, src, 2.0); rim = src & (dist(~hid) <= 3) & (w > .05)
    L = L.astype(np.float32); L[..., :3] = np.where(hid[..., None], membrane(hid | rim, rim, np.exp(g)), L[..., :3])      # even, from all sides
    k = np.clip(3.8 + .5 - dr, 0, 1)[..., None]
    L[..., :3] = np.where(hid[..., None], L[..., :3] * (1 - k) + INK * k, L[..., :3])
    L[..., 3] = np.where(hid, np.clip(dr + .5, 0, 1) * 255, L[..., 3])
    S.L['torso'] = np.clip(L.round(), 0, 255).astype(np.uint8)
    # crease: cloth in deep shade (pure ink read as a black block when the arm swings out, idle 72-92), darker towards the forearm;
    # behind the jacket's edge and 12-20 px under the sleeve, closing in a point behind the forearm. Its own piece on
    # the chest, idle only (add_shadows.py)
    xc = np.interp(yy, [455, 480, 520, 571, 604, 614, 626], [636, 640, 642, 650, 650, 640, 627])
    cz = (S.owner >= S.idx['torso']) & S.SOLID & (xx >= 612) & (yy >= 455) & (yy <= 626)
    ca = np.clip(xc - (xx + .5) + .5, 0, 1)
    C = np.zeros((H, W, 4), np.uint8); t = np.clip((yy - 500) / 95, 0, 1)[..., None]; C[..., :3] = (np.array([50, 39, 31]) * (1 - t) + np.array([20, 14, 12]) * t).round(); C[..., 3] = np.where(cz, ca * 255, 0).round(); C[C[..., 3] < 8] = 0
    S.report['jacket_side'] = [int(hid.sum()), int(cz.sum())]
    return C


S_Y = [684, 690, 700, 715, 735, 755, 775]
S_LEFT = [410.5, 410.5, 409, 406, 402, 398.5, 395.5]      # the jacket's left outline behind the hip hand


def unmix_edges(S, extra, reach=2.3):
    """Outline pixels at a cut hold ink mixed with what is behind them at rest; over other paint that reads as a stepped fringe. They
    become ink with alpha: the hands' from `outline`, the cuffs' from how far the pixel is from the skin behind it towards ink. Rest
    changes by the cloth's grain only, within 14 px of the hands and 6 px of the cuffs; those pixels go into S.M (report `rest_rim`), everything else still has to composite to the master."""
    Lx, Ox = dict(S.L), list(S.ORDER)
    for after, n, a in extra: Lx[n] = a; Ox.insert(Ox.index(after) + 1, n)
    m = S.lum.astype(np.float32); i = float(INK @ LUM); near = np.zeros((H, W), bool)
    for f, backs in (('arm_l_lower', ('torso',)), ('arm_l_upper', ('arm_l_lower',)), ('hand_l_hip', ('torso',)), ('arm_r_lower', ('torso',)),
                     ('arm_r_upper', ('arm_r_lower',)), ('hand_r_pinch', ('torso',))):
        K = composite(Lx, Ox[:Ox.index(f)]) if f.endswith('upper') else None; of = S.own(f); db = dist(~np.isin(S.owner, [S.idx[b] for b in backs])); near |= db <= 6 if f.endswith('upper') else False
        L = S.L[f]
        if f.endswith('upper'):
            z = of & (db <= 4.2) & (K[..., 3] >= 250); kl = K[..., :3].astype(np.float32)
            ks = lum(np.stack([ndi.median_filter(kl[..., c], 5) for c in range(3)], -1))
            a = np.where(ks > i + 14, np.clip((ks - m) / np.maximum(ks - i, 1), 0, 1), 1); a = np.clip((a - .2) / .55, 0, 1); z &= a < 1
            L[z, :3] = np.where(a[z][:, None] < .75, INK, np.minimum(S.M[z][:, :3], INK + 40)).round(); L[z, 3] = (a[z] * 255).round()
        else:
            E = S.edge[0 if '_r_' in f else 1]; mine = [S.idx[n] for n in (('hand_r_pinch', 'arm_r_lower') if '_r_' in f else ('hand_l_hip', 'arm_l_lower'))]
            _, (iy, ix) = dist(~np.isin(S.owner, mine), return_indices=True); who = S.owner[iy, ix] == S.idx[f]
            z = (E > 0) & (E < 1) & who & (of | (S.owner == S.idx['torso'])); L[z, :3] = np.where((dist(~S.nook) <= 2.5)[z][:, None], S.M[z][:, :3], INK).round(); L[z, 3] = (E[z] * 255).round()
            rim = of & (E == 1) & (db <= 2) & (m > 45) & (m < 130) & ~S.core; L[rim, :3] = np.minimum(L[rim, :3], INK + 45)      # still half cloth: ink
        S.report.setdefault('unmixed', {})[f] = int(z.sum()); Lx[f] = L
    comp = composite(Lx, Ox).astype(np.uint8); df = np.abs(comp.astype(int) - S.M.astype(int)).max(-1)
    parts = np.isin(S.owner, [S.idx[n] for n in ('hand_r_pinch', 'arm_r_lower', 'hand_l_hip', 'arm_l_lower')])
    near |= ndi.binary_dilation(S.crease, iterations=3) | (parts & (dist(S.owner != S.idx['torso']) <= 6)) | ((S.owner == S.idx['torso']) & (dist(~parts) <= 14)); d_ = df[near & (df > 0)]
    S.report['rest_rim'] = dict(px_over_8=int((d_ > 8).sum()), over_40=int((d_ > 40).sum()), median=float(np.median(d_)), max=int(d_.max()))
    S.rest_before = S.M.copy(); S.M[near] = comp[near]
