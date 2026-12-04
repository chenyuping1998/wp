"""Hard Time cast v6 rig (2026-11-12): Turf War's v6 recipe on Hard Time's art.

Stone 2026-11-11: 「人物動作跟節奏那些全部學 turf 複製成功經驗」. Turf's v6
(wp/apps/TurfWar/design/cast_v6/build_v6.py) is the rig that finally passed
there; this is the same method, written for the prisoner (MG) and the warden
(FG) instead of Turf's boxers:

* Skeleton: hip > spine > chest > neck > head, a clavicle per side (shoulders
  shrug and roll), arm and leg chains, IK-planted shoes, physics chains for
  hanging accessories (towel, keys, whistle).
* Weights: per drawing, a harmonic (Laplace) field over that drawing's own mesh
  graph, pinned only on bone cores. Joints blend smoothly over the free
  vertices between cores.
* Seams: where one drawing lies on another at a joint (head on collar, arm
  root on shoulder, forearm on elbow, the radio cord on chest and sleeve), the
  TOP drawing's vertices there are pinned to the BOTTOM drawing's own weights,
  so an edge never slides over the picture under it.

The drawings come from compose.py (the repaired Spine-v2 pieces merged into a
few whole drawings). Side names are IMAGE sides: L = screen-left (the board
side: both figures look left, and stand right of the board unmirrored).

Writes design/cast_v6/out/<who>/rig.base.json (no animations); motions.py adds
the clips, finalize.mjs checks and installs.
Run: /Applications/anaconda3/bin/python3 design/cast_v6/build_v6.py [prisoner|warden]
"""
from pathlib import Path
import json, sys, math
import numpy as np
from PIL import Image
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy import ndimage
from matplotlib.path import Path as Poly

D = Path(__file__).resolve().parent
APP = D.parent.parent
SRC = D / 'src'
PIECES = D / 'pieces'
OUT = D / 'out'
CANVAS = (1024, 2048)

# Canvas px, y down.
SPEC = {
  'prisoner': {
    'origin': (541, 1768),
    'P': {
      'hip': (541, 956), 'waist': (541, 788), 'chest': (541, 540), 'neck': (541, 405),
      'head': (536, 345), 'headTop': (540, 175), 'face': (505, 265),
      # L = image-left arm (forearm UNDER, its hand on the right bicep)
      'shoulderL': (338, 455), 'elbowL': (300, 690), 'wristL': (630, 590), 'fistL': (708, 562),
      # R = image-right arm (forearm OVER, its hand on the left bicep)
      'shoulderR': (745, 455), 'elbowR': (748, 682), 'wristR': (478, 632), 'fistR': (398, 606),
      'hipL': (440, 1000), 'kneeL': (432, 1365), 'ankleL': (425, 1700), 'toeL': (300, 1748),
      'hipR': (625, 1000), 'kneeR': (662, 1365), 'ankleR': (700, 1700), 'toeR': (795, 1750),
    },
    'slots': [
      ('body', 'body', {}),
      ('towel', 'beneath', {'from': ['body']}),
      ('arms_upper', 'upper_arms', {}),
      ('fore_under', 'forearm', {'side': 'L', 'over': 'arms_upper'}),
      ('fore_over', 'forearm', {'side': 'R', 'over': 'arms_upper'}),
      ('head', 'head', {}),
      ('blink', 'copy', {'from': 'head'}),
    ],
    # under each arm's root the shoulder follows that side's clavicle
    'arm_slots': {'L': 'arms_upper', 'R': 'arms_upper'},
    'chains': [
      # the towel (its own drawing) hangs over the right shoulder, behind the
      # right upper arm: everything down to the arm's bottom rides the jacket
      # under it; from there the free end swings
      {'name': 'towel', 'slot': 'towel', 'parent': 'chest', 'pts': [(718, 600), (726, 720), (738, 845)], 'fall': 24,
       'piece': 'towel', 'colour': 'piece', 'ramp': 'tip', 'rotate': 0.32, 'strength': 95,
       'inertia': 0.6, 'damping': 0.88, 'limit': 300},
    ],
    'torso_half': 190, 'chest_r': 135,
    'crotch': (530, 1015),
  },
  'warden': {
    'origin': (495, 1870),
    'P': {
      'hip': (495, 962), 'waist': (495, 783), 'chest': (495, 540), 'neck': (493, 388),
      'head': (490, 320), 'headTop': (490, 85), 'face': (432, 232),
      # L = baton arm: upper arm behind the torso, forearm raised in front of
      # it, fist on the shoulder holding the baton
      'shoulderL': (365, 452), 'elbowL': (228, 636), 'wristL': (282, 458), 'fistL': (318, 392),
      # R = free arm hanging by the side
      'shoulderR': (690, 452), 'elbowR': (781, 772), 'wristR': (798, 935), 'fistR': (782, 1060),
      'hipL': (395, 1000), 'kneeL': (388, 1385), 'ankleL': (368, 1762), 'toeL': (268, 1812),
      'hipR': (585, 1000), 'kneeR': (638, 1380), 'ankleR': (652, 1790), 'toeR': (768, 1842),
    },
    'slots': [
      ('bat_upper', 'arm_behind', {'side': 'L'}),
      ('body', 'body', {}),
      ('free_arm', 'arm', {'side': 'R'}),
      ('cord', 'beneath', {'from': ['free_arm', 'body']}),
      ('head', 'head', {}),
      ('blink', 'copy', {'from': 'head'}),
      ('bat_fore', 'regions', {'side': 'L', 'over': 'bat_upper'}),
    ],
    'arm_slots': {'L': 'bat_upper', 'R': 'free_arm'},
    # bat_fore: the raised forearm is drawn IN FRONT of its own upper arm (the
    # elbow is folded flat toward the camera), so ownership cannot come from
    # distances to the bone lines — the cores are drawn regions instead.
    'regions': {
      'bat_fore': [
        # fist + baton + fingers: everything above the skin/cuff boundary
        ('handL', [(200, 240), (445, 240), (445, 425), (330, 432), (300, 440), (262, 438), (236, 426), (200, 392)]),
        # forearm: the cuff and the sleeve below it, the front of the arm
        ('foreArmL', [(224, 456), (262, 464), (300, 467), (330, 462), (330, 520), (300, 590), (262, 612), (232, 560), (224, 500)]),
        # upper arm: the outer sleeve left of the forearm, down to the elbow
        ('upperArmL', [(180, 474), (220, 474), (222, 560), (214, 600), (180, 600)]),
      ],
    },
    'chains': [
      {'name': 'keys', 'parent': 'hip', 'pts': [(372, 806), (370, 870), (368, 936)], 'fall': 28,
       'piece': 'keys', 'colour': 'brass', 'ramp': 'tip', 'rotate': 0.6, 'strength': 80,
       'inertia': 0.7, 'damping': 0.8, 'limit': 300},
      # it lies on the shirt: a wide fall-off and a small swing, or the cloth
      # beside its tip folds (11-12 gate)
      {'name': 'whistle', 'parent': 'chest', 'pts': [(488, 545), (490, 600), (492, 664)], 'fall': 30,
       'piece': 'whistle', 'colour': 'brass', 'ramp': 'tip', 'rotate': 0.4, 'strength': 110,
       'inertia': 0.6, 'damping': 0.82, 'limit': 300},
    ],
    'torso_half': 200, 'chest_r': 140,
    'crotch': (490, 1050),
  },
}

