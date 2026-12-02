#!/usr/bin/env python3
"""Ship-weight pass (2026-11-26). The Engine docs name bundle size and load time as review criteria (see
stake-engine-slot references/review-log.md "Engine docs 2026-11-25"). v39 downloaded 103 MB before the first spin:
18 PNGs over 1 MB (46 MB) and 56 uncompressed WAVs (19 MB). Evidence: design/qa/review_1126/報告.md.

    /Applications/anaconda3/bin/python3 design/slim_assets.py           # convert + patch references
    /Applications/anaconda3/bin/python3 design/slim_assets.py --check   # build-chain gate: exit 1 if anything heavy is back

Images: every static/assets/sprites/**/*.png over 1 MB becomes a webp next to it (quality 90, method 6). Side by
side at 1:1 there is no visible difference (design/qa/review_1126/畫質對照_webp_1126.png). The PNG moves to
design/_png_sources/<same path>. A builder that READS one of these files must read it from there. After a builder
WRITES a big PNG into static again, rerun this script; the gate fails the build until you do. References are
patched in src/**/*.ts|svelte and in the spritesheet json beside the image ("image": "<name>.png").

Audio: every static/assets/audio/sumo/*.wav of 100 KB or more becomes AAC m4a at 160 kbps (macOS afconvert). The
wav moves to design/_wav_sources/sumo/, and Sound.svelte's CN_SFX_FILES map is patched. Measured on 11-26 by
decoding in headless Chrome: onset and length match the wav (0-14 ms difference, which is threshold noise; Chrome
honours the encoder-delay edit list). The 12 small clicks and ticks stay wav.

The check also confirms that every literal `sprites/<path>.<png|webp|jpg>` named in src exists in static.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

APP = Path(__file__).resolve().parents[1]
STATIC = APP / 'static'
SPRITES = STATIC / 'assets/sprites'
AUDIO = STATIC / 'assets/audio/sumo'
SOUND = APP / 'src/components/Sound.svelte'
PNG_SRC = APP / 'design/_png_sources'
WAV_SRC = APP / 'design/_wav_sources/sumo'
IMG_LIMIT = 1_000_000
WAV_LIMIT = 100_000


def src_files():
    return [p for p in (APP / 'src').rglob('*') if p.is_file() and p.suffix in {'.ts', '.svelte'}]


def heavy():
    imgs = sorted(p for p in SPRITES.rglob('*.png') if p.stat().st_size > IMG_LIMIT)
    wavs = sorted(p for p in AUDIO.glob('*.wav') if p.stat().st_size >= WAV_LIMIT)
    return imgs, wavs


def check() -> int:
    imgs, wavs = heavy()
    bad = [f'{p.relative_to(STATIC)} {p.stat().st_size / 1e6:.1f} MB' for p in imgs + wavs]
    missing = []
    for f in src_files():
        text = f.read_text(errors='ignore')
        for m in re.finditer(r"sprites/([\w./-]+\.(?:png|webp|jpg))|\bart\('([\w./-]+\.(?:png|webp|jpg))'\)", text):
            name = m.group(1) or m.group(2)
            if not (SPRITES / name).exists():
                missing.append(f'{f.relative_to(APP)}: sprites/{name}')
    sound = SOUND.read_text()
    for m in re.finditer(r"'(sumo/[\w-]+\.(?:wav|m4a))'", sound):
        if not (AUDIO.parent / m.group(1)).exists():
            missing.append(f'Sound.svelte: {m.group(1)}')
    if bad:
        print('slim_assets: heavy files are back in static (run design/slim_assets.py):\n  ' + '\n  '.join(bad))
    if missing:
        print('slim_assets: references to files that do not exist:\n  ' + '\n  '.join(missing))
    if bad or missing:
        return 1
    print(f'slim_assets: ok (no PNG over {IMG_LIMIT // 1_000_000} MB, no wav from {WAV_LIMIT // 1000} KB, every sprite path resolves)')
    return 0


def convert() -> int:
    imgs, wavs = heavy()
    files = src_files()
    texts = {f: f.read_text() for f in files}
    before = 0
    after = 0
    for p in imgs:
        rel = p.relative_to(SPRITES).as_posix()
        keep = PNG_SRC / p.relative_to(STATIC)
        keep.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, keep)
        im = Image.open(p)
        im = im.convert('RGBA') if 'A' in im.getbands() or 'transparency' in im.info else im.convert('RGB')
        out = p.with_suffix('.webp')
        im.save(out, 'WEBP', quality=90, method=6)
        before += p.stat().st_size
        after += out.stat().st_size
        new = rel[:-4] + '.webp'
        hits = 0
        for f in files:
            if rel in texts[f]:
                hits += texts[f].count(rel)
                texts[f] = texts[f].replace(rel, new)
        for js in p.parent.glob('*.json'):
            t = js.read_text()
            if f'"image": "{p.name}"' in t:
                js.write_text(t.replace(f'"image": "{p.name}"', f'"image": "{out.name}"'))
                hits += 1
        p.unlink()
        print(f'  {rel} -> {out.name}  {keep.stat().st_size / 1e6:.2f} -> {out.stat().st_size / 1e6:.2f} MB  refs {hits}')
        if hits == 0:
            print(f'  !! {rel} had no reference in src or a spritesheet json; check by hand')
    for f in files:
        if texts[f] != f.read_text():
            f.write_text(texts[f])
    sound = SOUND.read_text()
    wb = wa = 0
    for w in wavs:
        out = w.with_suffix('.m4a')
        subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '160000', str(w), str(out)], check=True)
        key = f"'sumo/{w.name}'"
        if key not in sound:
            print(f'  !! {w.name} is not in CN_SFX_FILES; converted anyway')
        sound = sound.replace(key, f"'sumo/{out.name}'")
        WAV_SRC.mkdir(parents=True, exist_ok=True)
        wb += w.stat().st_size
        wa += out.stat().st_size
        shutil.move(str(w), WAV_SRC / w.name)
    SOUND.write_text(sound)
    print(f'images: {len(imgs)} PNG {before / 1e6:.1f} MB -> webp {after / 1e6:.1f} MB')
    print(f'audio:  {len(wavs)} wav {wb / 1e6:.1f} MB -> m4a {wa / 1e6:.1f} MB')
    return check()


if __name__ == '__main__':
    sys.exit(check() if '--check' in sys.argv else convert())
