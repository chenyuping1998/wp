"""HOT LAP drivers: cels/layers/hl_<who>/ (hotlap_cast_layers.py) -> weighted-mesh Spine 4.2.74 rigs with baked follow-through.

Coordinates below are pixels of the approved figure; the canvas has PAD px of room above it for a raised arm.
Arms that change pose completely are swapped for the painted pose while they pass at full speed: `show` in an animation
names the arm that is visible from a time on. Faces are whole painted expressions on one slot. Hair, helmet, bottle,
gauge and rag are springs. The resting body (weight from leg to leg, breathing) is stand() in cast_rig_engine.py; into() makes every move end
in the running idle. `propTip` is where the effects leave her (Roxy: ignition stick, Jade: valve or open hand).
usage: python design/build_hotlap_cast.py [roxy jade] [--motion-only] [--no-sheet]
Use --motion-only to preserve the painted garage atlases and mesh UVs.
"""
import json, math, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
from cast_rig_engine import C, FPS, K, Rig, S, W_band, W_chain, W_rigid, grid_mesh, inhale, into, load_rgba, merge, overlap, pack_atlas, ring, simulate, ss, stand, weight

APP = Path(__file__).resolve().parents[1]; LAYERS = Path("E:/stake/proposals/HotLap地下賽車/cels/layers"); TMP = Path("D:/AI-work/temp/hotlap/build")
PAD, SCALE = 256, .75
FACES = ("half", "closed", "smile", "joy", "wow", "focus", "wink")
rot = lambda f, z, g, gr, wind, ph, mx: dict(kind="rot", f=f, z=z, g=g, gr=gr, wind=wind, ph=ph, max=mx)
def blink(t, back=None): return [(t, "closed"), (t + .13, back)]          # the lids travel for .1 s each way (src/game/castFaces.ts)


def driver_idle(t, side):
    # Advance through the old long holds. Both feet stay on the root. The
    # alternating slow and quick transfers meet at the same velocity at 8 s.
    rear = side > 0
    def shift(delay):
        phase = (t - delay) * math.pi / 4
        # Fastest through centre, with a gentle deceleration on the
        # supporting leg. Let the second pass take a little longer.
        return side * math.sin(phase + (.17 if rear else -.15) * math.sin(phase)
                               + .045 * math.sin(2 * phase))
    plant, hip, rib, chin = (shift(d) for d in (0, .105, .30, .51))
    # Bend the knee on the way across, then rise as weight settles.
    # Combine both passes with a small asymmetric shoulder circle.
    dip = -C(t-.10, 4) + .19*S(t,8,.2)
    roll = S(t, 4, -.50) + .23*S(t,8,-.9)
    # The extra bones influence only the painted torso.
    lift = inhale(t - .18) - .5
    settle = S(t, 8 / 6, -.75)
    sway = shift(.22)
    if side > 0:
        local = dict(tx=6 * sway + 3 * S(t, 8 / 3), ty=9 * lift + 2.4 * settle,
                     rot=2.3 * sway + .85 * S(t, 8 / 3, -.6), sx=1 + .025 * lift)
    else:
        local = dict(tx=-4 * sway + 2 * S(t, 8 / 3, -.7), ty=14 * lift + 2.6 * settle,
                     rot=1.2 * sway, sx=1 + .043 * lift, sy=1 + .032 * lift)
    # Settle over the supporting leg. Roll through the other hip before
    # letting the shoulder fall and the chin turn back toward the viewer.
    circle = side * S(t,4,-.40)
    if side > 0:
        pose = dict(hips=dict(tx=17*plant+4*circle, ty=7*dip, rot=2.05*hip),
                    waist=dict(tx=-4*hip, rot=-1.85*rib),
                    chest=dict(tx=-4*rib, rot=-1.12*roll-.38*chin, ty=3.1*lift),
                    shoulderL=dict(ty=-3.8*rib, rot=1.3*chin),
                    shoulderR=dict(ty=3.2*rib),
                    head=dict(rot=2.75*chin-1.25*lift+.76*S(t,4,-1.35), ty=1.65*roll))
    else:
        pose = dict(hips=dict(tx=14*plant+3*circle, ty=6.6*dip, rot=1.6*hip),
                    waist=dict(tx=-4*hip, rot=-1.8*rib),
                    chest=dict(tx=-4*rib, rot=1.15*hip-.82*lift+.52*roll, ty=5*lift),
                    shoulderL=dict(ty=3*lift-3*rib, rot=.85*roll),
                    elbowL=dict(rot=-.85*S(t,4,-1.05)),
                    shoulderR=dict(ty=-2*lift+3*rib),
                    head=dict(rot=2.4*chin+1.04*lift-.63*S(t,4,-1.48), ty=-1.6*roll))
    # Counterbalance the loaded wrist, let the fingers follow through.
    carry = dict(shoulderR=dict(rot=.72*shift(.42)), elbowR=dict(rot=-1.23*shift(.63)),
                 handL=dict(rot=(1.55 if rear else -.73)*S(t,4,-1.45)),
                 neck=dict(rot=-.53*shift(.40)))
    return merge(merge(stand(t, side, shift), pose), merge(carry, dict(follow=local)))


