"""KO Arcade 免費遊戲字標（12-18）：取代英雄小隊留下的 DEEP DUNGEON／BOSS LAIR，並加 500× 專屬的 ULTRA。

跟 build_ko_ui.py 同一套做法：32 色網格上用程式畫 5×7 點陣字，再整數倍放大輸出（像素不糊）。
  - survival.png        SURVIVAL：金字、墨框、青色落影、青色霓虹底線。
  - super_survival.png  SUPER（粉紅漸層）＋SURVIVAL（金），粉紅落影，兩端小閃電。
  - ultra_survival.png  ULTRA（青→白→金三段、粗墨框、粉青雙色錯位落影）＋SURVIVAL（金），
                        兩端大閃電、背後一道金色放射光條。
  - ultra_big.png       過場中央砸下來的大字 ULTRA（同配色，單獨一張）。
字標都是同一個 5:1 左右的橫幅，FreeSpinIntro／Outro 用 aspect 算高。

    python design/build_ko_words.py
輸出：static/assets/sprites/koArcade/hud/words/。
"""
from PIL import Image, ImageDraw

from build_ko_ui import blank, emit, rgba

FONT = {
    'S': '01111/10000/10000/01110/00001/00001/11110', 'U': '10001/10001/10001/10001/10001/10001/01110',
    'R': '11110/10001/10001/11110/10100/10010/10001', 'V': '10001/10001/10001/10001/01010/01010/00100',
    'I': '11111/00100/00100/00100/00100/00100/11111', 'A': '01110/10001/10001/11111/10001/10001/10001',
    'L': '10000/10000/10000/10000/10000/10000/11111', 'P': '11110/10001/10001/11110/10000/10000/10000',
    'E': '11111/10000/10000/11110/10000/10000/11111', 'T': '11111/00100/00100/00100/00100/00100/00100',
    ' ': '00000/00000/00000/00000/00000/00000/00000',
}
# 閃電（7×11 點），k＝墨、y＝亮金、w＝白
BOLT = """
....kkk
...kwyk
..kwyk.
.kwyk..
kwyykkk
kkkyywk
...kyk.
..kyk..
..kyk..
.kyk...
.kk....
"""


def letters(s, scale, gap=1):
    """白色字形遮罩（RGBA）與寬高"""
    cw = 5 * scale
    w = len(s) * cw + (len(s) - 1) * gap * scale
    h = 7 * scale
    m = blank((w, h))
    d = ImageDraw.Draw(m)
    for i, ch in enumerate(s):
        for ry, row in enumerate(FONT[ch].split('/')):
            for rx, bit in enumerate(row):
                if bit == '1':
                    x = i * (cw + gap * scale) + rx * scale
                    d.rectangle((x, ry * scale, x + scale - 1, (ry + 1) * scale - 1), fill=(255, 255, 255, 255))
    return m, w, h


def stamp(im, mask, x, y, tones, shadows, outline=1):
    """在 im 的 (x, y) 蓋一行字：落影（可多層錯位）→ 墨框 → 分段漸層填色 → 每筆左上一點亮光"""
    a = mask.getchannel('A')
    w, h = mask.size
    for (dx, dy, tone) in shadows:
        im.paste(Image.new('RGBA', (w, h), rgba(tone)), (x + dx, y + dy), a)
    ring = [(dx, dy) for dx in range(-outline, outline + 1) for dy in range(-outline, outline + 1) if (dx, dy) != (0, 0)]
    for dx, dy in ring:
        im.paste(Image.new('RGBA', (w, h), rgba('ink0')), (x + dx, y + dy), a)
    fill = blank((w, h))
    fd = ImageDraw.Draw(fill)
    for yy in range(h):
        t = yy / max(1, h - 1)
        k = min(len(tones) - 1, int(t * len(tones)))
        fd.line((0, yy, w, yy), fill=rgba(tones[k]))
    im.paste(fill, (x, y), a)
    p = im.load()
    mp = a.load()
    for yy in range(h):
        for xx in range(w):
            if mp[xx, yy] and (xx == 0 or not mp[xx - 1, yy]) and (yy == 0 or not mp[xx, yy - 1]):
                p[x + xx, y + yy] = rgba('cloth1')


