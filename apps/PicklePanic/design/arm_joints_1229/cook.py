#!/usr/bin/env python3
"""The cook: what a raised arm bares (see common.py).   /Applications/anaconda3/bin/python3 cook.py

His elbows meet at rest, so they are not repainted: the same picture goes into both layers and the bend is spread. Painted here, in each
layer's own pixels: the left arm's inner outline (it was cut with straight lines and carried a sliver of chest and a green fan that lay
across the neckerchief), stray ink outside the left shoulder, the dark spike under the right arm, and the trunk behind both arms - the
whole neckerchief tail, the chest edge from the armpit to the belly (it had no ink, and a flat green step), the right side's edge.
"""
import numpy as np
from scipy import ndimage as nd
from common import Rig, area, curve, stroke, over, under, erase

INK, FLESH, RED, DARK = (5, 6, 4), (116, 141, 43), (214, 55, 46), (26, 30, 22)
SIDES = {
    'left': dict(at=(-206, 504), fore='armL_fore', arm='armL', cuff='cuffL', fade=(58, 65), start=54, bend=(70, -8)),
    'right': dict(at=(97, 502), fore='armR_fore', arm='armR', cuff='cuffR', fade=(50, 57), start=47, bend=(70, -15)),
}


def left_arm(rig):
    T = rig.layer('left_arm_0_upper_arm'); inner = curve([(99, -2), (105, 8), (108, 18), (108, 27), (104.5, 34.5), (100, 40), (96, 47), (93.5, 55), (92.4, 63), (91.4, 71), (89.4, 79), (87.4, 87), (85.2, 96), (84, 105), (83.8, 113), (83.4, 121), (81.5, 129), (77.6, 137), (71.6, 144.5), (63.8, 151), (56, 157), (49, 164)])
    erase(T, area(T, [*inner, (140, 170), (140, -5)]))
    # the shoulder's line runs on under the neckerchief: leaning forward bared the green top of the arm without one
    over(T, stroke(T, [(70, 21, 8), (77, 13.6, 8.6), (84, 8, 8), (91, 4.6, 7.4), (99, 3.6, 6), (106, 6, 4)]) * (T[..., 3] > 0), INK)
    erase(T, area(T, [(72, 14), *curve([(77, 9.3), (84, 4), (91, 0.9), (99, 0.6), (106, 3.4)]), (130, 3.4), (130, -5), (72, -5)]))
    # the forearm's picture had kept a wedge of the same ink past the elbow
    F = rig.layer('left_arm_2_hand'); erase(F, area(F, [*curve([(110, 4), (103.4, 11.4), (96, 17.6), (90.4, 22), (87, 26.4)]), (112, 26.4), (112, 4)]))
    outer = curve([(63.4, 44), (62.8, 50), (62, 56), (60, 61.5), (55.6, 66), (50.8, 70.6), (45.8, 75.4), (41.6, 80.4)])
    erase(T, area(T, [*outer, (30, 80.4), (30, 44)]))
    lab, n = nd.label(T[..., 3] > 40); main = 1 + int(np.argmax(nd.sum(lab > 0, lab, range(1, n + 1)))); T[~nd.binary_dilation(lab == main), 3] = 0  # loose specks


def right_arm(T):
    edge = curve([(16.5, 24), (12.4, 30), (9.4, 37), (8, 45), (8.4, 53), (10.4, 61), (13.6, 68.5), (18, 75.5), (23.4, 82.5), (29.4, 89.4), (35.6, 95.6), (41.6, 102)])
    erase(T, area(T, [*edge, (-5, 104), (-5, 24)]))


