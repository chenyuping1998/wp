"""Finished pictures (PNG, one per slot, same folders and names as the slots) into the game, as WebP.

  python3 design/slots/install_art.py <folder of the finished PNGs> <slot or group> [...]     e.g.  scenes hud/panel bar rules
  ... --dry    says what it would write, writes nothing

Small ones lossless, the rest at 94 with the colour kept sharp at an edge (red on pink frays otherwise). A picture of another size than its slot is refused.
Afterwards every file is read back and held against its PNG: an edge that came out brighter, or a hole, is reported. Pictures nobody asked for by name are left alone.
"""
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from slots import SLOTS  # noqa: E402

ROOT = HERE.parents[1] / "static/assets/sprites/lake"
#: a slot whose picture has another name among the finished ones
ELSEWHERE = {"hud/logo_hold": "extra/logo_hold", "hud/logo_big": "extra/logo_big"}
SMALL = 60000


def packed(im):
    def way(**how):
        out = io.BytesIO()
        im.save(out, "WEBP", method=6, exact=True, **how)
        return out.getvalue()
    if im.width * im.height < SMALL:
        return way(lossless=True)
    data = way(quality=94, use_sharp_yuv=True)
    # hardly anything on it but the grain of the paint: that is what 94 throws away
    return data if len(data) > 8000 else way(quality=98, use_sharp_yuv=True)


def differs(im, data):
    """the worst of it, on what can be seen: colour (each px by how opaque it is), alpha"""
    a, b = (np.asarray(x.convert("RGBA")).astype(float) for x in (im, Image.open(io.BytesIO(data))))
    colour = np.abs(a[..., :3] - b[..., :3]).mean(-1) * np.minimum(a[..., 3], b[..., 3]) / 255
    return np.percentile(colour, 99.9), np.abs(a[..., 3] - b[..., 3]).max()


def main():
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    dry = "--dry" in sys.argv
    source, wanted = Path(args[0]), args[1:]
    total = bad = 0
    for slot in SLOTS:
        name = slot.path[:-5]
        if not any(name == one or name.startswith(one + "/") for one in wanted):
            continue
        png = source / f"{ELSEWHERE.get(name, name)}.png"
        if not png.exists():
            print("  MISSING", name)
            bad += 1
            continue
        im = Image.open(png)
        if im.size != (slot.w, slot.h):
            print("  SIZE", name, im.size, "the slot is", (slot.w, slot.h))
            bad += 1
            continue
        im = im.convert("RGB" if slot.opaque else "RGBA")
        data = packed(im)
        colour, alpha = differs(im, data)
        if colour > 14 or alpha > 2:
            print(f"  LOOK {name}: colour {colour:.1f}, alpha {alpha:.0f}")
        out = ROOT / slot.path
        if not dry:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
        total += len(data)
        print(f"  {name:28} {len(data) / 1024:6.1f} KB")
    print(f"{total / 1024:.0f} KB{', nothing written' if dry else ''}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
