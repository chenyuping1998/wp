"""Assemble clean, registered Delilah cels for the runtime rig."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[4]
CELS = next((ROOT / "proposals").glob("ScarletDraw*/cels"))
OLD = CELS / "layers/delilah"
CLEAN = CELS / "batch2_aligned/delilah"
OUT = CELS / "layers/delilah_polished"

def load(folder, name):
    return Image.open(folder / f"{name}.png").convert("RGBA")

def array(image):
    return np.array(image, dtype=np.float32) / 255

def image(pixels):
    return Image.fromarray(np.clip(np.rint(pixels * 255), 0, 255).astype(np.uint8))

def matte(layer, weight):
    pixels = array(layer)
    pixels[:, :, 3] *= weight
    return image(pixels)

def ramp(v, low, high):
    t = np.clip((v - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)

def premul_blend(a, b, mix):
    mix = np.broadcast_to(mix, (a.height, a.width))[..., None]
    ap, bp = array(a), array(b)
    ap[..., :3] *= ap[..., 3:]
    bp[..., :3] *= bp[..., 3:]
    out = ap * (1 - mix) + bp * mix
    out[..., :3] = np.divide(out[..., :3], out[..., 3:], out=np.zeros_like(out[..., :3]), where=out[..., 3:] > 0)
    return image(out)

OUT.mkdir(parents=True, exist_ok=True)

approved = load(OLD, "body")
y, x = np.indices((approved.height, approved.width), dtype=np.float32)
# Draw the boundary along the approved shoulder and corset silhouette,
# eliminating pillar fragments that were baked into the old body layer.
left = np.interp(y, [0, 254, 282, 318, 356, 389, 433, 481, 523, 552, 590, 700],
                [273, 393, 373, 360, 362, 374, 389, 403, 419, 428, 356, 268])
right = np.interp(y, [0, 214, 274, 292, 312, 342, 374, 401, 437, 481, 522, 555, 591, 635, 690],
                 [636, 609, 634, 673, 693, 699, 690, 679, 680, 653, 621, 585, 585, 611, 651])
upper = (ramp(x, left - 2, left + 1) * (1 - ramp(x, right - 1, right + 2)))
upper = 1 - (1 - upper) * (1 - ramp(y, 615, 690))
# The old pillar shaft left a faint outline below the forearm. The rightmost
# body pixels in this band belong to the hip vials; the arm is a separate cel.
shaft = (y >= 610) & (y <= 982)
upper *= np.where(shaft, 1 - ramp(x, 647, 651), 1)
body = matte(approved, upper)
# Underpainting follows the long side locks; collar, corset rim and lower body
# keep their approved surfaces. The complete rear hair sits behind the body.
clean_torso = load(CLEAN, "torso")
front = array(load(CLEAN, "hair_front"))[..., 3]
infra = ramp(y, 275, 325) * (1 - ramp(y, 493, 540))
infra *= front * array(clean_torso)[..., 3] * ramp(x, left + 4, left + 13) * (1 - ramp(x, right - 13, right - 4))
body = premul_blend(body, clean_torso, infra)

# Restore the clean shorts and thigh beneath the belt accessories before adding their moving cel.
# A small overlap removes the old glass rims and the shadow left around their bake.
belt_vials = load(CLEAN, "vials")
clean_hips = Image.new("RGBA", approved.size)
for part in ("leg_l", "leg_r", "pelvis"):
    clean_hips.alpha_composite(load(CLEAN, part))
vial_cover = belt_vials.getchannel("A").filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(1.2))
body = premul_blend(body, clean_hips, np.asarray(vial_cover, dtype=np.float32) / 255)
body.save(OUT / "body.png")
belt_vials.save(OUT / "belt_vials.png")
matte(load(OLD, "bust"), 1 - ramp(x, right + 2, right + 7)).save(OUT / "bust.png")

# The full sleeve and fingertips come from the clean source, backed by the
# body at the top. Keep the original resolved fingers wrapping the vial.
raised = matte(load(CLEAN, "arm_l"), 1 - ramp(x, 325, 349) * (1 - ramp(y, 355, 388)))
grip = matte(load(OLD, "arm_l"), (1 - ramp(x, 245, 264)) * ramp(y, 230, 234))
raised.alpha_composite(grip)
raised.save(OUT / "arm_l.png")
lowered = matte(load(CLEAN, "arm_r"), ramp(y, 358, 414))
lowered.save(OUT / "arm_r.png")

# The fluid is a second, pigment-only layer, registered to the wrist mesh.
# Select the chroma inside the tube, leaving the glass, fingers and sleeve on arm_l.
fluid = array(grip)
r, g, b = fluid[..., 0].copy(), fluid[..., 1].copy(), fluid[..., 2].copy()
roi = (x >= 197) & (x < 251) & (y >= 251) & (y < 350)
fluid[..., 3] *= roi * ramp(g - r, .015, .18) * ramp(g - b, .055, .20)
fluid[..., 0] = np.maximum(r * .63, g * .19)
fluid[..., 1] = np.maximum(g * .78, r * .29)
fluid[..., 2] = np.maximum(b, g * .97)
image(fluid).save(OUT / "vial_liquid.png")

load(CLEAN, "hair_front").save(OUT / "hair_front.png")
matte(load(CLEAN, "hair_back"), 1 - ramp(y, 667, 701)).save(OUT / "hair_back.png")
for name in ("hat", "eyes_closed", "mouth_smile"):
    load(OLD, name).save(OUT / f"{name}.png")

order = ["hair_back", "body", "belt_vials", "arm_r", "arm_l", "bust", "vial_liquid", "hair_front", "hat", "eyes_closed", "mouth_smile"]
(OUT / "layers.json").write_text(json.dumps({"order": order}, indent=2) + "\n", encoding="utf-8")
rest = Image.new("RGBA", approved.size)
for name in order:
    if name not in ("vial_liquid", "eyes_closed", "mouth_smile"):
        rest.alpha_composite(load(OUT, name))
rest.save(OUT / "_restack.png")
