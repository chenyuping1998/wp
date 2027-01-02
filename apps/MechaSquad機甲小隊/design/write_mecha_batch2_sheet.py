"""Mecha Squad 第 2 批生圖單：其餘全部，一次開齊。產生 proposals/MechaSquad機甲小隊/MECHASQUAD_第2批生圖單.md。

    python design/write_mecha_batch2_sheet.py

姿勢表在 mecha_poses.py；中間格同一輪做：cels/build_mecha_inputs.py。每項只生 1 張。
"""
import importlib.util
from pathlib import Path

import mecha_poses as mp

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('b1', HERE / 'write_mecha_batch1_sheet.py')
B1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B1)
PROP, SRC = B1.S.PROP, HERE / 'source' / 'mecha-squad'
STYLE, GREEN, MAGENTA = B1.S.STYLE, B1.GREEN, B1.MAGENTA
WIN = r'E:\stake\wp\apps\MechaSquad機甲小隊\design'
PY = r'& "E:\stake\math-sdk\env\Scripts\python.exe" "%s\cels\build_mecha_inputs.py"' % WIN


def key_of(code):
    """青色的人物、機甲和三色泰坦用洋紅底，其他用綠底"""
    return MAGENTA if code.split('-')[0] in ('P2', 'F1', 'F2', 'TI') else GREEN


def bg(k):
    word, hexa = k.split()
    return f'Background: one flat pure {word} {hexa} everywhere, including between the cells, no gradient and no noise. Do not use that {word} anywhere in the subject.'


def cells(poses, first=1):
    return ' '.join(f'Cell {i}: {p}.' for i, p in enumerate(poses, first))


def layout(n, what, extra, k, big=False):
    cols, size = (2, '896x512') if big else (4, '448x512')
    full = 2 * cols
    empty = f' Cells {n + 1} to {full} stay completely empty background.' if n < full else ''
    return (f'Layout: the 1792x1024 canvas is a grid of 2 rows x {cols} columns of equal cells (each {size} pixels), read left to right, top row first (cell 1 to cell {n}).{empty} One {what} per cell, '
            f'centred in its cell, never touching the cell edges or another drawing, every drawing at exactly the same scale, the same pixel size and the same fixed camera. {extra} Only the pose changes from cell '
            'to cell, like neighbouring frames of a hand-drawn animation, and neighbouring cells must be clearly different at a glance. No frame numbers, labels, grid lines, borders, motion lines, flashes, '
            f'particles, glow, ground shadows or background objects. {bg(k)}')


def refs(*r):
    return '、'.join(f'`{x}`' for x in r)


SECTIONS = []   # (標題, 說明, [(代號, 中文, 參考圖, 用途, 提示詞)])
SHEETS = {}     # 動作代號 → (拆成幾張的格數清單)：build_mecha_inputs.py 用

# ── A 靜止圖 ─────────────────────────────────────────────────────────────────────
LOW = ' Plain and quiet: this is a low-value symbol, steel grey or dull colours only, much calmer than the attached helmet.'
STILLS = [
    ('H2', 42, 42, 'Object: a toy-like hand drill, side view pointing RIGHT, tilted up a little. A huge ribbed steel cone bit with three thick spiral grooves takes half of the width; a round enamel-red motor body (#c23a2e, '
     '#f4704a) with one ivory band; a chunky ivory pistol grip with a brown trigger. Cone, body, grip and trigger are separate shapes, because the cone will spin.'),
    ('H3', 42, 42, 'Object: a rocket-powered robot glove standing upright. One huge amber enamel fist (#d8941e, #ffd052) with four fat separate fingers and a thumb, sitting in a wide steel cuff with two short ivory fins at the bottom. '
     'The fist and the cuff are clearly two parts with a dark seam, because the fist will fly off. No flame.'),
    ('H4', 42, 42, 'Object: a chunky remote control box, three-quarter view from slightly above. A teal enamel box (#1f8ea0, #66d6d2) with ivory rounded corners, one big steel joystick with a round red ball on top standing in the middle, '
     'two blank round ivory buttons, and a thick three-segment steel antenna at the back left corner. Joystick, antenna and box are separate shapes.'),
    ('H5', 42, 42, 'Object: an old-fashioned oil can. A round squat sage green belly (#6a8468) with one ivory band, a wide steel base ring, a big loop handle on the left, and a long thin steel spout bending up to the RIGHT with a small ball '
     'tip. Belly, handle and spout are separate shapes. No drop, no label.'),
    ('L1', 40, 40, 'Object: one thick steel gear seen straight from the front, eight big square teeth, a wide flat ring and one large round hole through the middle where the background shows.' + LOW),
    ('L3', 42, 42, 'Object: one short fat open-ended steel wrench lying diagonally, the open jaw at the upper right, a round hole in the lower end, one raised bar along the handle.' + LOW),
    ('L4', 38, 42, 'Object: one fat horseshoe magnet standing with its two ends pointing down, the curved body dull dark red (#6e1f22), both ends bare steel, the background visible between the two legs.' + LOW),
]
ZH = {'H2': 'H2 電漿鑽頭', 'H3': 'H3 火箭拳套', 'H4': 'H4 搖桿遙控器', 'H5': 'H5 長嘴油壺', 'L1': 'L1 齒輪', 'L3': 'L3 扳手', 'L4': 'L4 U 形磁鐵'}
SECTIONS.append(('A. 獎圖靜止圖', '其他段要拿這段當參考，**最先生**。每點 20×20 px。', [
    (f'{c}-still', ZH[c], refs('batch1/S1-H1.png', 'batch1/S1-L2.png', 'batch0/ref_M1-pixelsize.png'), f'{w}×{h} 點', '\n\n'.join([
        STYLE, 'Three drawings are attached. The helmet and the spring are finished symbols of the same game: match their outline, shading, size and finish. `ref_M1-pixelsize.png` shows only how BIG the pixels must be: '
        'every art pixel is one 20x20 square block. Do not draw any of them.', body, B1.SMALL.format(w=w, h=h), B1.key(GREEN)])) for c, w, h, body in STILLS]))

