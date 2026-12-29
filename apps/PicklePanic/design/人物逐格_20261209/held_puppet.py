"""Held-cel rebuild of one drawn frame (Tunnel Teller 12-20 method, review-1220-fix, ported to the Pickle mesh rig).

The drawing is registered onto the rig's trunk (rigid fit: shift + small turn about the waist), then the frame is
re-made: legs, trunk and apron are the rig's own rest pixels (they never get redrawn, so they cannot boil, preflight
A27); only the arms (outside the body, plus a hand laid over it) and the head come from the drawing.

    /Applications/anaconda3/bin/python3 held_puppet.py <who> <sheet> <name> [<name> ...]   -> frames_puppet/<who>-<sheet>/<name>.png
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compose_held import tone  # noqa: E402
from rig_layers import render  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(HERE, 'frames')
OUT = os.path.join(HERE, 'frames_puppet')
GROUPS = {
    'legs': lambda s: 'leg' in s,
    'trunk': lambda s: s == 'torso_0_trunk',
    'arms': lambda s: 'arm' in s or s.startswith('v2_'),
    'head': lambda s: s == 'head_2_face',
}


def group(who, g):
    p = os.path.join(FR, f'grp_{who}_{g}.png')
    if not os.path.exists(p):
        render(who, GROUPS[g]).save(p)
    return np.asarray(Image.open(p).convert('RGBA'))


def ell(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def over(dst, src):
    """premultiplied-free 'over' of uint8 RGBA arrays"""
    a = src[..., 3:4].astype(np.float32) / 255
    b = dst[..., 3:4].astype(np.float32) / 255
    oa = a + b * (1 - a)
    rgb = (src[..., :3] * a + dst[..., :3] * b * (1 - a)) / np.maximum(oa, 1e-6)
    return np.concatenate([rgb, oa * 255], -1).round().clip(0, 255).astype(np.uint8)


def premul_blur(x, s=2.0):
    f = x.astype(np.float32) / 255
    f[..., :3] *= f[..., 3:4]
    return cv2.GaussianBlur(f, (0, 0), s)


def fit(D, trunk, vis, pivot, slack=44, angs=range(-6, 7)):
    """(theta, dx, dy): turn the drawing by theta about pivot and shift it by (dx, dy) so it lies on the rig trunk.
    Compared at half scale on the trunk's visible part (eroded), blurred premultiplied RGBA."""
    S = 0.5
    T = cv2.resize(premul_blur(trunk), None, fx=S, fy=S, interpolation=cv2.INTER_AREA)
    m = cv2.resize(vis.astype(np.uint8), None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST)
    ys, xs = np.where(m > 0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    tpl = T[y0:y1, x0:x1]
    msk = np.repeat(m[y0:y1, x0:x1, None].astype(np.float32), 4, -1)
    s = int(slack * S)
    best = None
    for th in angs:
        M = cv2.getRotationMatrix2D((float(pivot[0]), float(pivot[1])), th, 1.0)
        Dr = cv2.warpAffine(D, M, (D.shape[1], D.shape[0]), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        I = cv2.resize(premul_blur(Dr), None, fx=S, fy=S, interpolation=cv2.INTER_AREA)
        win = np.zeros((y1 - y0 + 2 * s, x1 - x0 + 2 * s, 4), np.float32)
        a0, b0 = max(0, y0 - s), max(0, x0 - s)
        sub = I[a0:y1 + s, b0:x1 + s]
        win[a0 - (y0 - s):a0 - (y0 - s) + sub.shape[0], b0 - (x0 - s):b0 - (x0 - s) + sub.shape[1]] = sub
        r = cv2.matchTemplate(win, tpl, cv2.TM_SQDIFF, mask=msk)
        v, _, loc, _ = cv2.minMaxLoc(r)
        if best is None or v < best[0]:
            # drawing content at (x0 - s + loc) matches the template at x0: the drawing must move by (s - loc) / S
            best = (v, th, (s - loc[0]) / S, (s - loc[1]) / S)
    return best[1:]


def move(D, th, dx, dy, pivot):
    M = cv2.getRotationMatrix2D((float(pivot[0]), float(pivot[1])), th, 1.0)
    M[:, 2] += (dx, dy)
    return cv2.warpAffine(D, M, (D.shape[1], D.shape[0]), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))


def build(who, sheet, name, rest_img, G, R, report):
    D = np.asarray(tone(Image.open(os.path.join(FR, f'{who}-{sheet}', name + '.png')).convert('RGBA'), rest_img))
    legs, trunk, arms, head = G['legs'], G['trunk'], G['arms'], G['head']
    ta = trunk[..., 3] > 128
    vis = ta & ~(arms[..., 3] > 40) & ~(head[..., 3] > 40)
    vis = cv2.erode(vis.astype(np.uint8), ell(10)) > 0
    ys = np.where(ta.any(1))[0]
    waist = (float(R['ox']), float(ys.max() - 170))
    th, dx, dy = fit(D, trunk, vis, waist)
    Dp = move(D, th, dx, dy, waist)
    body = over(legs, trunk)
    ba = (body[..., 3] > 128).astype(np.uint8)
    da = (Dp[..., 3] > 128).astype(np.uint8)
    yy = np.arange(D.shape[0])[:, None]
    hb = np.where((head[..., 3] > 128).any(1))[0]
    neck = int(hb.max())                                    # rest chin line
    # arms outside the body (below the head), opened so slivers of drawn torso along the body edge drop out
    out_ = da & (1 - cv2.dilate(ba, ell(3)))
    out_[:int(hb.min())] = 0
    out_[int(R['sole']) - 330:] = 0                         # nothing of an arm reaches the legs
    out_ = cv2.morphologyEx(out_, cv2.MORPH_OPEN, ell(6))
    n, lab, st, _ = cv2.connectedComponentsWithStats(out_)
    arm = np.zeros_like(out_)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= 2500:
            arm[lab == i] = 1
    # a hand over the body: where the drawing differs a lot from the rig body, touching the outside arm
    diff = np.abs(premul_blur(Dp, 1.5)[..., :3] - premul_blur(body, 1.5)[..., :3]).sum(-1)
    front = ((diff > 0.45) & (da > 0) & (ba > 0)).astype(np.uint8)
    front = cv2.morphologyEx(front, cv2.MORPH_OPEN, ell(5))
    n, lab, st, _ = cv2.connectedComponentsWithStats(front)
    near = cv2.dilate(arm, ell(4)) > 0
    fr = np.zeros_like(front)
    for i in range(1, n):
        comp = lab == i
        if st[i, cv2.CC_STAT_AREA] >= 600 and (comp & near).any() and st[i, cv2.CC_STAT_TOP] > neck - 40:
            fr[comp] = 1
    fr = cv2.morphologyEx(fr, cv2.MORPH_CLOSE, ell(4)) & da
    arm_all = (arm | fr).astype(np.uint8)
    # grow under the body edge so the shoulder / elbow joins without a gap (the rig body covers the join)
    arm_all = arm_all | (cv2.dilate(arm_all, ell(14)) & da & cv2.dilate(ba, ell(3)))
    # head: the drawing above the chin line, plus its chin / moustache hanging over the scarf (not the arms)
    hz = np.zeros_like(da)
    hz[:neck + 6] = 1
    hz &= cv2.dilate((head[..., 3] > 60).astype(np.uint8), ell(70))
    hm = (da & hz & (1 - arm)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(hm)
    if n > 1:
        hm = (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    def patch(mask, soft):
        a = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), soft) * 1.0
        a = np.minimum(a * 1.8, 1.0) * (mask > 0)          # keep the drawing's own outer edge; soften the cut edges
        p = Dp.copy()
        p[..., 3] = (p[..., 3].astype(np.float32) * a).round().astype(np.uint8)
        return p
    outimg = body
    outimg = over(outimg, patch(arm_all, 1.2))
    outimg = over(outimg, patch(hm, 1.2))
    report[name] = dict(theta=th, dx=round(dx, 1), dy=round(dy, 1), arm_px=int(arm.sum()), front_px=int(fr.sum()), head_px=int(hm.sum()))
    return Image.fromarray(outimg)


def main():
    who, sheet, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    R = json.load(open(os.path.join(FR, f'rest_{who}.json')))
    rest_img = Image.open(os.path.join(FR, f'rest_{who}.png')).convert('RGBA')
    G = {g: group(who, g) for g in GROUPS}
    os.makedirs(os.path.join(OUT, f'{who}-{sheet}'), exist_ok=True)
    report = {}
    for n in names:
        build(who, sheet, n, rest_img, G, R, report).save(os.path.join(OUT, f'{who}-{sheet}', n + '.png'))
        print(n, report[n], flush=True)


if __name__ == '__main__':
    main()
