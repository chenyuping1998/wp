"""Stone 12-21 (AskUserQuestion, picture 決定_手繪逐格怎麼辦.jpg): the drawn moves are redrawn as "only the arms and the
face": Codex gets the rig's rest picture (the body to keep, exact size and place) and the old drawing of that frame
(the pose to copy) and redraws only the arms and the head on that body. Claude then keeps the rig's own body, legs
and apron (they never get redrawn: no boil, preflight A27) and takes only the arms and the head from the new image.

    /Applications/anaconda3/bin/python3 make_hf.py <items.md> <who>:<sheet>:<name>[:note] ...
writes inputs/rest_<who>.png, inputs/pose_<who>-<sheet>-<name>.png, prompts/<who>-<sheet>-<name>.txt, the items table,
and inputs/xform_<who>.json (input canvas px = (frames px - (ox, sole)) * s + (cx, feet)).
"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
UP = os.path.dirname(HERE)
sys.path.insert(0, UP)
from compose_held import tone  # noqa: E402
from held_puppet import GROUPS, fit, group, move  # noqa: E402

FR = os.path.join(UP, 'frames')
W, H = 1024, 1536
FEET, HT = 0.93, 0.58          # soles at 93 % of the canvas height, standing height 58 % (room above for raised arms)
MAG = (255, 0, 255, 255)


def xform(who):
    R = json.load(open(os.path.join(FR, f'rest_{who}.json')))
    s = HT * H / R['rest_h']
    return dict(s=s, ox=R['ox'], sole=R['sole'], cx=W / 2, feet=FEET * H)


def place(img, X):
    """frames-canvas RGBA -> input canvas on magenta"""
    w, h = img.size
    im = img.resize((round(w * X['s']), round(h * X['s'])), Image.LANCZOS)
    x0 = round(X['cx'] - X['ox'] * X['s'])
    y0 = round(X['feet'] - X['sole'] * X['s'])
    c = Image.new('RGBA', (W, H), MAG)
    c.alpha_composite(im, (x0, y0)) if x0 >= 0 and y0 >= 0 else c.paste(im, (x0, y0), im)
    return c.convert('RGB')


def paras(who, sheet):
    s = open(os.path.join(UP, 'prompts', f'{who}-{sheet}-1to4.txt')).read().split('\n\n')
    style = s[1]
    char = [p for p in s if p.startswith('THE ')][0]
    joints = [p for p in s if p.startswith('NATURAL JOINTS')][0]
    donot = [p for p in s if p.startswith('Do not add')][0]
    char = char.replace('(the same character as in the reference image, which shows his rest pose)', '(the character of reference image 1)')
    char = char.replace('(the same character as in the reference image, which shows her rest pose)', '(the character of reference image 1)')
    char = re.sub(r'exactly as in the reference', 'exactly as in reference image 1', char)
    char = re.sub(r'In the reference both arms hang[^.]*\.', 'In reference image 1 both arms hang at the sides.', char)
    return style, char, joints, donot


def prompt(who, sheet, name, note):
    style, char, joints, donot = paras(who, sheet)
    he = 'he' if who == 'cook' else 'she'
    his = 'his' if who == 'cook' else 'her'
    head_bits = 'face, expression, moustache, eyebrows and paper cap' if who == 'cook' else 'face, expression, eyelashes and bandana bow'
    keep = ('the torso with its warts and shadow wedges in the same places, the red neckerchief, the cream apron with the '
            'same folds and its bow on the viewer\'s RIGHT hip, the green legs, the white socks and the mustard-yellow boots'
            if who == 'cook' else
            'the torso with its warts and shadow wedges in the same places, the red sleeveless top, the cream apron with its '
            'red stripes and the same folds, the green legs, the white socks and the red boots')
    return f"""Canvas {W}x{H} px, portrait (keep the generator's native size if it differs; do not stretch or crop).
Reference image 1: rest_{who}.png = THE BODY TO KEEP: the approved character in {his} rest pose, at the exact size and the exact place on the canvas that {he} must have in the new image.
Reference image 2: pose_{who}-{sheet}-{name}.png = THE POSE TO COPY: an earlier, rougher drawing of this frame of the animation. Copy ONLY its arm pose, its head tilt and its facial expression from it; nothing else.

{style}

The new image must look traced from reference image 1 wherever the body does not move: the same line weight, the same flat colours, the same warts and shadow wedges in the same places. Do not add hatching, texture, highlights or detail lines that reference image 1 does not have.

TASK: redraw reference image 1 as ONE new image of the same single character, at exactly the same size and the same position on the canvas (the boots on exactly the same spot, the same standing height), changing ONLY:
- both arms, from the shoulder to the fingertips: into the arm pose of reference image 2;
- the head ({head_bits}): into the head tilt and the expression of reference image 2.
EVERYTHING ELSE STAYS EXACTLY AS IN REFERENCE IMAGE 1, as if traced: {keep}: same shapes, same outlines, same place. Do not move, lean, turn, crouch, squash or stretch the body; do not move the legs or the feet. Where an arm no longer covers the body, draw the body there as it continues (its outline runs on smoothly). The arms join the shoulders of THIS body and keep the thickness, the length and the muscle shape of the arms in reference image 1 (reference image 2 drew them at a slightly different size: follow image 1). The head sits on the neck of THIS body, the neckerchief stays where it is.

{char}

THIS FRAME: {note}

{joints}

{donot}

One figure only, centred as in reference image 1, nothing cut off by the canvas edge. No frame numbers, labels, borders, arrows, motion lines, sound-effect lettering, sweat drops, stars, glow or effects of any kind. BACKGROUND: one perfectly uniform flat magenta #ff00ff everywhere, no floor, no cast shadow, no gradient.
"""


def main():
    items_path = sys.argv[1]
    rows = []
    os.makedirs(os.path.join(HERE, 'inputs'), exist_ok=True)
    os.makedirs(os.path.join(HERE, 'prompts'), exist_ok=True)
    G, X, REST = {}, {}, {}
    for spec in sys.argv[2:]:
        who, sheet, name, note = (spec.split(':', 3) + [''])[:4]
        if who not in X:
            X[who] = xform(who)
            json.dump(X[who], open(os.path.join(HERE, 'inputs', f'xform_{who}.json'), 'w'), indent=1)
            REST[who] = Image.open(os.path.join(FR, f'rest_{who}.png')).convert('RGBA')
            place(REST[who], X[who]).save(os.path.join(HERE, 'inputs', f'rest_{who}.png'))
            G[who] = {g: group(who, g) for g in GROUPS}
        R = json.load(open(os.path.join(FR, f'rest_{who}.json')))
        D = np.asarray(tone(Image.open(os.path.join(FR, f'{who}-{sheet}', name + '.png')).convert('RGBA'), REST[who]))
        trunk, arms, head = G[who]['trunk'], G[who]['arms'], G[who]['head']
        import cv2
        ta = trunk[..., 3] > 128
        vis = ta & ~(arms[..., 3] > 40) & ~(head[..., 3] > 40)
        vis = cv2.erode(vis.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))) > 0
        ys = np.where(ta.any(1))[0]
        waist = (float(R['ox']), float(ys.max() - 170))
        th, dx, dy = fit(D, trunk, vis, waist)
        Dp = Image.fromarray(move(D, th, dx, dy, waist))
        stem = f'{who}-{sheet}-{name}'
        place(Dp, X[who]).save(os.path.join(HERE, 'inputs', f'pose_{stem}.png'))
        open(os.path.join(HERE, 'prompts', stem + '.txt'), 'w').write(prompt(who, sheet, name, note))
        rows.append(f'| prompts/{stem}.txt | 2 | rest_{who}.png, pose_{stem}.png | {W}x{H} |')
        print(stem, 'fit', th, dx, dy, flush=True)
    open(items_path, 'w').write('| 提示詞 | 候選 | 參考圖 | 畫布 |\n|---|---|---|---|\n' + '\n'.join(rows) + '\n')


if __name__ == '__main__':
    main()
