"""Writes the Blender bandage cloth (bake_flow.py) into the skeleton as one `flow_<animation>` per body
animation: translate timelines on the flow_*_0..5 bones. The game plays it on track 1 alongside the body
animation on track 0 (Mascot.svelte), crossfading as the body changes, so the bandages are thrown by THAT move.

    python tools/blender-fx/cloth/write_flow.py <offsets.json> <skeleton.json>

Re-runnable: earlier flow_<animation> entries are replaced; bandage_flow (the hand-keyed loop) is kept as the
fallback. Re-run sample_anchors -> bake_flow -> write_flow after the skeleton is rebuilt or reinstalled.

  loops     the last of the three simulated cycles; its last few frames are eased into its first so it wraps.
  one-shots the 0.5 s idle lead-in is dropped; the clip is as long as the body move.
  ambient   idle and the one-shots also carry the hand-keyed breeze (bandage_flow), so a quiet move is not dead
            cloth; the other loops (dance, anticipate, pointLoop) have their own beat and get none.
"""
import json, sys

OFFSETS, SKELETON = sys.argv[1], sys.argv[2]
KEY_FPS = 15
AMBIENT = {'idle': 1.0}
AMBIENT_ONESHOT = 0.6
NO_AMBIENT = {'dance', 'dance2', 'anticipate', 'pointLoop'}
SEAM = 6

baked = json.load(open(OFFSETS, encoding='utf-8'))
sk = json.load(open(SKELETON, encoding='utf-8'))
anims = sk['animations']
breeze = anims['bandage_flow']['bones']
breeze_len = max(k['time'] for t in breeze.values() for k in t['translate'])


def breeze_at(bone, t):
    keys = breeze.get(bone, {}).get('translate')
    if not keys: return 0.0, 0.0
    t %= breeze_len
    for a, b in zip(keys, keys[1:]):
        if a.get('time', 0) <= t <= b['time']:
            u = (t - a.get('time', 0)) / max(1e-6, b['time'] - a.get('time', 0))
            return a.get('x', 0) + (b.get('x', 0) - a.get('x', 0)) * u, a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * u
    return keys[-1].get('x', 0), keys[-1].get('y', 0)


fps = baked['fps']; lead = round(baked['lead'] * fps)
for name in [n for n in anims if n.startswith('flow_') and n[5:] in baked['animations']]: del anims[name]
for name, entry in baked['animations'].items():
    loop, duration = entry['loop'], entry['duration']
    n = round(duration * fps)
    bones = {}
    for anchor, frames in entry['offsets'].items():
        chain = anchor[:-len('_anchor')]
        clip = frames[2 * n: 3 * n + 1] if loop else frames[lead: lead + n + 1]
        if loop:                                            # ease the tail into the head so the loop wraps
            clip = [list(f) for f in clip]
            for k in range(SEAM):
                w = (k + 1) / (SEAM + 1); i = len(clip) - SEAM - 1 + k
                clip[i] = [a * (1 - w) + b * w for a, b in zip(clip[i], clip[0])]
            clip[-1] = list(clip[0])
        amp = AMBIENT.get(name, 0.0 if name in NO_AMBIENT else AMBIENT_ONESHOT)
        step = fps // KEY_FPS
        idx = list(range(0, len(clip), step))
        if idx[-1] != len(clip) - 1: idx.append(len(clip) - 1)
        for b in range(6):
            bone = f'{chain}_{b}'; keys = []
            for i in idx:
                t = i / fps; bx, by = breeze_at(bone, t)
                keys.append({'time': round(t, 4), 'x': round(clip[i][b * 2] + amp * bx, 1), 'y': round(clip[i][b * 2 + 1] + amp * by, 1)})
            if max(abs(k['x']) + abs(k['y']) for k in keys) < 0.05: continue
            for k in keys:
                if k['time'] == 0: del k['time']
            bones[bone] = {'translate': keys}
    anims[f'flow_{name}'] = {'bones': bones}
    print(f'flow_{name}', 'loop' if loop else 'once', len(bones), 'bones', len(idx), 'keys')
json.dump(sk, open(SKELETON, 'w', encoding='utf-8'), separators=(',', ':'))
