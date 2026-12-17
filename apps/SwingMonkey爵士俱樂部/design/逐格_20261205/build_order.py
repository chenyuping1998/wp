# -*- coding: utf-8 -*-
"""Swing Monkey 2026-12-05: hand-drawn frame acts for the symbols, the band corner of the background and the
character's two big reactions (user: 「爵士那一款的背景跟獎圖也使用逐格做動態加強，人物也是」).

Method: wp/.claude/skills/frame-animation (SKILL.md, references/frame-animation.md):
  - symbols: 「圖騰也可以用」, Pickle layout as in Putt Monkey's design/圖騰逐格_20261205 (four free-standing drawings a
    sheet, 1-4 and 5-8; drawings 1 and 8 are the rest state, the game keeps its own art for them);
  - band corner (the double bass, its stool and the drum kit at the left of the backdrop): the same eight-drawing act, plus
    one image edit of the backdrop with those instruments removed (the clean plate the moving drawings sit on);
  - character: Tunnel Teller's castDrawn (the skeleton keeps running, its two big reactions are shown as drawings);
    twelve drawings a reaction on three sheets, drawings 1 and 12 are the skeleton's rest pose (ref-cast-rest.png,
    rendered from the rig by cast/tools/).

Writes, next to this file: the reference images, one prompt .txt per sheet and MESSAGE_to_codex.txt.

    python design/逐格_20261205/build_order.py
"""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '../..'))
SYM = os.path.join(APP, 'static/assets/sprites/sushiSymbols')
BG = os.path.join(APP, 'static/assets/sprites/sushiBackground/bg_base.png')
CAST_REST = 'D:/stake-tmp/swing-cast/rest/out/rest.webp'     # cast/tools: idle at 0, base-game cast (sushiMaster)
BAND_BOX = (0, 100, 450, 760)                                 # the bass, its stool and the drum kit in the 1920x1080 backdrop

NO_TEXT = 'No text, letters, numbers, logos or watermark anywhere.'
SYM_STYLE = ('Original 1930s rubber-hose cartoon prop drawing, matching the reference image exactly: round confident black ink contour of even '
             'weight (outer line heavier than the few inner lines), flat opaque colour planes with at most one step of shade, the colours of '
             'the reference only (record red / wine red, film cream, spotlight gold, ink black). No gradients, 3D render, bloom, glow, '
             'airbrush, halftone or photo texture. The instrument has NO face, eyes or mouth. ' + NO_TEXT + ' No people.')
BAND_STYLE = ('Painted backdrop of a 1920s speakeasy jazz club, matching reference image 1 exactly: the same warm sepia and wine-red '
              'palette, the same soft painted shading, the same worn brass and polished wood, the same light from the upper right. '
              'The instruments are animated in a playful 1930s cartoon way (rubber bending, bouncing on the beat) but stay painted in '
              'the backdrop\'s own style, never flat cel colours, never outlined like a sticker. ' + NO_TEXT + ' No people, no musicians, '
              'no hands.')
CAST_STYLE = ('Original 1930s rubber-hose cartoon character, matching reference image 1 exactly: the same monkey with the same head, '
              'muzzle, ears, straw boater hat with a red band, red-and-cream striped waistcoat, red bow tie, cream belly, long rubber-hose '
              'arms with no elbows, white four-finger gloves, long curled tail, same proportions, same colours, same clean even black '
              'ink line and flat colour with one step of shade. No gradients, 3D render, glow or photo texture. ' + NO_TEXT + ' No other '
              'characters, no instruments, no props except his own hat.')

HEAD = ('Canvas 1792x1024 px (keep the generator\'s native size if it differs; do not stretch or crop).\n'
        'Reference image 1: {ref}{ref_note}.\n'
        '(For the second and later sheets of the same order, also attach the first accepted sheet of this order, so shapes, colours, '
        'line weight and scale stay identical.)\n\n')