def attitude(fn, side, move):
    # Local offsets in figure pixels, before overlap, prop constraints and
    # spring simulation. Both the weapon tip and the wrist use this same pose.
    def pose(t):
        if move == "big":
            lean = side * S(t, 1.2)
            rise = 1-C(t, 1.2)
            turn = side * S(t, 1.2, -.6)
        elif move == "win":
            # Roxy looks back over the shoulder, Jade drops one hip and
            # lifts the opposite shoulder. Leave room for the smile to land.
            lean = side * K(t, [(0,0),(.22,-.16),(.65,1),(1.02,.8),(1.49,-.28),(1.98,0)])
            rise = K(t, [(0,0),(.22,-.25),(.64,.85),(1.13,.5),(1.6,-.15),(1.96,0)])
            turn = side * K(t, [(0,0),(.31,-.08),(.76,1),(1.14,.76),(1.58,-.14),(2,0)])
        else:
            lean = K(t, [(0,0),(.29,-.46),(.59,.76),(.8,.54),(1.15,0)])
            rise = K(t, [(0,0),(.29,-.44),(.58,.61),(.86,.14),(1.15,0)])
            turn = K(t, [(0,0),(.33,-.4),(.63,.72),(1.13,0)])
        body = fn(t)
        if move == "cast":
            # Load from the feet, drive the shoulder, follow through with
            # the wrist. Keep both arm swaps and the prop projection intact.
            drive = K(t, [(0,0),(.235,-.87),(.3,-.79),(.483,1),(.65,.56),(.88,-.14),(1.18,0)])
            dip = K(t, [(0,0),(.24,-1),(.435,.65),(.562,-.22),(.77,.08),(1.14,0)])
            snap = K(t, [(0,0),(.30,-.68),(.464,1),(.56,-.28),(.705,.09),(.83,0)])
            arm = dict(handL=dict(rot=9*snap), elbowL=dict(rot=3.5*drive),
                       shoulderL=dict(ty=-5*dip)) if side>0 else dict(
                       thH=dict(rot=7*snap), thE=dict(rot=2.8*snap),
                       shoulderL=dict(ty=3.5*dip))
            body = merge(merge(body,arm),dict(
                hips=dict(tx=-7.5*drive,ty=8*dip),
                waist=dict(rot=-1.05*drive), chest=dict(rot=1.65*drive,ty=4*dip),
                head=dict(rot=-1.4*drive)))
        return merge(body, dict(
            hips=dict(tx=-12*lean, ty=4*rise, rot=1.55*lean),
            waist=dict(tx=4.5*lean, rot=-2.6*lean),
            chest=dict(tx=6*turn, ty=3.4*rise, rot=1.3*turn),
            head=dict(rot=(2.9 if side>0 else 2.2)*turn),
            shoulderL=dict(ty=-3.5*turn), shoulderR=dict(ty=3.5*turn)))
    return pose


