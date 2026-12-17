"""Loot Knight in-between sheets, round 1 (2026-12-05): [key A | empty | key B] inputs for IMAGE EDIT.

For every pair in build_cast_cels.PAIRS: both key drawings exactly as the game shows them (the art-grid
pixels, placed on one canvas by the action's anchor rule), blown up by one whole number with NEAREST so the
pixel grid stays visible, on the sheet colour of the figure (knight magenta, boss green), feet on one ground
line, in columns 0 and 2 of a 1792x1024 sheet. Writes <name>-input.png, <name>.txt (the prompt) and pairs.json
to proposals/.../cels/inbetween1/. The delivered <name>-a.png is cut back by build_cast_cels.py (mid_drawing).

    python design/cels/build_inbetween_inputs.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_cast_cels as cc  # noqa: E402

SHEET, COL = (1792, 1024), 597
GROUND = round(1024 * 0.92)
BG = {'K': (255, 0, 255), 'B': (0, 255, 0)}
WHO = {'K': ('driver', 'the knight'), 'B': ('rival', 'the boss')}

# character text = LOOTKNIGHT_角色逐格生圖單.md §2 (the batch-1 prompts)
CHAR = {
    'K': ('an adult knight seen in three-quarter view, facing LEFT. Steel-blue plate armour with gold trim and a round '
          'gold stud on each pauldron, a red cape over his back, a steel helmet with the visor raised showing his face, '
          'a tall red feather plume on top of the helmet. Brown hair at the sides, thick brown moustache and short '
          'stubble. Brown leather belt with a gold buckle, dark brown trousers, steel greaves and boots. In his right '
          'hand (the hand nearer the viewer\'s left) a short straight sword with a gold crossguard; on his left arm a '
          'round steel-blue shield with a gold rim and gold boss'),
    'B': ('an adult demon lord seen in three-quarter view, facing LEFT. Lilac-grey skin, two big curved ivory ram horns, '
          'long wavy dark-red hair, pointed ears with gold earrings, small yellow glowing eyes, two lower fangs poking up, '
          'a smug comical grin (funny, not scary). Purple long coat with gold buttons and gold trim, a white lace jabot '
          'with a small gold crown brooch, a brown belt with a gold buckle, puffy dark-plum trousers, purple boots with '
          'gold bands, a big crimson cape with gold swirl trim on the collar. In his right hand (the hand nearer the '
          'viewer\'s left) a purple staff topped by a gold fleur ornament holding a glowing purple orb'),
}

# what happens between LEFT and RIGHT (the key poses of batch 1), per figure, action and pair index
MOTION = {
    'K': {
        'big': ['from the relaxed standing pose into the wind-up of a victory cheer: knees starting to bend, shoulders '
                'starting to hunch, the sword hand on its way back down behind his hip',
                'out of the wind-up he rises: legs half straightened, the sword swinging forward and up, about hip to '
                'chest height, mouth starting to open',
                'the sword keeps rising from shoulder height toward straight up overhead: the arm almost fully extended, '
                'the body stretching tall, the cape starting to flare',
                'from the raised sword tilted to the RIGHT he brings it back down: the sword between overhead and '
                'shoulder height, the body coming back upright, the cape swinging back',
                'from the sword at shoulder height back to the relaxed standing pose: the sword hand lowering, '
                'the grin softening'],
        'small': ['from the relaxed standing pose the sword hand starts pumping up in a fist, about waist height, '
                  'the head starting to nod down',
                  'from the nod (eyes squeezed shut) the head comes back up halfway, the grin opening',
                  'the sword hand comes back down from chest height to the relaxed standing pose'],
        'lose': ['from the relaxed standing pose into a shocked start: the upper body starting to jerk back, '
                 'eyes opening wide, the feather starting to stand up, the hands lifting a little',
                 'from the shocked start into staggering: the body tilting back, the sword tip starting to drop',
                 'from staggering into deflated: the knees starting to bend, the shoulders slumping, the head lowering, '
                 'the sword tip nearly on the ground',
                 'from deflated (knees bent, head down) toward kneeling on one knee: the body lower, one knee halfway '
                 'to the ground, both hands moving onto the sword pommel'],
        'launch': ['from the relaxed standing pose into the coil of a dash attack: knees half bent, the shield coming '
                   'forward, the sword hand on its way up beside his head',
                   'out of the full coil (sword high behind his head) into the push-off: the front foot halfway into a '
                   'big step to the LEFT, the body leaning forward-left, the sword starting to swing forward'],
    },
    'B': {
        'big': ['from the standing pose into the wind-up of a villain laugh: leaning back a little, chin tucking, the '
                'staff on its way in toward his chest',
                'out of the wind-up he rises: the staff lifting from chest height toward the shoulder, the left hand '
                'starting to leave the hip',
                'the staff keeps rising from shoulder height toward high above his head: the arm almost fully '
                'extended, the head tipping back, the cape starting to spread',
                'from the laugh shaking forward (staff high) he settles: the staff halfway down toward chest height, '
                'the left hand on its way back to the hip',
                'from the staff at chest height back to the standing pose: the staff lowering to rest on the ground, '
                'the smug grin calming'],
        'low': ['from the standing pose into the low wind-up: leaning back a little, chin tucking, the staff on its way '
                'in to his chest (it never rises above the horns)',
                'from the low wind-up into the laugh: head halfway tilted back, shoulders hunching, eyes closing, '
                'the staff still at chest height'],
        'small': ['from the standing pose he starts lifting the staff a little off the ground, chin rising',
                  'from the staff lifted to thumping it down: the staff halfway down, the body starting to bounce down',
                  'from the thump (eyes closed, body bounced down) back to the standing pose'],
        'lose': ['from the standing pose into a shocked start: the upper body starting to jolt back, eyes widening, '
                 'the staff pulled in toward the front',
                 'from the shocked start into staggering: leaning back, the staff starting to tilt crooked, the left '
                 'hand starting to flail out',
                 'from staggering into deflated: shoulders slumping, the horns drooping forward, the cape starting to '
                 'wrap around him, the staff tipping onto his shoulder',
                 'from deflated toward curled up: crouching halfway down, the cape being pulled up over his body, the '
                 'staff tipping over'],
    },
}

PROMPT = '''Input image (edit this image): {name}-input.png
Pixel art in-between frame. The image has three equal columns on a flat {bgname} background.
The LEFT column and the RIGHT column are two consecutive key frames of one animation of {char}.
LEFT comes first, RIGHT comes after it. The MIDDLE column is empty.

Draw exactly ONE figure in the empty MIDDLE column: the same character, exactly halfway between LEFT and RIGHT.
Motion: {motion}.
Every part moves only half of the way from its LEFT position to its RIGHT position; parts that are the same in
LEFT and RIGHT stay exactly the same. Arcs, not straight lines: a swinging arm passes along the curve between the two.

Keep: the same face, helmet / horns, outfit, weapon, colours and outline colour; the same chunky pixel size
(one pixel block = the same size as in LEFT and RIGHT); the same height and proportions; the feet on the same
ground line as LEFT and RIGHT; facing the same direction.

Do NOT change, redraw, move or resize the LEFT and RIGHT figures. Keep the background one flat {bgname} colour.
No text, labels, numbers, frame lines, shadows on the ground, motion blur, speed lines, glow or effects.
Hard pixel edges, no anti-aliasing.'''


def stacked(action, drawings, ia, ib, rest_back):
    """the two keys on the action's canvas (art px, by its anchor rule) -> (A layer, B layer) as RGBA arrays"""
    canvas, foot, _ = cc.canvas_of(action)
    d = {x[0]: x for x in drawings}
    la, lb = cc.place([d[ia][1], d[ib][1]], canvas, foot, 1, [d[ia][2], d[ib][2]], rest_back)
    return np.asarray(la), np.asarray(lb), foot


