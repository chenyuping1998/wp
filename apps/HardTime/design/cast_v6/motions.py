"""Hard Time v6 cast clips — Turf War's v6 timing model (Iron Jaw, 3-star on
Stake): one 2.0 s idle on a global clock, every limb segment 0.067 s behind
the one it hangs from; reactions = anticipation ~0.2-0.3 s, strike ~0.1 s,
hold, recover, played over the running idle and cross-faded back into it.

Both pictures LOOK LEFT (toward the board; the game stands them right of it,
unmirrored). Spine signs, y up, positive rotate = counter-clockwise on screen:
* trunk bones point up, so POSITIVE trunk rotation leans TOWARD the board
  (Turf's boxers faced right, so its trunk numbers are negated here);
  head +: chin down / nod toward the board, head -: chin up.
* hip x: negative = toward the board.
* clavL points left-down: - lifts that shoulder; clavR points right-down:
  + lifts that shoulder.
Prisoner (arms crossed): foreArmL is the UNDER forearm (its hand on the right
bicep), foreArmR the OVER one; the hands rest on the opposite arm, so the arms
only squeeze and ride the shoulders — they never unfold (the hands are drawn
gripping, there is nothing painted to unfold into).
Warden: L = baton arm (upper arm behind the torso, forearm folded up in front
of it, fist on the shoulder). The forearm is PAINTED folded over its upper
arm: opening the elbow 48 deg tore the sleeve into strips (ROM 11-12) and even
6 deg sheared the outer sleeve beside the cuff (11-12 gate), so the elbow is
LOCKED and the baton moves by the shoulder (clavL - lifts), the whole folded
arm (upperArmL - swings the elbow out/up) and the wrist (handL + tips the
baton down toward the board, - up toward the sky). upperArmL stays within
-7 deg: the upper-arm drawing is unpainted along its top (it was always under
the forearm and the torso), and from -10 deg a sliver of background opened
between the two (11-12 pose test, design/qa/turf_port_20261112/zoom_r1/w_lift)
— the reach comes from the shoulder (clavL to -6) and the wrist instead.
R = free arm hanging: upperArmR + swings the elbow out (away from the board).
The radio cord's cloth strip lies on the free arm's inner edge, so the free
arm keeps its shoulder quiet and moves from the elbow down.
"""
from clip import Clip

LAG = 0.067  # per limb segment (Iron Jaw)
TRUNK = {'hip', 'spine', 'chest', 'neck', 'head'}  # clavicles move with the arm's timing


def idle(who, T=2.0):
  c = Clip('idle', T, loop=True)
  # standing figures, not a boxer's crouch: Turf's dip is 22 px; Hard Time's
  # accepted breathing was 11 (Stone 10-21: 16 「太大」)
  k = {'prisoner': 0.55, 'warden': 0.48}[who]
  c.wave('hip', 'y', -22 * k, 0, at_hi=1.5)
  c.wave('hip', 'x', 4 * k, -7 * k, at_hi=0.55)
  c.wave('hip', 'rotate', -1.0 * k, 1.4 * k, at_hi=0.55)
  c.wave('spine', 'rotate', -1.2 * k, 1.6 * k, at_hi=0.55, delay=LAG)
  c.wave('chest', 'rotate', -1.6 * k, 2.4 * k, at_hi=0.55, delay=2 * LAG)
  c.wave('chest', 'scalex', 1.0, 1.0 + 0.04 * k, at_hi=1.45, delay=2 * LAG)
  # shoulders ride the breath, a beat behind the chest
  c.wave('clavL', 'rotate', 1.2 * k, -2.6 * k, at_hi=1.5, delay=3 * LAG)
  c.wave('clavR', 'rotate', -1.2 * k, 2.6 * k, at_hi=1.5, delay=3 * LAG)
  # eyes stay on the board: the neck undoes most of the trunk's lean, the
  # head nods slightly into the dip
  c.wave('neck', 'rotate', 0.8 * k, -1.4 * k, at_hi=0.55, delay=3 * LAG)
  c.wave('head', 'rotate', -1.2 * k, 1.2 * k, at_hi=0.6, delay=4 * LAG)
  if who == 'prisoner':
    # crossed arms: a breath's squeeze, segment by segment
    c.wave('upperArmL', 'rotate', -0.5, 0.6, at_hi=1.5, delay=3 * LAG)
    c.wave('upperArmR', 'rotate', 0.5, -0.6, at_hi=1.5, delay=3 * LAG)
    c.wave('foreArmL', 'rotate', -0.5, 0.5, at_hi=1.5, delay=4 * LAG)
    c.wave('foreArmR', 'rotate', 0.5, -0.5, at_hi=1.5, delay=4 * LAG)
  else:
    # free arm trails the trunk's sway from the elbow down
    c.wave('upperArmR', 'rotate', -0.8, 1.0, at_hi=0.55, delay=3 * LAG)
    c.wave('foreArmR', 'rotate', -2.0, 2.4, at_hi=0.6, delay=4 * LAG)
    c.wave('handR', 'rotate', -2.5, 2.5, at_hi=0.65, delay=5 * LAG)
    # the baton rides the breath on the shoulder (the folded elbow is
    # locked: see the module note)
    c.wave('upperArmL', 'rotate', 0.4, -0.8, at_hi=1.5, delay=3 * LAG)
    c.wave('handL', 'rotate', -1.4, 1.4, at_hi=1.5, delay=5 * LAG)
  return c


