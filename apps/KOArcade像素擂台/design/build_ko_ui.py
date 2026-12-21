"""KO Arcade 的介面圖：照 Loot Knight build_loot_knight_art.py --ui 的做法（12-18 使用者：「UI 的按鈕設計參考 LOOT 的做法」）。

每一件都在 32 色網格上用程式畫（1 點＝4 輸出 px），輸出尺寸跟原本的檔案一樣，程式裡的九宮格切邊不用改：
  - 板件：墨色外框、霓虹邊（一點寬）、墨線、深夜藍底、左上亮右下暗的斜邊、四角螺絲（街機台面）。
  - SPIN：紅色街機按鈕。鍍鉻外圈、紅色圓頂、左上高光、右下陰影；亮起時圓頂變亮、外圈變青色霓虹。
  - 小圓鈕：白色街機按鈕，上面放墨色圖示（同 Loot：淺色鈕＋深色圖示）；亮起時變青色。
  - 買入牌：金色投幣牌。
  - DOM 選單框（border-image，24 點、角 8 點）。
  - 選單圖示：平面字形（design/source/ui_glyphs，跟 Loot 同一套來源）縮到 32 點網格再上 KO 色。
  - Logo：暫代字標（第 4 批正式 Logo 到了再換）。

    python design/build_ko_ui.py
輸出：static/assets/sprites/koArcade/{hud,ui,ui/icons}/。
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

APP = Path(__file__).resolve().parents[1]
OUT = APP / 'static/assets/sprites/koArcade'
GLYPHS_SRC = APP / 'design/source/ui_glyphs'
PAL = json.loads((APP / 'design/palette_koarcade.json').read_text(encoding='utf-8'))
PX = Image.Resampling.NEAREST
GRID = 4


def rgba(name):
    v = PAL[name]
    return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def blank(size):
    return Image.new('RGBA', size)


def emit(image, relative, size=None):
    target = OUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    if size:
        image = image.resize(size, PX)
    image.save(target, optimize=True)
    return target


def plate(size, fill='night0', rim='pink1', *, light='night1', dark='ink0', screws=True, inset=None):
    """切角板件：墨框 → 霓虹邊 → 墨線 → 底色＋斜邊；四角螺絲都在 6 點內，九宮格不會拉到"""
    w, h = size
    im = blank(size)
    d = ImageDraw.Draw(im)

    def stepped(box, c):
        x0, y0, x1, y1 = box
        d.rectangle((x0 + 2, y0, x1 - 2, y1), fill=rgba(c))
        d.rectangle((x0, y0 + 2, x1, y1 - 2), fill=rgba(c))
        d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=rgba(c))

    stepped((0, 0, w - 1, h - 1), 'ink0')
    stepped((1, 1, w - 2, h - 2), rim)
    stepped((2, 2, w - 3, h - 3), 'ink0')
    stepped((3, 3, w - 4, h - 4), fill)
    d.line((5, 3, w - 6, 3), fill=rgba(light))
    d.line((3, 5, 3, h - 6), fill=rgba(light))
    d.line((5, h - 4, w - 6, h - 4), fill=rgba(dark))
    d.line((w - 4, 5, w - 4, h - 6), fill=rgba(dark))
    if inset:
        d.rectangle((7, 7, w - 8, h - 8), outline=rgba(inset))
    if screws and w >= 18 and h >= 14:
        for x, y in ((5, 5), (w - 7, 5), (5, h - 7), (w - 7, h - 7)):
            d.rectangle((x, y, x + 1, y + 1), fill=rgba('steel1'))
            d.point((x, y), fill=rgba('steel2'))
    return im


def arcade_button(diameter, face, face_hi, face_lo, bezel, bezel_hi, bezel_lo):
    """街機按鈕：墨圈 → 鍍鉻外圈（左上亮、右下暗）→ 墨圈 → 圓頂（左上一彎高光、右下陰影、高光點）"""
    im = blank((diameter, diameter))
    p = im.load()
    c = (diameter - 1) / 2
    r = diameter / 2
    for y in range(diameter):
        for x in range(diameter):
            dist = ((x - c) ** 2 + (y - c) ** 2) ** 0.5
            if dist > r - 0.35:
                continue
            u, v = (x - c) / r, (y - c) / r
            if dist > r - 1.6:
                tone = 'ink0'
            elif dist > r - 5.2:
                tone = bezel_hi if u + v < -0.5 else bezel_lo if u + v > 0.5 else bezel
            elif dist > r - 6.4:
                tone = 'ink0'
            else:
                tone = face
                inner = r - 6.4
                if dist > inner - 4 and u + v < -0.4:
                    tone = face_hi
                elif dist > inner - 5 and u + v > 0.35:
                    tone = face_lo
                # 圓頂上的小亮點（左上，兩點寬）
                if -0.52 < u < -0.34 and -0.52 < v < -0.34:
                    tone = 'cloth1'
            p[x, y] = rgba(tone)
    return im


def glyph(path, n, colour, outline=None):
    """平面圖示 → n×n 點（區塊覆蓋過半才算有），上單色；可加一點外框"""
    src = Image.open(path).convert('RGBA')
    a = src.getchannel('A').resize((n, n), Image.Resampling.BOX)
    m = a.point(lambda v: 255 if v >= 110 else 0)
    im = blank((n, n))
    im.paste(Image.new('RGBA', (n, n), rgba(colour)), (0, 0), m)
    if outline:
        ring = blank((n, n))
        mp = m.load()
        rp = ring.load()
        for y in range(n):
            for x in range(n):
                if mp[x, y]:
                    continue
                if any(0 <= x + dx < n and 0 <= y + dy < n and mp[x + dx, y + dy] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    rp[x, y] = rgba(outline)
        ring.alpha_composite(im)
        im = ring
    return im


# 5×7 點陣字（Loot Knight 同一套字形，加上 KO 字標要的字）
FONT = {
    'A': '01110/10001/10001/11111/10001/10001/10001', 'C': '01111/10000/10000/10000/10000/10000/01111',
    'D': '11110/10001/10001/10001/10001/10001/11110', 'E': '11111/10000/10000/11110/10000/10000/11111',
    'K': '10001/10010/10100/11000/10100/10010/10001', 'O': '01110/10001/10001/10001/10001/10001/01110',
    'R': '11110/10001/10001/11110/10100/10010/10001', '!': '00100/00100/00100/00100/00100/00000/00100',
}


def wordmark():
    """暫代 Logo：大字 KO＋小字 ARCADE。金色三階（上亮下暗）、墨色外框、粉紅色落影、青色底線霓虹管"""
    w, h = 152, 98
    im = blank((w, h))

    def text(s, y, scale, gap=1):
        cw = 5 * scale
        total = len(s) * cw + (len(s) - 1) * gap * scale
        x0 = (w - total) // 2
        mask = blank((w, h))
        md = ImageDraw.Draw(mask)
        for i, ch in enumerate(s):
            rows = FONT[ch].split('/')
            for ry, row in enumerate(rows):
                for rx, bit in enumerate(row):
                    if bit == '1':
                        x = x0 + i * (cw + gap * scale) + rx * scale
                        md.rectangle((x, y + ry * scale, x + scale - 1, y + (ry + 1) * scale - 1), fill=(255, 255, 255, 255))
        return mask, 7 * scale

    def stamp(mask, y, height, shadow):
        m = mask.getchannel('A')
        # 落影：右下 2 點、粉紅
        sh = blank((w, h))
        sh.paste(Image.new('RGBA', (w, h), rgba(shadow)), (2, 2), m)
        # 墨框：上下左右擴一點
        ink = blank((w, h))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1), (2, 2), (3, 2), (2, 3)):
            ink.paste(Image.new('RGBA', (w, h), rgba('ink0')), (dx, dy), m)
        fill = blank((w, h))
        fd = ImageDraw.Draw(fill)
        for yy in range(y, y + height):
            t = (yy - y) / max(1, height - 1)
            tone = 'gold2' if t < 0.34 else 'gold1' if t < 0.72 else 'gold0'
            fd.line((0, yy, w, yy), fill=rgba(tone))
        letters = blank((w, h))
        letters.paste(fill, (0, 0), m)
        im.alpha_composite(sh)
        im.alpha_composite(ink)
        im.alpha_composite(letters)
        # 每個字左上角一點亮光
        p = im.load()
        mp = m.load()
        for yy in range(1, h):
            for xx in range(1, w):
                if mp[xx, yy] and not mp[xx - 1, yy] and not mp[xx, yy - 1]:
                    p[xx, yy] = rgba('cloth1')

    ko, ko_h = text('KO', 4, 8, gap=1)
    stamp(ko, 4, ko_h, 'pink1')
    arc, arc_h = text('ARCADE', 70, 3)
    stamp(arc, 70, arc_h, 'cyan0')
    # 霓虹管底線：在 KO 和 ARCADE 之間
    d = ImageDraw.Draw(im)
    d.rectangle((18, 63, w - 19, 65), fill=rgba('ink0'))
    d.line((19, 64, w - 20, 64), fill=rgba('cyan2'))
    return im


# 買入圖示（拳頭＝必殺、擂台鈴＝FG 用第 1 批 S、雷電拳頭＝超級 FG），16×16 點，面朝右的紅拳套
GLOVE = """
................
.....kkkkkk.....
....krrrrrrkk...
...krhhrrrrrrk..
..krhrrrrrrrrrk.
..krrrrrkkrrrrk.
.kkrrrrkrrrrrrk.
.krkrrrrrrrrrrk.
.krrkrrrrrrrrdk.
.kdrrrrrrrrrddk.
..kddrrrrrrddk..
...kkkkkkkkkk...
...kwwwwwwwwk...
...kwsswwwsswk..
...kkkkkkkkkkk..
................
"""
BOLT = """
................
................
................
................
................
................
................
................
....kkk.........
...kgyk.........
..kgyk..........
.kgyykkk........
.kkkgyyk........
...kgyk.........
...kyk..........
...kk...........
"""
KEY = {'k': 'ink0', 'r': 'red1', 'd': 'red0', 'h': 'pink2', 'w': 'cloth1', 's': 'steel2', 'g': 'gold1', 'y': 'gold2'}


def sprite(*maps):
    im = blank((16, 16))
    p = im.load()
    for m in maps:
        for y, row in enumerate(m.strip('\n').split('\n')):
            for x, ch in enumerate(row):
                if ch in KEY:
                    p[x, y] = rgba(KEY[ch])
    return im


def buy_icons():
    made = [emit(sprite(GLOVE), 'ui/buy_fist.png', (128, 128)), emit(sprite(GLOVE, BOLT), 'ui/buy_fist_bolt.png', (128, 128))]
    s = APP / 'design/source/batch1/S.png'
    if s.exists():
        made.append(emit(Image.open(s).convert('RGBA'), 'ui/buy_bell.png', (168, 168)))
    # 開場卡的買入牌：牌＋拳頭（跟下注列同一張圖）
    tile = Image.open(OUT / 'ui/buy_plate.png').convert('RGBA')
    fist = sprite(GLOVE).resize((tile.width * 9 // 16, tile.width * 9 // 16), PX)
    tile.alpha_composite(fist, ((tile.width - fist.width) // 2, (tile.height - fist.height) // 2))
    made.append(emit(tile, 'ui/buy_tile_intro.png'))
    return made


def main():
    made = []
    # 下注列與各板件（尺寸照原本檔案，程式的九宮格切邊不用動）
    plates = {
        'hud/bar_plate.png': ((1540, 263), dict(fill='night0', rim='pink1')),
        'hud/tag_plate.png': ((384, 132), dict(fill='ink1', rim='cyan1', light='night0')),
        'hud/amount_plate.png': ((624, 168), dict(fill='ink1', rim='night2', light='night0')),
        'hud/panel.png': ((1320, 605), dict(fill='night0', rim='pink1', inset='ink1')),
        'hud/scroll_panel.png': ((571, 900), dict(fill='night0', rim='pink1', inset='ink1')),
        'hud/win_title_plate.png': ((910, 280), dict(fill='night0', rim='gold1')),
        'hud/board_panel.png': ((320, 210), dict(fill='ink1', rim='night1', light='night0', screws=False)),
        'hud/fs_counter.png': ((496, 484), dict(fill='night0', rim='cyan1')),
        # 金色投幣牌（買入）：程式在上面畫圖示
        'hud/buy_plate.png': ((792, 792), dict(fill='gold1', rim='gold0', light='gold2', dark='gold0')),
        'hud/buy_plate_lit.png': ((792, 792), dict(fill='gold2', rim='cloth1', light='cloth1', dark='gold1')),
        'ui/buy_plate.png': ((584, 584), dict(fill='gold1', rim='gold0', light='gold2', dark='gold0')),
        'ui/buy_plate_lit.png': ((584, 584), dict(fill='gold2', rim='cloth1', light='cloth1', dark='gold1')),
        # 選角卡框
        'ui/frame_card.png': ((316, 320), dict(fill='ink1', rim='night2', light='night0')),
        'ui/frame_card_lit.png': ((316, 320), dict(fill='night0', rim='pink2', light='night1')),
    }
    for rel, (size, kw) in plates.items():
        # 買入牌在下注列上只有約 170 單位寬：照 Loot Knight 買入牌 v2 用粗網格（每點 18 px），邊才看得到
        grid = 18 if 'buy_plate' in rel else GRID
        art = (max(20, round(size[0] / grid)), max(16, round(size[1] / grid)))
        made.append(emit(plate(art, **kw), rel, size))
    # 圓鈕
    for rel, size, args in (
        ('hud/spin_plate.png', (453, 458), ('red1', 'pink1', 'red0', 'steel1', 'steel2', 'steel0')),
        ('hud/spin_plate_lit.png', (453, 458), ('red1', 'pink2', 'red0', 'cyan1', 'cyan2', 'cyan0')),
        ('hud/button_disc.png', (303, 313), ('cloth1', 'cloth1', 'steel2', 'steel1', 'steel2', 'steel0')),
        ('hud/button_disc_lit.png', (303, 313), ('cyan2', 'cloth1', 'cyan1', 'cyan1', 'cyan2', 'cyan0')),
    ):
        made.append(emit(arcade_button(round(min(size) / GRID), *args), rel, size))
    # DOM 選單框（24 點、4 倍）
    for name, kw in {
        'frame_panel': dict(fill='night0', rim='pink1'),
        'card_dark': dict(fill='ink1', rim='night2', light='night0'),
        'card_dark_top': dict(fill='ink1', rim='gold1', light='night0'),
        'card_dark_lit': dict(fill='night0', rim='cyan2', light='night1'),
        'btn_gold': dict(fill='gold1', rim='gold0', light='gold2', dark='gold0', screws=False),
        'btn_gold_lit': dict(fill='gold2', rim='cloth1', light='cloth1', dark='gold1', screws=False),
        'btn_stone': dict(fill='night1', rim='night2', light='night2', dark='night0', screws=False),
        'btn_stone_lit': dict(fill='night2', rim='cyan2', light='steel1', dark='night1', screws=False),
    }.items():
        made.append(emit(plate((24, 24), **kw), f'ui/{name}.png', (96, 96)))
    # 選單圖示：深色（放在白鈕上）＋淺色 _light（放在深色列上）
    for src in sorted(GLYPHS_SRC.glob('icon_*.png')):
        name = src.stem[5:]
        if name.endswith('_light'):
            continue
        made.append(emit(glyph(src, 32, 'ink1'), f'ui/icons/{name}.png', (256, 256)))
        made.append(emit(glyph(src, 32, 'cloth1', outline='ink0'), f'ui/icons/{name}_light.png', (256, 256)))
    made.append(emit(wordmark(), 'hud/logo.png', (608, 392)))
    made += buy_icons()
    print(f'KO 介面圖 {len(made)} 張 → {OUT}')


if __name__ == '__main__':
    main()
