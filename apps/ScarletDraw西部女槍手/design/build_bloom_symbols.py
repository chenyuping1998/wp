"""Scarlet Draw symbols (2026-12-20): batch-3 art -> reel stills + Spine 4.2 win rigs.

Replaces the Fang symbols. For each symbol this writes
  static/assets/sprites/bloomSymbols/<n>.png           384x384 reel still (gbH1 ... gbS)
  static/assets/spines/bloomWins/<n>/<n>.{json,atlas,png}   win / land / idle / win_loop / tease  (fangWin<N>)
The rig's rest pose is the still exactly (same image, same size), so FangSymbolWin's hard hand-over stays seamless.

Each rig is one picture on a pivot bone plus two additive layers: a copy of the art (flash at the pop) and a soft
round back glow. No rings, rays or sparkles (memory: those read cheap). Every symbol has its own move on the
shared beat (anticipation, pop, act, settle):
  H1 moonflower  blooms: breathes open twice and turns a little       W  medallion: big pop, glint, slow tilt
  H2 perfume     tips forward and puffs (squeeze) like a spray        S  moon lantern: swings from its ring
  H3 poison vial shivers fast, bubbling                               L1-L5 letters: two hops with squash
  H4 black rose  sways from the stem

usage: python design/build_bloom_symbols.py

12-20: the rigs are now built by build_bloom_symbol_acts.py (parts + a scene per symbol); running this file runs that.
The pose functions here (land/idle/loop/tease) are still used by it for the whole-card moves.
"""
import json
import sys
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

APP = Path(__file__).resolve().parents[1]
CELS = Path("E:/stake/proposals/ScarletDraw西部女槍手/cels")
STILLS = APP / "static/assets/sprites/bloomSymbols"
RIGS = APP / "static/assets/spines/bloomWins"
S = 384          # still / rig size (old Fang stills were 256 and looked soft at 2x)
FPS = 30
PAD = 2

# name -> (source code, fill of the 384 box, pivot: 'center' | 'bottom' | 'top', flavour, glow colour)
SYMBOLS = {
    "h1": ("B3-sym-H1", .95, "center", "bloom", "e6b8ff"),
    "h2": ("B3-sym-H2", .95, "bottom", "spray", "ff7ab8"),
    "h3": ("B3-sym-H3", .95, "bottom", "shiver", "9dff5a"),
    "h4": ("B3-sym-H4", .95, "bottom", "sway", "ff5470"),
    "w": ("B3-sym-W-scarlett", .97, "center", "medal", "ffc8f0"),
    "w_delilah": ("B3-sym-W-delilah", .97, "center", "medal", "c8ffb0"),
    "s": ("B3-sym-S", .97, "top", "swing", "a8f0ff"),
    "l1": ("B3-sym-L1", .82, "bottom", "hop", "d070b0"),
    "l2": ("B3-sym-L2", .82, "bottom", "hop", "80e070"),
    "l3": ("B3-sym-L3", .82, "bottom", "hop", "ff6060"),
    "l4": ("B3-sym-L4", .82, "bottom", "hop", "7090ff"),
    "l5": ("B3-sym-L5", .82, "bottom", "hop", "e0a060"),
}


def source(code):
    for d in ("batch3_fixed", "batch3"):
        p = CELS / d / f"{code}.png"
        if p.exists():
            return Image.open(p).convert("RGBA")
    raise SystemExit(f"missing {code}")


