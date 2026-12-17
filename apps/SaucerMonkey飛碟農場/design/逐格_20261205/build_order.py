# -*- coding: utf-8 -*-
"""SaucerMonkey 逐格第一批生圖單（2026-12-05，使用者：「獎圖動態、人物動作都用逐格影片來做，讓動態大一點」）。

方法照 wp/.claude/skills/frame-animation（Bounty Blade／Hairpin Heat 定案）：
  - 獎圖：8 張招牌動作，第 1、8 張＝遊戲現用圖（生圖裡仍各畫一次靜止狀態，用來量比例），只取第 2–7 張。
    一張 1792x1024 四欄（第 1–4、5–8 張）；W 是有框的圓牌，改一張三欄（第 2–4、5–7 張），圓框當對位基準。
    整個物件的位移（跳起、後座）不畫，交給程式；圖只畫擠壓、傾斜、長出來的東西。
  - 人物：大反應用「骨架照跑、畫面換手繪」（Tunnel Teller castDrawn）。第一輪只出 8 張關鍵格，
    第 1、8 張＝骨架靜止姿勢（normalized.png）；中間格第二輪用 frame_anim.py pairs 補成 15 張。
    人物比一欄寬（披風、尾巴、捕蟲網），一張只放三個姿勢（第 1–3、4–6、7–8 張）。

執行：python design/逐格_20261205/build_order.py   → 產生 prompts/*.txt、refs/、order.json
"""
import json, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
SRC = APP / 'design' / 'source' / 'saucer'

STYLE = (
    "Original 1950s B-movie sci-fi screenprint poster style, matching the reference illustration exactly in line quality "
    "and palette. Indigo #141A33 thick even ink contours, cream #F6F0DC, blue #2C3A66, red #E8433A. Coarse halftone "
    "shadow only. Controlled flat cel shading, confident hand-designed shapes, minimal scratch texture. Moonlit upper-left "
    "light. No photorealism, no glossy 3D, no airbrush. No words, letters or numbers anywhere. Gold ONLY for the golden "
    "saucer."
)
BG = "The whole background is ONE flat, even, pure magenta #ff00ff (no gradient, no shadow, no floor, no texture)."
NO_FX = ("No frame numbers, labels, borders, divider lines, motion lines, speed lines, blur, glow, sparkles, stars or "
         "effects of any kind (the game adds those).")


def symbol_layout(cols, size_note):
    return (
        f"Layout: imagine the 1792x1024 canvas split into {cols} equal vertical columns. ONE drawing of the object per "
        f"column, centred in its column, never touching another drawing or the canvas edge. All drawings at the SAME "
        f"scale, the same fixed straight-on camera, the same baseline. {size_note} Only the pose / shape changes between "
        f"columns. This is a small game symbol (it is shown about 120 px wide), so every step must be BIG and EXAGGERATED: "
        f"shrunk to game size, each drawing must still be obviously different from the one before (squash and stretch of "
        f"15-30%, tilts of 15-30 degrees, parts that grow or fly open). Do NOT move the whole object up or down or sideways "
        f"inside its column (the game moves it); draw only squash, stretch, tilt and the parts that change."
    )


SYMBOL_SIZE = ("At rest the object is about 260 px wide and never wider than 400 px in any drawing; it may grow taller "
               "(up to 700 px) because the canvas is 1024 px high.")

