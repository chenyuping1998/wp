# -*- coding: utf-8 -*-
"""frames/<who>_<move>/ -> static/assets/castSpine43/<who>/ss_<who>_<move>.{json,webp} (atlas order of castBigWin.ts:
rest, m_rest_f2, f2, ..., f7, m_f7_rest; scale 0.75 like the 11-19 big win so BIG_UNITS_PER_PX / BIG_ANCHOR hold).
A missing in-between is stood in for by the key before it (--placeholder), so the game can run before they arrive.

    /Applications/anaconda3/bin/python3 build_atlas.py [--placeholder] [--no-review] [dj_pump ...]
    /Applications/anaconda3/bin/python3 build_atlas.py --no-review dj_win_big host_win_big   (the 11-19 big win, re-cut
        12-15 after depink.py took the magenta out of its hair: frames in ../人物逐格_20261119/frames/<who>)
"""
import os, sys, shutil, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(os.path.dirname(HERE))
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
PY = '/Applications/anaconda3/bin/python3'
ORDER = ['rest', 'm_rest_f2', 'f2', 'm_f2_f3', 'f3', 'm_f3_f4', 'f4', 'm_f4_f5', 'f5', 'm_f5_f6', 'f6', 'm_f6_f7', 'f7', 'm_f7_rest']
placeholder = '--placeholder' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
# frame_anim.py atlas ends by calling the Claude animation review (B18b) on the cast folder. A placeholder never ships
# and an intermediate sheet is reviewed again with the last one: skip it there and run the review once at the end
# (python3 qc-hub/claude-review/pipeline.py after-render static-shift).
env = dict(os.environ, CLAUDE_REVIEW_PIPELINE_ACTIVE='1') if placeholder or '--no-review' in sys.argv else dict(os.environ)
for who in ('dj', 'host'):
    for move in ('pump', 'trigger', 'collect', 'win_big'):
        if (only and f'{who}_{move}' not in only) or (move == 'win_big' and not only):
            continue
        src = (os.path.join(os.path.dirname(HERE), '人物逐格_20261119', 'frames', who) if move == 'win_big'
               else os.path.join(HERE, 'frames', f'{who}_{move}'))
        missing = [n for n in ORDER if not os.path.exists(os.path.join(src, n + '.png'))]
        frames = src
        if missing:
            if not placeholder:
                raise SystemExit(f'{who}_{move}: missing {missing} (run with --placeholder to stand in keys)')
            frames = tempfile.mkdtemp(prefix=f'ss_{who}_{move}_')
            for f in os.listdir(src):
                shutil.copy(os.path.join(src, f), frames)
            for n in missing:
                prev = ORDER[ORDER.index(n) - 1]
                shutil.copy(os.path.join(frames, prev + '.png'), os.path.join(frames, n + '.png'))
            print(f'{who}_{move}: placeholder for {len(missing)} in-betweens')
        out = os.path.join(APP, 'static', 'assets', 'castSpine43', who)
        r = subprocess.run([PY, T, 'atlas', frames, '--order', ','.join(ORDER), '--action', f'ss_{who}_{move}',
                            '--out', out, '--scale', '0.75'], capture_output=True, text=True, env=env)
        print(r.stdout.strip() or r.stderr)
        if frames != src:
            shutil.rmtree(frames)
