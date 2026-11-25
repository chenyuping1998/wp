# -*- coding: utf-8 -*-
"""Pickle Panic 2026-11-19: hand-drawn frame acts for H1-H4, Wild, Scatter and the jar (house-rules C1b).
Stone: 「三款生圖單一次寫好」. Method: wp/.claude/skills/game-reskin/references/frame-animation.md 「圖騰也可以用」.
Sheets: four drawings each (1-4 and 5-8); drawings 1 and 8 are the rest state (for scale; the game keeps its own art).
References are the game's current symbols (static/assets/pickle/<sym>.png, 512 px) on magenta.

    /Applications/anaconda3/bin/python3 build_order.py
"""
import os
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'static/assets/pickle')

STYLE = ('Original rough American underground sci-fi diner comic, matching the reference image exactly: thick uneven BRUSH ink outlines (outer '
         'line about twice the inner lines), broad purposeful flat black shadow wedges, sparse dry-brush nicks at a few edges, a few ink '
         'stipple dots. Flat opaque two-tone planes in exactly the colours of the reference image (pickle green, mustard yellow, tomato red, '
         'bun tan, cream paper, ink black); absolutely no gradients, 3D render, bloom, glow, soft airbrush, lens flare or uniform grain or '
         'halftone. No text, letters, numbers, logos or watermark anywhere. No people.')
HEAD = ('Canvas 1792x1024 px (keep the generator\'s native size if it differs; do not stretch or crop).\n'
        'Reference image 1: {ref} (the approved symbol: the REST state).\n'
        '(For the second sheet of the same symbol, also attach the first accepted sheet of this order, so shapes, colours, line weight '
        'and scale stay identical.)\n\n')
LAYOUT = ('LAYOUT: one wide image, canvas 1792x1024 px, showing the SAME object FOUR times side by side as four consecutive drawings of one '
          'hand-drawn animation, read left to right. Imagine the canvas divided into four equal vertical columns: one object per column, '
          'centred in its column, about {size} px wide at rest, all four at exactly the same scale, never touching each other, with at least '
          '30 px of empty background between neighbours and at every canvas edge. {room} The FIXED PARTS named below sit at exactly the same '
          'place and height in every column. It is the same object in every drawing: identical shapes, colours, line weight and black shadow '
          'shapes as in the reference image; only the parts named under ACTION change, by a clear but even step from one drawing to the next, '
          'like neighbouring key frames of film. No frame numbers, no labels, no arrows, no motion lines, no speed lines, no impact stars, no '
          'sweat drops, no added effects (the game adds them). BACKGROUND: one perfectly uniform flat magenta #FF00FF everywhere, no floor, no '
          'cast shadow.')
START = 'DRAWING 1: exactly the rest state of the reference image. '
END = 'DRAWING 8: exactly the rest state of the reference image again. '

