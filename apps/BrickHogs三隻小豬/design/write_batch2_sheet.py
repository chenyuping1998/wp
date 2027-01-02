"""Brick Hogs 第 2 批生圖單：其餘全部，一次開齊。

    python design/write_batch2_sheet.py

姿勢表在 pig_poses.py；中間格同一輪做：cels/build_pig_inputs.py。每項只生 1 張。
"""
import re
from pathlib import Path

import pig_poses as pp

HERE = Path(__file__).resolve().parent
SRC = HERE / 'source'
PROP = HERE.parents[3] / 'proposals' / 'BrickHogs三隻小豬'
STYLE = re.search(r'### 1-3.*?```text\n(.*?)\n```', (PROP / 'BRICKHOGS_美術需求單.md').read_text('utf8'), re.S).group(1)
GREEN, MAGENTA = 'green #00ff00', 'magenta #ff00ff'
WIN = r'E:\stake\wp\apps\BrickHogs三隻小豬\design'
PY = rf'& "E:\stake\math-sdk\env\Scripts\python.exe" "{WIN}\cels\build_pig_inputs.py"'


def key_of(code):
    """主體有綠色的用洋紅底，其他用綠底"""
    return MAGENTA if code.split('-')[0] in ('P2', 'B1', 'B2', 'B3', 'H5', 'L2', 'L4', 'S') else GREEN


def bg(k):
    w, h = k.split()
    return f'Background: one flat pure {w} {h} everywhere, edge to edge, no gradient and no noise. Do not use that pure {w} anywhere in the subject.'


def cells(ps):
    return ' '.join(f'Cell {i}: {p}.' for i, p in enumerate(ps, 1))


def layout(n, what, extra, k):
    empty = f' Cells {n + 1} to 8 stay completely empty background.' if n < 8 else ''
    return (f'Layout: the 1792x1024 canvas is a grid of 2 rows x 4 columns of equal cells (each 448x512 pixels), read left to right, top row first (cell 1 to cell {n}).{empty} One {what} per cell, never touching the cell edges or another '
            f'drawing, every drawing at exactly the same scale, the same pixel size and the same fixed camera. {extra} Only the pose changes from cell to cell, like neighbouring frames of a hand-drawn animation, and neighbouring cells must be '
            f'clearly different at a glance. No frame numbers, labels, grid lines, borders, motion lines, flashes, particles, glow, ground shadows or background objects. {bg(k)}')


def refs(*r):
    return '、'.join(f'`{x}`' for x in r)


def sheet(*parts):
    return '\n\n'.join((STYLE, *parts))


SECTIONS, SHEETS = [], {}      # SHEETS：動作代號 → 格數，build_pig_inputs.py 用
PIX = '`ref_pixelsize.png` shows only how BIG the pixels must be: every art pixel is one 20x20 square block.'
SMALL = ('Canvas 1254x1254. The object is a small sprite, at most 42 art pixels wide and 42 tall, and every art pixel is a 20x20 screen pixel block on one grid. One object only, centred, with empty background of at least 16% of the canvas on '
         'every side. No detail smaller than 2x2 art pixels, except the outline, the paper rim and highlights. No card, no plate and no frame behind it.')

