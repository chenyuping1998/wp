"""KO Arcade 第 3 批生圖單：五位對手、其他獎圖、機制件、三個場景背景（12-18）。

產生 proposals/KOArcade像素擂台/KOARCADE_第3批生圖單.md。改這支腳本再重跑，不要手改產出的檔案。
依據：美術需求單 §3（對手）、§4（獎圖）、§5（機制件）、§6-3（背景）；動畫需求單 §5-0、§5-2、§6。

規則（12-18 使用者）：
- 每項只生一張，不出 a/b/c 候選。對手照需求單推薦的 A 方案：各畫一套。
- 逐格的一律排成 2 列 × 4 欄、純綠 #00ff00 底（L3 綠按鈕例外用洋紅）。
- 中間格同一輪做：收到關鍵格跑 design/cels/build_ko_batch3_inputs.py（見 KOARCADE_第3批中間格生圖單.md）。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PROP = ROOT / 'proposals' / 'KOArcade像素擂台'
OUT = PROP / 'KOARCADE_第3批生圖單.md'

PIX = ('1990s arcade fighting game 16-bit pixel art, crisp hard-edged square pixels on one strict grid, every pixel the '
       'same size, limited palette of about 32 colours, key light from the top-left with pink and cyan neon rim light '
       'drawn INSIDE a dark purple-black outline (never a glow outside the outline), 3-4 shading steps per material, no '
       'anti-aliasing, no blur, no glow, no gradients. Match the palette, outline thickness and shading of the attached '
       'reference sprites exactly. No text, no letters, no numbers, no logo.')
STYLE_FIG = PIX + ' Adult character. No blood.'

GREEN = 'pure green #00ff00'
MAGENTA = 'pure magenta #ff00ff'


def grid_layout(n, what, bg=GREEN, ground=None, fill='about 60% of the cell width', note=''):
    cells = f'cell 1 to cell {n}' if n > 1 else 'cell 1'
    empty = f' Cells {n + 1} to 8 stay completely empty background.' if n < 8 else ''
    foot = (f'In every cell the feet stand on that cell\'s own ground line at 94% of the cell height; standing upright the '
            f'figure is {ground}% of the cell height. ' if ground else f'Each object fills {fill}. ')
    return ('Layout: the 1792x1024 canvas is a grid of 2 rows x 4 columns of equal cells (each 448x512 pixels), read left '
            f'to right, top row first ({cells}).{empty} One {what} per cell, centred in its cell, never touching the cell '
            'edges or another drawing. Every drawing at exactly the same scale and the same fixed camera. ' + foot + note +
            'Only the pose or state changes from cell to cell, like neighbouring frames of an animation. No frame numbers, '
            'labels, grid lines, borders, motion lines, speed lines, impact flashes, sparkles, particles, ground shadows or '
            f'background objects. The background is one flat {bg} colour everywhere, including between the cells.')


def cells_text(poses):
    return ' '.join(f'Cell {i + 1}: {p}.' for i, p in enumerate(poses))


# ── 對手 ────────────────────────────────────────────────────────────────────────────────
OPP = {
    'TH': dict(zh='街頭混混', hp=12, ref='OP-TH-ref.png',
               who=('Character: an adult lanky street punk, side view facing LEFT. A tall glossy black pompadour quiff, a '
                    'sneering grin, a battered black leather jacket with the sleeves pushed up over a plum tank top, a '
                    'silver chain belt, ripped dark indigo jeans, white sneakers with red laces, both fists wrapped in '
                    'dirty white tape. Thin and tall, shoulders hunched.'),
               sec='quiff and the jacket hem'),
    'SU': dict(zh='相撲力士', hp=18, ref='OP-SU-ref.png',
               who=('Character: an adult huge heavy sumo wrestler, side view facing LEFT. Black hair tied in a topknot, '
                    'thick eyebrows, a stern face, a broad round belly and thick arms, a dark navy mawashi belt with a row of '
                    'stiff white cords hanging at the front, bare feet. He holds a big folding paper war fan in his right '
                    'hand with plain red and cream panels (no writing). As tall as the other fighters but twice as wide.'),
               sec='hanging cords and the fan'),
    'NJ': dict(zh='蒙面忍者', hp=24, ref='OP-NJ-ref.png',
               who=('Character: an adult slim masked ninja, side view facing LEFT. A black and dark purple ninja outfit, '
                    'a hood and face mask showing only narrow eyes, a long crimson scarf trailing from the neck, dark purple '
                    'arm and shin wraps, split-toe tabi boots. Empty hands, no weapons. Lean and light, knees bent.'),
               sec='long scarf'),
    'CH': dict(zh='冠軍拳王', hp=30, ref='OP-CH-ref.png',
               who=('Character: an adult champion boxer with a cocky smirk, side view facing LEFT. Short slicked-back '
                    'blond hair, a thin moustache, a muscular build, shiny red boxing gloves, crimson satin boxing trunks '
                    'with a white waistband, a heavy gold championship belt with a big round crimson gem worn round his '
                    'waist, a short open crimson robe with gold trim over his shoulders, white boxing boots.'),
               sec='robe tails'),
    'BS': dict(zh='魔王：機甲巨人', hp=40, ref='cels/batch0/mecha-boss-c.png',
               who=('Character (match the reference sprite exactly): a giant combat mecha boss, 1.5 times taller than '
                    'the other fighters, side view facing LEFT. Crimson armour plates, huge rounded crimson shoulder domes, '
                    'a small dark grey head sunk between the shoulders with a single red visor slit, a grey armoured torso, '
                    'enormous grey segmented fists, thick grey legs with armoured knees and big flat feet. Heavy and slow.'),
               sec='shoulder domes'),
}

G0 = 'the guard stance of the reference sprite'
ENTER = {
    'TH': ['walks in from the right edge of the cell mid-stride, hands in his jacket pockets, chin up',
           'the next swaggering stride, quiff bouncing', 'stops, combs his quiff back with one hand',
           'cracks his knuckles in front of his chest', 'rolls his neck, eyes half shut',
           'points one taped fist at the left (at his rival), sneering', 'drops into a slouching guard', G0 + ' (final pose)'],
    'SU': ['stomps in from the right, his left leg raised high to the side (sumo leg stomp)',
           'the left foot slams down, deep squat, belly bouncing', 'right leg raised high to the side',
           'right foot slams down, deep squat', 'claps his big hands once in front of his belly',
           'snaps the war fan open wide in front of his chest', 'snaps the fan shut and points it to the left',
           G0 + ' (final pose)'],
    'NJ': ['dropping in from above, curled tight high in the cell, scarf streaming upward',
           'lower, uncurling, legs reaching down', 'lands crouched on one knee, one hand on the floor, scarf still up',
           'rising from the crouch, scarf falling', 'standing, both hands together in front of the chest',
           'sweeps one arm out to the left, scarf flicking', 'sinks into a low guard', G0 + ' (final pose)'],
    'CH': ['walks in from the right waving one glove above his head', 'raises both gloves overhead, chin up, smirking',
           'pats the gold belt with both gloves', 'bumps his gloves together in front of his chest',
           'throws a quick showy jab to the left', 'rolls his shoulders, robe swinging',
           'brings the gloves up to his face', G0 + ' (final pose)'],
    'BS': ['heavy step in from the right, left foot raised', 'left foot slams down, body dips',
           'right foot raised for the next step', 'right foot slams down, standing tall',
           'raises both giant fists over the head', 'slams the fists together in front of the chest',
           'lowers into the stance, the visor slit drawn brighter red', G0 + ' (final pose)'],
}
TAUNT = {
    'TH': ('starts a taunt: lifts one hand palm up', 'curls his fingers twice: "come here" taunt, grinning'),
    'SU': ('starts a taunt: lifts his free hand', 'slaps his own belly, belly wobbling, mouth open in a shout'),
    'NJ': ('starts a taunt: tilts the head to one side', 'head tilted the other way, scarf flicked up behind'),
    'CH': ('starts a taunt: lowers one glove', 'taps his own chin with the glove: "hit me here", smirking'),
    'BS': ('starts a taunt: the visor slit flickers darker', 'clenches both fists hard, the visor slit drawn bright red'),
}
HIT_SMALL = [
    'snapped backward to the right at the furthest point of the recoil, head thrown back, eyes shut tight, feet still planted',
    'still leaning back, starting to come forward', 'leaning back less, grimacing',
    'straightening up, shaking the head', 'nearly upright, fists coming back up',
    'a small overshoot forward, glaring to the left', 'settling back', G0 + ' exactly',
]
HIT_BIG = [
    'doubled over hard from a heavy blow to the body, knocked a step back to the right, feet sliding',
    'sliding further right, body bent, arms loose', 'stumbling, one foot lifted off the ground',
    'catches his balance, one hand on the knee', 'straightening, shaking the head hard',
    'angry face, fists coming up', 'settling into the guard', G0 + ' exactly',
]
KO = [
    G0 + ' (the instant before the final blow)',
    'knocked clean off his feet, flying back up and to the right, body arched, limbs flung forward',
    'at the highest point, body nearly horizontal in the air', 'falling, back first, toward the floor',
    'crashes flat on his back and bounces a little off the floor', 'lands again, flat on the floor',
    'lying on his back, limbs settling', 'lying still on his back, eyes shut, dazed (final pose, held)',
]
KO_BOSS = [
    G0 + ' (the instant before the final blow)', 'rocked back hard, one foot lifting, fists thrown up',
    'toppling backward to the right, both feet off balance', 'falling backward, half way to the floor',
    'crashes onto his back, shoulder domes hitting the floor', 'a small bounce off the floor',
    'lying on his back, limbs settling', 'lying still on his back, the visor slit dark (final pose, held)',
]


def opp_acts(code):
    t1, t2 = TAUNT[code]
    idle = [G0, 'breathing in: chest one pixel higher, the loose parts lifting',
            'breathing out: back to the guard, the loose parts settling', 'shifts his weight to the back foot', t1, t2]
    return [
        ('enter', '進場', ENTER[code], 'K1–K8 在 1、3、…、15'),
        ('idle', '待機（循環，第 9–12 張挑釁）', idle, 'K1–K6 在單數張'),
        ('hit-small', '被打：小', HIT_SMALL, 'K1–K8 在 1、3、…、15（第 1 張是後仰最大處）'),
        ('hit-big', '被打：大', HIT_BIG, 'K1–K7 在 1、3、…、13；K8 在 16'),
        ('ko', 'KO 倒地', KO_BOSS if code == 'BS' else KO, 'K1–K7 在 1、3、…、13；K8 在 16'),
    ]


def opp_prompt(code, poses):
    o = OPP[code]
    big = code == 'BS'
    # 對手要飛出去、躺下，所以站姿只佔格子 62%（魔王 88%），四周留空間
    note = ('The giant is 1.5 times taller than a normal fighter. ' if big else '') + \
        'When the figure flies or lies down it stays fully inside its own cell. '
    return (f'{STYLE_FIG}\n\n{o["who"]} Same face, same costume, same colours in every cell.\n\n'
            + grid_layout(len(poses), 'full-body figure', ground=88 if big else 62, note=note)
            + f'\n\nThe {o["sec"]} lag one frame behind the body.\n\n{cells_text(poses)}')


def opp_ref_prompt(code):
    o = OPP[code]
    return (f'{STYLE_FIG}\n\n{o["who"]}\n\nThe reference sheet attached shows the player fighters (they face RIGHT); this '
            'opponent stands on the other side and faces LEFT, at the same scale and in the same art style as them, an '
            'original design that must not resemble any existing fighting game character.\n\n'
            'Layout: one full-body figure in its guard stance, centred on a 1254x1254 canvas, feet on a ground line at 92% '
            'of the image height, the figure about 80% of the image height. The background is transparent; if transparency '
            f'is not possible, one flat {GREEN} colour everywhere. No ground shadow, no text.')


# ── 獎圖 ────────────────────────────────────────────────────────────────────────────────
SYM_STILL = {  # 碼: (中文, 物件段, 底色)
    'H2': ('獎盃', 'Object: a shiny gold trophy cup seen from the front: two big looped handles, a round cup mouth, a short '
                   'stem on a two-step dark indigo base with a blank gold plate (no writing). It must read as a trophy at 70 '
                   'pixels wide.', GREEN),
    'H3': ('紅拳套一對', 'Object: a pair of glossy red boxing gloves hanging side by side from their white laces, the '
                       'left glove slightly in front of the right one, white cuffs, a cream highlight on each knuckle.',
           GREEN),
    # 12-19 重生：第一版剪影裡塞太多細節，42 點看起來是一團雜點 → 只留四塊大形狀、四個顏色
    'H4': ('對戰海報', 'Object: a fight poster pinned flat with a round gold pin in each top corner. It is an ICON that must '
                     'read at 42 pixels: only three big flat shapes and four colours. 1) A cream paper sheet with a 2-pixel '
                     'dark plum outline. 2) One big hot pink zigzag burst shape filling the middle of the paper. 3) Two solid '
                     'black head-and-shoulders side silhouettes, one from the left edge and one from the right edge, facing '
                     'each other nose to nose in front of the burst; each silhouette is ONE flat black shape with no inner '
                     'detail at all (no faces, no muscles, no gloves). The paper lies flat (its corner peels only in the '
                     'win animation). No dithering, no texture, no stripes, no small specks. Absolutely no '
                     'letters, words or numbers anywhere on it.', GREEN),
    'H5': ('能量飲料罐', 'Object: a tall slim energy drink can standing upright, bright cyan with a hot pink lightning '
                       'bolt shape on it (no letters), a silver top with a ring-pull, cold water drops on the side. It must '
                       'not look like a beer can: no hops, no grain, no foam head, no letters.', MAGENTA),
}
L_SHAPE = {
    'L2': ('藍色按鈕 ●', 'a bright blue convex cap with a raised round dot on the cap (the dot is lighter blue)', GREEN),
    'L3': ('綠色按鈕 ▲', 'a bright green convex cap with a raised triangle on the cap pointing up (the triangle is '
                       'lighter green)', MAGENTA),
    'L4': ('黃色按鈕 ■', 'a bright yellow convex cap with a raised square on the cap (the square is lighter yellow)',
           GREEN),
}
ACT = {  # 碼: (中文, 物件一句, 7 格)
    'H1': ('冠軍金腰帶', "a professional wrestling champion's gold belt (match the attached still exactly)",
           ['resting, exactly the attached still', 'belt squashes down 1 pixel (anticipation)',
            'belt springs up off the base, the gem catching light (drawn as lighter pixels)',
            'highest point, belt tilted, the round gem turned a quarter so its side shows',
            'gem turned three quarters, the gold rim drawn lighter', 'falling back, gem facing front again with a lighter '
            'highlight', 'lands, squashed 1 pixel']),
    'H2': ('獎盃', 'the gold trophy cup (match the attached still exactly)',
           ['resting, exactly the attached still', 'cup squashes down 1 pixel', 'cup jumps up off its base',
            'highest point, a burst of hot pink, cyan and gold paper streamers shoots out of the cup mouth (solid pixel '
            'strips, part of the drawing)', 'the streamers spread wide and start to curl', 'cup falling back, the streamers '
            'drooping down around it', 'cup lands, squashed 1 pixel, the last streamers at its base']),
    'H3': ('紅拳套一對', 'the pair of red boxing gloves (match the attached still exactly)',
           ['resting, exactly the attached still', 'the gloves swing apart a little', 'swung apart further, wound back',
            'the gloves bump together hard, both squashed at the contact',
            'three short straight cream impact strokes stick out around the contact point (solid pixels, no glow)',
            'the gloves rebound apart, laces swinging', 'back together, laces still swinging']),
    'H4': ('對戰海報', 'the fight poster (match the attached still exactly)',
           ['resting, exactly the attached still', 'the bottom right corner starts to lift', 'the corner curls up further, '
            'the pale back of the paper showing', 'the corner peeled up the most', 'the corner flapping down',
            'the corner almost flat', 'flat again, the bottom edge trembling 1 pixel']),
    'H5': ('能量飲料罐', 'the energy drink can (match the attached still exactly)',
           ['resting, exactly the attached still', 'the ring-pull lifts up by itself', 'the ring-pull snaps open, the can '
            'jolts up 1 pixel', 'a fizz of cyan and white round bubbles bursts out of the top', 'the bubbles at their highest, '
            'spread wide', 'the bubbles popping, fewer and smaller', 'the last few small bubbles, the can settles']),
    'L1': ('紅色按鈕 ★', 'the red arcade push button (match the attached still exactly)', None),
    'L2': ('藍色按鈕 ●', 'the blue arcade push button (match the attached still exactly)', None),
    'L3': ('綠色按鈕 ▲', 'the green arcade push button (match the attached still exactly)', None),
    'L4': ('黃色按鈕 ■', 'the yellow arcade push button (match the attached still exactly)', None),
    'S': ('擂台鈴', 'the brass ring bell on its plaque (match the attached still exactly)',
          ['resting, exactly the attached still', 'the striker hammer pulls back', 'the hammer strikes the bell, the bell '
           'dome drawn lighter', 'the bell vibrating: the dome drawn 1 pixel to the left', 'the hammer pulls back again, '
           'the dome 1 pixel to the right', 'the second strike, the dome lighter again', 'the vibration settling']),
}
L_ACT = ['resting, exactly the attached still', 'the cap pressed down half way', 'the cap pressed fully down, flat in its '
         'collar', 'the cap springing back up', 'the cap overshoots 1 pixel up and lights up (drawn in its lighter tones)',
         'back in place, still lit', 'the light fading: half lit']
STILL_REF = {'H1': 'B1-H1-c.png', 'L1': 'B1-L1-c.png', 'S': 'B1-S-b.png'}


def sym_still_prompt(code):
    if code in SYM_STILL:
        _, obj, bg = SYM_STILL[code]
    else:
        _, cap, bg = L_SHAPE[code]
        obj = (f'Object: one round arcade cabinet push button seen slightly from above, exactly like the attached red '
               f'star button but with {cap}, the same short black plastic collar and the same square dark purple-grey '
               'metal base plate with four small screws in the corners. Same size, same angle, same outline.')
    return (f'{PIX}\n\nDraw it as a sprite on a 42x42 pixel grid, scaled up so that every art pixel is one crisp square block '
            'of the same size, on a 1254x1254 canvas; the object fills about 80% of the canvas, centred, straight-on front '
            f'view, one object only.\n\n{obj}\n\nBackground: one flat {bg} colour everywhere.')


def sym_act_prompt(code):
    zh, obj, poses = ACT[code]
    poses = poses or L_ACT
    bg = MAGENTA if code in ('L3', 'H5') else GREEN
    return (f'{PIX}\n\nObject: {obj}.\n\n' + grid_layout(7, 'drawing of the object', bg=bg, fill='about 55% of the cell '
            'width, so there is room to jump and stretch') + f'\n\n{cells_text(poses)}')


# ── 機制件 ──────────────────────────────────────────────────────────────────────────────
W_TILE = {'master': ('醉拳老伯：裂木地板', 'B1-W-master-c.png', 'the wooden floor boards split along the crack'),
          'wrestler': ('摔角少女：擂台墊', 'B1-W-wrestler-a.png', 'the mat dents in and springs back'),
          'robot': ('拳擊機器人：電路板', 'B1-W-robot-a.png', 'the cyan circuit traces light up one after another')}


def w_land_prompt(name):
    zh, ref, react = W_TILE[name]
    poses = ['the tile small and high above its spot, dropping in', 'bigger and lower', 'touching down',
             'squashed 1 pixel flat, the K O letters drawn lighter', f'{react}', 'settling', 'the K O letters back to normal',
             'at rest, exactly the attached tile']
    return (f'{PIX}\n\nObject: the WILD floor tile in the attached image (a 64x42 pixel tile, match it exactly).\n\n'
            + grid_layout(8, 'drawing of the tile', fill='about 70% of the cell width, wider than tall (3 to 2)')
            + f'\n\n{cells_text(poses)}')


FIST = {
    'MA': ('醉拳老伯：橘色酒火拳影', 'a flying fist pointing RIGHT made of solid orange and cream pixels, trailing three '
           'pointed flame-like tongues behind it', 'the tongues flicker into a new shape'),
    'WR': ('摔角少女：粉色衝擊拳影', 'a flying fist pointing RIGHT made of solid hot pink and white pixels, with two thin '
           'pink rings around the wrist like shock rings', 'the rings slide back along the arm'),
    'RB': ('拳擊機器人：青色雷射拳影', 'a flying grey robot boxing glove pointing RIGHT, trailing one straight flat cyan '
           'beam tail with a hard square end', 'the beam tail pulses thicker and thinner'),
}


def fist_prompt(code):
    zh, obj, change = FIST[code]
    poses = ['normal version', f'normal, {change}', f'normal, {change} again', 'normal, back toward cell 1',
             'HEAVY version: the same fist 1.5 times bigger, brighter, with twice as many trailing parts',
             f'heavy, {change}', f'heavy, {change} again', 'heavy, back toward cell 5']
    return (f'{PIX} No translucency: every pixel fully opaque.\n\nObject: {obj}. It is a 24x24 pixel projectile in the game; '
            'keep the shapes chunky.\n\n' + grid_layout(8, 'drawing of the projectile', fill='about 45% of the cell width')
            + f'\n\nRow 1 (cells 1-4) is a 4-frame loop of the normal version, row 2 (cells 5-8) a 4-frame loop of the heavy '
              f'version.\n\n{cells_text(poses)}')


PLATES = (f'{PIX}\n\nFive opponent name plates stacked in five rows with clear empty space between rows, each a long thin '
          'flat plate 6 times wider than tall (120x20 pixels in the game), with an empty plain centre where the game writes '
          'the name: row 1 worn black leather with silver studs along the edges; row 2 navy cloth with a twisted white rope '
          'border; row 3 dark purple with a crimson scarf stripe across one end; row 4 polished gold with a crimson gem at '
          'each end; row 5 riveted crimson steel with a red visor-slit light at one end. Draw them on a 120x160 pixel grid. '
          f'Background: one flat {GREEN} colour everywhere.')
KO_COUNTER = (f'{PIX}\n\nObject: a small fist icon (16x16 pixels in the game), front view of a clenched fist.\n\n'
              + grid_layout(8, 'drawing of the icon', fill='about 40% of the cell width') +
              '\n\nCell 1: unlit, dark grey-purple fist. Cell 2: the knuckles start to light gold. Cell 3: half lit. Cell 4: '
              'fully gold, 1 pixel bigger. Cell 5: brightest, the highlight drawn cream. Cell 6: back to normal size. Cell 7: '
              'gold. Cell 8: lit gold at rest.')
MULT = (f'{PIX}\n\nFour arcade scoreboard plates in one row with clear space between them, each a chunky rounded plate a '
        'little wider than tall (44x36 pixels in the game) with a blank dark inset window in the middle where the game writes '
        'the number: plate 1 bronze, plate 2 silver, plate 3 gold, plate 4 rainbow (hot pink, cyan and gold bands round the '
        'rim). Draw them on a 200x48 pixel grid. '
        f'Background: one flat {GREEN} colour everywhere.')

# ── 背景 ────────────────────────────────────────────────────────────────────────────────
BG_PIX = PIX.replace('No text', 'Dithering is allowed only in large sky areas. No text')
WIDE = ('One full background illustration filling the whole 1792x1024 canvas (no transparency, no key colour), drawn on a '
        '512x300 pixel grid, side view like a 16-bit fighting game stage, no people in front, no text. ')
TALL = ('One full background illustration filling the whole 1024x1792 canvas (no transparency, no key colour), drawn on a '
        '292x512 pixel grid, side view like a 16-bit fighting game stage, no people in front, no text. Keep everything '
        'important inside the middle 82% of the width (the edges may be cropped). ')


def obj_sheet(obj, n, poses, fill='about 70% of the cell width'):
    return (f'{BG_PIX}\n\nObject: {obj}\n\n' + grid_layout(n, 'drawing of the object', fill=fill) + f'\n\n{cells_text(poses)}')


BGS = [
    ('BG-mg-far', 'MG 夜市屋頂：乾淨遠景（圖片編輯）', 'B1-bg-mg-c.png',
     'IMAGE EDIT of the attached night-market rooftop scene, keep the image size, the style and every other pixel. Remove '
     'ONLY the strings of paper lanterns on the left and the cat on the water tower, and paint what was behind them (the '
     'neon sign wall, the sky, the tank roof) so the scene is complete without them. They come back as animated layers. '
     'No new objects.'),
    ('BG-mg-port', 'MG 夜市屋頂：直式', 'B1-bg-mg-c.png',
     f'{BG_PIX}\n\n{TALL}Subject: the same city night-market rooftop at night as the attached landscape scene, recomposed '
     'for a tall screen. TOP quarter: the wall of hot pink and cyan neon signs (abstract shapes, no words) on the left side '
     'and the rooftop water tower on steel legs on the right side, with the far skyline between them. BOTTOM quarter: the '
     'dark rooftop floor edge with vents, pipes and a low parapet at both sides. MIDDLE half: plain calm dark sky and '
     'rooftop, very low detail (the game board covers it). No lanterns and no cat (separate layers).'),
    ('BG-mg-obj-lanterns', 'MG 物件：燈籠串擺動', 'B1-bg-mg-c.png',
     obj_sheet('a string of five red-orange paper lanterns hanging on a sagging cord between two hooks, match the lanterns '
               'in the attached scene', 4, ['at rest', 'swung a little to the right', 'at rest again',
                                            'swung a little to the left'])),
    ('BG-mg-obj-cat', 'MG 物件：水塔上的貓', 'B1-bg-mg-c.png',
     obj_sheet('the small dark cat that sits on the water tower in the attached scene, side view, sitting on a flat ledge '
               'line', 8, ['sitting, tail curled round the feet', 'ears twitch', 'stands up', 'long front stretch, '
               'bottom up', 'back arched high', 'big yawn, mouth open', 'turns round', 'sits down again (same as cell 1)'],
               fill='about 50% of the cell width')),
    ('BG-fg-far', 'FG 地下格鬥場：橫式遠景', None,
     f'{BG_PIX}\n\n{WIDE}Subject: an underground fight club in a concrete basement. LEFT third and RIGHT third: tall '
     'chain-link fences in front of tiered bleachers full of dark crowd silhouettes with pink and cyan rim light, a '
     'caged industrial lamp hanging over each side on a chain. MIDDLE third: a plain dark concrete wall and a worn ring '
     'floor, very low detail (the game board covers it). Warm light from the hanging lamps, the far corners dark. Do not '
     'draw the two front crowd groups or the lamps\' swing (separate layers); leave a clear dark band in front of the '
     'fences at both sides where they will stand.'),
    ('BG-fg-port', 'FG 地下格鬥場：直式', None,
     f'{BG_PIX}\n\n{TALL}Subject: the same underground fight club. TOP quarter: the hanging caged lamps and the upper '
     'bleachers with dark crowd silhouettes behind chain-link fences on both sides. BOTTOM quarter: the worn ring floor '
     'and the lower fences. MIDDLE half: plain dark concrete wall, very low detail.'),
    ('BG-fg-obj-crowd_a', 'FG 物件：觀眾揮拳 A（3 人）', None,
     obj_sheet('a group of three dark crowd silhouettes seen from behind a chain-link fence, waist up, pink and cyan rim '
               'light only, no faces drawn', 6, ['all three standing, arms down', 'the left one raises a fist',
               'left fist high, the middle one starts to raise both arms', 'middle one both arms up, the right one pumps '
               'a fist', 'all three fists up, cheering', 'arms coming down']) ),
    ('BG-fg-obj-crowd_b', 'FG 物件：觀眾揮拳 B（4 人）', None,
     obj_sheet('a group of four dark crowd silhouettes seen from behind a chain-link fence, waist up, one wearing a cap, '
               'pink and cyan rim light only, no faces drawn', 6, ['all four standing, leaning on the fence',
               'two of them shake the fence', 'the cap wearer waves the cap overhead', 'all four jump, arms up',
               'landing, two still with arms up', 'settling back to leaning']) ),
    ('BG-fg-obj-lamp', 'FG 物件：吊燈搖晃', None,
     obj_sheet('a caged industrial lamp hanging on a short chain, the bulb drawn as lighter pixels (no glow)', 4,
               ['hanging straight down', 'swung a little to the right', 'hanging straight down',
                'swung a little to the left'], fill='about 35% of the cell width')),
    ('BG-sfg-far', 'SFG 頂樓暴雨：橫式遠景', None,
     f'{BG_PIX}\n\n{WIDE}Subject: a skyscraper rooftop in a night storm. LEFT third: a raised helipad with a round '
     'marking (no letters), safety rails and a warning beacon on a short pole. RIGHT third: a tall dark glass tower close '
     'by, its edges caught by cold blue light, far city lights below. MIDDLE third: plain wet rooftop and dark storm clouds, '
     'very low detail. Puddles on the roof. Do not draw rain, lightning or the beacon\'s light (code adds them).'),
    ('BG-sfg-port', 'SFG 頂樓暴雨：直式', None,
     f'{BG_PIX}\n\n{TALL}Subject: the same storm rooftop. TOP quarter: storm clouds, the tall glass tower on the right side '
     'and the helipad beacon pole on the left side. BOTTOM quarter: the wet helipad edge and rails with puddles. MIDDLE '
     'half: plain dark rooftop and clouds, very low detail. No rain, no lightning.'),
    ('BG-sfg-obj-beacon', 'SFG 物件：直升機坪警示燈轉動', None,
     obj_sheet('a squat rotating rooftop warning beacon: a red glass dome on a grey base, the lamp inside drawn as lighter '
               'pixels on one side (no glow, no beam)', 4, ['lit side facing left', 'lit side facing the viewer',
               'lit side facing right', 'lit side at the back (dome darker)'], fill='about 35% of the cell width')),
]


def main():
    md = []
    w = md.append
    w('# KO Arcade 像素擂台 — 第 3 批生圖單（對手、獎圖、機制件、場景）\n')
    w('由 `wp/apps/KOArcade像素擂台/design/write_ko_batch3_sheet.py` 產生，**不要手改**（改腳本再重跑）。')
    w('依據：[美術需求單](KOARCADE_美術需求單.md) §3–§6、[動畫需求單](KOARCADE_動畫需求單.md) §5-0、§5-2、§6。'
      '中間格同一輪做：[第 3 批中間格生圖單](KOARCADE_第3批中間格生圖單.md)。\n')
    w('## 0. 交件方式\n')
    w('- **每項只生 1 張**，不出 a/b/c 候選。不滿意就整張重生，覆蓋同一個檔名。')
    w('- 檔名照每段代號，全部放進 `E:\\stake\\proposals\\KOArcade像素擂台\\cels\\batch3\\`。**交原始輸出**：不去背、不裁切、不縮放、不修圖。')
    w('- **逐格的**一律 1792×1024、**2 列 × 4 欄**等大格子（每格 448×512），用不到的格子留空。底色純綠 `#00ff00`；'
      'L3 綠按鈕和能量飲料（有綠色反光）用洋紅 `#ff00ff`，那兩張不能有粉紅。')
    w('- **先生定稿，後面的才有參考圖**，順序：')
    w('  1. 四位對手的定稿站姿 `OP-<代號>-ref.png`（附 `cels/batch0/lineup_c.png`）。魔王已有第 0 批定稿 `cels/batch0/mecha-boss-c.png`。')
    w('  2. 獎圖靜止圖 H2–H5、L2–L4（附第 1 批選定的 `B1-H1-c.png`、`B1-L1-c.png`、`B1-S-b.png`）。')
    w('  3. 其他：對手動作附該對手定稿；獎圖小戲附該獎圖靜止圖；地磚落地附該地磚；場景附第 1 批 `B1-bg-mg-c.png`。')
    w('- **建議**：第 1、2 步的 11 張先交給 Claude 看（對色、比例、70 px 誤讀），過了再生第 3 步，免得整套動作跟著重生。')
    w('- **中間格同一輪做完**：每交一張逐格就跑 `python E:\\stake\\wp\\apps\\KOArcade像素擂台\\design\\cels\\build_ko_batch3_inputs.py <代號>`，'
      '再照中間格生圖單補。\n')
    w('## 1. 共用規則（Claude 收圖時照這個檢查）\n')
    w('1. 對手全部**面朝左**（站在盤面右邊，看向格鬥家）。被打一律往**右**後仰、往右飛。跟三位格鬥家同一比例：站姿 150 點，魔王 225 點。')
    w('2. 每位對手每格都是同一張臉、同一套衣服；待機第 1 格、進場最後一格、被打最後一格、KO 第 1 格＝定稿站姿（Claude 用它對比例）。')
    w('3. 次級動作晚一格：混混的飛機頭和夾克下襬、力士的腰繩和扇子、忍者的圍巾、拳王的披袍、魔王的肩甲。')
    w('4. 獎圖小戲第 1 格＝靜止圖，Claude 收圖時換回遊戲裡的靜止圖；第 15 張也是靜止圖。獎圖待機 12 張不生關鍵格，'
      '切好靜止圖後走中間格單的 `-idle-motion`。')
    w('5. 不要畫：火、雷射、光暈、速度線、粒子、小星星、地面陰影、文字、數字、格線。必殺特效由程式從 pixelfx 改專屬色，不在這批。')
    w('6. Claude 收圖：去背 → 縮到點網格 → 鎖 `design/palette_koarcade.json` 32 色 → 透明度二值化。'
      '跟知名格鬥角色像的、成年感不足的、70 px 認錯的，單張重生。\n')
    w('## 2. 不在這批生的（由程式或 Claude 做）\n')
    w('- 對手名牌頭像 32×32：Claude 從定稿站姿裁頭部。')
    w('- **挑戰者**（打倒魔王後無限出場）：照需求單推薦，前四位對手換「強化色＋頭帶」重新登場；換色和頭帶由 Claude 用腳本加在每一格上，不另外生圖。')
    w('- 霓虹招牌閃爍（調色盤循環）、遠方飛機燈、看台閃光燈、雨、閃電照亮、積水反光：程式。')
    w('- 必殺打到盤面的特效、格子碎裂、cut-in 斜帶、傷害飛字：程式。')
    w('- 字標（KO!、PERFECT!、CHALLENGER!、VS、ROUND、FIGHT!）、盤框 Logo 燈箱：第 4 批。\n')
    # 數量表
    w('## 3. 數量\n')
    w('| 類別 | 項目 | 生圖張數 | 遊戲裡的總張數（含中間格） |\n|---|---|---|---|')
    w('| 對手定稿 | 混混、力士、忍者、拳王 | 4 | — |')
    w('| 對手動作 | 5 位 × 進場 15／待機 12／被打小 15／被打大 16／KO 16 | 25 | 370 |')
    w('| 獎圖靜止圖 | H2–H5、L2–L4 | 7 | 7 |')
    w('| 獎圖招牌小戲 | H1–H5、L1–L4、S，各 7 關鍵 | 10 | 150（＋待機 120 走中間格單） |')
    w('| WILD 地磚落地 | 三種 × 8 | 3 | 24 |')
    w('| 刺拳拳影 | 三人 × 一般／含 W 兩版 × 4 關鍵 | 3 | 48 |')
    w('| 對手名牌底板、KO 計數、全域倍率牌 | | 3 | 5＋8＋4 |')
    w(f'| 場景 | MG／FG／SFG 遠景、直式、會動的物件 | {len(BGS)} | 依物件 |')
    total = 4 + 25 + 7 + 10 + 3 + 3 + 3 + len(BGS)
    w(f'\n**共 {total} 張生圖。**\n')
    # 對手
    sec = 4
    w(f'---\n\n## {sec}. 對手定稿（先生）\n')
    for i, code in enumerate(['TH', 'SU', 'NJ', 'CH'], 1):
        o = OPP[code]
        w(f'### {sec}-{i} {o["zh"]}（HP {o["hp"]}）\n')
        w(f'參考圖：`cels/batch0/lineup_c.png`\n\n**`OP-{code}-ref.png`**\n')
        w('```\n' + opp_ref_prompt(code) + '\n```\n')
    for code, o in OPP.items():
        sec += 1
        w(f'---\n\n## {sec}. {o["zh"]}的動作（代號 {code}，HP {o["hp"]}）\n')
        ref = o['ref'] if '/' in o['ref'] else f'cels/batch3/{o["ref"]}'
        w(f'參考圖：`{ref}`' + ('；畫布 240×240、站姿 225 點' if code == 'BS' else '；畫布 160×160、站姿 150 點') + '\n')
        for j, (act, zh, poses, where) in enumerate(opp_acts(code), 1):
            w(f'### {sec}-{j} {zh}（{len(poses)} 格，{where}）\n')
            w('| 格 | 姿勢 |\n|---|---|\n' + '\n'.join(f'| {k + 1} | {p} |' for k, p in enumerate(poses)) + '\n')
            w(f'**`{code}-{act}.png`**\n')
            w('```\n' + opp_prompt(code, poses) + '\n```\n')
    # 獎圖
    sec += 1
    w(f'---\n\n## {sec}. 獎圖靜止圖（42×42，先生）\n')
    w('參考圖：`cels/batch1/B1-H1-c.png`、`B1-L1-c.png`、`B1-S-b.png`。L2–L4 一定要附 `B1-L1-c.png`，只換顏色和蓋上的形狀。\n')
    for i, code in enumerate(['H2', 'H3', 'H4', 'H5', 'L2', 'L3', 'L4'], 1):
        zh = (SYM_STILL.get(code) or L_SHAPE[code])[0]
        w(f'### {sec}-{i} {code} {zh}\n\n**`{code}-still.png`**\n')
        w('```\n' + sym_still_prompt(code) + '\n```\n')
    sec += 1
    w(f'---\n\n## {sec}. 獎圖招牌小戲（7 關鍵格，放在第 1、3、…、13 張；第 15 張＝靜止圖）\n')
    w('參考圖：該獎圖的靜止圖（H1、L1、S 用第 1 批選定；其他用上一節生的 `<碼>-still.png`）。低獎按鈕的中獎動作是「被按下」，FG 拳影飛過時程式依序觸發。\n')
    for i, code in enumerate(ACT, 1):
        zh, _, poses = ACT[code]
        ref = f'cels/batch1/{STILL_REF[code]}' if code in STILL_REF else f'cels/batch3/{code}-still.png'
        w(f'### {sec}-{i} {code} {zh}\n\n參考圖：`{ref}`\n')
        w('| 格 | 狀態 |\n|---|---|\n' + '\n'.join(f'| {k + 1} | {p} |' for k, p in enumerate(poses or L_ACT)) + '\n')
        w(f'**`{code}-act.png`**\n')
        w('```\n' + sym_act_prompt(code) + '\n```\n')
    # 機制件
    sec += 1
    w(f'---\n\n## {sec}. 機制件\n')
    for i, name in enumerate(W_TILE, 1):
        zh, ref, _ = W_TILE[name]
        w(f'### {sec}-{i} WILD 地磚落地：{zh}（8 格，不補中間格）\n\n參考圖：`cels/batch1/{ref}`\n\n**`W-{name}-land.png`**\n')
        w('```\n' + w_land_prompt(name) + '\n```\n')
    k = len(W_TILE)
    for j, code in enumerate(FIST, k + 1):
        w(f'### {sec}-{j} 刺拳拳影：{FIST[code][0]}（一般 4＋含 W 4，24×24）\n')
        w('三人的形狀語彙不同（酒火舌、衝擊環、雷射尾），不能只換色。\n')
        w(f'**`{code}-fist.png`**\n')
        w('```\n' + fist_prompt(code) + '\n```\n')
    j = k + len(FIST)
    for name, title, prompt in [('plates', '對手名牌底板 ×5（120×20，名字由程式排）', PLATES),
                                ('ko-counter', 'KO 計數：拳頭點亮 8 格（16×16，不補中間格）', KO_COUNTER),
                                ('mult', '全域倍率牌 ×4（44×36，數字由程式排）', MULT)]:
        j += 1
        w(f'### {sec}-{j} {title}\n\n**`{name}.png`**\n')
        w('```\n' + prompt + '\n```\n')
    # 背景
    sec += 1
    w(f'---\n\n## {sec}. 場景背景\n')
    w('- 橫式 512×300 點（中間 480×270 是 16:9 安全區）、直式 292×512 點（Claude 裁成 240×520 的可見區）。')
    w('- **主要構圖、亮點和會動的東西都在左右兩側**（直式是上下），中間低細節，盤面會擋住；Claude 用實際盤面疊圖檢查可見區。')
    w('- 遠景不畫會動的物件；物件各一張 2×4 狀態表（綠底），Claude 切下、縮到點網格、對位到遠景上。燈籠、吊燈、警示燈 4 格循環；貓 8 格；觀眾 6 關鍵（補到 12）。\n')
    for i, (code, title, ref, prompt) in enumerate(BGS, 1):
        w(f'### {sec}-{i} {title}\n')
        if ref:
            w(f'參考圖：`cels/batch1/{ref}`\n')
        w(f'**`{code}.png`**\n')
        w('```\n' + prompt + '\n```\n')
    OUT.write_text('\n'.join(md) + '\n', encoding='utf-8')
    import re
    n = len(re.findall(r'^\*\*`[^`]+\.png`\*\*$', '\n'.join(md), re.M))
    assert n == total, (n, total)
    print(OUT, n, '張生圖')


if __name__ == '__main__':
    main()
