# -*- coding: utf-8 -*-
"""Putt Monkey 2026-12-05: hand-drawn frame acts for H1-H4, Wild, Scatter and the ball (house-rules C1b),
"like Tunnel Teller", with BIGGER actions than the Blender acts they replace (user: 「獎圖動態也用逐格做大一點」).
Method: wp/.claude/skills/frame-animation/references/frame-animation.md 「圖騰也可以用」 (Pickle Panic layout:
free-standing objects, four drawings a sheet, 1-4 and 5-8; drawings 1 and 8 are the rest state, for scale only;
the game keeps its own art for them).

Writes, next to this file: ref-<sym>.png (the game's symbol on flat magenta), one prompt .txt per sheet and
MESSAGE_to_codex.txt.

    python -I design/圖騰逐格_20261205/build_order.py
"""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'static/assets/sprites/sushiSymbols')

STYLE = ('Original 1960s American summer-vacation postcard / travel-poster print, matching the reference image exactly: one clean '
         'confident black ink contour (outer line about twice the inner lines), flat opaque spot-colour planes with a slight '
         'print misregistration, a little paper tooth, at most a few halftone dots in the shadows. Only the colours of the '
         'reference image (flag red, cream, sky blue, turf green, lemon yellow, chrome grey, ink black); absolutely no gradients, '
         '3D render, bloom, glow, soft airbrush, lens flare, uniform grain or photo texture. No text, letters, numbers, logos or '
         'watermark anywhere. No people.')
HEAD = ('Canvas 1792x1024 px (keep the generator\'s native size if it differs; do not stretch or crop).\n'
        'Reference image 1: {ref} (the approved symbol: the REST state).\n'
        '(For the second sheet of the same symbol, also attach the first accepted sheet of this order, so shapes, colours, line weight '
        'and scale stay identical.)\n\n')
LAYOUT = ('LAYOUT: one wide image, canvas 1792x1024 px, showing the SAME object FOUR times side by side as four consecutive drawings of one '
          'hand-drawn animation, read left to right. Imagine the canvas divided into four equal vertical columns: one object per column, '
          'centred in its column, about {size} px wide at rest, all four at exactly the same scale, never touching each other, with at least '
          '30 px of empty background between neighbours and at every canvas edge. {room} The FIXED PARTS named below sit at exactly the same '
          'place and height in every column. It is the same object in every drawing: identical shapes, colours, line weight and shadow '
          'shapes as in the reference image; only the parts named under ACTION change. The action is BIG and bold, cartoon squash and '
          'stretch you can read at thumbnail size, with a clear step from one drawing to the next, like neighbouring key frames of film. '
          'No frame numbers, no labels, no arrows, no motion lines, no speed lines, no impact stars, no sweat drops, no sparkles, no added '
          'effects (the game adds them). BACKGROUND: one perfectly uniform flat magenta #FF00FF everywhere, no floor, no cast shadow.')
START = 'DRAWING 1: exactly the rest state of the reference image. '
END = 'DRAWING 8: exactly the rest state of the reference image again. '

