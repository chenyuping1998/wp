#!/usr/bin/env python3
"""The pepper: elbows, the torn left hand, the apron piping, the neckline (see common.py).   /Applications/anaconda3/bin/python3 pepper.py"""
import numpy as np
from common import Rig, area, curve, stroke, over, erase

# window: rig x of its left edge, rig y of its top edge. strokes: centre line x, y, width. shade: the band beside the inner line
SIDES = {
    'left': dict(at=(-187, 532), fore='armL_fore', arm='armL', cuff='cuffL', fade=(75, 82), paint=(50, 91, 91),
                 outer=[(50.5, 38, 5), (50, 46, 5.5), (45.5, 55, 6), (39.5, 63.5, 7), (33.5, 71.5, 8), (27.2, 80, 8.4), (23, 88, 7.8), (19.4, 98, 8), (17.6, 110, 7.6)],
                 inner=[(101, 40, 7.5), (97, 50, 8), (92.6, 61, 8), (88.6, 71, 8), (83.6, 81, 8), (81.4, 86, 7.8), (80.2, 92, 8), (76.4, 103, 8)],
                 shade=[(86, 44), (84, 54), (83, 63), (80, 71), (76.5, 79), (73, 87), (67, 96), (60, 105)]),
    'right': dict(at=(73, 530), fore='armR_fore', arm='armR', cuff='cuffR', fade=(77, 85), paint=(48, 98, 86),
                  outer=[(92, 40, 8), (94, 50, 8), (97, 59, 8), (101, 68, 8), (106.2, 77.5, 8.4), (112, 87, 8.6), (116.5, 97, 8.6), (119, 108, 8.6)],
                  inner=[(22.5, 40, 6), (28.4, 52, 6.6), (33.4, 62, 7.2), (36, 71, 7.8), (36, 80, 8), (36, 89, 8), (39, 99, 8.4), (45, 110, 8.6)],
                  shade=[(53, 44), (59, 52), (61, 60), (59, 68), (56, 76), (54, 84), (56, 92), (62, 101), (70, 110)]),
}


def mend_hand(rig):
    """three rows of the left hand (179-181) had slipped sideways and cut across the fingers. The right hand is the same drawing
    mirrored, and whole: those rows come from there, at the offset where the two hands agree above and below the tear"""
    view = rig.layer('left_arm_2_hand'); h, w = view.shape[:2]; L = view.copy()
    other = rig.layer('right_arm_2_hand'); h2 = len(other); M = np.pad(other[:, ::-1], ((0, 0), (20, 20), (0, 0)))
    look = [r for r in range(166, 196) if not 176 <= r <= 184]; best = min(
        (float(np.abs(L[look] - M[[r + dy for r in look], 20 + dx:20 + dx + w]).mean()), dx, dy) for dx in range(-14, 21) for dy in range(-24, -8) if max(look) + dy < h2)
    print('left hand from the mirrored right one: mean difference %.1f at dx %d dy %d' % best); _, dx, dy = best
    for r in range(176, 185):
        k = min(1, (r - 175) / 3, (185 - r) / 3); L[r] = L[r] * (1 - k) + M[r + dy, 20 + dx:20 + dx + w] * k
    view[:] = L


def plain_armholes(rig):
    """the apron's cream piping lies under the arms at rest; a raised arm bares one end of it, which reads as a white scrap. The
    drawn moves have a plain red armhole, so the rig gets the same: cream becomes the apron's red, the ink lines stay"""
    T = rig.layer('torso_0_trunk'); h, w = T.shape[:2]; cream, red = np.array([252, 224, 184.]), np.array([218, 64, 41.])
    yy, xx = np.mgrid[0:h, 0:w]; zone = (yy > 28) & (yy < 116) & ((xx < 82) | (xx > 176)) & (T[..., 3] > 0)
    # how much of a pixel is cream: ink is dark in all three, red has almost no green or blue
    c = np.clip((T[..., 2] - 40) / (cream[2] - 40), 0, 1) * zone
    T[..., :3] += c[..., None] * (red - cream); np.clip(T, 0, 255, out=T); print('armhole piping painted red:', int((c > .5).sum()), 'px')


def neckline(rig):
    """the neck ended in a straight cut across the apron and both shoulders. It ends in the shallow inked curve the drawn moves have"""
    T = rig.layer('head_2_face'); line = curve([(26, 246.5), (38, 250.4), (58, 254.4), (95, 256.4), (131, 254.4), (150, 250.4), (162, 246.5)])
    erase(T, area(T, [*line, (175, 270), (15, 270)]))
    over(T, stroke(T, [(x, y - 1.2, w) for (x, y), w in zip(line[::40], np.interp(np.arange(10), [0, 2, 5, 7, 9], [4.4, 3.4, 2.6, 3.4, 4.4]))]) * (T[..., 3] > 0), (3, 5, 2))


if __name__ == '__main__':
    rig = Rig('picklePepper', ink=(3, 5, 2), shade=(46, 52, 22), flesh=(128, 155, 45)); mend_hand(rig); plain_armholes(rig); neckline(rig)
    for side, s in SIDES.items(): rig.elbow(side, s)
    rig.save()
