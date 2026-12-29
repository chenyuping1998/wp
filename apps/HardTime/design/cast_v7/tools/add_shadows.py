#!/usr/bin/env python3
"""Hard Time digger: the hands' contact shadows as their own slots (12-22). Runs after the kit (it rewrites digger/spine/digger.json):
  /Applications/anaconda3/bin/python3 -I tools/add_shadows.py
layers_extra/shadow_r.png / shadow_l.png lie just above the jacket (under the sleeves, forearms and hands) on the hand's own bone, with the
hand's own placement. crease_r.png is the dark of the crease between jacket and near sleeve, behind the jacket. Shown in idle only: elsewhere the hand leaves the jacket and a shadow would hang in the air."""
import json, shutil
from pathlib import Path
D = Path(__file__).resolve().parents[1] / 'digger'
SH = {'shadow_l': ('hand_l', 'hand_l_hip', 'torso', 1), 'shadow_r': ('hand_r', 'hand_r_pinch', 'torso', 1), 'crease_r': ('torso', 'torso', 'torso', 0)}   # placement from; drawn above (1) / below (0)
J = json.load(open(D / 'spine/digger.json')); att = J['skins'][0]['attachments']
J['slots'] = [s for s in J['slots'] if s['name'] not in SH]
bone = {s['name']: s['bone'] for s in J['slots']}
for n, (slot, hand, at, up) in SH.items():
    J['slots'].insert([s['name'] for s in J['slots']].index(at) + up, {'name': n, 'bone': bone[slot]}); att[n] = {n: dict(att[slot][hand])}; att[n][n].pop('path', None)
    J['animations']['idle'].setdefault('slots', {})[n] = {'attachment': [{'name': n}]}
    shutil.copyfile(D / f'layers_extra/{n}.png', D / f'spine/images/{n}.png')
json.dump(J, open(D / 'spine/digger.json', 'w'), ensure_ascii=False)
