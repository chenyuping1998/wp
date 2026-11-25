# -*- coding: utf-8 -*-
"""Static Shift 2026-11-19: hand-drawn frame acts for the premium and feature symbols.
Stone picked Static Shift as the first game to follow Bounty Blade (front v12: oni mask + bounty poster).
Method: wp/.claude/skills/game-reskin/references/frame-animation.md, section 「圖騰也可以用」.
Here the card frame is the registration anchor (every drawing is a whole framed card, like the picked art), so
the sheets carry only the six NEW drawings (2-4 and 5-7), three per sheet; drawings 1 and 8 are the picked card.

    /Applications/anaconda3/bin/python3 build_order.py
"""
import os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), '審核修正_20261113')
a1 = open(os.path.join(SRC, 'prompts/A1_H1.txt'), encoding='utf-8').read().split('\n\n')
STYLE, QUALITY = a1[0], a1[1].replace("matching INPUT 'approved cast' line language", "matching the line language of the reference card")
FORBIDDEN = [p for p in a1 if p.startswith('FORBIDDEN')][0]

HEAD = ('Canvas 1792x1024 px (keep the generator\'s native size if it differs; do not stretch or crop).\n'
        'Reference image 1: {ref} (the approved card: this is the REST state, drawings 1 and 8 of the animation).\n'
        '{ref2}\n')

LAYOUT = ('LAYOUT: one wide image, canvas 1792x1024 px, showing the SAME square card THREE times side by side as three consecutive '
          'drawings of one hand-drawn animation, read left to right. Imagine the canvas divided into three equal vertical columns: one '
          'card per column, centred in its column, each card a square about 540 px wide with square corners, the three cards the same '
          'size, on the same horizontal line, with clear gaps between them and nothing cut off by the canvas edge. Each card is the card '
          'of the reference image: keep its frame band, its two black ink lines and its flat picture-field colour EXACTLY, identical in '
          'all three cards; the picture-field ground stays ONE perfectly uniform flat colour. Only what is INSIDE the picture field '
          'changes, and only the parts named under ACTION, by a clear but even step from one drawing to the next, like neighbouring key '
          'frames of film. Everything not named there stays exactly where it is in the reference card, as if traced. Around the cards the '
          'canvas is one perfectly uniform flat magenta #ff00ff. No frame numbers, no labels, no arrows, no motion lines, no speed lines, '
          'no sound-effect lettering, no sweat drops, no stars, no glow, no added effects of any kind (the game adds them).')
LAYOUT_S = LAYOUT.replace('the SAME square card THREE times', 'the SAME object THREE times') \
    .replace('one card per column, centred in its column, each card a square about 540 px wide with square corners, the three cards the same '
             'size, on the same horizontal line, with clear gaps between them and nothing cut off by the canvas edge. Each card is the card '
             'of the reference image: keep its frame band, its two black ink lines and its flat picture-field colour EXACTLY, identical in '
             'all three cards; the picture-field ground stays ONE perfectly uniform flat colour. Only what is INSIDE the picture field '
             'changes, and only the parts named under ACTION,',
             'one object per column, centred in its column, about 500 px wide, the three the same size and on the same horizontal line, '
             'never touching each other, nothing cut off by the canvas edge. No card, no frame, no plate behind it. Only the parts named '
             'under ACTION change,') \
    .replace('in the reference card', 'in the reference image').replace('Around the cards the canvas is', 'The background is')

BUST = ('PORTRAIT: the same half-length portrait as the reference card: same person, same face, same age, same clothes, same colours, same '
        'line weight, same bust cut at the bottom frame line, same scale. The shoulders and chest stay where they are; the head moves on '
        'the neck. Hair, hat, glasses and headphones stay inside the picture field. Two matching eyes, clean teeth, no distortion.')

def acts(intro, steps, last):
    out = 'ACTION (' + intro + '; about 1 second, eight key drawings in total; drawings 1 and 8 are exactly the reference card and are NOT drawn here). '
    for i, s in enumerate(steps, 2):
        out += f'DRAWING {i}: {s} '
    return out + last