def still(code, fill):
    im = source(code)
    a = np.asarray(im)[..., 3]
    ys, xs = np.where(a > 12)
    im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    k = S * fill / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.alpha_composite(im, ((S - im.width) // 2, (S - im.height) // 2))
    return out


def glow_texture(n=256):
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    g = np.exp(-(x * x + y * y) * 3.2) * np.clip(1 - np.sqrt(x * x + y * y), 0, 1)
    a = (g / g.max() * 255).astype(np.uint8)
    rgba = np.dstack([np.full_like(a, 255)] * 3 + [a])
    return Image.fromarray(rgba, "RGBA")


# ---------------------------------------------------------------- motion
def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def out_back(t, k=1.7):
    t = min(1.0, max(0.0, t)) - 1
    return 1 + (k + 1) * t ** 3 + k * t ** 2


def settle(t):
    """1 -> 0 with one soft overshoot."""
    t = min(1.0, max(0.0, t))
    return math.cos(t * math.pi * 1.5) * (1 - t) ** 2 if t < 1 else 0.0


def win_pose(t, flavour, dur=1.7):
    """Returns (dx, dy, rot, sx, sy, flash, glow) for the win; dy up in skeleton units."""
    P = {"medal": 1.26, "hop": 1.14}.get(flavour, 1.2)
    rise = {"hop": 18, "swing": 8, "medal": 22}.get(flavour, 24)
    if t < .12:  # anticipation: crouch
        a = ease(t / .12)
        dx, dy, rot, sx, sy = 0, -6 * a, 0, 1 + .06 * a, 1 - .08 * a
    elif t < .30:  # pop
        p = out_back((t - .12) / .18)
        dx, dy, rot = 0, -6 + (rise + 6) * p, 0
        sx = 1.06 + (P - 1.06) * p
        sy = .92 + (P - .92) * p
    else:
        h = t - .30
        # leaves the act over the last 0.45 s, with one overshoot
        back = 1 - ease((t - 1.25) / .45)
        o = settle((t - 1.25) / .45) * .25 if t > 1.25 else 0
        env = min(1, h / .08) * back
        dx, dy, rot = 0, rise * back, 0
        sx = sy = 1 + (P - 1) * back - o * (P - 1)
        if flavour == "bloom":     # breathes open twice and turns
            b = math.sin(h * 2 * math.pi / .5) * .05 * env
            sx += b; sy += b
            rot = 8 * math.sin(h * 2 * math.pi / .95) * env
        elif flavour == "spray":   # tips forward, puffs twice
            rot = -14 * env
            sq = max(0, math.sin(h * 2 * math.pi / .4)) * .06 * env
            sx += sq; sy -= sq
        elif flavour == "shiver":  # fast shiver, bubbling
            rot = 5 * math.sin(h * 2 * math.pi * 11) * env * (1 - .5 * h)
            dx = 2.5 * math.sin(h * 2 * math.pi * 7.3) * env
        elif flavour == "sway":    # rose sways from the stem
            rot = 11 * math.sin(h * 2 * math.pi / .9) * env
        elif flavour == "swing":   # lantern swings from its ring, damped
            rot = 16 * math.sin(h * 2 * math.pi / .85) * math.exp(-h * 1.3) * back
        elif flavour == "medal":   # slow tilt, a second pulse
            rot = 5 * math.sin(h * 2 * math.pi / 1.1) * env
            b = max(0, math.sin((h - .25) * 2 * math.pi / .7)) * .05 * env if h > .25 else 0
            sx += b; sy += b
        elif flavour == "hop":     # two small hops with squash
            ph = (h % .42) / .42
            hop = math.sin(ph * math.pi) * (1 if h < .84 else 0) * env
            dy += 14 * hop
            sq = (1 - hop) * .05 * env if h < .84 else 0
            sx += sq; sy -= sq
            rot = 4 * math.sin(h * 2 * math.pi / .84) * env
    flash = .55 * math.exp(-((t - .30) / .09) ** 2) + (.25 * math.exp(-((t - .9) / .08) ** 2) if flavour == "medal" else 0)
    glow = .75 * ease((t - .14) / .2) * (1 - ease((t - 1.2) / .5))
    return dx, dy, rot, sx, sy, flash, glow


# Left/right snap, leap height in rig pixels, tilt, and weight by prize type.
LANDING = {
    "bloom": (-1, 47, 6, .95),
    "spray": (1, 44, 10, 1.0),
    "shiver": (-1, 49, 8, 1.0),
    "sway": (1, 41, 12, .87),
    "medal": (1, 37, 8, .83),
    "swing": (-1, 19, 16, .66),
    "hop": (1, 41, 10, .80),
}


def land_pose(t, flavour, dur=.70, name=""):
    direction, leap, tilt, weight = LANDING[flavour]
    if flavour == "hop" and name[-1:] in {"2", "4"}:
        direction = -1

    # First contact follows the reel. The higher rebound starts after that
    # recoil and has a second, smaller contact before the still pose takes over.
    poses = [
        (0,       0,      0,         0,          0,     0,    0),
        (.0667,   0,     -8*weight,  -tilt*.28,   .135, -.15, .50),
        (.1333,   0,      0,         tilt*.18,   -.040,  .05, .28),
        (.2500,   5,      leap,      tilt,       -.050,  .10, .22),
        (.3667,  -1,     -5*weight,  -tilt*.44,   .105, -.12, .20),
        (.4667,   1,      leap*.22,   tilt*.22,  -.022,  .04, .13),
        (.5667,   0,      0,         -tilt*.13,   .026, -.03, .06),
        (.6333,   0,      leap*.045,  tilt*.03,  -.008,  .01, 0),
        (.70,     0,      0,         0,          0,     0,    0),
    ]
    for left, right in zip(poses, poses[1:]):
        if t <= right[0]:
            p = ease((t - left[0]) / (right[0] - left[0]))
            dx, dy, rotation, sx, sy, glow = (a + (b - a) * p for a, b in zip(left[1:], right[1:]))
            return direction * dx, dy, direction * rotation, 1 + sx * weight, 1 + sy * weight, 0, glow * weight
    return 0, 0, 0, 1, 1, 0, 0


def idle_pose(t, flavour, dur=2.4):
    w = 2 * math.pi * t / dur
    if flavour == "swing":
        return 0, 0, 3.2 * math.sin(w), 1, 1, 0, .22 + .1 * math.sin(w * 2)
    if flavour == "medal":
        b = .022 * math.sin(w)
        return 0, 0, 1.5 * math.sin(w), 1 + b, 1 + b, 0, .2 + .12 * math.sin(w)
    # between spins (IdleSheen hands one tile at a time its idle): a small act of its own, then still
    env = math.sin(min(1, t / dur) * math.pi) ** 2
    if flavour == "bloom":
        b = .03 * env
        return 0, 0, 3 * math.sin(w * 2) * env, 1 + b, 1 + b, 0, .25 * env
    if flavour == "spray":
        sq = max(0, math.sin(w * 3)) * .035 * env
        return 0, 0, -5 * env, 1 + sq, 1 - sq, 0, .15 * env
    if flavour == "shiver":
        return 1.5 * math.sin(t * 2 * math.pi * 9) * env, 0, 3 * math.sin(t * 2 * math.pi * 11) * env, 1, 1, 0, .25 * env
    if flavour == "sway":
        return 0, 0, 5 * math.sin(w * 1.5) * env, 1, 1, 0, .15 * env
    b = .02 * env
    return 0, 3 * env, 0, 1 + b, 1 + b, 0, 0


def loop_pose(t, flavour, dur=1.6):
    # starts and ends on the rest pose: it follows the win clip, which ends there
    w = 2 * math.pi * t / dur
    up = (1 - math.cos(w)) / 2
    rot = {"swing": 6 * math.sin(w), "sway": 5 * math.sin(w), "spray": -8 * up}.get(flavour, 2 * math.sin(w))
    return 0, 6 * up, rot, 1 + .07 * up, 1 + .07 * up, 0, .3 + .3 * up


def tease_pose(t, flavour, dur=1.5):
    env = math.sin(min(1, t / dur) * math.pi)
    rot = 4.5 * math.sin(t * 2 * math.pi * 7) * env
    return 0, 2 * env, rot, 1 + .05 * env, 1 + .05 * env, 0, .35 * env


ANIMS = {"win": (win_pose, 1.7), "land": (land_pose, .7), "idle": (idle_pose, 2.4),
         "win_loop": (loop_pose, 1.6), "tease": (tease_pose, 1.5)}


def r4(v):
    return round(float(v), 4)


def make_animation(an, flavour, glow_hex, name):
    fn, dur = ANIMS[an]
    n = round(dur * FPS)
    rot, tr, sc, art_c, glow_c = [], [], [], [], []
    for fi in range(n + 1):
        t = fi / FPS
        pose_t = min(t, dur)
        dx, dy, r, sx, sy, flash, g = (fn(pose_t, flavour, name=name) if an == "land" else fn(pose_t, flavour))
        tt = round(t, 6)
        rot.append({"time": tt, "value": r4(r)})
        tr.append({"time": tt, "x": r4(dx), "y": r4(dy)})
        sc.append({"time": tt, "x": r4(sx), "y": r4(sy)})
        art_c.append({"time": tt, "color": f"ffffff{max(0, min(255, round(flash * 255))):02x}"})
        glow_c.append({"time": tt, "color": f"{glow_hex}{max(0, min(255, round(g * 255))):02x}"})
    for k in (rot, tr, sc, art_c, glow_c):
        k[0]["time"] = 0
    return {
        "bones": {"pivot": {"rotate": rot, "translate": tr, "scale": sc}},
        "slots": {"flash": {"rgba": art_c}, "glow": {"rgba": glow_c}},
    }


def build(name, code, fill, pivot, flavour, glow_hex):
    im = still(code, fill)
    STILLS.mkdir(parents=True, exist_ok=True)
    im.save(STILLS / f"{name}.png")

    a = np.asarray(im)[..., 3]
    ys, xs = np.where(a > 12)
    # pivot in image px (y down) -> skeleton units (y up, origin at the still's centre)
    px = (xs.min() + xs.max()) / 2
    py = {"center": (ys.min() + ys.max()) / 2, "bottom": ys.max() - 6, "top": ys.min() + 8}[pivot]
    bx, by = px - S / 2, S / 2 - py

    out = RIGS / name
    out.mkdir(parents=True, exist_ok=True)
    glow = glow_texture()
    W, H = S + glow.width + 4 * PAD, S + 2 * PAD
    page = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    page.paste(im, (PAD, PAD))
    page.paste(glow, (S + 3 * PAD, PAD))
    page.save(out / f"{name}.png")
    (out / f"{name}.atlas").write_text("\n".join([
        f"{name}.png", f"size:{W},{H}", "filter:Linear,Linear", "pma:false",
        "art", f"bounds:{PAD},{PAD},{S},{S}",
        "glow", f"bounds:{S + 3 * PAD},{PAD},{glow.width},{glow.height}",
    ]) + "\n", encoding="utf-8", newline="\n")

    anims = {an: make_animation(an, flavour, glow_hex, name) for an in ANIMS}
    doc = {
        "skeleton": {"hash": name, "spine": "4.2.74", "x": -S / 2, "y": -S / 2, "width": S, "height": S, "fps": FPS},
        "bones": [
            {"name": "root"},
            {"name": "pivot", "parent": "root", "x": r4(bx), "y": r4(by)},
            {"name": "art", "parent": "pivot", "x": r4(-bx), "y": r4(-by)},
        ],
        "slots": [
            {"name": "glow", "bone": "art", "color": f"{glow_hex}00", "attachment": "glow", "blend": "additive"},
            {"name": "art", "bone": "art", "attachment": "art"},
            {"name": "flash", "bone": "art", "color": "ffffff00", "attachment": "art", "blend": "additive"},
        ],
        "skins": [{"name": "default", "attachments": {
            "glow": {"glow": {"width": glow.width, "height": glow.height, "scaleX": S * 1.35 / glow.width,
                               "scaleY": S * 1.35 / glow.height}},
            "art": {"art": {"width": S, "height": S}},
            "flash": {"art": {"width": S, "height": S}},
        }}],
        "animations": anims,
    }
    (out / f"{name}.json").write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    print(f"{name}: {code} pivot {pivot} ({px:.0f},{py:.0f}) page {W}x{H}")


if __name__ == "__main__" and "--legacy" not in sys.argv:
    import subprocess
    subprocess.run([sys.executable, str(Path(__file__).with_name("build_bloom_symbol_acts.py")), *sys.argv[1:]], check=True)
elif __name__ == "__main__":
    for k, v in SYMBOLS.items():
        if "--land-only" in sys.argv:
            path = RIGS / k / f"{k}.json"
            doc = json.loads(path.read_text(encoding="utf-8"))
            doc["animations"]["land"] = make_animation("land", v[3], v[4], k)
            path.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
        else:
            build(k, *v)
