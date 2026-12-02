#!/usr/bin/env python3
"""Punch arm swap (2026-12-02, Stone 「相撲猴手臂形狀好像怪怪的」 → picked 「A 伸直時換圖」).

The front arm is drawn bent (MG elbow 112 deg, FG 102 deg; the upper-arm drawing carries the whole elbow mass and the
forearm is a short stub). The punch snaps the elbow open to 50 deg (MG) / 64 deg (FG) for ~0.43 s, so that elbow mass
hung under the forearm like a pouch. Fix: a second, hand-drawn punching arm (Codex, design/art_request_1202_arm/),
split by Claude into an upper and a lower part, shown only while the elbow is open in 'punch'.

    /Applications/anaconda3/bin/python3 design/sumo_add_punch_arm.py            # both casts, in place
    /Applications/anaconda3/bin/python3 design/sumo_add_punch_arm.py --check    # report only; exit 1 if missing/stale

What it writes (sumo_generate_motion.ts runs it after sumo_add_ready.py, so a regeneration keeps it):
- two slots right after arm_front_lower, with no setup attachment (hidden in every other clip):
  arm_front_upper_ext on upperArmF (region placed exactly like the weighted upper arm's binding: that mesh is rigid
  to upperArmF since 11-18) and arm_front_lower_ext on foreArmF (region placed exactly like arm_front_lower);
- animations.punch.slots: originals hidden and the ext parts shown from SWAP[cast][0] to SWAP[cast][1] — the moments
  the elbow crosses halfway between the rest drawing's bend and the punch drawing's bend (measured at 1/240 s on the
  rig; the open happens inside one 1/30 s step, the close over two);
- images: design/sumo_cast/<c>/layers_ext/*.png (full 1024x1536 canvas, same coordinates as layers/) → the Spine
  project images/ and the runtime crops static/assets/sumoCast/<c>/ + crops.json.
Bones, IK, the other slots, every other clip: untouched (asserted).
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

DESIGN = Path(__file__).resolve().parent
APP = DESIGN.parent
SWAP = {'mg': (0.325, 0.787), 'fg': (0.321, 0.804)}
EXT = (('arm_front_upper_ext', 'upperArmF', 'arm_front_upper'), ('arm_front_lower_ext', 'foreArmF', 'arm_front_lower'))


def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


def want_rig(rig, cast):
    """the rig with the ext slots / skin / punch keys applied (a deep copy)"""
    rig = json.loads(json.dumps(rig))
    binding = json.loads((DESIGN / 'sumo_cast' / cast / 'shoulder-region-binding.json').read_text())
    skin = next(s for s in rig['skins'] if s['name'] == 'default')['attachments']
    slots = [s for s in rig['slots'] if not s['name'].endswith('_ext')]
    at = [s['name'] for s in slots].index('arm_front_lower') + 1
    slots[at:at] = [{'name': n, 'bone': b} for n, b, _ in EXT]
    rig['slots'] = slots
    for n, _, src in EXT:
        geom = binding if src == 'arm_front_upper' else skin[src][src]
        skin[n] = {n: {k: geom[k] for k in ('x', 'y', 'rotation', 'width', 'height') if k in geom}}
    t0, t1 = SWAP[cast]
    keys = {}
    for n, _, src in EXT:
        keys[src] = {'attachment': [{'name': src}, {'time': t0, 'name': None}, {'time': t1, 'name': src}]}
        keys[n] = {'attachment': [{'name': None}, {'time': t0, 'name': n}, {'time': t1, 'name': None}]}
    rig['animations']['punch']['slots'] = keys
    return rig


def main():
    check = '--check' in sys.argv
    bad = False
    for cast in ('mg', 'fg'):
        spine = DESIGN / 'sumo_cast' / cast / f'{cast}_spine'
        p = spine / f'{cast}.json'
        rig = json.loads(p.read_text())
        ext_dir = DESIGN / 'sumo_cast' / cast / 'layers_ext'
        crops_p = DESIGN / 'sumo_cast' / cast / 'crops.json'
        crops = json.loads(crops_p.read_text())
        runtime = APP / 'static' / 'assets' / 'sumoCast' / cast
        want = want_rig(rig, cast)
        problems = []
        if json.dumps(want, sort_keys=True) != json.dumps(rig, sort_keys=True):
            problems.append('rig')
        boxes = {}
        for n, _, _ in EXT:
            src = ext_dir / f'{n}.png'
            if not src.exists():
                problems.append(f'no {src}')
                continue
            im = Image.open(src).convert('RGBA')
            assert im.size == (1024, 1536), (src, im.size)
            box = list(im.getchannel('A').getbbox())
            boxes[n] = box
            if crops.get(n) != box:
                problems.append(f'crops.json {n}')
            img = spine / 'images' / f'{n}.png'
            if not img.exists() or md5(img) != md5(src):
                problems.append(f'images/{n}.png')
            rt = runtime / f'{n}.png'
            if not rt.exists() or list(Image.open(rt).convert('RGBA').getdata()) != list(im.crop(box).getdata()):
                problems.append(f'runtime crop {n}')
        if check:
            print(cast, 'punch arm swap', 'present' if not problems else f'MISSING or stale: {problems}')
            bad |= bool(problems)
            continue
        if any(pr.startswith('no ') for pr in problems):
            raise SystemExit(f'{cast}: {problems}')
        # everything but the ext additions stays byte-identical
        strip = lambda r: {**r, 'slots': [s for s in r['slots'] if not s['name'].endswith('_ext')],
                           'skins': [{**s, 'attachments': {k: v for k, v in s['attachments'].items() if not k.endswith('_ext')}} for s in r['skins']],
                           'animations': {k: ({kk: vv for kk, vv in v.items() if kk != 'slots'} if k == 'punch' else v) for k, v in r['animations'].items()}}
        assert json.dumps(strip(rig), sort_keys=True) == json.dumps(strip(want), sort_keys=True), f'{cast}: other parts changed'
        p.write_text(json.dumps(want, indent=2))
        for n, _, _ in EXT:
            src = ext_dir / f'{n}.png'
            shutil.copyfile(src, spine / 'images' / f'{n}.png')
            Image.open(src).convert('RGBA').crop(boxes[n]).save(runtime / f'{n}.png')
            crops[n] = boxes[n]
        crops_p.write_text(json.dumps(crops))
        print(cast, 'punch arm swap written', SWAP[cast], boxes)
    if bad:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