def roxy():
    bones = [("root", None, (520, 1536)), ("hips", "root", (505, 650)), ("waist", "hips", (500, 540)), ("chest", "waist", (490, 400)), ("neck", "chest", (525, 228)), ("head", "neck", (505, 195)),
             ("shoulderL", "chest", (432, 262)), ("elbowL", "shoulderL", (358, 490)), ("handL", "elbowL", (240, 375)),
             ("shoulderR", "chest", (640, 292)), ("elbowR", "shoulderR", (668, 490)), ("handR", "elbowR", (738, 670)), ("helmet", "handR", (752, 742)),
             ("upS", "chest", (645, 285)), ("upE", "upS", (672, 90)), ("upH", "upE", (757, -130)),
             ("h1", "head", (565, 95)), ("h2", "h1", (625, 200)), ("h3", "h2", (655, 320))]
    bones.append(("follow", "hips", (505, 743)))
    torso = W_band([(195, "head"), (216, "neck"), (240, "chest"), (420, "chest"), (540, "waist"), (630, "hips"), (713, "follow"), (787, "follow"), (910, "hips"), (1250, "root")])
    # On the bent arm both segments can be equally close. Blend across the elbow
    # bisector instead of switching abruptly to the other segment's projection.
    def arm_l(P):
        x, y = P.T
        elbow = ss(.5 + (358 - x + .28 * np.maximum(y - 490, -90)) / 120)
        wrist = ss(.5 + (375 - y + .38 * (240 - x)) / 110) * ss((320 - x) / 55)
        lead = np.maximum(ss((y - 250 + .31 * (432 - x)) / 80), ss((360 - x) / 60))
        return dict(chest=1 - lead, shoulderL=lead * (1 - elbow),
                    elbowL=lead * elbow * (1 - wrist), handL=lead * elbow * wrist)
    arm_r = W_chain([(640, 292), (668, 490), (738, 670), (752, 742), (755, 900)], ["shoulderR", "elbowR", "handR", "helmet"], band=26)
    def up(P):
        x, y = P.T
        # The helmet hangs back down next to the elbow. Keep it rigid on the hand.
        hand = np.maximum(ss((-y - 72) / 53), ss((x - 715 - .28 * np.maximum(0, -y)) / 12))
        arm = ss((y - 54) / 71)
        return dict(upS=arm * (1 - hand), upE=(1 - arm) * (1 - hand), upH=hand)
    hair = W_chain([(565, 95), (625, 200), (655, 320), (670, 430)], ["h1", "h2", "h3"], band=52, parent="head", lead=70)
    base = dict(shoulderR=dict(rot=-3), upS=dict(rot=5))
    def idle(t):
        return merge(driver_idle(t, 1), dict(elbowL=dict(rot=-1.7 * S(t, 8, -.9) - .7 * S(t, 4, -.4)), handL=dict(rot=2.6 * S(t, 8, -1.5) + 1.3 * S(t, 4, -1.1)), elbowR=dict(rot=1.1 * S(t, 8, -1.2))))
    def idle2(t):       # spins the ignition stick between her fingers, checks it, winks
        return merge(idle(t), dict(elbowL=dict(rot=K(t, [(0, 0), (.5, -5), (2.2, -4), (2.9, 0), (4, 0)])), handL=dict(rot=K(t, [(0, 0), (.35, 8), (.7, -16), (1.0, 10), (1.3, -12), (1.6, 0), (4, 0)])),
                                   head=dict(rot=K(t, [(0, 0), (.5, 4), (2.1, 3.5), (2.8, 0), (4, 0)])), chest=dict(rot=K(t, [(0, 0), (.6, 1), (2.1, 1), (2.9, 0), (4, 0)]))))
    def win(t):
        k = lambda *v: K(t, list(zip((0, .2, .44, 1.05, 1.65, 2.2), v)))
        return dict(hips=dict(tx=k(0, 5, -13, -10, 2, 0), ty=k(0, -9, 5, 0, 0, 0), rot=k(0, -.6, 1.6, 1.2, 0, 0)), chest=dict(rot=k(0, -2, 3.2, 2.4, -.4, 0) + ring(t, .44, .9), ty=k(0, -4, 8, 3, 0, 0) - ring(t, .44, 2.4)), head=dict(rot=k(0, -3.5, 5, 3.5, -.6, 0)),
                    shoulderL=dict(rot=k(0, 5, -13, -10, 1, 0)), elbowL=dict(rot=k(0, 9, -6, -4, 2, 0)), handL=dict(rot=K(t, [(0, 0), (.24, 10), (.5, -14), (.75, 8), (1.0, -9), (1.3, 3), (1.7, 0), (2.2, 0)])),
                    shoulderR=dict(rot=k(0, -1.5, 1, .5, -1, 0)), elbowR=dict(rot=k(0, -2, 4, 3, -1, 0)))
    def cast(t):        # draws the stick back to her cheek, then strikes it down along the board
        k = lambda *v: K(t, list(zip((0, .3, .46, .62, .85, 1.25), v)))
        return dict(hips=dict(tx=k(0, 8, -11, -9, -4, 0), rot=k(0, -.8, 1.2, .8, .2, 0)), chest=dict(rot=k(0, -3.4, 4.4, 3, 1, 0), ty=k(0, 3, -4, -2, 0, 0)), head=dict(rot=k(0, -3, 3.5, 2.5, 1, 0)),
                    shoulderL=dict(rot=k(0, -10, 9, 7, 3, 0)), elbowL=dict(rot=k(0, -10, 30, 25, 8, 0)), handL=dict(rot=k(0, -22, 24, 12, -4, 0)), shoulderR=dict(rot=k(0, 5, -4, -2, 1, 0)))
    def bin_(t):
        k = lambda *v: K(t, list(zip((0, .18, .43, .57, .7), v)))
        return dict(hips=dict(tx=k(0, 6, -14, -20, -18), ty=k(0, -13, 5, 2, 0)), chest=dict(rot=k(0, -2.6, 3.4, 3.8, 3), ty=k(0, -6, 7, 3, 0)), head=dict(rot=k(0, -3, 2, 4, 3)), shoulderR=dict(rot=K(t, [(0, 0), (.2, -2), (.3, 62), (.7, 62)])),
                    upS=dict(rot=K(t, [(0, -52), (.3, -52), (.42, 9), (.55, -3), (.7, 0)])), upE=dict(rot=K(t, [(0, -8), (.3, -8), (.45, 4), (.7, 0)])), elbowL=dict(rot=k(0, 5, -4, -4, -4)), shoulderL=dict(rot=k(0, 4, -8, -7, -6)))
    def big(t):
        dip = lambda u: .5 - .5 * math.cos(2 * math.pi * u / .6 + .5 * math.sin(2 * math.pi * u / .6)); d, dc, dh = dip(t), dip(t - .06), dip(t - .11)
        return dict(hips=dict(tx=-18 + 8 * S(t, 1.2), ty=-7 * d, rot=.9 * S(t, 1.2, -.15)), waist=dict(rot=-.9 * S(t, 1.2, -.5)), chest=dict(rot=3 + 1.5 * S(t, 1.2, -.8), ty=-3 * dc), head=dict(rot=3 + 1.8 * S(t, 1.2, -1.4) + .8 * dh, ty=-1.5 * dh), upS=dict(rot=2.5 * S(t, .6, .4) - 2.5 * S(0, .6, .4)), upE=dict(rot=3 * S(t, .6, -.3) - 3 * S(0, .6, -.3)), shoulderR=dict(rot=62),
                    elbowL=dict(rot=-4 - 2 * S(t, .6, 0)), shoulderL=dict(rot=-6 - 3 * S(t, 1.2)), handL=dict(rot=9 * S(t, .6, -.7) - 9 * S(0, .6, -.7)))
    def bout(t):
        k = lambda *v: K(t, list(zip((0, .16, .34, .55, .8), v)))
        return dict(hips=dict(tx=k(-18, -20, -4, 2, 0), ty=k(0, 3, -7, 0, 0)), chest=dict(rot=k(3, 4, -1, -.5, 0)), head=dict(rot=k(3, 3.5, 0, -1, 0)), upS=dict(rot=K(t, [(0, 0), (.12, 4), (.26, -52), (.8, -52)])), shoulderR=dict(rot=K(t, [(0, 60), (.26, 60), (.42, -1), (.6, 1.5), (.8, 0)])),
                    elbowL=dict(rot=k(-4, -5, 2, 1, 0)), shoulderL=dict(rot=k(-6, -7, 1, 0, 0)))
    win, cast, big = attitude(win, 1, "win"), attitude(cast, 1, "cast"), attitude(big, 1, "big")
    win, cast, bin_, bout = into(overlap(win, 2.2), idle, 2.2, .8), into(overlap(cast, 1.25), idle, 1.25, .4), into(overlap(bin_, .7, .015, .03), big, .7, .26), into(overlap(bout, .8, .03, .05), idle, .8, .36)
    N = "arm_r"; U = "arm_up"
    return dict(name="roxyHostess", bones=bones, base=base, order=["arm_r", "arm_up", "body", "face", "arm_l", "hair"], swap=(N, U), grid=dict(body=14, arm_l=12, arm_r=14, arm_up=14, hair=13),
                weights=dict(body=torso, arm_l=arm_l, arm_r=arm_r, arm_up=up, hair=hair), tips=dict(h3=(670, 430), helmet=(755, 900), upH=(830, 10)), tip=lambda t, an: ("handL", (243, 168)),
                springs=dict(h1=rot(1.7, .46, .3, .12, 1.8, -.2, 4),
                             h2=rot(1.35, .39, .5, .2, 3.6, -.87, 7),
                             h3=rot(1.15, .35, .65, .26, 5.8, -1.65, 10),
                             helmet=rot(1.18, .34, .55, .22, 2.4, -.8, 7),
                             upH=rot(1.5, .32, .3, .15, 1.2, 0, 4)),
                anims=dict(idle=dict(dur=8., loop=True, fn=idle, face=blink(.7) + blink(3.5) + blink(6.1) + blink(6.5), show=[(0, N)]), idle2=dict(dur=8., loop=False, fn=idle2, warm=idle, face=[(.45, "focus"), (1.5, "smile"), (1.8, "wink"), (2.25, "smile"), (2.8, None)] + blink(4.6) + blink(6.5), show=[(0, N)]),
                           win=dict(dur=2.2, loop=False, fn=win, face=blink(.12, "smile") + [(.45, "joy"), (.92, "smile"), (1.21, "wink"), (1.49, "smile"), (1.92, None)], show=[(0, N)]), cast=dict(dur=1.25, loop=False, fn=cast, face=[(.08, "focus"), (.6, "smile"), (1.1, None)], show=[(0, N)]),
                           bigIn=dict(dur=.7, loop=False, fn=bin_, face=[(.06, "half"), (.2, "wow"), (.55, "joy")], show=[(0, N), (.3, U)]), bigwin=dict(dur=2.4, loop=True, fn=big, face=[(0, "joy"), (1.3, "smile"), (1.6, "wink"), (1.95, "joy")], show=[(0, U)]),
                           bigOut=dict(dur=.8, loop=False, fn=bout, face=[(0, "joy"), (.3, "smile"), (.7, None)], show=[(0, U), (.26, N)])))