# ── A 靜止圖 ─────────────────────────────────────────────────────────────────────
LOW = ' Plain and quiet: this is a low-value symbol, calmer than the attached cauldron.'
STILLS = {
    'H2': 'Object: a weather vane. One plump golden metal rooster with a red comb and a fan of red tail feathers stands on a thick horizontal steel arrow pointing RIGHT, on a short pole with a small round base. Rooster, arrow and pole are separate shapes, because the rooster will spin. No letters.',
    'H3': 'Object: a fireplace bellows lying on its side, nozzle pointing RIGHT. Two thick wooden boards with handles at the left, a fat red pleated leather bag between them, a steel nozzle. The bag is half open, so the three or four big pleats are easy to read. Boards, bag and nozzle are separate shapes, because it will open and clap shut.',
    'H4': 'Object: a square barn lantern seen from the front: red metal roof and base, four posts, one glass door, one fat yellow flame inside with an orange edge, a big round carrying handle standing clear above the roof. Handle, door, flame and body are separate shapes. The flame is solid colour, no halo.',
    'H5': 'Object: a round woven basket with a wide rim, heaped with three big apples, two red ones and one green one in the middle with a leaf. Each apple is a complete separate shape with its own outline, because the apples will jump out. The weave is only a few big blocks.',
    'L2': 'Object: one fat round turnip, white below and dusty pink on top, with a short pointed root and three broad green leaves standing up, clearly separate from each other.' + LOW,
    'L3': 'Object: one fat mushroom, a wide dusty-blue cap with three big pale dots and a thick cream stem. Cap and stem are separate shapes with a clear line between them.' + LOW,
    'L4': 'Object: one four-leaf clover, four fat heart-shaped green leaves round a small centre with clear gaps between the leaves, and a short curved stem.' + LOW,
}
A = [(f'{c}-still', f'{c} {pp.SYM[c][0]}', refs('batch-01/S1-H1.png', 'batch-01/S1-L1.png', 'batch-00/ref_pixelsize.png'), '42×42', sheet(
    f'Three drawings are attached. The cauldron and the acorn are finished symbols of the same game: match their outline, paper rim, shading, size and finish. {PIX} Do not draw any of them.', body, SMALL, bg(key_of(c)))) for c, body in STILLS.items()]
A += [(f'B3-c{n}', f'磚屋：{n} 根煙囪', refs('batch-02/ref_B3.png', *(['batch-02/B3-c1.png'] if n == 2 else [])), '62×40；程式升級用', sheet(
    f'The attached drawing is the finished brick house. Draw the same house again, exactly the same size, parts and colours, with {t}. Nothing else changes.',
    'Canvas 1254x1254, the same pixel size as the attached house. One object only, centred. No smoke.', bg(MAGENTA)))
    for n, t in ((1, 'ONE thick red brick chimney on the RIGHT side of the blue roof'), (2, 'TWO thick red brick chimneys, the same one on the RIGHT side of the blue roof and a second one on the LEFT side'))]
SECTIONS.append(('A. 靜止圖', '其他段要拿這段當參考，**最先生**。', A))

# ── B 小豬 ──────────────────────────────────────────────────────────────────────
items = []
for c, p in pp.PIGS.items():
    for act, zh, total, when, poses in pp.PIG_ACTS:
        n = SHEETS[f'{c}-{act}'] = len(poses[c])
        items.append((f'{c}-{act}', f'{p["zh"]}：{zh}', refs(p['ref']), f'{total} 張（{n} 關鍵）；{when}', sheet(
            f'Character (match the attached reference exactly): {p["who"]}. Three-quarter side view facing RIGHT. Same face, same clothes, same colours, same proportions in every cell.',
            layout(n, 'full-body figure', "In every cell the feet stand on that cell's own ground line at 95% of the cell height unless the pose leaves the ground; standing upright the figure is 68% of the cell height, so there is free room above the "
                   'head. The figure faces RIGHT, toward the game board, and stays fully inside its own cell, props included. Every prop appears exactly once, and only in the cells that name it.' + (' The wooden door is the only extra prop.' if act == 'sigh' else ''), key_of(c)),
            f'Let the {p["loose"]} trail one frame behind the body.', cells(poses[c]))))
SECTIONS.append(('B. 三隻小豬', '待機的呼吸由程式做，眨眼在中間格單裡。', items))

