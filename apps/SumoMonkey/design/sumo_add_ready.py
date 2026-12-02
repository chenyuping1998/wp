#!/usr/bin/env python3
"""Add the 'ready' clip to the game rigs: the rikishi drops into a crouch as the reels start (review 2026-11-26,
"Character animations could be improved": by the maths 71% of base spins are dead and he showed only the idle on them;
Stone picked 「用工具做新的蹲低」).

    /Applications/anaconda3/bin/python3 design/sumo_add_ready.py            # both casts, in place
    /Applications/anaconda3/bin/python3 design/sumo_add_ready.py --check    # only report whether the rigs carry it

Built the way the kit builds its jump crouch (spine-motion src/presets.ts 'jump'): root down by DEPTH, both foot IK
targets up by the same amount so the soles stay planted and the knees bend; the chest compresses a little, leans toward
the board, and the gloves draw in to the chin. Never leaves the ground (house-rules: per-spin reactions keep the feet
down). The other six clips are untouched: this only writes animations.ready. sumo_generate_motion.ts runs it after
the kit and the shoulder skin, so a regeneration keeps it.

Two clips (2026-11-26, second pass: the 1.3 s one-shot stood him up before the first reel landed; the reels run about
2 s): 'ready' loops while the reels run (held at DEPTH with one gathering pulse per LOOP s; the idle -> ready mix of
READY_MIX s in sumoMotionScene is the crouch-in), and 'ready_up' (UP s) stands him up when the last reel has stopped,
rising past the setup pose by OVER before settling.
"""
import json
import math
import sys
from pathlib import Path

DESIGN = Path(__file__).resolve().parent
DEPTH = 42.0          # rig units down (the idle bob is +-11; the kit's jump crouch is 60)
PULSE = 5.0           # gathering pulses while crouched
LEAN = -4.0           # chest rotate (deg; negative = toward the board for this right-facing rig)
SQUASH = 0.025        # chest scale x +, y -
FIST = {'ik-fist-front': (-14.0, -8.0), 'ik-fist-back': (10.0, -6.0)}   # gloves draw in to the chin
LOOP = 0.8
UP = 0.4
OVER = 5.0
FPS = 60          # keys every 1/60 s: linear segments read as the smooth curve (the checker flags 1/30 s chords)


def ease_out(u):
    return 1 - (1 - u) ** 3


def ease_in_out(u):
    return 3 * u * u - 2 * u ** 3


def depth_loop(t):
    """crouched, one gathering pulse per loop (a cosine: seamless in position and speed)"""
    return DEPTH - PULSE * (1 - math.cos(2 * math.pi * t / LOOP)) / 2


def depth_up(t):
    if t <= UP / 2:
        return DEPTH + (-OVER - DEPTH) * ease_in_out(t / (UP / 2))
    return -OVER * (1 - ease_in_out(min(1.0, (t - UP / 2) / (UP / 2))))


def clip(depth_at, length):
    times = [round(i / FPS, 5) for i in range(int(round(length * FPS)) + 1)]
    times[-1] = length
    key = lambda t, v: {'time': t, 'value': round(v, 4)} if t else {'value': round(v, 4)}
    amount = lambda t: max(0.0, min(1.0, depth_at(t) / DEPTH))
    bones = {
        'root': {'translatey': [key(t, -depth_at(t)) for t in times]},
        'ik-foot-front': {'translatey': [key(t, depth_at(t)) for t in times]},
        'ik-foot-back': {'translatey': [key(t, depth_at(t)) for t in times]},
        'chest': {
            'rotate': [key(t, LEAN * amount(t)) for t in times],
            'scalex': [key(t, 1 + SQUASH * amount(t)) for t in times],
            'scaley': [key(t, 1 - SQUASH * amount(t)) for t in times],
        },
    }
    for bone, (dx, dy) in FIST.items():
        bones[bone] = {'translatex': [key(t, dx * amount(t)) for t in times],
                       'translatey': [key(t, dy * amount(t)) for t in times]}
    return {'bones': bones}


def build():
    return {'ready': clip(depth_loop, LOOP), 'ready_up': clip(depth_up, UP)}


def main():
    check = '--check' in sys.argv
    for cast in ('mg', 'fg'):
        p = DESIGN / 'sumo_cast' / cast / f'{cast}_spine' / f'{cast}.json'
        rig = json.loads(p.read_text())
        want = build()
        names = {b['name'] for b in rig['bones']}
        missing = [b for c in want.values() for b in c['bones'] if b not in names]
        if missing:
            raise SystemExit(f'{cast}: rig has no {missing}')
        stale = [k for k, v in want.items() if rig['animations'].get(k) != v]
        if check:
            print(cast, 'ready / ready_up', 'present' if not stale else f'MISSING or stale: {stale}')
            if stale:
                raise SystemExit(1)
            continue
        before = {k: json.dumps(v, sort_keys=True) for k, v in rig['animations'].items() if k not in want}
        rig['animations'].update(want)
        after = {k: json.dumps(v, sort_keys=True) for k, v in rig['animations'].items() if k not in want}
        assert before == after
        p.write_text(json.dumps(rig, indent=2))
        print(cast, 'ready', LOOP, 's loop + ready_up', UP, 's written')

if __name__ == '__main__':
    main()
