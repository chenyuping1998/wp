"""Align the focused expression to the existing head mesh and keep the outer art intact."""

from copy import deepcopy
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

CAST = Path(__file__).resolve().parents[2] / "static/assets/castSpine43"
# Focus-to-rest alignment, followed by the eyes-and-brows ellipse in the rest tile.
EYES = {
    "alchemist": ((-1, 4), (83, 120, 56, 23)),
    "homunculus": ((7, 12), (70, 114, 48, 23)),
}


def install(who, offset, eyes):
    folder = CAST / who
    manifest = folder / "cast_atlas.json"
    atlas_path = folder / "cast_atlas.png"
    rig_path = folder / "cast-motion-v9.json"
    meta = json.loads(manifest.read_text(encoding="utf-8"))
    rig = json.loads(rig_path.read_text(encoding="utf-8"))
    frame = meta["frames"]
    prefix = rig["wildAlchemy"]["prefix"]

    if not meta["meta"].get("focusEyesOnIdleHead"):
        pixels = np.array(Image.open(atlas_path).convert("RGBA"))

        def region(name):
            box = frame[prefix + name]["frame"]
            x, y, w, h = (box[k] for k in ("x", "y", "w", "h"))
            return pixels[y:y + h, x:x + w]

        idle = region("head_idle")
        focus = region("head_focus")
        rows, cols = idle.shape[:2]
        transform = np.float32([[1, 0, offset[0]], [0, 1, offset[1]]])
        aligned = cv2.warpAffine(focus, transform, (cols, rows), flags=cv2.INTER_LINEAR)
        mask = np.zeros((rows, cols), np.float32)
        x, y, w, h = eyes
        cv2.ellipse(mask, (x, y), (w, h), 0, 0, 360, 1.0, -1)
        mask = cv2.GaussianBlur(mask, (0, 0), 4)
        # A closed silhouette never borrows RGB from either drawing's transparent edge.
        opaque = ((aligned[..., 3] >= 248) & (idle[..., 3] >= 248)).astype(np.uint8)
        interior = cv2.erode(opaque, np.ones((7, 7), np.uint8))
        mask *= cv2.GaussianBlur(interior.astype(np.float32), (0, 0), 1.3) * opaque
        focus[...] = idle
        focus[..., :3] = np.rint(idle[..., :3] + (aligned[..., :3].astype(np.float32) - idle[..., :3]) * mask[..., None]).astype(np.uint8)
        if np.array_equal(focus, idle):
            raise ValueError(f"{who}: the focused expression did not reach the eye area")
        region("rim_head_focus")[...] = region("rim_head_idle")
        Image.fromarray(pixels).save(atlas_path, optimize=True)
        meta["meta"]["focusEyesOnIdleHead"] = True
        manifest.write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    skin = rig["skins"][0]["attachments"]
    for slot in ("head", "rim_head"):
        idle = skin[slot][slot + "_idle"]
        skin[slot][slot + "_focus"] = {**deepcopy(idle), "path": slot + "_focus"}

    # Keep the casting expression across the throw and its hold. The lids get
    # their own beat after the face has softened, so two fades do not overlap.
    restore = {
        "trans_back": [(0, "focus"), (.22, "idle"), (.7, "blink"), (.79, "idle"), (1.53, "idle")],
        "convert_yes": [(0, "idle"), (.19, "focus"), (.64, "idle"), (.87, "blink"), (.96, "idle"), (1.5, "idle")],
        "convert_no": [(0, "idle"), (.41, "focus"), (1.12, "idle"), (1.3, "blink"), (1.39, "idle"), (1.6, "idle")],
        "cheer": [(0, "idle"), (.4, "focus"), (1.15, "idle"), (1.44, "blink"), (1.53, "idle"), (2.2, "idle")],
    }
    for clip, data in rig["animations"].items():
        keys = restore.get(clip)
        if clip.startswith("trans_in"):
            keys = [(0, "idle"), (.17, "focus"), (.5, "focus")]
        elif clip.startswith("trans_out"):
            keys = [(0, "focus"), (1, "focus")]
        if keys:
            for slot in ("head", "rim_head"):
                data["slots"][slot]["attachment"] = [
                    {"time": t, "name": f"{slot}_{name}"} for t, name in keys
                ]
    rig_path.write_text(json.dumps(rig, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    for who, (offset, eyes) in EYES.items():
        install(who, offset, eyes)