SYMS = [
 dict(code='h1', file='h1.png', slug='windmill-whirl', size=300,
  room='Leave free space above and beside each one: the windmill stretches tall and the sails sweep wide in some drawings.',
  obj=('THE OBJECT (the same as in the reference image): a mini-golf windmill: a flag-red wooden house with cream trim and a round arched '
       'door hole at the bottom, a red cone roof, and four cream lattice sails on a hub at the front.'),
  fixed='FIXED PARTS: the bottom edge of the house and its door hole stay at exactly the same place in every drawing. Only the house body above them, the roof and the sails change. Nothing falls off.',
  act=('ACTION (the windmill winds up and whirls its sails; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the whole house squashes down, wider and lower, the roof pressed flat, the sails turned back a little anticlockwise. '
       'DRAWING 3: the house springs up taller and thinner, leaning slightly left, the sails turned an eighth of a turn clockwise. '
       'DRAWING 4: the house stretched tallest, the sails a quarter turn round, their tips bent backward as if whipping through the air. '
       'DRAWING 5: the peak: the sails half a turn round and fanned so wide they reach past the house on both sides, the roof tipped up like a hat. '
       'DRAWING 6: the house coming back down, the sails three quarters round, still bent. '
       'DRAWING 7: overshoot: the house squashed slightly wider than at rest and leaning right, the sails almost back to their rest angle. ' + END)),
 dict(code='h2', file='h2.png', slug='dino-chomp', size=330,
  room='Leave free space above each one: the head rears up in some drawings.',
  obj=('THE OBJECT (the same as in the reference image): a green plaster mini-golf dinosaur head obstacle with a big open mouth, round '
       'blunt white teeth and a hole in the side for the ball to roll through.'),
  fixed='FIXED PARTS: the flat base of the obstacle (its bottom edge and the lower jaw where it meets the ground) stays at exactly the same place in every drawing. The upper head and jaw change.',
  act=('ACTION (the dinosaur rears back and CHOMPS; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the head dips forward and down, the mouth half closed, the neck squashed. '
       'DRAWING 3: the head rears back and up, the mouth opening wider than at rest. '
       'DRAWING 4: the head thrown back at its highest, the mouth gaping enormously wide, every tooth showing. '
       'DRAWING 5: the peak: CHOMP: the head snapped forward and down, the jaws shut tight, the teeth meeting, the cheeks bulging. '
       'DRAWING 6: the head bouncing back up a little, the mouth opening again, the cheeks still puffed. '
       'DRAWING 7: overshoot: the mouth open slightly wider than at rest, the head tilted a little up. ' + END)),
 dict(code='h3', file='h3.png', slug='bag-pop', size=230,
  room='Leave a lot of free space above each one: the clubs shoot up high out of the bag in some drawings.',
  obj=('THE OBJECT (the same as in the reference image): a tall flag-red and cream striped golf bag with a strap, three chrome club heads '
       'sticking out of the top and a sky-blue towel hanging over its side.'),
  fixed='FIXED PARTS: the bottom of the bag stays at exactly the same place in every drawing. The bag body, the three clubs and the towel change. No club leaves the picture; the clubs always come back into the bag.',
  act=('ACTION (the bag hops and the clubs shoot out and drop back; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the bag squashes down, wider and shorter, the clubs sunk lower into it, the towel bunched. '
       'DRAWING 3: the bag stretches tall and thin, the three clubs shooting straight up out of the top, a third of their shafts showing. '
       'DRAWING 4: the clubs high above the bag, fanning apart, the towel flipping up over the rim. '
       'DRAWING 5: the peak: the three clubs at their highest, spread like a fan far above the bag with their whole shafts showing, the towel flying up like a flag. '
       'DRAWING 6: the clubs falling back into the bag, half their shafts showing, the towel falling. '
       'DRAWING 7: landed: the bag squashed slightly wider than at rest, the clubs rattled at different angles, the towel swinging. ' + END)),
 dict(code='h4', file='h4.png', slug='lemonade-splash', size=300,
  room='Leave free space above each one: the lemonade splashes up in some drawings.',
  obj=('THE OBJECT (the same as in the reference image): a glass mason jar of pale yellow lemonade with two ice cubes, a lemon slice on '
       'the rim and a red-and-white striped straw.'),
  fixed='FIXED PARTS: the bottom of the jar stays at exactly the same place in every drawing. The jar may squash and tilt; the lemonade, the ice, the lemon slice and the straw change. Every drop falls back into the jar.',
  act=('ACTION (the jar hops and the lemonade splashes up and falls back; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the jar squashes down wider, the lemonade surface tilting, the straw bending. '
       'DRAWING 3: the jar stretches up, the lemonade surging up the inside to the rim, the ice cubes lifting. '
       'DRAWING 4: a crown of lemonade splashing up above the rim, the two ice cubes popping up out of it, the lemon slice tipping off the rim. '
       'DRAWING 5: the peak: a tall splash crown of lemonade high above the jar with round drops, the two ice cubes at their highest, the lemon slice spinning in the air above the rim, the straw bent over. '
       'DRAWING 6: everything falling back, the splash half down, the ice cubes dropping into the jar. '
       'DRAWING 7: landed: the jar squashed slightly wider than at rest, the lemonade surface sloshing high on one side, the lemon slice back on the rim, the straw springing upright. ' + END)),
 dict(code='w', file='w.png', slug='golfer-tip', size=300,
  room='Leave free space above each one: the cap lifts off the head in some drawings.',
  obj=('THE OBJECT (the same as in the reference image): a round flag-red badge with the head of a cheeky monkey golfer in the middle: a '
       'red tartan flat cap with a red pompom, one eye winking, a sly grin, an argyle sweater collar at the bottom.'),
  fixed='FIXED PARTS: the red round badge ring and the sweater collar stay at exactly the same place in every drawing. Only the monkey\'s head, face and cap change; the shoulders do not move.',
  act=('ACTION (the golfer tips his cap to the player with a big grin; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the head ducks down a little, the eyes squeezed shut, the cap pulled low. '
       'DRAWING 3: the head comes up, both eyes opening, the cap starting to lift off the head. '
       'DRAWING 4: the cap lifted clear above the head, the pompom bouncing, the mouth opening into a smile. '
       'DRAWING 5: the peak: the cap held high above the head and tilted, the monkey grinning wide with his teeth showing and both eyes open and bright, the head tilted toward the viewer. '
       'DRAWING 6: the cap coming back down onto the head, the grin softening, one eye starting to close. '
       'DRAWING 7: the cap back on, tilted a little too far, a big wink. ' + END)),
 dict(code='s', file='s.png', slug='hole-in-one', size=280,
  room='Leave a lot of free space above each one: a golf ball drops in from above and the flag jumps up in some drawings.',
  obj=('THE OBJECT (the same as in the reference image): a golf cup on a round patch of green turf with a gold flagpole standing in it, a '
       'gold triangular flag, and short cream burst lines around the flag.'),
  fixed='FIXED PARTS: the green turf patch and the dark hole stay at exactly the same place in every drawing. The pole, the flag and the burst lines change; a small white golf ball appears in drawings 2 to 4 only.',
  act=('ACTION (hole in one: a ball drops into the cup and the flag jumps with joy; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: a small white golf ball high above the flag, falling; the flag drooping, the burst lines gone. '
       'DRAWING 3: the ball halfway down beside the pole; the flag starting to lift. '
       'DRAWING 4: the ball dropping into the hole, half hidden in it; the pole pushed up a little out of the cup. '
       'DRAWING 5: the peak: the ball gone into the hole, the pole and flag jumped high up out of the cup, the flag stretched straight out and waving, big cream burst lines all round it. '
       'DRAWING 6: the pole dropping back into the cup, the flag rippling in an S curve. '
       'DRAWING 7: landed: the pole back in the cup, leaning slightly, the flag flapping the other way, small burst lines. ' + END)),
 dict(code='p', file='p_white_v2.png', slug='ball-bounce', size=280,
  room='Leave free space above each one: the ball bounces up in some drawings.',
  obj=('THE OBJECT (the same as in the reference image): a white dimpled golf ball seen from the front.'),
  fixed='FIXED PARTS: the bottom of the ball rests on the same line in every drawing. The front face of the ball keeps its smooth plain centre facing the viewer in every drawing (the game writes a number there).',
  act=('ACTION (the ball squashes and bounces; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the ball squashed flat and wide on the ground line, like a pressed rubber ball. '
       'DRAWING 3: the ball springing up, stretched tall into an egg shape, its bottom just leaving the line. '
       'DRAWING 4: the ball high above the line, round again, turned a little so the dimples sit differently. '
       'DRAWING 5: the peak: the ball at its highest, perfectly round, a little larger as if closer to the viewer. '
       'DRAWING 6: the ball falling, stretched tall again. '
       'DRAWING 7: landed: squashed wide on the line again, less than in drawing 2. ' + END)),
]


