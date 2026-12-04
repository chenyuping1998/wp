"""Hard Time cast v6 (2026-11-12, Turf War's v6 recipe): merge the repaired
Spine-v2 pieces (design/cast_v6/pieces/<who>_spine_v2) into a few whole
drawings, Turf style — one continuous body drawing (legs, pelvis, torso and
the hanging accessories), arm drawings, the head on top — so every joint bends
inside ONE weighted mesh instead of between two rigid cut-out pieces.

The drawings keep the pieces' stacking exactly; the script proves the slot
stack re-composes the v2 figure pixel for pixel before writing anything.

  /Applications/anaconda3/bin/python3 design/cast_v6/compose.py
Writes design/cast_v6/src/<who>/<drawing>.png (1024x2048 canvas).
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from scipy import ndimage

D = Path(__file__).resolve().parent
APP = D.parent.parent
LAYERS = D / 'pieces'   # the repaired Spine-v2 pieces (moved out of static/ on 11-12)

# slot -> pieces, in draw order (bottom first)
DRAWINGS = {
  'prisoner': [
    ('body', ['thigh_r', 'thigh_l', 'shin_r', 'shin_l', 'shoe_r', 'shoe_l', 'pelvis', 'torso']),
    # its own drawing so the free end can swing without tearing the jacket
    # beside it (merged into the body it folded the jacket's edge, 11-12 gate)
    ('towel', ['towel']),
    ('arms_upper', ['upper_arm_r', 'upper_arm_l']),
    ('fore_under', ['forearm_under']),
    ('fore_over', ['forearm_over']),
    ('head', ['head']),
    ('blink', ['blink']),
  ],
  'warden': [
    ('bat_upper', ['upper_arm_r']),
    ('body', ['thigh_r', 'thigh_l', 'shin_r', 'shin_l', 'shoe_r', 'shoe_l', 'torso', 'pelvis', 'keys', 'whistle']),
    ('free_arm', ['upper_arm_l', 'forearm_l', 'hand_l']),
    ('cord', ['radio_cord']),
    ('head', ['head']),
    ('blink', ['blink']),
    ('bat_fore', ['forearm_r', 'baton', 'fingers_r']),
  ],
}


def pieces(who):
  L = json.loads((LAYERS / f'{who}_spine_v2' / 'layers.json').read_text())
  W, H = L['size']
  out = {}
  for l in L['layers']:
    im = Image.open(LAYERS / f'{who}_spine_v2' / l['texture']).convert('RGBA')
    can = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    can.alpha_composite(im, tuple(l['crop'][:2]))
    out[l['name']] = can
  return L['order'], out


def repair_prisoner(P):
  """Two v2 paint faults the v6 towel would show (2026-11-12 zoom checks):

  1. The towel is its own swinging drawing now, so the jacket edge it hangs
     beside must be clean: rows 813-847 carried a hook of light cloth (with
     its own outline) sticking out past the jacket's ink line, hidden until
     now by the towel tip. That edge band cross-fades between the clean rows
     either side. (The 3-5 px dark falloff along the rest of the edge is the
     outline's own anti-aliasing — trimming it thinned the line, 11-12.)
  2. The v2 inpaint plate on the towel's left fold (fine pattern, staircase
     right edge, STRAIGHT bottom edge at y~732) peeked 5-10 px below the
     forearm — a chord-cut block visible in every shipped build. Those rows
     take the same fold's own weave from 14 rows below (the folds run
     vertically, so the shift joins seamlessly); the plate stays only where
     the arms cover it.
  """
  t = np.asarray(P['torso']).astype(float)
  # rows 813-847: the edge band (x 692-725: the dark side, the outline and
  # its anti-aliasing) cross-fades from clean row 812 to clean row 848, so
  # the outline runs on without the hook, a step or a straight bar; the
  # cloth left of x 692 keeps its own texture
  a, b = t[812, 692:726].copy(), t[848, 692:726].copy()
  for y in range(813, 848):
    f = (y - 812) / (848 - 812)
    f = f * f * (3 - 2 * f)
    t[y, 692:726] = (1 - f) * a + f * b
  # 3. the jacket's left shoulder line tapered into a 12 px grey feather that
  #    floated above the left upper arm's cap (a smudge at the junction in
  #    every frame, 11-12 zoom): the stroke now ends where the arm takes over
  sl = t[428:440, 330:353]
  sl[..., 3] = np.where(sl[..., 3] <= 200, 0, sl[..., 3])
  P['torso'] = Image.fromarray(np.clip(np.round(t), 0, 255).astype(np.uint8))

  w = np.asarray(P['towel']).copy()
  w[712:734, 690:739] = w[726:748, 690:739]
  P['towel'] = Image.fromarray(w)


REPAIRS = {'prisoner': repair_prisoner}


def stack(images):
  can = Image.new('RGBA', images[0].size, (0, 0, 0, 0))
  for im in images:
    can.alpha_composite(im)
  return can


def main():
  for who, slots in DRAWINGS.items():
    order, P = pieces(who)
    flat = [p for _, ps in slots for p in ps]
    assert sorted(flat) == sorted(order), (who, set(order) ^ set(flat))
    before = np.asarray(stack([P[p] for p in order if p != 'blink'])).astype(int)
    if who in REPAIRS:
      REPAIRS[who](P)
    drawings = {slot: stack([P[p] for p in ps]) for slot, ps in slots}
    # blink is an overlay shown only during a blink: compare without it
    want = np.asarray(stack([P[p] for p in order if p != 'blink'])).astype(int)
    changed = np.abs(want - before).max(-1) > 2
    if changed.any():
      ys, xs = np.nonzero(changed)
      print(f'  {who}: repairs change {int(changed.sum())} visible px in x {xs.min()}-{xs.max()}, y {ys.min()}-{ys.max()}')
      Image.fromarray(before.astype(np.uint8)).save(D / 'src' / f'{who}_before_repair.png')
    got = np.asarray(stack([drawings[s] for s, _ in slots if s != 'blink'])).astype(int)
    diff = np.abs(want - got).max()
    assert diff <= 1, f'{who}: re-stacked drawings differ from v2 by {diff}'
    # Specks a drawing carries far from its own body would be left behind the
    # moment the part under them moves (warden: 2 px of outline ink in the
    # torso drawing, closing the corner between the baton arm's forearm and
    # upper-arm outlines). Each speck moves into the topmost drawing whose
    # paint it touches, so it travels with the outline it belongs to; the
    # still figure must stay unchanged.
    names = [s for s, _ in slots if s != 'blink']
    for slot in names:
      arr = np.asarray(drawings[slot]).copy()
      a = arr[..., 3]
      lab, k = ndimage.label(a > 0, structure=np.ones((3, 3)))
      if k < 2:
        continue
      sizes = ndimage.sum(np.ones_like(a), lab, range(1, k + 1))
      big = ndimage.binary_dilation(np.isin(lab, 1 + np.nonzero(sizes >= 400)[0]), iterations=4)
      for i in range(1, k + 1):
        m = lab == i
        if sizes[i - 1] >= 400 or (m & big).any() or a[m].max() <= 4:
          continue
        assert sizes[i - 1] < 40, f'{who}/{slot}: {int(sizes[i-1])} px detached fragment'
        ring = ndimage.binary_dilation(m, iterations=3)
        hosts = [s2 for s2 in names if s2 != slot and (np.asarray(drawings[s2])[..., 3][ring] > 200).any()]
        assert hosts, f'{who}/{slot}: speck touches no other drawing'
        host = hosts[-1]
        h = np.asarray(drawings[host]).copy()
        free = m & (h[..., 3] == 0)
        h[free] = arr[free]
        drawings[host] = Image.fromarray(h)
        arr[m] = 0
        print(f'  {who}/{slot}: moved {int(sizes[i-1])} px speck at {np.argwhere(m).mean(0)[::-1].round()} into {host}')
      drawings[slot] = Image.fromarray(arr)
    got = np.asarray(stack([drawings[s] for s, _ in slots if s != 'blink'])).astype(int)
    diff2 = np.abs(want - got)
    assert (diff2.max(-1) > 2).sum() <= 40, f'{who}: speck clean-up changed the figure'
    out = D / 'src' / who
    out.mkdir(parents=True, exist_ok=True)
    for slot, im in drawings.items():
      im.save(out / f'{slot}.png', optimize=True)
    Image.fromarray(want.astype(np.uint8)).save(out / 'full.png', optimize=True)
    print(who, 'ok, max diff', diff, [s for s, _ in slots])


if __name__ == '__main__':
  main()
