# -*- coding: utf-8 -*-
"""Hypno Monkey 2026-11-20: hand-drawn frame acts for H1-H5 and the Scatter (house-rules C1b). The game has no Wild.
Stone 11-20: 「Sumo Monkey、Hypno Monkey 可以做」. Method: wp/.claude/skills/game-reskin/references/frame-animation.md 「圖騰也可以用」.
Layout = template A (Pickle Panic / Plumed Altar): cut-out objects, one sheet of four drawings (1-4 and 5-8); drawings 1 and 8
are the rest state (for scale; the game keeps its own art).

References are the SHIPPED symbols static/assets/sprites/hypnoSymbols/<sym>.png (512 px). The scatter reference is the shipped
s.png (paddle + script-drawn sunburst + SCATTER ribbon, the 11-18 badge from design/scatter_badge/build_scatter_badge.py), not
design/scatter_badge/src/s.png (clipped cap, 20 px off).
Ground colour per symbol, by measurement (share of opaque pixels with hue 250-335 deg, sat>60, val>60): H3 crystal ball 68 %,
S paddle 26 %, every other symbol 0 %. So H3 and S go on flat green #00FF00 (frame-animation.md pit 12), the rest on magenta.

    /Applications/anaconda3/bin/python3 build_order.py
"""
import os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(APP, 'static/assets/sprites/hypnoSymbols')
GAME = 'Hypno Monkey'
ROLLOUT = '/Users/stone/stake-engine/new-games/_symbol-frames-rollout'
COMBINED = os.path.join(ROLLOUT, 'MESSAGE_to_codex_20261120_sumo_hypno.txt')
OTHER = '/Users/stone/stake-engine/wp-banandit/apps/SumoMonkey/design/圖騰逐格_20261120/order_items.json'

GROUNDS = {'magenta': ((255, 0, 255), 'magenta #FF00FF', '洋紅 #FF00FF'),
           'green': ((0, 255, 0), 'green #00FF00', '綠 #00FF00')}

# written from the shipped art (no symbol style line exists in the repo): circus props, dark outline, cel shading with soft
# painted highlights. The shipped PNGs are soft enlargements of ~100 px drawings, so the prompt asks for crisp lines at the
# same simplicity rather than copying the blur.
STYLE = ('Original hand-drawn circus cartoon game symbol, matching the reference image exactly: one clean dark brown-black outline '
         'around every shape (slightly heavier on the outside), simple cel shading in two or three flat tone steps, and the same soft '
         'painted highlights and glossy shine as the reference image, in exactly its colours. The reference image is an enlargement of '
         'a small drawing: draw the same simple shapes with crisp clean lines, adding no extra detail, texture or ornament. No 3D render, '
         'no photo-realism, no bloom or glow, no lens flare, no noise or grain, no halftone. No text, letters, numbers, logos or '
         'watermark anywhere. No people, no animals, no hands.')
HEAD = ('Canvas 1792x1024 px (keep the generator\'s native size if it differs; do not stretch or crop).\n'
        'Reference image 1: {ref} (the approved symbol: the REST state).\n'
        '(For the second sheet of the same symbol, also attach the first accepted sheet of this order, so shapes, colours, line weight '
        'and scale stay identical.)\n\n')
LAYOUT = ('LAYOUT: one wide image, canvas 1792x1024 px, showing the SAME object FOUR times side by side as four consecutive drawings of one '
          'hand-drawn animation, read left to right. Imagine the canvas divided into four equal vertical columns: one object per column, '
          'centred in its column, about {size} px wide at rest, all four at exactly the same scale and in the same proportions as the '
          'reference image, never touching each other, with at least 30 px of empty background between neighbours and at every canvas '
          'edge. {room}The FIXED PARTS named below sit at exactly the same place and height in every column. It is the same object in every '
          'drawing: identical shapes, colours, outlines, shading and highlights as in the reference image; only the parts named under ACTION '
          'change, by a clear but even step from one drawing to the next, like neighbouring key frames of film. No frame numbers, no '
          'labels, no dividing lines, no arrows, no motion lines, no speed lines, no impact stars, no sparkles, no added effects (the game '
          'adds them). BACKGROUND: one perfectly uniform flat {ground} everywhere, no floor, no cast shadow, no gradient.')
