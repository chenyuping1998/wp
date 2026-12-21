"""KO Arcade 特效（12-19），取代英雄小隊的 hsfx_*（design/build_hero_fx.py 的產物）。

用 wp/library/pixelfx（MIT，NOTICE 在庫裡）的工具算圖，跟英雄小隊同一條管線（鎖色票、硬透明度、30→15 fps、
裁到共同框、每格以特效樞紐當 anchor），但**效果全部換掉、顏色用 KO 三人的色**（不同款不准共用同一種特效，
只換色也算重複）：

  用途         英雄小隊                         KO
  蓄力         lightning/charge-up、spell-charge   explosions/implosion（收氣，只取前 36 格）
  命中         impacts/crit-hit                  impacts/blunt-hit
  鋪格         impacts/hit-spark、small-explosion  spawn/poof（拳風煙團）
  落地塵土     impacts/heavy-landing             impacts/ground-slam
  升級         ui/level-up                       pickups/collect-burst
  大獎         explosions/firework-burst         ui/confetti（彩帶）
投射物改用第 3 批手繪拳頭（koMasterFist…），FG 傳送門拿掉（改暗色抖點蓋過）。
英雄 id 照遊戲內部：knight＝醉拳老伯（橘）、archer＝摔角少女（粉）、mage＝拳擊機器人（青）。

  python design/build_ko_fx.py            算圖（node）＋打包
  python design/build_ko_fx.py --pack     只打包
輸出：static/assets/sprites/koArcade/fx/kofx_<名>.{png,json}；遊戲鍵 kofx_<名>（HeroStage playFx、WinLineRunner）。
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import build_hero_fx as hf

APP = Path(__file__).resolve().parents[1]
LIB = hf.LIB
NODE = hf.NODE
OUT = APP / 'static/assets/sprites/koArcade/fx'
TMP = Path('D:/stake-tmp/ko/fx')
PAL = json.loads((APP / 'design/palette_koarcade.json').read_text(encoding='utf-8'))


def ramp(*names):
    return [PAL[n] for n in names]


ORANGE = ramp('ink0', 'red0', 'orange0', 'red1', 'orange1', 'orange2', 'cloth0', 'cloth1')
PINK = ramp('ink0', 'ink1', 'pink0', 'pink1', 'pink1', 'pink2', 'cloth0', 'cloth1')
CYAN = ramp('ink0', 'night0', 'cyan0', 'cyan1', 'cyan1', 'cyan2', 'cloth0', 'cloth1')
GOLD = ramp('ink0', 'orange0', 'gold0', 'gold1', 'gold1', 'gold2', 'cloth0', 'cloth1')
CONCRETE = ramp('ink1', 'concrete0', 'concrete1', 'concrete2', 'steel2', 'cloth0', 'cloth1')
HERO_PAL = {'knight': ORANGE, 'archer': PINK, 'mage': CYAN}

# 遊戲名: (pixelfx id, 選項, 第一格, 最後一格 (None＝到底), 間隔)
EFFECTS = {}
for hero, pal in HERO_PAL.items():
    EFFECTS[f'charge_{hero}'] = ('explosions/implosion', {'palette': pal}, 0, 35, 2)
    EFFECTS[f'hit_{hero}'] = ('impacts/blunt-hit', {'palette': pal[:7]}, 0, None, 2)
    EFFECTS[f'pave_{hero}'] = ('spawn/poof', {'palette': pal}, 0, None, 2)
# 12-19 落地塵土、KO 爆擊改用第 4 批手繪（fx/ko_dust、fx/ko_burst，遊戲鍵仍是 kofx_dust / kofx_levelup）
# 大獎畫面：彩帶（英雄小隊是煙火），三組色各一份
EFFECTS['confetti_a'] = ('ui/confetti', {'palette': ramp('red1', 'orange1', 'gold1', 'pink1', 'cyan1', 'cloth1', 'orange2'), 'seed': 11}, 0, None, 3)
EFFECTS['confetti_b'] = ('ui/confetti', {'palette': ramp('pink1', 'pink2', 'cyan1', 'cyan2', 'gold1', 'cloth1', 'red1'), 'seed': 23}, 0, None, 3)
EFFECTS['confetti_c'] = ('ui/confetti', {'palette': ramp('gold1', 'gold2', 'orange1', 'cyan1', 'cloth1', 'red1', 'pink1'), 'seed': 37}, 0, None, 3)


def render(only=None):
    env = dict(os.environ, PATH=str(NODE) + os.pathsep + os.environ['PATH'])
    for name, (fx_id, opts, *_r) in EFFECTS.items():
        if only and name not in only:
            continue
        cmd = [str(NODE / 'node.exe'), 'tools/render.mjs', fx_id, '--sheet', '--no-actor', '--out', str(TMP / name),
               '--opts', json.dumps(opts)]
        r = subprocess.run(cmd, cwd=LIB, env=env, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'{name}: {r.stderr[-800:]}')


def pack():
    palette = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in PAL.values()], np.float32)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (fx_id, _o, first, last, step) in EFFECTS.items():
        stem = fx_id.split('/')[1]
        folder = TMP / name / fx_id
        meta = json.loads((folder / f'{stem}.json').read_text(encoding='utf-8'))
        sheet = Image.open(folder / f'{stem}.png').convert('RGBA')
        rects = [f['frame'] for f in meta['frames']][first:(None if last is None else last + 1):step]
        crops = [hf.snap(sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])), palette) for r in rects]
        if name.startswith('confetti'):
            # 地上的拉炮筒不要（彩帶在天空帶爆開）：清掉底部 10 點
            for c in crops:
                c.paste((0, 0, 0, 0), (0, c.height - 10, c.width, c.height))
        crops = [c for c in crops if c.getchannel('A').getbbox()]
        boxes = [c.getbbox() for c in crops]
        box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        w, h = box[2] - box[0], box[3] - box[1]
        per_row = max(1, 2048 // w)
        rows = -(-len(crops) // per_row)
        out = Image.new('RGBA', (min(len(crops), per_row) * w, rows * h))
        px, py = meta['meta']['pixelfx']['pivot']
        frames = {}
        for i, c in enumerate(crops):
            x, y = i % per_row * w, i // per_row * h
            out.alpha_composite(c.crop(box), (x, y))
            frames[f'kofx_{name}_{i:02d}'] = {
                'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
                'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h},
                'anchor': {'x': round((px - box[0]) / w, 5), 'y': round((py - box[1]) / h, 5)},
            }
        assert out.width <= 2048 and out.height <= 2048, (name, out.size)
        out.save(OUT / f'kofx_{name}.png', optimize=True)
        (OUT / f'kofx_{name}.json').write_text(json.dumps({
            'frames': frames, 'animations': {name: list(frames)},
            'meta': {'image': f'kofx_{name}.png', 'size': {'w': out.width, 'h': out.height}, 'scale': '1',
                     'fps': 15, 'source': f'pixelfx {fx_id} (MIT)'},
        }, separators=(',', ':')), encoding='utf-8')
        print(name, len(crops), 'frames', (w, h), (OUT / f'kofx_{name}.png').stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    if '--pack' not in sys.argv:
        render([a for a in sys.argv[1:] if not a.startswith('--')] or None)
    pack()
