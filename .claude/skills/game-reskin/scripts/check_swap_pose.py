#!/usr/bin/env python3
"""Swap drawings must only show at the bend they were painted for (house-rules B8, Delft Tulips 2026-12-03).

A swap drawing (a raised arm, a straight punching arm, ...) is painted for ONE bend of its joints. Delft's
raised arm swapped in with the elbow still straight and then walked 80 deg to the painted bend inside a fast
swing: 2-3 frames of forearm sideways off the elbow, hand off the cuff, shoulder shards - 10 findings in
Claude's review of front v28, every one on a swap frame. Stone: 「這東西修好以後不能再犯」.

For every Spine skeleton JSON in the app (or the files given), every animation, every span in which a slot
shows a drawing other than its setup drawing ("swap drawing"): each LIMB JOINT inside that span - a bone
carrying a swap drawing whose parent bone also carries a swap drawing in the same span, the parent being a
limb bone (arm / fore / hand / leg / thigh / shin / calf / knee / elbow / wrist / upper / lower) - is sampled
at 120 fps from its rotate keys (stepped keys honoured, bezier read as linear). Its local angle may not
leave the span's hold (median) by more than TOL degrees (default 20: a wrist may turn a little under a
swapped hand; Delft's broken elbow was 74-99 deg off). The shoulder / hip (limb bone under the body) is not
a limb joint here and may swing.

  python3 check_swap_pose.py <app dir | skeleton.json ...> [--tol 20] [--json]
  exit 0 = PASS, 1 = FAIL, 2 = nothing to check

A joint driven by an IK constraint (mix > 0 in the span) cannot be read from its keys: reported as WARN.

Clips the game never shows from the rig - replaced by hand-drawn frames (Static Shift castBigWin.ts, Tunnel Teller
castDrawn.ts: the rig's parts are hidden while a drawing is registered for the clip) - are declared in
<app>/design/swap_pose_overrides.json: {"<skeleton path relative to the app>": {"clips": [...], "why": "..."}}.
Their findings are reported as INFO with that reason instead of FAIL. Declare a clip only after checking in the
code that the drawn version covers it for that character and is loaded before play starts.

HINGED PAIRS (2026-12-25 Here Be Snails knight): an upper arm and a forearm that are both CUT for a turning elbow - two
round caps on the joint, made to bend - are not a drawing "painted for one bend". They are declared in the same file:
{"<skeleton>": {"hinged": [{"parent": ["arm_near_bend"], "child": ["fore_near_cup", "fore_near_open"], "why": "..."}]}}
and then MEASURED instead of believed: both drawings end round on the joint (nowhere nearer than 0.75 of their half width),
are about as wide there, and leave no gap at any bend the clip shows. All of it = INFO, else (or not measurable) = FAIL.
The outline of the elbow is still looked at frame by frame (house-rules B8).

MESH PAIRS (2026-12-27 Hairpin Heat drivers, Stone「好」): a sleeve and a forearm that are both WEIGHTED MESHES bend with the
joint, so they are not held to one angle. Declared in the same file:
{"<skeleton>": {"mesh": [{"parent": ["sleeve_clap"], "child": ["forearm_clap"], "why": "..."}]}}
and MEASURED at 120 fps on the vertices the Spine core itself gives (swap_mesh_dump.mjs):
  - both are meshes that follow more than one bone;
  - the joint is never further than MESH_BEND deg from the bend a drawing was painted at (read back out of its weights, not
    declared: a point held by two bones has one place in the painting);
  - at the joint the arm is as thick as the limb (the shortest way across through the joint, MESH_THICK), nothing shows
    through round the joint, and sleeve + forearm are one piece.
All of it = INFO, else (or not measurable) = FAIL. As with hinged pairs the frames are still looked at (B8).
"""
import argparse, json, platform, re, subprocess, sys, tempfile
from pathlib import Path

LIMB = re.compile(r'arm|fore|hand|leg|thigh|shin|calf|knee|elbow|wrist|upper|lower|fist|paw', re.I)


def skeletons(paths):
    for p in paths:
        p = Path(p)
        files = [p] if p.is_file() else [f for d in ('src', 'static') for f in (p / d).rglob('*.json')] if (p / 'src').exists() or (p / 'static').exists() else list(p.rglob('*.json'))
        for f in files:
            if 'node_modules' in f.parts or f.stat().st_size > 30_000_000:
                continue
            try:
                j = json.loads(f.read_text())
            except Exception:
                continue
            if isinstance(j, dict) and {'bones', 'slots', 'animations', 'skins'} <= set(j):
                yield f, j