def beats(c, ts, kinds, tracks):
  """Keys every track on shared beats. kinds[i] tells how the segment that
  ENDS at beat i moves: 'load' (smooth), 'strike' (snap; the trunk drives a
  little earlier and lands a little later), 'settle' (decelerate), 'hold',
  'rest'. The last beat is the clip end (rest pose)."""
  ease_for = {'load': 'smooth', 'settle': 'out', 'rest': 'smooth', 'hold': 'smooth'}
  for (bone, ch), vals in tracks.items():
    assert len(vals) == len(ts), (c.name, bone, ch)
    trunk = bone in TRUNK
    keys = []
    for i, (t, v) in enumerate(zip(ts, vals)):
      nxt = kinds[i + 1] if i + 1 < len(kinds) else 'rest'
      ease = ('drive' if trunk else 'snap') if nxt == 'strike' else ease_for[nxt]
      tt = t
      if trunk and i + 1 < len(ts):
        prev = kinds[i - 1] if i > 0 else 'rest'
        if kinds[i] == 'strike' or (prev == 'strike' and kinds[i] in ('settle', 'hold')):
          tt = t + 0.04        # the trunk lands after the limb, and settles after it
        elif nxt == 'strike' and i > 0 and t - ts[i - 1] > 0.12:
          tt = t - 0.03        # ...and starts before it
      keys.append((tt, v, ease))
    c.keys(bone, ch, keys)
  return c


# ── prisoner (MG) ───────────────────────────────────────────────────────────

def p_nod(who):
  """Small win: a short shrug up, then one sharp approving nod at the board."""
  c = Clip('nod', 0.95)
  ts = [0, 0.30, 0.40, 0.56, 0.95]
  kinds = ['rest', 'load', 'strike', 'hold', 'rest']
  return beats(c, ts, kinds, {
    ('hip', 'y'): [0, -5, -3, -3, 0],
    ('hip', 'rotate'): [0, -1.0, 1.2, 1.0, 0],
    ('spine', 'rotate'): [0, -1.0, 1.4, 1.2, 0],
    ('chest', 'rotate'): [0, -1.6, 1.8, 1.5, 0],
    ('chest', 'scalex'): [1, 1.015, 0.998, 1.0, 1],
    ('clavL', 'rotate'): [0, -3.5, 1.2, 0.8, 0],
    ('clavR', 'rotate'): [0, 3.5, -1.2, -0.8, 0],
    ('upperArmL', 'rotate'): [0, -0.6, 0.8, 0.6, 0],
    ('upperArmR', 'rotate'): [0, 0.6, -0.8, -0.6, 0],
    ('neck', 'rotate'): [0, -1.5, 2.5, 2.0, 0],
    ('head', 'rotate'): [0, -3.0, 6.0, 5.0, 0],
  })


