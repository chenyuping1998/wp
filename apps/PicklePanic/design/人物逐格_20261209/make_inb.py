# -*- coding: utf-8 -*-
"""In-between order for the four rare cast beats (Pickle Panic 2026-12-21; frame-animation.md §4).

    /Applications/anaconda3/bin/python3 make_inb.py            -> inb/<move>/*-input.png, *.txt, pairs.json; items_inb.md

Drawings 1 and 8 are the rig's own rest render (`r`, pitfall 11), so each move is r, f2 .. f7, r: seven pairs, one
in-between each. Uses frame_anim.py `pairs` (same sheet layout and the `cut` that reads it back) with one template per
move: the style block, the in-between task, and what this move's drawings are.
"""
import json
import os
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
FA = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
PY = '/Applications/anaconda3/bin/python3'

STYLE = ('Original rough American underground sci-fi diner comic, matching the two existing drawings exactly: thick uneven '
         'BRUSH ink outlines (outer contour about twice as thick as inner lines), broad flat black shadow wedges, a few dry-brush '
         'nicks, a few ink stipple dots. Flat opaque colours exactly as in the two existing drawings (pickle green with darker '
         'green warts, cream, tomato red, mustard yellow, ink black); absolutely no gradients, 3D render, bloom, glow, soft '
         'airbrush or halftone. Every character is a clearly mature adult (not a child, not a teenager).')

TASK = ('The input image is a sheet on flat magenta. The {sides} each already contain one drawing of the same character; the '
        '{where} is EMPTY. These two drawings are two consecutive key frames of one hand-drawn animation (the first one comes '
        'first). TASK: draw ONE new figure in the empty {where}: the IN-BETWEEN frame, the pose EXACTLY HALFWAY between the two '
        'existing drawings. Every body part, both hands, the face, the mouth, the eyebrows, the cap or bandana and the apron must '
        'sit halfway between where they are in the two drawings; if a part does not move, it stays exactly where it is. Every '
        'limb is one continuous, naturally tapering shape (no lump at the elbow, no stacked round balls, no sausage segments); '
        'the body stays as broad and muscular as in the two drawings. Same character, same face, same clothes and colours, the '
        'same warts in the same places, same line weight, same scale, same camera, and the same position inside its cell: both '
        'boots stay planted on the same ground line at the same place as in the other two cells. Do NOT change, redraw, move or '
        'restyle the two existing drawings: they must come back unchanged. Keep the background one uniform flat magenta #ff00ff. '
        'No text, no letters, no numbers, no labels, no borders, no dividing lines, no motion lines, no trails, no blur, no '
        'sparks, no stars, no effects, no props in the hands.')

MOVES = {
    'cook-bigwin': ('THE COOK, a mature pickle man with a black handlebar moustache, a white paper diner cap, a red neckerchief '
                    'and a cream apron, facing the viewer\'s left. This animation is his big-win cheer: r = standing at rest, '
                    'f2 = wind-up crouch with both fists low in front of his belly, f3 = rising with both fists at shoulder '
                    'height, f4 = both fists punched up overhead in a narrow V shouting, f5 = the cheer held a little lower, '
                    'f6 = the pump: fists dropped to just above his head, f7 = settling with arms at chest height.'),
    'cook-trigger': ('THE COOK, a mature pickle man with a black handlebar moustache, a white paper diner cap, a red neckerchief '
                     'and a cream apron, facing the viewer\'s left. This animation is his reaction when the free spins are '
                     'won: r = standing at rest, f2 = startled, eyes popping, one hand flung out, f3 = rubbing his hands '
                     'greedily, f4 = hands on hips, head thrown back in a huge laugh, f5 = laughing with his head dipped, '
                     'f6 = head thrown back laughing again, f7 = settling with a smug grin, one hand on his hip.'),
    'pepper-bigwin': ('THE PEPPER, a mature pickle woman with a red bandana bow on her head, a red sleeveless top and a cream '
                      'apron with red stripes, facing the viewer\'s left. This animation is her big-win cheer: r = standing at '
                      'rest, f2 = wind-up crouch with both fists low, f3 = rising with both fists at shoulder height, '
                      'f4 = both fists punched up overhead in a narrow V shouting, f5 = the cheer held a little lower, '
                      'f6 = the pump: fists dropped to just above her head, f7 = settling with hands at chest height.'),
    'pepper-levelup': ('THE PEPPER, a mature pickle woman with a red bandana bow on her head, a red sleeveless top and a cream '
                       'apron with red stripes, facing the viewer\'s left. This animation is her level-up flex: r = standing '
                       'at rest, f2 = winding up with one arm flexed and the other fist low, f3 = crouched, both fists pulled '
                       'in, f4 = one fist punched high overhead, the other hand on her hip, shouting, f5 = the fist pumped '
                       'down a little, f6 = the arm flexed beside her head, f7 = settling with one arm flexed at her shoulder.'),
}


def main():
    rows = []
    for move, action in MOVES.items():
        who = move.split('-')[0]
        fr = os.path.join(HERE, 'frames', move)
        R = json.load(open(os.path.join(HERE, 'frames', f'rest_{who}.json')))
        shutil.copy(os.path.join(HERE, 'frames', f'rest_{who}.png'), os.path.join(fr, 'r.png'))
        json.dump({'canvas': [R['W'], R['H']], 'ground': R['sole'], 'ax': int(round(R['mid'])), 'anchor': 'base_mid'},
                  open(os.path.join(fr, 'frames.json'), 'w'), indent=1)
        tmpl = os.path.join(HERE, 'inb', f'{move}.tmpl')
        os.makedirs(os.path.dirname(tmpl), exist_ok=True)
        text = STYLE + '\n\n' + TASK + '\n\nThis animation: ' + action.replace('{', '(').replace('}', ')') + \
            ' The two existing drawings in this image are {a} (first) and {b} (second).\n'
        open(tmpl, 'w', encoding='utf-8').write(text)
        out = os.path.join(HERE, 'inb', move)
        subprocess.run([PY, FA, 'pairs', fr, '--order', 'r,f2,f3,f4,f5,f6,f7,r', '--out', out, '--template', tmpl,
                        '--name', move.replace('-', '_')], check=True)
        pairs = json.load(open(os.path.join(out, 'pairs.json')))['pairs']
        for name in pairs:
            rows.append(f'| inb/{move}/{name}.txt | 1 | inb/{move}/{name}-input.png | 1792x1024 |')
    open(os.path.join(HERE, 'items_inb.md'), 'w', encoding='utf-8').write(
        '| 提示詞 | 候選 | 參考圖 | 畫布 |\n|---|---|---|---|\n' + '\n'.join(rows) + '\n')
    print(len(rows), 'items -> items_inb.md')


if __name__ == '__main__':
    main()