SYMS = [
 dict(code='h1', slug='engineer-laugh', ref='ref-H1.png', kind='card', extra=BUST,
  who=('H1 THE ENGINEER: an adult man about 60, bald sun-tanned head, heavy grey brows, big grey walrus moustache, grey stubble, lavender '
       'studio headphones over both ears, worn indigo denim jacket over a black tee, one thin steel chain, rust-red ground. In the reference he '
       'is turned to our left, chin slightly up, with a gruff half-smile and one eyebrow raised.'),
  action=acts('he nods to the beat and breaks into one gruff laugh',
   ['anticipation: his chin dips, both brows come down, eyes narrowed, the moustache pressed flat over a closed mouth.',
    'his head starts to tip back, both eyebrows going up, the corners of the moustache lifting.',
    'head tipped back, the mouth opening under the moustache showing the lower teeth, eyes creasing shut.',
    'the peak of the laugh: head furthest back, mouth wide open under the lifted moustache, eyes squeezed shut into creases, the headphone band shifted a little on his crown.',
    'the laugh easing: mouth half closed, one eye opening, the head coming forward.',
    'almost back: mouth closed in a broad grin wider than the rest half-smile, both eyes open, one eyebrow starting to rise.'], '')),
 dict(code='h2', slug='selector-glance', ref='ref-H2.png', kind='card', extra=BUST,
  who=('H2 THE SELECTOR: an adult woman about 45, sharp jet-black bob with a blunt fringe, small mole on her left cheek, red lipstick, red '
       'cat-eye sunglasses pushed slightly down her nose, small gold hoop earrings, black leather jacket with red lining at the lapels, a thin '
       'gold chain, signal-green ground. In the reference she is turned to our right with a cool smirk, one eye looking over the sunglasses.'),
  action=acts('she drops her chin, looks over her sunglasses with both eyes and flicks her head back up',
   ['anticipation: her chin lifts a little, the sunglasses sitting high so both eyes are hidden behind the red lenses, lips closed.',
    'her chin starts to drop, the sunglasses sliding down her nose, the tops of both eyes appearing above the frames.',
    'chin down, the sunglasses low on her nose, both eyes fully visible above them looking straight at the viewer, one eyebrow arched.',
    'the peak: the same low-chin look held, the smirk widened into an open smile showing teeth, the bob swung forward along her jaw, the hoop earrings swung forward.',
    'she flicks her head back up: chin rising, the bob and earrings swinging back, the sunglasses riding back up to the bridge of her nose.',
    'head slightly higher than at rest, hair settling, the sunglasses almost back at their rest position, lips closing into the smirk.'], '')),
 dict(code='h3', slug='caller-shout', ref='ref-H3.png', kind='card', extra=BUST,
  who=('H3 THE CALLER: an adult man about 30, tall magenta mohawk in five stiff spikes, shaved sides, lean face, wide toothy grin with one '
       'chipped front tooth, silver hoops in one ear, an eyebrow ring, black leather jacket with silver studs, holding a telephone handset with '
       'a coiled cord to his ear, grey-blue ground. In the reference he is turned to our left, leaning in, grinning.'),
  action=acts('he shouts into the phone and grins again',
   ['anticipation: he pulls his head back from the handset, mouth shut tight, brows down, taking a breath, shoulders the same.',
    'he starts to lean in to the handset, the mouth opening, the mohawk tipping forward.',
    'leaning far in, mouth wide open in a shout, both rows of teeth showing, eyes narrowed, the coiled cord bouncing into a wider loop.',
    'the peak of the shout: mouth at its widest, head furthest forward, the five mohawk spikes bent forward at their tips, the cord swung outward, the earrings swung.',
    'the shout ending: mouth half closed, head coming back, the mohawk springing upright, the cord swinging back.',
    'almost back: the grin returning, slightly wider than at rest, the cord settling.'], '')),
 dict(code='h4', slug='matriarch-hmph', ref='ref-H4.png', kind='card', extra=BUST,
  who=('H4 THE MATRIARCH: an adult woman about 70, deep wrinkles, sharp cheekbones, thin pursed lips, white curly hair under a chunky rust-red '
       'knit beanie, pale cat-eye glasses with a beaded chain, big gold hoop earrings, a thick plum knitted scarf over an olive cardigan, teal '
       'ground. In the reference she is turned to our right, peering over her glasses with a sceptical half-smile.'),
  action=acts('she gives one sharp sceptical look over her glasses and a short nod',
   ['anticipation: her head pulls back a little, chin tucked, lips pressed into a thin line, both brows lowered.',
    'her head tilts toward the viewer, one eyebrow starting to climb, the beaded glasses chain beginning to swing.',
    'one eyebrow high, the other low, eyes wide over the top of the glasses, lips pushed out and pursed to one side.',
    'the peak: the sharp nod downward, chin at its lowest, both eyes looking over the glasses straight at the viewer, the beaded chain and the hoop earrings swung forward, a curl of white hair bounced out from under the beanie.',
    'the head coming back up, the chain and earrings swinging back, the mouth relaxing.',
    'almost back: the sceptical half-smile returning, a little broader than at rest, the chain settling.'], '')),
 dict(code='w', slug='relay-beacon', ref='ref-W.png', kind='card', extra='',
  who=('W THE RELAY, the WILD symbol: a chunky A-frame broadcast relay tower in rust-red and paper-cream bands with a round red beacon lamp at '
       'the top and two small dish antennas on its sides; behind it paper-cream sunburst rays over a signal-yellow ground and three concentric '
       'signal-green arcs on each side of the top. The bottom 20% of the field stays as simple as in the reference (the game lays its WILD '
       'ribbon there): draw no letters. The tower, the sunburst rays and the ground are IDENTICAL in every drawing, as if traced.'),
  action=acts('the relay transmits one burst: the dishes swing round, the beacon lights and the signal arcs travel outward',
   ['the two dish antennas turn a little toward the viewer; the three signal arcs on each side shrink closer to the beacon; the beacon lamp unchanged.',
    'the dishes face the viewer straight on (two round faces); the beacon lamp becomes paper-cream with a red rim (lit, flat colour, no glow); only the innermost arc on each side is drawn, thicker.',
    'the dishes turn on past the viewer toward the outside; the beacon lit; two arcs on each side, pushed further out than at rest.',
    'the peak: the dishes point fully outward, left dish to the left and right dish to the right; the beacon lit; all three arcs on each side at their widest and thickest, the outer arc reaching the frame.',
    'the dishes swinging back toward their rest angle; the beacon red again; the arcs thinner, the outer one broken into three dashes.',
    'almost back: the dishes nearly at rest; the arcs at their rest size, the outer one still dashed.'], '')),
 dict(code='s', slug='deck-play', ref='ref-S.png', kind='object', extra='',
  who=('S THE TAPE DECK, the SCATTER symbol, the object only (the game puts it on its star plate with its ribbon): a front view of a chunky '
       'vintage reel-to-reel tape recorder, dark indigo-black case, paper-cream front panel, two big signal-green tape reels seen straight on '
       '(exact circles, exactly three round holes each, black hub, brown tape), a row of four piano-key transport buttons, two round amber '
       'meter windows with black needles, two knobs. The case and the front panel are IDENTICAL in every drawing, as if traced. The reels stay '
       'exact circles in the same place; only the positions of their three holes turn.'),
  action=acts('a key is pressed, the reels turn and the meters kick',
   ['the first transport key is pressed down (lower than the other three); the reels and needles unchanged.',
    'the key stays down; both reels have turned 30 degrees clockwise (their three holes moved round); both meter needles swing a third of the way to the right.',
    'both reels have turned 60 degrees from rest; a short loop of brown tape sags between the two reels; both needles point straight up.',
    'the peak: both reels 90 degrees from rest; the tape pulled straight and tight between the reels; both needles hard over to the right; the two knobs turned a quarter turn.',
    'both reels 120 degrees from rest (the holes again in the same pattern as at rest); the needles falling back to the middle; the key rising halfway.',
    'the key back up level with the others; the reels as at rest; the needles a little right of their rest position.'], '')),
 dict(code='p', slug='pack-signal', ref='ref-P.png', kind='card', extra='',
  who=('P THE SIGNAL PACK, the value-carrying collector symbol: a chunky portable transmitter case in signal green with yellow-and-black hazard '
       'bands, two heavy steel latches, a carry handle, a short stubby antenna on the top right, a coiled black cable on the left, and ONE big '
       'plain paper-cream plate on its front, violet ground. The cream plate stays completely blank, flat and in exactly the same place in '
       'every drawing (the game prints a number there). The body of the case and its hazard bands are IDENTICAL in every drawing, as if traced.'),
  action=acts('the pack jolts as it sends a signal: the latches snap, the antenna whips and the cable springs',
   ['anticipation: the two latches lift open a little; the antenna leans slightly inward; the coiled cable pulled tighter against the case.',
    'both latches stand fully open at right angles; the antenna bends outward to the right; the carry handle lifts off the case.',
    'the antenna whipped far to the right in a curve; the coiled cable springs outward to the left in wider loops; the handle at its highest.',
    'the peak: the antenna whipped back the other way, curved to the left over the case; the cable at its widest; both latches snapping shut halfway.',
    'the latches shut; the antenna swinging back to the right with a smaller curve; the cable recoiling; the handle dropping.',
    'almost back: the antenna nearly straight with a slight lean, the cable loops a little wider than at rest, the handle down.'], '')),
]

