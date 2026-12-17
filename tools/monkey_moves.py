"""Extra acting for the Go Bananas family's gorilla (the Boomana-derived monkey.json rigs: Go Bananeon, Go Banalchemy).

    python tools/monkey_moves.py <monkey.json> <neon|alchemy>

Adds moves the state machine uses to read as a character rather than a set of reactions (reviewers: "keyframe
transitions between idle, anticipation and win need refined easing, crossfades and secondary motion"):
  look_around   idle break: looks off one way, then the other, weight following the head
  weight_shift  idle break: settles onto one leg and back, arms swinging a little after the body
  anticipate    LOOP while a reel teases: leaning in, bouncing on his knees, arms ready, head nodding along
  disappoint    the tease came to nothing: a slump, head dropping, arms hanging, then he shakes it off
  groove        (neon) a medium win: a dance on four beats, hips and arms alternating
  chuckle       (alchemy) a medium win: a pleased laugh, shoulders bouncing, a hand to his belly
Every move starts and ends at the setup pose (the loop starts and ends on the same pose) and moves follow through:
the head and arms lag the body by a few frames. Keys at 30 fps along eased curves; ranges stay inside what the
rig's own moves use (arms: left negative / right positive is up and out; hip y positive is up). Rerunnable: it
replaces its own moves and leaves every other animation alone. Rerun after design/generate_monkey_spine.mjs.
"""
import json, math, sys
from pathlib import Path

path, game = Path(sys.argv[1]), sys.argv[2]
BIG = 1.6 if game == 'alchemy' else 1.5          # broader acting in both (user, 2026-11-15)
# Neon's rig moves its arms less far (its own moves: armR up to +32, forearm R down to -83; Alchemy +46 / -129)
ARM = 0.72 if game == 'neon' else 1.0
j = json.loads(path.read_text(encoding='utf-8'))
FPS = 30


def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def keys(points, t):
    """Smooth through (time, value) keys (cosine between keys: no corners, zero slope at each key)."""
    if t <= points[0][0]: return points[0][1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0); u = 0.5 - 0.5 * math.cos(math.pi * u)
            return v0 + (v1 - v0) * u
    return points[-1][1]


def pos(x):
    """max(0, x) without the corner at 0 (a corner is a jump in speed: a snap on screen); pos(0) = 0."""
    return 0.5 * (x + math.sqrt(x * x + 0.04)) - 0.1


def lag(fn, frames):
    """The same curve, `frames` later: follow-through."""
    return lambda t: fn(max(0.0, t - frames / FPS))


def build(duration, channels):
    """Keys for every channel. The run is 0.3 s longer than the move: the follow-through (lag) delays the head and
    arms by up to 8 frames, and they must be back at the setup pose before the move ends, or the mix back to idle
    pops (tools/check_monkey_smooth.py)."""
    out = {}
    n = int(round((duration + 0.3) * FPS))
    for (bone, kind), fn in channels.items():
        tl = []
        for i in range(n + 1):
            t = round(i / FPS, 4); v = fn(i / FPS)
            if kind == 'rotate': tl.append({'time': t, 'value': round(v, 3)})
            else: tl.append({'time': t, 'x': round(v[0], 4), 'y': round(v[1], 4)})
        out.setdefault(bone, {})[kind] = tl
    return {'bones': out}


def look_around():
    D = 3.2
    head = lambda t: BIG * keys([(0, 0), (0.5, 6), (1.3, 6), (1.8, -5), (2.6, -5), (3.2, 0)], t)
    return build(D, {
        ('head', 'rotate'): head,
        ('head', 'translate'): lambda t: (BIG * keys([(0, 0), (0.5, -7), (1.3, -7), (1.8, 6), (2.6, 6), (3.2, 0)], t), keys([(0, 0), (0.5, 1), (1.8, 2), (3.2, 0)], t)),
        ('torso', 'rotate'): lag(lambda t: head(t) * 0.3, 3),
        ('hip', 'translate'): lag(lambda t: (keys([(0, 0), (0.6, -2), (1.3, -2), (1.9, 2), (2.6, 2), (3.2, 0)], t), keys([(0, 0), (0.6, -2), (1.9, -2), (3.2, 0)], t)), 4),
    })


