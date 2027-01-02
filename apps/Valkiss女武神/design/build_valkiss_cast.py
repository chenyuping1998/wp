"""VALKISS valkyries: cels/layers/vk_<who>/ (valkiss_cast_layers.py) -> weighted-mesh Spine 4.2.74 rigs with baked follow-through.

Coordinates below are pixels of the approved figure; the canvas has PX px left of it and PAD px above it.
Sigrun's spear stands on the ground: `plant` is where her hand holds it (offset and tilt from the drawing), and the arm is
solved to reach it, so body and spear never drag each other about. Arms that change pose completely are swapped for the
painted pose while they pass at full speed (`show`). The hands on the hips have the body's own weights and cannot slide.
Hair, skirts, furs and the shield are springs; stand() / into() are in cast_rig_engine.py. `propTip` is where effects leave
her (Sigrun: spear head, or the open hand after a throw; Freya: shield boss, or the open hand).
usage: python design/build_valkiss_cast.py [sigrun freya] [--no-sheet]     out: static/assets/spines/hostess/<who>Hostess/, sheets in TMP
"""
import json, math, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
from cast_rig_engine import C, FPS, K, Rig, S, W_band, W_chain, W_rigid, grid_mesh, into, load_rgba, merge, overlap, pack_atlas, ring, simulate, ss, stand

APP = Path(__file__).resolve().parents[1]; LAYERS = Path("E:/stake/proposals/Valkiss女武神/cels/layers"); TMP = Path("D:/AI-work/temp/valkiss/build")
PAD, PX, CW, SCALE = 512, 320, 1440, .75
FACES = ("half", "closed", "smile", "joy", "wow", "focus", "wink")
rot = lambda f, z, g, gr, wind, ph, mx: dict(kind="rot", f=f, z=z, g=g, gr=gr, wind=wind, ph=ph, max=mx)
def blink(t, back=None): return [(t, "closed"), (t + .13, back)]          # the lids travel for .1 s each way (src/game/castFaces.ts)