START = 'DRAWING 1: exactly the rest state of the reference image. '
END = 'DRAWING 8: exactly the rest state of the reference image again. '
LOW = 'Place each object low in its column (its rest-state bottom edge about 110 px above the bottom of the canvas) so there is room above it: '

SYMS = [
 dict(code='h1', slug='hat-pop', src='h1.png', ground='magenta', size=360, tier='H1 大圖騰（魔術高帽）',
  act_zh='折疊歌劇帽：帽身壓扁→彈起拉高（頂端外擴）→回彈', overlay='遊戲不在上面加東西',
  room=LOW + 'the crown stretches up to about 0.4 of the hat\'s height above its rest top. ',
  obj=('THE OBJECT (the same as in the reference image): a black magician\'s top hat: a tall black crown with soft grey highlights, a red '
       'band around its base, and a wide curled brim.'),
  fixed=('FIXED PARTS: the brim is IDENTICAL in every drawing, as if traced from the reference image. Only the crown and its red band '
         'change, like a collapsible opera hat. Nothing comes out of the hat.'),
  act=('ACTION (the collapsible hat squashes flat and springs up tall; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the crown squashed down to about half its height and a little wider, with two soft folds across it, the band squeezed. '
       'DRAWING 3: the crown springing up, back to about its rest height but narrower, leaning a little to the left. '
       'DRAWING 4: the crown stretched taller than at rest (about 1.3 times), pinched at the waist, leaning a little to the right. '
       'DRAWING 5: the peak: the crown at its tallest (about 1.4 times its rest height), its top flared wider than its base, leaning slightly to the left; the band stretched. '
       'DRAWING 6: the crown dropping back to about its rest height, the top wobbling. '
       'DRAWING 7: the crown slightly squat (about 0.9 times its rest height) and a little wider, the top settling level. ' + END)),
 dict(code='h2', slug='lolly-boing', src='h2.png', ground='magenta', size=270, tier='H2 大圖騰（漩渦棒棒糖）',
  act_zh='糖棍像彈簧彎下去、糖盤甩到另一邊（軟糖般變形）再彈回', overlay='遊戲不在上面加東西',
  room='Leave free space to the right of and above each one: the candy swings out up to about 0.25 of the lollipop\'s height. ',
  obj=('THE OBJECT (the same as in the reference image): a round lollipop: a flat candy disc with a red-and-cream spiral and a glossy '
       'highlight, on a thin white stick that runs down to the lower left.'),
  fixed=('FIXED PARTS: the lower third of the stick is IDENTICAL in every drawing, as if traced from the reference image. The candy disc '
         'keeps exactly the spiral pattern and highlight of the reference (it does not spin). Only the bend of the upper stick and the '
         'position, tilt and squash of the candy disc change.'),
  act=('ACTION (the stick bends like a spring: the candy dips, whips over and wobbles back; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the upper stick bending, the candy dipped down to the left by about a quarter of its width and tilted about 15 degrees to the left. '
       'DRAWING 3: the stick straightening, the candy springing back up, a little past its rest position to the right. '
       'DRAWING 4: the stick bowed to the right, the candy swung up and to the right, tilted about 20 degrees clockwise, squashed slightly wider than tall. '
       'DRAWING 5: the peak: the stick in its deepest curve, the candy at its furthest right, tilted about 30 degrees clockwise and stretched a little taller than wide. '
       'DRAWING 6: swinging back past rest to the left, tilted about 10 degrees to the left, squashed slightly wider than tall. '
       'DRAWING 7: almost back, tilted about 5 degrees clockwise, round again. ' + END)),
 dict(code='h3', slug='crystal-mist', src='h3.png', ground='green', size=320, tier='H3 大圖騰（水晶球，紫）',
  act_zh='球裡升起一縷白霧、捲成一個大漩渦再散掉（球和底座不動）',
  overlay='遊戲在球面上畫兩顆繞圈的淡色墨點（SymbolIdleAccents H3）；播逐格時要關掉或確認不打架',
  room='',
  obj=('THE OBJECT (the same as in the reference image): a crystal ball: a big glossy violet glass sphere with a large white highlight at '
       'its upper left and a small blue highlight at its lower right, sitting on a round brass stand with a rim and small round studs.'),
  fixed=('FIXED PARTS: the brass stand and the round outline of the sphere are IDENTICAL in every drawing, as if traced from the reference '
         'image, and the two glass highlights stay in the same places, on top of everything inside. Only what is seen INSIDE the glass '
         'changes: a ribbon of pale lavender-white mist painted as flat opaque cel shapes (paint, not light: no glow).'),
  act=('ACTION (mist rises inside the ball, coils into a hypnotic spiral and fades; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the violet glass a little darker at the bottom; one small curl of pale mist appears at the bottom inside the sphere. '
       'DRAWING 3: the curl has risen to the middle of the sphere and begun to bend to one side. '
       'DRAWING 4: a ribbon of mist winds from the bottom to the centre in an S-shape. '
       'DRAWING 5: the peak: the mist forms one big spiral filling the sphere, pale bands alternating with violet ones. '
       'DRAWING 6: the spiral breaks into three thinner drifting curls. '
       'DRAWING 7: only one faint wisp is left near the top of the sphere. ' + END)),
 dict(code='h4', slug='bell-ring', src='h4.png', ground='magenta', size=330, tier='H4 大圖騰（手搖鈴）',
  act_zh='鈴身像果凍一樣被搖得變形、口緣張開，鈴錘左右甩出鈴口（木柄不動）',
  overlay='遊戲在鈴口兩側畫兩道墨線弧（SymbolIdleAccents H4）；逐格播放時要確認位置不打架',
  room='',
  obj=('THE OBJECT (the same as in the reference image): a golden brass hand bell: a flared bell body with warm highlights, a round '
       'clapper ball showing under its mouth, and a dark-brown wooden handle rising to the upper right.'),
  fixed=('FIXED PARTS: the wooden handle is IDENTICAL in every drawing, as if traced from the reference image, and the top of the bell where '
         'the handle joins it stays in place. Only the bell body below that (its sides and its mouth) and the clapper change: the body '
         'wobbles like jelly when shaken, the clapper swings.'),
  act=('ACTION (the bell is shaken once and rings; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the bell body squeezed a little narrower and taller, the clapper tucked up inside the mouth. '
       'DRAWING 3: the body bulging wider at the bottom, the mouth flaring open, the clapper swinging to the left, half out of the mouth. '
       'DRAWING 4: the body leaning its mouth to the right, the clapper swung far to the left, poking out below the left rim. '
       'DRAWING 5: the peak: the mouth flared at its widest and the body squashed lower (the ring), the clapper struck against the right inside wall and swung out past the right rim. '
       'DRAWING 6: the body springing back narrower than at rest, the clapper swinging back to the middle. '
       'DRAWING 7: almost back, the mouth only a little wider than at rest, the clapper swinging slightly to the left. ' + END)),
 dict(code='h5', slug='banana-peel', src='h5.png', ground='magenta', size=340, tier='H5 大圖騰（剝一半的香蕉）',
  act_zh='香蕉皮三片往外攤開垂下、果肉伸直拉長，再啪地合回', overlay='遊戲不在上面加東西',
  room=LOW + 'the fruit stretches up to about 0.2 of the banana\'s height above its rest top. ',
  obj=('THE OBJECT (the same as in the reference image): a half-peeled yellow banana: the lower part still in its yellow skin, curving to '
       'the left, three yellow peel flaps hanging open, and the cream fruit standing up out of it.'),
  fixed=('FIXED PARTS: the unpeeled lower body of the banana (the yellow skin below the point where the flaps split) is IDENTICAL in every '
         'drawing, as if traced from the reference image. Only the three peel flaps and the cream fruit change. Nothing falls off.'),
  act=('ACTION (the peel flops wide open, the fruit stretches up, and the peel snaps back; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the three flaps folded inward, hugging the fruit, the fruit squashed a little shorter. '
       'DRAWING 3: the flaps swinging open outward, about halfway down. '
       'DRAWING 4: the flaps wide open and drooping, the fruit straightening and stretching up. '
       'DRAWING 5: the peak: the three flaps fully open, hanging down around the base like petals, the fruit standing straight and tall, about 1.15 times its rest length. '
       'DRAWING 6: the flaps springing back up halfway, the fruit shortening. '
       'DRAWING 7: the flaps flipped slightly past their rest position, close against the fruit, the fruit a little shorter than at rest. ' + END)),
 dict(code='s', slug='paddle-wind', src='s.png', ground='green', size=360, tier='SCATTER（催眠漩渦拍，紫）',
  act_zh='漩渦盤先縮、再轉緊鼓起到最大、再鬆開回原狀（太陽芒、木柄、緞帶不動）',
  overlay='SCATTER 字畫在原圖緞帶上；生圖畫空白緞帶，收圖後緞帶、太陽芒（程式畫的）、木柄一律用原圖像素。遊戲在盤上畫一道淡色弧（SymbolIdleAccents S），播逐格時要關掉',
  room='',
  obj=('THE OBJECT (the same as in the reference image): the SCATTER badge: a round hypnosis paddle with a violet-and-cream spiral on its '
       'disc and a glossy highlight, a short brown wooden handle to the lower left, a spiky red-and-cream sunburst with a gold rim behind the '
       'disc, and a cream ribbon banner across the bottom. In your drawings the ribbon is BLANK: draw no letters on it (the game puts its '
       'word back).'),
  fixed=('FIXED PARTS: the sunburst, the wooden handle and the ribbon are IDENTICAL in every drawing, as if traced from the reference image. '
         'Only the spiral disc changes; it stays a circle centred in the same place, and its highlight stays in the same place.'),
  act=('ACTION (the spiral winds up, swells and unwinds; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the disc slightly smaller (about 95 %), the spiral stripes turned a quarter turn counter-clockwise. '
       'DRAWING 3: the spiral turned a quarter turn clockwise from rest, its stripes a little thinner, winding one turn tighter. '
       'DRAWING 4: the disc swelling to about 105 %, the spiral half a turn clockwise from rest and tighter, its centre darker. '
       'DRAWING 5: the peak: the disc at about 110 %, its edge just touching the gold rim of the sunburst, the spiral three quarters of a turn from rest and at its tightest. '
       'DRAWING 6: the disc back to about 103 %, the spiral loosening. '
       'DRAWING 7: the disc at rest size, the spiral almost back at its rest angle and spacing. ' + END)),
]


