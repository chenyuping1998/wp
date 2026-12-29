#!/usr/bin/env python3
"""What the page counts with on finished pictures is where the pictures have it. Pictures that are still greybox are passed over.

  the sheet of a big win   the green field over the fold and the green band at the foot (src/game/artMetrics.ts SHEET_ART): the cabinet is printed in the one, the
                           amount keeps clear of the other. The band is in the picture and is there once; beyond the sheet (win/more) there is none
  the table under it       from MEGA WIN on it has another colour (win_table.py): that one, with the grain of the first on it, and far from the first and from the paper of EPIC WIN
  the night's red door     as wide as the neighbour is told (src/game/sceneArt.ts NIGHT_DOOR), and none on the upright room

  python3 -B design/slots/win_sheet.py [--prove]     part of check:design and check:prove
"""
import json
import re
import subprocess
import sys
from math import dist
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
sys.path.insert(0, str(HERE))
from build_slots import HASHES, ROOT, sha  # noqa: E402

#: shares of a half's height, px of a picture
NEAR, NEAR_PX = 0.006, 5
#: two grounds that are told apart at once, steps of CIE Lab from each other (leaf green to the deep mint is 30, and those two are taken for one another); and what is the same, levels of 255
APART, SAME = 40, 2


def numbers(changed=None):
    """as the game has them: plain node loads both files"""
    code = "const [a, b, c] = await Promise.all(['artMetrics', 'sceneArt', 'palette'].map((f) => import(`./src/game/${f}.ts`))); console.log(JSON.stringify({ sheet: a.SHEET_ART, door: b.NIGHT_DOOR, print: c.SHEET }))"
    return json.loads(subprocess.check_output(["node", "--input-type=module", "-e", code], cwd=APP, text=True)) | (changed or {})


def lab(colour):
    line = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (part / 255 for part in colour)]
    x, y, z = (sum(a * b for a, b in zip(row, line)) for row in ((0.4339, 0.3762, 0.1899), (0.2126, 0.7152, 0.0722), (0.0177, 0.1095, 0.8727)))
    x, y, z = (v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116 for v in (x, y, z))
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def pictures():
    known = json.loads(HASHES.read_text())
    names = ("win/room", "win/room_mega", "win/upper", "win/lower", "win/more", "scenes/hold_wide", "scenes/hold_tall")
    return {name: Image.open(ROOT / f"{name}.webp").convert("RGBA") for name in names if known.get(f"{name}.webp") != sha(ROOT / f"{name}.webp")}


def over(one, other, by):
    """where a channel is that much more than another one: a mask"""
    return ImageChops.subtract(one, other).point(lambda v: 255 * (v > by))


def printed(picture):
    """what is printed in leaf green on the paper"""
    _, g, b, a = picture.split()
    return ImageChops.multiply(over(g, b, 40), a.point(lambda v: 255 * (v > 200)))


def shares(mask, along):
    """of every row (or column) of a mask, how much of it is on"""
    w, h = mask.size
    return [v / 255 for v in mask.resize((1, h) if along == "rows" else (w, 1), Image.BOX).getdata()]


def runs(line, share=0.5):
    """[first, last] of every stretch that is on over more than that share"""
    out = []
    for n, value in enumerate(line):
        if value > share and (n == 0 or line[n - 1] <= share):
            out.append([n, n])
        elif value > share:
            out[-1][1] = n
    return out