SIDES = 'LR'
BONES = [
  ('hip', 'root', 'hip', 'waist', {}),
  ('spine', 'hip', 'waist', 'chest', {}),
  ('chest', 'spine', 'chest', 'neck', {}),
  ('neck', 'chest', 'neck', 'head', {}),
  ('head', 'neck', 'head', 'headTop', {}),
]
for s in SIDES:
  BONES += [
    ('clav' + s, 'chest', 'neck', 'shoulder' + s, {}),
    ('upperArm' + s, 'clav' + s, 'shoulder' + s, 'elbow' + s, {}),
    ('foreArm' + s, 'upperArm' + s, 'elbow' + s, 'wrist' + s, {}),
    ('hand' + s, 'foreArm' + s, 'wrist' + s, 'fist' + s, {}),
  ]
for s in SIDES:
  BONES += [
    ('thigh' + s, 'hip', 'hip' + s, 'knee' + s, {}),
    ('shin' + s, 'thigh' + s, 'knee' + s, 'ankle' + s, {}),
    # the shoe only follows the ankle: it keeps its own angle and size while
    # the leg above it compresses
    ('foot' + s, 'shin' + s, 'ankle' + s, 'toe' + s, {'inherit': 'onlyTranslation'}),
  ]
# Legs: both figures stand STRAIGHT-legged (Turf's boxers crouch). A two-bone
# IK on a straight leg throws the knee sideways — an 11 px hip dip moved it
# ~60 px, a 22 px crouch ~85 px, both knees the same way (11-12 render). As in
# Hard Time's own 10-20 rig, each segment instead aims at its target with a
# one-bone IK that compresses: the thigh at a knee target that moves half as
# far as the hips (assemble.py keys it from the hip tracks), the shin at the
# planted ankle. The dip is shared by the two segments (~3% each), knees stay
# on the leg's line and the shoes never slide.
BONES += [('kneeTgt' + s, 'root', 'knee' + s, None, {}) for s in SIDES]
BONES += [('ikFoot' + s, 'root', 'ankle' + s, None, {}) for s in SIDES]
DEFORM = [b[0] for b in BONES if not b[0].startswith(('ik', 'kneeTgt'))]
CELLS = {'body': 12, 'head': 10, 'blink': 6, 'cord': 8, 'towel': 8}
CELL_DEFAULT = 9