# ── C 大野狼 ─────────────────────────────────────────────────────────────────────
items = []
for act, zh, total, when, poses in pp.WOLF_ACTS:
    n = SHEETS[f'W1-{act}'] = len(poses)
    items.append((f'W1-{act}', f'大野狼：{zh}', refs('batch-00/W1-wolf-idle.png', *(['batch-01/S1-W2.png'] if act in ('inhale', 'blow') else [])), f'{total} 張（{n} 關鍵）；{when}', sheet(
        f'Character (match the attached reference exactly): {pp.WOLF_WHO}. Three-quarter side view facing LEFT. Head, hands, shorts and feet keep the same size in every cell; only chest, belly and cheeks may swell.'
        + (' The second attached drawing shows the swollen chest and cheeks, but its heels must be off the ground.' if act in ('inhale', 'blow') else ''),
        layout(n, 'full-body figure', "In every cell the feet stand on that cell's own ground line at 95% of the cell height; standing upright the figure is 70% of the cell height and its feet are a little RIGHT of the cell centre, so there is free room at "
               'the left. The figure faces LEFT, toward the game board, and stays fully inside its own cell, tail included. Never draw breath, wind or sound.', GREEN),
        'Let the ears, the neck fur and the tail trail one frame behind the body.', cells(poses))))
SECTIONS.append(('C. 大野狼', '待機 12 格在中間格單裡。', items))

# ── D 房子 ──────────────────────────────────────────────────────────────────────
items = []
HOUSE = ('The flat patch of grass is exactly the same in every cell and never moves; it is 74% of the cell width and its lower edge is at 84% of the cell height. Roof, walls and door are separate pieces of thick card. Loose pieces stay above the '
         'grass patch, not further out than its left and right ends and not higher than one and a half times the house. {x}')
for b, h in pp.HOUSES.items():
    for act, zh, total, ps, x in (('build', '蓋起來', 12, pp.BUILD, 'The house is a pop-up book page: it unfolds from flat card, hinged at the ground.'), ('shake', '被吹得發抖', 8, pp.SHAKE[b], 'The wind comes from the right, but never draw it.'),
                                  ('fall', '倒掉', 14, pp.FALL.get(b), 'The wind comes from the right and pushes everything to the LEFT, but never draw it.'), ('win', '中獎', 15, pp.WIN[b], 'The light in the door is one flat yellow shape, no glow.')):
        if not ps: continue
        n = SHEETS[f'{b}-{act}'] = len(ps)
        items.append((f'{b}-{act}', f'{h["zh"]}：{zh}', refs(h['ref']), '8 張全畫，不補中間格' if total == 8 else f'{total} 張（{n} 關鍵）', sheet(
            f'Object: {h["who"]}, exactly as in the attached drawing: same parts, same colours, same number of art pixels.', layout(n, 'house', HOUSE.format(x=x), MAGENTA), cells(ps))))
n = SHEETS['B3-chimney'] = len(pp.CHIMNEY)
items.append(('B3-chimney', '磚屋：冒出煙囪', refs('batch-02/ref_B3.png', 'batch-02/B3-c1.png'), f'12 張（{n} 關鍵）', sheet(f'Object: {pp.HOUSES["B3"]["who"]}, exactly as in the attached drawings.', layout(n, 'house', HOUSE.format(x='No smoke.'), MAGENTA), cells(pp.CHIMNEY))))
for b, h in pp.HOUSES.items():
    items.append((f'{b}-parts', f'{h["zh"]}：拆件', refs(h['ref']), '5 件；程式補動作用', sheet(f'The attached drawing is {h["who"]}. Draw the same house taken apart into separate pieces.',
        'Five separate pieces with wide empty gaps, none touching: (1) the roof, complete; (2) the front wall, complete up to its top edge, also the part normally hidden by the roof, with an empty dark doorway; (3) the door alone; (4) three loose bits of the building '
        'material in different sizes; (5) the flat patch of grass alone. All pieces at the same scale and pixel size as the attached house.', 'Canvas 1792x1024.', bg(MAGENTA))))
SECTIONS.append(('D. 房子', '`ref_B2.png`（牆改成木頭褐）、`ref_B3.png`（去掉外圈黑線）已做好，在 `batch-02/`，一律照這兩張，不要用第 0 批的原圖。', items))

