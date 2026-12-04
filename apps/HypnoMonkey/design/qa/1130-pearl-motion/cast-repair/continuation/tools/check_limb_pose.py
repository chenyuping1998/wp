#!/usr/bin/env python3
"""check_limb_pose.py — catch unnatural hands/wrists in a Spine 4.3 cast rig, measured on the DRAWINGS, every frame.

Why (Static Shift 2026-11-20, Stone: 「手平舉的手好像有點怪怪的… 要驗出這種不合理的樣子或角度」): the point
gesture's wrist BONE was 0° and the elbow 5° on every frame, so bone-angle rules (B8 手腕 ≤20°) passed it, and the
0.12 s contact sheet had the bad pose on two frames that were accepted. What was wrong lives in the art: the
pointing-hand drawing showed while the arm was still swinging low, so the finger aimed at the floor, and the drawn
finger sat ~28° off the forearm line. This tool measures what the eye sees, per frame at 60 fps:

  finger   point drawings: the index finger's drawn axis vs the forearm axis (a wrist folded on the drawing)
  aim      point drawings: where the finger points in the world; floor/ceiling/away from the board = FAIL
  mass     any hand drawing: wrist → hand-centroid direction vs the forearm — REPORTED ONLY (a hand drawn on the hip
           is bent on purpose; judge the range in the table by eye)
  wrist    silhouette width just past the wrist vs just before it (a hand narrower than the forearm end: 「手腕被掐」)
  bare     forearm area past the wrist joint that the hand leaves uncovered (the forearm's end standing out as a step)
  elbow    the elbow bending against its drawn side (hyperextension), from the bones (what IK did)

Usage:
  node limb_pose_dump.mjs <cast.json> /tmp/x.dump.json --fps 60
  python3 check_limb_pose.py /tmp/x.dump.json --atlas <cast_atlas.json> --texture <cast_atlas.png> [--prefix ss43dj_]
                             [--images <dir with <attachment>.png>] --board left|right --out <dir> [--name dj]
  → <out>/<name>_limb_report.md, <name>_limb.json, <name>_limb_flags.jpg (every flagged frame, arm crop, with the
    measured axes drawn), <name>_limb_strip_<clip>.jpg (every 1/30 s of clips that have a flag)
Exit 1 when anything FAILs. Thresholds are flags, not proof: look at every flagged frame.
"""
import argparse, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw

# thresholds (degrees / ratios)
FINGER_MAX = 12      # drawn index finger vs forearm axis (v19 Static Shift: 19–20° read as a drooping wrist; fixed 2–5°)
AIM_DOWN = 40        # a pointing finger may aim at most this far below horizontal …
AIM_UP = 60          # … or this far above it, and must aim toward the board
WRIST_MIN = 0.72     # hand width just past the wrist / forearm width just before it
BARE_MAX = 0.05      # forearm area past the wrist the hand leaves bare, / forearm width²
ALPHA = 128


def wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def ang(v):
    return math.degrees(math.atan2(v[1], v[0]))