# ── B 駕駛員 ────────────────────────────────────────────────────────────────────
items = []
for code, p in mp.PILOTS.items():
    for act, zh, total, when, poses in mp.PILOT_ACTS:
        c, k = f'{code}-{act}', key_of(code)
        n = len(poses[code])
        SHEETS[c] = [n]
        items.append((c, f'{p["zh"]}：{zh}', refs(p['ref']), f'{total} 張（{n} 關鍵）；{when}', '\n\n'.join([
            STYLE, f'Character (match the attached reference exactly): {p["who"]}. Three-quarter side view facing LEFT. Same face, same clothes, same colours and same proportions in every cell.',
            layout(n, 'full-body figure', "In every cell the feet stand on that cell's own ground line at 95% of the cell height unless the pose leaves the ground; standing upright the figure is 68% of the cell height, so there is "
                   'free room above the head. The figure faces LEFT, toward the game board, and stays fully inside its own cell, props included. Every prop appears exactly once.', k),
            f'Let the {p["loose"]} trail one frame behind the body.', cells(poses[code])])))
SECTIONS.append(('B. 駕駛員動作', '待機的呼吸由程式做，眨眼在中間格單裡。', items))

# ── C 機甲 ──────────────────────────────────────────────────────────────────────
items = []
MACT = [('walk', '走路循環', 12, mp.WALK), ('hop', '噴射跳', 12, mp.HOP), ('absorb', '吸核心', 16, mp.ABSORB), ('land', '落地登場', 12, mp.LAND), ('win', '中獎', 15, mp.WIN)]
GROUND = ("Standing still the robot is {h} of the cell height, its feet on that cell's own ground line at 92% of the cell height unless the pose leaves the ground. It faces slightly RIGHT and stays fully inside its own cell. ")
LIT = 'The light comes from straight above and there are no markings on one side only, because the drawings will be mirrored. The energy core and its light are added by the program: never draw them, keep both hands empty and the chest window plain empty glass.'
for m, d in mp.MECHS.items():
    for size, ref, zh, h in (('1', d['small'], '1×1', '50%'), ('2', d['mid'], '2×2', '52%')):
        for act, azh, total, table in MACT:
            c = f'{m}{size}-{act}'
            SHEETS[c] = [len(table[m])]
            walk = ' The six cells are one walking loop on the spot: cell 6 leads back to cell 1. The feet stay under the body, no travel across the cell.' if act == 'walk' else ''
            items.append((c, f'{d["zh"]} {zh}：{azh}', refs(ref), f'{total} 張（{len(table[m])} 關鍵）', '\n\n'.join([
                STYLE, f'Object: {d["who"]}, exactly as in the attached drawing: same parts, same size of head, same colours in every cell. Use the same number of art pixels as the attached drawing, no extra detail.',
                layout(len(table[m]), 'robot', GROUND.format(h=h) + LIT + walk, key_of(c)), f'Let the {d["loose"]} trail one frame behind the body.', cells(table[m])])))
    c = f'{m}2-grow'
    SHEETS[c] = [8]
    items.append((c, f'{d["zh"]}：1×1 變 2×2', refs(d['mid'], d['small']), '16 張（8 關鍵）；第 1 張是小台、最後一張是大台', '\n\n'.join([
        STYLE, f'Object: {d["who"]}, growing from its SMALL form into its BIG form. The first attached drawing is the BIG form, the second is the SMALL form. All cells use one scale and one pixel size: the small robot is '
        'about half as tall as the big one. The program never stretches the drawings, so every step of the growth is a real redrawn mechanical pose: parts slide apart, rods show in the gaps, plates lock in place.',
        layout(8, 'robot', GROUND.format(h='52% (big form) or 25% (small form)') + LIT, key_of(c)), cells(mp.GROW[m])])))