def p_chuckle(who):
  """Big win: two quick shoulder bounces (a laugh), then chest out, chin up,
  held a beat."""
  c = Clip('chuckle', 1.7)
  ts = [0, 0.22, 0.34, 0.48, 0.60, 0.76, 1.02, 1.30, 1.7]
  kinds = ['rest', 'load', 'strike', 'settle', 'strike', 'settle', 'strike', 'hold', 'rest']
  return beats(c, ts, kinds, {
    ('hip', 'y'): [0, -6, -1, -4, -1, -4, -2, -2, 0],
    ('hip', 'rotate'): [0, 0.5, -0.8, -0.3, -0.8, -0.3, -1.6, -1.4, 0],
    ('spine', 'rotate'): [0, 0.5, -1.0, -0.4, -1.0, -0.4, -2.0, -1.8, 0],
    ('chest', 'rotate'): [0, 0.8, -1.6, -0.6, -1.6, -0.6, -3.0, -2.6, 0],
    ('chest', 'scalex'): [1, 1.0, 1.02, 1.01, 1.02, 1.01, 1.03, 1.025, 1],
    ('clavL', 'rotate'): [0, 0.8, -6, -1.5, -6, -1.5, -4.5, -4, 0],
    ('clavR', 'rotate'): [0, -0.8, 6, 1.5, 6, 1.5, 4.5, 4, 0],
    ('upperArmL', 'rotate'): [0, 0, 0.8, 0.3, 0.8, 0.3, 1.0, 0.8, 0],
    ('upperArmR', 'rotate'): [0, 0, -0.8, -0.3, -0.8, -0.3, -1.0, -0.8, 0],
    ('foreArmL', 'rotate'): [0, 0, 0.8, 0.3, 0.8, 0.3, 1.0, 0.8, 0],
    ('foreArmR', 'rotate'): [0, 0, -0.8, -0.3, -0.8, -0.3, -1.0, -0.8, 0],
    ('neck', 'rotate'): [0, 0.5, -2.0, -0.8, -2.0, -0.8, -4.0, -3.5, 0],
    ('head', 'rotate'): [0, 1.0, -3.5, -1.2, -3.5, -1.2, -7.0, -6.0, 0],
  })


def p_flick(who):
  """Line win (SPEC #15): the upper arm comes off the crossed arms, the fingers
  flick something at the board. The arm itself is three painted drawings that
  flick.py swaps in (0.0975 half way, 0.1475 pinched, 0.281 let go; back over
  half way at 0.70-0.77); here only the body behind them: a short lean away
  while the hand comes up, a dip of the shoulder toward the board with the
  flick, chin up while it flies."""
  c = Clip('flick', 1.1)
  ts = [0, 0.15, 0.30, 0.48, 0.70, 1.1]
  kinds = ['rest', 'load', 'strike', 'settle', 'hold', 'rest']
  return beats(c, ts, kinds, {
    ('hip', 'x'): [0, 4, -5, -4, -3, 0],
    ('hip', 'y'): [0, -4, -1, -2, -2, 0],
    ('hip', 'rotate'): [0, -0.8, 1.0, 0.7, 0.5, 0],
    ('spine', 'rotate'): [0, -0.9, 1.2, 0.8, 0.6, 0],
    ('chest', 'rotate'): [0, -1.4, 1.8, 1.0, 0.8, 0],
    ('chest', 'scalex'): [1, 1.012, 1.0, 1.004, 1.0, 1],
    ('clavR', 'rotate'): [0, 2.6, 0.6, 1.4, 1.0, 0],
    ('clavL', 'rotate'): [0, -0.8, 0.6, 0.2, 0.2, 0],
    ('neck', 'rotate'): [0, 0.6, -0.8, -1.4, -1.0, 0],
    ('head', 'rotate'): [0, 1.6, -1.4, -3.4, -2.6, 0],
  })


