#!/usr/bin/env python3
"""Clear the detached fur specks inside the crotch gap of both thigh layers, MG and FG (2026-11-26).

The new spin crouch ('ready', sumo_add_ready.py) spreads the thighs; at its lowest a few 1-3 px fur tips that float just
off each thigh's INNER edge (hidden under the other thigh and the mawashi at rest) showed as dark dots between the legs
(design/qa/review_1126b/ready/ready_mg_legs3x.jpg). Only components that are detached from the thigh (8-connected, alpha
> 8, at most MAX_PX pixels, more than 1 px from the thigh body) and lie in the crotch zone are removed; the outer fur
fringe is untouched. Applied identically to the source layer, the Spine image and the runtime crop (they are equal pixel
for pixel); crops.json, the rig and the baked motion do not change.

    /Applications/anaconda3/bin/python3 design/sumo_crotch_specks_1126.py [--dry-run | --check]
The build runs --check (package.json): a rebuild of the cast from its delivery folders brings the specks back.
"""
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

APP = Path(__file__).resolve().parents[1]
MAX_PX = 15
ZONE_X, ZONE_UP, ZONE_DOWN = 120, 70, 170   # around the mawashi's bottom tip, in layer px
LAYERS = ['leg_front_upper', 'leg_back_upper']


def main():
    check = '--check' in sys.argv     # build gate: fail when a rebuild brought specks back
    dry = '--dry-run' in sys.argv or check
    stamp = time.strftime('%Y%m%d-%H%M%S')
    backup = APP / 'design/_cast_backups' / f'crotch_specks_{stamp}'
    report = {}
    for cast in ('mg', 'fg'):
        base = APP / 'design/sumo_cast' / cast
        crops = json.loads((base / 'crops.json').read_text())
        pel = np.asarray(Image.open(base / 'layers/pelvis.png').convert('RGBA'))[..., 3] > 8
        ys, xs = np.nonzero(pel)
        tip_y = int(ys.max()); tip_x = int(xs[ys == tip_y].mean())
        for name in LAYERS:
            paths = {'layer': base / 'layers' / f'{name}.png', 'spine': base / f'{cast}_spine/images/{name}.png',
                     'runtime': APP / f'static/assets/sumoCast/{cast}/{name}.png'}
            L = np.asarray(Image.open(paths['layer']).convert('RGBA')).copy()
            S = np.asarray(Image.open(paths['spine']).convert('RGBA')).copy()
            R = np.asarray(Image.open(paths['runtime']).convert('RGBA')).copy()
            x0, y0, x1, y1 = crops[name]
            assert np.array_equal(L, S), f'{cast} {name}: spine image differs from the layer'
            assert np.array_equal(R, L[y0:y1, x0:x1]), f'{cast} {name}: runtime crop differs from the layer'
            al = L[..., 3] > 8
            lab, n = ndi.label(al, structure=np.ones((3, 3)))
            sizes = ndi.sum(al, lab, range(1, n + 1))
            main_id = 1 + int(np.argmax(sizes))
            near_main = ndi.binary_dilation(lab == main_id, iterations=1)
            yy, xx = np.mgrid[0:al.shape[0], 0:al.shape[1]]
            zone = (abs(xx - tip_x) <= ZONE_X) & (yy >= tip_y - ZONE_UP) & (yy <= tip_y + ZONE_DOWN)
            kill = np.zeros_like(al)
            removed = []
            for i, s in enumerate(sizes, start=1):
                if i == main_id or s > MAX_PX:
                    continue
                m = lab == i
                if (m & zone).any() and not (m & near_main).any():
                    kill |= m
                    ys_, xs_ = np.nonzero(m)
                    removed.append([int(s), int(xs_.mean()), int(ys_.mean())])
            report[f'{cast}/{name}'] = {'crotch_tip': [tip_x, tip_y], 'removed': removed, 'px': int(kill.sum())}
            if dry or not kill.any():
                continue
            for key, p in paths.items():
                dst = backup / cast / key / p.name
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, dst)
            L[kill] = 0
            Image.fromarray(L).save(paths['layer'])
            Image.fromarray(L).save(paths['spine'])
            Image.fromarray(L[y0:y1, x0:x1].copy()).save(paths['runtime'])
    if check:
        found = {k: v['px'] for k, v in report.items() if v['removed']}
        print('crotch specks', 'none' if not found else f'FOUND {found}: run design/sumo_crotch_specks_1126.py')
        if found:
            raise SystemExit(1)
        return
    print(json.dumps(report, indent=1))
    if not dry:
        (APP / 'design/qa/review_1126b/crotch_specks_report.json').write_text(json.dumps(report, indent=1))
        print('backup', backup)


if __name__ == '__main__':
    main()
