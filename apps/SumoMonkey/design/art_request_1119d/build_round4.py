"""Round 4 of the 2026-11-19 art order (Stone 11-19 after front v25: 「好像有點卡」+「慶祝那些還是原本的動作有點不搭」):
  A. keys/     the new hand-drawn cheer moves, 2 keys per sheet like round 1 (k01..):
               big-win celebration loop  c1 crouch (anticipation) | c2 both gloves high, roaring
                                         c3 belly drum, rear glove hits | c4 belly drum, front glove hits
               2x-15x win reaction       r1 front glove pulled down to the hip | r2 front glove punched straight up
               (the rest pose before and after is the rig's own render, like the shiko and the salt)
  B. dbl_<action>/  one more in-between between EVERY two neighbouring drawings of the four moves in the game now
               (15 -> 29 drawings; FG salt 13 -> 25), so they play at about 20 drawings a second instead of 10.
Writes keys/<id>.txt (+ refs) and dbl_<action>/<name>-input.png + .txt + pairs.json (mid = q_<a>__<b>)."""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
R1 = HERE.parent / 'art_request_1119'
sys.path.insert(0, str(R1)); sys.path.insert(0, str(HERE.parent / 'art_request_1119b'))
from build_prompts import STYLE, MG, FG, FRAMES
import build_inbetweens as R2
FR = HERE.parent / 'sumo_frames'
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'

LIMITS = ("ROOM: both feet stay planted on the ground line exactly where they are in the reference (the foot on the LEFT of "
          "the image never moves); the gloves and elbows stay within the width of the reference standing pose plus at most "
          "half a head on either side; raised gloves go no higher than about one head-height above the top of the topknot.")
KEYS = {
    'cheer': ("a sumo victory celebration after a huge win (it loops while the win is shown)", [
        ("c1", "anticipation: knees bend into a slight crouch, both gloves pulled down beside the hips, head lowered, eager grin"),
        ("c2", "triumph: both gloves thrust straight up above the head in a V, chest out, head tilted back, mouth wide open "
               "roaring with joy"),
        ("c3", "belly drum: laughing, the rear glove (on the LEFT of the image) slapping the front of the belly, the front glove "
               "(right of the image) raised to shoulder height ready to strike next"),
        ("c4", "belly drum, the other beat: the front glove (right of the image) slapping the belly, the rear glove raised to "
               "shoulder height, still laughing"),
    ]),
    'pump': ("a quick 'yosh!' reaction to a good win", [
        ("r1", "wind-up: the front glove (on the RIGHT of the image) pulled down beside the hip, slight crouch, determined grin, "
               "the rear glove in guard at the chest"),
        ("r2", "the pump: the front glove punched straight up above the head, arm extended, the rear glove in guard at the chest, "
               "big confident grin"),
    ]),
}

def keys():
    out = HERE / 'keys'; out.mkdir(exist_ok=True)
    n = 0
    for cast, who in (('mg', MG), ('fg', FG)):
        for move, (name, poses) in KEYS.items():
            for (a, pa), (b, pb) in zip(poses[0::2], poses[1::2]):
                n += 1
                pid = f'k{n:02d}-{cast}-{move}-{a}{b}'
                body = (STYLE + f" Two key poses of a hand-drawn animation of {who}, performing {name}. The animation starts "
                        "and ends in exactly the reference pose. " + FRAMES + f" This sheet is key {a} (left column) and key "
                        f"{b} (right column). Key {a}: {pa}. Key {b}: {pb}. " + LIMITS)
                (out / f'{pid}.txt').write_text(f'畫布 1536x1024\n參考圖：/Users/stone/stake-engine/wp-banandit/apps/SumoMonkey/design/art_request_1119/inputs/cast_{cast}.png\n{body}\n', encoding='utf-8')
                print(pid)

ORDER = {a: None for a in ('mg_shiko', 'mg_salt', 'fg_shiko', 'fg_salt')}
def doubling():
    tpl = HERE / '_template.txt'
    tpl.write_text(R2.TEMPLATE.replace('{layout_words}', '{layout}').replace('{first}', '{layout}'), encoding='utf-8')
    meta = json.load(open(HERE.parents[1] / 'src/game/sumoFramesMeta.json'))
    for act in ORDER:
        cast, move = act.split('_'); order = meta[act]['order']; out = HERE / f'dbl_{act}'
        r = subprocess.run([sys.executable, T, 'pairs', str(FR / act), '--order', ','.join(order), '--out', str(out),
                            '--template', str(tpl), '--name', f'{cast}{move[:2]}q'], capture_output=True, text=True, check=True)
        pj = json.load(open(out / 'pairs.json'))
        for k, p in pj['pairs'].items():
            p['mid'] = f"q_{p['a']}__{p['b']}"
        json.dump(pj, open(out / 'pairs.json', 'w'), indent=1)
        who = MG if cast == 'mg' else FG
        N = len(order)
        for p in sorted(out.glob('*.txt')):
            name = p.stem; a, b = pj['pairs'][name]['a'], pj['pairs'][name]['b']
            ia = order.index(a) + 1
            text = p.read_text(encoding='utf-8')
            text = text.replace('THREE equal cols', 'THREE equal columns')
            text = text.replace('(the cols one comes first)', '(the LEFT one comes first)').replace('(the rows one comes first)', '(the TOP one comes first)')
            action = (f"THE ACTION: {who}, performing {R2.ACTION_NAME[move]}, drawn as {N} drawings that start and end in the "
                      f"same boxing-guard pose. This sheet shows drawings {ia} and {ia + 1}, two NEIGHBOURING drawings that are "
                      "already close to each other: the new one sits exactly halfway, a small step from each.")
            p.write_text(text.replace('@@ACTION@@', action), encoding='utf-8')
        print(act, len(pj['pairs']), 'in-betweens', r.stdout.count('\n'))
    tpl.unlink()

if __name__ == '__main__':
    keys(); doubling()
