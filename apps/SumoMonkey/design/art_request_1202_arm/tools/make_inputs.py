"""Build the Codex inputs: the punch hold frame (unmirrored, rig scale 1:1) on flat magenta, with the front arm cut as a
green hole from 40 % down the upper arm to the glove cuff. Writes inputs/<cast>-arm-input.png, inputs/<cast>-hole.npy,
inputs/<cast>-render.png (same frame, no hole) and inputs/<cast>-geom.json (window, frame, bone points in image px).
usage: python3 tools/make_inputs.py"""
import json, sys, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
from fast import load_layers, render
APP = '/Users/stone/stake-engine/wp-banandit/apps/SumoMonkey'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAG = (255, 0, 255)
CFG = {'mg': {'frame': 52, 'win': (-560, -1450, 976, -426)}, 'fg': {'frame': 50, 'win': (-560, -1460, 976, -436)}}
ARM = ('arm_front_upper', 'arm_front_lower')

def alpha_of(f, L, win, names):
    LL = {n: L[n].copy() for n in L}
    for n in LL:
        if n in names: LL[n][..., :3] = 1.0
        else: LL[n][..., 3] = 0
    im = np.asarray(render(f, LL, win, S=1.0, bg=(0, 0, 0))).astype(np.float32) / 255
    return im[..., 0]

for cast, c in CFG.items():
    L = load_layers(f'{APP}/design/sumo_cast/{cast}/layers')
    D = json.load(open(f'{HERE}/tools/{cast}_seqpunch_b.json')); f = D['frames'][c['frame']]
    win = c['win']
    full = np.asarray(render(f, L, win, S=1.0, bg=MAG))
    a_arm = alpha_of(f, L, win, ARM); a_fist = alpha_of(f, L, win, ('fist_front',))
    a_body = alpha_of(f, L, win, tuple(n for n in L if n not in ARM + ('fist_front',)))
    H, W = a_arm.shape
    def px(wx, wy): return np.array([wx - win[0], wy - win[1]])
    bu = f['bm']['upperArmF']; bf = f['bm']['foreArmF']
    S = px(bu[4], -bu[5]); E = px(bf[4], -bf[5])
    hand = f['bones']['handF']; Hn = px(hand[0], hand[1])
    u = (E - S) / np.linalg.norm(E - S); Lu = np.linalg.norm(E - S)
    yy, xx = np.mgrid[0:H, 0:W]
    t = (xx - S[0]) * u[0] + (yy - S[1]) * u[1]
    arm = a_arm > 0.02; fist = a_fist > 0.02; body_vis = (a_body > 0.02) & ~arm
    hole = ndi.binary_dilation(arm, iterations=22)
    hole &= t >= 0.40 * Lu
    hole &= ~fist
    hole &= ~ndi.binary_dilation(body_vis, iterations=2)
    hole = ndi.binary_opening(hole, iterations=2)
    lab, n = ndi.label(hole); sizes = ndi.sum(hole, lab, range(1, n + 1)); hole = lab == (1 + int(np.argmax(sizes)))
    inp = full.copy(); inp[hole] = (0, 255, 0)
    os.makedirs(f'{HERE}/inputs', exist_ok=True)
    Image.fromarray(inp).save(f'{HERE}/inputs/{cast}-arm-input.png')
    Image.fromarray(full).save(f'{HERE}/inputs/{cast}-render.png')
    np.save(f'{HERE}/inputs/{cast}-hole.npy', hole)
    json.dump({'frame': c['frame'], 'win': win, 'shoulder': S.tolist(), 'elbow': E.tolist(), 'hand': Hn.tolist(),
               'upper_len': Lu, 'bend': f['bones']['foreArmF'][2] - f['bones']['upperArmF'][2]}, open(f'{HERE}/inputs/{cast}-geom.json', 'w'), indent=1)
    print(cast, 'hole px', int(hole.sum()), 'S', S.round(), 'E', E.round(), 'hand', Hn.round())