def weight_shift():
    D = 2.8
    hipx = lambda t: BIG * keys([(0, 0), (0.7, 3), (1.6, 3), (2.4, -1), (2.8, 0)], t)
    return build(D, {
        ('hip', 'translate'): lambda t: (hipx(t), keys([(0, 0), (0.35, -5), (0.7, -2), (1.6, -2), (2.0, -4), (2.8, 0)], t)),
        ('torso', 'rotate'): lag(lambda t: -hipx(t) * 1.1, 2),
        ('head', 'rotate'): lag(lambda t: hipx(t) * 0.9, 5),
        ('armL', 'rotate'): lag(lambda t: keys([(0, 0), (0.7, -4), (1.6, -3), (2.4, 1), (2.8, 0)], t), 6),
        ('armR', 'rotate'): lag(lambda t: keys([(0, 0), (0.7, 3), (1.6, 2), (2.4, -1), (2.8, 0)], t), 7),
    })


def anticipate():
    D = 1.0 - 0.3                              # two bounces a loop: build() adds 0.3 s, so the loop is exactly 1 s
    D = 1.0
    bounce = lambda t: -7 * (0.5 - 0.5 * math.cos(2 * math.pi * 2 * t / D))
    return build(D - 0.3, {
        ('hip', 'translate'): lambda t: (0, -4 + bounce(t)),
        ('torso', 'rotate'): lambda t: -4 + 1.2 * math.sin(2 * math.pi * 2 * t / D - 0.6),
        ('torso', 'scale'): lambda t: (1 + 0.012 * math.sin(2 * math.pi * 2 * t / D), 1 - 0.012 * math.sin(2 * math.pi * 2 * t / D)),
        ('head', 'rotate'): lambda t: 3 + 2.5 * math.sin(2 * math.pi * 2 * t / D - 1.1),
        ('head', 'translate'): lambda t: (-4, -3 + 2 * math.sin(2 * math.pi * 2 * t / D - 1.1)),
        ('armL', 'rotate'): lambda t: -9 + 2 * math.sin(2 * math.pi * 2 * t / D - 1.4),
        ('armR', 'rotate'): lambda t: 9 - 2 * math.sin(2 * math.pi * 2 * t / D - 1.4),
        ('armL_fore', 'rotate'): lambda t: 14 + 3 * math.sin(2 * math.pi * 2 * t / D - 1.8),
        ('armR_fore', 'rotate'): lambda t: -14 - 3 * math.sin(2 * math.pi * 2 * t / D - 1.8),
    })


def disappoint():
    D = 2.4
    slump = lambda t: keys([(0, 0), (0.45, 1), (1.4, 1), (2.0, -0.12), (2.4, 0)], t)
    return build(D, {
        ('hip', 'translate'): lambda t: (0, -11 * slump(t)),
        ('torso', 'scale'): lambda t: (1 + 0.01 * slump(t), 1 - 0.025 * slump(t)),
        ('torso', 'rotate'): lag(lambda t: 4 * slump(t), 2),
        ('head', 'rotate'): lag(lambda t: 7 * slump(t) + 3 * math.sin(t * 9) * keys([(0, 0), (1.5, 0), (1.7, 1), (2.1, 0), (2.4, 0)], t), 4),
        ('head', 'translate'): lag(lambda t: (0, -8 * slump(t)), 4),
        ('armL', 'rotate'): lag(lambda t: 5 * slump(t), 6),
        ('armR', 'rotate'): lag(lambda t: -5 * slump(t), 6),
        ('armL_fore', 'rotate'): lag(lambda t: -6 * slump(t), 8),
        ('armR_fore', 'rotate'): lag(lambda t: 6 * slump(t), 8),
    })


def groove():
    D = 2.0                                    # four beats
    beat = lambda t: math.sin(2 * math.pi * 2 * t / D)
    env = lambda t: keys([(0, 0), (0.4, 1), (1.55, 1), (2.0, 0)], t)   # eased in and out: the arms' offset ramps without a snap
    return build(D, {
        ('hip', 'translate'): lambda t: (2.5 * beat(t) * env(t), (-8 * (0.5 - 0.5 * math.cos(2 * math.pi * 4 * t / D)) + 2) * env(t)),
        ('torso', 'rotate'): lag(lambda t: -5 * beat(t) * env(t), 2),
        ('head', 'rotate'): lag(lambda t: 6 * beat(t) * env(t), 4),
        ('head', 'translate'): lag(lambda t: (0, 3 * math.sin(2 * math.pi * 4 * t / D) * env(t)), 3),
        ('armL', 'rotate'): lag(lambda t: (-12 - 6.5 * beat(t)) * env(t), 3),
        ('armR', 'rotate'): lag(lambda t: (12 - 6.5 * beat(t)) * env(t), 3),
        ('armL_fore', 'rotate'): lag(lambda t: (18 + 5 * beat(t)) * env(t), 5),
        ('armR_fore', 'rotate'): lag(lambda t: (-18 + 5 * beat(t)) * env(t), 5),
    })