for act, zh, total, when, poses in mp.TITAN:
    parts = [poses[i:i + 4] for i in range(0, len(poses), 4)]
    SHEETS[f'TI-{act}'] = [len(x) for x in parts]
    for i, ps in enumerate(parts):
        c = f'TI-{act}-{"abc"[i]}'
        more = [] if i == 0 else [f'batch2/TI-{act}-a.png']
        same = f' This is sheet {i + 1} of {len(parts)} of one action; match the size, the ground line and the design of the attached first sheet exactly.' if i else ''
        loop = ' The whole action is one walking loop on the spot, no travel across the cell.' if act == 'walk' else ''
        items.append((c, f'泰坦：{zh}（第 {i + 1}／{len(parts)} 張）', refs('batch2/ref_TI.png', *more), f'全套 {total} 張（{len(poses)} 關鍵）；{when}', '\n\n'.join([
            STYLE, f'Object: {mp.TITAN_WHO}, exactly as in the attached drawing: same parts, same colours in every cell. Use the same number of art pixels as the attached drawing.{same}',
            layout(len(ps), 'robot', GROUND.format(h='62%') + LIT + loop, key_of(c), big=True), 'Let the two wing panels trail one frame behind the body.', cells(ps)])))
SECTIONS.append(('C. 機甲動作', '兩個參考圖 `ref_M2-mid.png`、`ref_TI.png` 已把喙改成琥珀色，放在 `batch2/`。泰坦一張只畫 4 格，才畫得下。', items))

# ── D 獎圖 ──────────────────────────────────────────────────────────────────────
items = []
for s, (zh, ref, what, act, land, _idle) in mp.SYM.items():
    wide = s in ('CORE', 'W')
    extra = (f'At rest the drawing is {"62% of the cell width" if wide else "58% of the cell height"} and sits in the middle of the cell, so there is free room on every side for the moves. The attached still shows the exact design: same '
             'parts, same colours, same proportions in every cell. Use the same number of art pixels as the still.')
    for a, azh, ps, note in (('act', '被吸走' if s == 'CORE' else '中獎小戲', act, f'{14 if s == "CORE" else 15} 張（7 關鍵）' + ('；最後核心不見了' if s == 'CORE' else '，最後回到靜止圖')),
                             ('land', '踩出來' if s == 'W' else '停輪落地', land, '8 張全畫，不補中間格')):
        c = f'{s}-{a}'
        SHEETS[c] = [len(ps)]
        items.append((c, f'{s} {zh}：{azh}', refs(ref), note, '\n\n'.join([
            STYLE, f'Object: {what}, exactly as in the attached still.', layout(len(ps), 'drawing', extra, key_of(c)), cells(ps)])))
SECTIONS.append(('D. 獎圖動作', '待機 12 格在中間格單裡。`W-*` 要等第 1 批修改單的 `S1-W-v2`。', items))

# ── E 場景 ──────────────────────────────────────────────────────────────────────
SC = B1.SCENE_STYLE + ' Dithering is allowed in the sky only. No people and no robots.'
LAND = 'Canvas 1792x1024, drawn on a 512x300 pixel grid, every art pixel one crisp square block of the same size (3.5 screen pixels). The scene fills the whole canvas, no key colour.'
PORT = ('Canvas 1024x1792, drawn on a 292x512 pixel grid, every art pixel one crisp square block of the same size (3.5 screen pixels). The scene fills the whole canvas, no key colour. The game board covers the middle half of the height, '
        'so that part stays calm and low contrast; the recognisable objects go in the top quarter and the bottom quarter, inside the middle 82% of the width.')