LAYOUT = ('LAYOUT: one wide image, canvas 1792x1024 px, showing the SAME {thing} FOUR times side by side as four consecutive drawings of one '
          'hand-drawn animation, read left to right. Imagine the canvas divided into four equal vertical columns: one {thing} per column, '
          'centred in its column, about {size} px wide at rest, all four at exactly the same scale, never touching each other, with at least '
          '30 px of empty background between neighbours and at every canvas edge. {room} {anchor} It is the same {thing} in every drawing: '
          'identical shapes, colours, line weight and shading as in the reference image; only what the ACTION names changes. The action is '
          'BIG and bold, cartoon squash and stretch you can read at thumbnail size, with a clear step from one drawing to the next, like '
          'neighbouring key frames of film. No frame numbers, labels, arrows, motion lines, speed lines, impact stars, sparkles or added '
          'effects (the game adds them). BACKGROUND: one perfectly uniform flat magenta #FF00FF everywhere, no floor, no cast shadow.')
START = 'DRAWING 1: exactly the rest state of the reference image. '
END = 'DRAWING 8: exactly the rest state of the reference image again. '

SYMS = [
 dict(code='h1', slug='sax-blast', size=300,
  room='Leave free space above and to the right of each one: the bell swings up and the notes fly out in some drawings.',
  obj='THE OBJECT (as in the reference image): a wine-red and cream saxophone with gold keys, its bell to the right, and the little red music note and burst marks beside the bell.',
  fixed='FIXED PARTS: the round bottom bow of the saxophone (the U-bend at the bottom) stays at exactly the same place in every drawing.',
  act=('ACTION (the saxophone winds up and BLASTS a note, twisting like a dancer; about 1 second, eight key drawings, ending as it began). ' + START +
       'DRAWING 2: anticipation: the body curls back to the left like a drawn breath, the bell tipped down and squeezed narrow, the note pulled in close. '
       'DRAWING 3: the body straightens and stretches tall, the bell lifting. '
       'DRAWING 4: the body twists into an S curve, the bell swinging up to the right and opening wider. '
       'DRAWING 5: the peak: the bell flared enormous and pointing up-right, the whole body leaning into the blast, the red note and two more notes flying out of the bell. '
       'DRAWING 6: the body swaying back, the bell narrowing, the notes floating higher. '
       'DRAWING 7: overshoot: the body leaning slightly left of rest, the bell a little smaller than at rest, one note back beside it. ' + END)),
 dict(code='h2', slug='bass-twang', size=230,
  room='Leave free space on both sides of each one: the bass sways wide in some drawings.',
  obj='THE OBJECT (as in the reference image): an upright wine-red double bass with a cream bridge, black fingerboard, scroll at the top and a spike at the bottom, small vibration marks beside it.',
  fixed='FIXED PARTS: the spike at the bottom and the bottom edge of the body stay at exactly the same place in every drawing.',
  act=('ACTION (the bass gets plucked and sways to the swing beat; about 1 second, eight key drawings, ending as it began). ' + START +
       'DRAWING 2: anticipation: the bass leans left and squashes a little shorter, the body widening. '
       'DRAWING 3: it springs up taller and thinner, swaying right, the neck bending like rubber. '
       'DRAWING 4: TWANG: the body bulges round and wide, the strings bowed out in a curve, the scroll tipped right. '
       'DRAWING 5: the peak: the whole bass bent in a big C curve to the right, the body at its roundest, the strings vibrating as a soft double line. '
       'DRAWING 6: swinging back through upright, the neck bending the other way. '
       'DRAWING 7: overshoot: leaning slightly left of rest, the body a little narrower than at rest. ' + END)),
 dict(code='h3', slug='snare-rap', size=320,
  room='Leave a lot of free space above each one: the drumsticks lift high in some drawings.',
  obj='THE OBJECT (as in the reference image): a wine-red and cream snare drum with chrome lugs, a cream drumhead and two cream drumsticks resting on it.',
  fixed='FIXED PARTS: the bottom rim of the drum stays at exactly the same place in every drawing. The sticks never leave the picture.',
  act=('ACTION (the sticks rap a rimshot and the drum bounces; about 1 second, eight key drawings, ending as it began). ' + START +
       'DRAWING 2: anticipation: both sticks lifted high above the drum, bent back like springs; the drum stretched a little taller. '
       'DRAWING 3: the sticks swinging down fast, the drum leaning toward them. '
       'DRAWING 4: the peak: both sticks hitting the head, the drumhead dented deep in the middle, the whole drum squashed wide and low. '
       'DRAWING 5: the sticks bouncing high up off the head, the drum springing up tall and thin, the head bulging up like a dome. '
       'DRAWING 6: the sticks coming down for a lighter second tap, the drum back to almost its rest shape. '
       'DRAWING 7: overshoot: the drum slightly wider than at rest, the sticks settling crossed on the head. ' + END)),
 dict(code='h4', slug='banjo-strum', size=300,
  room='Leave free space above and around each one: the neck swings wide in some drawings.',
  obj='THE OBJECT (as in the reference image): a banjo with a round cream drum body ringed with chrome and a wine-red rim, a long neck to the upper right, tuning pegs at the top.',
  fixed='FIXED PARTS: the lower edge of the round drum body stays at exactly the same place in every drawing.',
  act=('ACTION (the banjo gets strummed and wiggles; about 1 second, eight key drawings, ending as it began). ' + START +
       'DRAWING 2: anticipation: the neck bends back to the left like a pulled spring, the round body squashed oval. '
       'DRAWING 3: the neck whips up straight, the body round. '
       'DRAWING 4: STRUM: the body bulges big and round, the strings bowed, the neck swinging to the right. '
       'DRAWING 5: the peak: the neck bent in a wavy rubber S, the pegs flipped up, the body at its biggest and tipped toward the viewer. '
       'DRAWING 6: the neck waving back the other way, the body shrinking back. '
       'DRAWING 7: overshoot: the neck slightly left of rest, the body a little flatter than at rest. ' + END)),
 dict(code='w', slug='monkey-hat-tip', size=300,
  room='Leave free space above each one: the hat lifts off the head in some drawings.',
  obj='THE OBJECT (as in the reference image): a round wine-red record badge with a grinning monkey in the middle wearing a red bowler hat, a red bow tie at the bottom.',
  fixed='FIXED PARTS: the round badge ring and the bow tie stay at exactly the same place in every drawing. Only the monkey\'s head, face and hat change; the shoulders do not move.',
  act=('ACTION (the monkey tips his hat to the player with a showman grin; about 1 second, eight key drawings, ending as it began). ' + START +
       'DRAWING 2: anticipation: the head ducks down, the eyes squeezed shut, the hat tipped low over the brow. '
       'DRAWING 3: the head springs up, the eyes wide open, the hat lifting off. '
       'DRAWING 4: the hat held high above the head and tilted, the mouth open in a big laugh. '
       'DRAWING 5: the peak: the hat spun up even higher and tipped toward the viewer, the monkey beaming with the widest grin and pie-cut eyes sparkling, the head cocked to one side. '
       'DRAWING 6: the hat dropping back onto the head, the grin easing. '
       'DRAWING 7: the hat back on at a jaunty angle, a big wink. ' + END)),
 dict(code='s', slug='mic-croon', size=280,
  room='Leave free space above and beside each one: the microphone leans and the notes fly in some drawings.',
  obj='THE OBJECT (as in the reference image): a gold vintage microphone with a grille head on a short gold stand with a round base, two gold music notes beside it.',
  fixed='FIXED PARTS: the round base of the stand stays at exactly the same place in every drawing.',
  act=('ACTION (the microphone croons: it rocks on its stand as if singing; about 1 second, eight key drawings, ending as it began). ' + START +
       'DRAWING 2: anticipation: the head squashes down onto the stand, wider, leaning left; the notes drawn in close. '
       'DRAWING 3: the stand stretches up tall like rubber, the head rising. '
       'DRAWING 4: the head swaying right on a bending stand, the notes lifting up. '
       'DRAWING 5: the peak: the stand stretched tallest in an S curve, the head big and tipped back as if belting a high note, the two notes and a third one flying high around it. '
       'DRAWING 6: swaying back left, the stand shortening, the notes drifting down. '
       'DRAWING 7: overshoot: the head slightly squashed and leaning a little right, the notes back beside it. ' + END)),
 dict(code='p', slug='record-hop', size=300,
  room='Leave free space above each one: the record hops up in some drawings.',
  obj='THE OBJECT (as in the reference image): a black vinyl record seen at an angle with a cream centre label, and small red spin marks beside it.',
  fixed='FIXED PARTS: the bottom edge of the record rests on the same line in every drawing. The cream centre label stays blank, round and facing the viewer in every drawing (the game writes a number there).',
  act=('ACTION (the record spins, squashes and hops; about 1 second, eight key drawings, ending as it began). ' + START +
       'DRAWING 2: anticipation: the record squashed flat and wide on the line like pressed rubber, the label an oval. '
       'DRAWING 3: springing up, stretched tall, its bottom just leaving the line, the grooves showing a spin. '
       'DRAWING 4: high above the line, round, tipped a little more toward the viewer. '
       'DRAWING 5: the peak: at its highest, a little larger as if closer, the spin marks swirling round it. '
       'DRAWING 6: falling, stretched tall again. '
       'DRAWING 7: landed: squashed wide on the line, less than in drawing 2. ' + END)),
]