# ── E 獎圖 ──────────────────────────────────────────────────────────────────────
items = []
for s, (zh, ref, what, act, land, _idle) in pp.SYM.items():
    for a, azh, ps, note in (('act', '中獎小戲', act, '15 張（7 關鍵），最後回到靜止圖'), ('land', '停輪落地', land, '8 張全畫，不補中間格')):
        n = SHEETS[f'{s}-{a}'] = len(ps)
        items.append((f'{s}-{a}', f'{s} {zh}：{azh}', refs(ref), note, sheet(f'Object: {what}, exactly as in the attached still.', layout(n, 'drawing',
            'At rest the drawing is 56% of the cell height and its lowest point is at 78% of the cell height, so there is free room on every side for the moves. The attached still shows the exact design: same parts, same colours, same proportions in every cell. Use the same number '
            'of art pixels as the still.', key_of(s)), cells(ps))))
SECTIONS.append(('E. 獎圖動作', '待機 12 格在中間格單裡。', items))

# ── F 場景 ──────────────────────────────────────────────────────────────────────
SC = STYLE.replace('limbs stand clear of the body, joints slightly bent, generous empty space around the silhouette', 'clear space around each shape') + ' No people and no animals.'
LAND = 'Canvas 1792x1024, every art pixel one crisp square block of the same size, about 7 screen pixels, the same as the attached drawing. The scene fills the whole canvas, no border.'
PORT = ('Canvas 1024x1792, every art pixel one crisp square block of about 7 screen pixels. The scene fills the whole canvas, no border. The game board covers the middle half of the height, so that part is only calm sky and simple hills; the recognisable '
        'objects stand in the top quarter and the bottom quarter, inside the middle 82% of the width.')
SAME = ('Keep the composition of the attached drawing exactly: the same bare tree trunk at the left, the same fence, the same windmill tower at the right, the same hill lines, the same grass line at 59% of the height, the same darker band for the buttons at the '
        'bottom. The tree has NO leaves and the windmill has NO sails, because they move and are delivered separately. Only the time of day, the colours and the small things named here change. The middle 56% of the width is hidden by the game board: no objects there.')
TALL = ('Scene: the same place as the attached drawing, recomposed for a tall screen. TOP quarter: sky with one cloud, the bare tree top at the left without leaves, the windmill roof with its round hub at the right without sails. MIDDLE: calm sky and simple hills. '
        'BOTTOM quarter: the white fence and the tree foot at the left, the windmill door at the right, flat clear grass across the full width for a character to stand on, and a plain darker band along the bottom.')


def loose(rows, scene):
    return '\n\n'.join([SC, f'The attached drawings are the {scene} these parts belong to, and the daytime version of the parts. Match shapes, pixel size, outline and paper edge; take the colours and light from the scene. Do not draw the scene.',
                        'Separate loose parts, far apart, none touching another or the canvas edge:\n' + '\n'.join(f'{i}. {t}' for i, t in enumerate(rows, 1)) + '\nEvery part is complete, with empty background all around it.',
                        'Canvas 1536x1024, the same pixel size as the attached parts.', bg(MAGENTA)])


