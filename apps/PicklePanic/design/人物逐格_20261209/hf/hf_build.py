"""Assemble a held-cel frame from a "hands and face" drawing (make_hf.py): the rig's rest legs, trunk and apron stay
pixel for pixel (preflight A27); only what the new drawing has outside the rig body (arms, head) and where it lays a
hand / chin / shoulder over the body comes from the drawing.

    /Applications/anaconda3/bin/python3 hf_build.py <delivery dir> <who>-<sheet>-<name>[-<letter>] ...
      -> ../frames_hf/<who>-<sheet>/<name>.png  (frames canvas, 1 px per rig unit)  + report line
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
UP = os.path.dirname(HERE)
sys.path.insert(0, UP)
from compose_held import tone  # noqa: E402
from held_puppet import GROUPS, ell, fit, group, move, over, premul_blur  # noqa: E402
from rig_layers import render  # noqa: E402

FR = os.path.join(UP, 'frames')
OUT = os.path.join(UP, 'frames_hf')


def key_magenta(rgb):
    """RGB on #ff00ff -> RGBA: alpha from the distance to magenta, magenta spill taken out of the edge pixels"""
    f = rgb.astype(np.float32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    # magenta-ness: high R and B, low G
    m = np.clip((np.minimum(r, b) - g) / 255.0, 0, 1)
    a = np.clip((0.82 - m) / 0.5, 0, 1)
    a[m > 0.82] = 0
    # despill: neither character has any magenta or purple in it (rest pictures: 0 px with R and B both above G),
    # so whatever R and B share above G is background, at full strength: ink gaps that half-show the magenta
    # (mustache tips) go dark, edge fringes go to the ink they sit on
    spill = np.clip(np.minimum(r, b) - g, 0, None)
    out = f.copy()
    out[..., 0] -= spill
    out[..., 2] -= spill
    return np.concatenate([out.clip(0, 255), a[..., None] * 255], -1).round().astype(np.uint8)


def to_frames(rgba, X, size):
    """input canvas -> frames canvas (inverse of make_hf.place)"""
    s = X['s']
    M = np.array([[1 / s, 0, X['ox'] - X['cx'] / s], [0, 1 / s, X['sole'] - X['feet'] / s]], np.float32)
    return cv2.warpAffine(rgba, M, size, flags=cv2.INTER_AREA, borderValue=(0, 0, 0, 0))


def build(src, who, R, rest_img, G, X):  # noqa: C901
    raw = np.asarray(Image.open(src).convert('RGB'))
    D = to_frames(key_magenta(raw), X, (R['W'], R['H']))
    D = np.asarray(tone(Image.fromarray(D), rest_img))
    legs, trunk, arms, head = G['legs'], G['trunk'], G['arms'], G['head']
    ta = trunk[..., 3] > 128
    vis = ta & ~(arms[..., 3] > 40) & ~(head[..., 3] > 40)
    vis = cv2.erode(vis.astype(np.uint8), ell(10)) > 0
    ys = np.where(ta.any(1))[0]
    waist = (float(R['ox']), float(ys.max() - 170))
    th, dx, dy = fit(D, trunk, vis, waist, slack=24, angs=range(-2, 3))
    Dp = move(D, th, dx, dy, waist)
    body = over(legs, trunk)
    ba = (body[..., 3] > 128).astype(np.uint8)
    da = (Dp[..., 3] > 128).astype(np.uint8)
    # apron top (the waist line): rows below it hold nothing new except an arm that comes down from above
    apron_top = int(np.percentile(np.where(ta.any(1))[0], 75)) - 60
    out_ = da & (1 - cv2.dilate(ba, ell(3)))
    out_ = cv2.morphologyEx(out_, cv2.MORPH_OPEN, ell(6))
    n, lab, st, _ = cv2.connectedComponentsWithStats(out_)
    keep = np.zeros_like(out_)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= 2500 and st[i, cv2.CC_STAT_TOP] < apron_top:
            keep[lab == i] = 1
    # over the body: where the drawing differs a lot from the rig body, touching what was kept
    diff = np.abs(premul_blur(Dp, 1.5)[..., :3] - premul_blur(body, 1.5)[..., :3]).sum(-1)
    front = ((diff > 0.45) & (da > 0) & (ba > 0)).astype(np.uint8)
    front = cv2.morphologyEx(front, cv2.MORPH_OPEN, ell(5))
    n, lab, st, _ = cv2.connectedComponentsWithStats(front)
    near = cv2.dilate(keep, ell(4)) > 0
    fr = np.zeros_like(front)
    for i in range(1, n):
        comp = lab == i
        if st[i, cv2.CC_STAT_AREA] >= 600 and (comp & near).any():
            fr[comp] = 1
    fr = cv2.morphologyEx(fr, cv2.MORPH_CLOSE, ell(4)) & da
    # where the rest head and upper arms covered the trunk, the trunk layer is unfinished (ragged top, unpainted chest
    # sides): the new drawing's neck, neckerchief, shoulders and chest sides go there; its edge follows the rest head /
    # upper-arm outlines, never a straight cut
    ttop = int(np.where(ta.any(1))[0].min())
    # on each side the drawing's chest side hands over to the rig's at the row where their outlines meet (no step)
    # the rig trunk's outline is unfinished (no ink: the rest upper arm covers it) down to y_unf on each side
    tl = trunk[..., :3].astype(np.float32).mean(-1)
    cut, unf = {}, {}
    for side in (-1, 1):
        y_unf = ttop
        for y in range(ttop, apron_top):
            xs = np.where(ta[y])[0]
            if not len(xs):
                continue
            x = xs.min() if side < 0 else xs.max()
            band = tl[y, x:x + 5] if side < 0 else tl[y, x - 4:x + 1]
            if 50 < band.mean() < 180:
                y_unf = y
        unf[side] = y_unf
        best = None
        for y in range(y_unf + 6, apron_top + 30):
            xs = np.where(ta[y])[0]
            if not len(xs):
                continue
            xr = xs.min() if side < 0 else xs.max()
            lo, hi = xr - 30, xr + 30
            row = da[y, lo - 1:hi + 2].astype(int)
            t = np.where(np.diff(row) != 0)[0] + lo
            if not len(t):
                continue
            d = int(np.min(np.abs(t - xr)))
            key = (d > 2, y if d <= 2 else d)
            if best is None or key < best[0]:
                best = (key, y, d)
        cut[side] = best[1] if best else y_unf + 10
    yy = np.arange(Dp.shape[0])[:, None]
    xx = np.arange(Dp.shape[1])[None, :]
    ycut = np.where(xx < R['ox'], cut[-1], cut[1])
    # the rest arm below the cut row and the rest hands: what they covered near the body edge (a thigh top, the skirt
    # edge, a hip) was never painted for show either; the drawing decides there too
    rest_arm = (G['upper'][..., 3] > 60) | (G['hands'][..., 3] > 60)
    near_edge = (cv2.dilate(ba, ell(4)) > 0) & ~(cv2.erode(ba, ell(10)) > 0)
    # above the cut row everything the rest arm covered (upper arm, forearm and hand) is the drawing's: the trunk there
    # was never painted for show (no outline on the flank between the elbow and the cut row, pin holes under the
    # forearm), 12-21 review: a 13 px step and a notch at the elbow row where only the upper arm was handed over
    Z = ((G['head'][..., 3] > 60) | (rest_arm & (yy < ycut))
         | (rest_arm & (yy >= ycut) & (near_edge | (ba == 0)))).astype(np.uint8)
    Z[:ttop + 8] = 1
    # the flank down to the cut row: the drawing's chest side is its own width (Codex draws the torso up to 20 px wider
    # than the rig's), so above the cut row the band along the body edge is the drawing's on both sides - the cut row
    # is where the two outlines meet, so the hand-over has no step (12-21 review: below the rest elbow the thin strip
    # of the wider drawing was opened away, leaving a 13 px step and a notch on the Cook's flank)
    flank = (cv2.dilate(ba, ell(25)) > 0) & ~(cv2.erode(ba, ell(10)) > 0) & (yy < ycut) & (yy >= ttop)
    Z = (Z | flank).astype(np.uint8)
    # the neckerchief / tank-top neckline comes whole from the drawing: its red near the neck, the rig's and the
    # drawing's, grown over its ink (no double tails, no tail cut by the zone edge)
    def neck_red(im):
        r, g, b = [im[..., i].astype(int) for i in range(3)]
        m = (r > 150) & (g < 110) & (b < 110) & (im[..., 3] > 128)
        m[ttop + 220:] = False
        return m
    if who == 'cook':   # the cook's neckerchief (pepper's red is her tank top: the rig's own)
        Z = (Z | (cv2.dilate((neck_red(trunk) | neck_red(Dp)).astype(np.uint8), ell(6)) > 0)).astype(np.uint8)
    else:               # pepper: the rig head ends in a flat cut over the collar of her top; the drawing's neck and
        # neckline come whole, the hand-over to the rig's red top lies 14 px inside the flat red below the new neckline
        ha = G['head'][..., 3] > 60
        hb = int(np.where(ha.any(1))[0].max())
        r, g, b = [Dp[..., i].astype(int) for i in range(3)]
        neck = (g > r + 10) & (Dp[..., 3] > 128) & (yy > hb - 80) & (yy < hb + 60) & (cv2.dilate(ha.astype(np.uint8), ell(40)) > 0)
        Z = (Z | ((cv2.dilate((neck | ha).astype(np.uint8), ell(14)) > 0) & (yy < hb + 60))).astype(np.uint8)
    Z = cv2.dilate(Z, ell(4))
    # inside the zone the rig body is not used at all (its unfinished edges would show through the gaps between the
    # new arms and the body); the drawing alone decides, transparency included
    zs = np.minimum(cv2.GaussianBlur(Z.astype(np.float32), (0, 0), 1.5) * 1.5, 1.0)
    body = body.copy()
    body[..., 3] = (body[..., 3].astype(np.float32) * (1 - zs)).round().astype(np.uint8)
    Z = Z & da
    part = (keep | fr | Z).astype(np.uint8)
    # grown a little under the body edge so a shoulder / the neck joins without a gap (inside the drawing only)
    part = part | (cv2.dilate(part, ell(10)) & da & cv2.dilate(ba, ell(3)))
    # pockets: a few px between what the zones hand over and the rig body (the old gap between the rest arm and the
    # flank) that neither covers, enclosed by the figure - the drawing has them painted, so it fills them (12-21 review:
    # a 3 px cream dot on the Cook's flank); a gap the drawing itself leaves open (between a hand and a hip) stays open
    inv = (1 - ((ba > 0) | (part > 0))).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(inv, connectivity=4)
    pocket = np.zeros_like(inv)
    for i in range(1, n):
        x0, y0, w0, h0, ar = st[i]
        if ar < 400 and x0 > 0 and y0 > 0 and x0 + w0 < inv.shape[1] and y0 + h0 < inv.shape[0]:
            pocket[lab == i] = 1
    part = part | (cv2.dilate(pocket, ell(2)) & da)
    a = cv2.GaussianBlur(part.astype(np.float32), (0, 0), 1.2)
    a = np.minimum(a * 1.8, 1.0) * (part > 0)
    p = Dp.copy()
    p[..., 3] = (p[..., 3].astype(np.float32) * a).round().astype(np.uint8)
    img = over(body, p)
    # bits cut loose from the figure (a 1 px corner of the rig edge the zone cut off, a sliver of the drawing's own
    # skirt edge): the rest picture is one piece, so is every frame
    al = (img[..., 3] > 0).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(al, connectivity=8)
    specks = []
    if n > 2:
        big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        for i in range(1, n):
            if i != big and st[i, cv2.CC_STAT_AREA] < 1500:
                img[lab == i] = 0
                specks.append((int(st[i, 0]), int(st[i, 1]), int(st[i, 4])))
    return Image.fromarray(img), dict(fit=(th, dx, dy), kept=int(keep.sum()), front=int(fr.sum()), cut=cut, unfinished=unf, specks=specks)


def main():
    deliv, stems = sys.argv[1], sys.argv[2:]
    cache = {}
    for stem in stems:
        parts = stem.split('-')
        who, sheet, name = parts[0], parts[1], parts[2]
        letter = parts[3] if len(parts) > 3 else 'a'
        if who not in cache:
            R = json.load(open(os.path.join(FR, f'rest_{who}.json')))
            X = json.load(open(os.path.join(HERE, 'inputs', f'xform_{who}.json')))
            G = {g: group(who, g) for g in GROUPS}
            up = os.path.join(FR, f'grp_{who}_upper.png')
            if not os.path.exists(up):
                render(who, lambda s: 'arm_0_upper_arm' in s).save(up)
            G['upper'] = np.asarray(Image.open(up).convert('RGBA'))
            hp = os.path.join(FR, f'grp_{who}_hands.png')
            if not os.path.exists(hp):
                render(who, lambda s: 'arm_2_hand' in s).save(hp)
            G['hands'] = np.asarray(Image.open(hp).convert('RGBA'))
            cache[who] = (R, Image.open(os.path.join(FR, f'rest_{who}.png')).convert('RGBA'), G, X)
        R, rest_img, G, X = cache[who]
        src = os.path.join(deliv, f'{who}-{sheet}-{name}-{letter}.png')
        img, rep = build(src, who, R, rest_img, G, X)
        os.makedirs(os.path.join(OUT, f'{who}-{sheet}'), exist_ok=True)
        dst = os.path.join(OUT, f'{who}-{sheet}', f'{name}.png' if len(parts) == 3 else f'{name}-{letter}.png')
        img.save(dst)
        print(stem, rep, flush=True)


if __name__ == '__main__':
    main()