BAND = dict(slug='band-swing', size=400,
  room='The double bass is tall: it nearly fills the column height; leave some space above its scroll and on both sides for the sway.',
  anchor=('The stool, the foot of the bass and the feet of the drum kit stand on one ground line at exactly the same place in every '
          'drawing (about 90 % down the canvas).'),
  obj=('THE GROUP (as in reference image 1, the crop of the backdrop; reference image 2 is the whole backdrop for style): the band corner '
       'with nobody playing: a tall wine-brown upright double bass leaning with its scroll at the top left, a small round red bar stool in '
       'front of its lower left, and behind and to the right of the bass a drum kit: a bass drum with a cream head, a red tom and a snare '
       'on top, a cymbal on a stand above them. Draw ONLY these instruments and the stool, cut out on magenta: no curtain, no floor, no '
       'light beam, no amplifier box.'),
  fixed='FIXED PARTS: the stool does not move at all; the spike of the bass and the drum kit\'s feet stay where they touch the floor.',
  act=('ACTION (the empty band plays itself on the beat, like a 1930s cartoon; about 1 second, eight key drawings, ending as it began). ' + START +
       'DRAWING 2: anticipation: the bass leans back to the left and squashes a little; the drum kit crouches lower, the bass drum flattening, the cymbal tipped down. '
       'DRAWING 3: the bass springs upright and taller; the kit hops up, the cymbal flipping up. '
       'DRAWING 4: the bass bends into a C curve to the right, its strings bowed; the bass drum bulging round toward the viewer, the toms jumping off their mounts by a hand\'s width. '
       'DRAWING 5: the peak: the bass at its biggest sway with the body swollen round; the whole drum kit in the air above its feet, the cymbal tilted steeply up and bent like rubber. '
       'DRAWING 6: everything coming back down, the bass swaying back through upright. '
       'DRAWING 7: overshoot: the bass leaning slightly left of rest, the drum kit landed and squashed a little wider than at rest, the cymbal wobbling the other way. ' + END))