def jade():
    bones = [("root", None, (500, 1536)), ("hips", "root", (500, 660)), ("waist", "hips", (515, 560)), ("chest", "waist", (520, 430)), ("neck", "chest", (530, 240)), ("head", "neck", (530, 200)),
             ("shoulderL", "chest", (415, 305)), ("elbowL", "shoulderL", (285, 465)), ("handL", "elbowL", (255, 320)),
             ("shoulderR", "chest", (650, 318)), ("elbowR", "shoulderR", (702, 520)), ("handR", "elbowR", (802, 690)), ("bottle", "handR", (838, 792)),
             ("upS", "chest", (408, 330)), ("upE", "upS", (316, 97)), ("upH", "upE", (268, -44)), ("thS", "chest", (655, 312)), ("thE", "thS", (800, 330)), ("thH", "thE", (880, 336)),
             ("p1", "head", (565, 40)), ("p2", "p1", (598, 180)), ("p3", "p2", (650, 330)), ("gauge", "hips", (338, 642)), ("rag", "hips", (628, 672))]
    bones.append(("follow", "chest", (520, 414)))
    # Soft pin at the belt, then a delayed fold and free hem (library cloth_flow).
    bones.extend([("fold", "rag", (630, 730)), ("hem", "fold", (633, 788))])
    cloth = W_band([(673, "hips"), (704, "rag"), (757, "fold"), (821, "hem")])
    torso = W_band([(195, "head"), (222, "neck"), (290, "chest"), (385, "follow"), (445, "follow"), (535, "waist"), (650, "hips"), (800, "hips"), (1250, "root")])
    arm_l = W_chain([(415, 305), (285, 465), (255, 320), (258, 240)], ["shoulderL", "elbowL", "handL"], band=34)
    arm_r = W_chain([(650, 318), (702, 520), (802, 690), (838, 792), (815, 990)], ["shoulderR", "elbowR", "handR", "bottle"], band=20)
    up = W_chain([(408, 330), (316, 97), (268, -44), (300, -140)], ["upS", "upE", "upH"], band=24); th = W_chain([(655, 312), (800, 330), (880, 336), (1020, 340)], ["thS", "thE", "thH"], band=26)
    def upw(P): o = up(P); far = P[:, 1] < -60; [v.__setitem__(far, 0) for v in o.values()]; o["upH"][far] = 1; return o      # the wrench is stiff
    pony = W_chain([(565, 40), (598, 180), (650, 330), (695, 500)], ["p1", "p2", "p3"], band=60, parent="head", lead=50)
    base = dict(shoulderR=dict(rot=-5), elbowR=dict(rot=-3))
    def idle(t):
        return merge(driver_idle(t, -1), dict(elbowL=dict(rot=-.7 * S(t, 8, -.9) - .4 * S(t, 4, -.5)), elbowR=dict(rot=1.2 * S(t, 8, -1.2) + .5 * S(t, 4, -.8))))
    def idle2(t):       # shrugs the wrench twice on her shoulder and looks the bottle over
        tap = K(t, [(0, 0), (.3, 5), (.45, -1), (.62, 0), (.85, 4), (1, -.8), (1.2, 0), (4, 0)])
        return merge(idle(t), dict(shoulderL=dict(rot=-1.1 * tap), elbowL=dict(rot=.8 * tap), chest=dict(ty=.5 * tap), shoulderR=dict(rot=K(t, [(0, 0), (1.3, 0), (1.8, 13), (2.8, 12), (3.4, 0), (4, 0)])), elbowR=dict(rot=K(t, [(0, 0), (1.4, 0), (1.9, 12), (2.8, 11), (3.5, 0), (4, 0)])),
                                   head=dict(rot=K(t, [(0, 0), (.4, 2), (1.2, 0), (1.8, -5), (2.8, -4.5), (3.4, 0), (4, 0)]))))
    def win(t):
        k = lambda *v: K(t, list(zip((0, .2, .44, 1.05, 1.65, 2.2), v)))
        return dict(hips=dict(tx=k(0, -6, 12, 9, -2, 0), ty=k(0, -9, 5, 0, 0, 0), rot=k(0, .6, -1.6, -1.2, 0, 0)), chest=dict(rot=k(0, 2, -3, -2.2, .4, 0) - ring(t, .44, .9), ty=k(0, -4, 8, 3, 0, 0) - ring(t, .44, 2.4)), head=dict(rot=k(0, 3, -5, -3.5, .6, 0)),
                    shoulderL=dict(rot=k(0, 3, -6, -4, .6, 0)), elbowL=dict(rot=k(0, -2, 4, 3, 0, 0)), shoulderR=dict(rot=k(0, -1.5, 13, 10, -1, 0)), elbowR=dict(rot=k(0, -1, 11, 10, -1, 0)))
    def cast(t):        # winds the bottle up, throws it, keeps the open hand out for a beat
        k = lambda *v: K(t, list(zip((0, .28, .46, .7, .92, 1.25), v)))
        return dict(hips=dict(tx=k(0, 9, -13, -10, -3, 0), rot=k(0, -.9, 1.2, .8, .2, 0)), chest=dict(rot=k(0, -4, 4.6, 3.2, 1, 0), ty=k(0, -5, 6, 2, 0, 0)), head=dict(rot=k(0, -3, 4, 3, 1, 0)), shoulderL=dict(rot=k(0, 2, -4, -3, -1, 0)),
                    shoulderR=dict(rot=K(t, [(0, 0), (.25, -4), (.4, 62), (.92, 58), (1.12, -1), (1.25, 0)])), elbowR=dict(rot=K(t, [(0, 0), (.25, -3), (.4, 18), (.92, 12), (1.12, 0), (1.25, 0)])),
                    thS=dict(rot=K(t, [(0, -14), (.38, -14), (.48, 64), (.58, 55), (.76, 57), (.93, -14), (1.25, -14)])), thE=dict(rot=K(t, [(0, -14), (.38, -14), (.5, 12), (.62, 4), (.76, 4), (1.25, 0)])), thH=dict(rot=K(t, [(0, -20), (.4, -20), (.53, 16), (.7, 2), (1.25, 0)])))
    def bin_(t):
        k = lambda *v: K(t, list(zip((0, .18, .43, .57, .7), v)))
        return dict(hips=dict(tx=k(0, -6, 12, 14, 12), ty=k(0, -13, 5, 2, 0)), chest=dict(rot=k(0, 2.6, -3.4, -3.8, -3), ty=k(0, -6, 7, 3, 0)), head=dict(rot=k(0, 3, -2, -4, -3)), shoulderL=dict(rot=K(t, [(0, 0), (.2, 5), (.3, -26), (.7, -26)])), elbowL=dict(rot=K(t, [(0, 0), (.2, -3), (.3, 10), (.7, 10)])),
                    upS=dict(rot=K(t, [(0, 34), (.3, 34), (.42, -7), (.55, 2), (.7, 0)])), upE=dict(rot=K(t, [(0, 12), (.3, 12), (.46, -4), (.7, 0)])), shoulderR=dict(rot=k(0, -1, 9, 8, 7)), elbowR=dict(rot=k(0, -1, 8, 7, 6)))
    def big(t):
        dip = lambda u: .5 - .5 * math.cos(2 * math.pi * u / .6 + .5 * math.sin(2 * math.pi * u / .6)); d, dc, dh = dip(t), dip(t - .06), dip(t - .11)
        return dict(hips=dict(tx=12 - 8 * S(t, 1.2), ty=-7 * d, rot=-.9 * S(t, 1.2, -.15)), waist=dict(rot=.9 * S(t, 1.2, -.5)), chest=dict(rot=-3 - 1.5 * S(t, 1.2, -.8), ty=-3 * dc), head=dict(rot=-3 - 1.8 * S(t, 1.2, -1.4) - .8 * dh, ty=-1.5 * dh), upS=dict(rot=-2.5 * S(t, .6, .4) + 2.5 * S(0, .6, .4)), upE=dict(rot=-3 * S(t, .6, -.3) + 3 * S(0, .6, -.3)), shoulderL=dict(rot=-26), elbowL=dict(rot=10),
                    shoulderR=dict(rot=7 + 4 * S(t, 1.2)), elbowR=dict(rot=6 + 4 * S(t, 1.2, -.5) - 4 * S(0, 1.2, -.5)))
    def bout(t):
        k = lambda *v: K(t, list(zip((0, .16, .34, .55, .8), v)))
        return dict(hips=dict(tx=k(12, 14, 3, -2, 0), ty=k(0, 3, -7, 0, 0)), chest=dict(rot=k(-3, -4, 1, .5, 0)), head=dict(rot=k(-3, -3.5, 0, 1, 0)), upS=dict(rot=K(t, [(0, 0), (.12, -4), (.26, 34), (.8, 34)])), upE=dict(rot=K(t, [(0, 0), (.26, 12), (.8, 12)])),
                    shoulderL=dict(rot=K(t, [(0, -26), (.26, -26), (.42, 4), (.58, -1.5), (.8, 0)])), elbowL=dict(rot=K(t, [(0, 10), (.26, 10), (.42, -2), (.8, 0)])), shoulderR=dict(rot=k(7, 8, 0, -1, 0)), elbowR=dict(rot=k(6, 7, 0, 0, 0)))
    win, cast, big = attitude(win, -1, "win"), attitude(cast, -1, "cast"), attitude(big, -1, "big")
    win, cast, bin_, bout = into(overlap(win, 2.2), idle, 2.2, .8), into(overlap(cast, 1.25), idle, 1.25, .4), into(overlap(bin_, .7, .015, .03), big, .7, .26), into(overlap(bout, .8, .03, .05), idle, .8, .36)
    L = "arm_l"; U = "arm_up"; R = "arm_r"; T = "arm_throw"
    tip = lambda t, an: ("thH", (930, 330)) if an == "cast" and .4 <= t < .93 else ("bottle", (842, 790))
    return dict(name="jadeHostess", bones=bones, base=base, order=["pony", "wrench", "arm_l", "arm_up", "arm_r", "arm_throw", "body", "face", "gauge", "rag"], swap=(L, U, R, T), with_=dict(wrench=L), grid=dict(body=14, pony=16, wrench=22, arm_l=12, arm_r=14, arm_up=14, arm_throw=14, gauge=12, rag=12),
                weights=dict(body=torso, pony=pony, wrench=W_rigid("handL"), arm_l=arm_l, arm_r=arm_r, arm_up=upw, arm_throw=th, gauge=W_rigid("gauge"), rag=cloth), tips=dict(p3=(695, 500), bottle=(815, 990), gauge=(318, 800), hem=(632, 840)), tip=tip,
                springs=dict(p1=rot(1.7, .48, .3, .12, 1.65, -.2, 4),
                             p2=rot(1.36, .4, .48, .2, 3.9, -.92, 7),
                             p3=rot(1.12, .36, .6, .26, 6.2, -1.72, 11),
                             bottle=rot(1.4, .34, .4, .2, 1.8, -.8, 7),
                             gauge=rot(1.45, .32, .7, .3, 3.2, -.4, 9),
                             rag=rot(1.85, .5, .25, .16, 3.5, -.3, 6),
                             fold=rot(1.55, .47, .25, .19, 5.4, -1.1, 9),
                             hem=rot(1.28, .44, .28, .2, 8, -1.95, 13)),
                anims=dict(idle=dict(dur=8., loop=True, fn=idle, face=blink(1.) + blink(3.8) + blink(4.15) + blink(6.6), show=[(0, L), (0, R)]), idle2=dict(dur=8., loop=False, fn=idle2, warm=idle, face=blink(.5) + [(1.6, "focus"), (2.6, "smile"), (3.4, None)] + blink(4.9) + blink(6.6), show=[(0, L), (0, R)]),
                           win=dict(dur=2.2, loop=False, fn=win, face=blink(.12, "smile") + [(.42, "joy"), (1.2, "smile"), (1.4, "wink"), (1.7, "smile"), (1.95, None)], show=[(0, L), (0, R)]),
                           cast=dict(dur=1.25, loop=False, fn=cast, face=[(.08, "focus"), (.55, "joy"), (.95, "smile"), (1.15, None)], show=[(0, L), (0, R), (.4, T), (.93, R)]),
                           bigIn=dict(dur=.7, loop=False, fn=bin_, face=[(.06, "half"), (.2, "wow"), (.55, "joy")], show=[(0, L), (0, R), (.3, U)]), bigwin=dict(dur=2.4, loop=True, fn=big, face=[(0, "joy"), (1.3, "smile"), (1.6, "wink"), (1.95, "joy")], show=[(0, U), (0, R)]),
                           bigOut=dict(dur=.8, loop=False, fn=bout, face=[(0, "joy"), (.3, "smile"), (.7, None)], show=[(0, U), (0, R), (.26, L)])))


