#!/usr/bin/env python3
"""Ship-weight pass (2026-12-16). Front v35 was rejected with "Performance issues" (first time) next to "Poor
animations" and "Low quality assets". Its frontend was 79 MB, the heaviest of all our games (passed games sit at
24-58 MB), with 40 MB of PNGs and 17.6 MB of lossless webp symbol frames, every one of them preloaded before the
game shows anything. The Engine docs name bundle size and load time as review criteria (stake-engine-slot
references/review-log.md "Engine docs 2026-11-25"). Same idea as SumoMonkey design/slim_assets.py (11-26).

    /Applications/anaconda3/bin/python3 design/slim_assets.py           # convert + patch references
    /Applications/anaconda3/bin/python3 design/slim_assets.py --check   # exit 1 if a PNG is back in static/assets/tunnel

Images (static/assets/tunnel/**/*.png): every one becomes a webp next to it, and the PNG moves to
design/_png_sources/<same path> (a builder that READS one of these files must read it from there).
  * lossy (quality 90, method 6, alpha kept lossless) when the image is 300 KB or more: backdrops, plates, panels,
    big-win plates, the board's frame and wells, the full-screen effect drawings;
  * lossless (method 6) below that: the symbols, icons and small plates keep every pixel (lossy webp is 4:2:0 and
    smears the woodcut's thin red lines; measured PSNR stops at 31 dB even at quality 100).
Symbol frames (static/assets/symbolFrames/*.webp, lossless VP8L): left as they are (approved pixel-locked drawings).
The casts (castSpine43, castDrawn) are not touched: they are character-review inputs (house-rules B18b / A16).

References are patched in src/**/*.ts|svelte (`assets/tunnel/<name>.png` and the HTML modals' art() helper)
and in design/check_assets.mjs.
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
TUNNEL = STATIC / 'assets/tunnel'
PNG_SRC = APP / 'design/_png_sources'
LOSSY_FROM = 300_000


def src_files():
    return [p for p in (APP / 'src').rglob('*') if p.is_file() and p.suffix in {'.ts', '.svelte'}]


def check() -> int:
    pngs = sorted(TUNNEL.rglob('*.png'))
    missing = []
    for f in src_files():
        text = f.read_text(errors='ignore')
        for m in re.finditer(r"assets/tunnel/([\w./-]+\.(?:png|webp))", text):
            if not (TUNNEL / m.group(1)).exists():
                missing.append(f'{f.relative_to(APP)}: assets/tunnel/{m.group(1)}')
    if pngs:
        print('slim_assets: PNGs are back in static/assets/tunnel (run design/slim_assets.py):\n  ' +
              '\n  '.join(str(p.relative_to(STATIC)) for p in pngs))
    if missing:
        print('slim_assets: references to files that do not exist:\n  ' + '\n  '.join(missing))
    if pngs or missing:
        return 1
    print('slim_assets: ok (no PNG in static/assets/tunnel, every assets/tunnel path resolves)')
    return 0


def convert() -> int:
    pngs = sorted(TUNNEL.rglob('*.png'))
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
        lossy = size >= LOSSY_FROM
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
        new = re.sub(r"(assets/tunnel/[\w./-]+)\.png", r"\1.webp", text)
        new = new.replace("/assets/tunnel/${key}.png`", "/assets/tunnel/${key}.webp`")
        if new != text:
            f.write_text(new)
            patched.append(str(f.relative_to(APP)))
    guard = APP / 'design/check_assets.mjs'
    g = guard.read_text()
    g2 = g.replace("`${key}.png`", "`${key}.webp`").replace("static/assets/tunnel/${key}.png`", "static/assets/tunnel/${key}.webp`")
    if g2 != g:
        guard.write_text(g2)
        patched.append(str(guard.relative_to(APP)))
    print('\n'.join(log))
    print(f'{len(pngs)} PNGs: {before / 1e6:.1f} MB -> {after / 1e6:.1f} MB webp; patched {len(patched)} files: {", ".join(patched)}')
    return check()


if __name__ == '__main__':
    sys.exit(check() if '--check' in sys.argv else convert())