def sigrun():
    bones = [("root", None, (520, 1536)), ("hips", "root", (570, 660)), ("waist", "hips", (560, 545)), ("chest", "waist", (565, 410)), ("neck", "chest", (585, 262)), ("head", "neck", (565, 222)),
             ("shoulderL", "chest", (508, 305)), ("elbowL", "shoulderL", (385, 455)), ("handL", "elbowL", (205, 515)), ("upS", "chest", (522, 312)), ("upE", "upS", (411, 169)), ("upH", "upE", (347, -34)),
             ("thS", "chest", (510, 312)), ("thE", "thS", (290, 345)), ("thH", "thE", (150, 350)), ("h1", "head", (640, 170)), ("h2", "h1", (685, 310)), ("h3", "h2", (712, 440)),
             ("kl1", "hips", (440, 612)), ("kl2", "kl1", (385, 790)), ("kr1", "hips", (704, 612)), ("kr2", "kr1", (745, 790))]
    torso = W_band([(240, "head"), (260, "neck"), (288, "chest"), (420, "chest"), (540, "waist"), (650, "hips"), (800, "hips"), (1280, "root")])
    chain = W_chain([(508, 305), (385, 455), (205, 515), (150, 533)], ["shoulderL", "elbowL", "handL"], band=46, parent="chest", lead=60)
    def arm(P):        # everything outside the band of the forearm is spear: stiff
        w = chain(P); o = np.where((P[:, 1] < 440) & (P[:, 0] < 290) | (P[:, 1] > 585), 1.0, 1 - ss((P[:, 0] - 236) / 32)); w = {b: v * (1 - o) for b, v in w.items()}; w["handL"] = w["handL"] + o; return w
    up = W_chain([(522, 312), (411, 169), (347, -34), (330, -90)], ["upS", "upE", "upH"], band=40, parent="chest", lead=40)
    th = W_chain([(510, 312), (290, 345), (150, 350), (20, 350)], ["thS", "thE", "thH"], band=40, parent="chest", lead=50)
    def idle(t):
        s = stand(t, 1)
        for n in ("hips", "waist", "chest"): s[n] = {k: (v if k in ("sx", "sy") else .62 * v) for k, v in s[n].items()}
        return merge(s, dict(plant=dict(tx=0, ty=0, rot=.5 * S(t, 8, -.6))))
    def idle2(t):       # lifts the spear and knocks it on the stone twice, looks across, winks
        tap = K(t, [(0, 0), (.35, 26), (.5, 0), (.62, 0), (.95, 20), (1.09, 0), (8, 0)])
        return merge(idle(t), dict(plant=dict(ty=tap, rot=-.06 * tap), chest=dict(ty=.08 * tap), head=dict(rot=K(t, [(0, 0), (.5, 3), (1.2, 4), (2.4, 3.2), (3.1, 0), (8, 0)]))))
    def win(t):         # up with the spear, and down on the ground with her weight behind it
        k = lambda *v: K(t, list(zip((0, .2, .44, 1.0, 1.22, 1.65, 2.2), v)))
        return dict(hips=dict(tx=k(0, 5, -8, -6, 3, 1, 0), ty=k(0, -9, 6, 4, -10, 0, 0), rot=k(0, -.6, 1.4, 1.1, -.5, 0, 0)), chest=dict(rot=k(0, -2, 3, 2.4, -1.6, -.2, 0) + ring(t, .44, .8), ty=k(0, -4, 8, 5, -5, 0, 0) - ring(t, .44, 2)), head=dict(rot=k(0, -3, 4.6, 3.4, -1.5, -.3, 0)),
                    plant=dict(tx=K(t, [(0, 0), (.2, 4), (.46, 26), (1.0, 20), (1.2, 0), (2.2, 0)]), ty=K(t, [(0, 0), (.16, 0), (.46, 118), (.62, 104), (.98, 112), (1.2, 0), (1.29, 7), (1.38, 0), (2.2, 0)]), rot=K(t, [(0, 0), (.2, -2), (.46, 9), (1.0, 6), (1.2, 0), (2.2, 0)])))
    def cast(t):        # draws the spear back over the hip, throws; the empty hand stays out for a beat
        k = lambda *v: K(t, list(zip((0, .28, .46, .7, .92, 1.25), v)))
        return dict(hips=dict(tx=k(0, 12, -13, -10, -3, 0), rot=k(0, -1.2, 1.5, 1, .2, 0)), chest=dict(rot=k(0, -4.4, 5, 3.4, 1, 0), ty=k(0, 3, -3, -1, 0, 0)), head=dict(rot=k(0, -2.5, 3, 2.4, 1, 0)),
                    plant=dict(tx=K(t, [(0, 0), (.3, 62), (.42, 40), (.9, 24), (1.25, 0)]), ty=K(t, [(0, 0), (.3, 96), (.42, 120), (.9, 70), (1.1, 0), (1.25, 0)]), rot=K(t, [(0, 0), (.28, 24), (.42, 58), (.9, 22), (1.12, 0), (1.25, 0)])),
                    thS=dict(rot=K(t, [(0, 30), (.38, 30), (.49, -7), (.6, 3), (.78, 2), (.93, 34), (1.25, 34)])), thE=dict(rot=K(t, [(0, 22), (.38, 22), (.52, -5), (.66, 1), (.8, 2), (.93, 16), (1.25, 16)])), thH=dict(rot=K(t, [(0, -20), (.4, -20), (.55, 12), (.72, 0), (1.25, 0)])))
    def bin_(t):
        k = lambda *v: K(t, list(zip((0, .18, .43, .57, .7), v)))
        return dict(hips=dict(tx=k(0, 6, -10, -15, -13), ty=k(0, -13, 5, 2, 0)), chest=dict(rot=k(0, -2.6, 3, 3.4, 2.6), ty=k(0, -6, 7, 3, 0)), head=dict(rot=k(0, -3, 2, 3.6, 2.6)), plant=dict(tx=K(t, [(0, 0), (.18, 6), (.3, 60), (.7, 60)]), ty=K(t, [(0, 0), (.14, 0), (.3, 230), (.7, 230)]), rot=K(t, [(0, 0), (.3, 20), (.7, 20)])),
                    upS=dict(rot=K(t, [(0, 34), (.28, 34), (.42, -6), (.55, 2), (.7, 0)])), upE=dict(rot=K(t, [(0, -14), (.28, -14), (.45, 3), (.7, 0)])))
    def big(t):
        dip = lambda u: .5 - .5 * math.cos(2 * math.pi * u / .6 + .5 * math.sin(2 * math.pi * u / .6)); d, dc, dh = dip(t), dip(t - .06), dip(t - .11)
        return dict(hips=dict(tx=-13 + 8 * S(t, 1.2), ty=-7 * d, rot=.9 * S(t, 1.2, -.15)), waist=dict(rot=-.9 * S(t, 1.2, -.5)), chest=dict(rot=2.6 + 1.4 * S(t, 1.2, -.8), ty=-3 * dc), head=dict(rot=2.6 + 1.8 * S(t, 1.2, -1.4) + .8 * dh, ty=-1.5 * dh), upS=dict(rot=2.6 * S(t, .6, .4) - 2.6 * S(0, .6, .4)), upE=dict(rot=-3.4 * S(t, .6, .1) + 3.4 * S(0, .6, .1)), plant=dict(tx=60, ty=230, rot=20))
    def bout(t):
        k = lambda *v: K(t, list(zip((0, .16, .34, .55, .8), v)))
        return dict(hips=dict(tx=k(-13, -15, -3, 2, 0), ty=k(0, 3, -8, 0, 0)), chest=dict(rot=k(2.6, 3.6, -1, -.4, 0)), head=dict(rot=k(2.6, 3.2, 0, -1, 0)), upS=dict(rot=K(t, [(0, 0), (.12, -4), (.26, 34), (.8, 34)])), upE=dict(rot=K(t, [(0, 0), (.26, -14), (.8, -14)])),
                    plant=dict(tx=K(t, [(0, 60), (.26, 60), (.42, 8), (.5, 0), (.8, 0)]), ty=K(t, [(0, 230), (.26, 210), (.44, 0), (.52, 6), (.6, 0), (.8, 0)]), rot=K(t, [(0, 20), (.26, 20), (.44, 0), (.8, 0)])))
    win, cast, bin_, bout = into(overlap(win, 2.2), idle, 2.2, .7), into(overlap(cast, 1.25), idle, 1.25, .34), into(overlap(bin_, .7, .015, .03), big, .7, .26), into(overlap(bout, .8, .03, .05), idle, .8, .3)
    N, U, T = "arm_l", "arm_up", "arm_throw"
    tip = lambda t, an: ("thH", (70, 345)) if an == "cast" and .42 <= t < .93 else ("handL", (197, 200))
    return dict(name="sigrunHostess", bones=bones, base={}, plant=("shoulderL", "elbowL", "handL"), order=["body", "face", "skirt_l", "skirt_r", "hair", "arm_r", "arm_l", "spear_up", "arm_up", "arm_throw"], with_=dict(spear_up="arm_up"), pairs=[(N, U, T)], grid=dict(body=15, arm_l=16, arm_r=14, arm_up=15, spear_up=22, arm_throw=14, hair=13, skirt_l=14, skirt_r=14),
                weights=dict(body=torso, arm_r=torso, arm_l=arm, arm_up=up, spear_up=W_rigid("upH"), arm_throw=th, hair=W_chain([(640, 170), (685, 310), (712, 440), (700, 560)], ["h1", "h2", "h3"], band=56, parent="head", lead=90),
                             skirt_l=W_chain([(440, 612), (385, 790), (350, 1010)], ["kl1", "kl2"], band=70, parent="hips", lead=90), skirt_r=W_chain([(704, 612), (745, 790), (762, 1000)], ["kr1", "kr2"], band=70, parent="hips", lead=90)),
                tips=dict(h3=(700, 560), kl2=(350, 1010), kr2=(762, 1000)), tip=tip,
                springs=dict(h1=rot(1.7, .42, .3, .12, .5, -.2, 3), h2=rot(1.35, .34, .5, .2, .9, -.9, 5), h3=rot(1.1, .3, .7, .26, 1.4, -1.6, 7), kl1=rot(1.3, .4, .4, .16, .6, -.4, 3), kl2=rot(1.05, .3, .6, .22, 1.3, -1.3, 6), kr1=rot(1.25, .4, .4, .16, .6, -.8, 3), kr2=rot(1.0, .3, .6, .22, 1.3, -1.7, 6)),
                anims=dict(idle=dict(dur=8., loop=True, fn=idle, face=blink(.7) + blink(3.5) + blink(6.1) + blink(6.5), show=[(0, N)]), idle2=dict(dur=8., loop=False, fn=idle2, warm=idle, face=[(.4, "focus"), (1.3, "smile"), (1.8, "wink"), (2.25, "smile"), (2.8, None)] + blink(4.6) + blink(6.5), show=[(0, N)]),
                           win=dict(dur=2.2, loop=False, fn=win, face=blink(.12, "smile") + [(.42, "joy"), (1.25, "smile"), (1.85, None)], show=[(0, N)]), cast=dict(dur=1.25, loop=False, fn=cast, face=[(.08, "focus"), (.6, "smile"), (1.1, None)], show=[(0, N), (.42, T), (.93, N)]),
                           bigIn=dict(dur=.7, loop=False, fn=bin_, face=[(.06, "half"), (.2, "wow"), (.55, "joy")], show=[(0, N), (.3, U)]), bigwin=dict(dur=2.4, loop=True, fn=big, face=[(0, "joy"), (1.3, "smile"), (1.6, "wink"), (1.95, "joy")], show=[(0, U)]),
                           bigOut=dict(dur=.8, loop=False, fn=bout, face=[(0, "joy"), (.3, "smile"), (.7, None)], show=[(0, U), (.26, N)])))