def chuckle():
    D = 1.8
    env = lambda t: keys([(0, 0), (0.25, 1), (1.3, 1), (1.8, 0)], t)
    shake = lambda t: math.sin(2 * math.pi * 5.5 * t) * env(t)
    return build(D, {
        ('hip', 'translate'): lambda t: (0, -3 * env(t) + 1.0 * shake(t)),
        ('torso', 'scale'): lambda t: (1 + 0.003 * shake(t), 1 + 0.005 * shake(t)),
        ('torso', 'rotate'): lambda t: -3 * env(t),
        ('head', 'rotate'): lag(lambda t: -6 * env(t) + 0.9 * shake(t), 3),
        ('head', 'translate'): lag(lambda t: (0, 4 * env(t) + 0.8 * shake(t)), 3),
        ('armR', 'rotate'): lag(lambda t: 6 * env(t), 5),
        ('armR_fore', 'rotate'): lag(lambda t: -26 * env(t), 6),                  # a hand to his belly
        ('armL', 'rotate'): lag(lambda t: -3 * env(t) + 0.8 * shake(t), 6),
    })


def cast():
    """(alchemy) the brew: he draws back, then thrusts his hand at the board on the blast's charge beat (0.38 s),
    holds the push, and settles. The board is on his left (the throw's side): armL."""
    D = 1.1
    push = lambda t: keys([(0, 0), (0.14, -0.3), (0.36, 1), (0.62, 0.9), (1.1, 0)], t)
    return build(D, {
        ('hip', 'translate'): lambda t: (-3 * max(0, push(t)), keys([(0, 0), (0.18, -6), (0.34, 2), (0.6, 0), (1.1, 0)], t)),
        ('torso', 'rotate'): lambda t: 6 * push(t),
        ('head', 'rotate'): lag(lambda t: 4 * push(t), 2),
        ('head', 'translate'): lag(lambda t: (-6 * max(0, push(t)), 0), 2),
        ('armL', 'rotate'): lag(lambda t: -17 * push(t), 1),
        ('armL_fore', 'rotate'): lag(lambda t: -8 * push(t), 2),
        ('armR', 'rotate'): lag(lambda t: 5 * push(t), 4),
    })


# ───────────────────────── the alchemist's win reactions and extra idle breaks (2026-11-15: bigger, more varied,
# and NO rapid back-and-forth: the old chuckle shook at 5.5 Hz and read as a repeating jitter)
def laugh():
    """A big laugh: he throws his head back, leans back from the hips with his arms spreading, and bobs twice,
    slowly, before settling."""
    D = 1.8
    back = lambda t: keys([(0, 0), (0.3, 1), (0.75, 0.75), (1.05, 1), (1.4, 0.6), (1.8, 0)], t)
    return build(D, {
        ('hip', 'translate'): lambda t: (0, keys([(0, 0), (0.15, -10), (0.35, 6), (0.75, -2), (1.05, 5), (1.4, -1), (1.8, 0)], t)),
        ('torso', 'rotate'): lambda t: -9 * back(t),
        ('torso', 'scale'): lambda t: (1 - 0.01 * back(t), 1 + 0.03 * back(t)),
        ('head', 'rotate'): lag(lambda t: -10 * back(t), 3),
        ('head', 'translate'): lag(lambda t: (3 * back(t), 10 * back(t)), 3),
        ('armL', 'rotate'): lag(lambda t: ARM * -24 * back(t), 4),
        ('armR', 'rotate'): lag(lambda t: ARM * 24 * back(t), 4),
        ('armL_fore', 'rotate'): lag(lambda t: ARM * 30 * back(t), 6),
        ('armR_fore', 'rotate'): lag(lambda t: ARM * -30 * back(t), 6),
    })


