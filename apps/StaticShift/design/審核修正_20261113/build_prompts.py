#!/usr/bin/env python3
"""Prompts for the 2026-11-13 review-fix art order (需求單.md).

Review 2026-11-13: "The background is too static." / "The symbols are not of
satisfactory quality."  One txt per image (house-rules F1/F3) + manifest.json.

Stage A (定調, sent now): H1, L3, W, S, MG base, FG base x2 concepts.
Stage B (量產, sent after Stone picks A): the rest; inputs point at
選定/ which Claude fills from the stage-A picks.

Run: /Applications/anaconda3/bin/python3 design/審核修正_20261113/build_prompts.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'prompts'
OUT.mkdir(exist_ok=True)

# ART_BRIEF.md §0, verbatim (art-request-rules §3: the style block opens every prompt)
STYLE = (
    "Original underground pirate radio booth, independent American graphic novel. Varied black brush ink, "
    "two or three flat shadow steps, crosshatching, paper texture. Indigo #363741 / #535e88 / #8294b6, "
    "paper #e5e2d6, signal green #b8d080, warm amber #e7aa53. Warm skin only on cast and portraits. "
    "No glossy rendering."
)

# what the 11-13 review rejected, said positively, for every asset
QUALITY = (
    "QUALITY: the style line's paper texture and crosshatching are applied by the game in code, so draw clean flat colour here. This is final production art for a commercial slot game and must look hand-drawn by a professional "
    "comic inker, matching INPUT 'approved cast' line language: confident clean brush contours (outer contour thicker "
    "than inner lines), correct anatomy, two matching eyes, clean hands with the right number of fingers, crisp "
    "flat colour shapes with two or three hard-edged shadow steps, sparse deliberate hatching only inside shadows. "
    "Detail lives on the focal third (face, the object's working part); everything else is big quiet shapes. "
    "NO AI artefacts: no smudges, no melted or garbled details, no random specks, no noisy texture, no airbrush, "
    "no soft gradients, no paper grain or halftone (the game adds print texture itself), no glow, no bloom, "
    "no rim light, no lens flare, no metallic sheen, no 3D bevel, no depth of field."
)

FORBID = (
    "FORBIDDEN: any text, letters, numbers, logos or pseudo-writing anywhere (the game prints all words). "
    "No real-brand look-alikes (no three stripes, no round ankle patch, no logo shapes on headphones or devices). "
    "All people are adults. Nothing outside the brief."
)

CARD = (
    "LAYOUT: exactly ONE square card that fills the whole 1024x1024 canvas edge to edge, square corners, fully opaque, "
    "no margin, no drop shadow, no second card, no contact sheet. INPUT 'blank card' gives the card: keep its frame "
    "band (5% of the card width), its two black ink lines and its flat picture-field colour EXACTLY, and draw only "
    "inside the picture field. The picture-field ground stays ONE perfectly uniform flat colour: no texture, "
    "no hatching, no pattern, no vignette, no cast shadow on the ground. The subject is drawn LARGE and must read "
    "as a clear silhouette when the card is shown only 66 pixels wide."
)

BUST = (
    "BUST: half-length portrait. Top of the head at about 10-12% of the picture field from its top edge; shoulders "
    "span the full field width; the body is cut by the bottom frame line cleanly and straight at mid-chest (never a "
    "torn, ragged or vignetted edge). The face is the largest, most detailed shape. The neck is visible (the head "
    "turns on it in the idle animation). Hair, hat and headphones stay inside the field."
)

OBJ_CARD = (
    "OBJECT: one object, centred, filling 78-85% of the picture field height and at least 60% of its width, "
    "front three-quarter view, light from the upper left, one flat hard shadow side. Simple constructible shapes, "
    "correct counts, no clutter, no table or floor under it."
)

KEY = (
    "LAYOUT: object sheet. Every empty pixel is pure flat #ff00ff MAGENTA, including holes and gaps inside objects. "
    "No floor, no wall, no cast shadow, no glow, no aura outside the ink silhouette. Every object complete, with at "
    "least 8% clear magenta margin to the canvas edge and wide magenta gaps between objects so they can be cut "
    "apart. Each object is outlined all round with the black ink contour."
)

BG = (
    "BACKGROUND PLATE: landscape 1920x1080 (if the tool cannot, its largest 16:9 size; do not upscale). Full-bleed, "
    "opaque, no border. Big sharp flat value masses, no depth of field, no bokeh, no fog, no light rays, no dust motes, "
    "no glowing windows painted as soft light. A game board covers the middle 26%-76% of the width over the full "
    "height and a standing character covers 79%-97% of the width: keep both zones calm (big plain wall/floor shapes, "
    "no small busy detail) and keep everything that needs to be seen in the left 0-24% strip, the top-right corner "
    "and the floor line."
)

INP_DJ = 'inputs/角色_DJ_定案.png'
INP_HOST = 'inputs/角色_主持人_定案.png'


def card_prompt(head, body, *, bust):
    return '\n\n'.join([STYLE, QUALITY, CARD, BUST if bust else OBJ_CARD, head, body, FORBID])


ITEMS = []


# Codex added this itself on the stage-A plates (it had drawn the cast into the scene):
# every background and object prompt carries it from stage B on.
REF_ONLY = ("REFERENCE ROLE CLARIFICATION: the approved cast image is a STYLE REFERENCE ONLY, solely for brush "
            "contours and flat-colour handling. Do NOT draw, copy, place or include that person. No people, no "
            "characters, no human silhouettes, no portraits anywhere in this image.")


def add(stage, code, out, n, inputs, text, note):
    if ('BACKGROUND PLATE' in text or 'object sheet' in text) and REF_ONLY not in text:
        text = text.rstrip() + '\n\n' + REF_ONLY
    ITEMS.append({'stage': stage, 'code': code, 'out': out, 'candidates': n, 'inputs': inputs,
                  'prompt': f'prompts/{code}.txt', 'claude_note': note})
    (OUT / f'{code}.txt').write_text(text.strip() + '\n', encoding='utf-8')


# ───────────────────────── stage A: 定調 ─────────────────────────
add('A', 'A1_H1', '生圖/A/A1_H1_候選{n}.png', 2,
    ['inputs/空白卡_H1_鏽紅底.png', 'inputs/現況_H1.png', INP_DJ],
    card_prompt(
        "INPUTS: (1) blank card = the frame and rust-red ground to keep. (2) current H1 = WHO this is (bald head, walrus "
        "moustache, lavender headphones, denim jacket, chain); do NOT copy its rough rendering, ragged chest cut or muddy "
        "colours. (3) approved cast = line weight, face drawing and colour handling to match.",
        "H1 THE ENGINEER, premium symbol 1 (the top pay). An adult man about 60: bald sun-tanned head with a few age "
        "spots, heavy grey brows, big grey walrus moustache hiding the upper lip, two-day grey stubble, broken nose "
        "bridge, deep crow's feet. Plain lavender studio headphones (#9d8fd6, black cushions, plain cups, no logo) worn "
        "over both ears, band over the crown. Worn indigo denim jacket (#535e88, two flat shadow steps) over a black "
        "tee, one thin steel chain. Three-quarter view turned to his right (our left), chin slightly up, gruff knowing "
        "half-smile, one eyebrow raised. Skin warm tan with two hard shadow steps. Ground stays rust red #b4483a.",
        bust=True),
    'Premium frame/treatment anchor. Measure: ground std < 3 (uniform), band width = 51 px ±3 on all four sides, '
    'head top 10-12% of field, face width ≥ 38% of field, mean L 95-130. 66 px: face + headphones read. '
    'Its frame band becomes the master frame overlaid on every card (C3).')

add('A', 'A2_L3', '生圖/A/A2_L3_候選{n}.png', 2,
    ['inputs/空白卡_小圖_深靛底.png', 'inputs/現況_L3.png', INP_DJ],
    card_prompt(
        "INPUTS: (1) blank card = the low-pay frame (mid-indigo band) and deep indigo ground to keep. (2) current L3 = "
        "the object idea only; its indigo body vanished on the old lavender card. (3) approved cast = line language.",
        "L3 MICROPHONE, low-pay symbol. A classic broadcast studio microphone: a tall rounded-capsule head in pale "
        "cream-silver (#e5e2d6 with two flat grey #8294b6 shadow steps) with a clear black horizontal slot grille "
        "(exactly 9 slots), held in a U-shaped yoke whose two arms end in a big round hinge bolt on each side of the "
        "head, the yoke on a short black stem into a black clamp. Head tilted about 15 degrees to the right. "
        "The hinge bolts are the pivot the head rocks on in the idle animation: draw them clearly. Ground stays deep "
        "indigo #2a2c38; the cream head must stand out strongly against it.",
        bust=False),
    'Low-pay treatment anchor. Measure: subject bbox height 78-85% of field, mean L ≤ 80 overall (dark card), '
    'object clearly brighter than ground; 9 grille slots; hinge bolts round. Pivot for radioSymbolMotion L3 re-measured.')

add('A', 'A3_W', '生圖/A/A3_W_候選{n}.png', 2,
    ['inputs/空白卡_W_黃底.png', 'inputs/現況_W.png', INP_DJ],
    card_prompt(
        "INPUTS: (1) blank card = frame and signal-yellow ground. (2) current W = the idea (a radio relay mast) only: it "
        "was a thin mast covering 40% of the cell, which must not happen again. (3) approved cast = line language.",
        "W THE RELAY, the WILD symbol: the brightest, heaviest card of the set. A chunky broadcast relay tower drawn "
        "as a bold A-frame steel lattice (wide legs: the base spans 80% of the field width, tapering to a narrow top), "
        "painted in alternating rust-red #b4483a and paper-cream #e5e2d6 bands, a round red beacon lamp at the top "
        "(flat, unlit-looking red with one cream highlight shape, no glow) and two small dish antennas on the sides. "
        "Behind the tower, flat paper-cream sunburst rays (12 straight rays) radiate from the beacon over the "
        "signal-yellow #f2b632 ground, plus three flat concentric signal arcs in signal green #b8d080 with black ink "
        "edges on each side of the top. The tower fills 90% of the field height. The bottom 20% of the field is kept "
        "visually simple (only the tower's feet standing on one plain flat ink ground line): the game lays a WILD "
        "ribbon there.",
        bust=False),
    'WILD = top of the brightness ladder: mean L ≥ 150. Bottom 20% simple for the WILD ribbon (Claude sets it in the '
    'title font, like the SCATTER ribbon). Tower covers ≥ 60% of field width. Mast flex + beacon blink + arcs pulse '
    'need the beacon centre and arc centres measured.')

add('A', 'A4_S', '生圖/A/A4_S_候選{n}.png', 2,
    ['inputs/現況_S.png', INP_DJ],
    '\n\n'.join([STYLE, QUALITY, KEY,
        "INPUTS: (1) current S = the object idea (a reel-to-reel tape deck); redraw it far cleaner. (2) approved cast = "
        "line language.",
        "S THE TAPE DECK, the SCATTER symbol, as ONE object on a 1024x1024 magenta sheet, centred, the object about "
        "80% of the canvas width. A front view of a chunky vintage reel-to-reel tape recorder: a dark indigo-black "
        "(#363741) case with rounded corners and a paper-cream #e5e2d6 front panel; two big tape reels side by side on "
        "the top half, each an EXACT circle seen straight on (not an ellipse), the reel discs signal green #b8d080 "
        "with exactly three round cut-out holes each and a black hub, a band of brown tape wound on each; between and "
        "below them a row of four chunky piano-key transport buttons, two small round amber #e7aa53 meter windows "
        "with black needles, two knobs. Light from the upper left, flat hard shadow steps. The game will put this "
        "object on a radial star plate with a red SCATTER ribbon, so draw the object only: no plate, no badge, no "
        "card, no frame.",
        FORBID]),
    'Claude wraps it: radial star plate + red SCATTER ribbon (C6, DragonTide build_scatter_badge.py). Reels must be true '
    'circles: measure centres/radii for TAPE_REELS spin. Also becomes the Buy Bonus icon (gbUiBuyBonus).')

add('A', 'A5_MG_base', '生圖/A/A5_MG底圖_候選{n}.png', 2,
    ['inputs/現況_背景_MG.png', INP_DJ],
    '\n\n'.join([STYLE, QUALITY, BG,
        "INPUTS: (1) current MG background = the SAME room, layout and camera to keep (desk and gear on the left, back "
        "wall in the middle, door on the right, plank floor and rug). (2) approved cast = line language.",
        "MAIN GAME BACKGROUND, BASE PLATE: the pirate radio studio at night, redrawn cleaner and sharper as final art. "
        "Same room, same layout. Keep: the wall-mounted monitor on the left (its screen ONE flat dark indigo shape, "
        "nothing on it), the desk with two mixing consoles (their meter windows plain flat cream rectangles, no needles), "
        "headphones lying on the desk, the stool, crates and record sleeves on the left floor, the empty shelf above the "
        "desk, the back wall panels and pipes, the door on the right (its small window ONE flat pale shape), the plank "
        "floor and the rug. REMOVE (they are delivered as separate moving objects, leave their places empty and plain): "
        "all three hanging ceiling lamps and their cords, the painted diagonal light streaks on the back wall, the "
        "desk lamp, the reel-to-reel deck on the shelf (shelf left empty), every potted plant, any mug or cup. "
        "Overall value: mid indigo, a little lighter than the input, never black; no strong light pools.",
        FORBID]),
    'Check every REMOVE item is gone and its place is plain (no ghost). Measure monitor screen rect, console meter '
    'windows, door window, shelf top line: these are where code-drawn waveform/needles/light sweep and the deck go. '
    'Upscale to 1920x1080 at 2x quantise per art-direction if delivered smaller. Cast band washed toward paper in code.')

FG_COMMON = ("The free-game background must look clearly different from the main game at first glance, in the same "
             "drawing style and the same indigo family, a little more saturated and with signal green and amber accents.")

add('A', 'A6_FG_base_roof', '生圖/A/A6_FG底圖_屋頂_候選{n}.png', 1,
    ['inputs/現況_背景_MG.png', INP_HOST],
    '\n\n'.join([STYLE, QUALITY, BG,
        "INPUTS: (1) current MG background = style, scale and values only, NOT its room. (2) approved cast (the "
        "free-game host) = line language.",
        "FREE GAME BACKGROUND, CONCEPT A, BASE PLATE: the flat rooftop of the radio station building at night. "
        + FG_COMMON +
        " Low brick parapet wall running along the bottom 22% of the image, roof floor above it, a water tank on stilts "
        "and a rooftop vent stack on the far right, distant city skyline as flat indigo block silhouettes along the "
        "horizon at about 55% height with small unlit window grids, a big flat pale moon disc top right, flat night sky "
        "in two hard-edged indigo bands (#363741 top, #535e88 lower). On the LEFT 0-22% strip: the base half of a big "
        "steel lattice relay mast (rust-red and cream bands, same design as the WILD tower) rising out of frame at the "
        "top. Leave empty for separate moving objects: no beacon lamps lit, no clouds, no searchlights, no neon signs, "
        "no birds, no string lights, no steam.",
        FORBID]),
    'Concept A for Stone to pick (vs A7). Moving parts planned: beacons, signal rings, clouds, neon, searchlights, '
    'string bulbs, dish, pigeons, vent steam.')

add('A', 'A7_FG_base_booth', '生圖/A/A7_FG底圖_直播間_候選{n}.png', 1,
    ['inputs/現況_背景_MG.png', INP_HOST],
    '\n\n'.join([STYLE, QUALITY, BG,
        "INPUTS: (1) current MG background = style, scale and values only, NOT its room. (2) approved cast (the "
        "free-game host) = line language.",
        "FREE GAME BACKGROUND, CONCEPT B, BASE PLATE: the live broadcast booth during the after-hours show. "
        + FG_COMMON +
        " The back wall is covered in rows of indigo acoustic foam panels (flat, simple wedge pattern); on the LEFT "
        "0-24% a big window looking out on the night city (flat indigo skyline blocks, small unlit window grids, empty "
        "flat sky), above the window an empty dark wall bracket where a light box will hang; a long broadcast desk with "
        "a large mixing console runs along the bottom 20% (faders as simple cream slots, meter windows plain cream "
        "rectangles); a boom mic arm clamped to the desk on the far left; cables in loose loops on the floor. Leave "
        "empty for separate moving objects: no ON AIR light box, no neon signs outside, no rain, no spinning records, "
        "no lamps.",
        FORBID]),
    'Concept B for Stone to pick (vs A6). Moving parts planned: ON AIR box pulse, rain on window, neon outside, '
    'record spin, desk meters.')

# ───────────────────────── stage B: 量產 (after the A picks) ─────────────────────────
PICK_H = '選定/H1.png'
PICK_L = '選定/L3.png'
SET_H = ("INPUTS: (1) blank card = frame and ground colour to keep. (2) the APPROVED H1 card = the set's exact "
         "drawing language, frame, bust cut, scale and finish: match it so the four portraits read as one set. "
         "(3) current symbol = WHO this is only; do not copy its rough rendering, ragged cut or muddy colours. "
         "(4) approved cast = line language.")
SET_L = ("INPUTS: (1) blank card = low-pay frame and deep indigo ground to keep. (2) the APPROVED L3 card = the "
         "low-pay set's exact drawing language, object scale (78-85% of field height), light and finish: match it. "
         "(3) current symbol = the object idea only. (4) approved cast = line language.")

H_SPECS = {
    'H2': ('空白卡_H2_訊號綠底', 'H2 THE SELECTOR, premium symbol 2. An adult woman about 45: sharp jet-black bob with a '
           'blunt fringe, strong straight nose, small mole on her left cheek, red lipstick, one corner of the mouth up '
           'in a cool smirk, red cat-eye sunglasses pushed slightly down her nose so one eye looks over them, small gold '
           'hoop earrings, black leather jacket with a turned-up collar and red lining showing at the lapels, a thin '
           'gold chain. Three-quarter view turned to her left (our right). Ground stays signal green #b8d080; the black '
           'hair mass must read strongly on it.',
           'idle: head tilt + hair swing after; act: lowers the sunglasses (head nod). Pivot: neck.'),
    'H3': ('空白卡_H3_灰藍底', 'H3 THE CALLER, premium symbol 3. An adult man about 30: tall magenta (#c0399a) mohawk '
           'standing in five stiff spikes, shaved sides with dark stubble, lean face, wide toothy grin with one chipped '
           'front tooth, three silver hoops in his right ear, one eyebrow ring, black leather jacket with silver round '
           'studs on the shoulders and a ragged collar. Three-quarter view turned to his right (our left), leaning in '
           'as if shouting into a phone. Ground stays grey-blue #8294b6; jacket black so it does not sink into it.',
           'idle: grin bob + spikes flex; act: head jerk forward (shout). Pivot: neck; spike tips free.'),
    'H4': ('空白卡_H4_青綠底', 'H4 THE MATRIARCH, premium symbol 4 (lowest premium). An adult woman about 70: deep '
           'wrinkles, sharp cheekbones, thin pursed lips with a sceptical half-smile, white curly hair spilling out '
           'under a chunky rust-red knit beanie, pale cat-eye glasses with a beaded chain, big gold hoop earrings, a '
           'thick plum (#6c4a8a) knitted scarf wound twice round her neck over an olive cardigan. Three-quarter view '
           'turned to her left (our right), peering over the glasses. Ground stays teal #3f7f86.',
           'idle: slow head shake; act: peers over the glasses (head dips, brows up). Pivot: neck.'),
}
for k, (blank, desc, motion) in H_SPECS.items():
    add('B', f'B_{k}', f'生圖/B/B_{k}_候選{{n}}.png', 2,
        [f'inputs/{blank}.png', PICK_H, f'inputs/現況_{k}.png', INP_DJ],
        card_prompt(SET_H, desc, bust=True),
        f'Same measures as A1. {motion}')

L_SPECS = {
    'L1': ('L1 COFFEE MUG, low-pay symbol. A chunky diner mug in warm amber #e7aa53 with a big round handle on the right, '
           'a chipped rim with one small chip, filled with black coffee seen at a slight angle from above, three flat '
           'paper-cream steam curls rising from it (each a simple S-shaped ribbon with ink edges, ending inside the '
           'field). Mug fills the lower 60% of the field, steam the upper part.',
           'idle: steam curls drift; act: mug hops. Steam must sit over plain ground (mesh-warped).'),
    'L2': ('L2 HEADPHONES, low-pay symbol. A pair of big over-ear studio headphones seen from the front, the headband '
           'arching over the top, two large round lavender #9d8fd6 ear cups with black cushions facing slightly toward '
           'us, steel sliders, a coiled black cable dropping from the left cup. Symmetric, plain cups, no logo.',
           'idle: cups flex from the crown; act: thump (bass hit). Pivot: headband crown.'),
    'L4': ('L4 CASSETTE TAPE, low-pay symbol. A cassette tape tilted about 12 degrees, signal green #b8d080 shell, a '
           'blank paper-cream label band (no writing), two EXACTLY circular black reel hubs with six teeth each visible '
           'through a clear window, five small screws, tape visible at the bottom edge.',
           'idle: hubs turn; act: tilt bounce. Hub centres measured for spin.'),
    'L5': ('L5 HIGH-TOP SNEAKER, low-pay symbol. A plain canvas high-top sneaker in red #c94c3c seen from the side, '
           'facing right, white rubber sole and toe cap, white laces tied in a loose bow with the ends hanging, the '
           'tongue sticking up. Generic: NO round ankle patch, NO stripes, NO logo, NO star.',
           'idle: lace ends swing; act: toe tap. Sole planted.'),
}
for k, (desc, motion) in L_SPECS.items():
    add('B', f'B_{k}', f'生圖/B/B_{k}_候選{{n}}.png', 2,
        ['inputs/空白卡_小圖_深靛底.png', PICK_L, f'inputs/現況_{k}.png', INP_DJ],
        card_prompt(SET_L, desc, bust=False),
        f'Same measures as A2; colours must differ across L1-L5 at 66 px greyscale too. {motion}')

add('B', 'B_P', '生圖/B/B_P_候選{n}.png', 2,
    ['inputs/空白卡_P_紫底.png', PICK_H, 'inputs/現況_P.png', INP_DJ],
    card_prompt(
        "INPUTS: (1) blank card = frame and violet ground to keep. (2) APPROVED H1 card = set drawing language and "
        "finish. (3) current P = the object idea (a signal pack). (4) approved cast = line language.",
        "P THE SIGNAL PACK, the value-carrying collector symbol (a number badge is printed on it by the game). A chunky "
        "portable transmitter battery case seen from the front: signal green #8fb04a body with rounded corners, "
        "yellow-and-black hazard stripe bands across the top and the bottom edge, two heavy steel latches, a carry "
        "handle on top, a short stubby antenna on the top right, a coiled black cable curling out on the left. "
        "The FRONT of the case is ONE big plain paper-cream plate, centred horizontally and vertically at 40% of the "
        "field height, a circle-friendly rounded square about 55% of the field width: keep it completely blank and "
        "flat (the value badge goes exactly there). Case fills 85% of the field width. Ground stays violet #5a4a8a.",
        bust=False),
    'Value badge (SackBadge, r = 0.25 cell at y = -0.1 cell) must sit on the blank plate: measure plate centre. '
    'Brightness between premiums and W. idle: cable flex + antenna wobble; act: hop.')

# object sheets (magenta), shared by both modes where noted
add('B', 'B_MG_lamps', '生圖/B/B_MG_吊燈.png', 1, ['選定/MG底圖.png', INP_DJ],
    '\n\n'.join([STYLE, QUALITY, KEY,
        "INPUTS: (1) the APPROVED main-game base plate = the room these lamps hang in (match its drawing and values). "
        "(2) approved cast = line language.",
        "Landscape 1672x941 sheet with THREE separate hanging industrial pendant lamps, side by side, each a complete "
        "object from the top hook ring down: a straight black cord (long, about 45% of the sheet height), a wide "
        "dark indigo enamel cone shade seen slightly from below, the bulb a flat pale cream #f3ead0 shape inside the "
        "shade rim. Same lamp design, three slightly different cord lengths. No light cone, no glow, no halo: the game "
        "draws the light.",
        FORBID]),
    'Pivot = top hook ring. Swing ±2.5°, 3.2-4.1 s, phase-offset; light wedge drawn in code under each, flickers.')

add('B', 'B_MG_deck', '生圖/B/B_MG_盤帶機與唱片.png', 1, ['選定/MG底圖.png', '選定/S.png', INP_DJ],
    '\n\n'.join([STYLE, QUALITY, KEY,
        "INPUTS: (1) APPROVED main-game base plate (shelf scale and values). (2) APPROVED S tape deck = design to echo "
        "in a plainer background version. (3) approved cast = line language.",
        "Landscape 1672x941 sheet with THREE separate objects: (a) a reel-to-reel tape deck body seen straight from the "
        "front, about 40% of the sheet width, quieter and less saturated than the S symbol, with its two reel spindles "
        "EMPTY (just two small black hub posts, no reels on them); (b) ONE single tape reel disc seen exactly face-on, "
        "an exact circle about 22% of the sheet height, indigo-grey #8294b6 with three round holes and a black hub, a "
        "band of brown tape wound on it; (c) ONE vinyl record seen exactly from above, an exact black circle about 30% "
        "of the sheet height with fine groove rings drawn as a few thin grey ink circles and a plain amber #e7aa53 "
        "centre label (blank, no text) with a small asymmetric white notch so the spin is visible.",
        FORBID]),
    'Reel disc reused x2 on the deck spindles (rotate; one slow, one fast, rewind bursts). Record spun and squashed '
    'into the turntable ellipse on the desk.')

add('B', 'B_MG_plants', '生圖/B/B_MG_盆栽.png', 1, ['選定/MG底圖.png', INP_DJ],
    '\n\n'.join([STYLE, QUALITY, KEY,
        "INPUTS: (1) APPROVED main-game base plate. (2) approved cast = line language.",
        "Landscape 1672x941 sheet with TWO separate potted plants: (a) a tall leafy rubber-plant style plant in a "
        "plain terracotta pot, about 75% of the sheet height, big simple leaves; (b) a small trailing pothos in a "
        "plain indigo pot, vines hanging down over the pot edge, about 40% of the sheet height. Leaves flat indigo-"
        "green (#4f6d5a) with one darker hard shadow step, kept quiet (background object).",
        FORBID]),
    'Pivot = pot rim. Sway 2.4-3.0 s, top leaves lag. Trailing vines swing separately (Claude cuts them).')

add('B', 'B_MG_sign', '生圖/B/B_MG_招牌燈箱.png', 1, ['選定/MG底圖.png', INP_DJ],
    '\n\n'.join([STYLE, QUALITY, KEY,
        "INPUTS: (1) APPROVED main-game base plate. (2) approved cast = line language.",
        "Landscape 1672x941 sheet with TWO copies of the SAME wall-mounted light box sign, identical shape and size "
        "(about 40% of the sheet width each), side by side: LEFT = unlit (dark indigo #22242c face, black ink frame, "
        "two wall brackets, a short cable), RIGHT = lit (same box, face flat signal green #b8d080 with a flat paler "
        "inner panel, no glow outside the box). The face is blank: NO letters (the game writes STATIC 89.4 FM / ON AIR).",
        FORBID]),
    'Replaces the code-drawn black box in StudioLife; the game writes the words. Unlit/lit swap = flicker on mode light.')

add('B', 'B_shared_pigeon_steam', '生圖/B/B_共用_鴿子與蒸氣.png', 1, ['inputs/現況_背景_MG.png', INP_DJ],
    '\n\n'.join([STYLE, QUALITY, KEY,
        "INPUTS: (1) current MG background (scale). (2) approved cast = line language.",
        "Landscape 1672x941 sheet. TOP ROW: the SAME city pigeon in THREE poses, all side view facing right, same size "
        "(about 25% of the sheet height): (a) standing, (b) mid-step with one foot raised and head forward, (c) "
        "pecking with the head down to the ground line. Grey-indigo body, iridescence as ONE flat green-violet neck "
        "shape, orange eye, pink feet. BOTTOM ROW: THREE separate paper-cream steam/smoke wisps of different sizes, "
        "each a soft-edged flat S-curl ribbon with a thin ink edge, no transparency painted in.",
        FORBID]),
    'Pigeon pose frames on the existing 16.2 s walk path (both modes). Steam reused for mug (MG) and roof vent (FG-A).')

add('B', 'B_MG_base_portrait', '生圖/B/B_MG底圖_直式.png', 1, ['選定/MG底圖.png', INP_DJ],
    '\n\n'.join([STYLE, QUALITY,
        "BACKGROUND PLATE, PORTRAIT: 941x1672 (tall), full-bleed, opaque. Big sharp flat value masses, no depth of "
        "field, no light rays, no dust motes.",
        "INPUTS: (1) the APPROVED main-game base plate = the same room, drawing and values. (2) approved cast.",
        "The same studio seen in a tall phone frame: the centre of the room only. Top 35%: back wall panels and pipes, "
        "ceiling edge at the very top. Middle 40% (a game board covers it): plain back wall. Bottom 25%: plank floor and "
        "the rug edge, a corner of a record crate at the far left edge. No lamps, no plants, no deck, no mug (separate "
        "moving objects).",
        FORBID]),
    'Portrait plate so phones are not a 2.4x blow-up of the landscape wall. Placement of moving objects per orient.')

FG_A = {
    'B_FGA_beacons_neon': ('生圖/B/B_FG屋頂_信號燈與霓虹.png',
        "Landscape 1672x941 sheet with: (a) ONE round red beacon lamp in a steel cage, unlit (dark red), and the SAME "
        "lamp lit (flat bright red #e2483a lens with one cream highlight shape, no glow), side by side, small (12% of "
        "sheet height each); (b) TWO different rooftop neon sign shapes for distant buildings, each drawn twice "
        "(unlit = dark tubes on a black frame; lit = the same tubes flat signal green #b8d080 or amber #e7aa53, no glow "
        "outside the tube): one a lightning-bolt arrow, one a five-point star. No letters.",
        'Beacon blink 1.2 s alternating; neon flicker (lit/unlit swap with stutter).'),
    'B_FGA_clouds_dish_bulbs': ('生圖/B/B_FG屋頂_雲衛星碟燈泡.png',
        "Landscape 1672x941 sheet with: (a) THREE separate flat night clouds of different lengths, two-tone indigo "
        "(#535e88 with a #6b78a6 top edge), simple scalloped comic shapes; (b) a satellite dish on a short mount, the "
        "DISH and the MOUNT drawn as two separate objects (dish 20% of sheet height); (c) ONE single string-light bulb "
        "unlit and the SAME bulb lit (flat amber #e7aa53), small, plus a short length of black cable.",
        'Clouds drift 40-70 s; dish swivels ±8° on its mount; bulbs strung in code along the parapet, twinkle.'),
}
for code, (out, desc, note) in FG_A.items():
    add('B', code, out, 1, ['選定/FG底圖.png', INP_HOST],
        '\n\n'.join([STYLE, QUALITY, KEY,
            "INPUTS: (1) the APPROVED free-game base plate (concept A rooftop) = scale, drawing and values. (2) approved "
            "cast = line language.", desc, FORBID]),
        'Only if Stone picks concept A. ' + note)

FG_B = {
    'B_FGB_onair_neon': ('生圖/B/B_FG直播間_燈箱與霓虹.png',
        "Landscape 1672x941 sheet with: (a) TWO copies of the SAME wide light box (about 45% of sheet width): unlit "
        "(dark red face) and lit (flat bright red #e2483a face with a flat paler inner panel, no glow outside the box), "
        "blank face, NO letters (the game writes ON AIR); (b) TWO different neon sign shapes for buildings outside the "
        "window, each drawn twice (unlit / lit signal green or amber, no glow outside the tube): a lightning-bolt arrow "
        "and a five-point star. No letters.",
        'ON AIR box pulse on the mode light; neon flicker outside the window.'),
    'B_FGB_rain_record': ('生圖/B/B_FG直播間_雨與唱片.png',
        "Landscape 1672x941 sheet with: (a) SIX separate short diagonal rain streaks on glass, flat pale indigo "
        "#b9c3e0 with a thin darker edge, different lengths; (b) THREE separate water droplets; (c) ONE vinyl record "
        "seen exactly from above (exact circle, black, a few thin grey groove rings, blank amber centre label with an "
        "asymmetric white notch).",
        'Rain streaks slide down the window (masked to the window rect); record spins on the desk.'),
}
for code, (out, desc, note) in FG_B.items():
    add('B', code, out, 1, ['選定/FG底圖.png', INP_HOST],
        '\n\n'.join([STYLE, QUALITY, KEY,
            "INPUTS: (1) the APPROVED free-game base plate (concept B booth) = scale, drawing and values. (2) approved "
            "cast = line language.", desc, FORBID]),
        'Only if Stone picks concept B. ' + note)

add('B', 'B_FG_base_portrait', '生圖/B/B_FG底圖_直式.png', 1, ['選定/FG底圖.png', INP_HOST],
    '\n\n'.join([STYLE, QUALITY,
        "BACKGROUND PLATE, PORTRAIT: 941x1672 (tall), full-bleed, opaque. Big sharp flat value masses, no depth of "
        "field, no light rays.",
        "INPUTS: (1) the APPROVED free-game base plate = the same place, drawing and values. (2) approved cast.",
        "The same rooftop (concept A, picked 2026-11-13) seen in a tall phone frame, centre only: the upper 35% "
        "shows the skyline and the moon, the middle 40% stays plain night sky (a game board covers it), the bottom "
        "25% the parapet and roof edge. Leave out every moving object (beacon lamps, neon signs, clouds, the "
        "satellite dish, string lights).",
        FORBID]),
    'Portrait plate for FG.')

manifest = {'order': '審核修正_20261113', 'review': ['The background is too static.',
                                                  'The symbols are not of satisfactory quality.'],
            'items': ITEMS}
(HERE / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding='utf-8')
a = [i for i in ITEMS if i['stage'] == 'A']
b = [i for i in ITEMS if i['stage'] == 'B']
print(f"stage A {len(a)} items / {sum(i['candidates'] for i in a)} images; "
      f"stage B {len(b)} items / {sum(i['candidates'] for i in b)} images (FG concept not picked counts both)")