def main():
    lines = ['摳爹：Putt Monkey（迷你高爾夫）獎圖逐格關鍵格，共 %d 項（七個獎圖各 2 張）。' % (len(SYMS) * 2), '',
             f'資料夾：{HERE}',
             '每一項的提示詞在同名 .txt，整份貼上，不要改寫。',
             '交原始輸出：不要去背、不要裁切、不要縮放、不要拆層；檔名照下面，放回同一個資料夾。', '',
             '新圖；參考圖 1 照 txt 附上；同一個獎圖的第二張（5to8）再附同一組第一張（1to4）的結果當參考圖 2（a 配 a、b 配 b）；各出 2 張。']
    n = 0
    for s in SYMS:
        im = Image.open(os.path.join(SRC, s['file'])).convert('RGBA')
        bg = Image.new('RGBA', im.size, (255, 0, 255, 255))
        bg.alpha_composite(im)
        ref = f"ref-{s['code']}.png"
        bg.convert('RGB').save(os.path.join(HERE, ref))
        for part, label in (('1to4', 'drawings 1 to 4'), ('5to8', 'drawings 5 to 8')):
            name = f"{s['code']}-{s['slug']}-{part}"
            text = (HEAD.format(ref=ref) + STYLE + '\n\n' + LAYOUT.format(size=s['size'], room=s['room']) + '\n\n'
                    + s['obj'] + '\n\n' + s['fixed'] + '\n\n' + s['act'] + f'This image shows {label}.\n')
            with open(os.path.join(HERE, name + '.txt'), 'w', encoding='utf-8') as f:
                f.write(text)
            n += 1
            lines.append(f'{n}. {name}：參考 {ref} → 存 {name}-a.png、{name}-b.png')
    with open(os.path.join(HERE, 'MESSAGE_to_codex.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