MID = 'The game board will cover the middle 56% of the width, so draw only a calm, low-contrast surface there. All landmarks stand at the far left and the far right.'
FLOOR = ('A person stands at the far right: give that area a flat solid floor whose back edge is a straight horizontal line at 74% of the canvas height, calm and low contrast below it. ')
PGRID = 'Canvas 1792x1024 on the same 512x300 pixel grid (3.5 screen pixels per art pixel).'


def objects(rows, scene):
    return '\n\n'.join([B1.SCENE_STYLE, f'The attached drawing is the {scene} these objects belong to. Match its pixel size, outline, colours and light exactly.',
                        'Draw the separate objects below with wide empty gaps between them, none touching another or the canvas edge:\n' + '\n'.join(f'{i}. {t}' for i, t in enumerate(rows, 1))
                        + '\nEvery object is drawn complete, because each one rotates or moves by itself.', PGRID, B1.key(GREEN)])


SECTIONS.append(('E. 場景', '會動的物件一律從底圖拿掉、另外一張交，被遮住的地方要畫完整。', [
    ('BG-main-port', '主遊戲機庫：直式', refs('batch1/S1-bg-main-v2.png'), '292×512；要等 v2 底圖', '\n\n'.join([
        SC, 'Scene: the same robot hangar by the sea at dawn as the attached drawing, recomposed for a tall screen. TOP quarter: the empty round fan hole on the left, the steel column with its empty bracket on the right. MIDDLE: the calm '
        'grey-green wall. BOTTOM quarter: the workbench with the tool board on the left, the open door with sea and low sun on the right, and a concrete quay along the bottom.', 'Do not draw any crane, fan, lamp or bird.', PORT])),
    ('BG-city', 'CORE RUSH：夜間城市戰線', refs('batch1/S1-bg-main-v2.png'), '512×300', '\n\n'.join([
        SC, 'The attached drawing shows the style and detail level to match. Do not copy its content.',
        'Scene: a big toy-like city at night seen from a wide raised street, looking straight ahead. Sky in flat bands of deep blue (#171d3c, #2f3f78, #6078b4) with a few single-pixel dots and a big pale moon at the far left.\n'
        '- LEFT side: a tall elevated motorway on round concrete pillars and, behind it, a harbour tower with an empty steel mast.\n- RIGHT side: two chunky apartment blocks with many warm amber windows, and on the near roof an empty round steel '
        f'base for a searchlight.\n- {MID} In the middle only far, flat, dark blue rooftops and sky.\n- {FLOOR}The floor is grey-green asphalt with one plain ivory line.\n'
        'Keep clear mid-tones and visible detail, no large black areas. Nothing is magenta or pink. No damage, no fire.', 'Do not draw searchlights, traffic lights, vehicles, cranes or aircraft. They move, so they are delivered separately.', LAND])),
    ('BG-city-port', '夜間城市：直式', refs('batch2/BG-city.png'), '292×512', '\n\n'.join([
        SC, 'Scene: the same night city as the attached drawing, recomposed for a tall screen. TOP quarter: the moon on the left, the tops of the two apartment blocks and the empty searchlight base on the right. MIDDLE: calm dark blue sky and far '
        'flat rooftops. BOTTOM quarter: the elevated motorway on the left, the asphalt street across the bottom.', 'Do not draw searchlights, traffic lights, vehicles or aircraft.', PORT])),
    ('BG-city-parts', '夜間城市的可動物件', refs('batch2/BG-city.png'), '4 件；探照燈光柱由程式加', objects([
        'Top left: one searchlight head seen from the side, a fat grey-green drum with an ivory ring and flat pale glass pointing up and to the left, a round steel hinge at the bottom, about 60 art pixels wide.',
        'Top right: one small rescue helicopter far away, side view facing LEFT, rotor blade long, a plain amber body, about 48 art pixels wide. Under it, the same helicopter again with the rotor blade short.',
        'Bottom left: one traffic light with three round lamps, all switched off, hanging from a short steel rod, about 50 art pixels tall. Beside it three separate round lamps, switched on: red, amber and green-teal.',
        'Bottom right: one tower crane arm seen from the side, grey-green steel, pivot disc at the right end, about 90 art pixels long.'], 'night city')),
    ('BG-core', 'TITAN PROTOCOL／FINAL FORM：反應爐內部', refs('batch1/S1-bg-main-v2.png'), '512×300', '\n\n'.join([
        SC, 'The attached drawing shows the style and detail level to match. Do not copy its content.',
        'Scene: the engine hall inside a giant machine, looking straight at the back wall. Warm and powerful, lit from above.\n- LEFT side: a tall steel piston frame with an empty vertical shaft, where a piston will be added later, and a big round amber '
        'pressure gauge with a blank face.\n- RIGHT side: a bundle of four fat curved cooling pipes in teal and ivory enamel, and two empty round sockets where valve wheels will be added later.\n'
        f'- {MID} In the middle only a dark warm grey wall (#474c58, #4a2420) with large curved panel lines.\n- {FLOOR}The floor is a steel grating with an amber and dark hazard stripe only at the far left and far right.\n'
        'Keep clear mid-tones and visible detail, no large black areas. Nothing is magenta or pink.', 'Do not draw the piston, the valve wheels, the gauge needle or any steam.', LAND])),
    ('BG-core-port', '反應爐：直式', refs('batch2/BG-core.png'), '292×512', '\n\n'.join([
        SC, 'Scene: the same engine hall as the attached drawing, recomposed for a tall screen. TOP quarter: the round gauge on the left, the curved cooling pipes on the right. MIDDLE: the calm dark warm wall. BOTTOM quarter: the empty piston shaft on '
        'the left, two empty valve sockets on the right, the steel grating floor along the bottom.', 'Do not draw the piston, valve wheels, gauge needle or steam.', PORT])),
    ('BG-core-parts', '反應爐的可動物件', refs('batch2/BG-core.png'), '4 件', objects([
        'Left: one huge vertical piston, a thick steel rod with a wide ivory head and two amber rings, about 120 art pixels tall and 40 wide.', 'Top middle: one red valve wheel seen straight from the front, five fat spokes, about 40 art pixels wide.',
        'Top right: one thick ivory gauge needle with a round hub, about 26 art pixels long, pointing straight up.', 'Bottom right: one short steel pipe cap with a flip lid, lid closed; beside it the same cap with the lid open.'], 'engine hall')),
    ('BG-gulls', '遠景海鳥飛行', refs('batch1/S1-bg-main-v2.png'), '8 張循環；主遊戲閘門外', '\n\n'.join([
        B1.SCENE_STYLE, 'Object: one simple sea gull far away, side view flying to the LEFT, ivory body with grey wing tips, only about 20 art pixels wide, few big shapes.', layout(8, 'gull', 'The gull is 50% of the cell width.', GREEN),
        cells(['wings straight up', 'wings half up', 'wings level, stretched wide', 'wings half down', 'wings fully down, body 2 pixels higher', 'wings folding, half down', 'wings level, bent', 'wings half up'])])),
]))