# Lettering baked into the shipped art (box in 512-px coordinates, mode): painted out of the REFERENCE only, because the prompt
# asks for a blank strip and a lettered reference would invite the generator to redraw the word. Registration lays the
# shipped lettering back (README.md). Same idea as Bounty Blade round3-wild (blank panel).
BLANK = {'s': ((130, 295, 470, 420), 'ribbon')}

def blank_letters(path, box, mode):
    """Paint baked lettering out of a paper strip/scroll/ribbon (reference image only; registration later re-lays the game's own
    lettering from the shipped art). mode 'holes': ink letters fully inside the paper (the paper's holes); 'ribbon': red letters
    that reach the ribbon's edge (closing of the paper, then red pixels inside it)."""
    im = np.asarray(Image.open(path).convert('RGBA')).copy()
    x0, y0, x1, y1 = box; sub = im[y0:y1, x0:x1].astype(int)
    r, g, b, a = [sub[..., i] for i in range(4)]
    if mode == 'holes':
        paper = (r > 200) & (g > 185) & (b > 150) & (a > 200) & (abs(r - b) < 90)
        paper = ndi.binary_opening(paper, iterations=1)
        lab, k = ndi.label(paper); main = lab == (1 + int(np.argmax(ndi.sum(paper, lab, range(1, k + 1)))))
        filled = ndi.binary_fill_holes(main)
        mask = ndi.binary_dilation(filled & ~main, iterations=5) & ndi.binary_erosion(filled, iterations=2)
        clean = (main & ~mask).astype(float)   # paper away from any letter (letters carry a light halo)
        d7, d25 = ndi.gaussian_filter(clean, 7), ndi.gaussian_filter(clean, 25)
        for c in range(3):   # normalised convolution: the paper's own tone, carried across the letters (coarse scale, then median, where no paper is near)
            med = np.median(sub[..., c][clean > 0])
            f7 = ndi.gaussian_filter(sub[..., c] * clean, 7) / np.maximum(d7, 1e-6)
            f25 = ndi.gaussian_filter(sub[..., c] * clean, 25) / np.maximum(d25, 1e-6)
            fill = np.where(d7 > 0.15, f7, np.where(d25 > 0.02, f25, med))
            sub[..., c] = np.where(mask, fill, sub[..., c])
        sub[mask, 3] = 255
    else:
        cream = (r > 200) & (g > 170) & (b > 120) & (a > 200) & (r - b < 110)
        lab, k = ndi.label(cream); main = lab == (1 + int(np.argmax(ndi.sum(cream, lab, range(1, k + 1)))))
        closed = ndi.binary_fill_holes(ndi.binary_closing(main, structure=np.ones((3, 3)), iterations=14))
        mask = ndi.binary_erosion(closed, iterations=5)
        red = ndi.binary_dilation((r - g > 30) & (r - b > 20), iterations=4)
        mask = mask | (ndi.binary_dilation((r - g > 30) & (r - b > 20), iterations=2) & ndi.binary_erosion(closed, iterations=1))
        clean = (main & ~red & ndi.binary_erosion(closed, iterations=2)).astype(float)   # ribbon cream away from any letter
        for c in range(3):   # normalised convolution: the ribbon's own shading, carried across the letters
            num = ndi.gaussian_filter(sub[..., c] * clean, 9); den = ndi.gaussian_filter(clean, 9)
            fill = num / np.maximum(den, 1e-3)
            sub[..., c] = np.where(mask, fill, sub[..., c])
        sub[mask, 3] = 255
        im[y0:y1, x0:x1] = sub
        return Image.fromarray(im.astype(np.uint8)), int(mask.sum())
    im[y0:y1, x0:x1] = sub
    return Image.fromarray(im.astype(np.uint8)), int(mask.sum())