for n in ('H1', 'H2', 'H3', 'H4', 'W', 'S', 'P'):
    shutil.copy(os.path.join(SRC, '選定', n + '.png'), os.path.join(HERE, f'ref-{n}.png'))

items = []
for S in SYMS:
    for half, which, r2 in (('2to4', 'drawings 2, 3 and 4', ''), ('5to7', 'drawings 5, 6 and 7', 'yes')):
        name = f"{S['code']}-{S['slug']}-{half}"
        ref2 = ('Reference image 2: the accepted first sheet of this symbol (drawings 2 to 4), so faces, shapes, colours, line weight and '
                'scale stay identical.\n' if r2 else '')
        body = (HEAD.format(ref=S['ref'], ref2=ref2) + STYLE + '\n\n' + QUALITY + '\n\n' + (LAYOUT if S['kind'] == 'card' else LAYOUT_S)
                + '\n\n' + (S['extra'] + '\n\n' if S['extra'] else '') + S['who'] + '\n\n' + S['action'] + 'This image shows ' + which + '.\n\n' + FORBIDDEN)
        open(os.path.join(HERE, name + '.txt'), 'w', encoding='utf-8').write(body.strip() + '\n')
        items.append((name, S['ref'], r2))

msg = ['摳爹：Static Shift 圖騰逐格關鍵格，共 14 項（七個圖騰各 2 張）。', '',
       '資料夾：' + HERE + '/',
       '每一項的提示詞在同名 .txt，整份貼上，不要改寫。',
       '交原始輸出：不要去背、不要裁切、不要縮放、不要拆層；檔名照下面，放回同一個資料夾。', '',
       '新圖；參考圖 1 照 txt 附上（就是定稿的那張卡）；每個圖騰的第二張（5to7）再附同一組第一張（2to4）的結果當參考圖 2（a 配 a、b 配 b）；各出 2 張。']
for i, (name, ref, r2) in enumerate(items, 1):
    msg.append(f'{i}. {name}：參考 {ref}' + ('＋第一張結果' if r2 else '') + f' → 存 {name}-a.png、{name}-b.png')
open(os.path.join(HERE, 'MESSAGE_to_codex.txt'), 'w', encoding='utf-8').write('\n'.join(msg) + '\n')
print('\n'.join(msg))
