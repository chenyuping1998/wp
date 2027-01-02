"""Assemble the final motion layers of the two hostesses (2026-12-20).

Inputs (proposals/ScarletDraw西部女槍手/cels/):
  batch1/M1-<who>-main.png       approved illustrations
  batch2_aligned/<who>/*.png     Codex part layers, registered by align_mb_layers.py
  batch2_redo/R2-<who>-*.png     whole-image edits ("change only X"), see MIDNIGHT_第2批重生單.md

Whole-image edits are diffed against the approved image; the changed region gives
  - face patches (eyes_closed, smile) = the edited pixels there,
  - a removed part (Delilah's hat / front hair / hanging arm) = the APPROVED pixels there,
    and what lay behind it = the edited pixels there (goes into the base).
Delilah's body is cut from the approved image (Codex redrew it when asked for single
parts); her bust is the approved pixels under the registered bust layer's mask, and the
base underneath is inpainted so the bust can move without showing a second outline.
Scarlett keeps the registered Codex layers; her pelvis gets a soft lower edge.

Output: cels/layers/<who>/<layer>.png + layers.json (back -> front) + check_<who>.png
Usage: python design/assemble_mb_layers.py
"""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

CELS = Path(r"E:/stake/proposals/ScarletDraw西部女槍手/cels")
OUT = CELS / "layers"


def load(p):
    return np.array(Image.open(p).convert("RGBA")).astype(np.float32)


def save(a, p):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(p)


def flat(a):
    al = a[..., 3:4] / 255.0
    return a[..., :3] * al + 128 * (1 - al)


def change_mask(orig, edit, thr=40, min_area=400, grow=5, feather=3):
    """Soft 0..1 mask of where the edit really changed the picture (re-encode noise dropped)."""
    d = np.abs(flat(orig) - flat(edit)).sum(-1) + np.abs(orig[..., 3] - edit[..., 3])
    m = (d > thr).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros(n, bool)
    keep[1:] = st[1:, cv2.CC_STAT_AREA] >= min_area
    m = keep[lab].astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    m = cv2.dilate(m, np.ones((grow * 2 + 1, grow * 2 + 1), np.uint8))
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), feather)
    return np.clip(m, 0, 1)


def masked(img, m):
    out = img.copy()
    out[..., 3] = img[..., 3] * m
    return out


def lerp(a, b, m):
    return a * (1 - m[..., None]) + b * m[..., None]


def face_patch(orig, edit, box):
    m = change_mask(orig, edit, thr=30, min_area=60, grow=3, feather=2)
    x0, y0, x1, y1 = box
    clip = np.zeros_like(m)
    clip[y0:y1, x0:x1] = 1
    return masked(edit, m * clip)


def part_mask(a, grow=2):
    m = (a[..., 3] > 128).astype(np.uint8)
    m = cv2.dilate(m, np.ones((grow * 2 + 1, grow * 2 + 1), np.uint8))
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)


def hair_pixels(orig, A, hair_parts, other_parts):
    """Soft mask of the pixels that really are hair. Codex drew each hair part as a full drawing that runs
    over the face, back and corset; cutting by its outline made a block of back and lacing swing with the
    hair (12-20 review). Colour clusters are learnt from pixels only the hair layers cover versus pixels
    only the body layers cover, and each pixel goes to the nearer side (ties lean to hair)."""
    al = lambda n: A(n)[..., 3] > 128
    hair = np.zeros(orig.shape[:2], bool)
    for n in hair_parts:
        hair |= al(n)
    skin = np.zeros_like(hair)
    for n in other_parts:
        skin |= al(n)
    dil = lambda m, k: cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)).astype(bool)
    ero = lambda m, k: cv2.erode(m.astype(np.uint8), np.ones((k, k), np.uint8)).astype(bool)
    solid = orig[..., 3] > 250
    lab = cv2.cvtColor(np.clip(orig[..., :3], 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    hs = ero(hair & ~dil(skin, 15), 5) & solid
    ns = ero(skin & ~dil(hair, 9), 5) & solid
    rng = np.random.default_rng(0)

    def km(x, k):
        x = x[rng.choice(len(x), min(40000, len(x)), replace=False)]
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.5)
        return cv2.kmeans(x, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)[2]

    ch, cn = km(lab[hs], 10), km(lab[ns], 16)
    X = lab.reshape(-1, 3)
    dh = np.min(((X[:, None] - ch[None]) ** 2).sum(-1), 1)
    dn = np.min(((X[:, None] - cn[None]) ** 2).sum(-1), 1)
    # lean to hair: a highlight or edge pixel left in the static base would trace the hair's outline
    # once the hair moves; anti-aliased edge pixels next to the hair count as hair too
    near = dil(hair, 31) & (orig[..., 3] > 8)
    m = (((dh < dn * 1.6).reshape(hair.shape) | ((orig[..., 3] < 250) & dil(hair, 9))) & near).astype(np.uint8)
    el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, el(3))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, el(7))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros(n, bool)
    keep[1:] = st[1:, cv2.CC_STAT_AREA] > 300
    return keep[lb]