def jump_fist():
    """A fist-pump jump: crouch, spring up with his right fist punched high, land with a knee bend, and a second,
    smaller pump."""
    D = 1.6
    return build(D, {
        ('hip', 'translate'): lambda t: (0, keys([(0, 0), (0.18, -18), (0.42, 40), (0.62, -14), (0.8, 4), (1.0, 0), (1.15, 8), (1.35, 0), (1.6, 0)], t)),
        ('torso', 'scale'): lambda t: (lambda k: (2 - k, k))(keys([(0, 1), (0.18, 0.97), (0.42, 1.03), (0.62, 0.97), (0.85, 1), (1.6, 1)], t)),
        ('torso', 'rotate'): lambda t: keys([(0, 0), (0.18, 3), (0.42, -5), (0.8, -2), (1.15, -4), (1.6, 0)], t),
        ('head', 'rotate'): lag(lambda t: keys([(0, 0), (0.18, 4), (0.42, -7), (0.8, -3), (1.15, -5), (1.6, 0)], t), 3),
        ('head', 'translate'): lag(lambda t: (0, keys([(0, 0), (0.42, 10), (0.7, 2), (1.6, 0)], t)), 3),
        ('armR', 'rotate'): lag(lambda t: ARM * keys([(0, 0), (0.18, -6), (0.42, 42), (0.8, 34), (1.0, 24), (1.15, 38), (1.45, 8), (1.6, 0)], t), 2),
        ('armR_fore', 'rotate'): lag(lambda t: ARM * keys([(0, 0), (0.18, -40), (0.42, -12), (0.8, -18), (1.0, -50), (1.15, -14), (1.6, 0)], t), 3),
        ('armL', 'rotate'): lag(lambda t: ARM * keys([(0, 0), (0.42, -10), (0.9, -6), (1.6, 0)], t), 5),
        ('armL_fore', 'rotate'): lag(lambda t: ARM * keys([(0, 0), (0.42, 22), (0.9, 14), (1.6, 0)], t), 6),
    })


def proud():
    """Proud: he draws himself up, chest out and chin up, hands to his hips, holds it a beat, and lets it go."""
    D = 1.7
    up = lambda t: keys([(0, 0), (0.35, 1), (1.1, 1), (1.7, 0)], t)
    return build(D, {
        ('hip', 'translate'): lambda t: (0, keys([(0, 0), (0.15, -6), (0.35, 6), (1.1, 5), (1.7, 0)], t)),
        ('torso', 'scale'): lambda t: (1 + 0.035 * up(t), 1 + 0.025 * up(t)),
        ('torso', 'rotate'): lambda t: -3 * up(t),
        ('head', 'rotate'): lag(lambda t: -8 * up(t), 3),
        ('head', 'translate'): lag(lambda t: (0, 7 * up(t)), 3),
        ('armL', 'rotate'): lag(lambda t: ARM * -16 * up(t), 3),
        ('armR', 'rotate'): lag(lambda t: ARM * 16 * up(t), 3),
        ('armL_fore', 'rotate'): lag(lambda t: ARM * 70 * up(t), 5),
        ('armR_fore', 'rotate'): lag(lambda t: ARM * -70 * up(t), 5),
    })


def rub_hands():
    """Greedy: he leans in and rubs his hands together at his belly, slowly, with a sly tilt of the head."""
    D = 1.9
    env = lambda t: keys([(0, 0), (0.35, 1), (1.5, 1), (1.9, 0)], t)
    rub = lambda t: math.sin(2 * math.pi * 2.0 * t) * env(t)          # two rubs a second: a gesture, not a jitter
    return build(D, {
        ('hip', 'translate'): lambda t: (0, -5 * env(t)),
        ('torso', 'rotate'): lambda t: 4 * env(t),
        ('head', 'rotate'): lag(lambda t: 7 * env(t), 4),
        ('head', 'translate'): lag(lambda t: (-4 * env(t), -3 * env(t)), 4),
        ('armL', 'rotate'): lag(lambda t: 6 * env(t) + 2 * rub(t), 2),
        ('armR', 'rotate'): lag(lambda t: -6 * env(t) + 2 * rub(t), 2),
        ('armL_fore', 'rotate'): lag(lambda t: 80 * env(t) + 6 * rub(t), 3),
        ('armR_fore', 'rotate'): lag(lambda t: -80 * env(t) + 6 * rub(t), 3),
    })


