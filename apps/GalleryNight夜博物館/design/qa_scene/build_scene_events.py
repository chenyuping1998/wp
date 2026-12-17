"""Occasional background acts layered over the Blender loops (2026-11-22).

    python design/qa_scene/build_scene_events.py [appDir]

The Blender backdrop (static/assets/artBriefMotion/<mg|fg>) is an 8 s loop, the
same every pass, and several props in it barely move (pigeons flap 2-3 deg with
still heads, the night-museum statues turn 1-2 deg). This writes
src/game/sceneEvents.json: for each scene, a handful of short acts on existing
parts (no new art), each repeating at its own random interval, which
src/game/sceneEvents.ts applies on top of the baked track every frame.

A part image is a 1024 square with the object somewhere inside it, mapped over
the whole quad, so pivots are measured here from the PNG's opaque box and
stored as uv; the runtime interpolates them on the quad of the moment.
Restraint (memory motion-restraint-pro-feel): one gesture, then a long still.
"""
import json
import sys
from pathlib import Path

from PIL import Image

APP = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2])

# channel = {kind, amp[, cycles]}; kinds: swing (decaying), hold (out-hold-back),
# pulse (one bump), beats (n bumps), flicker (alpha dips)
def swing(amp, cycles=2.5):
    return {'kind': 'swing', 'amp': amp, 'cycles': cycles}


def hold(amp):
    return {'kind': 'hold', 'amp': amp}


def pulse(amp):
    return {'kind': 'pulse', 'amp': amp}


def beats(amp, n):
    return {'kind': 'beats', 'amp': amp, 'cycles': n}


def flicker(amp, n=3):
    return {'kind': 'flicker', 'amp': amp, 'cycles': n}


def act(parts, pivot_part, at, every, dur, group=None, delay=0, **ch):
    """acts sharing a `group` start together (a bird's flap and its hop)"""
    row = {'parts': parts, 'pivot': {'part': pivot_part, 'at': at}, 'every': every, 'dur': dur, 'channels': ch}
    if group:
        row['group'] = group
    if delay:
        row['delay'] = delay
    return row


def bird(prefix, every_peck, every_flap):
    head, body = f'{prefix}_head', f'{prefix}_body'
    wings = [f'{prefix}_wing_far', f'{prefix}_wing_near']
    return [
        act([head], head, 'bottom', every_peck, 0.9, rot=beats(-0.28, 2), dy=beats(5, 2)),
        act(wings, wings[1], 'top', every_flap, 0.75, group=f'{prefix}_flap', rot=swing(0.45, 3)),
        act([body, head, *wings], body, 'bottom', every_flap, 0.75, group=f'{prefix}_flap', dy=pulse(-7)),
    ]