def p_enter(who):
  """Chosen on the pick screen: he comes up out of a slouch, chest out and
  chin up, looks the board over, and gives it one slow nod."""
  c = Clip('enter', 1.75)
  ts = [0, 0.24, 0.42, 0.62, 0.92, 1.08, 1.26, 1.75]
  kinds = ['rest', 'load', 'strike', 'settle', 'hold', 'strike', 'hold', 'rest']
  return beats(c, ts, kinds, {
    ('hip', 'y'): [0, -20, -1, -5, -4, -7, -5, 0],
    ('hip', 'x'): [0, 5, -4, -2, -2, -4, -3, 0],
    ('hip', 'rotate'): [0, 1.0, -1.4, -1.0, -1.0, 0.4, 0.3, 0],
    ('spine', 'rotate'): [0, 1.4, -1.8, -1.2, -1.2, 0.4, 0.3, 0],
    ('chest', 'rotate'): [0, 1.8, -2.6, -1.8, -1.8, 0.6, 0.4, 0],
    ('chest', 'scalex'): [1, 0.99, 1.03, 1.02, 1.02, 1.0, 1.0, 1],
    ('clavL', 'rotate'): [0, 1.4, -5.0, -1.6, -1.2, 0.4, 0.2, 0],
    ('clavR', 'rotate'): [0, -1.4, 5.0, 1.6, 1.2, -0.4, -0.2, 0],
    ('upperArmL', 'rotate'): [0, -0.5, 0.9, 0.5, 0.4, 0.2, 0.1, 0],
    ('upperArmR', 'rotate'): [0, 0.5, -0.9, -0.5, -0.4, -0.2, -0.1, 0],
    ('neck', 'rotate'): [0, 2.0, -2.6, -2.0, -2.0, 2.0, 1.6, 0],
    ('head', 'rotate'): [0, 5.0, -5.5, -4.0, -4.0, 5.5, 4.4, 0],
  })


def p_celebrate(who):
  """Feature trigger: drop, then spring up twice — chest out, shoulders back,
  chin up, the crossed arms squeezed tight."""
  c = Clip('celebrate', 2.1)
  ts = [0, 0.30, 0.46, 0.62, 0.80, 0.98, 1.16, 1.55, 2.1]
  kinds = ['rest', 'load', 'strike', 'settle', 'strike', 'settle', 'strike', 'hold', 'rest']
  return beats(c, ts, kinds, {
    ('hip', 'y'): [0, -24, -2, -10, -3, -10, -3, -4, 0],
    ('hip', 'x'): [0, 4, -4, -3, -4, -3, -4, -3, 0],
    ('hip', 'rotate'): [0, 2.0, -1.8, -1.0, -1.8, -1.0, -1.8, -1.4, 0],
    ('spine', 'rotate'): [0, 2.0, -2.2, -1.4, -2.2, -1.4, -2.2, -1.8, 0],
    ('chest', 'rotate'): [0, 3.0, -3.6, -2.2, -3.6, -2.2, -3.6, -3.0, 0],
    ('chest', 'scalex'): [1, 0.99, 1.03, 1.02, 1.03, 1.02, 1.03, 1.025, 1],
    ('clavL', 'rotate'): [0, 1.5, -6, -3.5, -6, -3.5, -6, -5, 0],
    ('clavR', 'rotate'): [0, -1.5, 6, 3.5, 6, 3.5, 6, 5, 0],
    ('upperArmL', 'rotate'): [0, 0, 1.2, 0.8, 1.2, 0.8, 1.2, 1.0, 0],
    ('upperArmR', 'rotate'): [0, 0, -1.2, -0.8, -1.2, -0.8, -1.2, -1.0, 0],
    ('foreArmL', 'rotate'): [0, 0, 1.0, 0.6, 1.0, 0.6, 1.0, 0.8, 0],
    ('foreArmR', 'rotate'): [0, 0, -1.0, -0.6, -1.0, -0.6, -1.0, -0.8, 0],
    ('neck', 'rotate'): [0, 2.0, -3.5, -2.5, -3.5, -2.5, -3.5, -3.0, 0],
    ('head', 'rotate'): [0, 3.0, -7.0, -4.5, -7.0, -4.5, -7.0, -6.0, 0],
  })


def p_look(who):
  """Searchlight lands: a sharp glance down at the board and back."""
  c = Clip('look', 0.8)
  ts = [0, 0.12, 0.22, 0.46, 0.8]
  kinds = ['rest', 'load', 'strike', 'hold', 'rest']
  return beats(c, ts, kinds, {
    ('chest', 'rotate'): [0, -0.4, 1.2, 1.0, 0],
    ('clavL', 'rotate'): [0, -0.5, 1.0, 0.8, 0],
    ('clavR', 'rotate'): [0, 0.5, -1.0, -0.8, 0],
    ('neck', 'rotate'): [0, -0.6, 2.2, 1.8, 0],
    ('head', 'rotate'): [0, -1.2, 4.5, 3.8, 0],
  })