SAILS = 'Top right: the same windmill sail wheel seen straight from the front, four identical sails in a perfect upright cross, the round hub in the exact centre'
items = [('BG-main-port', '主遊戲：直式', refs('batch-01/S1-bg-main.png'), '292×512', '\n\n'.join([SC, TALL, PORT]))]
for c, zh, sky, more, rows in (
    ('straw', 'STRAW NIGHT 黃昏入夜', 'Dusk turning into night: flat sky bands from deep blue at the top to violet and warm peach at the horizon, a few single plain dots as stars, blue-green hills. The windmill window and door gap are lit warm yellow.',
     'Two round haystacks stand on the grass line, one behind the fence and one beside the windmill.',
     ['Top left: the same round apple tree crown with five apples, in dusk colours.', SAILS + ', in dusk colours.', 'Bottom left: one round haystack with a few long straws sticking out at the top, about 50 art pixels wide.', 'Bottom right: one flat violet evening cloud.']),
    ('brick', 'BRICK NIGHT 火紅晚霞', 'A blazing sunset: flat sky bands of brick red, orange and gold, a big flat half sun low behind the hills at the far left, warm brown-green hills, golden light on every left edge.',
     'A low unfinished red brick wall stands on the grass line beside the windmill, and the windmill has one short brick chimney at its foot.',
     ['Top left: the same round apple tree crown with five apples, in sunset colours.', SAILS + ', in sunset colours.', 'Bottom left: one long flat orange sunset cloud.', 'Bottom right: four round puffs of flat cream chimney smoke, from small to big, apart from each other.']),
    ('moon', 'WOLF MOON 滿月藍夜', 'A clear blue night: a huge pale full moon at the upper left behind the tree, flat bands of clear blue sky, silver-blue hills, cool light. Keep clear mid-tones and visible detail everywhere, no large black areas.',
     'The tree trunk is the same shape but pale and dead. The windmill window is lit warm yellow.',
     ['Top left: a crown of bare twisted branches with only six small dry leaves, as wide as the daytime tree crown.', SAILS + ', ragged sails with two small holes, in moonlight colours.', 'Bottom left: one flat silver-blue night cloud.',
      'Bottom right: one flat paper bat three times, same size, about 30 art pixels wide: wings up, wings level, wings down.'])):
    items += [(f'BG-{c}', f'{zh}：橫式', refs('batch-01/S1-bg-main.png'), '512×300', '\n\n'.join([SC, f'Scene: {sky} {more}', SAME, LAND])),
              (f'BG-{c}-port', f'{zh}：直式', refs(f'batch-02/BG-{c}.png', 'batch-02/BG-main-port.png'), '292×512', '\n\n'.join([SC, 'The first attached drawing gives the time of day, colours and objects; the second gives the tall composition to keep.', TALL, PORT])),
              (f'BG-{c}-parts', f'{zh}：可動物件', refs(f'batch-02/BG-{c}.png', 'batch-01/S1-bg-parts.png'), f'{len(rows)} 件', loose(rows, 'scene'))]
SECTIONS.append(('F. 場景', '三個夜景的構圖跟白天完全一樣，翻書頁時才接得上。會動的物件從底圖拿掉、另外一張交。', items))

# ── G 介面 ──────────────────────────────────────────────────────────────────────
PLATE = 'Every blank face is one completely plain flat colour, because the game writes there.'


def ui(body, k=GREEN, canvas='Canvas 1792x1024, every art pixel one crisp square block of the same size, about 7 screen pixels.'):
    return sheet('The attached drawings show the material, outline, paper edge and light to match. Everything is seen straight from the front.', body, canvas, bg(k))


