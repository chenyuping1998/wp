# -*- coding: utf-8 -*-
"""Static Shift 2026-11-19: the side cast's big-win reaction drawn frame by frame.

Stone: 「Static的右邊人物也改成逐格影片」 (after the symbol frame acts). Same split as Bounty Blade's side cast
(new-games/bounty-blade/art/2026-11-15-orders/): the Spine 4.3 rig keeps idle, fidget and the small reactions,
the big reaction (win_big -> win_big_loop -> win_big_end) becomes hand-drawn key drawings.
Method: wp/.claude/skills/game-reskin/references/frame-animation.md (8 keys now, 7 in-betweens next round).

Static Shift differences from Bounty:
- Stone mid-order: 「原本舉手有點不合理角度 你要注意 用你自己的動作」 -> not the rig's headphones-off / mic-overhead
  raise (forearm swung over the head at an odd angle); own actions instead: DJ double fist pump, host shouts into the mic and
  throws the FREE arm up. Joint rules spelled out in JOINTS.
- Every win_big caller takes the drawings: Mascot winUpdate (big tiers; mega/epic/max hold 5<->6) and mascotThrow
  (TransitionAnimation, the MG<->FG broadcast wipe, rare). FeatureIntro only shows idle. Nothing listens to hat_off/hat_on.
- win_big is not a one-shot here: Mascot.svelte holds win_big_loop for mega/epic/max. Drawings 5 and 6 are the
  cheer and its pump, drawn as a loop pair (they alternate on the beat while the big win counts).
- The rig is NOT mirrored in the game: both cast face the board on the viewer's LEFT, exactly as the rest drawings.
- Inked crosshatching shimmers when redrawn, so the prompts pin the shading to the reference's patches.

    /Applications/anaconda3/bin/python3 build_order.py
"""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CAST = os.path.join(os.path.dirname(HERE), 'cast_v3_加粗_20261110', '拆層')


def on_magenta(src, dst):
    im = Image.open(src).convert('RGBA')
    bg = Image.new('RGBA', im.size, (255, 0, 255, 255))
    bg.alpha_composite(im)
    bg.convert('RGB').save(dst)


# the rest drawings the game ships today (front v13+: thick cast v3, the layers the rig is built from)
for who in ('dj', 'host'):
    on_magenta(os.path.join(CAST, who, 'assembled.png'), os.path.join(HERE, f'ref-{who}.png'))

STYLE = ('Original underground pirate radio booth, independent American graphic novel. Varied black brush ink, two or three flat '
         'shadow steps, crosshatching, paper texture. Indigo #363741 / #535e88 / #8294b6, paper #e5e2d6, signal green #b8d080, '
         'warm amber #e7aa53. Warm skin only on cast and portraits. No glossy rendering.')

CONSISTENT = ('These drawings are neighbouring frames of one animation, so the RENDERING must not change from drawing to drawing: '
              'the same line weight relative to the figure as in the reference (outer contour clearly thicker than inner lines), '
              'the same flat colours, and the same few hatching and shadow patches in the same places on the shirt, trousers, skin '
              'and hair as in the reference image. Do not add extra hatching, texture, highlights or detail lines that the reference '
              'does not have; parts that do not move must look traced from the reference.')


def layout(height_pct):
    return ('LAYOUT: one wide image, canvas 1792x1024 px, showing the SAME character TWO times side by side as two consecutive '
            'drawings of one hand-drawn animation, read left to right. Imagine the canvas divided into two equal vertical columns: '
            'one figure per column, centred in its column, the two figures (raised arm and props included) never touching or '
            'overlapping each other and nothing cut off by the canvas edge. Both figures at exactly the same scale as each other and '
            'in the same proportions as the reference image, from the same fixed camera, full body from head to feet, feet on the '
            f'same invisible ground line at 95% of the image height; standing height (hair included) about {height_pct}% of the '
            'image height, so a raised arm still fits inside the canvas. It is the same person in every drawing: identical face, '
            'hair, clothes, colours and proportions as in the reference image; only the pose and expression change, by a clear but '
            'even step from one drawing to the next, like neighbouring key frames of film. The FEET STAY PLANTED in the same place '
            'in every drawing (no stepping, no jumping). No frame numbers, no labels, no panel borders, no dividing lines, no arrows, '
            'no motion lines, no speed lines, no sound-effect lettering, no music notes, no sweat drops, no stars, no glow, no '
            'effects of any kind (the game adds them). BACKGROUND: one perfectly uniform flat magenta #ff00ff everywhere, no floor, '
            'no cast shadow, no gradient.')