def freya():
    bones = [("root", None, (500, 1536)), ("hips", "root", (470, 660)), ("waist", "hips", (505, 540)), ("chest", "waist", (510, 430)), ("neck", "chest", (487, 240)), ("head", "neck", (487, 205)),
             ("furL", "waist", (205, 590)), ("shoulderR", "chest", (645, 305)), ("elbowR", "shoulderR", (690, 520)), ("handR", "elbowR", (775, 690)), ("shield", "handR", (802, 735)), ("furR", "elbowR", (655, 570)),
             ("upS", "chest", (590, 268)), ("upE", "upS", (685, 150)), ("upH", "upE", (735, -20)), ("furU", "upE", (690, 240)), ("thS", "chest", (380, 290)), ("thE", "thS", (110, 300)), ("thH", "thE", (-39, 294)), ("furO", "thE", (125, 340)),
             ("p1", "head", (425, 45)), ("p2", "p1", (330, 190)), ("p3", "p2", (235, 335)), ("s1", "hips", (505, 640)), ("s2", "s1", (500, 830)), ("s3", "s2", (490, 1020))]
    torso = W_band([(200, "head"), (224, "neck"), (256, "chest"), (420, "chest"), (530, "waist"), (620, "hips"), (800, "hips"), (1280, "root")])
    def on(base, *adds):        # base weights, then each (bone, share) takes its share
        def f(P):
            o = base(P)
            for b, g in adds:
                w = g(P[:, 0], P[:, 1]); o = {k: v * (1 - w) for k, v in o.items()}; o[b] = o.get(b, 0) + w
            return o
        return f
    arm_l = on(torso, ("furL", lambda x, y: ss((y - 590) / 130) * ss((345 - x) / 30)))
    arm_r = on(W_chain([(645, 305), (690, 520), (775, 690), (802, 735)], ["shoulderR", "elbowR", "handR"], band=36, parent="chest", lead=24), ("furR", lambda x, y: ss((y - 565) / 110) * ss((np.minimum(655 + (y - 540) * .55, np.where(y > 740, 672, 690)) - x) / 26) * (y < 828)), ("shield", lambda x, y: ss((y - 700) / 40) * np.where(y < 818, ss((x - 664) / 14), 1.)))
    up = on(W_chain([(590, 268), (685, 150), (735, -20), (755, -150)], ["upS", "upE", "upH"], band=30, parent="chest", lead=24), ("furU", lambda x, y: ss((y - 235) / 90) * ss((x - 600) / 40)))
    th = on(W_chain([(380, 290), (110, 300), (-39, 294), (-200, 290)], ["thS", "thE", "thH"], band=36, parent="chest", lead=36), ("furO", lambda x, y: ss((y - 340) / 120)))
    def idle(t):
        return merge(stand(t, -1), dict(elbowR=dict(rot=1.1 * S(t, 8, -1.2) + .4 * S(t, 4, -.8))))
    def idle2(t):       # lifts the shield, turns it over, sets it back; a satisfied smile
        return merge(idle(t), dict(shoulderR=dict(rot=K(t, [(0, 0), (.3, -2), (.8, 5.5), (2.3, 4.5), (2.9, -1), (3.3, 0), (8, 0)])), elbowR=dict(rot=K(t, [(0, 0), (.4, -1), (.95, 7), (2.3, 6), (3.0, -1), (3.5, 0), (8, 0)])), handR=dict(rot=K(t, [(0, 0), (.9, -6), (1.3, 7), (1.75, -6), (2.2, 3), (2.8, 0), (8, 0)])),
                                   chest=dict(rot=K(t, [(0, 0), (.8, -1.2), (2.3, -1), (3, 0), (8, 0)])), head=dict(rot=K(t, [(0, 0), (.7, -4), (2.2, -3.6), (3.0, 0), (8, 0)]))))
    def win(t):         # shoves the shield up and out as if into a rank
        k = lambda *v: K(t, list(zip((0, .2, .44, 1.05, 1.65, 2.2), v)))
        return dict(hips=dict(tx=k(0, -10, 5, 3, -2, 0), ty=k(0, -9, 5, 0, 0, 0), rot=k(0, .6, -1.6, -1.2, 0, 0)), chest=dict(rot=k(0, 2, -3, -2.2, .4, 0) - ring(t, .44, .9), ty=k(0, -4, 8, 3, 0, 0) - ring(t, .44, 2.4)), head=dict(rot=k(0, 3, -4, -3, .6, 0)),
                    shoulderR=dict(rot=k(0, -5, 6.5, 4.5, -1.5, 0)), elbowR=dict(rot=k(0, -5, 7, 5, -1, 0)), handR=dict(rot=K(t, [(0, 0), (.22, 5), (.48, -9), (.72, 2), (1.2, -2), (1.7, 0), (2.2, 0)])))
    def cast(t):        # winds up over the hip and flings the arm open towards the board
        k = lambda *v: K(t, list(zip((0, .28, .46, .7, .92, 1.25), v)))
        return dict(hips=dict(tx=k(0, 9, -13, -10, -3, 0), rot=k(0, -.9, 1.2, .8, .2, 0)), chest=dict(rot=k(0, -4, 4.4, 3, 1, 0), ty=k(0, -5, 5, 2, 0, 0)), head=dict(rot=k(0, -3, 3.4, 2.6, 1, 0)), shoulderR=dict(rot=k(0, 5, -4, -3, -1, 0)), elbowR=dict(rot=k(0, 3, -3, -2, 0, 0)),
                    thS=dict(rot=K(t, [(0, 38), (.38, 38), (.5, -8), (.62, 2), (.78, 1), (.93, 40), (1.25, 40)])), thE=dict(rot=K(t, [(0, 24), (.38, 24), (.53, -7), (.68, 1), (.8, 3), (.93, 22), (1.25, 22)])), thH=dict(rot=K(t, [(0, 22), (.4, 22), (.56, -12), (.74, 0), (1.25, 0)])))
    def bin_(t):
        k = lambda *v: K(t, list(zip((0, .18, .43, .57, .7), v)))
        return dict(hips=dict(tx=k(0, -6, 11, 13, 12), ty=k(0, -11, 5, 2, 0)), chest=dict(rot=k(0, 2.6, -3.2, -3.4, -2.6), ty=k(0, -6, 7, 3, 0)), head=dict(rot=k(0, 3, -2, -3.4, -2.6)), shoulderR=dict(rot=K(t, [(0, 0), (.15, -5), (.27, 30), (.7, 30)])), elbowR=dict(rot=K(t, [(0, 0), (.15, -3), (.27, 34), (.7, 34)])),
                    upS=dict(rot=K(t, [(0, -40), (.26, -40), (.42, 6), (.55, -2), (.7, 0)])), upE=dict(rot=K(t, [(0, -22), (.28, -22), (.46, 5), (.7, 0)])))
    def big(t):
        dip = lambda u: .5 - .5 * math.cos(2 * math.pi * u / .6 + .5 * math.sin(2 * math.pi * u / .6)); d, dc, dh = dip(t), dip(t - .06), dip(t - .11)
        return dict(hips=dict(tx=12 - 8 * S(t, 1.2), ty=-7 * d, rot=-.9 * S(t, 1.2, -.15)), waist=dict(rot=.9 * S(t, 1.2, -.5)), chest=dict(rot=-2.6 - 1.4 * S(t, 1.2, -.8), ty=-3 * dc), head=dict(rot=-2.6 - 1.8 * S(t, 1.2, -1.4) - .8 * dh, ty=-1.5 * dh), upS=dict(rot=-2.5 * S(t, .6, .4) + 2.5 * S(0, .6, .4)), upE=dict(rot=-3 * S(t, .6, -.3) + 3 * S(0, .6, -.3)), shoulderR=dict(rot=30), elbowR=dict(rot=34))
    def bout(t):
        k = lambda *v: K(t, list(zip((0, .16, .34, .55, .8), v)))
        return dict(hips=dict(tx=k(12, 14, 3, -2, 0), ty=k(0, 3, -7, 0, 0)), chest=dict(rot=k(-2.6, -3.6, 1, .5, 0)), head=dict(rot=k(-2.6, -3.2, 0, 1, 0)), upS=dict(rot=K(t, [(0, 0), (.12, 4), (.26, -40), (.8, -40)])), upE=dict(rot=K(t, [(0, 0), (.26, -22), (.8, -22)])),
                    shoulderR=dict(rot=K(t, [(0, 30), (.26, 30), (.44, -4), (.6, 1.5), (.8, 0)])), elbowR=dict(rot=K(t, [(0, 34), (.26, 34), (.46, -2), (.8, 0)])))
    win, cast, bin_, bout = into(overlap(win, 2.2), idle, 2.2, .8), into(overlap(cast, 1.25), idle, 1.25, .4), into(overlap(bin_, .7, .015, .03), big, .7, .26), into(overlap(bout, .8, .03, .05), idle, .8, .36)
    R, U, L, T = "arm_r", "arm_up", "arm_l", "arm_open"
    tip = lambda t, an: ("thH", (-120, 285)) if an == "cast" and .4 <= t < .93 else ("shield", (850, 925))
    return dict(name="freyaHostess", bones=bones, base={}, order=["pony", "body", "face", "skirt", "arm_l", "arm_open", "arm_r", "arm_up"], pairs=[(R, U), (L, T)], grid=dict(body=15, pony=16, arm_l=15, arm_r=16, arm_up=16, arm_open=15, skirt=15),
                weights=dict(body=torso, pony=W_chain([(425, 45), (330, 190), (235, 335), (110, 580)], ["p1", "p2", "p3"], band=60, parent="head", lead=50), arm_l=arm_l, arm_r=arm_r, arm_up=up, arm_open=th, skirt=W_chain([(505, 640), (500, 830), (490, 1020), (460, 1290)], ["s1", "s2", "s3"], band=80, parent="hips", lead=120)),
                tips=dict(p3=(110, 580), shield=(850, 1100), furL=(205, 850), furR=(645, 810), furU=(690, 580), furO=(120, 770), s3=(460, 1290)), tip=tip,
                springs=dict(p1=rot(1.7, .42, .3, .12, .4, -.2, 3), p2=rot(1.3, .34, .5, .2, .9, -.9, 6), p3=rot(1.05, .3, .7, .26, 1.4, -1.6, 9), shield=rot(1.5, .26, .3, .16, .25, -.8, 5), furL=rot(1.3, .34, .5, .2, .8, -.7, 5), furR=rot(1.3, .5, .3, .2, .8, -1.2, 40) | dict(gravity=.7), furU=rot(1.5, .5, .3, .3, .9, -.4, 60) | dict(gravity=.85), furO=rot(1.5, .5, .3, .3, .7, -.4, 60) | dict(gravity=.85),
                             s1=rot(1.4, .42, .35, .14, .3, -.3, 2.2), s2=rot(1.15, .34, .5, .2, .8, -1, 3.5), s3=rot(1.0, .3, .65, .24, 1.2, -1.7, 6)),
                anims=dict(idle=dict(dur=8., loop=True, fn=idle, face=blink(1.) + blink(3.8) + blink(4.15) + blink(6.6), show=[(0, L), (0, R)]), idle2=dict(dur=8., loop=False, fn=idle2, warm=idle, face=blink(.4) + [(1.2, "smile"), (2.9, None)] + blink(4.9) + blink(6.6), show=[(0, L), (0, R)]),
                           win=dict(dur=2.2, loop=False, fn=win, face=blink(.12, "smile") + [(.42, "joy"), (1.2, "smile"), (1.4, "wink"), (1.7, "smile"), (1.95, None)], show=[(0, L), (0, R)]),
                           cast=dict(dur=1.25, loop=False, fn=cast, face=[(.08, "focus"), (.55, "joy"), (.95, "smile"), (1.15, None)], show=[(0, L), (0, R), (.4, T), (.93, L)]),
                           bigIn=dict(dur=.7, loop=False, fn=bin_, face=[(.06, "half"), (.2, "wow"), (.55, "joy")], show=[(0, L), (0, R), (.27, U)]), bigwin=dict(dur=2.4, loop=True, fn=big, face=[(0, "joy"), (1.3, "smile"), (1.6, "wink"), (1.95, "joy")], show=[(0, U), (0, L)]),
                           bigOut=dict(dur=.8, loop=False, fn=bout, face=[(0, "joy"), (.3, "smile"), (.7, None)], show=[(0, U), (0, L), (.26, R)])))