# ── 獎圖：每個一句「這東西自己會做什麼」，八張姿勢（第 1、8 張＝靜止） ───────────────────────────────
SYMBOLS = {
    'h1': dict(name='toy ray gun', ref='h1.png', fixed='the grip', poses=[
        "1 REST: exactly the reference ray gun, side view pointing upper-left.",
        "2 WIND-UP: the gun squashes back 20% along its length, muzzle rings pressed together, barrel tilted DOWN 12 degrees.",
        "3 CHARGE: the three silver muzzle rings swell to 1.4x their size, the barrel stretches 15% longer, tilt back to level.",
        "4 BUILD: rings swell to 1.7x and spread apart like an accordion, the red body bulges at the middle.",
        "5 FIRE (biggest pose): the gun kicks UP 28 degrees, barrel stretched 25%, rings flared to 2x and splayed open, "
        "a fat round cream-and-red cartoon blast ring bursting from the muzzle, attached to the muzzle tip.",
        "6 RECOIL: the gun squashed 25% short and tilted DOWN 10 degrees, one small curling smoke puff attached to the muzzle, rings back to 1.2x.",
        "7 OVERSHOOT: the gun tilted UP 8 degrees, rings wobbling slightly larger at the front, smoke puff thinning.",
        "8 REST: exactly the same as drawing 1.",
    ]),
    'h2': dict(name='space helmet', ref='h2.png', fixed='the silver neck ring at the bottom', poses=[
        "1 REST: exactly the reference fishbowl space helmet with spring antenna.",
        "2 SQUASH: the glass dome squashed 22% flatter and wider, antenna spring compressed short, red ball low.",
        "3 STRETCH: the dome stretched 22% taller and narrower, antenna spring starting to extend.",
        "4 BOING: antenna spring fully extended to 2x its length, red ball high, dome slightly taller.",
        "5 PEAK (biggest pose): dome stretched 30% tall, a big curved highlight sweeping across the glass, antenna spring "
        "stretched 2.5x and bent over to the RIGHT, ball at the top.",
        "6 LAND: dome squashed 18% wide, antenna whipping to the LEFT and bent.",
        "7 WOBBLE: dome slightly tall, antenna bent a little to the RIGHT.",
        "8 REST: exactly the same as drawing 1.",
    ]),
    'h3': dict(name='tin foil hat', ref='h3.png', fixed='the crumpled brim at the bottom', poses=[
        "1 REST: exactly the reference crumpled tin foil cone hat with red ball tip.",
        "2 LEAN: the cone leans LEFT 15 degrees and squashes 15%, the foil crinkles tighten.",
        "3 STRETCH: the cone stretches 25% taller and straight up, the tip thin and pointed.",
        "4 TWIST: the upper half of the cone twists like a screw, creases spiralling, the tip turning RIGHT.",
        "5 PEAK (biggest pose): the cone stretched 35% tall with the tip whipped over to the RIGHT in a curl, the red ball "
        "swung far right, the brim flared out 20% wider with sharp foil points.",
        "6 BOUNCE: the cone squashed 20% short and wide, crinkles bunched up.",
        "7 OVERSHOOT: the tip bent LEFT 10 degrees, cone slightly tall.",
        "8 REST: exactly the same as drawing 1.",
    ]),
    'h4': dict(name='soda bottle', ref='h4.png', fixed='the bottom of the bottle', poses=[
        "1 REST: exactly the reference green glass soda bottle with striped straw.",
        "2 SHAKE LEFT: the bottle tilted LEFT 18 degrees and squashed 12%, many more bubbles inside.",
        "3 SHAKE RIGHT: the bottle tilted RIGHT 18 degrees and stretched 12%, bubbles filling the whole bottle.",
        "4 PRESSURE: the bottle bulging 15% wider at the middle, standing straight, the straw pushed halfway up out of the neck.",
        "5 POP (biggest pose): the bottle stretched 20% taller, a big white-and-green fizzing foam fountain bursting up out "
        "of the neck (attached to the neck, up to 300 px tall), the striped straw riding high on top of the foam.",
        "6 SPILL: the bottle squashed 15% short, foam running down the outside of the neck in fat drips, straw back in the neck tilted.",
        "7 SETTLE: bottle slightly tall, a little foam cap on the neck, straw wobbling to the other side.",
        "8 REST: exactly the same as drawing 1.",
    ]),
    's': dict(name='golden flying saucer', ref='s.png', fixed='the lower rim of the saucer', poses=[
        "1 REST: exactly the reference golden flying saucer with blue glass dome.",
        "2 SQUASH: the saucer squashed 20% flatter and wider, dome pressed down.",
        "3 TILT LEFT: the saucer tilted LEFT 22 degrees and stretched slightly, rim lights bigger.",
        "4 TILT RIGHT: the saucer tilted RIGHT 22 degrees, the glass dome lifting off on a hinge at its back edge.",
        "5 PEAK (biggest pose): the saucer level and stretched 15% taller, the glass dome flipped wide open like a lid, the "
        "rim lights swollen to 1.6x, a short wide cone of cream light shining DOWN from the belly (attached, ends 150 px below).",
        "6 CLOSE: the dome slamming shut, the saucer squashed 18% flat, the light cone gone.",
        "7 WOBBLE: the saucer tilted LEFT 8 degrees.",
        "8 REST: exactly the same as drawing 1.",
    ]),
    'p': dict(name='cow bust', ref='p.png', fixed='the red collar and the round bell', poses=[
        "1 REST: exactly the reference bored cow bust with red collar and bell.",
        "2 CHEW: half-closed eyes, head dropped 5%, jaw shifted to the LEFT mid-chew.",
        "3 PERK: ears snapping straight up, eyes opening, head lifting.",
        "4 SPOT: eyes wide and round, head pulled back and tilted, mouth closed tight.",
        "5 PEAK (biggest pose): the head stretched 20% taller and pushed forward, mouth wide open in a big MOO, eyes huge, "
        "ears flared straight out to the sides, horns tilted back.",
        "6 SQUASH: head squashed 15% short, mouth closing, ears flopping down.",
        "7 SMIRK: head slightly tilted, one eyebrow raised, a small smug smile.",
        "8 REST: exactly the same as drawing 1.",
    ]),
}
# W: framed round badge — only the monkey moves, the red ring and the helmet rim are the registration frame
W = dict(name='monkey captain badge', ref='w.png', fixed='the red ring frame and the silver helmet collar', poses=[
    "2 PULL BACK: the monkey head pulls back and down 8% inside the helmet, eyes squinting, sly grin.",
    "3 LEAN IN: head leaning forward and to the RIGHT, eyes wide, antenna bent back.",
    "4 BUILD: head 12% bigger, eyebrows up, mouth opening into a grin.",
    "5 PEAK (biggest pose): the monkey head bursts FORWARD 25% bigger so the helmet glass bulges out past the red ring "
    "edge, a huge open toothy grin, LEFT eye winking, the antenna spring stretched tall and bent.",
    "6 BACK: head returning to normal size, grin still wide, antenna whipping the other way.",
    "7 NOD: a small nod, chin down, cocky half smile, antenna wobbling.",
])

