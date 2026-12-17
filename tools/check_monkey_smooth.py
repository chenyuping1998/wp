"""Smoothness check for monkey_moves.py's moves (and any listed): sampled at 60 fps.

    python tools/check_monkey_smooth.py <monkey.json> [anim ...]

Flags: a one-shot that does not start AND end at the setup pose (it would pop when mixed), a loop whose end does not
meet its start (value and speed), and jerks — a frame where the speed changes more than a channel ever needs to
(rotate > 1.2 deg/frame^2, translate > 1.5 units/frame^2) — the "keyframe snaps" reviewers see as clunky.
"""
import json, sys

path = sys.argv[1]; want = sys.argv[2:] or ['look_around', 'weight_shift', 'anticipate', 'disappoint', 'groove', 'chuckle', 'cast', 'laugh', 'jump_fist', 'proud', 'rub_hands', 'proud_nod', 'stretch', 'check_flask', 'disco_point', 'headbang', 'dj_drop', 'shoulder_bounce']
LOOPS = {'anticipate'}
j = json.load(open(path, encoding='utf-8'))
LIM = {'rotate': 1.2, 'translate': 1.5, 'scale': 0.004}
# Full-body actions (jumps, big laughs) are held to the rig's own cheer instead: its peaks are rotate 3.9, translate 6.6
# deg|units/frame^2 (measured 2026-11-15). Idle breaks and nods stay on the strict limits above.
ACTION = {'jump_fist', 'laugh', 'proud', 'rub_hands', 'cast', 'groove', 'disco_point', 'headbang', 'dj_drop'}
LIM_ACTION = {'rotate': 4.0, 'translate': 6.6, 'scale': 0.008}
bad = 0
for name in want:
    a = j['animations'].get(name)
    if not a: continue
    worst = {}
    for bone, tls in a.get('bones', {}).items():
        for kind, keys in tls.items():
            def val(t, keys=keys, kind=kind):
                if kind == 'rotate': get = lambda k: (k.get('value', 0),)
                elif kind == 'scale': get = lambda k: (k.get('x', 1), k.get('y', 1))
                else: get = lambda k: (k.get('x', 0), k.get('y', 0))
                if t <= keys[0].get('time', 0): return get(keys[0])
                for k0, k1 in zip(keys, keys[1:]):
                    t0, t1 = k0.get('time', 0), k1.get('time', 0)
                    if t <= t1:
                        u = (t - t0) / (t1 - t0) if t1 > t0 else 1
                        return tuple(a_ + (b_ - a_) * u for a_, b_ in zip(get(k0), get(k1)))
                return get(keys[-1])
            D = keys[-1].get('time', 0); n = int(D * 60)
            vs = [val(i / 60) for i in range(n + 1)]
            rest = (1, 1) if kind == 'scale' else (0,) * len(vs[0])
            if name not in LOOPS:
                for end in (vs[0], vs[-1]):
                    if max(abs(e - r) for e, r in zip(end, rest)) > (0.002 if kind == 'scale' else 0.05):
                        print(f'POP   {name} {bone}.{kind} does not rest at an end: {end}'); bad += 1
            else:
                if max(abs(a_ - b_) for a_, b_ in zip(vs[0], vs[-1])) > (0.002 if kind == 'scale' else 0.1):
                    print(f'SEAM  {name} {bone}.{kind}: {vs[0]} vs {vs[-1]}'); bad += 1
            # jitter: a channel reversing direction more than 6 times a second with real amplitude
            vel = [vs[i + 1][0] - vs[i][0] for i in range(len(vs) - 1)]
            flips = sum(1 for i in range(1, len(vel)) if vel[i] * vel[i - 1] < 0 and abs(vel[i]) + abs(vel[i - 1]) > (0.0008 if kind == 'scale' else 0.12))
            if D > 0 and flips / D > 6 and name not in LOOPS:
                print(f'JITTER {name} {bone}.{kind}: {flips / D:.1f} reversals/s'); bad += 1
            acc = 0
            for i in range(1, len(vs) - 1):
                acc = max(acc, max(abs(vs[i + 1][c] - 2 * vs[i][c] + vs[i - 1][c]) for c in range(len(vs[0]))))
            worst[f'{bone}.{kind}'] = round(acc, 3)
            if acc > (LIM_ACTION if name in ACTION else LIM)[kind]:
                print(f'JERK  {name} {bone}.{kind}: {acc:.2f}/frame^2'); bad += 1
    print(f'{name:13s} worst accel ' + ', '.join(f'{k} {v}' for k, v in sorted(worst.items(), key=lambda kv: -kv[1])[:3]))
print('SMOOTH OK' if not bad else f'{bad} problem(s)')
