#!/usr/bin/env python3
"""Ship-weight pass (2026-12-17, house-rules G6a / preflight B11). Same tool as TunnelTeller and HairpinHeat
design/slim_assets.py: Tunnel Teller front v35 (79 MB, everything preloaded) was the first of our games tagged
"Performance issues", and from 12-16 a package over 60 MB is a preflight FAIL. Fishnet Fatale front v11 staged at
72 MB, 33 MB of it PNG; this pass takes it to about 55 MB.

    /Applications/anaconda3/bin/python3 design/slim_assets.py           # convert + patch references
    /Applications/anaconda3/bin/python3 design/slim_assets.py --check   # exit 1 if a PNG is back (build chain)

Images (static/assets/sprites/dragonArt/**/*.png and static/assets/sprites/fishnetUi/**/*.png): every one becomes a
webp next to it, and the PNG moves to design/_png_sources/<same path under static/>.
  * lossy (quality 90, method 6, alpha kept lossless) when the image is 300 KB or more: the big-win banners and
    sunwheel, the burst sheet, the portal and Free Spins intro/outro plates, the logo, the board frames, the bar
    console, board panel, popup and readout plates;
  * lossless (method 6) below that: icons, bloom, background props, chips and small plates keep every pixel.
Untouched: dragonSymbols/ (approved symbol drawings, lossless; symbol-idle review input), dragonCast/ (the cast
atlases: character-review input, house-rules B18b / A16, and ship.sh checks their sha256), spines/ (pages named
inside .atlas files), castDrawn/ and the symbol frames (already webp), the jpg plates.

References are patched in src/**/*.ts|svelte: `new URL('../../assets/sprites/<dir>/<name>.png', ...)`, the HTML
modals' art('<dir>/<name>.png') helper, and the comments that name these files.
Builders: one that WRITES a PNG into these folders (design/fishnet/build_fishnet_art.py, build_bar_kit.py, ...)
is caught by --check in the build chain: run this script again after it (the rebuilt PNG replaces the webp and
the copy in design/_png_sources). design/fishnet/write_bar_kit_ts.py now
writes .webp references; design/check_background.mjs and design/build_store_art.py read the props' PNGs from
design/_png_sources.
"""
from __future__ import annotations

import io
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

APP = Path(__file__).resolve().parents[1]
STATIC = APP / 'static'
DIRS = [STATIC / 'assets/sprites/dragonArt', STATIC / 'assets/sprites/fishnetUi']
PNG_SRC = APP / 'design/_png_sources'
LOSSY_FROM = 300_000
REF = re.compile(r"((?:assets/sprites/)?(?:dragonArt|fishnetUi)/[\w./-]+)\.png")
URL_REF = re.compile(r"new URL\('\.\./\.\./(assets/sprites/(?:dragonArt|fishnetUi)/[\w./-]+)'")
ART_REF_ANY = re.compile(r"'((?:dragonArt|fishnetUi)/[\w./-]+\.(?:png|webp|jpg))'")


def src_files():
    return [p for p in (APP / 'src').rglob('*') if p.is_file() and p.suffix in {'.ts', '.svelte'} and 'vendor' not in p.parts]


def check() -> int:
    pngs = sorted(p for d in DIRS for p in d.rglob('*.png'))
    missing = []
    for f in src_files():
        text = f.read_text(errors='ignore')
        paths = [m.group(1) for m in URL_REF.finditer(text)]
        paths += ['assets/sprites/' + m.group(1) for m in ART_REF_ANY.finditer(text)]
        for rel in paths:
            if not (STATIC / rel).exists():
                missing.append(f'{f.relative_to(APP)}: {rel}')
    if pngs:
        print('slim_assets: PNGs are back in static/assets/sprites/{dragonArt,fishnetUi} (run design/slim_assets.py):\n  ' +
              '\n  '.join(str(p.relative_to(STATIC)) for p in pngs))
    if missing:
        print('slim_assets: references to files that do not exist:\n  ' + '\n  '.join(missing))
    if pngs or missing:
        return 1
    print('slim_assets: ok (no PNG in dragonArt/ or fishnetUi/, every new URL / art() path resolves)')
    return 0


def convert() -> int:
    pngs = sorted(p for d in DIRS for p in d.rglob('*.png'))
    before = after = 0
    log = []
    for png in pngs:
        im = Image.open(png)
        im.load()
        size = png.stat().st_size
        webp = png.with_suffix('.webp')  # a PNG here is a fresh build: its webp (if any) is the stale one, replace it
        buf = io.BytesIO()
        lossy = size >= LOSSY_FROM
        if lossy:
            im.convert('RGBA' if 'A' in im.getbands() or im.mode == 'P' else 'RGB').save(buf, 'WEBP', quality=90, method=6)
        else:
            im.save(buf, 'WEBP', lossless=True, quality=100, method=6)
        webp.write_bytes(buf.getvalue())
        dest = PNG_SRC / png.relative_to(STATIC)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            dest.unlink()  # a rebuilt PNG replaces the one kept from the last pass
        shutil.move(str(png), dest)
        before += size
        after += webp.stat().st_size
        log.append(f'{"lossy " if lossy else "exact "} {size / 1e3:7.0f} KB -> {webp.stat().st_size / 1e3:6.0f} KB  {png.relative_to(STATIC)}')
    patched = []
    for f in src_files():
        text = f.read_text()
        new = REF.sub(r"\1.webp", text)
        if new != text:
            f.write_text(new)
            patched.append(str(f.relative_to(APP)))
    edits = {
        APP / 'design/fishnet/write_bar_kit_ts.py': [("fishnetUi/bar_kit/{name}.png'", "fishnetUi/bar_kit/{name}.webp'")],
        APP / 'design/check_background.mjs': [("../static/assets/sprites/dragonArt/bg/", "./_png_sources/assets/sprites/dragonArt/bg/")],
        APP / 'design/build_store_art.py': [("PROPS = APP / 'static/assets/sprites/dragonArt/bg'",
                                            "PROPS = APP / 'design/_png_sources/assets/sprites/dragonArt/bg'  # slim_assets.py moved the PNGs here")],
    }
    for path, pairs in edits.items():
        t = path.read_text()
        t2 = t
        for old, new in pairs:
            t2 = t2.replace(old, new)
        if t2 != t:
            path.write_text(t2)
            patched.append(str(path.relative_to(APP)))
    print('\n'.join(log))
    print(f'{len(pngs)} PNGs: {before / 1e6:.1f} MB -> {after / 1e6:.1f} MB webp; patched {len(patched)} files: {", ".join(patched)}')
    return check()


if __name__ == '__main__':
    sys.exit(check() if '--check' in sys.argv else convert())
