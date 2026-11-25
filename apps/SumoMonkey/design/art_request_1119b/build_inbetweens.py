"""Round 2 of the 2026-11-19 art order: the in-betweens of the four big cast moves.
Accepted keys (Claude, 11-19): candidate b of every chain, scale-normalised to the skeleton rest head;
key 1 and key 8 are the skeleton's own rest render. fg_salt drops key 6 (its throwing arm is the other
arm from key 5), so that action has 7 keys and 6 in-betweens. 27 images in all.
Runs frame_anim.py pairs per action, then writes each prompt with that pair's two poses spelt out."""
import subprocess, sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'art_request_1119'))
from build_prompts import STYLE, MG, FG
HERE = Path(__file__).resolve().parent
FR = HERE.parent / 'sumo_frames'
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'

REST = "standing in his boxing guard: knees a little bent, feet apart, both gloves up near the chin"
POSES = {
    'shiko': {
        'f1': REST,
        'f2': "sinking into a low squat, both gloves resting on top of the thighs, body leaning slightly forward",
        'f3': "weight shifted onto the planted foot on the LEFT of the image, the other foot about to lift, gloves on the thighs",
        'f4': "the leg on the right of the image lifted out to the side, knee bent, its foot at the height of the other knee",
        'f5': "the peak: the right-side leg raised high out to the side, nearly straight, foot above hip height, torso leaning hard over the planted leg",
        'f6': "the stomp: the raised foot slammed flat back on the ground, both knees deeply bent in a wide squat, mouth open shouting",
        'f7': "holding the deep wide squat after the stomp, chin up, gloves on the knees, mouth closed",
        'f8': REST,
    },
    'salt': {
        'f1': REST,
        'f2': "turning slightly back, the rear glove (on the left of the image) dipped down to the hip as if scooping salt, the front glove still up",
        'f3': "the rear glove brought up cupped in front of the belly, body coiling back",
        'f4': "the wind-up: the rear arm (left of the image) swung back and up behind the shoulder, chest open",
        'f5': "the throw: the SAME rear arm swept forward across the chest and up to the right, glove opening upward, the front glove in guard",
        'f6': "the follow-through: the SAME throwing arm extended high and forward to the right above head height, the other glove in guard",
        'f7': "settling: both gloves back up in guard at shoulder height, chin up, satisfied grin",
        'f8': REST,
    },
}
ACTIONS = {
    'mg_shiko': ('mg', 'shiko', 'f1,f2,f3,f4,f5,f6,f7,f8'),
    'mg_salt': ('mg', 'salt', 'f1,f2,f3,f4,f5,f6,f7,f8'),
    'fg_shiko': ('fg', 'shiko', 'f1,f2,f3,f4,f5,f6,f7,f8'),
    'fg_salt': ('fg', 'salt', 'f1,f2,f3,f4,f5,f7,f8'),
}
ACTION_NAME = {'shiko': 'shiko, the sumo ritual leg-raise and stomp', 'salt': 'the sumo ritual salt throw before a bout'}

TEMPLATE = ("Output: the same canvas size and layout as the input image.\n\n" + STYLE.replace('{', '{{').replace('}', '}}') + " "
    "The input image is a sheet with THREE equal {layout_words} on flat magenta. The {sides} each already contain one drawing "
    "of the same character; the {where} is EMPTY. These two drawings are two consecutive key frames of one hand-drawn animation "
    "(the {first} one comes first). TASK: draw ONE new figure in the empty {where}: the IN-BETWEEN frame, the pose EXACTLY "
    "HALFWAY between the two existing drawings. Every body part, both gloves and their salmon cuffs, the topknot and the "
    "mawashi belt must sit halfway between where they are in the two drawings; if a part does not move, it stays exactly where "
    "it is. Same character, same face, same fur, same line weight, same scale, same camera, and the same position inside its "
    "cell: the foot on the LEFT of the figure stays planted on the same ground line at the same place as in the other two "
    "cells. Do NOT change, redraw, move or restyle the two existing drawings: they must come back unchanged. Keep the "
    "background one uniform flat magenta #FF00FF. Salmon #C47D60 only on the glove cuffs, the topknot tie and the belt as in "
    "the two drawings. No labels, no numbers, no borders, no dividing lines, no motion lines, no salt, no dust, no trails, no "
    "blur, no effects.\n\n@@ACTION@@\n")

def main():
    tpl = HERE / '_template.txt'
    tpl.write_text(TEMPLATE.replace('{layout_words}', '{layout}').replace('{first}', '{layout}'), encoding='utf-8')
    for act, (cast, move, order) in ACTIONS.items():
        out = HERE / act
        r = subprocess.run([sys.executable, T, 'pairs', str(FR / act), '--order', order, '--out', str(out), '--template', str(tpl), '--name', f'{cast}{move[:2]}'],
                           capture_output=True, text=True, check=True)
        print(r.stdout.strip())
        keys = order.split(',')
        who = MG if cast == 'mg' else FG
        for p in sorted(out.glob('*.txt')):
            m = re.match(r'.+_(f\d)_(f\d)$', p.stem)
            a, b = m.group(1), m.group(2)
            ia, ib = keys.index(a) + 1, keys.index(b) + 1
            text = p.read_text(encoding='utf-8')
            cols = 'layout: cols' in text or 'columns' in text.split('\n')[2][:400]
            text = text.replace('THREE equal cols', 'THREE equal columns').replace('THREE equal rows', 'THREE equal rows')
            text = text.replace('(the cols one comes first)', '(the LEFT one comes first)').replace('(the rows one comes first)', '(the TOP one comes first)')
            action = (f"THE ACTION: {who}, performing {ACTION_NAME[move]}, in {len(keys)} drawings that start and end in the same "
                      f"boxing-guard pose. This sheet shows drawing {ia} ({POSES[move][a]}) and drawing {ib} ({POSES[move][b]}).")
            p.write_text(text.replace('@@ACTION@@', action), encoding='utf-8')
    tpl.unlink()

if __name__ == '__main__':
    main()
