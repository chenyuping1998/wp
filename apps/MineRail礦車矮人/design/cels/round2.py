"""Loot Knight round 2 (2026-12-11): "背景動態要加強、獎圖＆人物動作大一點多一點、中間格補齊".

One script for the whole round, so every request goes out at once (memory: open-all-requests-at-once,
frame-animation-max-frames):

    python design/cels/round2.py write          # the request sheet + every edit input that can be made now
    python design/cels/round2.py inputs CODE..  # after keys come back: in-between inputs for those key sheets

`write` makes proposals/LootKnight像素地城/LOOTKNIGHT_第二輪動態生圖單.md and, in cels/round2/inbetween/:
  - K/B-idle-sway, K/B-idle-blink: the game's rest pose (people/<who>_idle frame 0), cloth / eyes only;
  - <symbol>-idle-motion: the game's resting symbol, 2 rows x 6 cells, 12 idle motions drawn on it.
`inputs` cuts a delivered key sheet (cels/round2/keys/<code>.png; a 2-sheet action is <code>-a.png + <code>-b.png),
puts the keys on one scale and ground line and writes one [key | empty .. | key] input per pair of PLAN.
The cut-back into the game (pixelize, lock the 32 colours, paste unmoved parts, atlas) is done when the round is in.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
sys.path.insert(0, str(HERE))
import cels_common as cc  # noqa: E402

PROP = Path('E:/stake/proposals/LootKnight像素地城')
OUT = PROP / 'cels/round2'
SHEET_MD = PROP / 'LOOTKNIGHT_第二輪動態生圖單.md'
SPR = APP / 'static/assets/sprites/lootKnight'
NEAREST = Image.Resampling.NEAREST
BG = {'K': (255, 0, 255), 'B': (0, 255, 0), 'S': (255, 0, 255)}
BG_TEXT = {'K': 'pure magenta #ff00ff', 'B': 'pure green #00ff00', 'S': 'pure magenta #ff00ff'}

STYLE = ('16-bit pixel art sprite, chunky readable pixels on one consistent grid (each art pixel about 5x5 image '
         'pixels), hard pixel edges, no anti-aliasing, no gradients, no blur, no glow, a one-pixel dark ink outline '
         'around the figure, flat cel shading with 2-3 tones per material, limited colour palette exactly like the '
         'reference image. Cute chibi proportion (about 3 heads tall) but clearly an adult. No blood, no text, no logo.')


def layout(n, bg):
    return (f'Layout: imagine the canvas divided into {n} equal vertical columns, one full-body figure per column, '
            'centred in its column, figures never touching each other and never crossing the canvas edge. Every figure '
            'at exactly the same scale, the same fixed camera, head to toe visible. All feet stand on one shared ground '
            'line at 92% of the image height (unless the action says the figure jumps). Standing upright the figure is '
            'about 56% of the image height, leaving a lot of empty space above the head for big raised poses. Only the '
            'pose changes between columns, like neighbouring frames of an animation, but every step is a BIG, clearly '
            'different pose (this plays at game size: small steps look frozen). No frame numbers, labels, borders, '
            'divider lines, motion lines, speed lines, sword trails, magic effects, particles, ground shadows or '
            f'background objects. The background is one flat {bg} colour everywhere.')


CHAR = {
    'K': ('Character (match the reference image exactly): an adult knight seen in three-quarter view, facing LEFT. '
          'Steel-blue plate armour with gold trim and a round gold stud on each pauldron, a red cape over his back, a '
          'steel helmet with the visor raised showing his face, a tall red feather plume on top of the helmet. Brown '
          'hair at the sides, thick brown moustache and short stubble, determined grin. Brown leather belt with a gold '
          'buckle, dark brown trousers, steel greaves and boots. In his right hand (the hand nearer the viewer\'s left) '
          'a short straight sword with a gold crossguard; on his left arm a round steel-blue shield with a gold rim and '
          'gold boss. Same face, same armour, same colours in every column.'),
    'B': ('Character (match the reference image exactly): an adult demon lord seen in three-quarter view, facing LEFT, '
          'one head taller than a knight. Lilac-grey skin, two big curved ivory ram horns, long wavy dark-red hair, '
          'pointed ears with gold earrings, small yellow glowing eyes, two lower fangs poking up, a smug comical grin '
          '(funny, not scary). Purple long coat with gold buttons and gold trim, a white lace jabot with a small gold '
          'crown brooch, a brown belt with a gold buckle, puffy dark-plum trousers, purple boots with gold bands, a big '
          'crimson cape with gold swirl trim on the collar. In his right hand (the hand nearer the viewer\'s left) a '
          'purple staff topped by a gold fleur ornament holding a glowing purple orb; his left hand rests on his hip. '
          'Same face, same clothes, same colours in every column.'),
}
REF = {
    'K': 'wp/apps/LootKnight像素地城/design/source/loot-knight/style-sample-01/A/knight-full-body.png ＋ cels/round2/ref/K-rest.png',
    'B': 'wp/apps/LootKnight像素地城/design/source/loot-knight/production/boss.png ＋ cels/round2/ref/B-rest.png',
}

S1, S2 = 1, 2  # one in-between (halfway), two in-betweens (1/3, 2/3)


def chain(n):
    return [(i, i + 1, S1) for i in range(1, n)]


# ── character key sheets ────────────────────────────────────────────────────────────────────────────────────────
# code: (who, title, game cue, total drawings, keys [K1..Kn text], pairs, notes)
# K1 is always the rest pose (the game's idle frame 0) unless the action starts elsewhere; the last key returns to it
# so the idle takes over with no seam.
REST = 'exactly the reference rest pose (standing, weight even)'
ACTIONS = {
    # ---------------- knight ----------------
    'K-watch': ('K', '備戰（每手開轉，探身看盤）', 'watch', 12, [
        REST,
        'anticipation: he dips down, knees bent, shield coming up in front of his chest, eyes narrowing',
        'he springs into a wide fighting stance: feet wide apart, body leaning LEFT toward the reels, shield raised '
        'to chin height, sword drawn back at his right hip pointing forward',
        'settle: the same wide stance, the weight sinking 1 head lower, the cape swinging forward past his legs',
        'ready hold A: wide stance, leaning left, shield at chin, eyes wide watching to the LEFT, sword tip forward',
        'ready hold B: the same stance, chest risen by a little (breathing in), the cape tail lifted behind him',
    ], chain(5) + [(5, 6, S2)], '最後兩張（K5、K6 與中間兩張）在轉輪轉動時循環；停輪時倒播 K3→K1 回待機。'),
    'K-small': ('K', '小獎：揮劍轉一圈＋握拳', 'cheer / react', 15, [
        REST,
        'anticipation: he crouches, the sword hand swinging down and back behind him',
        'he spins the sword: the sword sweeping forward and up in front of his body at waist height, blade horizontal',
        'the sword keeps circling above his head, blade horizontal over the helmet, body turning slightly to the viewer',
        'the sword comes down on his RIGHT side in a flourish, blade pointing down and back, body leaning right',
        'he plants the sword tip on the ground in front of him and punches the shield arm up: a fist pump, mouth '
        'open in a happy shout, plume tossed back',
        'overshoot: body leaning back a little too far, laughing, eyes shut',
        'recovery: the sword back in his hand at his side, relaxed smile, almost the rest pose',
    ], chain(8), 'K8 必須跟待機站姿只差一點點；收尾由程式接回待機第 0 張。'),
    'K-big': ('K', '大獎：跳起高舉劍＋盾敲劍', 'celebrate', 16, [
        REST,
        'deep anticipation: knees deeply bent, body crouched low, the sword pulled down behind his hip, sly grin',
        'take-off: the legs pushing straight, the heels leaving the ground, the sword swinging forward and up',
        'in the air at the top of a jump: both boots one full head ABOVE the ground line, the sword thrust straight up '
        'overhead with the arm fully extended, the cape flaring wide, mouth wide open shouting',
        'landing: boots back on the ground line, knees bent to absorb the landing, sword still high',
        'he bangs the flat of the sword on the shield above his head: sword and shield crossed high in front of his '
        'face, shouting',
        'he swings the raised sword in a big arc to the LEFT toward the reels, body leaning left, laughing',
        'coming down: the sword back at shoulder height, the body relaxing, a big laughing grin, almost the rest pose',
    ], chain(7) + [(7, 8, S2)], 'K4 是高點（程式在這張加 1 格白閃、音效 cue）。腳離地只有 K4（和它兩旁的中間格）。'),
    'K-big-low': ('K', '大獎低動作版（上方空間不夠）', 'celebrate (low)', 15, [
        REST,
        'anticipation: crouched, sword drawn back at his hip',
        'he thrusts the sword forward horizontally at chest height toward the LEFT, shield pulled back',
        'peak: a wide lunge, the sword fully extended forward, mouth open shouting, the cape flying back',
        'he pulls back and spins the sword in front of his chest, blade vertical, the hilt at his chin',
        'a proud pose: the sword held upright in front of his face like a salute, eyes closed, smiling',
        'he lowers the salute, the sword sweeping down to his right side',
        'recovery: almost the rest pose, a satisfied grin',
    ], chain(8), '整個動作劍尖不超過頭頂 1 個頭高。'),
    'K-lose': ('K', '失望（魔王戰輸、期待落空）', 'lose', 15, [
        REST,
        'shock: he jumps back a little, eyes wide, mouth a small O, the shield raised in surprise',
        'the shock peak: leaning back, both arms up, the sword pointing up behind him, plume bent back',
        'deflate: shoulders dropping, the arms falling to his sides, mouth turning down',
        'he slumps forward, head hanging, the sword tip dragging on the ground',
        'he drops to one knee, the sword planted in the ground, holding onto it, head down',
        'one knee down, a big sigh: shoulders lifted, eyes shut',
        'still kneeling, the shoulders fallen, the cape lying over his back (hold pose)',
    ], chain(8), 'K8 停住；之後由程式淡回待機，或接 K-getup。'),
    'K-getup': ('K', '站起來（失望之後回待機）', 'lose → idle', 12, [
        'exactly the last pose of K-lose (kneeling, head down)',
        'he shakes his head and looks up, determined frown',
        'he pushes up on the sword, one leg straightening',
        'standing, he pulls the sword out of the ground with a flick',
        'he slaps the shield once with the sword, chin up, a determined grin',
        REST,
    ], chain(5) + [(5, 6, S2)], ''),
    'K-flourish': ('K', '待機小戲：拋劍接住（每兩輪待機一次）', 'idle flourish', 15, [
        REST,
        'he glances at the sword in his hand, raising it in front of his face',
        'he tosses the sword up: the sword spinning one head above his hand, his hand open, eyes following it',
        'the sword at the top of its spin, two heads above his hand, blade horizontal, he grins upward',
        'the sword falling, hilt first, his hand reaching up',
        'he catches it smoothly behind his back, a cool pose, eyebrows raised',
        'he swings the sword back to his side with a small twirl',
        'recovery: almost the rest pose, a smug smile',
    ], chain(8), ''),
    'K-dash': ('K', '衝刺斬起步（DASH STRIKE 開場）', 'carRun launch', 16, [
        REST,
        'he lowers into a sprinter crouch facing LEFT, the shield in front, the sword held back low',
        'deeper crouch, body almost horizontal, the back leg stretched, eyes fierce',
        'explosive first step to the LEFT: the front knee high, the back leg pushing off, body leaning far forward',
        'the second stride: the legs crossed in a full run, the cape stretched straight back',
        'full speed run pose A: leaning far LEFT, the sword pointing forward low, the cape horizontal behind him',
        'full speed run pose B: the other leg forward, the same lean',
        'the strike: a huge horizontal slash forward, the sword fully extended to the LEFT, the body twisted',
    ], chain(7) + [(7, 8, S2)], '腳會離地：對位用頭盔，不用腳底。之後接 K-run 循環。'),
    'K-run': ('K', '衝刺跑步循環', 'carRun drive', 12, [
        'full speed run, contact pose: the LEFT foot striking the ground far in front, leaning far LEFT, the cape horizontal',
        'down pose: the front knee bent taking the weight, the body at its lowest',
        'passing pose: the back leg swinging through under the body, the body rising',
        'up pose: pushing off, both feet off the ground, the body at its highest, the cape lifted',
        'contact pose with the OTHER (right) foot in front',
        'down pose on the right foot',
    ], chain(6) + [(6, 1, S1)], '循環：六張關鍵＋六張中間格。'),
    'K-strike': ('K', '魔王戰出招：跳斬', 'duel win', 16, [
        REST,
        'wind-up: he raises the sword high behind his head with both hands, the shield on his back, leaning back',
        'he leaps toward the LEFT: both feet off the ground, the body arched back, the sword high behind',
        'top of the leap: one full head above the ground, the sword overhead, the body coiled',
        'the slash: the sword brought down in front of him in a huge vertical chop to the LEFT, mouth open shouting',
        'landing on one knee, the sword fully extended forward and down',
        'he rises, the sword swung back up onto his shoulder',
        'a victory pose: the sword resting on his shoulder, the shield arm on his hip, a cocky grin',
    ], chain(7) + [(7, 8, S2)], 'K5 是命中那一張（程式加白閃＋命中定格 0.14 s）。'),
    # ---------------- boss ----------------
    'B-watch': ('B', '備戰（每手開轉，拄杖前傾）', 'watch', 12, [
        REST,
        'anticipation: he leans back, the staff lifted, rubbing his chin with the left hand',
        'he plants the staff in front of him and leans forward over it toward the LEFT, both hands on the staff, '
        'eyes narrowed, a scheming grin',
        'settle: leaning on the staff, the cape swinging forward',
        'ready hold A: leaning on the staff, fingers drumming on the orb, watching LEFT',
        'ready hold B: the same, chest risen (breathing in), the cape hem lifted',
    ], chain(5) + [(5, 6, S2)], '同騎士：K5、K6 循環，停輪倒播回待機。'),
    'B-small': ('B', '小獎：杖頓地＋竊笑', 'cheer / react', 15, [
        REST,
        'anticipation: he lifts the staff high off the ground with both hands, rising on his toes',
        'he slams the staff down: the staff butt hitting the ground in front of him, the body jolted down',
        'the impact: knees bent, the orb at its lowest, his hair and cape bouncing up',
        'he covers his mouth with his left hand, giggling, shoulders up',
        'he throws his head back laughing, the staff waved over his head once',
        'overshoot: he leans back laughing too far, eyes shut',
        'recovery: almost the rest pose, a smug grin',
    ], chain(8), ''),
    'B-big': ('B', '大獎：舉杖大笑＋斗篷展開', 'celebrate', 16, [
        REST,
        'deep anticipation: he hunches over, the staff pulled in close to his chest, an evil giggle',
        'he rises up tall, the staff swinging up',
        'the peak: the staff raised high overhead with one arm, the cape thrown wide open like wings, head thrown back, '
        'laughing with the mouth wide open, both feet slightly off the ground (floating)',
        'he lands, still laughing, the staff spinning above his head in a circle',
        'he points the staff at the reels on the LEFT, the other hand on his hip, a smug grin',
        'he twirls the staff around his body behind his back',
        'recovery: almost the rest pose, a big satisfied grin',
    ], chain(7) + [(7, 8, S2)], 'K4 是高點。'),
    'B-big-low': ('B', '大獎低動作版', 'celebrate (low)', 15, [
        REST,
        'he hunches over, both hands on the staff at chest height, an evil giggle',
        'he pulls the cape across his face dramatically with the left arm, only his glowing eyes showing',
        'peak: he throws the cape open wide to the sides, the staff held forward horizontally, laughing',
        'he rubs his hands together over the staff, a greedy grin',
        'he leans toward the LEFT, pointing at the reels with the staff, laughing',
        'he straightens, adjusting his jabot proudly',
        'recovery: almost the rest pose',
    ], chain(8), '杖頂不超過頭頂上方 1 個頭高。'),
    'B-lose': ('B', '失望（魔王戰輸）', 'lose', 15, [
        REST,
        'shock: he flinches back, eyes popped wide, mouth open, the staff clutched to his chest',
        'the shock peak: leaning back, hair standing up, both hands up, the staff tilting',
        'anger: he stamps his foot, fists clenched, teeth gritted, face scrunched',
        'he deflates, shoulders dropping, the staff sagging',
        'he slumps, sitting down heavily on the ground, the staff across his lap',
        'sitting, sulking with his arms crossed and cheeks puffed, looking away to the RIGHT',
        'still sulking, head turned away, the cape lying around him (hold pose)',
    ], chain(8), 'K8 停住；之後接 B-getup。'),
    'B-getup': ('B', '站起來（失望之後回待機）', 'lose → idle', 12, [
        'exactly the last pose of B-lose (sitting, sulking)',
        'he huffs and starts to stand, using the staff',
        'half standing, brushing off his coat',
        'standing, straightening his horns with both hands',
        'he flicks his hair back with a smug look',
        REST,
    ], chain(5) + [(5, 6, S2)], ''),
    'B-flourish': ('B', '待機小戲：拋寶珠接住', 'idle flourish', 15, [
        REST,
        'he takes the glowing orb off the staff top with his left hand',
        'he tosses the orb up: the orb one head above his open hand, his eyes following it',
        'the orb at the top, two heads above his hand, he grins up at it',
        'the orb falling into his palm, his hand cupped',
        'he catches it and rolls it across the back of his hand, eyebrows raised',
        'he puts the orb back on the staff top',
        'recovery: almost the rest pose',
    ], chain(8), ''),
    'B-cast': ('B', '魔王戰出招：施法', 'duel win', 16, [
        REST,
        'wind-up: he raises the staff high behind him with both hands, leaning back, the cape lifting',
        'he spreads his arms wide, the staff on the right, the left hand open with fingers spread, floating slightly',
        'charging: he pulls the staff in front of his chest, both hands on it, hunched, eyes glowing',
        'the cast: he thrusts the staff forward to the LEFT with both arms fully extended, the cape blown back, '
        'mouth open shouting',
        'the recoil: he is pushed back a step, the staff still pointing forward',
        'he spins the staff back to his side',
        'a victory pose: the staff planted beside him, the left hand on his hip, a smug grin',
    ], chain(7) + [(7, 8, S2)], 'K5 是出手那一張（魔法光、命中由程式＋pixelfx 加）。'),
}

# ── symbol keys: 8 keys (K1 = K8 = the game's resting symbol); one 2x4 sheet per symbol ────────────────────────────
SYMBOLS = {
    'H1': ('legendary sword stuck in a stone pedestal', [
        'the sword rattles in the stone, tilting 10 degrees left',
        'the sword tilts 10 degrees right, little stones jumping off the pedestal',
        'the sword pulls itself half way out of the stone, rising',
        'peak: the sword fully out, floating one sword-width above the pedestal, perfectly upright',
        'the sword spins once (blade seen edge-on, thin)',
        'the sword drops back and stabs into the stone, the pedestal squashed a little wider',
    ]),
    'H2': ('knight helmet with a red plume', [
        'the helmet squashes down, wider and shorter',
        'the helmet jumps up, stretched taller, the plume pressed down',
        'peak: the visor flips fully open, two little eyes looking out from the dark inside, the plume standing tall',
        'the helmet tilts and winks (one eye shut), the plume bouncing to the right',
        'the visor slams shut, the helmet squashed on landing',
        'the plume wobbles back to the left',
    ]),
    'H3': ('purple spellbook with a gold clasp and a red gem', [
        'the book trembles, the clasp popping open',
        'the cover lifts open a little, the pages fanning',
        'the book opens wide, floating, the pages flipping in the middle',
        'peak: the book fully open and upright, a purple rune shape floating above the pages',
        'the pages flip back the other way',
        'the book slams shut, squashed wide on landing',
    ]),
    'H4': ('round red potion flask with a cork', [
        'the flask squashes down, the liquid sloshing to the left',
        'the flask stretches up tall, the liquid sloshing right, the cork lifting',
        'peak: the cork pops out and floats above the flask, three big bubbles rising out of the neck',
        'the cork at its highest, the bubbles popping',
        'the cork falling back in, the flask leaning',
        'the cork back in, the flask squashed wide on landing, the liquid rocking',
    ]),
    'H5': ('gold coin sack tied with a red cord, coins at its base', [
        'the sack squashes down wide',
        'the sack jumps up tall, the knot loosening',
        'peak: the top bursts open and gold coins burst up out of it in a fountain, the sack round and fat',
        'the coins at their highest, spreading wide',
        'the coins raining back down into the sack',
        'the sack ties itself shut, squashed wide on landing, two coins bouncing at its base',
    ]),
    'L1': ('red cut ruby gem', [
        'the gem squashes down wide', 'the gem jumps up tall and stretched', 'peak: the gem spins a quarter turn, '
        'a bright white glint on the top facet', 'the gem spins another quarter turn (a new facet facing us)',
        'the gem falls back, squashed wide on landing', 'the gem settles, the glint fading',
    ]),
    'L2': ('blue cut sapphire gem', [
        'the gem squashes down wide', 'the gem jumps up tall', 'peak: the gem spins, a bright glint on the top facet',
        'another quarter spin', 'landing, squashed wide', 'settling',
    ]),
    'L3': ('green cut emerald gem', [
        'the gem squashes down wide', 'the gem jumps up tall', 'peak: the gem spins, a bright glint on the top facet',
        'another quarter spin', 'landing, squashed wide', 'settling',
    ]),
    'L4': ('purple cut amethyst gem', [
        'the gem squashes down wide', 'the gem jumps up tall', 'peak: the gem spins, a bright glint on the top facet',
        'another quarter spin', 'landing, squashed wide', 'settling',
    ]),
    'S': ('dungeon entrance: a stone gate shaped like a skull with torches on both sides and stairs inside', [
        'the torches flare up taller', 'the skull jaw starts to open, purple light inside the stairway',
        'the jaw opens wide, the eye sockets light up purple',
        'peak: the jaw fully open, the eyes glowing bright, the torches at their tallest',
        'the jaw closing, the glow dimming', 'the jaw shut, the torches back to normal, the gate shakes once',
    ]),
    'KILL': ('wooden treasure chest with gold bands and a keyhole', [
        'the chest squashes down, the lock rattling', 'the chest hops up, the lid lifting a crack, gold light inside',
        'the lid opening halfway, gold coins peeking out', 'peak: the lid fully open, a pile of gold and a gem rising '
        'out of it', 'the lid slamming shut', 'the chest squashed wide on landing, the lock swinging',
    ]),
    'VS': ('a purple-orb staff and a sword crossed in an X', [
        'the two weapons pull apart, leaning away from each other', 'they swing further apart, ready to clash',
        'they clash: the weapons crossed tight again, the sword in front', 'peak: they clash hard, both pushed '
        'together, crossing higher and tighter', 'they bounce apart a little', 'they settle back into the X',
    ]),
}


def cols_for(code):
    n = len(ACTIONS[code][4])
    return [n] if n <= 6 else [4, 4]


def sheet_names(code):
    return [f'{code}.png'] if len(cols_for(code)) == 1 else [f'{code}-a.png', f'{code}-b.png']


def action_prompt(code, part):
    who, title, cue, total, keys, pairs, note = ACTIONS[code]
    cols = cols_for(code)
    lo = sum(cols[:part])
    shown = keys[lo:lo + cols[part]]
    lines = ' '.join(f'Column {i + 1}: {t}.' for i, t in enumerate(shown))
    extra = ''
    if part == 1:
        extra = (f' (The second reference image shows key frames 1 to 4 of this same action; keep exactly that figure. '
                 f'This sheet is key frames 5 to 8.)')
    return '\n\n'.join([STYLE, layout(cols[part], BG_TEXT[who]), CHAR[who],
                        f'Action: {title.split("（")[0]} — key frames {lo + 1} to {lo + len(shown)}.{extra} {lines}'])


def symbol_prompt(code):
    what, keys = SYMBOLS[code]
    seq = ['exactly the reference symbol, unchanged'] + keys + ['exactly the reference symbol again, unchanged']
    lines = ' '.join(f'Cell {i + 1}: {t}.' for i, t in enumerate(seq))
    return '\n\n'.join([
        STYLE.replace('Cute chibi proportion (about 3 heads tall) but clearly an adult. ', ''),
        'Layout: the canvas is a grid of 2 rows x 4 columns of equal cells, read left to right, top row first. One '
        'object per cell, centred, at exactly the same scale and camera in every cell, the object about 45% of the cell '
        'height at rest so there is room to jump, stretch and burst. The object rests on one shared baseline at 80% of '
        'each cell height. Squash and stretch are EXAGGERATED (this plays at about 120 pixels on screen: small changes '
        'look frozen). No numbers, labels, borders, grid lines, motion lines, sparkles, stars, glow or shadows. The '
        'background is one flat pure magenta #ff00ff colour everywhere.',
        f'Object (match the reference image exactly, same design, same colours, same outline): a {what}.',
        f'Action: a short lively act, 8 key frames. {lines}'])


# ── background (layered) ────────────────────────────────────────────────────────────────────────────────────────
BG_PROMPT_STYLE = ('16-bit pixel art dungeon background, chunky readable pixels on one consistent grid (each art pixel '
                   'about 3.5x3.5 image pixels), hard pixel edges, no anti-aliasing, dithering only in big soft areas '
                   '(fog, glow), limited palette of cold slate blues and greys with warm torch orange accents, the same '
                   'colours as the reference image. Wide 16:9 view.')
BG_RULE = ('IMPORTANT composition: the middle 55% of the width will be covered by the slot reels, so the middle is a '
           'calm, low-detail stone wall with only big simple shapes. All the interesting features, light sources and '
           'props are in the LEFT 22% and RIGHT 22% of the image. The bottom 12% is floor. No characters, no text.')
SCENES = {
    'mg': ('主遊戲：地城走廊', 'main-dungeon-wall.png',
           'A cold dungeon corridor. LEFT side: a deep stone alcove with a wall torch, a rusty iron cage hanging from '
           'a chain, a wooden weapon rack with a spear and a shield, cobwebs in the top corner, a small pile of bones '
           'and gold coins on the floor. RIGHT side: an arched side passage leading into darkness with a faint warm '
           'light at its far end, a second wall torch, a heavy chain hanging from the ceiling, a tattered red banner '
           'with a gold sword emblem, a puddle on the floor under a drip.',
           [('torch_L', '左火把（只畫鐵座，火由逐格表）'), ('torch_R', '右火把座'), ('cage', '吊籠＋鏈（會擺）'),
            ('chain_R', '右邊垂鏈（會擺）'), ('banner_R', '紅旗（會飄）'), ('puddle', '水窪（滴水漣漪）'),
            ('far_light', '右通道盡頭的暖光（會呼吸）')]),
    'fg': ('免費遊戲：岩漿層', 'deep-dungeon.png',
           'A deeper dungeon level with lava. LEFT side: a lava waterfall pouring from a crack in the wall into a '
           'glowing lava pool, orange crystals growing out of the rock, a stone brazier with fire. RIGHT side: a '
           'second lava fall, a rope bridge hanging over a chasm in the background, broken pillars, another brazier. '
           'The lava light comes from below and paints the stones warm orange.',
           [('lavafall_L', '左岩漿瀑布（流動）'), ('lavafall_R', '右岩漿瀑布'), ('pool_L', '岩漿池（冒泡）'),
            ('brazier_L', '左火盆座'), ('brazier_R', '右火盆座'), ('bridge', '吊橋（會晃）'), ('crystals', '水晶（亮暗）')]),
    'sfg': ('BOSS LAIR：魔王房', 'boss-lair.png',
            'The demon lord\'s throne hall. In the far middle an empty throne under a purple stained-glass window '
            '(simple, it will be covered). LEFT side: a big wall torch, two hanging purple banners with gold trim, a '
            'tall candelabra with five candles. RIGHT side: the same mirrored with a different banner emblem (a gold '
            'crown), a second candelabra, a bubbling purple cauldron on the floor. A faint purple magic circle on the '
            'floor at both sides.',
            [('banners_L', '左旗兩面（會飄）'), ('banners_R', '右旗兩面'), ('candles_L', '左燭台座'), ('candles_R', '右燭台座'),
             ('cauldron', '紫色大鍋（冒泡）'), ('window', '彩繪玻璃後的閃電光')]),
}
LOOPS = {  # object loop sheets: 2 rows x 6 cells = 12 drawings, on magenta, the object only
    'flame-torch': 'a wall torch flame (only the fire, no holder), orange and yellow with a white-yellow core, '
                   'about 3 times taller than wide',
    'flame-brazier': 'a wide brazier fire (only the fire), orange and yellow, flickering with tongues of flame',
    'flame-candle': 'a row of five small candle flames on one line (only the flames), each flickering differently',
    'banner': 'a tattered red cloth banner with a gold sword emblem hanging from a short horizontal pole, waving gently '
              'in a draft from the left',
    'cage': 'a rusty iron birdcage-shaped prison cage hanging from a short chain, swinging slowly left and right like a '
            'pendulum (the chain top stays fixed at the top centre of the cell)',
    'chain': 'a heavy iron chain hanging straight down from the top of the cell, swinging slowly like a pendulum',
    'lava-fall': 'a narrow lava waterfall, bright orange and yellow, the bright streaks moving DOWN from cell to cell',
    'lava-bubbles': 'a small lava pool seen from the side with bubbles rising, swelling and popping',
    'cauldron': 'a black iron cauldron with purple bubbling liquid, bubbles swelling and popping, a wisp of purple steam',
    'purple-banner': 'a purple cloth banner with gold trim and a gold crown emblem, waving gently',
}


def write_sheet():
    L = []
    w = L.append
    w('# Loot Knight 奪寶騎士 — 第二輪動態生圖單（背景、人物、獎圖一次開齊）')
    w('')
    w('> 產生方式：`wp/apps/LootKnight像素地城/design/cels/round2.py write`（改腳本重跑，不要手改這份）。')
    w('> 依據：2026-12-11 使用者「背景動態要加強，看有沒有需要重生圖；獎圖＆人物的動態也是，中間格可以補，動作可以大一點多一點」，')
    w('> 以及逐格最多張數規則（大反應／招式 16、小反應／失望／低動作 15、待機／備戰／循環 12、獎圖小戲 15、獎圖待機 12）。')
    w('')
    w('## 0. 為什麼要重生')
    w('')
    w('| 部分 | 現況 | 這輪 |')
    w('|---|---|---|')
    w('| 背景 | 三張場景都是**一整張平面圖**，沒有分物件層；主遊戲左側只有一支火把、右側只有走廊，能動的東西很少。程式只能從圖上摳火焰。 | **重生**：每張場景一張乾淨底圖＋物件層，兩側放滿會動的道具（吊籠、垂鏈、旗、水窪、岩漿瀑布、吊橋、燭台、大鍋）；道具動畫另生 12 張循環。 |')
    w('| 人物 | 騎士／魔王：待機 4 張、備戰 4、小獎 6、大獎 12／17、失望 9；關鍵格只有 3–5 張，動作偏小（腳不離地）。 | **重生關鍵格**（每個動作 6 或 8 張，動作加大：跳起、轉劍、拋接、坐地生氣），中間格同一輪補滿。新增：待機小戲、站起來、衝刺、跑步循環、魔王戰出招。 |')
    w('| 獎圖 | 落地／中獎小戲是程式從靜止圖做的 6 張替代格；待機只有換色。 | 每個獎圖 8 張關鍵小戲（→15 張）＋在靜止圖上畫 12 張待機動作。 |')
    w('')
    w('## 1. 交件方式（全部一樣）')
    w('')
    w('- **畫布**：1792×1024。**底色**：騎士、獎圖、背景物件用純洋紅 `#ff00ff`；**魔王用純綠 `#00ff00`**（紫紅衣服）。')
    w('- **交原始輸出**：不去背、不裁、不縮、不修。一張不滿意整張重生。')
    w('- 存放：關鍵格 → `E:\\stake\\proposals\\LootKnight像素地城\\cels\\round2\\keys\\<代號>.png`；中間格與待機編輯 → `cels\\round2\\inbetween\\<名稱>-a.png`；背景 → `cels\\round2\\bg\\<代號>.png`。')
    w('- **參考圖**：每張都附；同一動作第二張（`-b`）再附上第一張（`-a`）的成品。人物附 `cels\\round2\\ref\\K-rest.png`／`B-rest.png`（遊戲裡現在的站姿），獎圖附 `cels\\round2\\ref\\<代號>.png`。')
    w('')
    w('## 2. 一輪的順序（關鍵格和中間格同一輪交）')
    w('')
    w('1. 生 §4 人物關鍵格、§5 獎圖關鍵格，挑好存成 `keys\\<代號>.png`（兩張的動作存 `<代號>-a.png`、`<代號>-b.png`）。')
    w('2. 跑 `python E:\\stake\\wp\\apps\\LootKnight像素地城\\design\\cels\\round2.py inputs <代號> ...`，會在 `inbetween\\` 產生每一對關鍵格的編輯輸入圖（`<名稱>-input.png`）和提示詞（`<名稱>.txt`）。')
    w('3. 用**圖片編輯**（不是重新生圖）：input 圖＋`.txt` 全文。左右兩欄是關鍵格，一個點都不能動，只畫中間空欄（1 張＝一半；2 張＝1/3、2/3）。存 `<名稱>-a.png`。')
    w('4. §3 的待機編輯輸入圖**現在就有**，直接做。')
    w('5. 背景 §6 跟人物獨立，可以平行做。')
    w('6. 整批交給 Claude：切格、像素化（112×160 美術格、32 色、二值透明）、不動部位貼回、出圖集、停格表、接進遊戲。')
    w('')
    # §3 edit inputs available now
    w('## 3. 現在就能做的編輯（已附輸入圖）')
    w('')
    w('| 名稱 | 張數 | 做什麼 |')
    w('|---|---|---|')
    w('| `K-idle-sway` | 6 | 騎士站姿 6 欄，只動披風下擺和頭頂紅羽（起伏 1–2 點），其他點不動 |')
    w('| `K-idle-blink` | 3 | 騎士站姿 3 欄：半閉眼、閉眼、半閉眼 |')
    w('| `B-idle-sway` | 6 | 魔王站姿 6 欄，只動斗篷下擺和頭髮尾端 |')
    w('| `B-idle-blink` | 3 | 魔王站姿 3 欄：半閉眼、閉眼、半閉眼 |')
    for code in SYMBOLS:
        w(f'| `{code}-idle-motion` | 12 | 遊戲裡的靜止獎圖 2 排×6 格，畫 12 張待機動作（{SYMBOL_IDLE[code]}），每次 1–3 點；設計、大小、外框不變 |')
    w('')
    w('> 待機＝站姿＋擺動 6 張＋眨眼 3 張，程式組成 12 張循環（memory：生成的呼吸循環會沸騰，所以用編輯做）。')
    w('')
    # §4 characters
    w('## 4. 人物關鍵格')
    w('')
    w('| 代號 | 動作 | 遊戲 cue | 關鍵 | 總張數 | 生圖 |')
    w('|---|---|---|---|---|---|')
    tot_keys = tot_frames = 0
    for code, (who, title, cue, total, keys, pairs, note) in ACTIONS.items():
        tot_keys += len(sheet_names(code))
        tot_frames += total
        w(f'| `{code}` | {title} | {cue} | {len(keys)} | {total} | {"、".join(f"`{n}`" for n in sheet_names(code))} |')
    w('')
    w(f'合計 {len(ACTIONS)} 個動作、{tot_keys} 張關鍵格生圖、遊戲裡 {tot_frames} 張畫格。')
    w('')
    for code, (who, title, cue, total, keys, pairs, note) in ACTIONS.items():
        w(f'### {code} {title}')
        w('')
        w(f'- 參考圖：{REF[who]}')
        w(f'- 總張數 {total}：' + '、'.join(f'K{a}→K{b} {"1" if c == S1 else "2"} 張' for a, b, c in pairs))
        if note:
            w(f'- {note}')
        w('')
        for part, name in enumerate(sheet_names(code)):
            w(f'**`{name}`**')
            w('')
            w('```')
            w(action_prompt(code, part))
            w('```')
            w('')
    # §5 symbols
    w('## 5. 獎圖小戲關鍵格（每個獎圖 1 張，2 排×4 格）')
    w('')
    w('第 1、8 格＝遊戲裡的靜止獎圖（參考圖 `cels\\round2\\ref\\<代號>.png`），中間 6 格是動作。收回後 K1→K2 … K7→K8 各補 1 張中間格＝15 張。落地時演、中獎時演；L1–L4 只在中獎時演。W（WILD 字）不做小戲，由程式＋pixelfx 火苗處理。')
    w('')
    for code in SYMBOLS:
        w(f'**`{code}-act.png`**')
        w('')
        w('```')
        w(symbol_prompt(code))
        w('```')
        w('')
    # §6 background
    w('## 6. 背景（分層）')
    w('')
    w('每個場景交：`<場景>-far.png`（乾淨底圖：所有會動的道具都**不畫**，被遮住的牆面要畫完）＋ `<場景>-props.png`（同一個構圖、同一個鏡頭，只有會動的道具，其他全部洋紅）。Claude 會縮到 512×288 美術格、鎖色票、把道具切成各自一層。直式（240×427）沿用現有，之後需要再開。')
    w('')
    w(f'構圖規則：{BG_RULE}')
    w('')
    for sc, (title, ref, desc, props) in SCENES.items():
        w(f'### {sc}：{title}')
        w('')
        w(f'- 參考圖：`wp/apps/LootKnight像素地城/design/source/loot-knight/` 下的 `{ref}`（現有畫面，畫風和色調照它，構圖改成兩側豐富）')
        w('- 道具層：' + '、'.join(f'`{k}` {v}' for k, v in props))
        w('')
        w(f'**`{sc}-far.png`**')
        w('')
        w('```')
        w('\n\n'.join([BG_PROMPT_STYLE, BG_RULE, desc + ' Draw the scene WITHOUT these movable props (leave clean wall where '
                       'they would be): ' + ', '.join(k for k, _ in props) + '. The torches, braziers and candelabras keep '
                       'their holders but have NO fire.']))
        w('```')
        w('')
        w(f'**`{sc}-props.png`**（附上 `{sc}-far.png` 當參考）')
        w('')
        w('```')
        w('\n\n'.join([BG_PROMPT_STYLE, 'Exactly the same composition and camera as the reference image, but draw ONLY '
                       'these movable props in their places, everything else is flat pure magenta #ff00ff: ' +
                       ', '.join(f'{k}' for k, _ in props) + '. No fire, no glow.', desc]))
        w('```')
        w('')
    w('### 道具動畫循環（2 排×6 格＝12 張，洋紅底）')
    w('')
    w('每格同一個物件、同一個大小、同一個掛點，畫成一個無縫循環（第 12 格接回第 1 格）。火焰、燭火也用這個做（現在遊戲裡的火是從背景圖摳的 6 張）。')
    w('')
    for k, what in LOOPS.items():
        w(f'**`loop-{k}.png`**')
        w('')
        w('```')
        w('\n\n'.join([STYLE.replace('Cute chibi proportion (about 3 heads tall) but clearly an adult. ', '').replace(
            'sprite', 'animation loop'),
            'Layout: a grid of 2 rows x 6 columns of equal cells, read left to right, top row first. The same object in '
            'every cell at exactly the same size and position (the fixed point stays on the same pixel), drawn as 12 '
            'frames of ONE seamless loop: cell 12 flows back into cell 1. The motion is clearly visible between cells. '
            'No numbers, borders, grid lines, sparkles or shadows. Background flat pure magenta #ff00ff.',
            f'Object: {what}.']))
        w('```')
        w('')
    w('## 7. 張數總表')
    w('')
    n_char_inb = sum(sum(c for _, _, c in ACTIONS[k][5]) for k in ACTIONS)
    w('| 類別 | 生圖 | 編輯 |')
    w('|---|---|---|')
    w(f'| 人物關鍵格 | {tot_keys} | — |')
    w(f'| 人物中間格 | — | {sum(len(ACTIONS[k][5]) for k in ACTIONS)} 張輸入（{n_char_inb} 張畫格） |')
    w(f'| 人物待機擺動／眨眼 | — | 4 |')
    w(f'| 獎圖小戲關鍵格 | {len(SYMBOLS)} | — |')
    w(f'| 獎圖小戲中間格 | — | {len(SYMBOLS) * 7} |')
    w(f'| 獎圖待機動作 | — | {len(SYMBOLS)} |')
    w(f'| 背景（far＋props） | {len(SCENES) * 2} | — |')
    w(f'| 道具循環 | {len(LOOPS)} | — |')
    w('')
    w('## 8. 收圖後（Claude）')
    w('')
    w('切格對位（原地動作用腳底中點，跳起／衝刺用頭盔）→ 像素化 → 鎖 32 色 → 不動部位貼回 K1 → 頭頂每格差 ≤ 1 點 → 出圖集（存 1 倍＋nearest，順便解掉 88 MB 顯示記憶體的問題）→ 停格表依實際張數挑 → 狀態機接新 cue（待機小戲、站起來、魔王戰出招）→ 背景換成分層＋道具循環＋現有滴水／蝙蝠／老鼠。')
    SHEET_MD.write_text('\n'.join(L) + '\n', encoding='utf-8')
    return tot_keys


SYMBOL_IDLE = {
    'H1': '劍在石座裡左右晃一下、往上抽一點又插回',
    'H2': '頭盔輕跳、紅羽擺動、面罩掀開一點',
    'H3': '書本浮起一點、封面掀一下、寶石亮暗',
    'H4': '瓶子左右搖、液面晃、冒一顆泡泡',
    'H5': '錢袋蹲一下、口子吐出一枚金幣又吞回',
    'L1': '寶石輕跳、轉一點角度',
    'L2': '寶石輕跳、轉一點角度',
    'L3': '寶石輕跳、轉一點角度',
    'L4': '寶石輕跳、轉一點角度',
    'S': '火把火焰跳動、骷髏眼窩亮一下',
    'KILL': '寶箱蓋子跳一下、鎖頭擺',
    'VS': '劍和杖互相輕碰一下',
}


# ── edit inputs ────────────────────────────────────────────────────────────────────────────────────────────────
def rest_pose(who):
    key = {'K': 'driver', 'B': 'rival'}[who]
    sheet = Image.open(SPR / f'people/{key}_idle.webp').convert('RGBA')
    return sheet.crop((0, 0, 112, 160))


def on_bg(img, bg):
    base = Image.new('RGBA', img.size, bg + (255,))
    base.alpha_composite(img)
    return base.convert('RGB')


def strip(cells, bg, pad=0.12):
    """cells (RGBA, same size) side by side, blown up by a whole number to fit 1792x1024, on bg"""
    cw, ch = cells[0].size
    n = len(cells)
    f = max(1, min(int(1792 / (n * cw * (1 + pad))), int(1024 / (ch * (1 + pad)))))
    W, H = 1792, 1024
    out = Image.new('RGB', (W, H), bg)
    step = W / n
    for i, c in enumerate(cells):
        big = c.resize((cw * f, ch * f), NEAREST)
        x = round(step * i + (step - big.width) / 2)
        y = round(H * 0.92) - big.height
        out.paste(on_bg(big, bg), (x, y), big)
    return out, f


def grid(cell, rows, cols, bg, room=0.6):
    """the same image in every cell of a rows x cols grid, with `room` spare space around it for motion"""
    cw, ch = cell.size
    W, H = 1792, 1024
    f = max(1, min(int(W / cols / (cw * (1 + room))), int(H / rows / (ch * (1 + room)))))
    out = Image.new('RGB', (W, H), bg)
    big = cell.resize((cw * f, ch * f), NEAREST)
    for r in range(rows):
        for c in range(cols):
            x = round(W / cols * c + (W / cols - big.width) / 2)
            y = round(H / rows * r + (H / rows - big.height) * 0.6)
            out.paste(on_bg(big, bg), (x, y), big)
    return out, f


def write_inputs_now():
    inb = OUT / 'inbetween'
    ref = OUT / 'ref'
    for d in (inb, ref, OUT / 'keys', OUT / 'bg'):
        d.mkdir(parents=True, exist_ok=True)
    made = []
    for who, cloth, eyes in (('K', 'the bottom of the red cape and the red helmet plume', 'his eyes'),
                             ('B', 'the bottom hem of the crimson cape and the ends of the long dark-red hair', 'his yellow eyes')):
        rest = rest_pose(who)
        on_bg(rest.resize((rest.width * 4, rest.height * 4), NEAREST), BG[who]).save(ref / f'{who}-rest.png')
        img, f = strip([rest] * 6, BG[who])
        img.save(inb / f'{who}-idle-sway-input.png')
        (inb / f'{who}-idle-sway.txt').write_text(
            f'Image edit. The image shows the same pixel-art figure 6 times (each art pixel is {f}x{f} image pixels). '
            f'Keep every pixel of the figure exactly as it is EXCEPT {cloth}. Turn the 6 columns into 6 frames of one '
            'gentle seamless loop of the loose cloth in a soft draft: column 1 unchanged; column 2 the loose parts lift '
            '1 art pixel up and back; column 3 lifted furthest, 2 art pixels; column 4 halfway back; column 5 hanging '
            '1 art pixel lower and closer to the body than column 1; column 6 halfway back toward column 1. Same pixel '
            'grid, same colours, same outline, no new colours, no blur. Background stays flat.', encoding='utf-8')
        img, f = strip([rest] * 3, BG[who])
        img.save(inb / f'{who}-idle-blink-input.png')
        (inb / f'{who}-idle-blink.txt').write_text(
            f'Image edit. The image shows the same pixel-art figure 3 times (each art pixel is {f}x{f} image pixels). '
            f'Change ONLY {eyes}, nothing else: column 1 eyes half closed (the upper eyelid down to the middle), '
            'column 2 eyes fully closed (a single dark line), column 3 eyes half closed again. Every other pixel stays '
            'exactly the same. Same pixel grid and colours, no blur.', encoding='utf-8')
        made += [f'{who}-idle-sway', f'{who}-idle-blink']
    for code, what in SYMBOL_IDLE.items():
        sym = Image.open(SPR / f'symbols/{code}.png').convert('RGBA')
        on_bg(sym.resize((sym.width * 12, sym.height * 12), NEAREST), BG['S']).save(ref / f'{code}.png')
        img, f = grid(sym, 2, 6, BG['S'])
        img.save(inb / f'{code}-idle-motion-input.png')
        (inb / f'{code}-idle-motion.txt').write_text(
            f'Image edit. The image shows the same pixel-art slot symbol 12 times in a grid of 2 rows x 6 columns '
            f'(each art pixel is {f}x{f} image pixels), read left to right, top row first. Turn the 12 cells into 12 '
            f'frames of one seamless idle loop with real motion: {SYMBOL_IDLE_EN[code]}. Cell 1 and cell 12 stay '
            'exactly the original symbol. The motion builds up from cell 2, peaks around cell 6-7 and settles back by '
            'cell 11; every move is 1-3 art pixels. Keep the object\'s design, size, colours and one-pixel outline '
            'exactly; parts that do not move keep every pixel. No sparkles, no stars, no glow, no shadow, no new '
            'colours, no blur. Background stays flat magenta.', encoding='utf-8')
        made.append(f'{code}-idle-motion')
    return made


SYMBOL_IDLE_EN = {
    'H1': 'the sword wiggles in its stone (tilting 1 pixel left, then right), then rises 2 pixels out of the stone and '
          'sinks back in',
    'H2': 'the helmet hops 2 pixels and lands, the red plume swaying left and right, the visor lifting 1 pixel and '
          'dropping back',
    'H3': 'the book floats up 2 pixels and back, the front cover lifting open a crack and closing, the red gem '
          'brightening one shade and back',
    'H4': 'the flask rocks left and right, the liquid level tilting the other way, one bubble rising inside and popping',
    'H5': 'the sack squashes 1 pixel and springs back, the mouth opening a crack to show one coin, then closing',
    'L1': 'the gem hops 2 pixels and lands, turning slightly so the light facet moves',
    'L2': 'the gem hops 2 pixels and lands, turning slightly so the light facet moves',
    'L3': 'the gem hops 2 pixels and lands, turning slightly so the light facet moves',
    'L4': 'the gem hops 2 pixels and lands, turning slightly so the light facet moves',
    'S': 'the two torch flames flicker taller and shorter, the skull eye sockets lighting up purple once and dimming',
    'KILL': 'the chest lid hops open a crack and slams shut, the padlock swinging left and right',
    'VS': 'the sword and the staff tap against each other once: they part 2 pixels and clack back together',
}


def pairs_for(code):
    if code in ACTIONS:
        return ACTIONS[code][0], ACTIONS[code][5], len(ACTIONS[code][4]), cols_for(code)
    sym = code.removesuffix('-act')
    if sym in SYMBOLS:
        return 'S', chain(8), 8, [8]
    raise SystemExit(f'unknown code {code}')


def keys_of(code, n, cols):
    """the delivered key sheet(s) cut into n RGBA crops"""
    kd = OUT / 'keys'
    files = [kd / f'{code}.png'] if len(cols) == 1 else [kd / f'{code}-a.png', kd / f'{code}-b.png']
    missing = [f for f in files if not f.exists()]
    if missing:
        raise SystemExit('missing ' + ', '.join(str(m) for m in missing))
    out = []
    for f, c in zip(files, cols):
        rgba = cc.key(f)  # B-* sheets are keyed on green, the rest on magenta (cels_common.key)
        if c == 8:  # symbol 2x4 grid: split the halves first
            h = rgba.shape[0] // 2
            out += [x for x, _ in cc.split(rgba[:h], 4)] + [x for x, _ in cc.split(rgba[h:], 4)]
        else:
            out += [x for x, _ in cc.split(rgba, c)]
    return [Image.fromarray(x) for x in out[:n]]


def write_inputs(codes):
    inb = OUT / 'inbetween'
    inb.mkdir(parents=True, exist_ok=True)
    report = {}
    for code in codes:
        who, pairs, n, cols = pairs_for(code)
        keys = keys_of(code, n, cols)
        # one scale for the action: the first key's height sets it
        h0 = keys[0].height
        for i, (a, b, c) in enumerate(pairs, start=1):
            ka, kb = keys[a - 1], keys[b - 1]
            hmax = max(ka.height, kb.height)
            empty = Image.new('RGBA', ka.size, (0, 0, 0, 0))
            cells = [ka] + [empty] * c + [kb]
            cw = max(x.width for x in cells)
            canvas = [Image.new('RGBA', (cw, hmax), (0, 0, 0, 0)) for _ in cells]
            for cv, x in zip(canvas, cells):
                cv.alpha_composite(x, ((cw - x.width) // 2, hmax - x.height))
            img, f = strip(canvas, BG[who], pad=0.05)
            name = f'{code}-{i}'
            img.save(inb / f'{name}-input.png')
            where = 'the empty middle column: the exact halfway pose' if c == 1 else \
                'the two empty middle columns: one third and two thirds of the way from LEFT to RIGHT'
            (inb / f'{name}.txt').write_text(
                f'Image edit. The leftmost and rightmost figures are two key frames of one pixel-art animation (key '
                f'{a} and key {b}); keep every pixel of them exactly. Draw {where}. Same character, same scale, same '
                'pixel grid, same colours and outline, the feet on the same ground line unless both keys are off the '
                'ground. The in-between must be BETWEEN the two keys (arms, weapon, head and cape not ahead of the right '
                'key and not behind the left key). No motion lines, no effects, no blur. Background stays flat.\n\n'
                + (CHAR[who] if who in CHAR else ''), encoding='utf-8')
            report[name] = {'code': code, 'keys': [a, b], 'count': c}
        print(code, len(pairs), 'inputs', 'scale', h0)
    pj = inb / 'pairs.json'
    old = json.loads(pj.read_text(encoding='utf-8')) if pj.exists() else {}
    old.update(report)
    pj.write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'write'
    if cmd == 'write':
        made = write_inputs_now()
        n = write_sheet()
        print('sheet', SHEET_MD, 'key sheets', n, 'edit inputs now', len(made))
    elif cmd == 'inputs':
        write_inputs(sys.argv[2:])
    else:
        raise SystemExit(__doc__)
