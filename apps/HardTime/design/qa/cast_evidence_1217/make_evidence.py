#!/usr/bin/env python3
"""Hard Time cast evidence for the Claude review pipeline (house-rules B18b), 2026-12-17.

The 12-07 recordings bound in qc-hub/claude-review/pipeline-media/hard-time.json lived in
/Users/stone/stake-engine/qa-1207-static-hardtime/cast/, a folder deleted some time between 12-13 and 12-17
(not in the 12-17 00:37 local snapshot). ship.sh's review gate then stops ("角色驗收缺少來源"). The rig and
playback code did not change; this remakes the evidence the same way and keeps it in the app so a scratch
cleanup cannot remove it again.

How it is made (matches the 12-07 frames: 536x960, flat grey 126, same framing; checked by diffing frame 1):
  design/cast_v6/sim.mjs     the game's own CastDirector (src/game/castDirector.ts) on the SHIPPED rig
                             static/assets/castLayers/v6/<who>/, reactions through director.react exactly as the
                             game sends them: win, winBig, wild (searchlight), trigger -> every clip of the rig
                             (prisoner nod/chuckle/look/celebrate, warden tap/point/look/celebrate) over the idle
  blink                      the game's schedule (src/game/spineCastFigure.ts): eyelid slot hidden except 0.12 s,
                             every 3-6 s (seeded here)
  design/cast_v6/render.py   Pixi-equivalent mesh render, in chunks (it keeps every frame of a call in memory)
  ffmpeg                     30 fps H.264

    /Applications/anaconda3/bin/python3 design/qa/cast_evidence_1217/make_evidence.py [prisoner warden]   (from wp/apps/HardTime)
then bind both (pipeline.py bind-media hard-time/<who> --path ... --clips ...) and run after-render.
"""
import json
import random
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

APP = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
FPS, DUR = 30, 18.0
# 12-23: the prisoner has seven clips (pick entrance, the flick that starts the win lines, the nod only when a light pays nothing)
EVENTS = {'prisoner': 'enter@0.4,win@2.8,winBig@4.8,nearMiss@7.4,wild@9.2,trigger@11.0,win@14.2,winBig@15.2',
          'warden': 'win@2.5,winBig@5.0,wild@8.0,trigger@10.0'}
# crop (rig px) and scale that reproduce the 12-07 evidence framing
VIEW = {'prisoner': ('67,122,1016,1821', 0.565), 'warden': ('-28,16,1044,1936', 0.5)}
CHUNK = 60


def blink_mask(times, seed):
    rng = random.Random(seed)
    windows, nxt = [], 3.0 + rng.random() * 3.0
    while nxt < DUR:
        windows.append((nxt, nxt + 0.12))
        nxt += 3.0 + rng.random() * 3.0
    return [any(a <= t < b for a, b in windows) for t in times]


def main():
    for who, (crop, scale) in VIEW.items():
        if sys.argv[1:] and who not in sys.argv[1:]:
            continue
        rig = APP / 'static/assets/castLayers/v6' / who
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            sim = tmp / 'sim.json'
            subprocess.run(['node', str(APP / 'design/cast_v6/sim.mjs'), str(rig), str(sim), '--fps', str(FPS), '--dur', str(DUR),
                            '--events', EVENTS[who], '--seed', '17'], check=True, cwd=APP, stdout=subprocess.DEVNULL)
            data = json.loads(sim.read_text())
            names = [h['name'] for h in data['header']]
            blink = names.index('blink')
            shown = blink_mask([f['t'] for f in data['frames']], 1217 if who == 'prisoner' else 1218)
            for f, on in zip(data['frames'], shown):
                if not on:
                    f['slots'][blink] = [-100000.0] * len(f['slots'][blink])
            frames_dir = tmp / 'frames'
            def draw(i):
                part = tmp / f'part{i:04d}.json'
                part.write_text(json.dumps({**data, 'frames': data['frames'][i:i + CHUNK]}))
                subprocess.run(['/Applications/anaconda3/bin/python3', str(APP / 'design/cast_v6/render.py'), str(part), str(frames_dir),
                                '--scale', str(scale), f'--crop={crop}', '--png', '--tex', str(rig), '--bg', '126,126,126', '--name', 'f'],
                               check=True, cwd=APP, stdout=subprocess.DEVNULL)
                part.unlink()
            with ThreadPoolExecutor(3) as pool:          # three renderers at once, 60 frames each
                list(pool.map(draw, range(0, len(data['frames']), CHUNK)))
            pngs = sorted(frames_dir.glob('f_*.png'), key=lambda p: float(p.stem.split('_')[1]))
            seq = tmp / 'seq'
            seq.mkdir()
            for k, p in enumerate(pngs):
                shutil.move(str(p), seq / f'{k:05d}.png')
            dst = OUT / f'{who}.mp4'
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', str(seq / '%05d.png'),
                            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', str(dst)], check=True)
            print(who, len(pngs), 'frames ->', dst, f'blink frames {sum(shown)}')


if __name__ == '__main__':
    main()
