"""Widen a mascot's reaction moves (review: "Symbols could use some better animations as well as the character";
on contact sheets the moves read as nearly the same pose). Shared; each game keeps a JSON config.

    python tools/blender-fx/amplify_acting.py <config.json>

config (paths relative to the config file):
  skeleton     the Spine json to change             keep   the untouched copy, made on the first run; every run
                                                            starts from it, so re-running does not compound
  moves        animation names to widen (reactions / celebrations; leave idle and its variations alone)
  rot / move / squash   factors for rotations, translations and scale-off-1 (defaults 1.35 / 1.3 / 1.8)
  arms_as_is   moves whose arms already fold to ~110 deg through IK: arms keep their reach, the body still widens
  skip_bones   bones never touched (baked secondary motion such as Volt's hair follow-through, cloth chains)
  fold_bones / fold_limit   bones kept within that many degrees of straight (default forearms and shins, 100)
Bezier handles are scaled with their values, so every ease keeps its shape. Check the folds afterwards with a
contact sheet or spine-core (a weighted mesh turns inside out past ~110 deg), and re-bake anything driven by
the body motion (Mummy's bandage cloth: tools/blender-fx/cloth).
"""
import json, shutil, sys
from pathlib import Path

ARM_BONES = ('clav', 'upperArm', 'foreArm', 'hand', 'ik-hand', 'elbow')


def scale_keys(keys, fn, fields):
    for k in keys:
        for f in fields:
            if f in k: k[f] = fn(k[f])
        c = k.get('curve')
        if isinstance(c, list):
            for ch in range(len(c) // 4):
                c[ch * 4 + 1] = fn(c[ch * 4 + 1]); c[ch * 4 + 3] = fn(c[ch * 4 + 3])


def main():
    cfg_path = Path(sys.argv[1]).resolve(); cfg = json.loads(cfg_path.read_text(encoding='utf-8')); base_dir = cfg_path.parent
    sk, keep = (base_dir / cfg['skeleton']).resolve(), (base_dir / cfg['keep']).resolve()
    keep.parent.mkdir(parents=True, exist_ok=True)
    if not keep.exists(): shutil.copy2(sk, keep)
    base = json.loads(keep.read_text(encoding='utf-8')); cur = json.loads(sk.read_text(encoding='utf-8'))
    setup = {b['name']: b for b in base['bones']}
    ROT, MOVE, SQUASH = cfg.get('rot', 1.35), cfg.get('move', 1.3), cfg.get('squash', 1.8)
    fold, limit = tuple(cfg.get('fold_bones', ['foreArmL', 'foreArmR', 'shinL', 'shinR'])), cfg.get('fold_limit', 100.0)
    arms_as_is, skip = set(cfg.get('arms_as_is', [])), tuple(cfg.get('skip_bones', [])) + ('flow_',)
    done = []
    for name in cfg['moves']:
        anim = base['animations'].get(name)
        if not anim or name not in cur['animations']: continue
        for bone, tl in anim.get('bones', {}).items():
            if bone.startswith(skip) or (name in arms_as_is and bone.startswith(ARM_BONES)): continue
            for kind, keys in tl.items():
                if kind == 'rotate':
                    rest = setup.get(bone, {}).get('rotation', 0.0)
                    def rot(v, rest=rest, bone=bone):
                        v = v * ROT
                        return max(-limit - rest, min(limit - rest, v)) if bone in fold else v
                    scale_keys(keys, rot, ['value'])
                elif kind in ('translate', 'translatex', 'translatey'):
                    scale_keys(keys, lambda v: v * MOVE, ['value', 'x', 'y'])
                elif kind in ('scale', 'scalex', 'scaley'):
                    scale_keys(keys, lambda v: 1 + (v - 1) * SQUASH, ['value', 'x', 'y'])
        # body timelines from the widened copy; anything this tool skips (baked hair, cloth) stays as it is now
        bones = dict(cur['animations'][name].get('bones', {}))
        for bone, tl in anim.get('bones', {}).items():
            if not bone.startswith(skip): bones[bone] = tl
        cur['animations'][name]['bones'] = bones
        done.append(name)
    sk.write_text(json.dumps(cur, separators=(',', ':')), encoding='utf-8')
    print('amplified', len(done), 'moves:', ', '.join(done))


main()