# ── F 介面 ──────────────────────────────────────────────────────────────────────
UI = STYLE.replace('no anti-aliasing', 'seen straight from the front, no anti-aliasing')
PLATE = 'Every blank face is one completely plain flat colour, because the game writes there.'


def ui(body, k=GREEN, canvas='Canvas 1792x1024, every art pixel one crisp square block of the same size (about 7 screen pixels).'):
    return '\n\n'.join([UI, 'The attached drawings show the material, outline and light to match.', body, canvas, bg(k)])


MODE = ('Canvas 1254x1254, drawn on a 128x128 pixel grid, every art pixel one crisp block of about 9.8 screen pixels. The picture fills the whole canvas, no key colour, with a flat simple background in large shapes. One clear subject, big and centred. '
        'No text, no numbers, no frame.')


def mode(body):
    return '\n\n'.join([STYLE.replace(', no ground shadow', ''), 'The attached drawings show the exact design of the characters and objects.', body, MODE])


SEL = ('Canvas 1024x1536, drawn on a 192x288 pixel grid, every art pixel one crisp block of about 5.3 screen pixels. The picture fills the whole canvas, no key colour. A pilot and a robot will stand in front of it, so the lower two thirds of the middle '
       'stay calm and there is a flat floor across the bottom fifth. Nobody in it, no text, no frame.')