def load_alpha(who, slot):
  a = np.asarray(Image.open(SRC / who / f'{slot}.png').convert('RGBA'))[:, :, 3].copy()
  lab, k = ndimage.label(a > 0, structure=np.ones((3, 3)))
  if k > 1:
    sizes = ndimage.sum(np.ones_like(a), lab, range(1, k + 1))
    mx = ndimage.maximum(a, lab, range(1, k + 1))
    big = sizes >= 400
    near = ndimage.binary_dilation(np.isin(lab, 1 + np.nonzero(big)[0]), iterations=4)
    for i in range(1, k + 1):
      if big[i - 1]:
        continue
      m = lab == i
      if mx[i - 1] <= 4:
        a[m] = 0          # invisible dust: neither meshed nor shipped
      else:
        # a sliver of the outline a pixel off the drawing (seen at both elbow
        # tips) is ink, not debris: it stays and is meshed with the drawing
        assert (m & near).any(), f'{who}/{slot}: detached visible fragment (alpha {mx[i-1]}, {sizes[i-1]} px)'
        a[m & ~ndimage.binary_dilation(m, iterations=0)] = a[m & ~ndimage.binary_dilation(m, iterations=0)]
  return a


def seg_td(P, a, b):
  a, b = np.asarray(a, float), np.asarray(b, float)
  d = b - a
  t = ((P - a) @ d) / max(1e-9, d @ d)
  q = a + np.clip(t, 0, 1)[:, None] * d
  return t, np.linalg.norm(P - q, axis=1)


def grid_mesh(alpha, CELL):
  ys, xs = np.nonzero(alpha)
  x0, y0 = max(0, xs.min() - 2), max(0, ys.min() - 2)
  x1, y1 = min(alpha.shape[1], xs.max() + 3), min(alpha.shape[0], ys.max() + 3)
  nx, ny = -(-(x1 - x0) // CELL), -(-(y1 - y0) // CELL)
  gx = np.minimum(x0 + np.arange(nx + 1) * CELL, x1)
  gy = np.minimum(y0 + np.arange(ny + 1) * CELL, y1)
  index, verts, tris = {}, [], []

  def vid(i, k):
    if (i, k) not in index:
      index[(i, k)] = len(verts); verts.append((float(gx[i]), float(gy[k])))
    return index[(i, k)]
  for k in range(ny):
    for i in range(nx):
      if alpha[gy[k]:max(gy[k] + 1, gy[k + 1]), gx[i]:max(gx[i] + 1, gx[i + 1])].any():
        v00, v10, v01, v11 = vid(i, k), vid(i + 1, k), vid(i, k + 1), vid(i + 1, k + 1)
        tris += [v00, v10, v11, v00, v11, v01]
  return np.asarray(verts), np.asarray(tris, np.int64).reshape(-1, 3), (x0, y0, x1, y1)


def laplacian(n, tris):
  e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
  e = np.unique(np.sort(e, 1), axis=0)
  A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n))
  A = (A + A.T).tocsr(); A.data[:] = 1
  return sp.diags(np.asarray(A.sum(1)).ravel()) - A, A


def geodesic(V, T, seeds):
  e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
  e = np.unique(np.sort(e, 1), axis=0)
  w = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
  G = sp.coo_matrix((w, (e[:, 0], e[:, 1])), shape=(len(V), len(V))).tocsr()
  if not np.any(seeds):
    return np.full(len(V), np.inf)
  return dijkstra(G, directed=False, indices=np.nonzero(seeds)[0], min_only=True)


def harmonic(V, tris, anchors, nb):
  """anchors: dict vertex -> weight vector (nb). Returns n x nb. Mesh islands
  with no anchor take the weights of the nearest solved vertex."""
  n = len(V)
  L, A = laplacian(n, tris)
  W = np.zeros((n, nb))
  fixed = np.zeros(n, bool)
  for v, w in anchors.items():
    W[v] = w; fixed[v] = True
  ncomp, lab = connected_components(A, directed=False)
  orphans = []
  for c in range(ncomp):
    members = np.nonzero(lab == c)[0]
    if not fixed[members].any():
      orphans.append(members)
  for members in orphans:
    fixed[members] = True
  u = np.nonzero(~fixed)[0]; a = np.nonzero(fixed)[0]
  if len(u):
    Luu = L[u][:, u].tocsc(); Lua = L[u][:, a]
    solve = spla.factorized(Luu)
    rhs = -(Lua @ W[a])
    for k in range(nb):
      W[u, k] = solve(np.ascontiguousarray(rhs[:, k]))
  W = np.clip(W, 0, None)
  if orphans:
    allo = np.concatenate(orphans); keep = np.setdiff1d(np.arange(n), allo)
    for members in orphans:
      print('  orphan island', len(members), 'verts at', V[members].mean(0).round())
      for v in members:
        W[v] = W[keep[np.argmin(((V[keep] - V[v]) ** 2).sum(1))]]
  return W / W.sum(1, keepdims=True).clip(min=1e-9)