def door_at(picture):
    """columns from the left edge that are not the room's wall, in the middle of the page's height: the door with its frame. The wall is what is a little further in"""
    w, h = picture.size
    part = picture.convert("RGB").crop((0, int(h * 0.45), w // 5, int(h * 0.7)))
    n = part.width
    wall = part.crop((n * 3 // 5, 0, n, part.height)).resize((1, part.height), Image.BOX).resize(part.size)
    off = ImageChops.difference(part, wall).split()
    far = ImageChops.lighter(ImageChops.lighter(*off[:2]), off[2]).point(lambda v: 255 * (v > 22))
    first = runs(shares(far, "columns"), 0.6)
    # a line in its shadow does not end it
    end = 0
    for left, right in first:
        if left - end > 4:
            break
        end = right + 1
    return end


def check(seen, count):
    bad, said = [], []
    sheet, door = count["sheet"], count["door"]
    if "win/room" in seen and "win/room_mega" in seen:
        first, other = (ImageStat.Stat(seen[name].convert("RGB")) for name in ("win/room", "win/room_mega"))
        told, beyond = ([count["print"][name] >> by & 255 for by in (16, 8, 0)] for name in ("table", "beyond"))
        if max(abs(is_ - to_be) for is_, to_be in zip(other.mean, told)) > SAME:
            bad.append(f"win/room_mega is {[round(v) for v in other.mean]}, the page counts with {told}: run win_table.py")
        away = {what: dist(lab(other.mean), lab(ground)) for what, ground in (("the table of BIG WIN", first.mean), ("the paper of EPIC WIN", beyond))}
        bad += [f"win/room_mega is only {steps:.0f} steps from {what}" for what, steps in away.items() if steps < APART]
        if max(other.stddev) < 0.5 * max(first.stddev):
            bad.append("win/room_mega: the grain of the paint has gone")
        said.append("MEGA's table " + ", ".join(f"{steps:.0f} steps from {what}" for what, steps in away.items()))
    if "win/upper" in seen:
        green = printed(seen["win/upper"])
        w, h = green.size
        rows, cols = runs(shares(green, "rows")), runs(shares(green.crop((0, h // 2 - 40, w, h // 2 + 40)), "columns"))
        if len(rows) != 1 or len(cols) != 1:
            bad.append(f"win/upper has {len(rows)} green fields, not one")
        else:
            (top, foot), (left, right) = rows[0], cols[0]
            for what, is_, told in (("begins at", top / h, sheet["field"]["top"]), ("ends at", (foot + 1) / h, sheet["field"]["foot"])):
                if abs(is_ - told) > NEAR:
                    bad.append(f"win/upper: the green field {what} {is_:.3f} of its height, the page counts with {told}")
            if max(left, w - 1 - right) / h > sheet["field"]["side"] + NEAR:
                bad.append(f"win/upper: the green field is {max(left, w - 1 - right)} px in from the side, the page counts with {sheet['field']['side'] * h:.0f}")
            said.append(f"field {top}..{foot} of {h}")
    if "win/lower" in seen:
        green = printed(seen["win/lower"])
        w, h = green.size
        bands = [band for band in runs(shares(green, "rows")) if band[1] - band[0] > 6]
        if len(bands) != 1:
            bad.append(f"win/lower has {len(bands)} green bands at its foot, not one")
        else:
            top, foot = bands[0]
            if abs(top / h - sheet["band"]) > NEAR:
                bad.append(f"win/lower: the band begins at {top / h:.3f} of its height, the page counts with {sheet['band']}")
            if max(shares(green, "rows")[:top - 8]) > 0.05:
                bad.append("win/lower: something is printed where the title and the amount go")
            said.append(f"band {top}..{foot} of {h}")
    if "win/more" in seen:
        # the field goes on over it, and nothing else does
        rows = shares(printed(seen["win/more"]), "rows")
        h = len(rows)
        under = runs(rows[h // 2:], 0.2)
        if any(foot - top > 6 for top, foot in under):
            bad.append(f"win/more: a band is printed on the paper beyond the sheet, {under[0][0] + h // 2} px down")
    for way in ("wide", "tall"):
        name = f"scenes/hold_{way}"
        if name not in seen:
            continue
        w = seen[name].width
        is_, told = door_at(seen[name]), door[way]
        if told is None and is_ > NEAR_PX:
            bad.append(f"{name}: a red door {is_} px wide at the left edge, and the page counts with none")
        if told is not None and not -NEAR_PX <= told * w - is_ <= NEAR_PX * 2:
            bad.append(f"{name}: the red door is {is_} px wide, the page counts with {told * w:.0f}")
        said.append(f"{name} door {is_} px of {w}")
    return bad, said


def cases(seen, count):
    """what must be noticed: [name, pictures, numbers, by]"""
    lower, upper, more = seen["win/lower"], seen["win/upper"], seen["win/more"]
    w, h = lower.size
    top = round(count["sheet"]["band"] * h) - 2
    band = lower.crop((0, top, w, top + 36))

    def with_(picture, *pieces):
        out = picture.copy()
        for piece, at in pieces:
            out.paste(piece, at)
        return out

    def room(size, *door):
        return with_(Image.new("RGBA", size, (90, 105, 100, 255)), *((Image.new("RGBA", (wide, size[1] // 2), (169, 82, 49, 255)), (0, size[1] * 3 // 10)) for wide in door))

    wide, tall = (1920, 1080), (1080, 1920)
    table = seen["win/room_mega"]
    flat = lambda colour: Image.new("RGBA", table.size, colour)  # noqa: E731
    return [
        ("MEGA's table still as green as BIG's", seen | {"win/room_mega": seen["win/room"].resize(table.size)}, count, "only 0 steps from the table of BIG"),
        ("... or only a little bluer", seen | {"win/room_mega": flat((74, 152, 132, 255))}, count | {"print": count["print"] | {"table": 0x4A9884}}, "steps from the table of BIG"),
        ("... with no grain on it", seen | {"win/room_mega": flat((63, 88, 102, 255))}, count, "the grain of the paint has gone"),
        ("the page counts with another colour than the picture has", seen, count | {"print": count["print"] | {"table": 0x344C58}}, "run win_table.py"),
        ("a sheet without its band", seen | {"win/lower": with_(lower, (lower.crop((0, top - 60, w, top - 24)), (0, top)))}, count, "0 green bands"),
        ("the band printed twice", seen | {"win/lower": with_(lower, (band, (0, top - 60)))}, count, "2 green bands"),
        ("the band 14 px higher", seen | {"win/lower": ImageChops.offset(lower, 0, -14)}, count, "the band begins at"),
        ("... and on the paper beyond the sheet", seen | {"win/more": with_(more, (band.resize((more.width, 36)), (0, h + top)))}, count, "beyond the sheet"),
        ("the green field 12 px higher", seen | {"win/upper": ImageChops.offset(upper, 0, -12)}, count, "the green field begins at"),
        ("the page counts with the middle of the band", seen, count | {"sheet": count["sheet"] | {"band": 0.91}}, "the band begins at"),
        ("the night's door where it is told: nothing to notice", seen | {"scenes/hold_wide": room(wide, 78), "scenes/hold_tall": room(tall)}, count, None),
        ("the night's door half as wide again", seen | {"scenes/hold_wide": room(wide, 110)}, count, "the red door is 110 px"),
        ("... and one on the upright room", seen | {"scenes/hold_tall": room(tall, 44)}, count, "counts with none"),
    ]


if __name__ == "__main__":
    seen, count = pictures(), numbers()
    if "--prove" in sys.argv:
        missed = 0
        for name, pics, told, by in cases(seen, count):
            bad = check(pics, told)[0]
            good = (not bad) if by is None else any(re.search(by, line) for line in bad)
            missed += not good
            print(f"{('noticed' if by else 'quiet  ') if good else 'MISSED '}  {name}: {bad[0] if bad else '-'}")
        sys.exit(1 if missed else 0)
    bad, said = check(seen, count)
    for line in bad:
        print("  FAIL", line)
    print(f"win_sheet: {len(seen)} finished pictures measured ({'; '.join(said)}){'' if bad else ': as the page counts with them. OK'}")
    sys.exit(1 if bad else 0)