# ── warden (FG) ─────────────────────────────────────────────────────────────

def w_tap(who):
  """Small win: the folded baton arm lifts off the shoulder at the shoulder
  (the elbow stays as drawn: its forearm is painted folded over the upper arm,
  and opening it tears the sleeve — ROM 11-12) and taps the baton back down."""
  c = Clip('tap', 0.95)
  ts = [0, 0.28, 0.38, 0.56, 0.95]
  kinds = ['rest', 'load', 'strike', 'hold', 'rest']
  return beats(c, ts, kinds, {
    ('hip', 'y'): [0, -4, -6, -5, 0],
    ('chest', 'rotate'): [0, -1.2, 1.4, 1.0, 0],
    ('spine', 'rotate'): [0, -0.8, 1.0, 0.8, 0],
    ('clavL', 'rotate'): [0, -4.0, 1.0, 0.6, 0],
    ('upperArmL', 'rotate'): [0, -7, 0.5, 0, 0],
    ('handL', 'rotate'): [0, 12, -4, -2, 0],
    ('foreArmR', 'rotate'): [0, -2, 3, 2, 0],
    ('neck', 'rotate'): [0, -1.0, 2.0, 1.6, 0],
    ('head', 'rotate'): [0, -2.0, 4.0, 3.0, 0],
  })


def w_point(who):
  """Big win: the baton levels at the board — two jabs, then held there.
  Shoulder and the whole folded arm carry most of it, the wrist the rest
  (24 deg at the wrist squashed the heel of the hand into the cuff, 11-12
  gate); the elbow barely opens (see w_tap)."""
  c = Clip('point', 1.7)
  ts = [0, 0.24, 0.34, 0.48, 0.58, 0.72, 0.96, 1.30, 1.7]
  kinds = ['rest', 'load', 'strike', 'settle', 'strike', 'settle', 'strike', 'hold', 'rest']
  return beats(c, ts, kinds, {
    ('hip', 'x'): [0, 4, -5, -3, -5, -3, -7, -6, 0],
    ('hip', 'y'): [0, -6, -3, -4, -3, -4, -4, -4, 0],
    ('hip', 'rotate'): [0, -1.2, 1.6, 0.8, 1.6, 0.8, 2.0, 1.8, 0],
    ('spine', 'rotate'): [0, -1.2, 1.8, 1.0, 1.8, 1.0, 2.2, 2.0, 0],
    ('chest', 'rotate'): [0, -2.0, 2.6, 1.4, 2.6, 1.4, 3.0, 2.6, 0],
    ('clavL', 'rotate'): [0, 1.0, -4.5, -2.5, -5.0, -2.5, -6.0, -5.5, 0],
    ('upperArmL', 'rotate'): [0, 2, -6, -4, -6.5, -4, -7, -7, 0],
    ('handL', 'rotate'): [0, -3, 14, 8, 15, 8, 17, 16, 0],
    ('upperArmR', 'rotate'): [0, -0.5, 1.0, 0.6, 1.0, 0.6, 1.4, 1.2, 0],
    ('foreArmR', 'rotate'): [0, -2, 3, 2, 3, 2, 3.5, 3, 0],
    ('handR', 'rotate'): [0, -2, 3, 2, 3, 2, 3.5, 3, 0],
    ('neck', 'rotate'): [0, -1.0, 1.6, 1.0, 1.6, 1.0, 2.0, 1.8, 0],
    ('head', 'rotate'): [0, -2.0, 3.0, 2.0, 3.0, 2.0, 4.0, 3.5, 0],
  })