CAST_LAYOUT = ('LAYOUT: one wide image, canvas 1792x1024 px, showing the SAME monkey FOUR times side by side as four consecutive drawings of one '
               'hand-drawn animation, read left to right. Imagine the canvas divided into four equal vertical columns: one monkey per column, '
               'centred, never touching each other and never leaving the canvas, with at least 30 px of background between neighbours. All '
               'four at exactly the same scale, the same fixed camera, head to toe: the feet on one ground line at 92 % of the canvas height, '
               'standing upright he is about 62 % of the canvas height (leave room above him: the hat goes up and he jumps in some drawings). '
               'Only the pose changes, a clear even step between neighbouring drawings like film frames. He faces three-quarters toward the '
               'viewer as in the reference. No frame numbers, labels, frames, dividers, motion lines, stars, notes, sparkles or effects (the '
               'game adds them). BACKGROUND: one perfectly uniform flat magenta #FF00FF everywhere, no floor, no shadow.')
CAST_START = 'DRAWING 1: exactly the standing pose of reference image 1 (it is the frame the animation starts from). '
CAST_END = 'DRAWING 12: exactly the standing pose of reference image 1 again. '
CAST = [
 dict(slug='cheer', what='big-win cheer, about 1.7 seconds',
  poses=[CAST_START,
         'DRAWING 2: anticipation: he crouches, knees bent, body squashed down, both gloves gripping the brim of his boater, a big grin starting. ',
         'DRAWING 3: deeper crouch, body pear-squashed, eyes squeezed shut, gloves still on the hat brim, tail coiled. ',
         'DRAWING 4: launch: he springs up off the ground, body stretched tall, both arms swinging up, the hat leaving his head. ',
         'DRAWING 5: in the air, both arms straight up in a V, the hat flung high above his gloves, legs tucked, mouth wide open in a shout. ',
         'DRAWING 6: the peak: highest in the air, arms and rubber-hose legs flung out like a star, the hat spinning at the top of the picture, tail whipping. ',
         'DRAWING 7: falling, arms still up reaching for the hat, legs coming down. ',
         'DRAWING 8: landing: feet on the ground line, body squashed wide, knees bent, the hat dropping into one glove raised above his head. ',
         'DRAWING 9: rebound: body stretching up, the hat plonked back onto his head with one glove, the other glove giving a big thumbs-up toward the viewer. ',
         'DRAWING 10: overshoot: leaning back slightly, thumbs-up held, a wink. ',
         'DRAWING 11: settling: arms coming down toward his sides, the grin softening, almost his standing pose. ',
         CAST_END]),
 dict(slug='finale', what='super-win showman finale, about 1.8 seconds',
  poses=[CAST_START,
         'DRAWING 2: anticipation: he sweeps the boater off his head with one glove and pulls it in to his chest, leaning back, the other arm drawn back. ',
         'DRAWING 3: he steps wide, body twisting away, about to spin, the hat held out at arm\'s length. ',
         'DRAWING 4: mid spin: seen from his side, body stretched, the arm with the hat swung round, the tail flying out. ',
         'DRAWING 5: mid spin: seen from behind for one drawing (waistcoat back, tail, the hat held high). ',
         'DRAWING 6: he comes round to face the viewer and drops down on one knee, sliding, both arms flinging wide open. ',
         'DRAWING 7: the peak: on one knee, both arms spread wide and high, jazz hands with all fingers spread, the hat in one glove held up high, mouth wide open in a big "ta-da", eyes sparkling. ',
         'DRAWING 8: jazz hands shaking: the same pose, gloves turned the other way, the head tilted to the other side. ',
         'DRAWING 9: he springs back up to standing, the hat swept across in front of him. ',
         'DRAWING 10: a quick bow: bent forward from the waist, the hat held over his heart, the other arm out to the side. ',
         'DRAWING 11: coming up from the bow, the hat lifted back onto his head, almost his standing pose. ',
         CAST_END]),
]