def flat(src, dst, ground, blank=None):
    im = blank_letters(src, *blank)[0] if blank else Image.open(src).convert('RGBA')
    im = im.resize((1024, 1024), Image.LANCZOS)
    bg = Image.new('RGBA', im.size, GROUNDS[ground][0] + (255,)); bg.alpha_composite(im); bg.convert('RGB').save(dst)


items = []
for S in SYMS:
    ref = f"ref-{S['code']}.png"
    flat(os.path.join(SRC, S['src']), os.path.join(HERE, ref), S['ground'], BLANK.get(S['code']))
    for half, which in (('1to4', 'drawings 1 to 4'), ('5to8', 'drawings 5 to 8')):
        name = f"{S['code']}-{S['slug']}-{half}"
        style = STYLE if S['code'] == 'w' else STYLE + ' The object has no face, eyes or mouth.'
        body = (HEAD.format(ref=ref) + style + '\n\n'
                + LAYOUT.format(size=S['size'], room=S['room'], ground=GROUNDS[S['ground']][1]) + '\n\n'
                + S['obj'] + '\n\n' + S['fixed'] + '\n\n' + S['act'] + 'This image shows ' + which + '.')
        open(os.path.join(HERE, name + '.txt'), 'w', encoding='utf-8').write(body.strip() + '\n')
        items.append(dict(name=name, ref=ref, second=(half == '5to8')))

