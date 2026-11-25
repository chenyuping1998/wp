"""Round 3a of the 2026-11-19 art order (Stone 11-19: "重畫抬腿那幾張"): the shiko PEAK key (f5) redrawn for both
casts, because in the game the hand-drawn peak left the room the cast stands in:
  MG f5  torso leaned back so far that the back and elbow left the screen (24 px at 1440x900)
  FG f5  leg kicked out sideways so far that the foot went behind the big-win plaque
The sheet is [f4 | EMPTY | f6] (the neighbouring keys as accepted); the new figure is the peak between them in TIME,
held inside the horizontal room the neighbours use. Round 3b then redraws the in-betweens on each side of it.
Writes <cast>_shiko/<name>-input.png + <name>.txt + pairs.json (frame_anim.py cut reads it back)."""
import subprocess, sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'art_request_1119'))
from build_prompts import STYLE, MG, FG
HERE = Path(__file__).resolve().parent
FR = HERE.parent / 'sumo_frames'
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'

COMMON = ("Output: the same canvas size and layout as the input image.\n\n" + STYLE + " "
    "The input image is a sheet with THREE equal columns on flat magenta. The left and right columns each already contain one "
    "drawing of the same character; the MIDDLE column is EMPTY. They are drawing 4 (LEFT) and drawing 6 (RIGHT) of one hand-drawn "
    "animation of shiko, the sumo ritual leg-raise and stomp. TASK: draw ONE new figure in the empty MIDDLE column: drawing 5, "
    "the PEAK of the leg raise, which comes between them in time. Same character, same face, same fur, same line weight, same "
    "scale, same camera, and the same position inside its cell: the foot on the LEFT of the figure stays planted flat on the same "
    "ground line at the same place as in the other two cells. Do NOT change, redraw, move or restyle the two existing drawings: "
    "they must come back unchanged. Keep the background one uniform flat magenta #FF00FF. Salmon #C47D60 only on the glove cuffs, "
    "the topknot tie and the belt as in the two drawings. No labels, no numbers, no borders, no dividing lines, no motion lines, "
    "no dust, no trails, no blur, no effects.\n\n")
POSE = {
    'mg': (f"THE CHARACTER: {MG}. THE PEAK POSE: the leg on the RIGHT of the image lifted HIGH, its knee raised to belly height "
           "and bent, the foot higher than the hip with the sole turned outward and the toes up. The weight is over the planted "
           "left foot but the TORSO STAYS UPRIGHT: the head stays straight above the planted foot, the shoulders level; he does "
           "NOT lean back to the left. Both gloves rest on the thighs as in the left drawing, elbows close to the body. "
           "ROOM LIMITS, strictly: no part of the new figure (shoulder, elbow, glove, back) may reach further LEFT than the "
           "left-most point of the LEFT drawing, and the raised foot may reach no further RIGHT than the right-most point of the "
           "RIGHT drawing. The leg goes UP, not out."),
    'fg': (f"THE CHARACTER: {FG}. THE PEAK POSE: the leg on the RIGHT of the image lifted HIGH, the knee raised to chest height "
           "and bent, the shin close to vertical, the foot above the hip with the toes up. He does NOT kick the leg straight out "
           "sideways: the foot stays above the knee. Torso upright over the planted left foot, both gloves on the thighs as in the "
           "left drawing. ROOM LIMITS, strictly: no part of the new figure may reach further RIGHT than the right-most point of the "
           "LEFT drawing (its lifted knee), and no part may reach further LEFT than the left-most point of the LEFT drawing. "
           "The leg goes UP, not out."),
}

def sheet_cols(frames, a_name, b_name, out, name):
    from PIL import Image
    out.mkdir(parents=True, exist_ok=True)
    geo = json.load(open(frames / 'frames.json'))
    A = Image.open(frames / f'{a_name}.png'); B = Image.open(frames / f'{b_name}.png')
    xa0, ya0, xa1, ya1 = A.getbbox(); xb0, yb0, xb1, yb1 = B.getbbox()
    x0, y0 = max(0, min(xa0, xb0) - 30), max(0, min(ya0, yb0) - 160)   # head room for a raised foot
    x1, y1 = min(geo['canvas'][0], max(xa1, xb1) + 30), min(geo['canvas'][1], geo['ground'] + 30)
    w, h = x1 - x0, y1 - y0
    canvas, cell = (1792, 1024), (597, 1024)
    s = min(cell[0] / w, cell[1] / h); sw, sh = round(w * s), round(h * s)
    ox, oy = (cell[0] - sw) // 2, cell[1] - sh
    sheet = Image.new('RGBA', canvas, (255, 0, 255, 255))
    for k, f in ((0, A), (2, B)):
        sheet.alpha_composite(f.crop((x0, y0, x1, y1)).resize((sw, sh), Image.LANCZOS), (k * cell[0] + ox, oy))
    sheet.convert('RGB').save(out / f'{name}-input.png')
    json.dump({'frames': str(frames), 'pairs': {name: {'a': a_name, 'b': b_name, 'layout': 'cols', 'mid': 'f5_r3'}}}, open(out / 'pairs.json', 'w'), indent=1)
    print(name, 'cols, scale %.3f' % s)

def main():
    meta = {}
    for cast in ('mg', 'fg'):
        act = f'{cast}_shiko'; out = HERE / act
        name = f'{cast}sh_peak_f4_f6'
        sheet_cols(FR / act, 'f4', 'f6', out, name)
        text = f'Input image (edit this image): {name}-input.png\n' + COMMON + POSE[cast] + '\n'
        if json.load(open(out / 'pairs.json'))['pairs'][name]['layout'] == 'rows':
            # wide figures come stacked: the words follow the sheet
            for a, b in (('THREE equal columns', 'THREE equal rows'), ('The left and right columns', 'The top and bottom rows'),
                         ('the MIDDLE column is EMPTY', 'the MIDDLE row is EMPTY'), ('drawing 4 (LEFT) and drawing 6 (RIGHT)', 'drawing 4 (TOP) and drawing 6 (BOTTOM)'),
                         ('empty MIDDLE column', 'empty MIDDLE row'), ('LEFT drawing', 'TOP drawing'), ('RIGHT drawing', 'BOTTOM drawing'),
                         ('the other two cells', 'the other two rows'), ('inside its cell', 'inside its row')):
                text = text.replace(a, b)
        (out / f'{name}.txt').write_text(text, encoding='utf-8')
        print(act, 'ok')

if __name__ == '__main__':
    main()