SPECS = {
    'spray': {
        'mg': [
            *bird('pigeon_1', (7, 12), (11, 17)),
            *bird('pigeon_2', (8, 14), (13, 20)),
            *bird('pigeon_3', (6, 11), (12, 18)),
            act(['hanging_shoes'], 'hanging_shoes', 'top', (10, 16), 2.4, rot=swing(0.12, 2.5)),
            act(['bin_lid'], 'bin_lid', 'bottom', (13, 21), 0.55, rot=beats(0.05, 3), dy=beats(-4, 3)),
            act(['steam_vent'], 'steam_vent', 'bottom', (6, 10), 1.6, sx=pulse(0.12), sy=pulse(0.3), alpha=pulse(0.35)),
        ],
        'fg': [
            act(['billboard_neon'], 'billboard_neon', 'center', (9, 15), 0.7, alpha=flicker(-0.75, 3)),
            act(['speaker_l'], 'speaker_l', 'center', (5, 8), 0.55, sx=beats(0.05, 2), sy=beats(0.05, 2)),
            act(['speaker_r'], 'speaker_r', 'center', (5, 8), 0.55, sx=beats(0.05, 2), sy=beats(0.05, 2)),
        ],
    },
    'gallery': {
        'mg': [
            act(['chandelier', 'chandelier_light'], 'chandelier', 'top', (4, 7), 3.5, rot=swing(0.095, 2)),
            act(['portrait_l_subject', 'portrait_l_eyes'], 'portrait_l_subject', 'bottom', (3, 6), 2.6,
                rot=swing(0.18, 1.25), dx=swing(10, 1.25)),
            act(['portrait_r_subject', 'portrait_r_eyes'], 'portrait_r_subject', 'bottom', (4, 7), 2.9,
                rot=swing(-0.18, 1.25), dx=swing(-10, 1.25)),
            act(['portrait_l_eyes'], 'portrait_l_eyes', 'center', (2, 4), 0.25, reveal=hold(1)),
            act(['portrait_r_eyes'], 'portrait_r_eyes', 'center', (3.5, 5.5), 0.29, reveal=hold(1)),
            act(['small_bust_head'], 'small_bust_head', (514, 274), (4, 8), 2.6, rot=hold(0.17)),
            act(['clock_pendulum'], 'clock_pendulum', 'top', (5, 9), 2.25, rot=swing(0.16, 2.35)),
        ],
        'fg': [
            # the living statues: a head turns, an arm lifts, then they freeze again
            act(['statue_l_head'], 'statue_l_head', 'bottom', (4, 7), 2.5, group='left_statue', rot=hold(0.20)),
            act(['statue_r_head'], 'statue_r_head', 'bottom', (5, 9), 2.7, group='right_statue', rot=hold(-0.20)),
            act(['statue_l_arm_r'], 'statue_l_arm_r', 'top', (6, 10), 2.4, group='left_statue', delay=0.42, rot=hold(-0.17)),
            act(['statue_r_arm_l'], 'statue_r_arm_l', 'top', (6, 11), 2.6, group='right_statue', delay=0.53, rot=hold(0.17)),
            act(['06_pennant'], '06_pennant', 'left', (7, 12), 1.6, rot=swing(0.07, 3)),
        ],
    },
    'fjord': {
        'mg': [
            act(['raven_head'], 'raven_head', 'bottom', (6, 11), 1.2, rot=hold(0.2)),
            act(['raven_wing_far', 'raven_wing_near'], 'raven_wing_near', 'top', (12, 18), 0.8, group='raven_flap', rot=swing(0.42, 3)),
            act(['raven_body', 'raven_head', 'raven_wing_far', 'raven_wing_near'], 'raven_body', 'bottom', (12, 18), 0.8, group='raven_flap', dy=pulse(-9)),
            act(['dried_fish_bundle'], 'dried_fish_bundle', 'top', (9, 15), 2.6, rot=swing(0.08, 2.5)),
            act(['herb_bundle'], 'herb_bundle', 'top', (10, 17), 2.6, rot=swing(-0.08, 2.5)),
            act(['wall_shield_2'], 'wall_shield_2', 'top', (16, 26), 1.8, rot=swing(0.03, 2)),
            act(['loom_cloth'], 'loom_cloth', 'top', (10, 16), 3.0, rot=swing(0.02, 1.5)),
        ],
        'fg': [
            act(['longship_body', 'longship_sail', 'longship_yard_front'], 'longship_body', 'bottom', (8, 12), 4.0,
                rot=swing(0.025, 1.5), dy=swing(5, 1.5)),
        ],
    },
}


def main():
    theme = json.loads((APP / 'src/game/artBriefSymbols.json').read_text(encoding='utf-8'))['theme']
    out = {'theme': theme, 'scenes': {}}
    for scene, acts in SPECS[theme].items():
        base = APP / 'static/assets/artBriefMotion' / scene
        meta = json.loads((base / 'scene.json').read_text(encoding='utf-8'))
        images = {m['name']: m['image'] for m in meta['meshes']}
        rows = []
        for a in acts:
            missing = [p for p in a['parts'] if p not in images]
            if missing:
                raise SystemExit(f'{theme}/{scene}: no part {missing}')
            im = Image.open(base / images[a['pivot']['part']])
            w, h = im.size
            x0, y0, x1, y1 = im.getbbox()
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            at = {'top': (cx, y0), 'bottom': (cx, y1), 'center': (cx, cy), 'left': (x0, cy), 'right': (x1, cy)}
            anchor = a['pivot']['at']
            anchor_x, anchor_y = anchor if isinstance(anchor, tuple) else at[anchor]
            rows.append({**a, 'pivot': {'part': a['pivot']['part'], 'uv': [round(anchor_x / w, 4), round(anchor_y / h, 4)]}})
        out['scenes'][scene] = rows
    dst = APP / 'src/game/sceneEvents.json'
    dst.write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(theme, {k: len(v) for k, v in out['scenes'].items()}, '->', dst)


if __name__ == '__main__':
    main()