# ── 人物：骨架片段名＝遊戲觸發時機，長度＝停格表加總 ───────────────────────────────────────────────
CAPTAIN = dict(ref='mg', desc=(
    "Full body cocky BROWN MONKEY CAPTAIN exactly as the reference: silver one-piece spacesuit with blank cream chest "
    "badge, red shoulder cape, round fishbowl glass helmet enclosing the head, spring antenna tipped red, wide belt, "
    "silver space boots, long curling brown tail on the right. A chunky blank remote control in his LEFT hand (on the "
    "viewer's left). He faces slightly LEFT (toward the slot reels, which are off-canvas to the LEFT)."))
KID = dict(ref='fg', desc=(
    "Full body young BROWN MONKEY FARM KID exactly as the reference: red-and-white checked shirt, blue denim overalls, "
    "brown work boots, a silver cooking pot worn as a helmet with a small spring antenna tipped red, a butterfly net "
    "strapped on his back, a red flashlight in his RIGHT hand (on the viewer's left), long curling tail on the right. "
    "He faces slightly LEFT (toward the slot reels, which are off-canvas to the LEFT)."))

MOVES = {
    'mg_zap': dict(cast=CAPTAIN, clip='zap', secs=1.25, when='every base-game win: he fires the signal at the board', poses=[
        "1 REST: exactly the reference standing pose.",
        "2 WIND-UP: knees bent, body leaning BACK, the remote pulled in to his chest with both hands, cape lifting.",
        "3 STEP: front (left) foot sliding forward, body starting to lean LEFT toward the reels, left arm swinging forward.",
        "4 AIM: left arm fully extended to the LEFT at shoulder height pointing the remote at the reels, right hand on hip, eyes narrowed.",
        "5 PRESS (biggest pose): whole body lunging LEFT, left arm locked straight, thumb jammed on the remote button, "
        "huge cocky grin, antenna whipped back to the RIGHT, cape flying out behind.",
        "6 RECOIL: arm still pointing but the body rocking back upright, a satisfied smirk, cape falling.",
        "7 SETTLE: remote lowered to waist height, front foot drawn back, a little shoulder shrug.",
        "8 REST: exactly the same as drawing 1.",
    ]),
    'mg_cheer': dict(cast=CAPTAIN, clip='cheer', secs=1.70, when='big wins and the cow collection: he calls the saucer', poses=[
        "1 REST: exactly the reference standing pose.",
        "2 SQUAT: deep squat, the remote pulled in to his chest, right fist clenched low, head down.",
        "3 SPRING: legs straightening, left arm shooting UP with the remote, body stretching tall.",
        "4 SKY: both arms raised high, remote held straight up to the sky, back arched, mouth open shouting.",
        "5 TA-DA (biggest pose): body stretched tall on tiptoe, remote thrust overhead, RIGHT arm flung out wide to the "
        "side, chest out, giant open grin, cape flaring wide.",
        "6 PRESS AGAIN: remote still overhead, thumb pressing, knees bent a little, grinning.",
        "7 COME DOWN: arms coming down to shoulder height, a pleased nod.",
        "8 REST: exactly the same as drawing 1.",
    ]),
    'mg_throwit': dict(cast=CAPTAIN, clip='throwit', secs=1.25, when='the free-spins trigger: he summons the big saucer', poses=[
        "1 REST: exactly the reference standing pose.",
        "2 COIL: body twisted to the RIGHT (away from the reels), remote drawn back behind his right shoulder, knees bent, cape wrapping.",
        "3 UNWIND: body turning back to the LEFT, remote arm coming over the top.",
        "4 THRUST: left arm thrust forward-UP to the LEFT at 45 degrees, remote pointed at the sky over the reels, front knee bent.",
        "5 SUMMON (biggest pose): full lunge to the LEFT, left arm locked straight up-left, right arm thrown back for balance, "
        "head tilted up, eyes wide, mouth open, cape streaming behind, tail curled up.",
        "6 HOLD: lunge held, arm still raised, a fierce grin.",
        "7 RECOVER: standing back up, remote lowered to chest.",
        "8 REST: exactly the same as drawing 1.",
    ]),
    'fg_ping': dict(cast=KID, clip='ping', secs=1.60, when='every free-spin win: his pot antenna picks up the signal', poses=[
        "1 REST: exactly the reference standing pose.",
        "2 LISTEN: head tilted RIGHT, free LEFT hand cupped behind his ear, eyes looking up.",
        "3 GOT IT: eyes wide, eyebrows up, body jolting up on tiptoe.",
        "4 POINT: flashlight arm raised UP to the LEFT pointing the flashlight at the sky over the reels, other hand holding the pot.",
        "5 PEAK (biggest pose): jumping-excited pose on tiptoe, flashlight arm straight up-left, free arm out wide, huge "
        "open-mouth grin, the pot tipped back on his head, antenna stretched tall.",
        "6 BOUNCE: knees bent, flashlight still up, laughing.",
        "7 SETTLE: flashlight arm lowering to chest height, a happy nod.",
        "8 REST: exactly the same as drawing 1.",
    ]),
    'fg_taDa': dict(cast=KID, clip='taDa', secs=1.90, when='big free-spin wins', poses=[
        "1 REST: exactly the reference standing pose.",
        "2 CROUCH: crouching low, both hands near his knees, flashlight pointing down, eyes squeezed shut.",
        "3 RISE: standing up fast, both arms starting to swing up.",
        "4 UP: both arms raised high in a V, flashlight in the raised right hand, mouth open cheering.",
        "5 TA-DA (biggest pose): one leg kicked up behind, arms flung wide and high, chest out, giant grin, the pot "
        "helmet bouncing up off his head a little, net on his back swinging.",
        "6 LAND: both feet down, knees bent, arms still up, laughing.",
        "7 WAVE: one hand waving at the viewer, the other lowering the flashlight.",
        "8 REST: exactly the same as drawing 1.",
    ]),
}


