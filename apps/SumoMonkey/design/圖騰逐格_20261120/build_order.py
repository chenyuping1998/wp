# -*- coding: utf-8 -*-
"""Sumo Monkey 2026-11-20: hand-drawn frame acts for H1-H4, Wild, Scatter and the prize plate (house-rules C1b).
Stone 11-20: 「Sumo Monkey、Hypno Monkey 可以做」. Method: wp/.claude/skills/game-reskin/references/frame-animation.md 「圖騰也可以用」.
Layout = template A (Pickle Panic / Plumed Altar): cut-out objects, one sheet of four drawings (1-4 and 5-8); drawings 1 and 8
are the rest state (for scale; the game keeps its own art).

References are the CUT-OUTS static/assets/sprites/sumoSymbols/<sym>.png (512 px) on magenta. H1-H4 ship as h<n>_tile.png, which
design/sumo_frame_high_symbols.py builds from those cut-outs (paper tile + salmon rule + cut-out fitted to 0.94 of the tile);
re-running that composite reproduces the shipped tiles exactly (checked 11-20, max pixel difference 0), so the frames are
drawn as cut-outs and composited back onto the same tile after registration (see README.md).

    /Applications/anaconda3/bin/python3 build_order.py
"""
import os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(APP, 'static/assets/sprites/sumoSymbols')
GAME = 'Sumo Monkey'
ROLLOUT = '/Users/stone/stake-engine/new-games/_symbol-frames-rollout'
COMBINED = os.path.join(ROLLOUT, 'MESSAGE_to_codex_20261120_sumo_hypno.txt')
OTHER = '/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/圖騰逐格_20261120/order_items.json'

GROUNDS = {'magenta': ((255, 0, 255), 'magenta #FF00FF', '洋紅 #FF00FF')}

# ART_BRIEF.md section 0 (Sumo Monkey visual direction), as English style block
STYLE = ('Original Japanese manga ink illustration, matching the reference image exactly: nearly monochrome charcoal ink #282828 on '
         'ivory paper #efeadc, fine controlled hatching and cross-hatching inside the shadows, confident uneven hand-inked contours '
         '(the outer contour about twice as heavy as the inner lines), tiny dry-brush nicks at a few edges, and small muted salmon '
         '#b87b60 accents ONLY where the reference image has them. Silver and metal are drawn with ink hatching on paper, never with '
         'metallic sheen. Absolutely no gradients, 3D render, airbrush, glow, bloom, lens flare, uniform grain or halftone, and no '
         'colours outside ink, ivory and salmon. No text, letters, numbers, logos or watermark anywhere. No people.')
HEAD = ('Canvas 1792x1024 px (keep the generator\'s native size if it differs; do not stretch or crop).\n'
        'Reference image 1: {ref} (the approved symbol: the REST state).\n'
        '(For the second sheet of the same symbol, also attach the first accepted sheet of this order, so shapes, colours, line weight '
        'and scale stay identical.)\n\n')
LAYOUT = ('LAYOUT: one wide image, canvas 1792x1024 px, showing the SAME object FOUR times side by side as four consecutive drawings of one '
          'hand-drawn animation, read left to right. Imagine the canvas divided into four equal vertical columns: one object per column, '
          'centred in its column, about {size} px wide at rest, all four at exactly the same scale and in the same proportions as the '
          'reference image, never touching each other, with at least 30 px of empty background between neighbours and at every canvas '
          'edge. {room}The FIXED PARTS named below sit at exactly the same place and height in every column. It is the same object in every '
          'drawing: identical shapes, colours, line weight and hatching as in the reference image; only the parts named under ACTION '
          'change, by a clear but even step from one drawing to the next, like neighbouring key frames of film. No frame numbers, no '
          'labels, no dividing lines, no arrows, no motion lines, no speed lines, no impact stars, no sweat drops, no dust, no added '
          'effects (the game adds them). BACKGROUND: one perfectly uniform flat {ground} everywhere, no floor, no cast shadow, no gradient.')
START = 'DRAWING 1: exactly the rest state of the reference image. '
END = 'DRAWING 8: exactly the rest state of the reference image again. '
LOW = 'Place each object low in its column (its rest-state bottom edge about 110 px above the bottom of the canvas) so there is room above it: '