class Textures:
    def __init__(self, a):
        self.cache = {}
        self.step = {}
        self.images = a.images
        self.frames = None
        if a.atlas:
            at = json.load(open(a.atlas))
            self.frames = at.get('frames', at)
            self.page = np.array(Image.open(a.texture).convert('RGBA'))
            self.prefix = a.prefix or ''

    def get(self, name):
        if name in self.cache:
            return self.cache[name]
        img = None
        if self.frames is not None:
            f = self.frames.get(self.prefix + name)
            if f:
                r = f['frame']
                img = self.page[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']]
        if img is None and self.images:
            p = os.path.join(self.images, name + '.png')
            if os.path.exists(p):
                img = np.array(Image.open(p).convert('RGBA'))
        if img is None:
            raise SystemExit(f'no texture for attachment {name}')
        ys, xs = np.nonzero(img[..., 3] >= ALPHA)
        step = 2 if len(xs) > 40000 else 1
        pts = np.stack([xs[::step] + 0.5, ys[::step] + 0.5], 1).astype(np.float64)
        self.cache[name] = (img, pts)
        self.step[name] = step
        return self.cache[name]


def to_world(pts, c, w, h):
    """texture px → world (y up). corners c = BL, UL, UR, BR."""
    BL, UL, UR = np.array(c[0:2]), np.array(c[2:4]), np.array(c[4:6])
    return UL + np.outer(pts[:, 0] / w, UR - UL) + np.outer(pts[:, 1] / h, BL - UL)


def width_at(local, u0, u1):
    """median silhouette width (v extent) over u bins in [u0, u1] of a local (u, v) cloud"""
    ws = []
    for a in np.arange(u0, u1, 2.0):
        m = (local[:, 0] >= a) & (local[:, 0] < a + 2)
        if m.sum() >= 3:
            ws.append(local[m, 1].max() - local[m, 1].min())
    return float(np.median(ws)) if ws else 0.0


def arms(dump):
    """hand slots, each with its forearm bone/slot and upper-arm bone, from the slot→bone and bone→parent maps"""
    sb, bp = dump['slotBone'], dump['boneParent']
    out = []
    for slot, bone in sb.items():
        if not bone.lower().startswith('hand') or 'ik' in bone.lower():
            continue
        fore = bp.get(bone)
        upper = bp.get(fore) if fore else None
        if not fore or not upper:
            continue
        fore_slots = [s for s, b in sb.items() if b == fore]
        out.append({'hand_slot': slot, 'hand_bone': bone, 'fore_bone': fore, 'upper_bone': upper, 'fore_slots': fore_slots})
    return out


def measure(dump, tex, board):
    bsign = -1.0 if board == 'left' else 1.0
    rows = []
    rest_bend = {}
    for clip, frames in dump['clips'].items():
        for fi, fr in enumerate(frames):
            slots = {s[0]: s for s in fr['slots']}
            B = fr['bones']
            for arm in arms(dump):
                hs = slots.get(arm['hand_slot'])
                if not hs or hs[4] < 0.05:
                    continue
                W = np.array(B[arm['hand_bone']][:2])
                E = np.array(B[arm['fore_bone']][:2])
                S = np.array(B[arm['upper_bone']][:2])
                f = W - E
                L = float(np.hypot(*f))
                if L < 1:
                    continue
                fu = f / L
                fa = ang(fu)
                img, pts = tex.get(hs[2])
                h, w = img.shape[:2]
                hw = to_world(pts, hs[3], w, h)
                d = hw - W
                dist = np.hypot(d[:, 0], d[:, 1])
                cen = hw.mean(0)
                mass = wrap(ang(cen - W) - fa)
                row = {'clip': clip, 'frame': fi, 't': fr['t'], 'hand': arm['hand_slot'], 'drawing': hs[1],
                       'forearm': round(fa, 1), 'mass': round(mass, 1), 'flags': []}
                # elbow: interior bend sign vs the drawn (setup) side, from the bones
                ua = ang(W - E)
                ub = ang(E - S)
                el = wrap(ua - ub)
                row['elbow'] = round(el, 1)
                key = arm['hand_slot']
                if key not in rest_bend and clip == (dump.get('from') or clip) and fi == 0:
                    rest_bend[key] = el
                # pointing drawings: finger axis (pixels near the farthest point from the wrist)
                if 'point' in hs[1].lower():
                    tip = hw[dist.argmax()]
                    reach = dist.max()
                    near = hw[np.hypot(*(hw - tip).T) < 0.38 * reach]
                    if len(near) >= 5:
                        c0 = near.mean(0)
                        _, _, vt = np.linalg.svd(near - c0, full_matrices=False)
                        ax = vt[0]
                        if np.dot(ax, tip - c0) < 0:
                            ax = -ax
                        fing = wrap(ang(ax) - fa)
                        # elevation toward the board: 0 = level at the board, + up, - down
                        toward = ax[0] * bsign
                        elev = math.degrees(math.atan2(ax[1], abs(ax[0])))
                        row.update(finger=round(fing, 1), aim=round(elev, 1), toward=bool(toward > 0.2),
                                   tip=[round(float(tip[0]), 1), round(float(tip[1]), 1)], axis=[float(ax[0]), float(ax[1])])
                        if abs(fing) > FINGER_MAX:
                            row['flags'].append(f'finger {fing:+.0f}° off the forearm (> {FINGER_MAX}°)')
                        if not toward:
                            row['flags'].append(f'points away from the board / straight {"down" if ax[1] < 0 else "up"}')
                        elif elev < -AIM_DOWN:
                            row['flags'].append(f'points at the floor ({elev:.0f}° below level)')
                        elif elev > AIM_UP:
                            row['flags'].append(f'points at the ceiling ({elev:.0f}° above level)')
                # wrist width continuity in forearm-local coordinates
                n = np.array([-fu[1], fu[0]])
                fore_pts = []
                for fsn in arm['fore_slots']:
                    fs = slots.get(fsn)
                    if fs and fs[4] > 0.05:
                        fimg, fpts = tex.get(fs[2])
                        fore_pts.append(to_world(fpts, fs[3], fimg.shape[1], fimg.shape[0]))
                if fore_pts:
                    fp = np.concatenate(fore_pts)
                    lf = np.stack([(fp - W) @ fu, (fp - W) @ n], 1)
                    lh = np.stack([d @ fu, d @ n], 1)
                    fw = width_at(lf[np.abs(lf[:, 1]) < L], -0.22 * L, -0.08 * L)
                    hw_ = width_at(lh[np.abs(lh[:, 1]) < L], 0.02 * L, 0.14 * L)
                    if fw > 0 and hw_ > 0:
                        row['wrist'] = round(hw_ / fw, 2)
                        if hw_ / fw < WRIST_MIN:
                            row['flags'].append(f'hand {hw_ / fw:.2f}× the forearm width at the wrist (< {WRIST_MIN})')
                    # bare end: forearm past the wrist that the hand does not cover (the forearm's end standing out
                    # beside / above a narrower hand: 「手腕台階」), area as a share of the forearm width squared.
                    # A forearm foreshortened toward the camera can be wider than its hand without this (shrugs).
                    if fw > 0:
                        BLh, ULh, URh = (np.array(hs[3][i:i + 2]) for i in (0, 2, 4))
                        Mh = np.stack([URh - ULh, BLh - ULh], 1)
                        past = fp[lf[:, 0] > 0.03 * L]
                        if len(past) and abs(np.linalg.det(Mh)) > 1e-6:
                            st = np.linalg.solve(Mh, (past - ULh).T).T  # (x/w, y/h) in the hand texture
                            hx = np.floor(st[:, 0] * w).astype(int); hy = np.floor(st[:, 1] * h).astype(int)
                            inside = (hx >= 0) & (hx < w) & (hy >= 0) & (hy < h)
                            ha = np.zeros(len(past)); ha[inside] = img[hy[inside], hx[inside], 3]
                            bare_n = int((ha < 128).sum())
                            fs0 = next(slots[x] for x in arm['fore_slots'] if slots.get(x) and slots[x][4] > 0.05)
                            fimg0, fpts0 = tex.get(fs0[2])
                            c0 = fs0[3]; Mf = np.stack([np.array(c0[4:6]) - np.array(c0[2:4]), np.array(c0[0:2]) - np.array(c0[2:4])], 1)
                            px_area = abs(np.linalg.det(Mf)) / (fimg0.shape[0] * fimg0.shape[1]) * tex.step.get(fs0[2], 1) ** 2
                            bare = bare_n * px_area / (fw * fw)
                            row['bare'] = round(bare, 3)
                            if bare > BARE_MAX:
                                row['flags'].append(f'forearm end bare past the wrist: {bare_n * px_area:.0f} px² = {bare:.3f}× width² (> {BARE_MAX})')
                rows.append(row)
    # elbow flips against the drawn side
    for r in rows:
        rb = rest_bend.get(r['hand'])
        # through straight (0°) = hyperextension; a sign change near ±180° is the forearm folding flat onto the upper
        # arm (2D wrap), not a flip
        if rb is not None and abs(rb) > 10 and np.sign(r['elbow']) != np.sign(rb) and 8 < abs(r['elbow']) < 150:
            r['flags'].append(f'elbow bends the wrong way ({r["elbow"]:+.0f}°, drawn {rb:+.0f}°)')
    return rows


def render(dump_frame, tex, box, scale, pad=24, bg=(0x56, 0x54, 0x8c)):
    import cv2
    x0, y0, x1, y1 = box
    W = int((x1 - x0) * scale) + 2 * pad
    H = int((y1 - y0) * scale) + 2 * pad
    canvas = np.zeros((H, W, 4), np.float32)
    for slot, name, path, c, a in dump_frame['slots']:
        img = tex.get(path)[0]
        h, w = img.shape[:2]
        if not hasattr(tex, '_render_crop'): tex._render_crop = {}
        if path not in tex._render_crop:
            yy, xx = np.nonzero(img[..., 3])
            box0 = (max(0,int(xx.min())-2),max(0,int(yy.min())-2),min(w,int(xx.max())+3),min(h,int(yy.max())+3))
            bx,by,ex,ey=box0
            pm0 = img[by:ey,bx:ex].astype(np.float32)/255
            pm0[..., :3] *= pm0[..., 3:4]
            tex._render_crop[path] = (pm0,bx,by)
        pm,bx,by = tex._render_crop[path]
        P = lambda i: ((c[2 * i] - x0) * scale + pad, (-c[2 * i + 1] - y0) * scale + pad)
        M = cv2.getAffineTransform(np.float32([[0, 0], [w, 0], [0, h]]), np.float32([P(1), P(2), P(0)]))
        # Same full-canvas affine; translate input origin to the cached alpha crop.
        M[:, 2] += M[:, 0]*bx + M[:, 1]*by
        wa = cv2.warpAffine(pm, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0) * a
        canvas = wa + canvas * (1 - wa[..., 3:4])
    out = np.zeros((H, W, 3), np.float32)
    out[:] = np.array(bg, np.float32) / 255
    out = canvas[..., :3] + out * (1 - canvas[..., 3:4])
    return Image.fromarray((out * 255).clip(0, 255).astype(np.uint8))


def bbox(frames):
    xs, ys = [], []
    for fr in frames:
        for s in fr['slots']:
            xs += s[3][0::2]
            ys += [-y for y in s[3][1::2]]
    return min(xs), min(ys), max(xs), max(ys)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dump')
    ap.add_argument('--atlas')
    ap.add_argument('--texture')
    ap.add_argument('--prefix', default='')
    ap.add_argument('--images')
    ap.add_argument('--board', choices=['left', 'right'], required=True, help='side of the board as the rig is drawn (skeleton space)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--name', default='cast')
    ap.add_argument('--no-images', action='store_true')
    ap.add_argument('--skip', default='', help='clips the game never plays (comma list), e.g. rig clips replaced by drawn frames; say why in the report')
    a = ap.parse_args()
    if not a.atlas and not a.images:
        sys.exit('pass --atlas/--texture or --images')
    dump = json.load(open(a.dump))
    skipped = [c for c in a.skip.split(',') if c]
    for c in skipped:
        dump['clips'].pop(c, None)
    tex = Textures(a)
    rows = measure(dump, tex, a.board)
    os.makedirs(a.out, exist_ok=True)
    bad = [r for r in rows if r['flags']]
    json.dump({'thresholds': dict(finger=FINGER_MAX, aimDown=AIM_DOWN, aimUp=AIM_UP, wrist=WRIST_MIN, bare=BARE_MAX),
               'rows': rows}, open(os.path.join(a.out, f'{a.name}_limb.json'), 'w'))
    fps = dump['fps']
    lines = [f'# {a.name} 手腕／手勢檢查（{os.path.basename(a.dump)}，{fps} fps，每格量畫出來的手）', '']
    lines.append(f'門檻：手指對前臂 ≤ {FINGER_MAX}°、指的方向在水平下 {AIM_DOWN}° 到上 {AIM_UP}° 之間且朝盤面（{a.board}）、'
                 f'手腕後手掌寬 ≥ 前臂 {WRIST_MIN} 倍、手腕後沒被手蓋住的前臂 ≤ {BARE_MAX}×前臂寬²、手肘不反折。')
    if skipped:
        lines.append(f'略過（遊戲不播）：{", ".join(skipped)}')
    lines.append('')
    lines.append(f'**結果：{"FAIL" if bad else "PASS"}**（{len(bad)} / {len(rows)} 個手×格有旗標）')
    lines.append('')
    lines.append('| 動作 | 手 | 格數 | 時間 | 圖 | 最差 |')
    lines.append('|---|---|---|---|---|---|')
    groups = {}
    for r in bad:
        groups.setdefault((r['clip'], r['hand']), []).append(r)
    for (clip, hand), rs in groups.items():
        ts = [r['t'] for r in rs]
        draws = sorted({r['drawing'] for r in rs})
        worst = rs[0]['flags'][0]
        lines.append(f'| {clip} | {hand} | {len(rs)} | {min(ts):.2f}–{max(ts):.2f} s | {", ".join(draws)} | {worst} |')
    lines.append('')
    lines.append('## 每個動作的範圍（全部格）')
    lines.append('')
    lines.append('| 動作 | 手 | 手指對前臂 | 指向仰角 | 手掌重心 | 手腕寬比 | 前臂外露 | 手肘 |')
    lines.append('|---|---|---|---|---|---|---|---|')
    rng = lambda xs: f'{min(xs):+.0f}…{max(xs):+.0f}' if xs else '—'
    for clip in dump['clips']:
        for hand in sorted({r['hand'] for r in rows if r['clip'] == clip}):
            rs = [r for r in rows if r['clip'] == clip and r['hand'] == hand]
            lines.append(f'| {clip} | {hand} | {rng([r["finger"] for r in rs if "finger" in r])} | {rng([r["aim"] for r in rs if "aim" in r])} | '
                         f'{rng([r["mass"] for r in rs])} | {(lambda xs: f"{min(xs):.2f}…{max(xs):.2f}" if xs else "—")([r["wrist"] for r in rs if "wrist" in r])} | {(lambda xs: f"{max(xs):.3f}" if xs else "—")([r["bare"] for r in rs if "bare" in r])} | {rng([r["elbow"] for r in rs])} |')
    open(os.path.join(a.out, f'{a.name}_limb_report.md'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines[:6 + len(groups) + 3]))
    if not a.no_images:
        scale = 0.5
        # flagged frames: arm crop with the forearm axis (cyan) and the finger axis (yellow)
        if bad:
            tiles = []
            for r in bad[:60]:
                frs = dump['clips'][r['clip']]
                box = bbox(frs)
                im = render(frs[r['frame']], tex, box, scale)
                d = ImageDraw.Draw(im)
                fr = frs[r['frame']]
                arm = next(x for x in arms(dump) if x['hand_slot'] == r['hand'])
                P = lambda p: ((p[0] - box[0]) * scale + 24, (-p[1] - box[1]) * scale + 24)
                E, W = fr['bones'][arm['fore_bone']][:2], fr['bones'][arm['hand_bone']][:2]
                d.line([P(E), P(W)], fill=(0, 255, 255), width=3)
                if 'axis' in r:
                    tip = r['tip']
                    ax = r['axis']
                    d.line([P(tip), P((tip[0] - ax[0] * 60, tip[1] - ax[1] * 60))], fill=(255, 230, 0), width=3)
                cx, cy = P(W)
                crop = im.crop((int(cx - 200), int(cy - 200), int(cx + 200), int(cy + 200)))
                dd = ImageDraw.Draw(crop)
                dd.rectangle((0, 0, 400, 30), fill=(0, 0, 0))
                dd.text((6, 4), f"{r['clip']} {r['t']:.3f}s {r['hand']} {r['drawing']}", fill=(255, 255, 255))
                dd.text((6, 16), '; '.join(r['flags'])[:70], fill=(255, 120, 120))
                tiles.append(crop)
            cols = 6
            sheet = Image.new('RGB', (400 * cols, 400 * ((len(tiles) + cols - 1) // cols)), (30, 30, 30))
            for k, t in enumerate(tiles):
                sheet.paste(t, ((k % cols) * 400, (k // cols) * 400))
            sheet.save(os.path.join(a.out, f'{a.name}_limb_flags.jpg'), quality=88)
        # strips of the clips with flags: every 1/30 s, upper body
        for clip in sorted({r['clip'] for r in bad}):
            frs = dump['clips'][clip]
            box = bbox(frs)
            step = max(1, round(fps / 30))
            ims = []
            flagged = {r['frame'] for r in bad if r['clip'] == clip}
            for i in range(0, len(frs), step):
                im = render(frs[i], tex, box, 0.35)
                Wd, Hd = im.size
                im = im.crop((0, 0, Wd, int(Hd * 0.55)))
                d = ImageDraw.Draw(im)
                hit = any(j in flagged for j in range(i, i + step))
                d.rectangle((0, 0, Wd - 1, im.size[1] - 1), outline=(255, 60, 60) if hit else (60, 60, 60), width=4 if hit else 1)
                d.text((8, 8), f'{frs[i]["t"]:.3f}s', fill=(255, 255, 255))
                ims.append(im)
            tw, th = ims[0].size
            cols = 10
            sheet = Image.new('RGB', (tw * cols, th * ((len(ims) + cols - 1) // cols)), (30, 30, 30))
            for k, t in enumerate(ims):
                sheet.paste(t, ((k % cols) * tw, (k // cols) * th))
            sheet.save(os.path.join(a.out, f'{a.name}_limb_strip_{clip}.jpg'), quality=85)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