def symbol_prompt(code, s, which, poses, cols):
    head = (f"Production slot-game animation key drawings. {STYLE}\n\n{symbol_layout(cols, SYMBOL_SIZE)}\n\n"
            f"Subject: the {s['name']} EXACTLY as the reference image (same shapes, same colours, same line weight, same "
            f"proportions in the rest drawing). {s['fixed'][0].upper() + s['fixed'][1:]} stays the same size and shape in "
            f"every drawing. All parts stay connected to the object.\n\n{BG}\n{NO_FX}\n\n"
            f"This is the {which} sheet of an 8-drawing one-shot action (anticipation -> biggest pose -> overshoot -> rest). "
            f"Draw these, left to right, one per column:\n")
    return head + "\n".join(poses) + "\n"


def w_prompt(which, poses):
    return (f"Production slot-game animation key drawings. {STYLE}\n\n"
            f"Layout: the 1792x1024 canvas split into 3 equal columns, ONE complete round badge per column, centred, the same "
            f"size in every column (the red ring about 520 px across), never touching another badge or the edge.\n\n"
            f"Subject: the {W['name']} EXACTLY as the reference image: the red ring frame, the glass fishbowl helmet with "
            f"spring antenna, the silver collar with red button, the cocky brown monkey face. The red ring frame and the "
            f"silver collar are IDENTICAL in every column (same size, same place) — only the monkey's head, face, the "
            f"glass dome and the antenna move. Exaggerate: shrunk to 120 px each drawing must read differently.\n\n"
            f"{BG}\n{NO_FX}\n\nThis is the {which} sheet of a one-shot action. Draw these, left to right:\n"
            + "\n".join(poses) + "\n")