NEVER = ('Do not add: any text, letters, numbers or logos; brand look-alikes (three stripes, a round ankle patch, a star on the '
         'shoe, yellow welt stitching, a logo on the headphones or microphone); cables; extra props; cast shadows; glow, rim light '
         'or gradients; a cropped or cut-off limb. Arms taper continuously from shoulder to wrist: no lump at the elbow, no stacked '
         'round balls, no sausage segments, no straight tube; a raised arm keeps the same thickness as the arm in the reference.')

DJ = ('THE DJ (the same man as in the reference image, which shows his rest pose): a mature adult man in his mid forties, not a '
      'child, not a teenager; a tired, heavy-set radio sound engineer with a round belly and sturdy working forearms; messy dark curly '
      'hair, stubble, black over-ear studio headphones with silver ear cups worn on his head, rust-orange crew-neck T-shirt with short '
      'sleeves, blue cargo work trousers, white canvas sneakers. Front three-quarter view turned about 30 degrees toward the viewer\'s '
      'LEFT, face looking toward the viewer\'s LEFT, exactly as in the reference. In the reference his far arm (on the viewer\'s LEFT) '
      'rests its hand on his hip with the elbow out, and his near arm (on the viewer\'s RIGHT) is bent with a loose fist in front of '
      'his chest; the headphones are on his head.')

HOST = ('THE HOST (the same woman as in the reference image, which shows her rest pose): a mature adult woman in her mid thirties, '
        'not a child, not a teenager; a confident late-night radio host with a strong athletic adult build; blonde dreadlocks, round '
        'green sunglasses, large silver hoop earrings, cream cropped jacket with rolled sleeves over a black crop top, gold chain, '
        'black belt with a plain square gold buckle, plum cargo trousers gathered at the ankle, chunky black lace-up boots, a cordless '
        'black microphone. Front three-quarter view turned about 30 degrees toward the viewer\'s LEFT, face looking toward the '
        'viewer\'s LEFT, exactly as in the reference. In the reference her far arm (on the viewer\'s LEFT) rests its hand on her hip '
        'with the elbow out, and her near arm (on the viewer\'s RIGHT) is bent, holding the microphone upright in front of her '
        'shoulder. The crop top and jacket cover exactly as much in every drawing as in the reference: when her arm goes up the '
        'jacket does not ride up, no added skin, no cleavage.')

STILL = ('Throughout the action the hips, the legs and both feet stay exactly where they are in the reference (knees may '
         'bend a little); the arms, the shoulders, the chest, the head, the face and the hair move. Nothing reaches further '
         'sideways than the elbows do in the reference image.')

JOINTS = ('NATURAL JOINTS (most important): every joint bends only the way a real body bends and stays within a comfortable range. '
          'Elbows bend forward and inward, never backward, never past straight. Wrists stay in line with the forearm: a fist is '
          'straight, never bent back or sideways at a sharp angle. The hand joins the END of the forearm, never its middle. A raised '
          'arm comes up out of the top of the shoulder, the shoulder lifts with it and the upper arm passes close beside the head; '
          'the forearm keeps its length and thickness (no foreshortened stub, no ball at the elbow). Prefer clear, readable '
          'silhouettes: arms do not cross in front of the face.')

