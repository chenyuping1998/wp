#!/usr/bin/env python3
"""技師、拳手給 Claude 動畫複查用的錄影（house-rules B18b），做法同 ../cast_evidence_1217（囚犯、典獄長）。
遊戲自己的 CastDirector 跑「已裝進遊戲」的骨架＋圖集（static/assets/castLayers/v7/<who>/），反應照遊戲送的 enter（選角進場）／win（連線出手）／winBig／wild／trigger，
最後一段是反應接反應和 turbo 兩倍速；眨眼照遊戲時間表。灰底 126、30 fps、18 秒，每個會播的動作都在裡面。
    /Applications/anaconda3/bin/python3 -I design/qa/cast_evidence_1222/make_evidence_v7.py [digger bruiser]   （在 wp/apps/HardTime）
再 pipeline.py bind-media hard-time/<who> --path … --clips …，四個角色都綁好後跑 after-render。"""
import json, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageOps
APP = Path(__file__).resolve().parents[3]; OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(APP / 'design/cast_v7/tools')); import render
FPS, DUR = 30, 18
EVENTS = 'enter@0.4,win@3.0,winBig@5.2,wild@8.4,trigger@10.2,win@13.0,winBig@13.6,win@16.6x2'
VIEW = {'digger': ((110, -180, 910, 1520), .565), 'bruiser': ((20, -260, 1260, 1480), .55)}    # canvas box (before mirroring), scale
for who in sys.argv[1:] or VIEW:
    rig = APP / 'static/assets/castLayers/v7' / who; box, scale = VIEW[who]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); sheet = Image.open(rig / 'cast_atlas.png').convert('RGBA')
        for n, f in json.load(open(rig / 'cast_atlas.json'))['frames'].items():
            r = f['frame']; sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])).save(tmp / f'{n}.png')
        subprocess.run(['node', '--experimental-strip-types', '--no-warnings', str(APP / 'design/cast_v7/tools/evidence_dump.mjs'), who, str(tmp / 'd.json'), str(FPS), str(DUR), EVENTS], check=True, cwd=APP)
        d = json.load(open(tmp / 'd.json')); W, H = (round((box[2] - box[0]) * scale) // 2 * 2, round((box[3] - box[1]) * scale) // 2 * 2)
        ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', str(OUT / f'{who}.mp4')], stdin=subprocess.PIPE)
        for sl in d['frames']:
            im = render.render_frame(tmp, sl, scale, box, bg=(126, 126, 126)).crop((0, 0, W, H))
            ff.stdin.write((ImageOps.mirror(im) if d['mirror'] else im).tobytes())
        ff.stdin.close(); assert ff.wait() == 0
        print(who, len(d['frames']), 'frames', (W, H))