PAIR = dict(arm_l=("arm_l", "arm_up"), arm_r=("arm_r", "arm_up", "arm_throw"))
def seen(spec, an, t):
    """which swap arms are out at time t: the last name of each pair wins"""
    a = spec["anims"][an]; pairs = [("arm_l", "arm_up"), ("arm_r", "arm_throw")] if spec["name"][0] == "j" else [("arm_r", "arm_up")]; vis = {}
    for p in pairs:
        n = [n for (t0, n) in a["show"] if t0 <= t + 1e-6 and n in p][-1]; vis.update({q: q == n for q in p})
    for k, v in spec.get("with_", {}).items(): vis[k] = vis[v]
    return vis


def contain_prop(rig, mesh, frames, who):
    """Bring the carrying arm in along an arc before the prop reaches the desktop edge.
    Keep the local swing from the spring simulation, including during a weight transfer.
    Use the opaque contour, not the rectangular atlas bounds. Units are figure pixels.
    """
    jade_driver = who == "jade"
    prop = rig.idx["bottle" if jade_driver else "helmet"]
    # Hostess.svelte: .525 of the right gutter remains beyond the figure centre.
    limit = .525 / (.00153 * (.92 if jade_driver else 1)) - (rig.O[0] - (502 if jade_driver else 498)) - 7
    y, x = np.nonzero(mesh["img"][..., 3] > 32)
    pts = np.column_stack((x - rig.O[0], rig.O[1] - y))
    pts = pts[pts[:, 1] < rig.P[prop, 1] + 60]
    hull = cv2.convexHull(pts.astype(np.float32)).reshape(-1, 2) - rig.P[prop]
    for ch in frames:
        # Ease into the limit, then refine the reach as the elbow bends.
        for softness in (12., 3., 1., .5):
            A, T, _ = rig.fk(ch)
            edge = np.max(hull @ A[prop, 0]) + T[prop, 0]
            excess = softness * np.logaddexp(0, (edge - limit) / softness)
            angle = math.degrees(excess / 665)
            for name, weight in (("shoulderR", .74), ("elbowR", .32), ("handR", .18)):
                joint = ch.setdefault(name, {})
                joint["rot"] = joint.get("rot", 0) - angle * weight


