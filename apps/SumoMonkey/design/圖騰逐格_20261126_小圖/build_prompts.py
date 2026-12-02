#!/usr/bin/env python3
"""Prompts for the royals' win act (Sumo Monkey, 2026-11-26): each hanging plaque twirls one full turn on its rope.
Faces are drawn BLANK (the game lays the shipped face, lettering included, back on: squashed to each drawing's face)."""
COMMON = """Canvas 1792x1024 px (keep the generator's native size if it differs; do not stretch or crop).
Reference image 1: ref-{key}.png (the approved symbol at REST, its face left blank on purpose).
{ref2}
Original Japanese manga ink illustration, matching the reference image exactly: nearly monochrome charcoal ink #282828 on ivory paper #efeadc, fine controlled hatching inside the shadows, confident uneven hand-inked contours (the outer contour about twice as heavy as the inner lines), tiny dry-brush nicks at a few edges, and muted salmon #b87b60 ONLY where the reference image has it (the rope{salmon_extra}). Absolutely no gradients, 3D render, airbrush, glow, bloom, lens flare, uniform grain or halftone, and no colours outside ink, ivory and salmon. No text, letters, numbers, brush strokes, handprints, logos or watermark anywhere: every face and back of the plaque is BLANK. No people. The object has no face, eyes or mouth.

LAYOUT: one wide image, canvas 1792x1024 px, showing the SAME object FOUR times side by side as four consecutive drawings of one hand-drawn animation, read left to right. Imagine the canvas divided into four equal vertical columns: one object per column, centred in its column, about 300 px wide at rest, all four at exactly the same scale and in the same proportions as the reference image, never touching each other, with at least 30 px of empty background between neighbours and at every canvas edge. The top of the rope loop sits at exactly the same height in every column, about 170 px below the top of the canvas. It is the same object in every drawing: identical shapes, colours, line weight and hatching as in the reference image; only the turn named under ACTION changes, by a clear but even step from one drawing to the next, like neighbouring key frames of film. No frame numbers, no labels, no dividing lines, no arrows, no motion lines, no speed lines, no impact stars, no dust, no added effects (the game adds them). BACKGROUND: one perfectly uniform flat magenta #FF00FF everywhere, no floor, no cast shadow, no gradient.

THE OBJECT (the same as in the reference image): {obj}

FIXED PART: the topmost hanging loop of the rope (above the {knot}) is IDENTICAL in every drawing and at exactly the same place, as if traced from the reference image. Everything below it turns as one stiff piece around the vertical line straight down from that loop; the plaque never swings sideways, never tilts and never bends: it only turns, like a sign spinning on its string. Its height never changes; only its visible width changes with the turn.

ACTION (the plaque spins one full turn on its rope; about 0.9 seconds, eight key drawings, ending exactly as it began). The plaque is a {thick}; when it is turned you see that thickness as a narrow ink-hatched strip along one side. DRAWING 1: exactly the rest state of the reference image (front, blank). DRAWING 2: turned about 45 degrees: the blank front narrowed to about 70 percent of its width, the board's thickness showing as a thin strip along its LEFT side, the {near_rope} following the turn. DRAWING 3: turned about 80 degrees: almost edge-on, the front only a sliver about 20 percent of its width beside the thickness strip. DRAWING 4: turned about 120 degrees: the BACK now showing, about 50 percent of its width, the thickness strip along its RIGHT side. DRAWING 5: turned 180 degrees: the back seen flat at full width: {back}; its outline is the mirror image of the front's. DRAWING 6: turned about 240 degrees: the back narrowing again, about 50 percent of its width, the thickness strip along its LEFT side. DRAWING 7: turned about 315 degrees: the blank front again, about 70 percent of its width, the thickness strip along its RIGHT side. DRAWING 8: exactly the rest state of the reference image again. This image shows drawings {span}.
"""
ITEMS = {
 'a': dict(name='a-ema-twirl', obj="a house-shaped wooden ema votive plaque: a five-sided board with a pointed roof edge capped by a thin raised roof strip, wood-grain hatching on its face, hung from a salmon twisted rope that is knotted onto the roof peak and rises into one loop.",
           knot='knot on the roof peak', near_rope='knot on the roof peak', thick='flat wooden board about one twelfth as thick as it is wide, with the roof strip standing out from it',
           back='plain wood with fine ink grain lines, the roof strip and the rope knot seen from behind', salmon_extra=''),
 'k': dict(name='k-board-twirl', obj="a rectangular paper-covered board with ragged ink edges and two curled corners (top left and bottom right), hung by a salmon twisted rope threaded through two small round holes near its top corners; the two rope ends meet in a knot above the board's centre and rise into one loop.",
           knot='knot above the board', near_rope='two rope strands from the knot to the holes', thick='board about one fifteenth as thick as it is wide',
           back='plain ivory paper with a few faint grain lines, the two holes and the rope strands seen from behind, the curled corners showing their undersides', salmon_extra=''),
 'q': dict(name='q-disc-twirl', obj="a round wooden disc plaque with salmon wood-grain lines, four small dark iron rivets near its rim, hung from a salmon-and-ivory striped twisted rope tied in a small bow at the top of the disc that rises into one loop.",
           knot='bow', near_rope='bow', thick='round wooden disc about one tenth as thick as it is wide, like a thick coin',
           back='plain round wood with salmon grain lines like the front and the four rivet ends', salmon_extra=' and the wood-grain lines'),
 'j': dict(name='j-tag-twirl', obj="a hexagonal ivory paper tag (pointed left and right ends) with ragged ink edges and a small folded-over top-left corner, hung from a salmon twisted rope through one small hole at its top centre, knotted just above the hole and rising into one loop.",
           knot='knot above the hole', near_rope='knot and the hole', thick='stiff card about one twentieth as thick as it is wide',
           back='plain ivory paper with a few faint fibre lines, the folded corner now on the top right showing its back', salmon_extra=''),
 't': dict(name='t-card-twirl', obj="a tall rectangular ivory paper card with ragged ink edges, hung by a salmon twisted rope threaded through two small round holes near its top corners and tied in a big bow at the card's top centre; above the bow the rope rises into one short loop.",
           knot='bow', near_rope='bow and the two rope ends in the holes', thick='stiff card about one twentieth as thick as it is wide',
           back='plain ivory paper with a few faint fibre lines, the bow and the two holes seen from behind', salmon_extra=''),
}
R2 = "Reference image 2: {prev} (the accepted drawings 1 to 4 of this same animation): keep shapes, colours, line weight and scale identical to it.\n"
rows = []
for key, it in ITEMS.items():
    for span, suffix in (('1 to 4', '1to4'), ('5 to 8', '5to8')):
        ref2 = '' if suffix == '1to4' else R2.format(prev=f"{it['name']}-1to4 (accepted)")
        txt = COMMON.format(key=key, ref2=ref2, span=span, **{k: v for k, v in it.items() if k != 'name'})
        open(f"{it['name']}-{suffix}.txt", 'w').write(txt)
    rows.append(f"| {it['name']}-1to4.txt | ref-{key}.png | 2 | 1792x1024 |")
open('items_1to4.md', 'w').write("| 提示詞 | 參考圖 | 候選 | 畫布 |\n|---|---|---|---|\n" + '\n'.join(rows) + '\n')
print(open('items_1to4.md').read())