def smooth_zone(V, T, W, zone, passes, reach):
  _, A = laplacian(len(V), T)
  deg = np.asarray(A.sum(1)).ravel().clip(min=1)
  near = geodesic(V, T, zone) <= reach
  for _ in range(passes):
    avg = (A @ W) / deg[:, None]
    W = np.where(near[:, None], 0.5 * W + 0.5 * avg, W)
  return W / W.sum(1, keepdims=True).clip(min=1e-9)


def alpha_at(alpha, P):
  xi = np.clip(np.round(P[:, 0]).astype(int), 0, alpha.shape[1] - 1)
  yi = np.clip(np.round(P[:, 1]).astype(int), 0, alpha.shape[0] - 1)
  return alpha[yi, xi]


def covered(alpha, P, r=4):
  """True where the drawing is solid within r px of each point (all samples)."""
  ok = np.ones(len(P), bool)
  for dx in (-r, 0, r):
    for dy in (-r, 0, r):
      ok &= alpha_at(alpha, P + (dx, dy)) > 200
  return ok


def interp_weights(P, mesh, names_to):
  """Weights of a solved mesh at canvas points P, over names_to (bones the
  target does not have fold to their parent). Points off the mesh take the
  nearest vertex."""
  V, T, W, names = mesh['verts'], mesh['tris'], mesh['W'], mesh['names']
  out = np.zeros((len(P), len(names_to)))
  parent = {b[0]: b[1] for b in BONES}
  parent.update(CHAIN_PARENT)

  def fold(n):
    while n not in names_to:
      n = parent[n]
    return n
  col = [names_to.index(fold(n)) for n in names]
  x0, y0 = mesh['box'][:2]
  CELL = mesh['cell']
  cell = {}
  for ti, (a, b, c) in enumerate(T):
    i = int((V[a][0] - x0) // CELL); k = int((V[a][1] - y0) // CELL)
    cell.setdefault((i, k), []).append(ti)
  for pi, p in enumerate(P):
    key = (int((p[0] - x0) // CELL), int((p[1] - y0) // CELL))
    done = False
    for ti in cell.get(key, []):
      a, b, c = T[ti]
      pa, pb, pc = V[a], V[b], V[c]
      d = (pb[1] - pc[1]) * (pa[0] - pc[0]) + (pc[0] - pb[0]) * (pa[1] - pc[1])
      l1 = ((pb[1] - pc[1]) * (p[0] - pc[0]) + (pc[0] - pb[0]) * (p[1] - pc[1])) / d
      l2 = ((pc[1] - pa[1]) * (p[0] - pc[0]) + (pa[0] - pc[0]) * (p[1] - pc[1])) / d
      l3 = 1 - l1 - l2
      if min(l1, l2, l3) >= -1e-6:
        w = l1 * W[a] + l2 * W[b] + l3 * W[c]
        done = True; break
    if not done:
      w = W[np.argmin(((V - p) ** 2).sum(1))]
    np.add.at(out[pi], col, w)
  return out


CHAIN_PARENT = {}


def chain_mask(who, ch, alpha_shape):
  """The accessory's own drawn pixels: the v2 piece it was cut as, narrowed
  to its material colour (the cut pieces carry a strip of the cloth behind)."""
  L = json.loads((PIECES / f'{who}_spine_v2' / 'layers.json').read_text())
  l = next(x for x in L['layers'] if x['name'] == ch['piece'])
  im = np.asarray(Image.open(PIECES / f'{who}_spine_v2' / l['texture']).convert('RGBA')).astype(int)
  can = np.zeros(alpha_shape + (4,), int)
  x, y = l['crop'][:2]
  can[y:y + im.shape[0], x:x + im.shape[1]] = im
  r, g, b, a = [can[..., i] for i in range(4)]
  if ch['colour'] == 'piece':
    # the piece is the accessory alone (outline included, no cloth strip)
    m = a > 128
  else:  # brass / gold metal
    m = (a > 128) & (r > 90) & (r > b + 25) & (g > b + 5)
  m = ndimage.binary_closing(m, iterations=3)
  m = ndimage.binary_opening(m, iterations=1)
  lab, k = ndimage.label(m)
  if k > 1:
    sizes = ndimage.sum(m, lab, range(1, k + 1))
    m = np.isin(lab, 1 + np.nonzero(sizes >= 0.05 * sizes.max())[0])
  return ndimage.binary_dilation(m, iterations=3)   # + its ink outline


def add_chains(V, W, names, chains):
  """Blend each hanging accessory's own bones into the weights: full inside its
  drawn pixels, fading over `fall` px, ramped along its length ('tip': the
  free end swings; 'loop': both ends fixed, middle sways)."""
  names = list(names)
  for ch in chains:
    pts = np.asarray(ch['pts'], float); nseg = len(pts) - 1
    seglen = np.linalg.norm(np.diff(pts, axis=0), axis=1); L = seglen.sum(); cum = np.concatenate([[0], np.cumsum(seglen)])
    best = np.full(len(V), np.inf); u = np.zeros(len(V))
    for k in range(nseg):
      t, d = seg_td(V, pts[k], pts[k + 1])
      upd = d < best; best = np.where(upd, d, best); u = np.where(upd, (cum[k] + np.clip(t, 0, 1) * seglen[k]) / L, u)
    dist = ndimage.distance_transform_edt(~ch['mask'])
    xi = np.clip(V[:, 0].astype(int), 0, dist.shape[1] - 1); yi = np.clip(V[:, 1].astype(int), 0, dist.shape[0] - 1)
    f = np.clip((ch['fall'] - dist[yi, xi]) / ch['fall'], 0, 1)
    f = f * f * (3 - 2 * f)
    # nothing past the free end hangs from it: the cloth below the towel's
    # tip was dragged along and folded when it swung (11-12 gate)
    tEnd, _ = seg_td(V, pts[-2], pts[-1])
    past = (tEnd - 1) * seglen[-1]
    f = f * np.clip(1 - past / 6, 0, 1)
    if ch['ramp'] == 'tip':
      r = np.clip(u / 0.35, 0, 1); r = r * r * (3 - 2 * r)
    else:
      r = np.sin(np.pi * np.clip(u, 0, 1)) ** 1.5
    a = f * r
    bones = [f"{ch['name']}{i + 1}" for i in range(nseg)]
    names += bones
    W = np.concatenate([W * (1 - a)[:, None], np.zeros((len(V), nseg))], 1)
    mids = (cum[:-1] + seglen / 2) / L
    hat = np.stack([np.clip(1 - np.abs(u - m) / (seglen[k] / L), 0, 1) for k, m in enumerate(mids)], 1)
    hat[u <= mids[0], 0] = 1; hat[u >= mids[-1], -1] = 1
    hat /= hat.sum(1, keepdims=True).clip(min=1e-9)
    W[:, -nseg:] = hat * a[:, None]
  return W, names


def build(who):
  spec = SPEC[who]; Pj = {k: np.asarray(v, float) for k, v in spec['P'].items()}
  ox, oy = spec['origin']
  S = lambda p: (float(p[0]) - ox, oy - float(p[1]))
  world = {'root': {'x': 0.0, 'y': 0.0, 'rot': 0.0}}
  bones = [{'name': 'root'}]
  for name, parent, h, t, extra in BONES:
    hx, hy = S(Pj[h])
    rot = 0.0; length = 0.0
    if t:
      tx, ty = S(Pj[t]); rot = math.degrees(math.atan2(ty - hy, tx - hx)); length = math.hypot(tx - hx, ty - hy)
    pw = world[parent]
    dx, dy = hx - pw['x'], hy - pw['y']
    c, s = math.cos(math.radians(-pw['rot'])), math.sin(math.radians(-pw['rot']))
    world[name] = {'x': hx, 'y': hy, 'rot': rot}
    b = {'name': name, 'parent': parent, 'x': round(c * dx - s * dy, 3), 'y': round(s * dx + c * dy, 3),
         'rotation': round(rot - pw['rot'], 3)}
    if length: b['length'] = round(length, 3)
    b.update(extra)
    if name.startswith(('ik', 'kneeTgt')): b['color'] = 'ff3f00ff'
    bones.append(b)
  for ch in spec.get('chains', []):
    parent = ch['parent']
    for i in range(len(ch['pts']) - 1):
      name = f"{ch['name']}{i + 1}"
      hx, hy = S(ch['pts'][i]); tx, ty = S(ch['pts'][i + 1])
      rot = math.degrees(math.atan2(ty - hy, tx - hx)); length = math.hypot(tx - hx, ty - hy)
      pw = world[parent]
      dx, dy = hx - pw['x'], hy - pw['y']
      c, s_ = math.cos(math.radians(-pw['rot'])), math.sin(math.radians(-pw['rot']))
      world[name] = {'x': hx, 'y': hy, 'rot': rot}
      CHAIN_PARENT[name] = parent
      bones.append({'name': name, 'parent': parent, 'x': round(c * dx - s_ * dy, 3), 'y': round(s_ * dx + c * dy, 3),
                    'rotation': round(rot - pw['rot'], 3), 'length': round(length, 3), 'color': '4cc9f0ff'})
      parent = name
  for b in bones:
    if b.get('inherit') in ('noRotationOrReflection', 'onlyTranslation'):
      b['rotation'] = round(world[b['name']]['rot'], 3)

  slots = spec['slots']
  alphas = {slot: load_alpha(who, slot) for slot, _, _ in slots}
  meshes = {}
  names = list(DEFORM)
  nb = len(names)
  idx = {n: i for i, n in enumerate(names)}

  def onehot(bone):
    w = np.zeros(nb); w[idx[bone]] = 1; return w

  def core(P, a, b, t0, t1, r):
    t, d = seg_td(P, Pj[a], Pj[b]); return (t >= t0) & (t <= t1) & (d <= r)

  # solve order: bodies before what lies on them
  order = sorted(slots, key=lambda s: {'body': 0, 'upper_arms': 1, 'arm': 1, 'arm_behind': 1}.get(s[1], 2))
  for slot, kind, opt in order:
    alpha = alphas[slot]
    V, T, box = grid_mesh(alpha > 0, CELLS.get(slot, CELL_DEFAULT))
    n = len(V)
    anchors = {}

    def pin(mask, bone_or_rows, overwrite=False):
      rows = np.repeat(onehot(bone_or_rows)[None], n, 0) if isinstance(bone_or_rows, str) else bone_or_rows
      for v in np.nonzero(mask)[0]:
        if overwrite or v not in anchors: anchors[v] = rows[v]

    def arm_cores(side, mask=None, upper_only=False, t_up=(0.22, 0.88)):
      m = np.ones(n, bool) if mask is None else mask
      sh = Pj['shoulder' + side]
      d0 = np.linalg.norm(V - sh, axis=1)
      g = geodesic(V, T, m & (d0 <= d0[m].min() + 14))
      tU, dU = seg_td(V, Pj['shoulder' + side], Pj['elbow' + side])
      tL, dL = seg_td(V, Pj['elbow' + side], Pj['wrist' + side])
      tH, dH = seg_td(V, Pj['wrist' + side], Pj['fist' + side])
      pin(m & (g < 34), 'clav' + side)
      if upper_only:
        pin(m & (tU > t_up[0]) & (tU < 1.05) & (dU < 150) & (g > 70), 'upperArm' + side)
        return
      dmin = np.minimum(np.minimum(dU, dL), dH)
      own = lambda d: d <= dmin + 1e-6
      gap = lambda d, *others: np.min(np.stack(others), 0) - d > 18
      pin(m & own(dU) & gap(dU, dL, dH) & (tU > t_up[0]) & (tU < t_up[1]) & (dU < 150) & (g > 70), 'upperArm' + side)
      pin(m & own(dL) & gap(dL, dU, dH) & (tL > 0.25) & (tL < 0.85) & (dL < 95), 'foreArm' + side)
      pin(m & own(dH) & (tH > 0.1) & (dH < 110), 'hand' + side)

    if kind == 'body':
      pin(np.linalg.norm(V - Pj['chest'], axis=1) < spec['chest_r'], 'chest')
      h = spec['torso_half']
      band = (np.abs(V[:, 1] - Pj['waist'][1]) < 22) & (np.abs(V[:, 0] - Pj['waist'][0]) < h)
      pin(band, 'spine')
      pin(core(V, 'hipL', 'hipR', -0.3, 1.3, 45), 'hip')
      # collar / neck under the head drawing rides the neck: the head copies
      # these weights where it lies on them
      pin(covered(alphas['head'], V, 3) & (V[:, 1] < Pj['neck'][1] + 12), 'neck')
      # shoulders: what lies under (or over) each arm's root turns with its
      # clavicle
      for s in SIDES:
        arm = alphas[spec['arm_slots'][s]]
        tS, dS = seg_td(V, Pj['shoulder' + s], Pj['elbow' + s])
        pin(covered(arm, V) & (tS < 0.3) & (dS < 150) & (np.linalg.norm(V - Pj['shoulder' + s], axis=1) < 120), 'clav' + s)
        pin(np.linalg.norm(V - Pj['shoulder' + s], axis=1) < 60, 'clav' + s)
      # legs (Turf 11-09: thigh and shin each stay straight, a short band at
      # the drawn knee blends; knee bones on the drawn knee centres)
      # Hard Time's figures stand with their legs close (Turf's boxers were
      # wide apart): a vertex belongs to a leg only when that leg is clearly
      # the nearer one, or the inside of one thigh gets pinned to the other
      # (a triangle there flipped in the celebrate crouch, 11-12 gate).
      legd = {}
      for s in SIDES:
        legd[s] = np.minimum(seg_td(V, Pj['hip' + s], Pj['knee' + s])[1], seg_td(V, Pj['knee' + s], Pj['ankle' + s])[1])
      for s in SIDES:
        o = 'R' if s == 'L' else 'L'
        mine = legd[s] < legd[o] - 30
        tT, dT = seg_td(V, Pj['hip' + s], Pj['knee' + s])
        tS, dS = seg_td(V, Pj['knee' + s], Pj['ankle' + s])
        # the core stays near the bone line: inner thigh by the crotch blends
        # with the hip (a 140 px core squashed the warden's crotch in the
        # celebrate crouch, 11-12 gate)
        pin(mine & (tT > 0.24) & (tT < 0.80) & (dT < 80) & (dT < dS - 25), 'thigh' + s)
        pin(mine & (tS > 0.22) & (tS < 0.88) & (dS < 140) & (dS < dT - 25), 'shin' + s)
        tA, dA = seg_td(V, Pj['ankle' + s], Pj['toe' + s])
        pin(mine & (tA > 0.0) & (dA < 120) & (V[:, 1] > Pj['ankle' + s][1] + 12), 'foot' + s)
    elif kind == 'upper_arms':
      mid = (Pj['shoulderL'][0] + Pj['shoulderR'][0]) / 2
      for s in SIDES:
        m = (V[:, 0] < mid) if s == 'L' else (V[:, 0] >= mid)
        arm_cores(s, m, upper_only=True, t_up=(0.25, 1.05))
    elif kind == 'arm':
      arm_cores(opt['side'])
    elif kind == 'arm_behind':
      s = opt['side']
      # the root hidden under the torso moves exactly like the torso over it,
      # so it can never peek out from under the shoulder
      hidden = covered(alphas['body'], V, 3)
      far = geodesic(V, T, ~hidden) > 26 if (~hidden).any() else np.ones(n, bool)
      root = hidden & far
      pin(root, interp_weights(V, meshes['body'], names))
      # the arm's own core keeps 40 px (along the mesh) from that root, so the
      # sleeve blends out from under the torso instead of tearing at its edge
      # (celebrate's raised arm stretched a cell 7x there, 11-12 gate)
      arm_cores(s, geodesic(V, T, root) > 40, upper_only=True, t_up=(0.35, 1.05))
    elif kind == 'forearm':
      s = opt['side']
      over = covered(alphas[opt['over']], V, 3)
      tL, dL = seg_td(V, Pj['elbow' + s], Pj['wrist' + s])
      tH, dH = seg_td(V, Pj['wrist' + s], Pj['fist' + s])
      # the elbow end lies on its own upper arm: it moves with it
      pin(over & (tL < 0.18) & (np.linalg.norm(V - Pj['elbow' + s], axis=1) < 90),
          interp_weights(V, meshes[opt['over']], names))
      pin((tL > 0.3) & (tL < 0.86) & (dL < 90), 'foreArm' + s)
      pin((tH > 0.12) & (dH < 100), 'hand' + s)
    elif kind == 'regions':
      s = opt['side']
      for bone, poly in spec['regions'][slot]:
        pin(Poly(poly).contains_points(V), bone)
      over = covered(alphas[opt['over']], V, 3)
      pin(over & (np.linalg.norm(V - Pj['elbow' + s], axis=1) < 40), interp_weights(V, meshes[opt['over']], names))
    elif kind == 'head':
      over = covered(alphas['body'], V, 3)
      pin(over, interp_weights(V, meshes['body'], names), overwrite=True)
      clear = geodesic(V, T, over) > 45 if over.any() else np.ones(n, bool)
      pin((np.linalg.norm(V - Pj['face'], axis=1) < 95) & ~over & clear, 'head')
      pin(core(V, 'head', 'headTop', 0.3, 1.1, 110) & ~over & clear, 'head')
    elif kind == 'copy':
      pin(np.ones(n, bool), interp_weights(V, meshes[opt['from']], names), overwrite=True)
    elif kind == 'beneath':
      # every vertex moves with whatever it lies on (the sleeve under the
      # cord's cloth strip turns with the arm, the rest rides the chest)
      done = np.zeros(n, bool)
      for src in opt['from']:
        cov = covered(alphas[src], V, 2) & ~done
        pin(cov, interp_weights(V, meshes[src], names))
        done |= cov
      pin(~done, interp_weights(V, meshes[opt['from'][-1]], names))
    W = harmonic(V, T, anchors, nb)
    if kind == 'body':
      # Below the crotch each leg is its own cloth: the inside of one leg may
      # not carry the other leg's bones. Harmonic weights diffuse across the
      # crotch, and 10% of thighR on the left leg's inner edge kinked that
      # outline in the warden's celebrate crouch (11-12). Ramped in over 20 px
      # either side of the crotch so the seam itself does not tear.
      cx, cy = spec['crotch']
      ax, ay = (Pj['ankleL'] + Pj['ankleR']) / 2
      gx = cx + (ax - cx) * np.clip((V[:, 1] - cy) / (ay - cy), 0, 1)
      ramp = np.clip((V[:, 1] - (cy - 20)) / 40, 0, 1)
      for s, o in (('L', 'R'), ('R', 'L')):
        side = (V[:, 0] < gx) if s == 'L' else (V[:, 0] >= gx)
        for part in ('thigh', 'shin', 'foot'):
          k = idx[part + o]
          W[side, k] *= 1 - ramp[side]
      W = W / W.sum(1, keepdims=True).clip(min=1e-9)
    mnames = list(names)
    here = [ch for ch in spec.get('chains', []) if ch.get('slot', 'body') == slot]
    if here:
      chains = []
      for ch in here:
        ch = dict(ch); ch['mask'] = chain_mask(who, ch, alpha.shape)
        chains.append(ch)
      W, mnames = add_chains(V, W, names, chains)
    meshes[slot] = {'verts': V, 'tris': T, 'W': W, 'names': mnames, 'box': box,
                    'cell': CELLS.get(slot, CELL_DEFAULT), 'anchors': len(anchors)}
    print(who, slot, kind, 'verts', n, 'tris', len(T), 'anchors', len(anchors))
  return bones, world, meshes, (ox, oy)


def emit(who):
  bones, world, meshes, (ox, oy) = build(who)
  out = OUT / who; out.mkdir(parents=True, exist_ok=True)
  bone_names = [b['name'] for b in bones]
  attachments, slots, layers = {}, [], []
  for slot, kind, _ in SPEC[who]['slots']:
    m = meshes[slot]
    V, T, W, names = m['verts'], m['tris'], m['W'], m['names']
    raw = np.asarray(Image.open(SRC / who / f'{slot}.png').convert('RGBA'))[:, :, 3] > 0
    ys_, xs_ = np.nonzero(raw)
    x0, y0 = max(0, int(xs_.min()) - 2), max(0, int(ys_.min()) - 2)
    x1, y1 = min(CANVAS[0], int(xs_.max()) + 3), min(CANVAS[1], int(ys_.max()) + 3)
    im = Image.open(SRC / who / f'{slot}.png').convert('RGBA').crop((x0, y0, x1, y1))
    im.save(out / f'{slot}.png', optimize=True)
    verts = []
    for v in range(len(V)):
      w = W[v].copy(); w[w < 0.015] = 0
      top = np.argsort(-w)[:4]; top = [k for k in top if w[k] > 0]
      s = sum(w[k] for k in top)
      verts.append(len(top))
      for k in top:
        bw = world[names[k]]
        px, py = V[v][0] - ox, oy - V[v][1]
        c, sn = math.cos(math.radians(-bw['rot'])), math.sin(math.radians(-bw['rot']))
        dx, dy = px - bw['x'], py - bw['y']
        verts += [bone_names.index(names[k]), round(c * dx - sn * dy, 3), round(sn * dx + c * dy, 3), round(w[k] / s, 4)]
    uvs = []
    for x, y in V:
      uvs += [round((x - x0) / (x1 - x0), 6), round((y - y0) / (y1 - y0), 6)]
    attachments[slot] = {slot: {'type': 'mesh', 'path': slot, 'width': int(x1 - x0), 'height': int(y1 - y0),
                                'uvs': uvs, 'triangles': T.ravel().tolist(), 'vertices': verts}}
    slots.append({'name': slot, 'bone': 'root', 'attachment': slot})
    alpha = np.asarray(im)[:, :, 3] > 16
    ys, xs = np.nonzero(alpha)
    layers.append({'name': slot, 'crop': [int(x0), int(y0), int(x1 - x0), int(y1 - y0)],
                   'inkBox': [int(xs.min() + x0), int(ys.min() + y0), int(xs.max() + x0), int(ys.max() + y0)]})
    np.save(out / f'{slot}.weights.npy', W)
    json.dump({'names': names, 'verts': V.tolist(), 'tris': T.tolist(), 'box': [int(b) for b in m['box']]}, open(out / f'{slot}.mesh.json', 'w'))
  rig = {
    'skeleton': {'spine': '4.3.13', 'x': -ox, 'y': -(CANVAS[1] - oy), 'width': CANVAS[0], 'height': CANVAS[1], 'fps': 30,
                 'hash': f'ht_{who}_v6'},
    'bones': bones, 'slots': slots,
    'constraints': [c for s in SIDES for c in (
      {'name': f'thigh{s}IK', 'type': 'ik', 'bones': [f'thigh{s}'], 'target': f'kneeTgt{s}', 'compress': True, 'stretch': True},
      {'name': f'shin{s}IK', 'type': 'ik', 'bones': [f'shin{s}'], 'target': f'ikFoot{s}', 'compress': True, 'stretch': True},
    )],
    'skins': [{'name': 'default', 'attachments': attachments}],
    'animations': {},
    'cast': {'layers': layers, 'origin': [ox, oy], 'world': world},
  }
  for ch in SPEC[who].get('chains', []):
    for i in range(len(ch['pts']) - 1):
      rig['constraints'].append({'name': f"phys_{ch['name']}{i + 1}", 'type': 'physics', 'bone': f"{ch['name']}{i + 1}",
                                 'rotate': ch['rotate'], 'inertia': ch.get('inertia', 0.5), 'strength': ch.get('strength', 100),
                                 'damping': ch.get('damping', 0.85), 'mass': 1, 'limit': ch.get('limit', 5000)})
  (out / 'rig.base.json').write_text(json.dumps(rig))
  print('wrote', out / 'rig.base.json')


if __name__ == '__main__':
  for w in sys.argv[1:] or ['prisoner', 'warden']:
    CHAIN_PARENT.clear()
    emit(w)