def reach(rig, names, fn):
    """`plant` -> shoulder, elbow and hand turns that put the hand there (two-bone solve; the elbow keeps its side)"""
    s, e, h = (rig.idx[n] for n in names); l1, l2 = rig.local[e], rig.local[h]; a, b = np.hypot(*l1), np.hypot(*l2); side = np.sign(l1[0] * l2[1] - l1[1] * l2[0]); ang = lambda v: math.degrees(math.atan2(v[1], v[0]))
    def f(t):
        ch = {k: dict(v) for k, v in fn(t).items()}; p = ch.pop("plant", {}); A, T, _ = rig.fk({k: v for k, v in ch.items() if k not in names}); i = rig.parent[s]; to = rig.P[h] + [p.get("tx", 0), p.get("ty", 0)]
        v = np.linalg.solve(A[i], to - T[i]) - rig.local[s]; d = min(max(np.hypot(*v), abs(a - b) + 2), (a + b) * .9985); bend = math.degrees(math.acos(max(-1, min(1, (d * d - a * a - b * b) / (2 * a * b)))))
        turn = side * bend; r1 = ang(v) - math.degrees(math.atan2(b * math.sin(math.radians(turn)), a + b * math.cos(math.radians(turn)))) - ang(l1); r2 = turn - (ang(l2) - ang(l1)); w = lambda x: (x + 180) % 360 - 180
        r1, r2 = w(r1), w(r2); ch[names[0]] = dict(rot=r1); ch[names[1]] = dict(rot=r2); ch[names[2]] = dict(rot=w(p.get("rot", 0) - r1 - r2 - math.degrees(math.atan2(A[i][1, 0], A[i][0, 0])))); return ch
    return f