def trunk(T):
    h, w = T.shape[:2]
    # left of this line everything is new: along the drawn right half of the tail, then down the chest just inside the edge
    old = [(95, -2), (92, 14), (86, 30), (74, 46), (70, 60), (69, 78), (66, 88), (63, 98), (63, 108), (60, 116), (59, 130)]
    zone = area(T, [*old, (-5, 130), (-5, -2)]); erase(T, zone)
    chest = curve([(72, 11), (60, 15.4), (51, 23), (45, 33), (41.6, 45), (40.2, 57), (40.4, 70), (42.6, 86), (47.4, 102), (51, 115), (51.4, 127), (48.4, 140), (43.6, 153), (39.2, 167), (36.8, 180), (37.4, 192), (40.4, 203)])
    B = np.zeros_like(T); over(B, area(T, [*chest[chest[:, 1] < 152], (70, 152), *[(x + 6, y) for x, y in old[::-1]]]), FLESH)  # 6 px under the kept part: two soft edges side by side let the background through
    tail = [(92, 16), (82, 23), (69, 32.5), (57.6, 45), (50.4, 58), (47.2, 72), (48.4, 86), (53, 97), (58.4, 104.4)]
    leaf = area(T, [*curve(tail), (63, 100), (72, 82), (76, 60), (97, 14)]); over(B, leaf * (zone > 0), RED)
    over(B, stroke(T, [(x, y, r) for (x, y), r in zip(tail, (4, 5, 6, 6.6, 7, 7.2, 7.4, 7.4, 6))]) * (zone > 0), INK)
    over(B, stroke(T, [(75, 77, 9), (69, 84.5, 9.6), (64, 92.5, 9.6), (60, 100, 8), (57.4, 107, 4), (56.4, 111, 1)]) * (zone > 0), INK)
    under(T, B)
    # the chest's edge gets the ink every other outline has, and nothing outside it
    erase(T, area(T, [*chest, (0, 203), (0, -2), (72, -2)]))
    c = chest[::12]; r = np.interp(c[:, 1], [8, 60, 80, 185, 203], [6, 7, 7.6, 7.2, 5]); inset = np.gradient(c, axis=0); inset /= np.hypot(*inset.T)[:, None]
    over(T, stroke(T, np.column_stack([c[:, 0] + inset[:, 1] * r / 2, c[:, 1] - inset[:, 0] * r / 2, r])) * (T[..., 3] > 0), INK)
    # right side: the dark flank ends in one curve under the arm
    flank = curve([(278.4, 43), (277.2, 52), (274.6, 62), (271.2, 73), (267, 85), (262.4, 97), (257.4, 109), (252.8, 121), (249, 132), (246.6, 141), (246, 149)])
    erase(T, area(T, [*flank, (295, 149), (295, 43)]))
    B = np.zeros_like(T); side = area(T, [*flank, (236, 149), (236, 62), (262, 43)]); over(B, side, DARK); under(T, B)
    over(T, stroke(T, [(x - 4.4, y, 8.8) for x, y in flank[::14]]) * (side > 0), INK)
    # cream specks inside the waistband's black
    light = (T[..., :3].min(-1) > 70) & (T[..., 3] > 0); light[:196] = False; light[262:] = False; lab, n = nd.label(light)
    size = nd.sum(light, lab, range(1, n + 1)); small = np.isin(lab, [i + 1 for i, s in enumerate(size) if s < 14]); near = nd.binary_dilation(small, iterations=1)
    dark = T[..., :3].max(-1) < 60; ringed = nd.uniform_filter((dark | near).astype(float), 5) > .8; T[near & ringed, :3] = INK; print('waistband specks inked:', int((near & ringed).sum()), 'px')


def bow(T):
    """the apron's bow: its right edge had no ink from the knot to the loop's lower half; stray specks inside the knot's black"""
    over(T, stroke(T, [(249, 208, 3), (252.4, 209.8, 4.4), (258, 214, 4.6), (263.4, 219.8, 4.6), (268, 225.2, 4.4), (271.4, 230.6, 4.2), (273, 236, 3.9), (273.2, 241.4, 3.7)]), INK)
    h, w = T.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; light = (T[..., :3].min(-1) > 110) & (T[..., 3] > 128); lab, n = nd.label(light)
    size = nd.sum(light, lab, range(1, n + 1)); big = nd.binary_dilation(np.isin(lab, [i + 1 for i, s in enumerate(size) if s >= 40]), iterations=2)
    m = (T[..., 3] > 200) & ~big & (T[..., 0] > T[..., 2] + 6) & (T[..., 1] < T[..., 0] + 4)            # cream or brown, not the body's green
    knot = (xx > 226) & (xx < 247) & (yy > 203) & (yy < 243); belt = (yy > 190) & (yy < 262) & (nd.uniform_filter((T[..., :3].max(-1) < 60).astype(float), 5) > .7)
    m &= knot | belt; T[m, :3] = INK; print('bow and belt specks inked:', int(m.sum()), 'px')


if __name__ == '__main__':
    rig = Rig('pickleBoss', ink=INK, shade=DARK, flesh=FLESH); left_arm(rig); right_arm(rig.layer('right_arm_0_upper_arm')); trunk(rig.layer('torso_0_trunk')); bow(rig.layer('torso_0_trunk'))
    for side, s in SIDES.items(): rig.elbow(side, s)
    rig.save()