DJ_ACT = ('ACTION (the DJ\'s big-win reaction, a "YES!" double fist pump: he winds up, thrusts both fists up in a cheer, pumps them '
          'on the beat while the win counts up, then settles back; eight key drawings in total). The headphones stay on his head in '
          'every drawing. ' + STILL + ' '
          'DRAWING 1: exactly the rest pose of the reference image. '
          'DRAWING 2: wind-up: knees sink a little, shoulders hunch forward; both fists pulled in low in front of his belly, elbows '
          'bent and tucked back at his sides; head dipped, eyes squeezed shut, teeth clenched in a huge grin ("yesss"). '
          'DRAWING 3: rising: knees straightening, both fists coming up to shoulder height in front of him, elbows bent about 90 '
          'degrees and pointing down, chin lifting, mouth opening. '
          'DRAWING 4: the thrust, at its peak (overshoot): both arms punched up and locked straight above his shoulders in a NARROW V, '
          'each arm only about 15 degrees out from vertical, fists closed and straight on the wrists, upper arms close beside his '
          'head; legs fully straight, head thrown back as far as it goes, mouth at its widest in a joyful shout, chest lifted, belly '
          'pushed out. The fists are no higher than about one head-height above his crown and no further out sideways than his '
          'elbows are in the reference. '
          'DRAWING 5 (the cheer, held while a big win counts up): settled back from the peak, clearly different from drawing 4: knees '
          'a touch soft again, both elbows slightly bent so the fists sit a little lower and a little closer together above his '
          'head (still the narrow V), head back to level, looking up toward the viewer\'s left, mouth open in a laughing shout, '
          'eyebrows up, laugh lines. '
          'DRAWING 6 (the pump): the same cheer on the beat: both elbows bend so the fists drop to just above his head, shoulders '
          'down, the shout a different open mouth shape, the curls bounced. Drawings 5 and 6 will alternate as a loop, so apart '
          'from the arms, the head, the mouth and the hair everything is identical to drawing 5. '
          'DRAWING 7: settling back: arms coming down, the near fist (viewer\'s right) back in front of his chest, the far hand '
          '(viewer\'s left) on its way to the hip, a satisfied grin, looking toward the viewer\'s left. '
          'DRAWING 8: exactly the rest pose of the reference image again (far hand on the hip, near fist in front of the chest).')

HOST_ACT = ('ACTION (the host\'s big-win reaction: she shouts the win into her microphone and throws her free arm up in a cheer, '
            'waves it on the beat while the win counts up, then settles back; eight key drawings in total). The microphone stays '
            'in her near hand (viewer\'s right) in every drawing. ' + STILL + ' '
            'DRAWING 1: exactly the rest pose of the reference image. '
            'DRAWING 2: wind-up: knees sink a little, shoulders dip; she draws a breath with a big grin; the near hand brings the '
            'microphone in close below her chin; the far hand (viewer\'s left) leaves the hip, elbow bent, fist low at her side. '
            'DRAWING 3: the shout starts: the microphone just in front of her mouth (not covering her face), mouth opening, head '
            'leaning forward; the far arm swinging up, fist at shoulder height, elbow bent about 90 degrees and pointing down. '
            'DRAWING 4: the cheer, at its peak (overshoot): the far arm thrust up and locked straight above her shoulder, only about '
            '15 degrees out from vertical, fist closed and straight on the wrist, upper arm close beside her head; legs fully '
            'straight, head thrown back as far as it goes, mouth at its widest shouting into the microphone, the dreadlocks flung '
            'up and out, chest lifted. The fist is no higher than about two-thirds of a head-height above the top of her hair and '
            'no further out sideways than her elbow is in the reference. '
            'DRAWING 5 (the cheer, held while a big win counts up): settled back from the peak, clearly different from drawing 4: '
            'knees a touch soft again, the far elbow slightly bent so the fist sits a little lower above her head, head back to '
            'level, looking toward the viewer\'s left, still shouting into the microphone with a laughing open mouth, the '
            'dreadlocks falling back down. '
            'DRAWING 6 (the pump): the same cheer on the beat: the far elbow bends so the fist drops to just above her head, the '
            'dreadlocks bounced the other way, the shout a different open mouth shape. Drawings 5 and 6 will alternate as a loop, '
            'so apart from the far arm, the head, the mouth and the hair everything is identical to drawing 5. '
            'DRAWING 7: settling back: the far arm coming down toward the hip, the microphone lowering back in front of her '
            'shoulder, a satisfied wide smile, looking toward the viewer\'s left. '
            'DRAWING 8: exactly the rest pose of the reference image again (far hand on the hip, the microphone upright in front of '
            'her shoulder).')