SYMS = [
 dict(code='h1', slug='burger-pop', size=340, room='Leave free space above each one: the top layers jump in some drawings.',
  obj=('THE OBJECT (the same as in the reference image): a pickle burger: a tan bottom bun, a slice of tomato, a slice of yellow cheese with '
       'drooping corners, and three whole green pickles standing on top in a fan instead of a top bun.'),
  fixed='FIXED PARTS: the bottom bun stays in exactly the same place in every drawing. Only the tomato, the cheese and the three pickles change. Nothing falls off or leaves the burger.',
  act=('ACTION (the burger bounces: its layers jump apart and stack back down; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the whole stack squashes down onto the bun, wider and lower, the three pickles leaning closer together. '
       'DRAWING 3: the layers spring up: the cheese and tomato lift off the bun with small gaps between the layers, the pickles starting to spread. '
       'DRAWING 4: the layers hang apart like an exploded view, the tomato above the bun, the cheese above the tomato with its corners flapping up, the three pickles above it and fanned wide. '
       'DRAWING 5: the peak: every layer at its highest and furthest apart, the three pickles spread like fingers, the middle one highest. '
       'DRAWING 6: the layers falling back, the gaps half closed, the cheese corners trailing upward. '
       'DRAWING 7: landed: the stack squashed slightly wider than at rest, the cheese corners flopped down, the pickles wobbling outward. ' + END)),
 dict(code='h2', slug='hotdog-squeeze', size=380, room='',
  obj=('THE OBJECT (the same as in the reference image): a hot dog whose sausage is a long green pickle, lying in a tan bun, with one wavy line '
       'of yellow mustard along the top.'),
  fixed='FIXED PARTS: the lower half of the bun stays in exactly the same place in every drawing. Only the pickle, the mustard line and the upper lip of the bun change. The pickle never leaves the bun completely.',
  act=('ACTION (the bun is squeezed and the pickle shoots forward and slides back; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the bun pinches in the middle, the pickle pulled back a little to the left, the mustard wave pressed flatter. '
       'DRAWING 3: the pickle starts to slide out to the right, a quarter of its length past the end of the bun. '
       'DRAWING 4: the pickle a third of the way out, bending upward at its free end; the mustard line stretched into longer, flatter waves. '
       'DRAWING 5: the peak: the pickle half out of the bun to the right, its end curved up, the mustard line whipped into three tall loops above the bun. '
       'DRAWING 6: the pickle sliding back, a quarter out, the mustard loops falling. '
       'DRAWING 7: the pickle overshoots a little to the LEFT of its rest position, the mustard wave bunched up, the bun springing open slightly wider. ' + END)),
 dict(code='h3', slug='rings-toss', size=340, room='Leave free space above each one: the rings fly up in some drawings.',
  obj=('THE OBJECT (the same as in the reference image): three battered deep-fried pickle rings (golden crust, a green pickle slice inside, a '
       'hole in the middle) piled in a red-and-white checkered paper basket.'),
  fixed='FIXED PARTS: the checkered paper basket stays in exactly the same place in every drawing; only its top paper corners may flick. Only the three rings change. No crumbs, no ring leaves the picture.',
  act=('ACTION (the three rings are tossed up out of the basket, turn in the air and drop back; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the three rings press down into the basket, squashed flatter. '
       'DRAWING 3: the top ring pops up clear of the pile; the other two start to lift. '
       'DRAWING 4: all three rings in the air above the basket at different heights, the top one tilted so its hole looks like a narrow oval. '
       'DRAWING 5: the peak: the three rings at their highest, one seen face-on as a full circle, one edge-on as a thick bar, one at an angle. '
       'DRAWING 6: the rings falling, the lowest one already touching the basket, the paper corners flicking up. '
       'DRAWING 7: all three landed in a slightly different, flatter pile, jiggling, the paper corners settling. ' + END)),
 dict(code='h4', slug='spears-fan', size=360, room='Leave free space above each one: the spears stand up in some drawings.',
  obj=('THE OBJECT (the same as in the reference image): three pickle spears (pickles cut lengthwise, pale seeds showing) lying side by side '
       'in a red-and-white checkered paper tray.'),
  fixed='FIXED PARTS: the checkered paper tray stays in exactly the same place in every drawing. Only the three pickle spears change. The lower ends of the spears stay inside the tray.',
  act=('ACTION (the three spears stand up out of the tray like a fan and lie back down; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the three spears press down flatter into the tray. '
       'DRAWING 3: the nearest spear lifts its upper end off the tray, about 20 degrees. '
       'DRAWING 4: all three spears rising, the nearest at about 45 degrees, the other two following at smaller angles. '
       'DRAWING 5: the peak: the three spears standing almost upright and spread like an open fan, their cut faces with the seeds toward the viewer. '
       'DRAWING 6: the spears falling back, about 40 degrees. '
       'DRAWING 7: the spears landed, bouncing: lying slightly crossed over each other, one end still lifted a little. ' + END)),
 dict(code='w', slug='wild-chomp', size=380, room='',
  obj=('THE OBJECT (the same as in the reference image): the WILD badge: a round green pickle character with warty skin, big round black-rimmed '
       'glasses, two buck teeth and a small yellow paper hat, on a round cream badge with a red zigzag rim.'),
  fixed=('FIXED PARTS: the cream badge and its red zigzag rim are IDENTICAL in every drawing, as if traced from the reference image. Only the '
         'pickle character changes: its eyes behind the glasses, brows, mouth, teeth, cheeks and the paper hat. It stays inside the badge.'),
  act=('ACTION (the pickle takes one big panicked gulp and a chomp; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the eyes squeeze shut behind the glasses, the mouth clamped into a wavy line, the hat pressed down. '
       'DRAWING 3: the eyes pop open wide with small pupils, the mouth starting to open. '
       'DRAWING 4: the mouth wide open in a tall oval showing the two buck teeth and a dark inside, the glasses slipping down a little, the hat lifting off its head. '
       'DRAWING 5: the peak: the mouth at its widest, the eyes huge behind the glasses, the paper hat a clear gap above the head and tilted. '
       'DRAWING 6: the chomp: the mouth snapped shut into a wide toothy grin with the buck teeth over the lower lip, cheeks bulging, eyes squinting, the hat falling back. '
       'DRAWING 7: the grin relaxing, the eyes opening, the glasses pushed back up, the hat landing slightly crooked. ' + END)),
 dict(code='s', slug='bell-ding', size=340, room='Leave free space to the right of each one: the flag streams out in some drawings.',
  obj=('THE OBJECT (the same as in the reference image): a brass diner service bell with a push button on top, a small red pennant flag on a thin '
       'pole beside it, and a cream paper order ticket hanging from under its rim.'),
  fixed='FIXED PARTS: the base ring of the bell stays in exactly the same place in every drawing. Only the push button, the brass dome, the flag and the paper ticket change. Nothing is written on the ticket.',
  act=('ACTION (the bell is rung once: the button goes down, the dome shudders, the flag whips and the ticket flaps; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the push button rises a little higher than at rest. '
       'DRAWING 3: the button pressed fully down into the dome; the dome squashed a little lower and wider. '
       'DRAWING 4: the dome rebounds taller and narrower than at rest, the button popping up; the flag whipped out to the right; the ticket swinging to the left. '
       'DRAWING 5: the peak: the dome squashed wide again, the flag streaming straight out with a wave along it, the ticket lifted with its lower corner curled up. '
       'DRAWING 6: the dome only slightly taller than at rest, the flag falling in a curve, the ticket swinging back to the right. '
       'DRAWING 7: the dome at rest size, the button a little low, the flag drooping past its rest position, the ticket almost still. ' + END)),
 dict(code='p', slug='jar-pop', size=320, room='Leave free space above each one: the lid lifts in some drawings.',
  obj=('THE OBJECT (the same as in the reference image): a glass pickle jar with a red screw lid, two green pickles in pale brine inside, and one '
       'big blank cream label across its front.'),
  fixed=('FIXED PARTS: the glass jar and its blank cream label are IDENTICAL in every drawing, as if traced from the reference image; the label '
         'stays completely blank and in exactly the same place (the game prints a number there). Only the red lid, the two pickles and the '
         'brine line change. Nothing spills out.'),
  act=('ACTION (pressure pops the lid up, the pickles bob to the top and sink back; about 1 second, eight key drawings, ending exactly as it began). ' + START +
       'DRAWING 2: anticipation: the lid pressed down tighter, the two pickles sunk a little lower. '
       'DRAWING 3: the lid lifts straight up with a thin gap above the rim; the pickles start to rise; three round bubbles in the brine. '
       'DRAWING 4: the lid higher and tilted about 15 degrees; the two pickles risen to the upper half of the jar, leaning apart; more bubbles. '
       'DRAWING 5: the peak: the lid at its highest and tilted about 30 degrees; the tops of both pickles poking up above the rim of the jar. '
       'DRAWING 6: the lid dropping, still tilted; the pickles sinking to the middle; the brine line tilted as it sloshes. '
       'DRAWING 7: the lid back on, pressed slightly crooked; the pickles a little lower than at rest and leaning the other way; one bubble left. ' + END)),
]
items = []
for S in SYMS:
    ref = f"ref-{S['code']}.png"
    im = Image.open(os.path.join(SRC, S['code'] + '.png')).convert('RGBA').resize((1024, 1024), Image.LANCZOS)
    bg = Image.new('RGBA', im.size, (255, 0, 255, 255)); bg.alpha_composite(im); bg.convert('RGB').save(os.path.join(HERE, ref))
    for half, which in (('1to4', 'drawings 1 to 4'), ('5to8', 'drawings 5 to 8')):
        name = f"{S['code']}-{S['slug']}-{half}"
        style = STYLE if S['code'] == 'w' else STYLE + ' The food has no face, eyes or mouth.'
        body = (HEAD.format(ref=ref) + style + '\n\n' + LAYOUT.format(size=S['size'], room=S['room']) + '\n\n' + S['obj'] + '\n\n' + S['fixed']
                + '\n\n' + S['act'] + 'This image shows ' + which + '.')
        open(os.path.join(HERE, name + '.txt'), 'w', encoding='utf-8').write(body.strip() + '\n')
        items.append((name, ref))
msg = ['摳爹：Pickle Panic 圖騰逐格關鍵格，共 14 項（七個圖騰各 2 張）。', '',
       '資料夾：' + HERE + '/',
       '每一項的提示詞在同名 .txt，整份貼上，不要改寫。',
       '交原始輸出：不要去背、不要裁切、不要縮放、不要拆層；檔名照下面，放回同一個資料夾。', '',
       '新圖；參考圖 1 照 txt 附上；同一個圖騰的第二張（5to8）再附同一組第一張（1to4）的結果當參考圖 2（a 配 a、b 配 b）；各出 2 張。']
for i, (name, ref) in enumerate(items, 1):
    msg.append(f'{i}. {name}：參考 {ref} → 存 {name}-a.png、{name}-b.png')
open(os.path.join(HERE, 'MESSAGE_to_codex.txt'), 'w', encoding='utf-8').write('\n'.join(msg) + '\n')
print(len(items), 'items')