def scarlett():
    """Moving parts = approved pixels under the registered Codex part's mask. What shows
    when they move = the Codex layers of everything else (they paint the hidden body),
    used only inside the moving parts' footprint. At rest the stack is the approved image."""
    who = "scarlett"
    out = OUT / who
    out.mkdir(parents=True, exist_ok=True)
    orig = load(CELS / "batch1/M1-scarlett-main.png")
    A = lambda n: load(CELS / f"batch2_aligned/{who}/{n}.png")
    under_order = ["leg_l", "leg_r", "pelvis", "torso", "neck", "head"]
    moving = ["hair_back", "pelvis", "arm_r", "hair_side", "hair_front", "arm_l", "flower", "hipchain"]
    # hair strands and fingertips run past Codex' part outlines: grow those cuts so nothing is left behind
    grow = {"hair_back": 7, "hair_side": 4, "hair_front": 5, "arm_r": 8, "arm_l": 4}
    masks = {n: part_mask(A(n), grow.get(n, 2)) for n in moving}
    hp = hair_pixels(orig, A, ["hair_back", "hair_side", "hair_front"],
                     ["torso", "head", "neck", "arm_l", "arm_r", "pelvis"])
    # the braid keeps Codex' outline (its gold rings are not hair-coloured); the rest of the hair
    # pixels go to the front locks where Codex drew them, otherwise to the back hair
    dil = lambda m, k: cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)).astype(bool)
    braid = dil(A("hair_side")[..., 3] > 128, 5)
    front = hp & dil(A("hair_front")[..., 3] > 128, 7) & ~braid
    back = hp & ~braid & ~front
    soft = lambda m: cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)
    # the back hair also claims the braid's footprint: the braid is drawn first (in front) and keeps
    # those pixels, and the back hair fills them from Codex' drawing, so the braid can swing off it
    back_full = back | (braid & (A("hair_back")[..., 3] > 128))
    masks["hair_side"], masks["hair_front"], masks["hair_back"] = soft(braid), soft(front), soft(back_full)
    masks["pelvis"] = part_mask(A("pelvis"), grow=0)
    # the hips stop at the stocking tops: the lace bands stay with the legs (in the base)
    lace_top = 758  # just above the highest point of the lace bands
    ramp = np.clip((lace_top - np.arange(orig.shape[0])) / 12.0, 0, 1)
    masks["pelvis"] *= ramp[:, None]
    # the flower carries its glow halo, so no glow is left floating behind when it moves
    masks["flower"] = part_mask(A("flower"), grow=22)
    # a pixel belongs to the front-most part only
    taken = np.zeros(orig.shape[:2], np.float32)
    for n in reversed(moving):
        own = masks[n] * (1 - taken)
        # where a part in front covers this one, use Codex' own full drawing of this part,
        # so the front part can move without opening a hole (braid over the back hair, etc.)
        a_n = A(n)
        hidden = np.clip(masks[n] - own, 0, 1) * (a_n[..., 3] / 255.0)
        lay = masked(orig, own)
        lay[..., :3] = lerp(orig[..., :3], a_n[..., :3], (hidden > own).astype(np.float32))
        lay[..., 3] = np.clip(orig[..., 3] * own + a_n[..., 3] * hidden, 0, 255)
        save(lay, out / f"{n}.png")
        taken = np.maximum(taken, own)
    under = np.zeros_like(orig)
    for n in under_order:
        a = A(n)
        al = a[..., 3:4] / 255.0
        under[..., :3] = a[..., :3] * al + under[..., :3] * (1 - al)
        under[..., 3:4] = 255 * (al + under[..., 3:4] / 255 * (1 - al))
    region = np.clip(taken * 4.0, 0, 1)  # take the soft edge over quickly: no static hair outline left behind
    # under the hips keep the approved pixels: the Codex legs stop at the stocking tops, so
    # their under-layer would open a see-through band when the hips jiggle; the jiggle is
    # small, so the same skin underneath reads as continuous
    hips_only = masks["pelvis"] * (1 - np.maximum.reduce([masks[n] for n in moving if n != "pelvis"]))
    region = region * (1 - cv2.GaussianBlur(hips_only, (0, 0), 2))
    base = lerp(orig, under, region)
    # under the back hair and braid, Codex' back has another skin tone and shoulder line, which showed
    # as a seam and a pale wedge when the hair moved: continue her own back skin there instead
    hz = np.zeros(orig.shape[:2], np.float32)
    for n in ("hair_back", "hair_side"):
        hz = np.maximum(hz, masks[n])
    hz[:200] = 0
    zone = (hz > 0.05) & (under[..., 3] > 128)
    allhair = (masks["hair_back"] > 0.05) | (masks["hair_side"] > 0.05) | (masks["hair_front"] > 0.05)
    # draw only from skin: every hair pixel is part of the hole, plus pixels outside the figure
    zone8 = cv2.dilate((zone | allhair | (orig[..., 3] < 250)).astype(np.uint8), np.ones((7, 7), np.uint8))
    src = np.clip(flat(orig), 0, 255).astype(np.uint8)
    skin = cv2.inpaint(src, zone8, 25, cv2.INPAINT_TELEA).astype(np.float32)
    # a few px past the hair edge too: fine strands just outside the cut would otherwise stay on the
    # back and trace the hair outline when it moves (the hair layer's soft edge covers them at rest)
    zf = cv2.GaussianBlur(cv2.dilate(zone.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 1.5)
    zf *= (under[..., 3] > 128) | (orig[..., 3] > 128)
    base[..., :3] = lerp(base[..., :3], skin, zf)
    save(base, out / "body.png")
    face = (380, 40, 660, 300)
    save(face_patch(orig, load(CELS / "batch2_redo/R2-scarlett-eyes_closed.png"), face), out / "eyes_closed.png")
    save(face_patch(orig, load(CELS / "batch2_redo/R2-scarlett-smile.png"), face), out / "mouth_smile.png")
    order = ["body", "hair_back", "pelvis", "arm_r", "hair_side", "hair_front", "arm_l", "flower", "hipchain",
             "eyes_closed", "mouth_smile"]
    return who, orig, order


def delilah():
    who = "delilah"
    out = OUT / who
    out.mkdir(parents=True, exist_ok=True)
    orig = load(CELS / "batch1/M1-delilah-main.png")
    edits = {k: load(CELS / f"batch2_redo/R2-delilah-{k}.png") for k in ("no_front_hair", "no_hat", "no_arms", "no_arm_l")}
    # grown generously with a short feather: a soft edge leaves a faint copy of the part
    # in the base, which shows as a ghost outline once the part moves (2026-12-20 check)
    masks = {k: change_mask(orig, e, grow=10, feather=1.5) for k, e in edits.items()}
    # the hanging hand is next to the potion vials and the edit dropped some of them:
    # the vials hang on the hip, so they stay in the base, never on the arm
    vials = load(CELS / "batch2_aligned/delilah/vials.png")[..., 3] / 255.0
    vials = cv2.dilate((vials > 0.3).astype(np.uint8), np.ones((7, 7), np.uint8)).astype(np.float32)
    masks["no_arms"] = masks["no_arms"] * (1 - vials)
    # the edits also re-shade nearby things a little (pillar edge, hair strands); keep each
    # removed part to the neighbourhood of its registered Codex layer so it does not drag
    # bits of the pillar or hair along when it moves
    for k, parts in (("no_arms", ["arm_r"]), ("no_hat", ["hat"]), ("no_front_hair", ["hair_front"]),
                     ("no_arm_l", ["arm_l", "tube", "smoke"])):
        near = np.zeros(orig.shape[:2], bool)
        for part in parts:
            near |= load(CELS / f"batch2_aligned/delilah/{part}.png")[..., 3] > 24
        near = cv2.dilate(near.astype(np.uint8), np.ones((41, 41), np.uint8)).astype(np.float32)
        masks[k] = masks[k] * cv2.GaussianBlur(near, (0, 0), 2)

    # parts = the approved pixels inside each edit's changed region
    save(masked(orig, masks["no_arms"]), out / "arm_r.png")
    # raised arm (screen left) with the test tube; the smoke is its own layer so it can drift.
    # hat and front hair lie over it, so they keep those pixels
    over = np.maximum(masks["no_hat"], masks["no_front_hair"])
    raised = masks["no_arm_l"] * (1 - over)
    sm = load(CELS / "batch2_aligned/delilah/smoke.png")[..., 3] > 24
    body_arm = load(CELS / "batch2_aligned/delilah/arm_l.png")[..., 3] > 24
    body_arm |= load(CELS / "batch2_aligned/delilah/tube.png")[..., 3] > 24
    sm = sm & ~cv2.dilate(body_arm.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    sm = cv2.GaussianBlur(cv2.dilate(sm.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(np.float32), (0, 0), 3)
    save(masked(orig, raised * (1 - sm)), out / "arm_l.png")
    save(masked(orig, raised * sm), out / "smoke.png")
    save(masked(orig, masks["no_hat"]), out / "hat.png")
    save(masked(orig, masks["no_front_hair"]), out / "hair_front.png")

    # base = approved image with what lay behind each removed part painted in
    base = orig.copy()
    # order matters where two edits overlap: each edit still holds the other parts. Arms first,
    # then front hair (no hair strands left on the shoulder), hat last (only bangs show under it,
    # and the bangs barely move)
    for k in ("no_arm_l", "no_arms", "no_front_hair", "no_hat"):
        base = lerp(base, edits[k], masks[k])

    # strands of the front hair that the arm edit still carries, just outside the hair edit's
    # region, would sit on the shoulder as a stray line: paint them over from the surrounding skin
    hf = load(CELS / "batch2_aligned/delilah/hair_front.png")[..., 3] > 24
    hf = cv2.dilate(hf.astype(np.uint8), np.ones((11, 11), np.uint8)).astype(bool)
    lum = flat(base).mean(-1)
    med = cv2.medianBlur(np.clip(lum, 0, 255).astype(np.uint8), 21).astype(np.float32)
    solid = cv2.erode((base[..., 3] > 250).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    shoulder = np.zeros_like(solid)
    shoulder[230:330, 360:480] = True  # top of the raised arm's shoulder, bare skin under the hair
    stray = ((masks["no_arm_l"] > 0.3) & hf & (masks["no_front_hair"] < 0.5)) | (
        shoulder & solid & (med - lum > 18) & (masks["no_front_hair"] < 0.5))
    stray = cv2.dilate(stray.astype(np.uint8), np.ones((3, 3), np.uint8))
    rgb = np.clip(base[..., :3], 0, 255).astype(np.uint8)
    base[..., :3] = cv2.inpaint(rgb, stray, 7, cv2.INPAINT_TELEA).astype(np.float32)

    # bust: approved pixels under the registered bust layer (it carries a 40 px overlap margin)
    b = load(CELS / "batch2_aligned/delilah/bust.png")[..., 3] / 255.0
    bm = cv2.GaussianBlur((b > 0.5).astype(np.float32), (0, 0), 2)
    save(masked(orig, bm), out / "bust.png")
    # under the bust: inpaint the inner part of the bust so a moving bust never shows a second outline
    inner = cv2.erode((b > 0.5).astype(np.uint8), np.ones((9, 9), np.uint8))
    rgb = np.clip(base[..., :3], 0, 255).astype(np.uint8)
    rgb = cv2.inpaint(rgb, inner, 9, cv2.INPAINT_TELEA)
    base[..., :3] = lerp(base[..., :3], rgb.astype(np.float32), inner.astype(np.float32))
    # the pillar never moves: its own layer behind her, so body motion cannot drag its edge.
    # Codex' pillar layer registers almost exactly; where the shoulder overlaps the capital the
    # colours differ, and those pixels stay with the body
    pl = load(CELS / "batch2_aligned/delilah/pillar.png")
    pa = (pl[..., 3] > 128).astype(np.uint8)
    pa[:, :630] = 0
    differs = (np.abs(flat(orig) - flat(pl)).sum(-1) > 80).astype(np.uint8)
    differs[370:] = 0
    differs[:, 705:] = 0
    shoulder = cv2.morphologyEx(differs & pa, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    shoulder = cv2.dilate(shoulder, np.ones((5, 5), np.uint8))
    pm = cv2.GaussianBlur((pa & (1 - shoulder)).astype(np.float32), (0, 0), 0.8)
    save(masked(base, pm), out / "pillar.png")
    body = base.copy()
    body[..., 3] *= 1 - pm
    save(body, out / "body.png")

    face = (420, 90, 600, 260)
    save(face_patch(orig, load(CELS / "batch2_redo/R2-delilah-eyes_closed.png"), face), out / "eyes_closed.png")
    smile = load(CELS / "batch2_aligned/delilah/mouth_smile.png")  # the one patch Codex placed right
    save(smile, out / "mouth_smile.png")

    order = ["pillar", "body", "bust", "arm_r", "arm_l", "smoke", "hair_front", "hat", "eyes_closed", "mouth_smile"]
    return who, orig, order


def check(who, orig, order):
    out = OUT / who
    (out / "layers.json").write_text(json.dumps({"order": order}, indent=1), encoding="utf-8")
    stack = np.zeros_like(orig)
    for n in order:
        if n in ("eyes_closed", "mouth_smile"):
            continue
        a = load(out / f"{n}.png")
        al = a[..., 3:4] / 255.0
        stack[..., :3] = a[..., :3] * al + stack[..., :3] * (1 - al)
        stack[..., 3:4] = 255 * (al + stack[..., 3:4] / 255 * (1 - al))
    d = np.abs(flat(stack) - flat(orig)).sum(-1)
    print(who, "restack vs approved: mean abs diff %.2f, pixels >60: %.2f%%" % (d.mean(), (d > 60).mean() * 100))
    save(stack, out / "_restack.png")


if __name__ == "__main__":
    for fn in (scarlett, delilah):
        check(*fn())
