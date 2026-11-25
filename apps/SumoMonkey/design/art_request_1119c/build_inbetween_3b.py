"""Round 3b (after 3a is accepted): the in-betweens on each side of the redrawn shiko peak, per cast:
m_f4_f5 (f4 -> new f5) and m_f5_f6 (new f5 -> f6). Same sheet and prompt as round 2 (build_inbetweens.py),
with drawing 5 described as the new upright, leg-UP peak. Needs sumo_frames/<cast>_shiko/f5_r3.png (3a, accepted).
Writes 3b_<cast>_shiko/<name>-input.png + .txt + pairs.json; cut writes m_f4_f5_r3 / m_f5_r3_f6 next to the frames."""
import subprocess, sys, re
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'art_request_1119b'))
sys.path.insert(0, str(HERE.parent / 'art_request_1119'))
import build_inbetweens as R2
from build_prompts import MG, FG
FR = HERE.parent / 'sumo_frames'
NEW_F5 = {
    'mg': "the peak: the right-side leg lifted HIGH, knee bent up to belly height, the foot raised to hip height with its sole turned toward the viewer, torso UPRIGHT over the planted foot",
    'fg': "the peak: the right-side knee lifted HIGH to chest height with the glove resting on top of it, the shin hanging straight down under the knee, torso upright",
}
def main():
    tpl = HERE / '_template.txt'
    tpl.write_text(R2.TEMPLATE.replace('{layout_words}', '{layout}').replace('{first}', '{layout}'), encoding='utf-8')
    for cast in ('mg', 'fg'):
        act = f'{cast}_shiko'; out = HERE / f'3b_{act}'
        if not (FR / act / 'f5_r3.png').exists():
            sys.exit(f'{act}: f5_r3.png missing (cut and accept 3a first)')
        r = subprocess.run([sys.executable, R2.T, 'pairs', str(FR / act), '--order', 'f4,f5_r3,f6', '--out', str(out),
                            '--template', str(tpl), '--name', f'{cast}sh_r3'], capture_output=True, text=True, check=True)
        print(r.stdout.strip())
        poses = dict(R2.POSES['shiko']); poses['f5_r3'] = NEW_F5[cast]
        idx = {'f4': 4, 'f5_r3': 5, 'f6': 6}
        who = MG if cast == 'mg' else FG
        for p in sorted(out.glob('*.txt')):
            m = re.match(r'.+_r3_(f\d(?:_r3)?)_(f\d(?:_r3)?)$', p.stem)
            a, b = m.group(1), m.group(2)
            text = p.read_text(encoding='utf-8')
            text = text.replace('THREE equal cols', 'THREE equal columns')
            text = text.replace('(the cols one comes first)', '(the LEFT one comes first)').replace('(the rows one comes first)', '(the TOP one comes first)')
            action = (f"THE ACTION: {who}, performing {R2.ACTION_NAME['shiko']}, in 8 drawings that start and end in the same "
                      f"boxing-guard pose. This sheet shows drawing {idx[a]} ({poses[a]}) and drawing {idx[b]} ({poses[b]}). "
                      "The in-between keeps the leg going UP and the torso upright: no part of it reaches further out to either "
                      "side than the two drawings do.")
            p.write_text(text.replace('@@ACTION@@', action), encoding='utf-8')
    tpl.unlink()

if __name__ == '__main__':
    main()