MODE = ('Canvas 1254x1254, every art pixel one crisp block of about 10 screen pixels. The picture fills the whole canvas, with a flat simple background in large paper-cut shapes. One clear subject, big and centred. No text, no numbers, no frame.')
SEL = ('Canvas 1024x1536, every art pixel one crisp block of about 5.3 screen pixels. The picture fills the whole canvas. A pig will stand in front of it, so the lower two thirds of the middle stay calm and there is a flat floor across the bottom fifth. Nobody in it, no text, no frame.')
mode = lambda b: sheet('The attached drawings show the exact design of the characters and objects.', b, MODE)
F, P3, W = 'batch-01/S1-frame.png', 'batch-00/P3-mason.png', 'batch-00/W1-wolf-idle.png'
SECTIONS.append(('G. 字標與介面', '金額、次數、倍率由程式寫，牌面一律留白。', [
    ('UI-page', '翻頁轉場：紙頁、捲邊', refs(F), '2 件', ui('Two separate pieces with a wide empty gap. Left: one tall blank storybook page, cream paper, slightly darker at its left edge, 120 art pixels wide and 138 tall. Right: the curling edge of a turning page as one tall vertical strip, 30 art pixels wide and 138 tall, '
        'cream front, tan back, straight and the same from top to bottom. ' + PLATE)),
    ('UI-books', '開場立體書：翻開的過程', refs('batch-01/S1-S.png'), '6 張關鍵，免費遊戲開場', sheet('Object: the attached storybook, much bigger and WITHOUT the little house: thick dark red covers and plain cream pages.', layout(6, 'book', 'The lower edge of the book is at 85% of the cell height.', GREEN),
        cells(['shut, lying flat, seen from slightly above', 'the front cover lifted one third', 'the cover standing straight up', 'the cover falling open to the left, pages fanning', 'open, the pages bulging up in the middle', 'open flat, both pages plain and empty']))),
    ('UI-plaque', '免費遊戲牌與結算牌', refs('batch-01/S1-S.png', F), '2 塊', ui('Two separate plaques, one above the other with an empty gap. Top: a wide announcement plaque shaped like an open storybook seen from the front, 200 art pixels wide and 52 tall, dark red cover edge, two blank cream pages without a dark fold in the middle. Bottom: a result '
        'plaque, one blank cream page on a brick-red cloth board with four brass corner caps, 180 art pixels wide and 66 tall. ' + PLATE)),
    ('UI-tiers', '大獎牌四級', refs('batch-01/S1-S.png', F), '4 塊，由簡到繁', ui('Four separate wide award plaques in a grid of 2 rows x 2 columns, each in its own quarter with empty space around it, all with the same blank cream face 100 art pixels wide and 28 tall, getting richer. 1 (top left): straw: a rim of thick straw bundles tied at the corners. '
        '2 (top right): wood: a rim of brown planks with four nails. 3 (bottom left): brick: a red brick rim with brass corner caps. 4 (bottom right): the brick rim with brass corner caps, a small blue roof on top with two chimneys, and a red ribbon on each side. ' + PLATE)),
    ('UI-mult', '倍率牌三級', refs('batch-02/ref_B2.png', 'batch-02/ref_B3.png'), '每塊 56×40', ui('Three separate small hanging signs in one row with wide gaps, each 56 art pixels wide and 40 tall, each with two nails at the top. 1: a straw rim, cream blank face. 2: a brown plank sign, cream blank face. 3: a red brick rim with brass corners, warm yellow blank face. ' + PLATE,
        canvas='Canvas 1792x1024, every art pixel one crisp square block of about 8 screen pixels.')),
    ('UI-spins', '轉數牌與吹氣倒數表', refs(F, W), '2 組', ui('Two groups with a wide empty gap. Left: a tall hanging cloth bookmark, brick red with a cream blank face and a brass ring at the top, 56 art pixels wide and 64 tall. Right: three separate round badges in a row, each 24 art pixels wide, with the head of the attached wolf in side '
        'view facing LEFT: (1) calm, mouth shut; (2) cheeks half full; (3) cheeks as round as balloons. ' + PLATE, canvas='Canvas 1792x1024, every art pixel one crisp square block of about 8 screen pixels.')),
    ('mode-tracks', '模式插圖：狼來了', refs(W), '128×128', mode('Picture: three big wolf paw prints in soft earth leading to a white picket fence, and the two ears and eyes of the wolf peeking over the fence, flat evening-blue background.')),
    ('mode-building', '模式插圖：開工日', refs(P3, 'batch-00/B1-straw-house.png', 'batch-02/ref_B2.png'), '128×128', mode('Picture: the foreman pig from the waist up slapping his trowel to the right, a straw house and a wooden house popping up behind him, flat sunny sky background.')),
    ('mode-straw', '模式插圖：草屋之夜', refs('batch-02/ref_B3.png', 'batch-00/P1-dozy.png'), '128×128', mode('Picture: one brick house standing between two haystacks at dusk, its window lit, the lazy pig asleep leaning against a haystack.')),
    ('mode-brick', '模式插圖：磚屋之夜', refs('batch-02/ref_B3.png'), '128×128', mode('Picture: three brick houses side by side, the middle one bigger and in front, a blazing brick-red and gold sunset with a big flat sun behind them.')),
    ('mode-moon', '模式插圖：狼月', refs(W, 'batch-02/ref_B3.png'), '128×128', mode('Picture: the wolf on a small hill, muzzle straight up, howling in front of a huge pale full moon, four tiny brick houses with lit windows below, clear blue night with visible mid-tones.')),
    ('SEL-P1', '選角卡背景：懶豬', refs('batch-01/S1-bg-main.png'), '192×288', '\n\n'.join([SC, 'Scene: a sunny straw yard: one big round haystack at the left edge, a hammock hanging empty between two posts at the back, a pitchfork leaning at the right edge, warm yellow morning sky.', SEL])),
    ('SEL-P2', '選角卡背景：文青豬', refs('batch-01/S1-bg-main.png'), '192×288', '\n\n'.join([SC, 'Scene: a cosy wooden attic study: a round window with blue sky, a shelf of thick blank books at the left edge, a drawing table with a plain paper roll at the right edge, warm brown planks.', SEL])),
    ('SEL-P3', '選角卡背景：工頭豬', refs('batch-01/S1-bg-main.png'), '192×288', '\n\n'.join([SC, 'Scene: a brick kitchen: a wide red brick wall, a round brick oven with a flat orange fire at the left edge, neat stacks of bricks at the right edge, a small blue-framed window.', SEL])),
    ('LOGO-letters', '字標第一層：字', refs(F, 'batch-02/ref_B3.png', P3), '兩行，英文字逐字核對', '\n\n'.join([STYLE.replace('no text, no letters, no numbers, no logos, ', 'no logos, ').replace('No hard hats, no construction gear, no text, no letters, no numbers, no logos,', 'No hard hats, no construction gear,'),
        'The attached drawings show the material, outline and light to match. Draw only lettering.', 'Lettering: exactly two words on two lines, BRICK on the top line and HOGS on the bottom line, nine letters in total, all capitals, correct spelling. Custom chunky pop-up card letters standing up from the page, each one a separate '
        'piece with its own dark outline, cream paper rim and a clear gap to its neighbours, on a slightly uneven baseline. BRICK is built of big red bricks with pale mortar lines, two or three bricks per stroke. HOGS is plump pig-pink card with one flat lighter top band, and the O is a round pig snout with two '
        'nostrils. Thick card side faces below the letters. Not an existing font, no smooth gradient, no shine.', 'Canvas 1792x1024, every art pixel one crisp block of 7 screen pixels. Nothing behind the letters.', bg(GREEN)])),
    ('LOGO-back', '字標第二層：後方剪影', refs('batch-02/LOGO-letters.png', W), '放在字的後面', ui('Object: one wide backdrop that fits behind the attached lettering: a flat cream open storybook shape, and behind its top edge the dark indigo cut-out of the wolf from the chest up, leaning over from the right with one paw on the edge. The middle is plain. Do not draw the letters.',
        canvas='Canvas 1792x1024, the same pixel size as the attached lettering.')),
    ('LOAD-bg', '讀取頁背景：橫式', refs('batch-01/S1-bg-main.png', W, 'batch-02/ref_B3.png'), '512×300；三隻小豬由程式疊上', '\n\n'.join([STYLE, 'Scene: a wide open pop-up storybook seen from the front, filling the picture. A solid brick house stands on the page at the right of the middle, and behind the hills at the left the huge head and shoulders of '
        'the wolf rise up, cheeks full, looking at the house, drawn in flat calm indigo tones. Clear morning sky with plenty of empty space at the top for the logo. Across the bottom quarter an empty plain grass floor for the pigs to stand on. Cheerful and bright.', LAND])),
    ('LOAD-bg-port', '讀取頁背景：直式', refs('batch-02/LOAD-bg.png'), '292×512', '\n\n'.join([STYLE, 'Scene: the same storybook, house and wolf as the attached drawing, recomposed for a tall screen: empty sky in the top third for the logo, the wolf behind the hills in the middle with the brick house below him, an empty plain grass floor across the bottom '
        'quarter.', 'Canvas 1024x1792, every art pixel one crisp square block of about 7 screen pixels. The scene fills the whole canvas, no border.'])),
]))

