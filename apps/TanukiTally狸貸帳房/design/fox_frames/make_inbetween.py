"""帳房狐阿稻 in-between sheets (frame-animation step 4), 2026-12-05.

Places the game's drawings (export_fox.load: same scale and ground-line anchor as the game) on one canvas
(D:/stake-tmp/fox/aligned + frames.json), runs frame_anim.py pairs for idle_fidget, gaze and win_big
(7 gaps each -> 15 drawings), then writes each prompt with what that gap is.
Out: design/art-source-20261205/fox-oine/inbetween/<name>-input.png + <name>.txt
"""
import json, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from export_fox import load, pad  # noqa: E402

ALN = 'D:/stake-tmp/fox/aligned'
OUT = 'E:/stake/wp/apps/TanukiTally狸貸帳房/design/art-source-20261205/fox-oine/inbetween'
FA = 'E:/stake/wp/.claude/skills/frame-animation/scripts/frame_anim.py'
GEO = {'canvas': [900, 800], 'ground': 770, 'ax': 420, 'anchor': 'base_mid'}

MOVES = {
    'fidget': ('idle_fidget: she plays with the abacus at her waist while idle', ['rest'] + [f'fidget{i}' for i in range(2, 8)] + ['rest'], [
        'rest pose -> looks down at the abacus hanging at her waist',
        'looking down -> lifts the abacus with both hands to her belly',
        'holding the abacus -> first flick of a bead with the hand on the viewer\'s left',
        'first flick -> second flick',
        'second flick -> third flick with a smug squint',
        'smug squint -> hangs the abacus back at her waist',
        'hanging it back -> rest pose (arms back at her sides)',
    ]),
    'gaze': ('gaze: she points at the slot board on the viewer\'s left', ['rest'] + [f'gaze{i}' for i in range(2, 8)] + ['rest'], [
        'rest pose -> turns her head left toward the board, surprised small mouth',
        'head turned -> pulls the hand on the viewer\'s left back by her ear, body leaning back (anticipation)',
        'pulled back -> arm snapping out to point; this is the fastest gap: draw the arm about halfway out, body tipping forward',
        'pointing -> pointing held, mouth open in a cheer',
        'pointing -> pulls the hand back into a small fist by her chest',
        'fist by chest -> settling, arms coming down',
        'settling -> rest pose',
    ]),
    'win': ('win_big: the big-win jump', ['rest'] + [f'win{i}' for i in range(2, 9)], [
        'rest pose -> squatting low with fists by the chest (anticipation)',
        'squat -> takes off, legs stretching, arms swinging up',
        'take-off -> rising to the highest point, both arms up in a V, mouth wide open',
        'peak -> starting to fall, arms still up',
        'falling -> landing squashed low, knees bent wide',
        'landing squash -> bouncing back up to standing',
        'bounce -> standing cheer with both fists raised',
    ]),
    # 2026-12-06 (review "Poor animations"): the four clips still jumping key to key
    'react': ('react_small: a small happy reaction, feet stay on the ground', ['rest'] + [f'react{i}' for i in range(2, 8)] + ['rest'], [
        'rest pose -> body starting to squash down a little',
        "squashed down -> springing up, the fist on the viewer's left starting to rise",
        'springing up -> fist rising toward its highest point beside her head, tail lifting',
        'fist at the peak -> settling down, fist lowering, tail starting to swing',
        'settling -> a firm nod (head halfway down)',
        'nod -> straightening up',
        'straightening up -> rest pose',
    ]),
    'dud': ('gaze_dud: disappointed after a near miss', ['rest'] + [f'dud{i}' for i in range(2, 8)] + ['rest'], [
        'rest pose -> freezing, eyes opening wide',
        'eyes wide -> ears starting to droop',
        'ears drooping -> shoulders rising into a shrug, palms turning up, tail lowering',
        'shrug with palms up -> sighing, palms coming down, belly deflating',
        'sigh -> shaking her head (head halfway turned)',
        'head shake -> straightening up',
        'straightening up -> rest pose',
    ]),
    'loop': ('win_big_loop: cheering dance loop, arms raised the whole time, feet on the ground', [f'loop{i}' for i in range(1, 7)] + ['loop1'], [
        "centre -> swaying toward the viewer's left, tail swinging the other way",
        'swayed left -> coming back to centre',
        "centre -> swaying toward the viewer's right",
        'swayed right -> coming back to centre, shoulders starting a shimmy',
        'shimmy -> centre',
        'centre -> back to the first drawing of the loop (nearly the same pose: a very small step)',
    ]),
    'end': ('win_big_end: the end of the big win', [f'end{i}' for i in range(1, 6)] + ['rest'], [
        'arms raised -> arms halfway down',
        'arms coming down -> hands reaching for her belly',
        'patting her belly -> settling into a smug proud grin, mouth closing',
        'smug grin -> straightening up',
        'straightening up -> rest pose',
    ]),
}

