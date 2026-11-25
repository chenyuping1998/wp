"""Writes prompts/<id>.txt for the 2026-11-19 review art order.
Line 1 = canvas, line 2 = reference images, the rest = the prompt (pasted verbatim by Codex).
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'prompts'
OUT.mkdir(exist_ok=True)

STYLE = (
    "Original Japanese manga ink illustration on ivory paper, exactly matching the medium of the reference images: "
    "crisp black ink contours with varied line weight (outer contour heavier than inner lines), fine controlled hatching "
    "and cross-hatching for shading, sparse dry-brush texture. Nearly monochrome: ink #282828 on ivory paper #EFEADC with "
    "light paper fold #E4E0D4; muted salmon #C47D60 only where stated. Flat opaque planes and hatching only: absolutely no "
    "gradients, airbrush, soft shading, 3D render, glow, bloom, lens flare, gold, purple or neon. No text, letters, numbers, "
    "logos, signatures or watermark anywhere unless this prompt explicitly asks for specific words. Every person and "
    "character is an adult."
)
MAGENTA = (
    "Background: ONE flat pure magenta #FF00FF everywhere outside the objects (no shadow, no floor, no texture, no gradient "
    "on the magenta). Keep at least 40 px of magenta around every object; objects never touch each other or the canvas "
    "edge. Do not draw cast shadows."
)

MG = ("the bulky smirking veteran monkey sumo wrestler of reference cast_mg.png: black hatched fur, ivory face, chest and big "
      "round belly, small dark topknot with a salmon tie, salmon mawashi belt, two ivory boxing gloves with salmon cuffs, "
      "barefoot with ivory feet; adult, heavy and powerful")
FG = ("the leaner toothy rising-champion monkey sumo wrestler (a grown adult in his late twenties) of reference cast_fg.png: black hatched fur, light skin-tone face "
      "and chest with defined muscles, tall spiky topknot with a salmon tie, ivory mawashi belt with a short salmon knot at the "
      "front, two ivory boxing gloves with salmon cuffs, barefoot; adult, muscular")

FRAMES = (
    "Layout: the canvas is split into 2 equal vertical columns; one full figure per column, centred, the two figures never "
    "touching each other or the canvas edge. Both figures at exactly the same scale and the same fixed camera, head to toe; "
    "feet on the same ground line at 92% of the canvas height; at rest the figure would stand about 70% of the canvas height. "
    "Same face, same body proportions, same gloves, belt and topknot as the reference, facing three-quarter to the right "
    "exactly like the reference. Only the pose changes. No frame numbers, labels, borders, divider lines, motion lines, "
    "speed lines, dust, salt or effects (the game adds them). " + MAGENTA
)


def write(pid, canvas, refs, body):
    (OUT / f'{pid}.txt').write_text(f'畫布 {canvas}\n參考圖：{refs}\n{body}\n', encoding='utf-8')


# ---------- B: background (moving objects + plates) ----------
write('b1-mg-clean-plate', '1920x1080', 'inputs/plate_mg_1920.png',
      STYLE + " Edit the reference image. Remove ONLY: (1) the two big hanging tassels at the left and right roof corners "
      "(keep the rope knots they hang from), (2) every hanging paper lantern on both balconies. Paint the wooden beams, "
      "curtains and balcony behind them as they naturally continue. Keep everything else exactly the same: composition, "
      "camera, perspective, line work, the crowd, the trees, the dohyo ring and the large clean paper wall in the middle. "
      "Do not add any new object. Full-bleed scene, no magenta.")

write('b2-fg-plate', '1920x1080', 'inputs/plate_fg_1920.png, b1 結果',
      STYLE + " The same sumo arena, same camera, composition and perspective as the reference, decorated for the "
      "championship final so it is clearly a different occasion: a deep salmon #C47D60 curtain (mizuhiki-maku) hangs along "
      "the main roof beam at the top with flat ivory crest discs (plain circles, no symbols); both balcony rails are wrapped "
      "in vertical salmon-and-ivory striped bunting; the spectators are standing. NO roof-corner tassels and NO paper "
      "lanterns (they are added separately). The large clean ivory paper wall in the middle stays empty and plain. The "
      "right third of the image (where a wrestler stands in front) stays light and calm: no large dark shapes there. "
      "Full-bleed scene, no magenta.")

write('b3-tassels', '1024x1024', 'inputs/ctx_tassel.png',
      STYLE + " Two separate big ceremonial roof-corner tassels (fusa) of a sumo arena roof, like the one inside the magenta "
      "box of the reference, side by side: LEFT tassel ivory with ink hatching exactly like the reference, RIGHT tassel "
      "salmon #C47D60 with ink hatching. Each hangs straight down from a short twisted rope end with a knot at the top (the "
      "hanging point), thick bundled cord head, long fringe of strands ending in a dark band. Each tassel about 75% of the "
      "canvas height. " + MAGENTA)

write('b4-lanterns', '1536x1024', 'inputs/ctx_lanterns.png',
      STYLE + " Seven separate paper lanterns (chochin) like the ones in the magenta box of the reference, in one row with "
      "clear gaps, sizes decreasing slightly from left to right (perspective): salmon #C47D60 paper with ink rib lines and "
      "light hatching, black lacquer top and bottom caps, a short cord and hook at the top of each (the hanging point). "
      "Hanging straight, no glow. " + MAGENTA)

write('b5-crowd', '1536x1024', 'inputs/ctx_crowd.png',
      STYLE + " A sheet of 12 separate small spectators seen waist-up, drawn exactly like the crowd in the magenta box of the "
      "reference (same tiny scale feel, ink silhouettes with a few ivory highlights, light hatching), arranged in 3 rows of 4 "
      "with clear gaps: row 1 = four spectators each raising a round uchiwa paper fan (ivory fan with a salmon disc); row 2 = "
      "four spectators each waving a small ivory towel overhead; row 3 = four spectators cheering with both arms raised. "
      "All adults, facing toward the right, each figure cut off flat at the waist. " + MAGENTA)

write('b6-nobori', '1024x1536', 'inputs/ctx_nobori.png',
      STYLE + " Two separate tall nobori banners side by side, each on its own vertical bamboo pole with a short crossbar at "
      "the top; the cloth hangs straight down from the crossbar along the pole, about 1/5 of the canvas width and 85% of the "
      "canvas height. LEFT banner salmon #C47D60 cloth with one plain ivory circle crest near the top; RIGHT banner ivory "
      "cloth with a salmon border and one plain ink circle crest. NO writing or characters on the cloth at all. Cloth hangs "
      "still and flat (no wind folds). " + MAGENTA)

write('b7-shide', '1536x1024', 'inputs/ctx_shide.png',
      STYLE + " Separate parts of a sacred rope garland, like the top of the reference: across the upper third, one horizontal "
      "twisted straw rope (shimenawa) about 1300 px long, slightly sagging; below it, NOT attached, six separate white zigzag "
      "paper streamers (shide), each about 150 px tall, in one row with gaps, each with a small tab at its top (the hanging "
      "point). " + MAGENTA)

write('b8-sparrows', '1536x1024', 'inputs/ctx_roofbeam.png',
      STYLE + " Six separate poses of the SAME small sparrow, drawn in ink with ivory belly and light hatching, side view "
      "facing right, each about 160 px long, in 2 rows of 3 with gaps: 1 perched still, 2 crouched about to hop, 3 pecking "
      "with head down, 4 taking off with wings raised high, 5 flying with wings swept down, 6 gliding with wings spread "
      "flat. " + MAGENTA)

PORTRAIT = (
    " Redraw this sumo arena as a tall vertical scene for a phone screen, same style, same materials and same occasion as "
    "the reference plate. Use inputs/guide_portrait.png as the layout: everything magenta in the guide must be plain, calm "
    "ivory paper wall or plain dohyo clay floor with no objects and no strong lines (the game covers those areas). Top: the "
    "hanging roof with beams and rope knots across the full width (no tassels and no lanterns, they are added separately). "
    "Left and right edges between the roof and the floor: the spectator balconies with crowds, seen in steep perspective. "
    "Bottom: the dohyo clay floor and the straw-bale ring. The top 90 px stays calm (a clock and a logo sit there). "
    "Full-bleed scene, no magenta.")
write('b9-mg-portrait-plate', '1080x1920', 'inputs/plate_mg_1920.png, inputs/guide_portrait.png, b1 結果',
      STYLE + PORTRAIT)
write('b10-fg-portrait-plate', '1080x1920', 'inputs/plate_fg_1920.png, inputs/guide_portrait.png, b2 結果',
      STYLE + PORTRAIT + " This is the championship-final version: the salmon roof curtain with ivory crest discs and the "
      "striped balcony bunting of b2.")

# ---------- W/C: win plaques and feature cards ----------
PLAQUE = (
    " A big-win celebration plaque for a sumo slot game, centred on a 1600x900 canvas, the whole object about 90% of the "
    "canvas width. Use inputs/ref_plaque_size.png as the layout: the ivory rectangle in the guide (x 330-1270, y 470-700) "
    "must be one completely clean flat ivory #EFEADC well with a thin ink border, nothing inside it (the game writes the "
    "win amount there). The words, in bold hand-brushed capital letters (ink #282828 with a thin ivory edge), sit on the "
    "board ABOVE the well, spelled exactly as given, nothing else written anywhere. Match the materials of "
    "inputs/ref_style.png (hinoki wood with ink grain, twisted straw rope, salmon cord). " + MAGENTA)
TIERS = {
    'w1-win-big': ('BIG WIN', "A hinoki wood signboard hung by two salmon cords from a short wooden beam."),
    'w2-win-super': ('SUPER WIN', "The same hinoki signboard, now with two crossed gunbai referee fans behind it and white "
                     "zigzag paper streamers hanging from its top corners."),
    'w3-win-mega': ('MEGA WIN', "A larger signboard framed by a ring of twisted straw-bale rope like the dohyo ring, a "
                    "shimenawa rope with paper streamers along its top, salmon tassels hanging at both sides."),
    'w4-win-epic': ('EPIC WIN', "A grand ceremonial signboard under a small hanging tsuri-yane shrine roof with four "
                    "hanging tassels (two ivory, two salmon), flat ivory salt-splash shapes bursting out behind it."),
    'w5-win-max': ('MAX WIN', "The most ornate: the champion's tall trophy cup (like the trophy symbol in ref_style.png) "
                   "rising above the signboard, crossed gunbai fans, straw rope and salmon tassels, and a salmon "
                   "ceremonial apron (kesho-mawashi) draped down both sides."),
}
for pid, (words, look) in TIERS.items():
    write(pid, '1600x900', 'inputs/ref_style.png, inputs/ref_plaque_size.png',
          STYLE + PLAQUE + f' Object: {look} Words: "{words}".')

CARD = (
    " A feature announcement card for a sumo slot game on a 1600x1000 canvas, the object about 90% of the canvas width. "
    "Match the materials of inputs/ref_style.png (hinoki wood with ink grain, twisted straw rope, salmon cord). The words, "
    "in bold hand-brushed capital letters (ink #282828 with a thin ivory edge), sit along the top of the card, spelled "
    "exactly as given, nothing else written anywhere. Below the words, one completely clean flat ivory #EFEADC well with a "
    "thin ink border, about 800 x 300 px, centred, nothing inside it (the game writes numbers and lines of text there). "
    + MAGENTA)
write('c1-fg-intro', '1600x1000', 'inputs/ref_style.png',
      STYLE + CARD + ' Object: a wide wooden tournament board (banzuke style) hanging from two straw ropes, paper streamers '
      'at its top corners. Words: "FREE SPINS".')
write('c2-fg-total', '1600x1000', 'inputs/ref_style.png, c1 結果',
      STYLE + CARD + ' Object: the same board family as c1, with crossed gunbai fans behind its top corners. Words: '
      '"TOTAL WIN".')
write('c3-dosukoi', '1600x1000', 'inputs/ref_style.png, c1 結果',
      STYLE + CARD + ' Object: a big ivory paper banner card with a salmon border, flat ivory salt-splash shapes bursting '
      'from behind it, the words brushed large and energetic. Words: "DOSUKOI!".')
write('c4-win-tag', '1536x1024', 'inputs/ref_style.png',
      STYLE + " A small horizontal hinoki wooden name tag (nafuda), about 1200 x 400 px, centred: a rope hole at the left end "
      "with a short salmon cord, ink wood grain only along its border, the face of the tag a clean flat light-wood/ivory area "
      "with nothing written on it (the game writes the win amount there). " + MAGENTA)

# ---------- K: cast keyframes (frame animation; key 1 and key 8 are the rig's own rest pose) ----------
ACTIONS = {
    'shiko': {
        'name': 'shiko (the sumo leg-raise and stomp)',
        'keys': {
            2: "sinking lower: knees bend more, both gloves move down to rest on top of the thighs, body leans slightly forward",
            3: "weight shifts onto the foot on the LEFT of the image (it stays planted the whole time), the foot on the right "
               "of the image is about to lift, torso tilting toward the left leg, gloves still on the thighs",
            4: "the leg on the right of the image lifts out to the side, knee bent, its foot at the height of the other "
               "knee, torso leaning over the planted left leg",
            5: "peak: the right-side leg raised high out to the side, nearly straight, foot above hip height, torso leaning "
               "hard over the planted leg, fierce face",
            6: "impact: the raised foot slammed back down flat on the ground at its original place, both knees deeply "
               "bent in a wide squat, torso upright, gloves pressing on the knees, mouth open shouting",
            7: "holding low after the stomp: deep wide squat, chin up, glaring forward to the right, gloves on the knees",
        },
    },
    'salt': {
        'name': 'salt throw (the pre-bout purification toss, done with a boxing glove)',
        'keys': {
            2: "turning slightly back to the left, the rear glove (the one on the left of the image) dips down to the hip "
               "as if scooping, front glove still up in guard",
            3: "the rear glove comes up cupped in front of the belly, body coiling back, eyes on the glove",
            4: "wind-up: the rear arm swings back and up behind the shoulder, chest opening, weight on the back foot",
            5: "the throw: the arm sweeps forward and up toward the right, glove opening upward, body rotating into it",
            6: "follow-through: the throwing arm extended high and forward to the right above head height, other glove in "
               "guard, proud face",
            7: "settling: the arm coming back down to shoulder height, chin up, satisfied grin, both feet planted",
        },
    },
}
n = 0
for cast, who in (('mg', MG), ('fg', FG)):
    for act, spec in ACTIONS.items():
        for a, b in ((2, 3), (4, 5), (6, 7)):
            n += 1
            pid = f'k{n:02d}-{cast}-{act}-{a}{b}'
            body = (STYLE + f" Two key poses of a hand-drawn animation of {who}, performing {spec['name']}. The animation "
                    f"starts and ends in exactly the reference pose (key 1 and key 8). " + FRAMES +
                    f" This sheet is key {a} (left column) and key {b} (right column). Key {a}: {spec['keys'][a]}. "
                    f"Key {b}: {spec['keys'][b]}. Both feet stay planted on the ground line except where stated; the foot "
                    "on the LEFT of the image never moves.")
            refs = f'inputs/cast_{cast}.png' + ('' if a == 2 else f'、前一張 k{n-1:02d} 結果')
            write(pid, '1536x1024', refs, body)

print(sorted(p.name for p in OUT.iterdir()))
