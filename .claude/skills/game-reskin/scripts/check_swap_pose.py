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
"""
import argparse, json, re, sys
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


def check(f, j, tol):
    setup = {s['name']: s.get('attachment') for s in j['slots']}
    bone_of = {s['name']: s['bone'] for s in j['slots']}
    parent = {b['name']: b.get('parent') for b in j['bones']}
    ik_bones = {}
    for c in j.get('ik', []):
        for b in c.get('bones', []):
            ik_bones.setdefault(b, []).append(c['name'])
    out = []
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
                    spans.setdefault(sn, []).append((start, tk)); start = None
                if nm is not None and nm != setup.get(sn) and start is None:
                    start, cur_name = tk, nm
            if start is not None:
                spans.setdefault(sn, []).append((start, max(dur, start)))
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
            for (t0, t1) in ss:
                # the parent's drawing must be swapped over this same stretch
                ov = [(max(t0, p0), min(t1, p1)) for p0, p1 in swapped_bones[par] if min(t1, p1) > max(t0, p0)]
                for a0, a1 in ov:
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
                    if dev > tol:
                        out.append(('FAIL', f'{name}: {bone} (child of {par}) {dev:.0f} deg off its hold {hold:.0f} at {ts[worst]:.3f} s '
                                            f'while the swap drawing is up ({a0:.3f}-{a1:.3f} s)'))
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
        for lvl, msg in check(f, j, a.tol):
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
              f'{sum(r["level"] == "INFO" for r in results)} INFO (declared hand-drawn)')
    if not seen:
        return 2
    return 1 if any(r['level'] == 'FAIL' for r in results) else 0


if __name__ == '__main__':
    sys.exit(main())
