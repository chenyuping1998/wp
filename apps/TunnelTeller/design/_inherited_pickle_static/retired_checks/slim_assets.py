"""Lossless image delivery and AAC cue delivery; originals remain under design/.

Run after art/audio exporters. --check is a build gate, never a source-art rewrite.
No resampling, palette reduction, or changed alpha: opaque/semitransparent RGBA
must round-trip exactly. Long WAVs become AAC at 192 kbps; short clicks stay WAV.
"""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
from PIL import Image
import numpy as np

APP = Path(__file__).resolve().parents[1]
STATIC = APP / 'static'
SAVED = APP / 'design/delivery_originals_1126'
SOUND = APP / 'src/components/Sound.svelte'
REGISTRY = APP / 'src/game/assets.ts'

def heavy():
    return ([p for p in (STATIC / 'assets/pickle').glob('*.png') if p.stat().st_size >= 200_000],
            [p for p in (STATIC / 'assets/audio/pickle').glob('*.wav') if p.stat().st_size >= 100_000])

def check():
    images, wavs = heavy()
    bad = [p for p in images if p.stat().st_size >= 1_000_000] + wavs
    if bad:
        print('slim_assets FAIL: rerun design/slim_assets.py after exporters:')
        for p in bad: print(p.relative_to(STATIC))
        return 1
    print('slim_assets OK: no PNG >= 1 MB; no WAV >= 100 KB')
    return 0

def convert():
    images, wavs = heavy()
    registry = REGISTRY.read_text()
    sound = SOUND.read_text()
    rows = []
    for p in sorted(images):
        rel = p.relative_to(STATIC)
        if f'../../{rel}' not in registry:
            continue  # do not invent references to unused source art
        keep = SAVED / rel
        keep.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, keep)
        im = Image.open(p).convert('RGBA')
        out = p.with_suffix('.webp')
        im.save(out, 'WEBP', lossless=True, exact=True, method=6)
        a, b = np.array(im), np.array(Image.open(out).convert('RGBA'))
        assert np.array_equal(a[:, :, 3], b[:, :, 3]), p
        assert np.array_equal(a[a[:, :, 3] > 0], b[a[:, :, 3] > 0]), p
        if out.stat().st_size >= p.stat().st_size:
            out.unlink()
            continue
        rows.append({'path':str(rel),'new':str(out.relative_to(STATIC)),
                     'before':p.stat().st_size,'after':out.stat().st_size,
                     'alpha_identical':True,'visible_rgba_identical':True})
        registry = registry.replace(f'../../{rel}', f'../../{out.relative_to(STATIC)}')
        for source in (APP / 'src').rglob('*'):
            if source.suffix not in {'.ts', '.svelte'} or source == REGISTRY:
                continue
            text = source.read_text()
            pattern = r'(?<![A-Za-z0-9_])' + re.escape(p.name)
            updated = re.sub(pattern, out.name, text)
            if updated != text:
                source.write_text(updated)
        p.unlink()
    for p in sorted(wavs):
        rel = p.relative_to(STATIC)
        key = f'pickle/{p.name}'
        if key not in sound:
            continue
        out = p.with_suffix('.m4a')
        subprocess.run(['afconvert','-f','m4af','-d','aac','-b','192000',str(p),str(out)],check=True)
        keep = SAVED / rel
        keep.parent.mkdir(parents=True, exist_ok=True)
        rows.append({'path':str(rel),'new':str(out.relative_to(STATIC)),
                     'before':p.stat().st_size,'after':out.stat().st_size})
        shutil.move(str(p),keep)
        sound = sound.replace(key,f'pickle/{out.name}')
    REGISTRY.write_text(registry)
    SOUND.write_text(sound)
    dest=APP / 'design/qa/review_1126/compression.json'
    dest.write_text(json.dumps(rows,indent=2)+'\n')
    print(f'{len(rows)} files: {sum(r["before"] for r in rows)/1e6:.2f} -> {sum(r["after"] for r in rows)/1e6:.2f} MB')
    return check()

if __name__ == '__main__':
    sys.exit(check() if '--check' in sys.argv else convert())