def bolt(flip=False):
    rows = BOLT.strip('\n').split('\n')
    im = blank((7, len(rows)))
    p = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                p[x, y] = rgba({'k': 'ink0', 'y': 'gold2', 'w': 'cloth1'}[ch])
    return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip else im


def banner(top, top_tones, top_shadow, *, w=216, h=44, bolts=0, rays=False):
    """一行字標：top 是 None 時只有 SURVIVAL（較大）；否則 top 在左、SURVIVAL 在右，同一條基線"""
    im = blank((w, h))
    d = ImageDraw.Draw(im)
    if rays:
        # 背後一道金色光條：中間寬、兩端斜切，墨色描邊（像街機機台的跑馬燈底）
        cy = h // 2
        pts = [(10, cy - 6), (w - 10, cy - 6), (w - 4, cy), (w - 10, cy + 6), (10, cy + 6), (4, cy)]
        d.polygon(pts, fill=rgba('ink0'))
        inner = [(12, cy - 5), (w - 12, cy - 5), (w - 6, cy), (w - 12, cy + 5), (12, cy + 5), (6, cy)]
        d.polygon(inner, fill=rgba('gold0'))
        d.line((12, cy - 4, w - 12, cy - 4), fill=rgba('gold1'))
        for x in range(16, w - 14, 6):
            d.line((x, cy - 3, x + 3, cy + 4), fill=rgba('gold1'))
    if top is None:
        m, mw, mh = letters('SURVIVAL', 4)
        x, y = (w - mw) // 2, (h - mh) // 2 - 2
        stamp(im, m, x, y, ('gold2', 'gold1', 'gold1', 'gold0'), [(3, 3, 'cyan0'), (2, 2, 'cyan1')], outline=2)
        d.rectangle((x, y + mh + 4, x + mw, y + mh + 6), fill=rgba('ink0'))
        d.line((x + 1, y + mh + 5, x + mw - 1, y + mh + 5), fill=rgba('cyan2'))
        return im
    t, tw, th = letters(top, 3)
    s, sw, sh = letters('SURVIVAL', 2)
    gap = 6
    total = tw + gap + sw
    x0 = (w - total) // 2
    yt = (h - th) // 2
    stamp(im, t, x0, yt, top_tones, top_shadow, outline=2)
    stamp(im, s, x0 + tw + gap, yt + th - sh, ('gold2', 'gold1', 'gold0'), [(2, 2, 'pink0')], outline=1)
    for i in range(bolts):
        b = bolt(flip=(i % 2 == 1))
        bx = 1 if i % 2 == 0 else w - b.width - 1
        im.alpha_composite(b, (bx, (h - b.height) // 2))
    return im


def main():
    made = []
    made.append(emit(banner(None, None, None), 'hud/words/survival.png', (648, 132)))
    made.append(emit(banner('SUPER', ('pink2', 'pink2', 'pink1', 'pink0'), [(3, 3, 'ink1'), (2, 2, 'night1')], bolts=2),
                     'hud/words/super_survival.png', (648, 132)))
    ultra_tones = ('cyan2', 'cloth1', 'gold2', 'gold1', 'gold0')
    # 粉紅、青兩層錯位落影：街機 CRT 的色偏感，只有 ULTRA 用
    ultra_shadow = [(3, 3, 'pink1'), (-2, 2, 'cyan1'), (2, 2, 'ink1')]
    made.append(emit(banner('ULTRA', ultra_tones, ultra_shadow, bolts=2), 'hud/words/ultra_survival.png', (648, 132)))
    # 過場的大字：ULTRA 單字＋兩側閃電
    big = blank((110, 34))
    u, uw, uh = letters('ULTRA', 3)
    stamp(big, u, (110 - uw) // 2, (34 - uh) // 2, ultra_tones, ultra_shadow, outline=2)
    big.alpha_composite(bolt(), (0, 11))
    big.alpha_composite(bolt(flip=True), (103, 11))
    made.append(emit(big, 'hud/words/ultra_big.png', (660, 204)))
    print(f'KO 字標 {len(made)} 張')


if __name__ == '__main__':
    main()