STYLE = open('E:/stake/proposals/TanukiTally狸貸帳房/生圖單_狐狸逐格/40_gaze_1to4.txt', encoding='utf8').read()
STYLE = STYLE[:STYLE.index('LAYOUT:')].strip()

TEMPLATE = STYLE.replace('{', '{{').replace('}', '}}') + '''

IMAGE EDIT. The input image shows two neighbouring key drawings of the same fox, earlier one first, in the
{sides}; the {where} is empty magenta. Draw exactly ONE fox in the empty {where}: the pose exactly halfway
between the two. Every body part, the arms, paws, head turn, ears, the headscarf ends, the tail, the abacus
and the coin purse sit halfway between where they are in the two drawings; parts that do not move stay where
they are. Same face, same clothes, same line weight, same proportions, same camera, the same place in the
cell and the feet on the same ground line (for a jump, the height off the ground is halfway too).
Do not change, redraw or move the two drawings on the sides. Keep the background flat pure magenta #ff00ff.
No labels, frame numbers, borders, motion lines, blur or effects.

<<DESC>>

Negative: photorealistic, 3d render, cgi, airbrush, neon, lens flare, sparkle, star particles, text, letters, watermark, signature, purple clothing, extra limbs, different character, a second fox in the middle, ghosting, double exposure, grid lines.
'''


def main(only=None):
    os.makedirs(ALN, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    figs = {k: pad(v) for k, v in load().items()}
    for n, f in figs.items():
        c = Image.new('RGBA', tuple(GEO['canvas']), (0, 0, 0, 0))
        c.alpha_composite(f['img'], (round(GEO['ax'] - f['ax']), round(GEO['ground'] - f['ay'])))
        c.save(f'{ALN}/{n}.png')
    json.dump(GEO, open(f'{ALN}/frames.json', 'w'))
    pairs_path = f'{OUT}/pairs.json'
    manifest = json.load(open(pairs_path, encoding='utf8')) if only and os.path.exists(pairs_path) else {}
    for pre, (what, order, gaps) in MOVES.items():
        if only and pre not in only:
            continue
        keys = len(dict.fromkeys(order))
        closes = order[0] == order[-1] and order[0] != 'rest'
        names = [n for n in order]
        for i, (a_name, b_name) in enumerate(zip(names, names[1:])):
            A, B = Image.open(f'{ALN}/{a_name}.png'), Image.open(f'{ALN}/{b_name}.png')
            xa0, ya0, xa1, ya1 = A.getbbox()
            xb0, yb0, xb1, yb1 = B.getbbox()
            x0, y0 = max(0, min(xa0, xb0) - 30), max(0, min(ya0, yb0) - 30)
            x1, y1 = min(GEO['canvas'][0], max(xa1, xb1) + 30), min(GEO['canvas'][1], GEO['ground'] + 30)
            w, h = x1 - x0, y1 - y0
            # always three columns (the fox with her tail is wide; rows would draw her tiny)
            cell = (597, 1024)
            k = min(cell[0] / w, 0.86 * cell[1] / h)
            sw, sh = round(w * k), round(h * k)
            ox, oy = (cell[0] - sw) // 2, round(cell[1] * 0.94) - sh
            sheet = Image.new('RGBA', (1792, 1024), (255, 0, 255, 255))
            for col, f in ((0, A), (2, B)):
                sheet.alpha_composite(f.crop((x0, y0, x1, y1)).resize((sw, sh), Image.LANCZOS), (col * cell[0] + ox, oy))
            short = f'{pre}_m{i + 1}'
            sheet.convert('RGB').save(f'{OUT}/{short}-input.png')
            nxt = 1 if closes and i + 2 > keys else i + 2
            desc = (f'THIS MOVE: {what}. This is the in-between of key drawing {i + 1} and {nxt} of {keys}'
                    f'{" (the loop closes back to drawing 1)" if nxt == 1 else ""}: {gaps[i]}.')
            text = TEMPLATE.format(sides='left and right columns', where='MIDDLE column')
            head = f'Input image (edit this image): {short}-input.png\n'
            open(f'{OUT}/{short}.txt', 'w', encoding='utf8').write(head + text.replace('<<DESC>>', desc))
            manifest[short] = dict(a=a_name, b=b_name, gap=gaps[i], crop=[x0, y0, x1, y1], k=round(k, 5), ox=ox, oy=oy)
    json.dump(manifest, open(pairs_path, 'w', encoding='utf8'), indent=1, ensure_ascii=False)
    print(len(manifest), 'pairs in pairs.json ->', OUT)


if __name__ == '__main__':
    # python make_inbetween.py react dud loop end   (only those moves; pairs.json keeps the others)
    main(set(sys.argv[1:]) or None)
