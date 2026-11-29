"""Bigger, clearer acting for the mummy cat (review: "Symbols could use some better animations as well as the
character"). The reaction moves read as nearly the same pose on contact sheets; this widens them.

    python design/amplify_mummy_acting.py

Always starts from the copy kept the first time (design/source/mummyCat_preamp.json), so re-running does not
compound. For the reaction / celebration moves only:
  rotations x1.35, translations x1.3 (the jump, the hip sway), squash & stretch (scale off 1) x1.8;
  Bezier handles are scaled with their values so every ease keeps its shape.
Limits: forearm and shin stay within 100 deg of straight (the weighted mesh folds over past ~110).
Afterwards re-bake the bandage cloth (the anchors move differently): tools/blender-fx/cloth/ sample -> bake -> write.
"""
import json, shutil
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SK = APP / 'static/assets/spines/mummyCat/mummyCat.json'
KEEP = APP / 'design/source/mummyCat_preamp.json'
MOVES = {'cheer', 'laugh', 'flex', 'fistPump', 'clap', 'egypt', 'dance', 'dance2', 'wave', 'shock', 'jolt',
         'disappoint', 'sigh', 'throw', 'point', 'pointLoop', 'anticipate', 'nod', 'peek'}
ROT, MOVE, SQUASH = 1.35, 1.3, 1.8
FOLD_LIMIT = 100.0
FOLDING = ('foreArmL', 'foreArmR', 'shinL', 'shinR')
# moves whose arms already fold to ~110 deg through IK: their arms keep the original reach, the body still widens
ARMS_AS_IS = {'laugh', 'clap', 'anticipate'}
ARM_BONES = ('clav', 'upperArm', 'foreArm', 'hand', 'ik-hand', 'elbow')

if not KEEP.exists(): shutil.copy2(SK, KEEP)
base = json.loads(KEEP.read_text(encoding='utf-8'))
cur = json.loads(SK.read_text(encoding='utf-8'))
setup = {b['name']: b for b in base['bones']}


def scale_keys(keys, fn, fields):
    for k in keys:
        for i, f in enumerate(fields):
            if f in k: k[f] = fn(k[f])
        c = k.get('curve')
        if isinstance(c, list):                    # per channel: cx1, cy1, cx2, cy2
            for ch in range(len(c) // 4):
                c[ch * 4 + 1] = fn(c[ch * 4 + 1]); c[ch * 4 + 3] = fn(c[ch * 4 + 3])


report = {}
for name in MOVES:
    anim = base['animations'].get(name)
    if not anim: continue
    peak = 0.0
    for bone, tl in anim.get('bones', {}).items():
        if bone.startswith('flow_'): continue
        if name in ARMS_AS_IS and bone.startswith(ARM_BONES): continue
        for kind, keys in tl.items():
            if kind == 'rotate':
                rest = setup.get(bone, {}).get('rotation', 0.0)
                def rot(v, rest=rest, bone=bone):
                    v = v * ROT
                    if bone in FOLDING:
                        v = max(-FOLD_LIMIT - rest, min(FOLD_LIMIT - rest, v))
                    return v
                scale_keys(keys, rot, ['value'])
            elif kind in ('translate', 'translatex', 'translatey'):
                scale_keys(keys, lambda v: v * MOVE, ['value', 'x', 'y'])
            elif kind in ('scale', 'scalex', 'scaley'):
                scale_keys(keys, lambda v: 1 + (v - 1) * SQUASH, ['value', 'x', 'y'])
    cur['animations'][name]['bones'] = {**cur['animations'][name].get('bones', {}),
                                        **{b: t for b, t in anim['bones'].items() if not b.startswith('flow_')}}
    report[name] = len(anim.get('bones', {}))
SK.write_text(json.dumps(cur, separators=(',', ':')), encoding='utf-8')
print('amplified', len(report), 'moves:', ', '.join(sorted(report)))