def proud_nod():
    """A small win's other nod: a slower, deeper one with a satisfied tilt."""
    D = 1.2
    n = lambda t: keys([(0, 0), (0.25, 1), (0.55, -0.3), (0.85, 0.2), (1.2, 0)], t)
    return build(D, {
        ('hip', 'translate'): lambda t: (0, -6 * max(0, n(t))),
        ('head', 'rotate'): lag(lambda t: 9 * n(t), 2),
        ('head', 'translate'): lag(lambda t: (-3 * n(t), -5 * n(t)), 2),
        ('torso', 'rotate'): lag(lambda t: 3 * n(t), 1),
    })


def stretch():
    """An idle break: a big stretch, arms up and out, rising onto his toes, and a slump back down."""
    D = 2.6
    up = lambda t: keys([(0, 0), (0.6, 1), (1.4, 1), (2.0, -0.15), (2.6, 0)], t)
    return build(D, {
        ('hip', 'translate'): lambda t: (0, 12 * up(t)),
        ('torso', 'scale'): lambda t: (1 - 0.01 * up(t), 1 + 0.03 * up(t)),
        ('torso', 'rotate'): lambda t: -3 * up(t) + 2 * math.sin(math.pi * up(t)) * 0.5,
        ('head', 'rotate'): lag(lambda t: -9 * up(t), 4),
        ('armL', 'rotate'): lag(lambda t: ARM * -34 * up(t), 3),
        ('armR', 'rotate'): lag(lambda t: ARM * 40 * up(t), 3),
        ('armL_fore', 'rotate'): lag(lambda t: ARM * -20 * up(t), 5),
        ('armR_fore', 'rotate'): lag(lambda t: ARM * 14 * up(t), 5),
    })


def check_flask():
    """An idle break: he looks down at the flask on his hip, taps it, and looks back up satisfied."""
    D = 2.4
    look = lambda t: keys([(0, 0), (0.5, 1), (1.6, 1), (2.1, -0.1), (2.4, 0)], t)
    tap = lambda t: keys([(0, 0), (0.7, 0), (0.85, 1), (1.0, 0.2), (1.15, 1), (1.3, 0), (2.4, 0)], t)
    return build(D, {
        ('head', 'rotate'): lag(lambda t: -12 * look(t), 2),
        ('head', 'translate'): lag(lambda t: (8 * look(t), -6 * look(t)), 2),
        ('torso', 'rotate'): lambda t: -4 * look(t),
        ('hip', 'translate'): lambda t: (2 * look(t), -3 * look(t)),
        ('armR', 'rotate'): lag(lambda t: -10 * look(t), 3),
        ('armR_fore', 'rotate'): lag(lambda t: -28 * look(t) - 8 * tap(t), 3),
    })


# ───────────────────────── the club gorilla's own moves (Go Bananeon, 2026-11-15): on the beat, never a jitter
def disco_point():
    """The disco point: right arm shoots up to the corner, then down across the body, twice, hips swinging with it."""
    D = 2.0
    pt = lambda t: keys([(0, 0), (0.25, 1), (0.55, -0.6), (0.85, 1), (1.15, -0.6), (1.5, 0.4), (2.0, 0)], t)
    env = lambda t: keys([(0, 0), (0.2, 1), (1.6, 1), (2.0, 0)], t)
    return build(D, {
        ('hip', 'translate'): lambda t: (4 * pt(t) * env(t), -6 * abs(pt(t)) * env(t)),
        ('torso', 'rotate'): lag(lambda t: -6 * pt(t), 2),
        ('head', 'rotate'): lag(lambda t: -7 * pt(t), 4),
        ('armR', 'rotate'): lag(lambda t: 30 * pos(pt(t)) - 10 * pos(-pt(t)), 1),
        ('armR_fore', 'rotate'): lag(lambda t: -8 * pos(pt(t)) - 45 * pos(-pt(t)), 2),
        ('armL', 'rotate'): lag(lambda t: -12 * env(t), 5),
        ('armL_fore', 'rotate'): lag(lambda t: 40 * env(t), 6),
    })


