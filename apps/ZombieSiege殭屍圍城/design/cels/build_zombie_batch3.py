"""Zombie Siege 第 3 批（修改單）：逐格修道具＋字標／插圖／背景編輯＋待機重做的清單。

    python design/cels/build_zombie_batch3.py

FIXES 的輸入圖拿 cut/seq 目前的整段來排，存 source/zombie-siege/batch3/<名稱>-input.png、.txt、.json（收圖時照 json 貼回）。
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import build_zombie_inputs as bi  # noqa: E402
import write_zombie_batch2_sheet as ws  # noqa: E402
import zombie_common as zc  # noqa: E402

B3 = zc.SRC / 'batch3'
MD = zc.PROP / 'ZOMBIESIEGE_第3批修改單.md'
HIP = ('the white and pink cannon hangs on a short pink strap from the front side of her belt, muzzle pointing down, in front of her thigh. It is the same cannon at the same size as in the locked cells. '
       'Arms, hands, face, hair and pom-pom stay exactly as they are')
BOX = 'the flat closed tan pizza box is clamped under his front arm against his ribs, one end sticking out in front. The body, legs and face stay exactly as they are'
# 名稱: (代號, 用到的張, 要改的張, 欄, 列, 中文, 每張怎麼改)
FIXES = {
    'CH-win-big-low-fix': ('CH-win-big-low', range(4, 16), range(5, 14), 4, 3, '彩球砲在第 5–13 張不見了，改成掛在腰帶上', HIP),
    'CH-sigh-fix': ('CH-sigh', (12, 13, 14), (13,), 3, 1, '拍臉那張彩球砲不見了，改成掛在腰帶上', HIP),
    'SH-win-big-low-fix': ('SH-win-big-low', (6, 7, 8), (7,), 3, 1, '大笑那張左輪不見了', 'his front hand holds the blue-grey revolver by its grip, resting against his belly beside the belt buckle, the barrel pointing down to the right. '
                           'It is the same revolver at the same size as in the locked cells. The laughing face, hat and body stay exactly as they are'),
    'CR-win-big-low-fix': ('CR-win-big-low', range(10, 16), (11, 12, 13), 3, 2, '喘氣那三張披薩盒不見了，改成夾在腋下', BOX),
    'CH-dawn-fix': ('CH-dawn', (11, 12, 13), (12,), 3, 1, '第 12 張有兩個彩球', 'remove the pom-pom that hangs at her hip and paint the hip, trousers and flat background behind it. The pom-pom in her hand stays. Everything else stays exactly as it is'),
    'ZO-hit-fix': ('ZO-hit', range(2, 8), (4, 5, 6), 3, 2, '第 4–6 張頭轉到右邊，要一直朝左', 'the head faces LEFT, the same way as in the locked cells: nose, open mouth and round eyes on the left, the brown hair on the right. The head is thrown back, a little further in '
                   'each cell, on the way from the second cell to the last cell. Both hands reach to the left. The broken glasses stay where they are in the air'),
    'ZJ-hit-fix': ('ZJ-hit', range(9, 17), range(10, 17), 4, 2, '被打暈後眼睛要一直是叉叉', 'both eyes are big plain white circles, each with one clear dark X, five art pixels wide, made of single-pixel diagonal lines. Never half shut, never pupils. '
                   'The hair, mouth, tongue, arms and body stay exactly as they are'),
}
KEEP = 'Everything else stays exactly the same, pixel for pixel: '
WORD = {c: (zh, p) for c, zh, _s, _r, p in ws.WORDS if c != 'logo'}
EXTRA = {c: 'the zombie with both its hands and sleeves' for c in WORD}
EXTRA['word-hold-till-dawn'] = 'the zombie with both its hands and sleeves, the film camera and the folding chair'


def frames(code):
    d = zc.CUT / 'seq' / code
    return [bi.load(p) for p in sorted(d.glob('f*.png'))]


def fix_input(name):
    code, use, redo, cols, rows, _zh, how = FIXES[name]
    fs = frames(code)
    use, redo = list(use), list(redo)
    cells = [np.pad(fs[i - 1], ((8, 8), (8, 8), (0, 0))) for i in use]
    box = bi.crop_box(cells)
    img, z = bi.sheet(cells, cols, rows, bi.bg_rgba(code), box)
    change = [use.index(i) + 1 for i in redo]
    lock = [i for i in range(1, len(use) + 1) if i not in change]
    who = bi.SPEC[code]['who'].replace(' (match the attached reference exactly)', '')
    lst = lambda v: ', '.join(map(str, v))  # noqa: E731
    text = (f'IMAGE EDIT of the attached input sheet, keep the image size.\n\nThe sheet is {rows} row{"s" if rows > 1 else ""} x {cols} cells, read left to right, top row first: neighbouring frames of one '
            f'pixel-art animation. Cells {lst(lock)} are locked: do not change a single pixel of them. Change ONLY cell{"s" if len(change) > 1 else ""} {lst(change)}.\n\nIn '
            f'{"every one of those cells" if len(change) > 1 else "that cell"} {how}.\n\n{who}\n\nSame scale and same pixel grid (every art pixel is a {z}x{z} block of image pixels), same colours, same dark '
            f'outline. No motion lines, no blur, no glow, no sparkles, no effects, no text. The background stays flat {bi.bg_name(code)}.')
    B3.mkdir(parents=True, exist_ok=True)
    if not (B3 / f'{name}-a.png').exists():
        img.save(B3 / f'{name}-input.png')
        (B3 / f'{name}.json').write_text(json.dumps(dict(code=code, use=use, redo=redo, cols=cols, rows=rows, z=z, box=[int(v) for v in box], pad=8)), encoding='utf-8')
    return text


def word_text(code):
    zh, _p = WORD[code]
    sun = ' The small half sun behind the word stays.' if code == 'word-max-win' else ''
    return (f'IMAGE EDIT of the attached title, keep the image size. Remove {EXTRA[code]} completely, so only the lettering is left. Paint the flat background where they were, and rebuild the parts of the '
            f'letters they covered: complete straight letter tops with the same highlight band, outline and shadow.{sun} {KEEP}the letters, their colours, size and position. The title reads exactly "{zh}" and nothing '
            'else. ' + ws.bg_line(ws.MAGENTA))


def edits():
    """(檔名, 要編輯的圖, 其他參考, 說明, 提示詞)"""
    out = [(c, f'batch2/{c}.png', '', '拿掉殭屍' + ('、攝影機和導演椅' if 'dawn' in c else '') + '，只留字（全部字標共用同一隻殭屍會很重複，也擋住字）', word_text(c)) for c in WORD]
    out.append(('buy-mega', 'batch2/buy-mega.png', '', '拿掉三隻殭屍：畫風和本款不同，其中一隻太像別家遊戲的角色',
                f'IMAGE EDIT of the attached picture, keep the image size. Remove the three zombies completely and paint broken brick wall or the flat background where they were. {KEEP}the tank, the brick wall and the '
                'flying bricks. No characters at all. ' + ws.bg_line(ws.GREEN)))
    out.append(('BG-sfg-port', 'batch2/BG-fg-port.png', 'batch2/BG-sfg-far.png', '第 2 批那張把場景疊了兩次、有兩條地平線。改用深夜直式圖來編輯',
                ws.EDIT + 'The first image is the one to edit; the second shows the objects and colours to add. There is exactly one skyline, one parapet and one roof, all where they already are in the first image. Add beside '
                'the water tower on the far LEFT the tall steel searchlight stand with its big round pale yellow lamp, no beam. Add on the RIGHT, standing on the roof in front of the sign frame, the sandbags and the front '
                'half of the blue-grey army truck, no markings. Replace the moon with the warm orange fire glow behind the skyline. The upper half stays plain night sky, the lower left roof stays empty.'))
    return out


def main():
    texts = {n: fix_input(n) for n in FIXES}
    ed = edits()
    idle = [f'{s}-idle-v2' for s in bi.IDLE]
    blinks = [bi.BLINK[w] for w in bi.MASTER]
    assert all((bi.INB / f'{n}-input.png').exists() for n in idle + blinks)
    for n, t in texts.items():
        (B3 / f'{n}.txt').write_text(t + '\n', encoding='utf-8')
    for c, *_x, t in ed:
        (B3 / f'{c}.txt').write_text(t + '\n', encoding='utf-8')
    total = len(texts) + len(ed) + len(idle) + len(blinks)
    L = ['# Zombie Siege 殭屍圍城 — 第 3 批修改單\n',
         '2026-12-28 開單，交 Codex。由 `wp/apps/ZombieSiege殭屍圍城/design/cels/build_zombie_batch3.py` 產生，**不要手改**（改腳本再重跑）。\n',
         '第 2 批 101 張和中間格 349 張都收到了，沒列在這裡的都採用。這批**全部是圖片編輯**，不要重新生圖。\n',
         '## 1. 數量\n', '| 段 | 內容 | 張數 |\n|---|---|---|', f'| A | 逐格修正 | {len(texts)} |', f'| B | 字標、插圖、背景 | {len(ed)} |', f'| C | 盤面圖待機 12 格重做 | {len(idle)} |', f'| D | 警長、外送員眨眼重做 | {len(blinks)} |',
         f'| | **合計** | **{total}** |\n',
         '## 2. 交件方式\n', f'- 圖片路徑從 `{zc.SRC}\\` 算起。提示詞也存成 `batch3\\<名稱>.txt`（C、D 段在 `inbetween\\`）。',
         '- 每項 1 張，不滿意就重做覆蓋。交原始輸出：不去背、不裁切、不縮放。尺寸比例和底色照輸入圖。',
         '- 只改提示詞說的地方，其他一個點都不動。做完先跟輸入圖對一次。', '- 有一張做不出來就先跳過，最後列出缺哪幾張。\n',
         f'## A. 逐格修正（{len(texts)} 張）\n', '編輯 `batch3/<名稱>-input.png`，存成 `batch3/<名稱>-a.png`。\n']
    for n, t in texts.items():
        L += [f'### {n}\n', FIXES[n][5] + '。\n', '```text\n' + t + '\n```\n']
    L += [f'## B. 字標、插圖、背景（{len(ed)} 張）\n', '編輯「要編輯的圖」，存成 `batch3/<名稱>.png`。\n']
    for c, src, ref, zh, t in ed:
        L += [f'### {c}\n', f'{zh}。\n', f'要編輯的圖：`{src}`' + (f'　參考：`{ref}`' if ref else '') + '\n', '```text\n' + t + '\n```\n']
    L += [f'## C. 盤面圖待機重做（{len(idle)} 張）\n',
          '第 2 批的靜止圖和動作圖大小不同，一接起來獎圖會忽大忽小，所以靜止圖改用動作圖的靜止格，待機要跟著重畫。舊的 `-idle-motion` 不用了。\n',
          '編輯 `inbetween/<名稱>-input.png`，提示詞在同名 `.txt`，存成 `inbetween/<名稱>-a.png`。12 格一次畫完，每格都要真的動，不能只換色。\n',
          '| 名稱 | 物件 |\n|---|---|'] + [f'| `{n}` | {bi.OBJ[n.split("-")[0]]} |' for n in idle]
    L += [f'\n## D. 眨眼重做（{len(blinks)} 張）\n', '這兩位的標準站姿改用動作圖的站姿，才不會一動就變瘦，所以眨眼也要重做。做法同 C 段：編輯 `inbetween/<名稱>-input.png`，提示詞在同名 `.txt`，存成 `-a.png`。\n',
          '| 名稱 | 內容 |\n|---|---|'] + [f'| `{n}` | 睜眼、半閉、閉眼 3 格，只改眼睛 |' for n in blinks]
    MD.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print(MD, total)


if __name__ == '__main__':
    main()
