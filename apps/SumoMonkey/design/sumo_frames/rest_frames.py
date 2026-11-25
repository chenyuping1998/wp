"""Key 1 and key 8 of every action = the skeleton's own rest pose (frame-animation.md pit 11):
render the idle clip's first frame exactly as SumoFigure draws it, put it on magenta, split it on the
same canvas/anchor as the generated keys, scaled so its head matches f2's head width."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sumo_render_cast import render, images
HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'

def head_width(path):
    a = np.array(Image.open(path).convert('RGBA'))[:, :, 3] > 40
    ys = np.where(a.any(1))[0]; top = ys[0]
    rows = []
    for y in range(top + 120, top + 200):
        xs = np.where(a[y])[0]
        if len(xs): rows.append(xs[-1] - xs[0])
    return float(np.median(rows))

def rest_sheet(cast):
    data = json.load(open(APP / f'src/game/sumoMotion_{cast}.json'))
    tex = images(APP / f'static/assets/sumoCast/{cast}', data['names'])
    im = render(data, tex, 'idle', 0, size=(1200, 1300), scale=.62, origin=(600, 1240))
    sheet = Image.new('RGBA', im.size, (255, 0, 255, 255)); sheet.alpha_composite(im)
    p = HERE / f'_rest_{cast}.png'; sheet.convert('RGB').save(p); return p

if __name__ == '__main__':
    for d in sorted(p for p in HERE.iterdir() if p.is_dir()):
        cast = d.name.split('_')[0]
        meta = json.load(open(d / 'frames.json'))
        sheet = rest_sheet(cast)
        opts = ['--canvas', f"{meta['canvas'][0]}x{meta['canvas'][1]}", '--ground', str(meta['ground']), '--ax', str(meta['ax']), '--anchor', meta['anchor']]
        tmp = HERE / f'_tmp_{d.name}'
        subprocess.run([sys.executable, T, 'split', str(sheet), '1', '--out', str(tmp), '--prefix', 'r', '--start', '1', *opts], check=True, capture_output=True)
        k = head_width(d / 'f2.png') / head_width(tmp / 'r1.png')
        tmp2 = HERE / f'_tmp2_{d.name}'
        subprocess.run([sys.executable, T, 'split', str(sheet), '1', '--out', str(tmp2), '--prefix', 'r', '--start', '1', '--scale', f'{k:.4f}', *opts], check=True, capture_output=True)
        r = Image.open(tmp2 / 'r1.png')
        r.save(d / 'f1.png'); r.save(d / 'f8.png')
        meta['heights']['f1'] = meta['heights']['f8'] = json.load(open(tmp2 / 'frames.json'))['heights']['r1']
        json.dump(meta, open(d / 'frames.json', 'w'), indent=1)
        print(d.name, 'rest scale', round(k, 3), 'head f2', head_width(d / 'f2.png'), 'rest', head_width(tmp2 / 'r1.png'),
              'heads', {f: head_width(d / f'{f}.png') for f in ('f2', 'f3', 'f4', 'f5', 'f6', 'f7')})