def seen(spec, an, t):
    """which swap arms are out at time t: the last name of each pair wins"""
    a = spec["anims"][an]; pairs = spec["pairs"]; vis = {}
    for p in pairs:
        n = [n for (t0, n) in a["show"] if t0 <= t + 1e-6 and n in p][-1]; vis.update({q: q == n for q in p})
    for k, v in spec.get("with_", {}).items(): vis[k] = vis[v]
    return vis


def fit_atlas(src, crops, out, name):
    """the sharpest page that is not larger than 1024x2048 (every page is decoded at start: iPhone 12 memory budget)"""
    for k in (.75, .72, .69, .66, .63, .6):
        try: return pack_atlas(src, crops, out, name, k), print("  texture scale", k)
        except SystemExit: pass
    raise SystemExit(name + ": parts do not fit")
def build(who):
    spec = dict(sigrun=sigrun, freya=freya)[who](); lift = lambda p: (p[0] + PX, p[1] + PAD); spec["bones"] = [(n, p, lift(q)) for n, p, q in spec["bones"]] + [("propTip", "root", lift((500, 700)))]; spec["tips"] = {k: lift(v) for k, v in spec["tips"].items()}
    rig = Rig(spec); src = LAYERS / f"vk_{who}"; name = spec["name"]; out = APP / "static/assets/spines/hostess" / name; r3, r4 = (lambda x: round(float(x), 3)), (lambda x: round(float(x), 4))
    for a in spec["anims"].values():
        for k in ("fn", "warm"):
            if spec.get("plant") and k in a: a[k] = reach(rig, spec["plant"], a[k])
    for a in spec["anims"].values(): a["fn"] = (lambda f: lambda t: merge(f(t), spec["base"]))(a["fn"])
    meshes = {}; files = {L: L for L in spec["order"] if L != "face"} | {f"f_{e}": f"f_{e}" for e in ("base",) + tuple(FACES)}
    for L in files:
        img = load_rgba(src / f"{L}.png"); step = 10 if L[:2] == "f_" else spec["grid"].get(L, 14); v, tri, crop = grid_mesh(img[..., 3], step); wd = spec["weights"]["body" if L[:2] == "f_" else L](v - [PX, PAD]); names = list(wd)
        W = np.stack([np.clip(np.asarray(wd[b], float) * np.ones(len(v)), 0, None) for b in names], 1); W[W < .01] = 0; W /= W.sum(1, keepdims=True); cen = v[tri].mean(1).astype(int); al = img[..., 3]
        paint = np.array([al[max(0, y - 5):y + 6, max(0, x - 5):x + 6].max(initial=0) > 24 for x, y in cen]); meshes[L] = dict(img=img, v=v, tri=tri, crop=crop, bones=[rig.idx[b] for b in names], W=W, paint=paint, V=np.stack([rig.to_spine(q) for q in v]))
    baked = {k: simulate(rig, spec, a) for k, a in spec["anims"].items()}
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
    sk = {"skeleton": {"spine": "4.2.74", "x": r3(-rig.O[0] * SCALE), "y": 0, "width": r3(CW * SCALE), "height": r3((1536 + PAD) * SCALE), "images": "", "audio": ""}, "bones": jb, "slots": slots, "skins": [{"name": "default", "attachments": atts}], "animations": aj}
    out.mkdir(parents=True, exist_ok=True); (out / f"{name}.json").write_text(json.dumps(sk, separators=(",", ":")), encoding="utf-8"); fit_atlas(src, crops, out, name)
    # checks: turned-over triangles that hold paint, samples for verify_hostess_rig.mjs, contact sheet
    area = lambda p: (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0]); folds = {}; ver = []
    for an, fr in baked.items():
        for i, ch in enumerate(fr):
            vis = seen(spec, an, i / FPS)
            for L, m in meshes.items():
                if L[:2] == "f_" or not vis.get(L, True): continue
                P = skin(ch, L); n = int(((area(m["V"][m["tri"]]) * area(P[m["tri"]]) <= 0) & m["paint"]).sum()); folds[f"{an}.{L}"] = folds.get(f"{an}.{L}", 0) + n
                if i % 6 == 0: ver.append(dict(anim=an, time=i / FPS, slot=L, v=np.round(P.ravel() * SCALE, 3).tolist()))
    print(who, "verts", sum(len(m["v"]) for m in meshes.values()), "folds", {k: v for k, v in folds.items() if v}); (TMP / f"{who}_verify.json").write_text(json.dumps(dict(name=name, samples=ver)), encoding="utf-8")
    if "--no-sheet" in sys.argv: return
    q = .3; X0, Y0 = 60, 60; H = int(1760 * q); tex = {L: cv2.resize(m["img"].astype(np.float32) / 255 * np.concatenate([np.repeat(m["img"][..., 3:] / 255., 3, 2), np.ones_like(m["img"][..., 3:])], 2).astype(np.float32), None, fx=q, fy=q, interpolation=cv2.INTER_AREA) for L, m in meshes.items()}
    def draw(an, i):
        ch = baked[an][i]; t = i / FPS; vis = seen(spec, an, t); W_ = int(1330 * q); buf = np.zeros((H, W_, 3), np.float32) + np.float32([.35, .58, .44]); fc = face_at(an, t)
        for L in spec["order"]:
            L = (fc and "f_" + fc) if L == "face" else L
            if not L or not vis.get(L, True): continue
            m = meshes[L]; D = (rig.to_img(skin(ch, L)) - [X0, Y0]) * q; U = m["v"] * q; mx = np.zeros((H, W_), np.float32); my = np.zeros((H, W_), np.float32); ok = np.zeros((H, W_), bool)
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


for w in [a for a in sys.argv[1:] if a[:2] != "--"] or ("sigrun", "freya"): build(w)
