#!/usr/bin/env python3
"""The table a big win's sheet lies on, once more in the colour it has from MEGA WIN on: win/room.webp -> win/room_mega.webp. The colour is SHEET.table of src/game/palette.ts,
the grain of the paint is the picture's own. win_sheet.py (in check:design) holds the two together.

  python3 -B design/slots/win_table.py      (needs numpy)
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_slots import ROOT  # noqa: E402
from slots import SLOTS  # noqa: E402


def colour():
    palette = (HERE.parents[1] / "src/game/palette.ts").read_text()
    value = int(re.search(r"export const SHEET = \{[^}]*\btable: 0x([0-9a-f]{6})", palette)[1], 16)
    return np.array([value >> 16, value >> 8 & 255, value & 255], float)


def main():
    slot = next(slot for slot in SLOTS if slot.path == "win/room_mega.webp")
    room = np.asarray(Image.open(ROOT / "win/room.webp").convert("RGB").resize((slot.w, slot.h), Image.LANCZOS)).astype(float)
    # how many levels lighter or darker the paint is here than all over, laid on the other colour: as a share there would be nothing left of it on a darker one. Lossless,
    # or the packing takes it away
    grain = room - room.reshape(-1, 3).mean(0)
    made = Image.fromarray(np.clip(np.rint(grain + colour()), 0, 255).astype("uint8"))
    made.save(ROOT / slot.path, "WEBP", lossless=True, method=6)
    print(f"{slot.path}: {made.width}x{made.height}, {(ROOT / slot.path).stat().st_size / 1024:.1f} KB, #{''.join(f'{int(v):02x}' for v in colour())}")


if __name__ == "__main__":
    main()