json.dump(dict(game=GAME, folder=HERE, items=items), open(os.path.join(HERE, 'order_items.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---- contact sheet: every input image with its symbol, act, layout and ground ----
def font(size):
    for p in ('/System/Library/Fonts/PingFang.ttc', '/System/Library/Fonts/Hiragino Sans GB.ttc', '/System/Library/Fonts/STHeiti Medium.ttc'):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def overview(path, title, syms):
    """ref at 240 px plus the same ref at 96 px (reel size) beside it, on the dark board colour, and the labels below"""
    T, SM, PAD, LH = 240, 96, 24, 28
    CW = T + 12 + SM
    cols = 4; rows = (len(syms) + cols - 1) // cols
    W = cols * (CW + PAD) + PAD; H = 90 + rows * (T + 7 * LH + PAD)
    sheet = Image.new('RGB', (W, H), (238, 236, 230)); d = ImageDraw.Draw(sheet)
    d.text((PAD, 24), title, fill=(30, 30, 30), font=font(30))
    for i, S in enumerate(syms):
        x = PAD + (i % cols) * (CW + PAD); y = 90 + (i // cols) * (T + 7 * LH + PAD)
        ref = Image.open(os.path.join(HERE, f"ref-{S['code']}.png"))
        sheet.paste(ref.resize((T, T), Image.LANCZOS), (x, y))
        cut = Image.open(os.path.join(SRC, S['src'])).convert('RGBA').resize((SM, SM), Image.LANCZOS)
        tile = Image.new('RGBA', (SM, SM), (52, 60, 84, 255)); tile.alpha_composite(cut)
        sheet.paste(tile.convert('RGB'), (x + T + 12, y + T - SM))
        d.text((x + T + 12, y + T - SM - 24), '96 px', fill=(90, 90, 90), font=font(16))
        f = font(18); ty = y + T + 8
        lines = [f"{S['code']}-{S['slug']}", S['tier'], S['act_zh'],
                 f"四格（1–4／5–8）· 底色 {GROUNDS[S['ground']][2]}", f"輸入圖 ref-{S['code']}.png ← {S['src']}"]
        for ln in lines:
            while d.textlength(ln, font=f) > CW:
                k = len(ln)
                while d.textlength(ln[:k], font=f) > CW: k -= 1
                d.text((x, ty), ln[:k], fill=(30, 30, 30), font=f); ty += LH; ln = '  ' + ln[k:]
            d.text((x, ty), ln, fill=(30, 30, 30), font=f); ty += LH
    sheet.save(path, quality=90)

overview(os.path.join(HERE, 'order_overview.jpg'),
         f'{GAME} 圖騰逐格生圖單 2026-11-20：{len(SYMS)} 個圖騰 × 2 張（右邊小圖＝96 px 盤面大小）', SYMS)

# ---- one combined message for both games (Stone: 「四則訊息弄成一則」) ----
def write_combined():
    games = []
    for p in (os.path.join(HERE, 'order_items.json'), OTHER):
        if os.path.exists(p):
            games.append(json.load(open(p, encoding='utf-8')))
    games.sort(key=lambda g: g['game'] != 'Sumo Monkey')
    n = sum(len(g['items']) for g in games)
    msg = [f'摳爹：{"＋".join(g["game"] for g in games)} 圖騰逐格關鍵格，共 {n} 項（每個圖騰 2 張）。', '',
           '每一項的提示詞在同名 .txt，整份貼上，不要改寫。',
           '交原始輸出：不要去背、不要裁切、不要縮放、不要拆層；檔名照下面，放回該項所在的資料夾。',
           '新圖；參考圖 1 照 txt 附上；同一個圖騰的第二張（5to8）再附同一組第一張（1to4）的結果當參考圖 2（a 配 a、b 配 b）；各出 2 張。',
           '底色照 txt 寫的（大多是洋紅 #FF00FF；催眠猴的水晶球和 SCATTER 是綠色 #00FF00，因為它們本身是紫色）。']
    k = 0
    for g in games:
        msg += ['', f'【{g["game"]}】資料夾：{g["folder"]}/']
        for it in g['items']:
            k += 1
            ref = os.path.join(g['folder'], it['ref'])
            msg.append(f'{k}. {it["name"]}：提示詞 {os.path.join(g["folder"], it["name"] + ".txt")}；參考 {ref}'
                       + ('＋同組 1to4 的結果' if it['second'] else '')
                       + f' → 存 {it["name"]}-a.png、{it["name"]}-b.png')
    os.makedirs(ROLLOUT, exist_ok=True)
    open(COMBINED, 'w', encoding='utf-8').write('\n'.join(msg) + '\n')
    return k

print(len(items), 'items;', write_combined(), 'in the combined message')
