#!/usr/bin/env python3
"""Ship-weight pass (2026-12-16, house-rules G6a / preflight B11). Same tool as TunnelTeller design/slim_assets.py:
Tunnel Teller front v35 (79 MB, everything preloaded) was the first of our games tagged "Performance issues", and
from 12-16 a package over 60 MB is a preflight FAIL. Hairpin Heat front v19 was 62 MB, 31 MB of it PNG.
Stone 12-16: slim it the Tunnel way, then upload.

    /Applications/anaconda3/bin/python3 design/slim_assets.py           # convert + patch references
    /Applications/anaconda3/bin/python3 design/slim_assets.py --check   # exit 1 if a PNG is back (build chain)

Images (static/assets/sprites/hairpinHeat/**/*.png): every one becomes a webp next to it, and the PNG moves to
design/_png_sources/<same path under static/> (a builder that READS one of these files must read it from there;
a builder that WRITES a PNG here is caught by --check in the build chain: run this script again after it).
  * lossy (quality 90, method 6, alpha kept lossless) when the image is 300 KB or more: hud plates and panels,
    the card plates, the scene backdrops;
  * lossless (method 6) below that, and for people/ (the two drivers' portraits) whatever their size: symbols,
    icons, fx drawings and small plates keep every pixel.
Untouched: static/assets/cast43 and castLive (the rig and its live arms; character-review input, house-rules B18b / A16),
the duel's drawn losers castbig/ and the car/flag sheets (already webp), symbolFrames/ (already lossless webp).

References are patched in src/**/*.ts|svelte (`assets/sprites/hairpinHeat/<name>.png`, all `new URL(...)` literals
and their comments) and design/check_transition_cover.mjs reads the smoke sizes from design/_png_sources.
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
SPRITES = STATIC / 'assets/sprites/hairpinHeat'
PNG_SRC = APP / 'design/_png_sources'
# 12-21: lossless for every image. The sixth review (front v21, the first judged after the 12-17 lossy pass) brought
# 'Low quality assets' back x3 after a round without it; the 34 lossy files cost only 9.5 MB to keep exact
# (package 43 -> about 52.5 MB, under the 60 MB gate). Stone 12-21: 改回無損.
LOSSY_FROM = 10**12
EXACT_DIRS = {'people'}
REF = re.compile(r"(assets/sprites/hairpinHeat/[\w./-]+)\.png")


def src_files():
    return [p for p in (APP / 'src').rglob('*') if p.is_file() and p.suffix in {'.ts', '.svelte'} and 'vendor' not in p.parts]


def check() -> int:
    pngs = sorted(SPRITES.rglob('*.png'))
    missing = []
    for f in src_files():
        text = f.read_text(errors='ignore')
        for m in re.finditer(r"new URL\('\.\./\.\./(assets/sprites/hairpinHeat/[\w./-]+)'", text):
            if not (STATIC / m.group(1)).exists():
                missing.append(f'{f.relative_to(APP)}: {m.group(1)}')
    if pngs:
        print('slim_assets: PNGs are back in static/assets/sprites/hairpinHeat (run design/slim_assets.py):\n  ' +
              '\n  '.join(str(p.relative_to(STATIC)) for p in pngs))
    if missing:
        print('slim_assets: references to files that do not exist:\n  ' + '\n  '.join(missing))
    if pngs or missing:
        return 1
    print('slim_assets: ok (no PNG in static/assets/sprites/hairpinHeat, every new URL path resolves)')
    return 0


def convert() -> int:
    pngs = sorted(SPRITES.rglob('*.png'))
    before = after = 0
    log = []
    for png in pngs:
        im = Image.open(png)
        im.load()
        size = png.stat().st_size
        webp = png.with_suffix('.webp')
        if webp.exists():
            raise SystemExit(f'{webp.relative_to(APP)} already exists next to its PNG; resolve by hand')
        buf = io.BytesIO()
        lossy = size >= LOSSY_FROM and not (set(png.relative_to(SPRITES).parts[:-1]) & EXACT_DIRS)
        if lossy:
            im.convert('RGBA' if 'A' in im.getbands() or im.mode == 'P' else 'RGB').save(buf, 'WEBP', quality=90, method=6)
        else:
            im.save(buf, 'WEBP', lossless=True, quality=100, method=6)
        webp.write_bytes(buf.getvalue())
        dest = PNG_SRC / png.relative_to(STATIC)
        dest.parent.mkdir(parents=True, exist_ok=True)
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
    guard = APP / 'design/check_transition_cover.mjs'
    g = guard.read_text()
    g2 = g.replace("path.join(app, `static/assets/sprites/hairpinHeat/fx/smoke_",
                   "path.join(app, `design/_png_sources/assets/sprites/hairpinHeat/fx/smoke_")
    if g2 != g:
        guard.write_text(g2)
        patched.append(str(guard.relative_to(APP)))
    print('\n'.join(log))
    print(f'{len(pngs)} PNGs: {before / 1e6:.1f} MB -> {after / 1e6:.1f} MB webp; patched {len(patched)} files: {", ".join(patched)}')
    return check()


if __name__ == '__main__':
    sys.exit(check() if '--check' in sys.argv else convert())