ORDERS = [
    ('k1-dj-bigwin-1to2', 'dj', DJ, DJ_ACT, (1, 2)),
    ('k2-dj-bigwin-3to4', 'dj', DJ, DJ_ACT, (3, 4)),
    ('k3-dj-bigwin-5to6', 'dj', DJ, DJ_ACT, (5, 6)),
    ('k4-dj-bigwin-7to8', 'dj', DJ, DJ_ACT, (7, 8)),
    ('k5-host-bigwin-1to2', 'host', HOST, HOST_ACT, (1, 2)),
    ('k6-host-bigwin-3to4', 'host', HOST, HOST_ACT, (3, 4)),
    ('k7-host-bigwin-5to6', 'host', HOST, HOST_ACT, (5, 6)),
    ('k8-host-bigwin-7to8', 'host', HOST, HOST_ACT, (7, 8)),
]

for name, who, person, act, (a, b) in ORDERS:
    first = [n for n, w, *_ in ORDERS if w == who][0]
    ref2 = ('' if name == first else
            f'Reference image 2: {first}-a.png for the a output and {first}-b.png for the b output (the first drawing of this '
            'character in this order), so face, clothes, rendering and scale stay identical.\n')
    body = (f'Canvas 1792x1024 px (keep the generator\'s native size if it differs; do not stretch or crop).\n'
            f'Reference image 1: ref-{who}.png (the approved character in the rest pose: drawings 1 and 8 of the animation).\n'
            f'{ref2}\n'
            f'{STYLE}\n\n{CONSISTENT}\n\n{layout(60)}\n\n{person}\n\n{act} '
            f'This image shows drawings {a} and {b}.\n\n{JOINTS}\n\n{NEVER}\n')
    open(os.path.join(HERE, name + '.txt'), 'w', encoding='utf-8').write(body)

MSG = '''摳爹：Static Shift 側邊兩位角色的大獎反應改成逐格，請生關鍵格，共 8 項。

資料夾：/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/人物逐格_20261119/
每一項的提示詞在同名 .txt，整份貼上，不要改寫。
每項出 2 張（-a、-b），放回同一個資料夾。
參考圖 1 照 txt 附上；同一個角色從第二項起，再附這一單第一項的結果當參考圖 2（a 配 a、b 配 b）。
交原始輸出：不要去背、不要裁切、不要縮放、不要拆層。

DJ（參考 ref-dj.png）
1. k1-dj-bigwin-1to2 → k1-dj-bigwin-1to2-a.png、-b.png
2. k2-dj-bigwin-3to4 → k2-dj-bigwin-3to4-a.png、-b.png
3. k3-dj-bigwin-5to6 → k3-dj-bigwin-5to6-a.png、-b.png
4. k4-dj-bigwin-7to8 → k4-dj-bigwin-7to8-a.png、-b.png

主持人（參考 ref-host.png）
5. k5-host-bigwin-1to2 → k5-host-bigwin-1to2-a.png、-b.png
6. k6-host-bigwin-3to4 → k6-host-bigwin-3to4-a.png、-b.png
7. k7-host-bigwin-5to6 → k7-host-bigwin-5to6-a.png、-b.png
8. k8-host-bigwin-7to8 → k8-host-bigwin-7to8-a.png、-b.png
'''
open(os.path.join(HERE, 'MESSAGE_to_codex.txt'), 'w', encoding='utf-8').write(MSG)
print('wrote', len(ORDERS), 'prompts + MESSAGE_to_codex.txt in', HERE)