def on_magenta(im):
    im = im.convert('RGBA')
    bg = Image.new('RGBA', im.size, (255, 0, 255, 255))
    bg.alpha_composite(im)
    return bg.convert('RGB')


def main():
    items = []
    # symbols
    for s in SYMS:
        ref = f"ref-{s['code']}.png"
        on_magenta(Image.open(os.path.join(SYM, f"{s['code']}.png"))).save(os.path.join(HERE, ref))
        for part, label in (('1to4', 'drawings 1 to 4'), ('5to8', 'drawings 5 to 8')):
            name = f"sym-{s['code']}-{s['slug']}-{part}"
            text = (HEAD.format(ref=ref, ref_note=' (the approved symbol: the REST state)') + SYM_STYLE + '\n\n'
                    + LAYOUT.format(thing='object', size=s['size'], room=s['room'], anchor='The FIXED PARTS named below sit at exactly the same place and height in every column.')
                    + '\n\n' + s['obj'] + '\n\n' + s['fixed'] + '\n\n' + s['act'] + f'This image shows {label}.\n')
            items.append((name, text, [ref], 'new'))
    # band corner
    bg = Image.open(BG).convert('RGB')
    bg.crop(BAND_BOX).save(os.path.join(HERE, 'ref-band.png'))
    bg.save(os.path.join(HERE, 'ref-backdrop.png'))
    for part, label in (('1to4', 'drawings 1 to 4'), ('5to8', 'drawings 5 to 8')):
        name = f"band-{BAND['slug']}-{part}"
        text = (HEAD.format(ref='ref-band.png', ref_note=' (the band corner as it is in the backdrop: the REST state); reference image 2: ref-backdrop.png (the whole backdrop, for style and light only)')
                + BAND_STYLE + '\n\n' + LAYOUT.format(thing='group of instruments', size=BAND['size'], room=BAND['room'], anchor=BAND['anchor'])
                + '\n\n' + BAND['obj'] + '\n\n' + BAND['fixed'] + '\n\n' + BAND['act'] + f'This image shows {label}.\n')
        items.append((name, text, ['ref-band.png', 'ref-backdrop.png'], 'new'))
    plate = ('IMAGE EDIT of ref-backdrop.png (keep its size 1920x1080; if the editor must change the size, keep the aspect and do not crop).\n\n'
             'Remove the upright double bass, the small round red bar stool in front of it and the whole drum kit (bass drum, toms, snare, '
             'cymbal and their stands) from the left side of the stage, and paint what was behind them: the red velvet curtain with its '
             'folds and fringe continuing down to the stage, the wooden stage floor with its boards and shine continuing, the dark '
             'amplifier box at the right of the kit may stay. Match the painting exactly: the same sepia and wine-red palette, the same '
             'soft painted shading, the same light from the upper right and the same spotlight. Change NOTHING else in the picture: the '
             'curtain at the top, the spotlight, the stage, the tables, lamps, chairs and the right side must stay pixel for pixel. '
             + NO_TEXT + ' No people, no new objects.\n')
    items.append(('band-plate', plate, ['ref-backdrop.png'], 'edit'))
    # character
    rest = Image.open(CAST_REST)
    on_magenta(rest).save(os.path.join(HERE, 'ref-cast-rest.png'))
    for c in CAST:
        for k, part in enumerate(('1to4', '5to8', '9to12')):
            name = f"cast-{c['slug']}-{part}"
            poses = ''.join(c['poses'][k * 4:(k + 1) * 4])
            text = (HEAD.format(ref='ref-cast-rest.png', ref_note=' (the character, standing: the rest pose the animation starts and ends on)')
                    + CAST_STYLE + '\n\n' + CAST_LAYOUT + '\n\n'
                    + f"ACTION ({c['what']}, twelve key drawings, starting and ending exactly on the standing pose). "
                    + 'His feet stay planted on the ground line unless he jumps; the hat is the only thing that ever leaves him. ' + poses
                    + f'This image shows drawings {k * 4 + 1} to {k * 4 + 4}.\n')
            items.append((name, text, ['ref-cast-rest.png'], 'new'))

    lines = [f'摳爹：Swing Monkey（爵士俱樂部）逐格關鍵格，共 {len(items)} 項：獎圖七款各 2 張、背景樂器角落 2 張＋空景 1 張（圖片編輯）、人物兩個大反應各 3 張。', '',
             f'資料夾：{HERE}',
             '每一項的提示詞在同名 .txt，整份貼上，不要改寫。',
             '交原始輸出：不要去背、不要裁切、不要縮放、不要拆層；檔名照下面，放回同一個資料夾。',
             '同一組的第二張以後（5to8、9to12）再附同一組第一張（1to4）的結果當參考圖（a 配 a、b 配 b）；每項各出 2 張（-a、-b）。', '']
    for n, (name, text, refs, kind) in enumerate(items, 1):
        with open(os.path.join(HERE, name + '.txt'), 'w', encoding='utf-8') as f:
            f.write(text)
        how = '圖片編輯 ref-backdrop.png' if kind == 'edit' else '新圖'
        lines.append(f"{n}. {name}：{how}，參考 {'、'.join(refs)} → 存 {name}-a.png、{name}-b.png")
    with open(os.path.join(HERE, 'MESSAGE_to_codex.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(len(items), 'items')


if __name__ == '__main__':
    main()