def w_celebrate(who):
  """Feature trigger: drop, then two pumps of the baton up off the shoulder
  (tip to the sky), chest out, chin up."""
  c = Clip('celebrate', 2.1)
  ts = [0, 0.30, 0.46, 0.62, 0.80, 0.98, 1.16, 1.55, 2.1]
  kinds = ['rest', 'load', 'strike', 'settle', 'strike', 'settle', 'strike', 'hold', 'rest']
  return beats(c, ts, kinds, {
    ('hip', 'y'): [0, -22, -2, -9, -3, -9, -3, -4, 0],
    ('hip', 'x'): [0, 4, -4, -3, -4, -3, -4, -3, 0],
    ('hip', 'rotate'): [0, 1.6, -1.6, -1.0, -1.6, -1.0, -1.6, -1.2, 0],
    ('spine', 'rotate'): [0, 1.8, -2.0, -1.2, -2.0, -1.2, -2.0, -1.6, 0],
    ('chest', 'rotate'): [0, 2.6, -3.2, -2.0, -3.2, -2.0, -3.2, -2.6, 0],
    ('chest', 'scalex'): [1, 0.99, 1.03, 1.02, 1.03, 1.02, 1.03, 1.025, 1],
    ('clavL', 'rotate'): [0, 1.5, -6, -3, -6, -3, -6, -5, 0],
    ('clavR', 'rotate'): [0, -1.0, 4, 2, 4, 2, 4, 3.5, 0],
    ('upperArmL', 'rotate'): [0, 2, -6, -4, -7, -4, -7, -6, 0],
    ('handL', 'rotate'): [0, 4, -15, -8, -16, -8, -16, -14, 0],
    ('upperArmR', 'rotate'): [0, -0.5, 1.5, 1.0, 1.5, 1.0, 1.5, 1.2, 0],
    ('foreArmR', 'rotate'): [0, -3, 6, 3, 6, 3, 6, 5, 0],
    ('handR', 'rotate'): [0, -2, 5, 3, 5, 3, 5, 4, 0],
    ('neck', 'rotate'): [0, 2.0, -3.2, -2.2, -3.2, -2.2, -3.2, -2.8, 0],
    ('head', 'rotate'): [0, 3.0, -6.5, -4.0, -6.5, -4.0, -6.5, -5.5, 0],
  })


def w_look(who):
  """Searchlight lands: a glance at the beam and a tighter grip on the baton."""
  c = Clip('look', 0.8)
  ts = [0, 0.12, 0.22, 0.46, 0.8]
  kinds = ['rest', 'load', 'strike', 'hold', 'rest']
  return beats(c, ts, kinds, {
    ('chest', 'rotate'): [0, -0.4, 1.2, 1.0, 0],
    ('neck', 'rotate'): [0, -0.6, 2.0, 1.6, 0],
    ('head', 'rotate'): [0, -1.2, 4.0, 3.4, 0],
    ('handL', 'rotate'): [0, 1, 4, 3, 0],
  })


def rom(who):
  """QA only: each joint to its extreme in turn (not shipped)."""
  c = Clip('rom', 8.0)
  if who == 'prisoner':
    seq = [('clavL', 'rotate', -7), ('clavR', 'rotate', 7), ('head', 'rotate', -8), ('head', 'rotate', 7),
           ('chest', 'rotate', -4.5), ('hip', 'y', -28), ('upperArmL', 'rotate', 1.6), ('foreArmR', 'rotate', -1.6)]
  else:
    seq = [('handL', 'rotate', 18), ('upperArmL', 'rotate', -7), ('handL', 'rotate', 27), ('handL', 'rotate', -15),
           ('foreArmR', 'rotate', 8), ('head', 'rotate', -8), ('hip', 'y', -26), ('clavL', 'rotate', -7)]
  for i, (b, ch, v) in enumerate(seq):
    ks = [(0, 0, 'smooth')] + ([(i, 0, 'smooth')] if i else []) + [(i + 0.5, v, 'smooth'), (i + 1, 0, 'linear')]
    if i + 1 < 8: ks.append((8, 0, 'linear'))
    c.keys(b, ch, ks)
  return c


CLIPS = {
  'prisoner': [idle, p_nod, p_chuckle, p_celebrate, p_look, p_flick, p_enter, rom],
  'warden': [idle, w_tap, w_point, w_celebrate, w_look, rom],
}
REACTIONS = {
  'prisoner': {'win': 'flick', 'winBig': 'chuckle', 'trigger': 'celebrate', 'wild': 'look', 'nearMiss': 'nod', 'enter': 'enter'},
  'warden': {'win': 'tap', 'winBig': 'point', 'trigger': 'celebrate', 'wild': 'look'},
}