SECTIONS.append(('F. 字標與介面', '金額、次數、倍率的數字由程式寫，牌面一律留白。', [
    ('UI-doors', '出擊艙門：左右兩扇', refs('batch1/S1-frame-v2.png'), '每扇 240×270；過場、大獎逐層打開', ui(
        'Object: the two halves of a big hangar blast door, drawn as two separate tall rectangles with a wide empty gap between them: the LEFT half on the left, the RIGHT half on the right, both the same size, each about 840 screen pixels wide and 940 tall. '
        'Grey-green painted steel with three big horizontal panels, a thick ivory edge, chunky bolts in the corners, a wide amber and dark hazard stripe along the meeting edge. When pushed together the two halves meet in a simple interlocking step. The panels '
        'themselves are plain.')),
    ('UI-plaque', '免費遊戲牌與結算牌', refs('batch1/S1-frame-v2.png'), '2 塊', ui(
        'Two separate steel plaques, one above the other with an empty gap. Top: a wide announcement plaque, 230 art pixels wide and 60 tall, ivory enamel rim, dark grey-green blank face, one big bolt at each end. Bottom: a taller result plaque, 200 art '
        'pixels wide and 70 tall, amber enamel rim, dark blank face, two short chains going up from its top corners. ' + PLATE)),
    ('UI-tiers', '大獎牌四級', refs('batch1/S1-frame-v2.png', 'batch1/S1-CORE.png'), '4 塊，由簡到繁', ui(
        'Four separate wide award plaques in a grid of 2 rows x 2 columns, each in its own half of the canvas with empty space around it, all with the same blank dark face 150 art pixels wide and 34 tall, getting richer. 1 (top left): plain steel rim with four '
        'bolts. 2 (top right): ivory rim with two small wing panels. 3 (bottom left): amber rim with bigger wing panels and two pistons. 4 (bottom right): red and amber rim with the largest wing panels, two pistons and one round glass window with a magenta '
        'core at the top. ' + PLATE)),
    ('UI-mult', '倍率牌三級', refs('batch1/S1-W.png'), '每塊 44×24', ui(
        'Three separate small plates in one row with wide gaps, each 44 art pixels wide and 24 tall, each with two screws, left and right, and a blank face. 1: steel grey rim, dark face. 2: amber rim, dark face, a small notch on each side. 3: red rim with a bright '
        'orange inner line, dark face, a short ivory horn on each side. ' + PLATE, canvas='Canvas 1792x1024, every art pixel one crisp square block of about 10 screen pixels.')),
    ('UI-lamps', '盤框燈與充能燈', refs('batch1/S1-frame-v2.png'), '4 顆；每顆 16×16', ui(
        'Four separate round lamps in one row with wide gaps, all the same size, 16 art pixels wide. 1: board lamp switched off, dark amber glass in a steel ring. 2: the same lamp switched on, bright amber glass with a pale flat centre. 3: charge lamp empty, dark '
        'purple glass in an ivory ring. 4: the same charge lamp full, magenta glass with a pink centre. The light is solid colour, no halo.', canvas='Canvas 1792x1024, every art pixel one crisp square block of about 20 screen pixels.')),
    ('mode-scramble', '模式插圖：緊急出動', refs('batch1/S1-S.png', 'batch0/M1-small.png'), '128×128', mode('Picture: a big ivory robot fist slamming the round red launch button, the clear cover thrown open, one orange warning lamp behind it, flat amber background.')),
    ('mode-hangar', '模式插圖：機庫全開', refs('batch0/M1-small.png', 'batch0/M2-small.png', 'batch0/M3-small.png'), '128×128', mode(
        'Picture: two hangar doors sliding apart, and in the opening the three small robots side by side, the red rhino in front, bright peach dawn sky behind them.')),
    ('mode-corerush', '模式插圖：核心狂潮', refs('batch0/M1-small.png', 'batch1/S1-CORE.png'), '128×128', mode('Picture: the small red rhino robot running to the right with its arms stretched out toward three energy core capsules, deep blue night background with a few flat rooftops.')),
    ('mode-titan', '模式插圖：泰坦協定', refs('batch0/M3-direction-v2.png', 'batch2/ref_M2-mid.png'), '128×128', mode('Picture: the big amber tortoise robot seen slightly from below, both fists raised, one energy core capsule held high, warm grey engine hall behind it.')),
    ('mode-final', '模式插圖：最終型態', refs('batch2/ref_TI.png'), '128×128', mode('Picture: the giant combined robot filling the whole picture from the waist up, wings wide open, both huge fists in front, flat amber and red background with a few big straight rays.')),
    ('SEL-P1', '選角卡背景：突擊手', refs('batch1/S1-bg-main-v2.png'), '192×288', '\n\n'.join([SC, 'Scene: a red-lit corner of the robot hangar: a big round practice target with dents on the wall, a rack with two pairs of giant ivory gloves, one red enamel stripe along the wall.', SEL])),
    ('SEL-P2', '選角卡背景：偵察手', refs('batch1/S1-bg-main-v2.png'), '192×288', '\n\n'.join([SC, 'Scene: a teal rooftop runway at dawn: a tall striped windsock hanging still on its pole, a round radar dish, teal to peach sky in flat bands.', SEL])),
    ('SEL-P3', '選角卡背景：老技師', refs('batch1/S1-bg-main-v2.png'), '192×288', '\n\n'.join([SC, 'Scene: an amber-lit workshop: shelves with big spare gears and springs, a huge steel anvil at the left edge, a round amber window.', SEL])),
    ('LOGO-letters', '字標第一層：字', refs('batch1/S1-frame-v2.png', 'batch2/ref_TI.png'), '兩行，英文字逐字核對', '\n\n'.join([
        STYLE.replace('No text, no letters, no numbers, no logos, ', 'No logos, '), 'The attached drawings show the material, outline and light to match. Draw only lettering.',
        'Lettering: exactly two words on two lines, MECHA on the top line and SQUAD on the bottom line, ten letters in total, all capitals, correct spelling. Custom heavy block letters cut from thick steel plate, like toy robot parts: squared shapes with cut '
        'corners, wide strokes, each letter a separate piece with its own dark outline and a clear gap to its neighbours. MECHA is ivory enamel with one flat lighter top band; SQUAD is enamel red with one flat orange top band. Thick steel side faces below the '
        'letters. One bolt on some letters. Not an existing font, no smooth gradient, no shine.',
        'Canvas 1792x1024, drawn on a 256x146 pixel grid, every art pixel one crisp block of 7 screen pixels. Nothing behind the letters.', bg(GREEN)])),
    ('LOGO-base', '字標第二層：底座', refs('batch2/LOGO-letters.png'), '放在字的後面', ui(
        'Object: one wide flat steel nameplate with cut corners that fits behind the attached lettering, grey-green enamel face, thick ivory edge, four big bolts, two short amber pistons at the left and right ends. The middle is plain. Do not draw the letters.',
        canvas='Canvas 1792x1024 on the same 256x146 pixel grid as the attached lettering.')),
    ('LOGO-heads', '字標第三層：三顆機甲頭', refs('batch0/M1-direction.png', 'batch2/ref_M2-mid.png', 'batch0/M3-direction-v2.png'), '探出底座上緣', '\n\n'.join([
        STYLE, 'The attached drawings are the three robots.', 'Object: only the heads of the three robots with their collars, in one row with wide empty gaps: the amber tortoise looking to the left, the red rhino in the middle looking at the viewer and a little bigger, the '
        'teal falcon looking to the right. All three look heroic and friendly. Each head is complete and cut off flat below the collar.', 'Canvas 1792x1024, every art pixel one crisp block of 7 screen pixels.', bg(MAGENTA)])),
    ('LOAD-bg', '讀取頁背景：橫式', refs('batch1/S1-bg-main-v2.png', 'batch2/ref_TI.png'), '512×300；三位駕駛員和小機甲由程式疊上', '\n\n'.join([
        B1.SCENE_STYLE, 'Scene: inside the dark robot hangar before launch. The giant combined robot of the second attached drawing stands in the middle background, seen from the front and slightly below, filling 85% of the canvas height, half in shadow: '
        'drawn with flat cool grey-green tones, only its eyes, the top edges of its head, wings and shoulders catch light. Two hangar lamps shine from the top corners as flat light shapes. In front, an empty plain floor across the bottom quarter for the '
        'pilots to stand on. Keep clear mid-tones, no large black areas.', LAND])),
    ('LOAD-bg-port', '讀取頁背景：直式', refs('batch2/LOAD-bg.png'), '292×512', '\n\n'.join([
        B1.SCENE_STYLE, 'Scene: the same dark hangar and giant robot as the attached drawing, recomposed for a tall screen: the robot fills the middle, its wing tips may leave the canvas, plain dark wall above it for the logo, an empty plain floor across the bottom '
        'quarter.', 'Canvas 1024x1792, drawn on a 292x512 pixel grid, every art pixel one crisp block of 3.5 screen pixels. The scene fills the whole canvas, no key colour.'])),
]))