def build(p):
    who, label = WHO[p]
    K = cc.keys(who, p)
    out = cc.INB
    out.mkdir(parents=True, exist_ok=True)
    meta = {}
    for action, pairs in cc.PAIRS.items():
        if action not in K:
            continue
        for i, (ia, ib) in enumerate(pairs):
            name = cc.pair_name(p, action, i)
            A, B, foot = stacked(action, K[action], ia, ib, K.get('_rest_back'))
            alpha = (A[..., 3] > 0) | (B[..., 3] > 0)
            ys, xs = np.nonzero(alpha)
            x0, x1 = xs.min() - 3, xs.max() + 4
            y0, y1 = ys.min() - 3, foot
            w, h = x1 - x0, y1 - y0
            k = int(min(0.88 * COL / w, 0.86 * GROUND / h))
            sheet = Image.new('RGBA', SHEET, BG[p] + (255,))
            for col, L in ((0, A), (2, B)):
                im = Image.fromarray(L[y0:y1, x0:x1]).resize((w * k, h * k), Image.NEAREST)
                ox = col * COL + (COL - w * k) // 2
                sheet.alpha_composite(im, (ox, GROUND - h * k))
            sheet.convert('RGB').save(out / f'{name}-input.png')
            text = PROMPT.format(name=name, bgname='magenta (#FF00FF)' if p == 'K' else 'green (#00FF00)',
                                 char=CHAR[p], motion=MOTION[p][action][i])
            (out / f'{name}.txt').write_text(text, encoding='utf-8')
            d = {x[0]: x for x in K[action]}
            meta[name] = {'who': who, 'action': action, 'a': ia, 'b': ib, 'pixel': k,
                          'art_h': [int(d[ia][1].shape[0]), int(d[ib][1].shape[0])],
                          'mid': f'm_{ia}_{ib}', 'deliver': f'{name}-a.png'}
            print(f'{name}: {ia} -> {ib}, x{k}')
    return meta


if __name__ == '__main__':
    meta = {**build('K'), **build('B')}
    (cc.INB / 'pairs.json').write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding='utf-8')
    print(len(meta), 'pairs ->', cc.INB)