def rotate_at(keys, t):
    if not keys:
        return 0.0
    if t <= keys[0].get('time', 0):
        return keys[0].get('value', 0)
    for a, b in zip(keys, keys[1:]):
        ta, tb = a.get('time', 0), b.get('time', 0)
        if ta <= t < tb:
            if a.get('curve') == 'stepped':
                return a.get('value', 0)
            u = (t - ta) / max(1e-9, tb - ta)
            return a.get('value', 0) + (b.get('value', 0) - a.get('value', 0)) * u
    return keys[-1].get('value', 0)


class Pieces:
    """The drawings of a skeleton, read from the atlas next to it, asked for their alpha in their bone's own units."""
    def __init__(self, f, j):
        import numpy as np
        from PIL import Image
        self.np, self.j = np, j
        atlas = json.loads((Path(f).parent / 'cast_atlas.json').read_text())
        self.sheet = np.asarray(Image.open(Path(f).parent / atlas['meta']['image']).convert('RGBA'))[..., 3]
        self.frames, self.cut = atlas['frames'], {}
        self.attachments = {}
        for skin in j['skins']:
            for slot, byname in skin.get('attachments', {}).items():
                for name, at in byname.items():
                    self.attachments.setdefault(name, at)

    def piece(self, name):
        if name not in self.cut:
            at = self.attachments[name]
            if at.get('type', 'region') != 'region':
                raise ValueError(f'{name} is not a region')
            hits = [k for k in self.frames if k == name or k.endswith('_' + name)]
            if len(hits) != 1:
                raise ValueError(f'{name}: {len(hits)} frames in the atlas')
            fr = self.frames[hits[0]]
            if fr.get('rotated') or fr.get('trimmed'):
                raise ValueError(f'{name}: rotated or trimmed in the atlas')
            r = fr['frame']
            self.cut[name] = (self.sheet[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']], at)
        return self.cut[name]

    def solid(self, name, x, y):
        """is the drawing there, at points given in its bone's units (y up)?"""
        np = self.np
        a, at = self.piece(name)
        t = np.radians(at.get('rotation', 0))
        dx, dy = x - at.get('x', 0), y - at.get('y', 0)
        u = (dx * np.cos(t) + dy * np.sin(t)) / at.get('scaleX', 1) / at['width'] + 0.5
        v = 0.5 - (-dx * np.sin(t) + dy * np.cos(t)) / at.get('scaleY', 1) / at['height']
        px, py = np.floor(u * a.shape[1]).astype(int), np.floor(v * a.shape[0]).astype(int)
        inside = (px >= 0) & (py >= 0) & (px < a.shape[1]) & (py < a.shape[0])
        return inside & (a[py.clip(0, a.shape[0] - 1), px.clip(0, a.shape[1] - 1)] > 128)

    def cap(self, name, ox, oy):
        """(half the drawing's width across the joint, the shortest way from the joint out over its round end)"""
        np = self.np
        a, at = self.piece(name)
        gx, gy = np.meshgrid(np.linspace(-0.5, 0.5, 80) * at['width'] * 1.5 + at.get('x', 0), np.linspace(-0.5, 0.5, 80) * at['height'] * 1.5 + at.get('y', 0))
        m = self.solid(name, gx, gy)
        away = np.arctan2(oy - gy[m].mean(), ox - gx[m].mean())
        steps = np.arange(0, max(at['width'], at['height']), 1.0)

        def reach(t):
            on = self.solid(name, ox + np.cos(t) * steps, oy + np.sin(t) * steps)
            return float(steps[-1] if on.all() else steps[np.argmin(on)])
        round_end = [reach(away + np.radians(d)) for d in range(-90, 91, 5)]
        return (round_end[0] + round_end[-1]) / 2, min(round_end)

    def hinge(self, bone, parent_name, child_name, angles):
        """What makes a bend of any size close: both drawings end round ON the joint (nowhere nearer than CAP of their half
        width) and are about as wide there. Returns what is wrong with that, and the two measures as text."""
        np = self.np
        b = next(x for x in self.j['bones'] if x['name'] == bone)
        ox, oy = b.get('x', 0), b.get('y', 0)
        ends = {parent_name: self.cap(parent_name, ox, oy), child_name: self.cap(child_name, 0, 0)}
        text = ', '.join(f'{n} ends {near:.0f} round the joint, {wide:.0f} wide to a side' for n, (wide, near) in ends.items())
        wrong = [f'{n} does not end round on the joint' for n, (wide, near) in ends.items() if near < CAP * wide or wide < 4]
        wides = sorted(wide for wide, _ in ends.values())
        if wides[0] < CAP * wides[1]:
            wrong.append('one is much thinner than the other there')
        # and no paper between them at any bend that is shown
        r = CAP * wides[0]
        x, y = np.meshgrid(np.linspace(-r, r, 61), np.linspace(-r, r, 61))
        disc = np.hypot(x, y) <= r
        x, y = x[disc], y[disc]
        child = self.solid(child_name, x, y)
        for deg in sorted({round(v) % 360 for v in angles}):
            t = np.radians(deg + b.get('rotation', 0))
            if (child | self.solid(parent_name, ox + x * np.cos(t) - y * np.sin(t), oy + x * np.sin(t) + y * np.cos(t))).mean() < 0.995:
                wrong.append(f'a gap in the joint at {deg} deg')
                break
        return wrong, text


#: a mesh arm: how far (deg) the joint may be from the bend a drawing was painted at. Halfway between two drawings 120 deg apart;
#: the two rigs Stone approved reach 56, the version he sent back ("the arm comes apart") was at 172
MESH_BEND = 60.0
#: and how thick the arm must stay where it bends, of the width of the thinner of the two limbs. The approved rigs: 0.97 and up;
#: their forearms moved 25 units off the joint on purpose: 0.91 and down
MESH_THICK = 0.94


class MeshArm:
    """Sleeve + forearm meshes drawn where the Spine core puts them, seen as one shape round the joint."""
    CELL, REACH = 2.0, 260      # units a cell, units from the joint that are looked at

    def __init__(self, f, j):
        import cv2
        import numpy as np
        from PIL import Image
        self.cv2, self.np, self.f, self.j = cv2, np, Path(f), j
        atlas = json.loads((self.f.parent / 'cast_atlas.json').read_text())
        self.sheet = np.asarray(Image.open(self.f.parent / atlas['meta']['image']).convert('RGBA'))[..., 3]
        self.frames, self.inside, self.jobs = atlas['frames'], {}, []
        self.names = [b['name'] for b in j['bones']]
        self.parent = {b['name']: b.get('parent') for b in j['bones']}
        self.at = {}
        for skin in j['skins']:
            for slot, byname in skin.get('attachments', {}).items():
                for name, a in byname.items():
                    self.at.setdefault(name, (slot, a))

    def held(self, name):
        """[{bone: (x, y)} per vertex] of a weighted mesh"""
        a = self.at[name][1]
        if a.get('type') != 'mesh' or len(a['vertices']) == len(a['uvs']):
            raise ValueError(f'{name} is not a weighted mesh')
        v, i, out = a['vertices'], 0, []
        while i < len(v):
            n = int(v[i]); i += 1
            out.append({self.names[int(v[k])]: (v[k + 1], v[k + 2]) for k in range(i, i + 4 * n, 4)}); i += 4 * n
        if len({b for h in out for b in h}) < 2:
            raise ValueError(f'{name} follows one bone only')
        return out

    def painted(self, name, bone):
        """bends (deg, child against the bone above) at which both bones hold this drawing's points in one place"""
        np, out = self.np, []
        by = {}
        for h in self.held(name):
            for other, p in h.items():
                if bone in h and other != bone:
                    by.setdefault(other, []).append((p, h[bone]))
        above = self.parent[bone]
        for other, pq in by.items():
            if len(pq) < 6 or (other != above and self.parent.get(other) != above):
                continue
            p, q = np.array([a for a, _ in pq]), np.array([[*b, 1] for _, b in pq])
            m = np.linalg.lstsq(q, p, rcond=None)[0]
            if np.abs(q @ m - p).max() < 0.5:
                out.append((float(np.degrees(np.arctan2(m[0, 1], m[0, 0]))), other))
        return out

    def add(self, clip, bone, upper, shown, t0, t1):
        self.held(upper), self.held(shown)
        bends = self.painted(upper, bone) + self.painted(shown, bone)
        if not bends:
            raise ValueError(f'the painted bend cannot be read from the weights of {upper} / {shown}')
        n = max(2, int((t1 - t0) * 120) + 1)
        self.jobs.append(dict(clip=clip, bone=bone, upper=upper, shown=shown, t0=t0, t1=t1, bends=bends,
                              times=[t0 + 1e-4 + max(0.0, t1 - t0 - 2e-4) * i / (n - 1) for i in range(n)],
                              slots=[self.at[upper][0], self.at[shown][0]], bones=[bone, *{o for _, o in bends}]))

    def dots(self, name, mesh):
        """every half pixel of the drawing that is painted, as three corners of its triangle and their shares"""
        if name in self.inside:
            return self.inside[name]
        cv2, np = self.cv2, self.np
        hits = [k for k in self.frames if k == name or re.fullmatch(r'[a-z]+\d*[a-z]*_' + re.escape(name), k)]
        if len(hits) != 1:
            raise ValueError(f'{name}: {len(hits)} frames in the atlas')
        fr = self.frames[hits[0]]
        if fr.get('rotated') or fr.get('trimmed'):
            raise ValueError(f'{name}: rotated or trimmed in the atlas')
        r = fr['frame']
        a = cv2.resize(self.sheet[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']], None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
        y, x = np.nonzero(a > 128)
        pts = np.stack([(x + 0.5) / a.shape[1], (y + 0.5) / a.shape[0]], 1)
        uv, tri = np.array(mesh['uv']).reshape(-1, 2), np.array(mesh['tri']).reshape(-1, 3)
        who, share = np.full(len(pts), -1), np.zeros((len(pts), 3))
        for k, t in enumerate(tri):
            c = uv[t]
            m = np.array([c[0] - c[2], c[1] - c[2]]).T
            if abs(np.linalg.det(m)) < 1e-12:
                continue
            w = np.linalg.solve(m, (pts - c[2]).T).T
            w = np.c_[w, 1 - w.sum(1)]
            on = (who < 0) & (w.min(1) > -1e-6)
            who[on], share[on] = k, w[on]
        on = who >= 0
        self.inside[name] = tri[who[on]], share[on]
        return self.inside[name]

    def shape(self, name, mesh, v, o):
        np = self.np
        idx, share = self.dots(name, mesh)
        p = ((np.array(v).reshape(-1, 2) - o)[idx] * share[..., None]).sum(1)
        n = int(2 * self.REACH / self.CELL)
        c = np.floor(p / self.CELL + n / 2).astype(int)
        c = c[((c >= 0) & (c < n)).all(1)]
        m = np.zeros((n, n), np.uint8)
        m[c[:, 1], c[:, 0]] = 1
        return m

    def run(self):
        """[(level, clip, bone, text)] for every job"""
        if not self.jobs:
            return []
        cv2, np = self.cv2, self.np
        with tempfile.TemporaryDirectory(prefix='swap-mesh-') as tmp:
            q, o = Path(tmp) / 'jobs.json', Path(tmp) / 'out.json'
            q.write_text(json.dumps([{k: job[k] for k in ('clip', 'times', 'slots', 'bones')} for job in self.jobs]))
            native = ['arch', '-arm64'] if platform.system() == 'Darwin' and Path('/opt/homebrew').exists() else []
            r = subprocess.run([*native, 'node', str(Path(__file__).resolve().parent / 'swap_mesh_dump.mjs'), str(self.f), str(q), str(o)], capture_output=True, text=True, timeout=120)
            if r.returncode:
                raise RuntimeError('swap_mesh_dump.mjs: ' + r.stderr.strip()[-300:])
            dump = json.loads(o.read_text())
        n = int(2 * self.REACH / self.CELL)
        yy, xx = np.mgrid[:n, :n]
        away = np.hypot(xx + 0.5 - n / 2, yy + 0.5 - n / 2)
        ray = np.arange(0, n / 2 - 1)
        turn = np.radians(np.arange(0, 360, 6))[:, None]
        ry, rx = np.floor(n / 2 + np.sin(turn) * ray).astype(int), np.floor(n / 2 + np.cos(turn) * ray).astype(int)
        seen, out = {}, []
        for job, rows in zip(self.jobs, dump['jobs']):
            worst = {'bend': (0.0, job['t0']), 'thick': (9.0, job['t0']), 'cover': (1.0, job['t0']), 'piece': (1.0, job['t0'])}
            missing = None
            for t, row in zip(job['times'], rows):
                b = row['bones']
                off = min(abs((b[job['bone']][2] - b[other][2] - deg + 180) % 360 - 180) for deg, other in job['bends'])
                worst['bend'] = max(worst['bend'], (off, t))
                got = {name: v for name, v in row['slots'].values() if v}
                if set(got) != {job['upper'], job['shown']}:
                    missing = missing or f'{sorted(map(str, got))} is up at {t:.3f} s'
                    continue
                o = np.array(b[job['bone']][:2])
                rel = np.concatenate([(np.array(got[k]).reshape(-1, 2) - o).ravel() for k in (job['upper'], job['shown'])])
                key = job['upper'], job['shown'], np.round(rel).astype(int).tobytes()      # the same shape to a unit: measured once
                if key not in seen:
                    pair = [self.shape(k, dump['mesh'][k], got[k], o) for k in (job['upper'], job['shown'])]
                    # half a limb's width = the largest disc that fits into the drawing near the joint
                    half = min(float(cv2.distanceTransform(m, cv2.DIST_L2, 5)[away * self.CELL < 110].max()) for m in pair)
                    both = pair[0] | pair[1]
                    on = both[ry, rx] > 0
                    reach = np.where(on.all(1), len(ray), on.argmin(1))
                    thick = float((reach[:30] + reach[30:]).min()) / max(2 * half, 1e-6)
                    disc = away <= 0.5 * half
                    parts = cv2.connectedComponentsWithStats(both, connectivity=8)[2][1:, 4]
                    seen[key] = thick, float(both[disc].mean()) if disc.any() else 0.0, float(parts.max() / parts.sum())
                for k, v in zip(('thick', 'cover', 'piece'), seen[key]):
                    worst[k] = min(worst[k], (v, t))
            wrong = [missing] if missing else []
            if worst['bend'][0] > MESH_BEND:
                wrong.append(f"{worst['bend'][0]:.0f} deg off the painted bend at {worst['bend'][1]:.3f} s (limit {MESH_BEND:.0f})")
            if worst['thick'][0] < MESH_THICK:
                wrong.append(f"only {worst['thick'][0]:.2f} of the limb's width at the joint at {worst['thick'][1]:.3f} s (limit {MESH_THICK})")
            if worst['cover'][0] < 0.995:
                wrong.append(f"a gap round the joint at {worst['cover'][1]:.3f} s")
            if worst['piece'][0] < 0.995:
                wrong.append(f"the arm is in pieces at {worst['piece'][1]:.3f} s")
            text = f"{worst['bend'][0]:.0f} deg off the painted bend at most, {worst['thick'][0]:.2f} of the limb's width at the joint at least"
            out.append(('FAIL' if wrong else 'INFO', f"{job['clip']}: {job['bone']} mesh pair {job['upper']} + {job['shown']}, {job['t0']:.3f}-{job['t1']:.3f} s: "
                        + ('; '.join(wrong) + ' - ' if wrong else '') + text))
        return out


#: of a hinged piece's half width: how near to the joint its outline may come at its round end, and how unlike the two may be
CAP = 0.75


def check(f, j, tol, hinged=(), mesh=()):
    setup = {s['name']: s.get('attachment') for s in j['slots']}
    bone_of = {s['name']: s['bone'] for s in j['slots']}
    parent = {b['name']: b.get('parent') for b in j['bones']}
    ik_bones = {}
    for c in j.get('ik', []):
        for b in c.get('bones', []):
            ik_bones.setdefault(b, []).append(c['name'])
    out, pieces, arm = [], None, None
    for name, an in j['animations'].items():
        slots = an.get('slots', {})
        dur = 0.0
        for grp in (an.get('bones', {}), slots):
            for tl in grp.values():
                for keys in tl.values():
                    if isinstance(keys, list) and keys:
                        dur = max(dur, keys[-1].get('time', 0))
        # spans per slot where a non-setup drawing is up
        spans = {}
        for sn, tl in slots.items():
            keys = tl.get('attachment')
            if not keys:
                continue
            # one span per swap drawing: a run of the same non-setup drawing (rest -> mid -> raised
            # are three drawings, each held at its own bend)
            start, cur_name = None, None
            for k in sorted(keys, key=lambda k: k.get('time', 0)):
                nm, tk = k.get('name'), k.get('time', 0)
                if start is not None and nm != cur_name:
                    spans.setdefault(sn, []).append((start, tk, cur_name)); start = None
                if nm is not None and nm != setup.get(sn) and start is None:
                    start, cur_name = tk, nm
            if start is not None:
                spans.setdefault(sn, []).append((start, max(dur, start), cur_name))
        swapped_bones = {}
        for sn, ss in spans.items():
            for s in ss:
                swapped_bones.setdefault(bone_of[sn], []).append(s)
        ik_mix = {c: m[-1].get('mix', 1) if m else 1 for c, m in an.get('ik', {}).items()}
        for bone, ss in swapped_bones.items():
            par = parent.get(bone)
            if not par or par not in swapped_bones or not LIMB.search(par):
                continue
            keys = an.get('bones', {}).get(bone, {}).get('rotate', [])
            for (t0, t1, shown) in ss:
                # the parent's drawing must be swapped over this same stretch
                ov = [(max(t0, p0), min(t1, p1), up) for p0, p1, up in swapped_bones[par] if min(t1, p1) > max(t0, p0)]
                for a0, a1, upper in ov:
                    ik = [c for c in ik_bones.get(bone, []) + ik_bones.get(par, []) if ik_mix.get(c, next((x.get('mix', 1) for x in j.get('ik', []) if x['name'] == c), 1)) > 0]
                    if ik:
                        out.append(('WARN', f'{name}: {bone} {a0:.3f}-{a1:.3f} s IK {ik} drives it (keys not readable)'))
                        continue
                    n = max(2, int((a1 - a0) * 120))
                    ts = [a0 + (a1 - a0) * i / n for i in range(n)]
                    vs = [rotate_at(keys, t) for t in ts]
                    hold = sorted(vs)[len(vs) // 2]
                    wrap = lambda d: abs((d + 180) % 360 - 180)   # 0 / 360 / -360 are the same bend
                    worst = max(range(len(vs)), key=lambda i: wrap(vs[i] - hold))
                    dev = wrap(vs[worst] - hold)
                    if dev > tol and any(upper in h.get('parent', []) and shown in h.get('child', []) for h in hinged):
                        try:
                            pieces = pieces or Pieces(f, j)
                            wrong, text = pieces.hinge(bone, upper, shown, vs)
                            out.append(('FAIL' if wrong else 'INFO', f'{name}: {bone} (child of {par}) hinged pair {upper} + {shown}, {a0:.3f}-{a1:.3f} s: '
                                        + ('; '.join(wrong) + ' - ' if wrong else '') + text))
                        except Exception as error:
                            out.append(('FAIL', f'{name}: {bone} (child of {par}) is declared hinged and cannot be measured: {error}'))
                    elif dev > tol and any(upper in m.get('parent', []) and shown in m.get('child', []) for m in mesh):
                        try:
                            arm = arm or MeshArm(f, j)
                            arm.add(name, bone, upper, shown, a0, a1)
                        except Exception as error:
                            out.append(('FAIL', f'{name}: {bone} (child of {par}) is declared a mesh pair and cannot be measured: {error}'))
                    elif dev > tol:
                        out.append(('FAIL', f'{name}: {bone} (child of {par}) {dev:.0f} deg off its hold {hold:.0f} at {ts[worst]:.3f} s '
                                            f'while the swap drawing is up ({a0:.3f}-{a1:.3f} s)'))
    if arm:
        try:
            out += arm.run()
        except Exception as error:
            out += [('FAIL', f"{job['clip']}: {job['bone']} is declared a mesh pair and cannot be measured: {error}") for job in arm.jobs]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('paths', nargs='+'); ap.add_argument('--tol', type=float, default=20.0); ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    results, seen = [], 0
    overrides = {}
    for p in a.paths:
        o = Path(p) / 'design' / 'swap_pose_overrides.json'
        if Path(p).is_dir() and o.exists():
            for rel, v in json.loads(o.read_text()).items():
                overrides[str((Path(p) / rel).resolve())] = v
    for f, j in skeletons(a.paths):
        seen += 1
        ov = overrides.get(str(Path(f).resolve()), {})
        for lvl, msg in check(f, j, a.tol, ov.get('hinged', []), ov.get('mesh', [])):
            clip = msg.split(':', 1)[0]
            if lvl == 'FAIL' and clip in ov.get('clips', []):
                lvl, msg = 'INFO', msg + f' - not shown in game: {ov.get("why", "")}'
            results.append({'level': lvl, 'file': str(f), 'detail': msg})
    if a.json:
        print(json.dumps({'skeletons': seen, 'results': results}, ensure_ascii=False))
    else:
        for r in results:
            print(r['level'], r['file'], r['detail'])
        print(f'{seen} skeleton(s); {sum(r["level"] == "FAIL" for r in results)} FAIL, {sum(r["level"] == "WARN" for r in results)} WARN, '
              f'{sum(r["level"] == "INFO" for r in results)} INFO (declared hand-drawn, hinged or mesh)')
    if not seen:
        return 2
    return 1 if any(r['level'] == 'FAIL' for r in results) else 0


if __name__ == '__main__':
    sys.exit(main())