def soften_drive(fn, duration, width=1/30):
    """Spread the torso's acceleration over both sides of a reversal. Do
    this before the spring simulation and prop projection. The hand, elbow
    and arm-swap keys keep their exact timing, as do both endpoints."""
    def pose(t):
        frame = fn(t)
        half = min(width, t / 2, (duration - t) / 2)
        if half <= 0:
            return frame
        near = [fn(t - half), fn(t + half)]
        far = [fn(t - 2*half), fn(t + 2*half)]
        for bone in ("hips", "waist", "chest", "head"):
            for key, v in frame.get(bone, {}).items():
                rest = 1 if key in ("sx", "sy") else 0
                def pair(poses):
                    return sum(p.get(bone, {}).get(key, rest) for p in poses)
                frame[bone][key] = (6*v + 4*pair(near) + pair(far)) / 16
        return frame
    return pose


def build(who):
    spec = dict(roxy=roxy, jade=jade)[who](); lift = lambda p: (p[0], p[1] + PAD); spec["bones"] = [(n, p, lift(q)) for n, p, q in spec["bones"]] + [("propTip", "root", lift((500, 700)))]; spec["tips"] = {k: lift(v) for k, v in spec["tips"].items()}
    rig = Rig(spec); src = LAYERS / f"hl_{who}"; name = spec["name"]; out = APP / "static/assets/spines/hostess" / name; r3, r4 = (lambda x: round(float(x), 3)), (lambda x: round(float(x), 4))
    for a in spec["anims"].values(): a["fn"] = (lambda f: lambda t: merge(f(t), spec["base"]))(a["fn"])
    meshes = {}; files = {L: L for L in spec["order"] if L != "face"} | {f"f_{e}": f"f_{e}" for e in ("base",) + tuple(FACES)}
    for L in files:
        img = load_rgba(src / f"{L}.png"); step = 10 if L[:2] == "f_" else spec["grid"].get(L, 14); v, tri, crop = grid_mesh(img[..., 3], step); wd = spec["weights"]["body" if L[:2] == "f_" else L](v - [0, PAD]); names = list(wd)
        W = np.stack([np.clip(np.asarray(wd[b], float) * np.ones(len(v)), 0, None) for b in names], 1); W[W < .01] = 0; W /= W.sum(1, keepdims=True); cen = v[tri].mean(1).astype(int); al = img[..., 3]
        paint = np.array([al[max(0, y - 5):y + 6, max(0, x - 5):x + 6].max(initial=0) > 24 for x, y in cen]); meshes[L] = dict(img=img, v=v, tri=tri, crop=crop, bones=[rig.idx[b] for b in names], W=W, paint=paint, V=np.stack([rig.to_spine(q) for q in v]))
    for clip in ("win", "cast", "bigIn", "bigOut"):
        action = spec["anims"][clip]
        action["fn"] = soften_drive(action["fn"], action["dur"], 1/23 if clip == "cast" else 1/30)
    baked = {k: simulate(rig, spec, a) for k, a in spec["anims"].items()}
    for clip, frames in baked.items():
        # The throw and raised-helmet poses deliberately swap painted arms mid-swing.
        if clip in ("idle", "idle2", "win") or (who == "jade" and clip in ("bigIn", "bigwin", "bigOut")):
            contain_prop(rig, meshes["arm_r"], frames, who)
    for an, fr in baked.items():        # where the effects start, in root space
        for i, ch in enumerate(fr):
            A, T, _ = rig.fk(ch); b, p = spec["tip"](i / FPS, an); j = rig.idx[b]; w = A[j] @ (rig.to_spine(lift(p)) - rig.P[j]) + T[j]; z = w - rig.P[rig.idx["propTip"]]; ch["propTip"] = dict(tx=float(z[0]), ty=float(z[1]))
    def skin(ch, L):
        A, T, _ = rig.fk(ch); m = meshes[L]; o = np.zeros_like(m["V"])
        for k, bi in enumerate(m["bones"]): o += m["W"][:, k:k + 1] * ((m["V"] - rig.P[bi]) @ A[bi].T + T[bi])
        return o
    jb = [{"name": n} | ({"parent": rig.names[rig.parent[i]], "x": r4(rig.local[i][0] * SCALE), "y": r4(rig.local[i][1] * SCALE)} if rig.parent[i] >= 0 else {}) for i, n in enumerate(rig.names)]
    first = seen(spec, "idle", 0); slots = [{"name": L, "bone": "root"} | ({"attachment": L} if L != "face" and first.get(L, True) else {}) for L in spec["order"]]; slots.insert(spec["order"].index("face") + 1, {"name": "faceTop", "bone": "root"}); atts, crops = {}, {}
    for L, m in meshes.items():
        c = m["crop"]; uv = ((m["v"] - [c["x"], c["y"]]) / [c["w"], c["h"]]).round(4).ravel().tolist(); vv = []
        for i in range(len(m["V"])):
            ks = np.nonzero(m["W"][i])[0]; vv.append(len(ks))
            for k in ks: b = m["bones"][k]; x, y = (m["V"][i] - rig.P[b]) * SCALE; vv += [b, r3(x), r3(y), round(float(m["W"][i, k]), 5)]
        atts.setdefault("face" if L[:2] == "f_" else L, {})[L] = {"type": "mesh", "uvs": uv, "triangles": m["tri"].ravel().tolist(), "vertices": vv, "hull": 0, "width": r3(c["w"] * SCALE), "height": r3(c["h"] * SCALE)}; crops[L] = dict(file=f"{L}.png", **c)
    face_at = lambda an, t: ([None] + [n for t0, n in spec["anims"][an]["face"] if t0 <= t + 1e-6])[-1]; aj = {}
    for an, fr in baked.items():
        a = spec["anims"][an]; tl = {}
        for n in rig.names:
            f = lambda c, k, d: c.get(n, {}).get(k, d); keys = dict(rotate=[{"time": round(i / FPS, 5), "value": r3(f(c, "rot", 0))} for i, c in enumerate(fr)], translate=[{"time": round(i / FPS, 5), "x": r3(f(c, "tx", 0) * SCALE), "y": r3(f(c, "ty", 0) * SCALE)} for i, c in enumerate(fr)], scale=[{"time": round(i / FPS, 5), "x": r4(f(c, "sx", 1)), "y": r4(f(c, "sy", 1))} for i, c in enumerate(fr)])
            d = {k: v for k, v in keys.items() if any(x.get("value", 0) or (k == "translate" and (x["x"] or x["y"])) or (k == "scale" and (x["x"] != 1 or x["y"] != 1)) for x in v)}
            if d: tl[n] = d
        sl = {"face": {"attachment": [{"time": 0, "name": None if face_at(an, 0) is None else "f_" + face_at(an, 0)}] + [{"time": r3(t), "name": n and "f_" + n} for t, n in a["face"] if t > 0]}}
        for L in first: sl[L] = {"attachment": [{"time": r3(max(0, t - .001)), "name": L if seen(spec, an, t)[L] else None} for t in sorted({t for t, _ in a["show"]})]}
        aj[an] = {"slots": sl, "bones": tl}
    sk = {"skeleton": {"spine": "4.2.74", "x": r3(-rig.O[0] * SCALE), "y": 0, "width": r3(1024 * SCALE), "height": r3((1536 + PAD) * SCALE), "images": "", "audio": ""}, "bones": jb, "slots": slots, "skins": [{"name": "default", "attachments": atts}], "animations": aj}
    from driver_follow import bake_follow
    bake_follow(aj, who)
    if who == "jade":
        from jade_upper_arm import fit_upper_arm
        fit_upper_arm(sk)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{name}.json"
    if "--motion-only" in sys.argv:
        live = json.loads(path.read_text(encoding="utf-8"))
        if who == "jade":
            fit_upper_arm(live)
        if any(live[k] != sk[k] for k in ("bones","slots","skins")):
            raise ValueError("Live mesh does not match the source rig")
        live["animations"] = aj
        sk = live
    else:
        pack_atlas(src, crops, out, name, SCALE)
    path.write_text(json.dumps(sk, separators=(",", ":")), encoding="utf-8")
    # checks: turned-over triangles that hold paint, samples for verify_hostess_rig.mjs, contact sheet
    area = lambda p: (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0]); folds = {}; ver = []
    for an, fr in baked.items():
        for i, ch in enumerate(fr):
            # bake_follow adds secondary motion after the IK pass. Sample that
            # final local pose when checking skinning and rendering the sheet.
            if an != "idle":
                track = aj[an]["bones"]["follow"]
                pos, size = track["translate"][i], track["scale"][i]
                ch["follow"] = dict(tx=pos["x"]/SCALE, ty=pos["y"]/SCALE,
                                    rot=track["rotate"][i]["value"], sx=size["x"], sy=size["y"])
            vis = seen(spec, an, i / FPS)
            if who == "jade" and vis["arm_r"] and (an == "cast" or i % 6 == 0):
                A, T, _ = rig.fk(ch)
                joint = rig.idx["shoulderR"]
                local = np.array(atts["arm_throw"]["upperR"]["vertices"]).reshape(-1, 5)[:, 2:4]
                P = local @ A[joint].T + T[joint] * SCALE
                ver.append(dict(anim=an, time=i/FPS, slot="arm_throw", v=np.round(P.ravel(), 3).tolist()))
            for L, m in meshes.items():
                if L[:2] == "f_" or not vis.get(L, True): continue
                P = skin(ch, L); n = int(((area(m["V"][m["tri"]]) * area(P[m["tri"]]) <= 0) & m["paint"]).sum()); folds[f"{an}.{L}"] = folds.get(f"{an}.{L}", 0) + n
                if i % 6 == 0: ver.append(dict(anim=an, time=i / FPS, slot=L, v=np.round(P.ravel() * SCALE, 3).tolist()))
    print(who, "verts", sum(len(m["v"]) for m in meshes.values()), "folds", {k: v for k, v in folds.items() if v}); (TMP / f"{who}_verify.json").write_text(json.dumps(dict(name=name, samples=ver)), encoding="utf-8")
    if "--no-sheet" in sys.argv: return
    q = .37; H = int(1330 * q); tex = {L: cv2.resize(m["img"].astype(np.float32) / 255 * np.concatenate([np.repeat(m["img"][..., 3:] / 255., 3, 2), np.ones_like(m["img"][..., 3:])], 2).astype(np.float32), None, fx=q, fy=q, interpolation=cv2.INTER_AREA) for L, m in meshes.items()}
    def draw(an, i):
        ch = baked[an][i]; t = i / FPS; vis = seen(spec, an, t); W_ = int(1100 * q); buf = np.zeros((H, W_, 3), np.float32) + np.float32([.35, .58, .44]); fc = face_at(an, t)
        for L in spec["order"]:
            L = (fc and "f_" + fc) if L == "face" else L
            if not L or not vis.get(L, True): continue
            m = meshes[L]; D = rig.to_img(skin(ch, L)) * q; U = m["v"] * q; mx = np.zeros((H, W_), np.float32); my = np.zeros((H, W_), np.float32); ok = np.zeros((H, W_), bool)
            for k in np.nonzero(m["paint"])[0]:
                d, u = D[m["tri"][k]], U[m["tri"][k]]; x0, y0 = np.floor(d.min(0)).astype(int); x1, y1 = np.ceil(d.max(0)).astype(int) + 1; x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W_), min(y1, H)
                if x0 >= x1 or y0 >= y1: continue
                M = cv2.getAffineTransform(d.astype(np.float32), u.astype(np.float32)); yy, xx = np.mgrid[y0:y1, x0:x1]; e = [(d[(j + 1) % 3, 0] - d[j, 0]) * (yy - d[j, 1]) - (d[(j + 1) % 3, 1] - d[j, 1]) * (xx - d[j, 0]) for j in range(3)]; s = np.sign(sum(x.flat[0] for x in e)) or 1; ins = np.all([x * s >= -1e-3 * 9 for x in e], 0)
                mx[y0:y1, x0:x1][ins] = (M[0, 0] * xx + M[0, 1] * yy + M[0, 2])[ins]; my[y0:y1, x0:x1][ins] = (M[1, 0] * xx + M[1, 1] * yy + M[1, 2])[ins]; ok[y0:y1, x0:x1] |= ins
            c = cv2.remap(tex[L], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) * ok[..., None]; buf = buf * (1 - c[..., 3:]) + c[..., :3]
        im = Image.fromarray((buf.clip(0, 1) * 255).astype(np.uint8)); ImageDraw.Draw(im).text((6, 4), f"{an} {t:.2f}", fill="yellow"); return im
    for tag, picks in dict(a=[("idle", 60), ("idle", 180), ("idle2", 20), ("idle2", 58), ("win", 6), ("win", 14), ("win", 30), ("bigwin", 6), ("bigwin", 48), ("bigwin", 64)], b=[("cast", i) for i in (8, 10, 12, 13, 14, 16, 22, 26, 27, 28, 30)] + [("bigIn", i) for i in (6, 7, 8, 9, 10, 11, 13)] + [("bigOut", i) for i in (5, 6, 7, 8, 9, 11)]).items():
        ims = [draw(*p) for p in picks]; k = .8 if tag == "b" else 1; ims = [i.resize((int(i.width * k), int(i.height * k)), Image.LANCZOS) for i in ims]; n = 5 if tag == "a" else 8; s = Image.new("RGB", (ims[0].width * n, ims[0].height * -(-len(ims) // n)))
        for i, m in enumerate(ims): s.paste(m, (i % n * m.width, i // n * m.height))
        s.save(TMP / f"rig_{who}_{tag}.jpg", quality=88)


for w in [a for a in sys.argv[1:] if a[:2] != "--"] or ("roxy", "jade"): build(w)