def cast_prompt(name, m, idx, cols):
    poses = [m['poses'][i - 1] for i in idx]
    return (f"Production slot-game character animation key drawings. {STYLE}\n\n"
            f"Layout: imagine the 1792x1024 canvas split into {cols} equal vertical columns, ONE full-body figure per column, "
            f"centred, never touching another figure or the canvas edge (arms, cape, tail and props included). All figures at "
            f"the SAME scale and the same fixed camera, head to toe; both feet on the same ground line at 92% of the canvas "
            f"height; standing upright the figure is about 72% of the canvas height. Big, clear, exaggerated poses (this is a "
            f"cartoon character's big reaction), but the same face, costume, colours and proportions in every drawing. "
            f"Feet stay on the ground line (the game adds any hop).\n\n"
            f"Character: {m['cast']['desc']}\n\n{BG}\n{NO_FX}\n\n"
            f"Action: '{m['clip']}' ({m['when']}), 8 key drawings in all, about {m['secs']:.2f} s. This sheet is drawings "
            f"{idx[0]} to {idx[-1]}. Draw these, left to right, one per column:\n" + "\n".join(poses) + "\n")


def main():
    (HERE / 'prompts').mkdir(exist_ok=True)
    refs = HERE / 'refs'; refs.mkdir(exist_ok=True)
    order = []
    for code, s in SYMBOLS.items():
        shutil.copyfile(SRC / 'symbols' / s['ref'], refs / f'{code}.png')
        for which, sl, tag in (('first', slice(0, 4), '1to4'), ('second', slice(4, 8), '5to8')):
            name = f'sym_{code}_{tag}'
            (HERE / 'prompts' / f'{name}.txt').write_text(symbol_prompt(code, s, which, s['poses'][sl], 4), encoding='utf-8')
            order.append(dict(name=name, refs=[f'refs/{code}.png'], kind='symbol'))
    shutil.copyfile(SRC / 'symbols' / W['ref'], refs / 'w.png')
    for which, sl, tag in (('first', slice(0, 3), '2to4'), ('second', slice(3, 6), '5to7')):
        name = f'sym_w_{tag}'
        (HERE / 'prompts' / f'{name}.txt').write_text(w_prompt(which, W['poses'][sl]), encoding='utf-8')
        order.append(dict(name=name, refs=['refs/w.png'], kind='symbol-card'))
    for cast in ('mg', 'fg'):
        shutil.copyfile(SRC / 'cast' / cast / 'normalized.png', refs / f'cast_{cast}.png')
    for name, m in MOVES.items():
        for idx in ((1, 2, 3), (4, 5, 6), (7, 8)):
            sheet = f'cast_{name}_{idx[0]}to{idx[-1]}'
            (HERE / 'prompts' / f'{sheet}.txt').write_text(cast_prompt(name, m, idx, len(idx)), encoding='utf-8')
            order.append(dict(name=sheet, refs=[f"refs/cast_{m['cast']['ref']}.png"], kind='cast', clip=m['clip'], secs=m['secs']))
    (HERE / 'order.json').write_text(json.dumps(order, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{len(order)} sheets')


if __name__ == '__main__':
    main()
