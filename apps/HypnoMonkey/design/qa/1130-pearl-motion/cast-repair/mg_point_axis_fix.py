#!/usr/bin/env python3
"""MG far pointing hand: bake the drawn-axis correction into hand_l_point (pure source art, no bone change).
Method adapted from StaticShift slim_far_wrist.py (POINT_TURN step): the drawing is turned about the wristL joint
inside the same 1024x1536 canvas, so the attachment geometry/joints are untouched and gaze.handTilt stays 0.
The forearm/cuff is NOT warped: measured in forearm space the turned hand is centred on the forearm axis
(V -37..37 at the cuff, same as the cuff) so no taper is needed; the cuff stays as drawn.
Usage: python3 mg_point_axis_fix.py [--src DIR] [--out DIR] [--turn DEG]   (writes only --out, default ./staged/mg)
"""
import json, os, argparse, hashlib
from PIL import Image
ap = argparse.ArgumentParser()
ap.add_argument('--src', default='../../../cast_mg')
ap.add_argument('--out', default='staged/mg')
ap.add_argument('--turn', type=float, default=30.0, help='PIL sense: positive = counter-clockwise on screen (checker-verified; rig frames, not the rest-pose picture, decide)')
A = ap.parse_args()
J = json.load(open(f'{A.src}/joints.json'))
W = (J['wristL']['x'], J['wristL']['y'])
os.makedirs(f'{A.out}/layers', exist_ok=True)
im = Image.open(f'{A.src}/layers/hand_l_point.png').convert('RGBA')
out = im.rotate(A.turn, resample=Image.BICUBIC, center=W)
assert out.size == (1024, 1536)
out.save(f'{A.out}/layers/hand_l_point.png')
json.dump({'turn': A.turn, 'center': W, 'source_sha1': hashlib.sha1(open(f'{A.src}/layers/hand_l_point.png','rb').read()).hexdigest()},
          open(f'{A.out}/written.json', 'w'), indent=1)
print('wrote', f'{A.out}/layers/hand_l_point.png', 'turn', A.turn)
