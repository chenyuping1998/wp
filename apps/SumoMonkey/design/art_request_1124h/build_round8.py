"""Round 8 (Stone 2026-11-24 「好」 to one more drawing): the MG win pump's first step. Its first in-between
q_r__m_r_r1 came back almost at m_r_r1, so r -> q is ~2x every later step (the rear glove ~50 px against 10-25;
design/qa/review_1124b/pump_first_steps.jpg) and the move still jumps as it leaves the rest pose and as it returns.
One new drawing e_r__q (halfway between r and q_r__m_r_r1), two candidates. Same sheet tool and template as round 6.
Finalize: python3 finalize_round8.py <a|b>"""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
D = HERE.parent
sys.path.insert(0, str(D / 'art_request_1119')); sys.path.insert(0, str(D / 'art_request_1119b'))
from build_prompts import MG
import build_inbetweens as R2
FR = D / 'sumo_frames' / 'mg_pump'
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
NAME = 'mgpurqe'
out = HERE / 'pump_mg'
tpl = HERE / '_template.txt'
tpl.write_text(R2.TEMPLATE.replace('{layout_words}', '{layout}').replace('{first}', '{layout}'), encoding='utf-8')
subprocess.run([sys.executable, T, 'pairs', str(FR), '--order', 'r,q_r__m_r_r1', '--out', str(out), '--template', str(tpl),
                '--name', NAME], capture_output=True, text=True, check=True)
tpl.unlink()
pj = json.load(open(out / 'pairs.json'))
for p in pj['pairs'].values():
    p['mid'] = 'e_r__q'
json.dump(pj, open(out / 'pairs.json', 'w'), indent=1)
NOTE = ("\n\nIMPORTANT: the RIGHT drawing is already the first step of the move, and it came out a big step from the LEFT one. "
        "The new figure must sit EXACTLY HALFWAY between them, not close to the RIGHT one: the raised rear glove (the one held out "
        "at chest height in the LEFT drawing) comes only HALF of the way down toward where it is in the RIGHT drawing; the front "
        "glove by the chin moves only half of its way; the head turns and tilts only half of the way; the shoulders and the "
        "belly turn only half of the way. Same body size and proportions; both feet stay planted exactly where they are in both "
        "drawings.\n")
for p in sorted(out.glob('*.txt')):
    text = p.read_text(encoding='utf-8').replace('THREE equal cols', 'THREE equal columns')
    text = text.replace('(the cols one comes first)', '(the LEFT one comes first)')
    action = (f"THE ACTION: {MG}, performing a quick 'yosh!' fist pump after a good win. This sheet shows the rest pose (LEFT) "
              "and the first drawing of the move (RIGHT): the new one sits exactly halfway, a small step from each; limbs travel "
              "along smooth arcs and both feet stay planted exactly where they are.")
    p.write_text(text.replace('@@ACTION@@', action).rstrip() + NOTE, encoding='utf-8')
print(out, sorted(x.name for x in out.iterdir()))