def headbang():
    """Headbanging to four beats: the head and chest drive down on each, knees giving, hands up in the horns."""
    D = 2.2
    env = lambda t: keys([(0, 0), (0.3, 1), (1.8, 1), (2.2, 0)], t)
    bang = lambda t: (0.5 - 0.5 * math.cos(2 * math.pi * 2 * t)) * env(t)     # two a second
    return build(D, {
        ('hip', 'translate'): lambda t: (0, -9 * bang(t)),
        ('torso', 'rotate'): lag(lambda t: 6 * bang(t), 1),
        ('head', 'rotate'): lag(lambda t: 13 * bang(t) - 3 * env(t), 2),
        ('head', 'translate'): lag(lambda t: (0, -8 * bang(t)), 2),
        ('armL', 'rotate'): lag(lambda t: -26 * env(t) + 3 * bang(t), 3),
        ('armR', 'rotate'): lag(lambda t: 22 * env(t) - 3 * bang(t), 3),
        ('armL_fore', 'rotate'): lag(lambda t: 46 * env(t), 4),
        ('armR_fore', 'rotate'): lag(lambda t: -50 * env(t), 4),
    })


def dj_drop():
    """The drop: both arms rise slowly as he leans back (the build-up), a held beat, then he slams down into a crouch
    with the arms swinging down, and bounces out of it."""
    D = 2.0
    rise = lambda t: keys([(0, 0), (0.75, 1), (0.9, 1.05), (1.12, -0.5), (1.45, 0.1), (2.0, 0)], t)
    return build(D, {
        ('hip', 'translate'): lambda t: (0, keys([(0, 0), (0.75, 8), (0.9, 10), (1.12, -22), (1.32, 4), (1.5, -3), (1.75, 0), (2.0, 0)], t)),
        ('torso', 'rotate'): lag(lambda t: -6 * pos(rise(t)) + 7 * pos(-rise(t)), 1),
        ('head', 'rotate'): lag(lambda t: -9 * pos(rise(t)) + 10 * pos(-rise(t)), 3),
        ('armL', 'rotate'): lag(lambda t: -34 * rise(t), 2),
        ('armR', 'rotate'): lag(lambda t: 28 * rise(t), 2),
        ('armL_fore', 'rotate'): lag(lambda t: -20 * pos(rise(t)) + 30 * pos(-rise(t)), 4),
        ('armR_fore', 'rotate'): lag(lambda t: 16 * pos(rise(t)) - 30 * pos(-rise(t)), 4),
    })


def shoulder_bounce():
    """An idle break: he catches the music for a few bars, shoulders and head bouncing, then lets it go."""
    D = 2.4
    env = lambda t: keys([(0, 0), (0.4, 1), (1.9, 1), (2.4, 0)], t)
    b = lambda t: math.sin(2 * math.pi * 2 * t) * env(t)
    return build(D, {
        ('hip', 'translate'): lambda t: (0, -3 * abs(b(t))),
        ('torso', 'rotate'): lag(lambda t: 2.5 * b(t), 1),
        ('torso', 'scale'): lambda t: (1, 1 + 0.006 * abs(b(t))),
        ('head', 'rotate'): lag(lambda t: 5 * b(t), 3),
        ('armL', 'rotate'): lag(lambda t: -3 * env(t) + 2 * b(t), 4),
        ('armR', 'rotate'): lag(lambda t: 3 * env(t) + 2 * b(t), 4),
    })


moves = {'look_around': look_around(), 'weight_shift': weight_shift(), 'anticipate': anticipate(), 'disappoint': disappoint()}
moves.update({'groove': groove(), 'cast': cast(), 'jump_fist': jump_fist(), 'proud_nod': proud_nod(), 'stretch': stretch(),
              'disco_point': disco_point(), 'headbang': headbang(), 'dj_drop': dj_drop(), 'shoulder_bounce': shoulder_bounce()} if game == 'neon' else
             {'laugh': laugh(), 'jump_fist': jump_fist(), 'proud': proud(), 'rub_hands': rub_hands(), 'proud_nod': proud_nod(),
              'stretch': stretch(), 'check_flask': check_flask(), 'cast': cast()})
j['animations'].pop('chuckle', None)          # retired: its 5.5 Hz shake read as a repeating jitter
j['animations'].update(moves)
path.write_text(json.dumps(j, separators=(',', ':')), encoding='utf-8')
print('added', list(moves))