SYMS = [
 dict(code='h1', slug='trophy-pop', src='h1.png', ground='magenta', size=320, tier='H1 大圖騰（獎盃）',
  act_zh='蓋子彈起、杯身壓扁拉長、蓋子歪著落回', overlay='遊戲不在上面加東西；出貨圖是 h1_tile.png（紙卡＋鮭色框線＋這張去背圖）',
  room=LOW + 'the lid rises up to about 0.35 of the trophy\'s height above its rest position. ',
  obj=('THE OBJECT (the same as in the reference image): a silver sumo championship trophy drawn in ink: a domed lid with a round knob, '
       'a deep bowl with a round chrysanthemum crest on its front, two big curled white feather-plume handles, a slender stem, a stepped '
       'round foot, and salmon-and-ivory ribbons tied in a bow around the stem, their long tails hanging down on both sides of the foot.'),
  fixed=('FIXED PARTS: the stepped foot, the stem, the ribbon bow and both hanging ribbon tails are IDENTICAL in every drawing, as if traced '
         'from the reference image; the ribbon tails never swing or flutter. Only the lid, the bowl (with its crest) and the two plume handles change.'),
  act=('ACTION (the trophy is shaken: its lid pops up and clanks back on; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the bowl squashed a little lower and wider, the lid pressed down onto it, the two plumes squeezed outward. '
       'DRAWING 3: the bowl springs up taller and narrower than at rest; the lid lifts off with a thin gap above the rim, tilted about 10 degrees to the right. '
       'DRAWING 4: the lid well clear of the bowl (a gap about a quarter of the bowl\'s height), tilted about 20 degrees to the right; the plumes flicked upward. '
       'DRAWING 5: the peak: the lid at its highest, about a third of the trophy\'s height above the rim, tilted about 30 degrees so its underside shows; the bowl at its tallest; the plumes standing up and spread wide. '
       'DRAWING 6: the lid dropping, halfway down, tilting back toward level; the bowl back to its rest shape; the plumes falling. '
       'DRAWING 7: the lid landed crooked on the rim, tilted about 8 degrees to the LEFT; the bowl squashed slightly wider than at rest; the plumes drooping a little past their rest shape. ' + END)),
 dict(code='h2', slug='belt-unroll', src='h2.png', ground='magenta', size=360, tier='H2 大圖騰（兩捲相撲腰帶）',
  act_zh='前面黑腰帶的布尾解開、甩成一道浪再捲回', overlay='遊戲不在上面加東西；出貨圖是 h2_tile.png',
  room=LOW + 'the unrolled strip rises up to about 0.4 of the pair\'s height above its rest top. ',
  obj=('THE OBJECT (the same as in the reference image): two rolled sumo belts lying side by side: at the back a salmon-brown belt and in '
       'front a charcoal-black belt, each a thick coil of heavy cloth with an ivory cloud-and-wave pattern on its outer face and a fringe of '
       'straight hanging cords along its lower edge; the black belt has a short loose end tucked at its right side.'),
  fixed=('FIXED PARTS: the salmon-brown belt at the back is IDENTICAL in every drawing, as if traced from the reference image; the lower half '
         'of the black roll and its fringe stay where they are. Only the loose end of the black belt changes: it unrolls from the top of the '
         'black roll. The cords of the fringe stay combed straight along the edge of the cloth, also on the unrolled part.'),
  act=('ACTION (the black belt unrolls a long strip that whips up into a wave and rolls itself back up; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the black roll pulls tighter, a little smaller and lower, its loose end pressed flat against it. '
       'DRAWING 3: the loose end lifts off the top of the black roll as a short flap standing up. '
       'DRAWING 4: a strip about half as long as the roll is wide has unrolled and arches up above the roll, the cloud-and-wave pattern running along it. '
       'DRAWING 5: the peak: the unrolled strip at its longest, about as long as the roll is wide, rising above the roll in one big S-curve, its fringed end curling over to the right at the top; the black roll noticeably thinner. '
       'DRAWING 6: the strip falling back, half rolled up again, a low arch over the roll. '
       'DRAWING 7: rolled back up, the roll slightly fatter and looser than at rest, the loose end flapping down at its right side. ' + END)),
 dict(code='h3', slug='fan-turn', src='h3.png', ground='magenta', size=320, tier='H3 大圖騰（行司軍配）',
  act_zh='扇面繞著柄轉到側面（剩一條邊）再轉回', overlay='遊戲不在上面加東西；出貨圖是 h3_tile.png。流蘇照原圖不動（剛體零件）',
  room='',
  obj=('THE OBJECT (the same as in the reference image): a sumo referee\'s war fan (gunbai): a flat ivory paddle with a lobed rounded top, '
       'a large salmon sun disc in its middle and ink cloud scrolls at its lower corners, mounted on a long black-lacquered staff that runs '
       'diagonally across it, with a round knob at the top, a cord-wrapped grip near the bottom and a salmon tassel hanging from the grip.'),
  fixed=('FIXED PARTS: the staff (the knob, the rod, the cord-wrapped grip and its lower end) and the hanging tassel are IDENTICAL in every '
         'drawing, as if traced from the reference image; the tassel hangs still. Only the flat paddle changes: it turns around the staff as '
         'its axis, so it gets narrower toward the staff and wider again; it never bends.'),
  act=('ACTION (the referee turns the fan edge-on and back, his signal; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the paddle turned a little the wrong way: slightly narrower, the sun disc a slightly upright oval. '
       'DRAWING 3: the paddle turned about 45 degrees the other way: about two-thirds of its width, its thickness showing as a thin dark edge along one side, the sun disc a narrow oval. '
       'DRAWING 4: turned about 70 degrees: the paddle a narrow leaf shape hugging the staff, the sun disc a thin sliver. '
       'DRAWING 5: the peak: exactly edge-on: the paddle seen only as a thin lacquered sliver lying along the staff, the face hidden. '
       'DRAWING 6: turning back: about 45 degrees, two-thirds width again. '
       'DRAWING 7: overshooting a little past the rest position, slightly narrower than at rest on the other side. ' + END)),
 dict(code='h4', slug='zori-stamp', src='h4.png', ground='magenta', size=360, tier='H4 大圖騰（草履一雙）',
  act_zh='前面那隻草履用腳跟翹起、立起來再拍回地上', overlay='遊戲不在上面加東西；出貨圖是 h4_tile.png',
  room=LOW + 'the toe of the front sandal rises up to about 0.4 of the pair\'s height above its rest top. ',
  obj=('THE OBJECT (the same as in the reference image): a pair of woven straw sumo sandals (zori) lying side by side, seen from above at '
       'an angle: ivory straw soles with thick coiled rope edges and black braided thong straps; the sandal on the viewer\'s right lies in '
       'front and overlaps the left one.'),
  fixed=('FIXED PARTS: the left-hand sandal (the one behind) is IDENTICAL in every drawing, as if traced from the reference image. Only the '
         'right-hand (front) sandal changes: it rears up on its heel and slaps back down. Its straps stay on it and keep their shape.'),
  act=('ACTION (a shiko stamp: the front sandal rears up and slaps down; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the front sandal pressed flatter, its heel lifting a hair off the ground. '
       'DRAWING 3: the toe of the front sandal lifts about 20 degrees, its heel still on the ground. '
       'DRAWING 4: the toe up about 45 degrees, the sandal standing on its heel, the woven straw underside starting to show. '
       'DRAWING 5: the peak: the front sandal standing almost upright on its heel (about 70 degrees), its woven straw underside facing the viewer, the toe its highest point. '
       'DRAWING 6: falling back, about 35 degrees. '
       'DRAWING 7: slapped down flat, squashed slightly wider and flatter than at rest, the toe bounced up a little. ' + END)),
 dict(code='w', slug='wild-kiai', src='w.png', ground='magenta', size=340, tier='WILD',
  act_zh='相撲猴頭像大喝一聲（閉眼蓄力→張大嘴吼→回到咧嘴笑），髮髻跳起',
  overlay='WILD 兩字是畫在原圖紙條上的（不是遊戲疊字）；生圖畫空白紙條，收圖後從原圖切下紙條（含字）整塊蓋回，紙條和圓章用原圖像素',
  room='Leave a little free space above each one: the topknot rises up to about 0.15 of the badge\'s height above its rest position. ',
  obj=('THE OBJECT (the same as in the reference image): the WILD badge: a round ink badge with a salmon outer ring around a black disc; '
       'inside it the head of a grinning adult sumo monkey wrestler (a black topknot that breaks out above the ring, shaggy dark fur, ivory '
       'face, heavy angry brows, a big toothy grin); a torn ivory paper strip lies across the bottom of the badge. In your drawings the paper '
       'strip is BLANK: draw no letters on it (the game puts its word back).'),
  fixed=('FIXED PARTS: the round badge (salmon ring and black disc) and the torn paper strip are IDENTICAL in every drawing, as if traced from '
         'the reference image. Only the monkey\'s head changes: brows, eyes, mouth, teeth, cheeks, ears, fur and the topknot. The paper strip '
         'stays in front of the head and hides its chin as in the reference image.'),
  act=('ACTION (the wrestler gives one big kiai shout; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the head pulled down a little, both eyes squeezed shut, the mouth clamped shut in a tight frown, the topknot pressed down. '
       'DRAWING 3: the eyes snap open, the brows shoot up, the mouth starts to open. '
       'DRAWING 4: the mouth open wide in a shout, both rows of teeth showing, the brows furious, the fur along the cheeks puffing out. '
       'DRAWING 5: the peak: the mouth at its widest in a tall roaring shout, the eyes wide with small pupils, the cheek fur bristling out over the ring, the topknot flicked up taller. '
       'DRAWING 6: the mouth half closed into a snarl, the fur settling, the topknot dropping back. '
       'DRAWING 7: the big toothy grin returns, a little wider than at rest, the brows relaxing. ' + END)),
 dict(code='s', slug='torii-scroll', src='s.png', ground='magenta', size=360, tier='SCATTER（鳥居）',
  act_zh='鳥居下的掛軸從下往上捲起、整卷收到繩子下，再一放落下彈回',
  overlay='FS 兩字是畫在原圖掛軸上的；生圖畫空白掛軸，收圖後把原圖 FS 依每張掛軸露出的範圍裁切疊回（捲起時字跟著被捲掉）；鳥居、繩子、穗子用原圖像素',
  room='',
  obj=('THE OBJECT (the same as in the reference image): a small ink torii gate: a curved black top beam over an ivory crossbeam, two ivory '
       'pillars standing on black bases, a thick twisted ivory rope hanging in a sag between the pillars with two salmon tassels, and a long '
       'ivory paper scroll hanging from the middle of the rope, with a wooden roller rod along its bottom. In your drawings the scroll is '
       'BLANK: draw no letters on it (the game puts its lettering back).'),
  fixed=('FIXED PARTS: the whole gate (both beams, both pillars and their bases), the rope and the two tassels are IDENTICAL in every drawing, '
         'as if traced from the reference image; the tassels hang still. The top edge of the scroll stays attached under the rope in the same '
         'place. Only the scroll changes: its bottom rolls up around the roller rod and drops open again.'),
  act=('ACTION (the scroll rolls itself up and drops open again; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the scroll pulled a little longer, the roller rod dipping slightly below its rest position. '
       'DRAWING 3: the roller rod has rolled up a quarter of the scroll; the paper above it flat. '
       'DRAWING 4: rolled up halfway: a thick paper roll hangs in the middle of the gate. '
       'DRAWING 5: the peak: rolled up completely into one fat roll tucked right under the rope; the space between the pillars below it is empty. '
       'DRAWING 6: dropping open: the scroll unrolled three quarters of its length, its bottom swinging slightly toward the viewer. '
       'DRAWING 7: fully open and bounced a little longer than at rest, the roller rod swinging back. ' + END)),
 dict(code='p', slug='plate-wobble', src='p.png', ground='magenta', size=330, tier='P 收集圖騰（獎牌盤，帶數值）',
  act_zh='盤子像落地的硬幣一樣傾斜成橢圓、繞圈搖晃後躺平（整片剛體反應）',
  overlay='遊戲在盤子中心偏下疊一塊數值紙牌（SackBadge，寬 0.61×高 0.31 格，中心在格子中心下方 0.14 格）；盤子中心生圖一律空白。橢圓時紙牌要跟著盤面的垂直比例與中心走，否則會浮在盤外',
  room='',
  obj=('THE OBJECT (the same as in the reference image): a round ceramic prize plate: a completely BLANK ivory centre (the game prints a '
       'value there), a thin salmon ring around it, a broad black rim decorated with white chrysanthemum flowers and ivory wave scrolls, '
       'and a thin ivory outer edge.'),
  fixed=('FIXED PARTS: the plate is rigid: it never bends, it only tilts as one piece, so it is seen as a circle or as an oval. The '
         'decoration on the rim keeps its exact design and order in every drawing, and the centre stays completely blank. The plate\'s centre '
         'stays at the same place in every column.'),
  act=('ACTION (the plate is set down on its edge and settles like a spinning coin; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the top of the plate tipped slightly toward the viewer: a level oval about 90% as tall as wide, a thin band of the plate\'s thickness showing along its top edge. '
       'DRAWING 3: tipped the other way and further: a level oval about 70% as tall as wide, the plate\'s thickness showing as a band along its bottom edge. '
       'DRAWING 4: the low side has rolled round to the left: an oval about 70% as tall as wide, tilted about 15 degrees clockwise, the thickness band along its lower left edge. '
       'DRAWING 5: the peak: the flattest oval, about 60% as tall as wide, tilted about 15 degrees counter-clockwise, the thickness band along its lower right edge. '
       'DRAWING 6: settling: a nearly level oval about 80% as tall as wide, the thickness band along its bottom edge. '
       'DRAWING 7: almost flat: about 95% as tall as wide, a hairline of thickness at the bottom. ' + END)),
]


# Lettering baked into the shipped art (box in 512-px coordinates, mode): painted out of the REFERENCE only, because the prompt
# asks for a blank strip and a lettered reference would invite the generator to redraw the word. Registration lays the
# shipped lettering back (README.md). Same idea as Bounty Blade round3-wild (blank panel).
BLANK = {'w': ((40, 320, 480, 480), 'holes'), 's': ((195, 200, 335, 430), 'holes')}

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