ITEMS = [i for s in SECTIONS for i in s[2]]
assert len({i[0] for i in ITEMS}) == len(ITEMS)


def check_refs():
    """參考圖要嘛已經有，要嘛是前面會交的"""
    coming = {'batch1/S1-W-v2.png', 'batch1/S1-frame-v2.png', 'batch1/S1-bg-main-v2.png'}
    for code, _zh, ref, *_ in ITEMS:
        for r in ref.strip('`').split('`、`'):
            assert r in coming or (SRC / r).exists(), (code, r)
        coming.add(f'batch2/{code}.png')


def main():
    check_refs()
    L = ['# Mecha Squad 機甲小隊 — 第 2 批生圖單（其餘全部）', '', '2027-01-01 開單，交 Codex。由 `wp/apps/MechaSquad機甲小隊/design/write_mecha_batch2_sheet.py` 產生，**不要手改**。',
         '依據：[美術需求單](MECHASQUAD_美術需求單.md)、[動畫需求單](MECHASQUAD_動畫需求單.md)。中間格同一輪做：[中間格生圖單](MECHASQUAD_中間格生圖單.md)。', '',
         '**使用者 2027-01-01 已確認造型、盤面風格和 41 色色票。**', '', '## 1. 數量', '', '| 段 | 內容 | 張數 |', '|---|---|---|']
    L += [f'| {t[0]} | {t[3:]} | {len(i)} |' for t, _n, i in SECTIONS]
    L += [f'| | **合計** | **{len(ITEMS)}** |', '', '## 2. ⭐ 要做成方便製作動態的形式', '',
          '- 每個會動的部件都是獨立的一件，有自己的外框線；手腳不貼身體，關節微彎。', '- 每格都是同一張臉、同一個比例、同一條腳底線。第一格和最後一格照提示詞接回站姿。',
          '- 動作要誇張：縮到遊戲大小，相鄰兩格一眼看得出不同。四周留空間，不碰格子邊。', '- 圍巾、外套下擺、鬍子、耳朵、翅片比身體晚一格。',
          '- 機甲的光從正上方來、沒有單邊標記，程式會左右鏡射。能量核心不要畫進機甲的動作裡。', '- 場景裡會動的東西全部另外一張交，底圖把它後面的牆和天空畫完整。',
          '- 不畫影子、光暈、火花、煙和速度線，這些由程式加。', '', '## 3. 交件方式', '', f'- 存到 `{WIN}\\source\\mecha-squad\\batch2\\`，檔名照代號，例如 `P1-command.png`。附圖路徑從 `{WIN}\\source\\mecha-squad\\` 算起。',
          '- 每項只生 1 張，不滿意就整張重生、覆蓋同一個檔名。交原始輸出：不去背、不裁切、不縮放、不修圖。',
          '- **順序**：先做完[第 1 批修改單](MECHASQUAD_第1批修改單.md)的 3 張 → A → B、C、D 可以同時 → E → F。泰坦的 `-b`、`-c` 要附同動作的 `-a`。',
          '- 有一張生不出來就先跳過、繼續做別張，最後列出缺哪幾張，不要漏報。', '- **中間格同一輪做完**：每交幾張關鍵格就跑下面這行，會切好關鍵格、做好中間格的輸入圖和提示詞。', '', '```powershell', PY, '```', '',
          '## 4. 收圖時直接退件的情況', '', '- 臉、衣服、比例或機甲的角、翅、殼跟參考圖不同；手指、扳手、護目鏡多一個或少一個。', '- 腳底沒有對齊、碰到格子邊、格子數不對。', '- 像素大小不一致、有模糊或漸層、畫了光暈影子。', '- 牌面上有字、字標拼錯。',
          '', '## 5. 由程式或 Claude 做，不在這批', '', '- 駕駛員待機的呼吸、走路的位移、機甲左右鏡射、盤面震動、白閃。', '- 腳印的青、黃兩色；倍率與金額數字；獎圖底卡；第五版下注列和買入選單外框；買入圖示（機甲頭剪影）。',
          '- 蒸氣、焊接火花、探照燈光柱、警示燈光：從 pixelfx 像素特效庫改成本款色票。', '- 封面和遊戲圖磚：等字標定稿後照 `game-cover-art` 另外開。', '']
    for t, note, its in SECTIONS:
        L += ['---', '', f'## {t}（{len(its)} 張）', '', note, '']
        for n, (c, zh, ref, use, prompt) in enumerate(its, 1):
            L += [f'### {t[0]}-{n} {zh}', '', f'**`{c}.png`**　參考圖：{ref}　用途：{use}', '', '```text', prompt, '```', '']
    (PROP / 'MECHASQUAD_第2批生圖單.md').write_text('\n'.join(L), encoding='utf-8', newline='\n')
    print('第 2 批', len(ITEMS), '張：', '、'.join(f'{t[0]} {len(i)}' for t, _n, i in SECTIONS))


if __name__ == '__main__':
    main()