ITEMS = [i for s in SECTIONS for i in s[2]]
assert len({i[0] for i in ITEMS}) == len(ITEMS)


def check_refs():
    coming = set()
    for c, _z, ref, *_ in ITEMS:
        for r in ref.strip('`').split('`、`'):
            assert r in coming or (SRC / r).exists(), (c, r)
        coming.add(f'batch-02/{c}.png')


def main():
    check_refs()
    L = ['# Brick Hogs 三隻小豬 — 第 2 批生圖單（其餘全部）', '', '2027-01-02 開單，交 Codex。由 `wp/apps/BrickHogs三隻小豬/design/write_batch2_sheet.py` 產生，**不要手改**。',
         '依據：[美術需求單](BRICKHOGS_美術需求單.md)、[動畫需求單](BRICKHOGS_動畫需求單.md)。中間格同一輪做：[中間格生圖單](BRICKHOGS_中間格生圖單.md)。', '', '第 0 批造型使用者已定稿；第 1 批 7 張全部可用，畫風、大小和顏色都照那 7 張。', '', '## 1. 數量', '', '| 段 | 內容 | 張數 |', '|---|---|---|']
    L += [f'| {t[0]} | {t[3:]} | {len(i)} |' for t, _n, i in SECTIONS]
    L += [f'| | **合計** | **{len(ITEMS)}** |', '', '## 2. ⭐ 要做成方便製作動態的形式', '', '- 每個會動的部件都是獨立的一件，有自己的外框線；手腳不貼身體，關節微彎。', '- 每格都是同一張臉、同一個比例、同一條腳底線。第一格和最後一格照提示詞接回站姿。',
          '- 動作要誇張：縮到遊戲大小，相鄰兩格一眼看得出不同。四周留空間，不碰格子邊。', '- 帽簷、領巾、圍裙、耳朵、尾巴比身體晚一格。', '- 小豬一律朝右，狼一律朝左。', '- 場景裡會動的東西全部另外一張交，底圖把它後面的天空和山丘畫完整。', '- 不畫影子、光暈、灰塵、草屑、風和速度線，這些由程式加。', '- 紙邊畫在深色外框的外面，外面不要再包一圈黑線。', '',
          '## 3. 交件方式', '', f'- 存到 `{WIN}\\source\\batch-02\\`，檔名照代號，例如 `P1-command.png`。附圖路徑從 `{WIN}\\source\\` 算起。', '- 每項只生 1 張，不合格就整張重生、覆蓋同一個檔名。交原始輸出：不去背、不裁切、不縮放、不修圖。', '- **順序**：A → B、C、D、E 可以同時 → F → G。',
          '- 有一張生不出來就先跳過、繼續做別張，最後列出缺哪幾張，不要漏報。', '- **中間格同一輪做完**：每交幾張關鍵格就跑下面這行，會切好關鍵格、做好中間格的輸入圖和提示詞。', '', '```powershell', PY, '```', '',
          '## 4. 收圖時直接退件的情況', '', '- 臉、衣服、帽子、眼鏡跟參考圖不同；鉛筆、抹刀、稻草、門板多一個或少一個。', '- 腳底或草地沒有對齊、碰到格子邊、格子數不對。', '- 像素大小不一致、有模糊或漸層、畫了光暈影子。', '- 出現安全帽或工地用品；牌面上有字；字標拼錯。', '',
          '## 5. 由程式或 Claude 做，不在這批', '', '- 小豬待機的呼吸、盤面震動、風、草屑、木屑、灰塵、紙屑。', '- 獎圖底卡、房子那格的天空、「WILD」小字帶、倍率與金額數字、第五版下注列和買入選單外框、買入圖示（白色房子剪影）、轉輪的狼腳印書籤。', '- 封面和遊戲圖磚：等字標收圖後照 `game-cover-art` 另外開。', '']
    for t, note, its in SECTIONS:
        L += ['---', '', f'## {t}（{len(its)} 張）', '', note, '']
        for n, (c, zh, ref, use, prompt) in enumerate(its, 1):
            L += [f'### {t[0]}-{n} {zh}', '', f'**`{c}.png`**　參考圖：{ref}　用途：{use}', '', '```text', prompt, '```', '']
    (PROP / 'BRICKHOGS_第2批生圖單.md').write_text('\n'.join(L), encoding='utf-8', newline='\n')
    print('第 2 批', len(ITEMS), '張：', '、'.join(f'{t[0]} {len(i)}' for t, _n, i in SECTIONS))


if __name__ == '__main__':
    main()
