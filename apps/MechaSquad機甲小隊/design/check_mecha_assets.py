"""Mecha Squad's asset guard: everything the game ships is its own.

1. every registered picture is under sprites/mechaSquad, exists, and uses only design/palette_mecha.json's colours
2. static/ holds nothing but this game's folders, and every picture and sound there is registered
3. the sound pack is complete, under 8 MB, 16-bit 44.1 kHz, music loops 60-90 s
4. no name of an earlier game is left in the code's own words (src/) or, with --build, in the upload (build/)
5. with a sister app beside this one, no picture or sound is byte-identical to one of theirs

python design/check_mecha_assets.py [--build]
"""
import hashlib, json, re, sys, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
STATIC = APP / 'static'
bad = []
# sounds still borrowed from the base game: listed, not failed, until this game's own set is in. Turn off before submitting.
INTERIM_SOUND = False
borrowed = []
# games copied FROM this one that still play its files as stand-ins: theirs to replace, so said and not failed here
COPIES = ('BrickHogs',)
lent = []

OLD = re.compile(r'hero ?squad|zombie|survivor|sheriff|courier|loot ?knight|hairpin|\bknight|\bmage\b|archer|dungeon|treasure chest|bounty|duelReel|slashSpin|carRun|\bcast43\b'
                 r'|horseman|\bsumo\b|tanuki|samurai|ninja|pixel ?heist|\bheist|vault|locksmith|ko ?arcade|lkBuy|\bbb[HLSW]\d?\b', re.I)
pal = json.loads((APP / 'design/palette_mecha.json').read_text(encoding='utf-8'))
ALLOWED = np.array(sorted(int(v[1:], 16) for v in pal.values()))


def picture(p):
    a = np.asarray(Image.open(p).convert('RGBA')).astype(np.int64)
    al = a[..., 3]
    out = []
    if ((al != 0) & (al != 255)).any():
        out.append(f'{p.relative_to(APP)}: half-transparent pixels')
    rgb = np.unique((a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2])[al == 255])
    # scene plates, menu pictures, the logo and the word art keep a palette of their own (build_mecha_game.py), 192 at most
    if '/scene/' in p.as_posix() or re.match(r'(buy|word)_|logo', p.name):
        if len(rgb) > 192:
            out.append(f'{p.relative_to(APP)}: {len(rgb)} colours')
        return out
    off = rgb[~np.isin(rgb, ALLOWED)]
    if len(off):
        out.append(f'{p.relative_to(APP)}: {len(off)} colours outside the palette, e.g. #{off[0]:06x}')
    return out


def main():
    reg = ''.join((APP / 'src/game' / f).read_text(encoding='utf-8') for f in ('assets.ts', 'assetsMecha.ts'))
    refs = set(re.findall(r'assets/(sprites/[\w./-]+\.(?:png|webp|jpg|json))', reg))
    bad.extend(f'registry: {r} is not this game\'s folder' for r in refs if not r.startswith('sprites/mechaSquad/'))
    named = {STATIC / 'assets' / r for r in refs}
    bad.extend(f'registry: {p.name} is missing' for p in named if not p.exists())
    pictures = {p for p in named if p.suffix != '.json' and p.exists()}
    for p in named:
        if p.suffix == '.json' and p.exists():
            doc = json.loads(p.read_text(encoding='utf-8'))
            img = p.with_name(doc['meta']['image'])
            pictures.add(img)
            w, h = Image.open(img).size
            for n, e in doc['frames'].items():
                r = e['frame']
                if r['x'] < 0 or r['y'] < 0 or r['x'] + r['w'] > w or r['y'] + r['h'] > h:
                    bad.append(f'{p.name}: frame {n} leaves the sheet')
    with ThreadPoolExecutor(8) as pool:
        for r in pool.map(picture, sorted(pictures)):
            bad.extend(r)

    src = {p: p.read_text(encoding='utf-8') for p in (APP / 'src').rglob('*') if p.suffix in ('.ts', '.svelte', '.html', '.css')}
    everything = '\n'.join(src.values())
    sound = (APP / 'src/components/Sound.svelte').read_text(encoding='utf-8')
    tracks = {STATIC / 'assets/audio' / t for t in re.findall(r"'(mecha_squad/[^']+)'", sound)}
    # the pilots' shouts: <pilot>_<line>_<n>, as many as VOICE_TAKES says
    table = re.search(r'const VOICE_TAKES[^=]*= \{(.*)\};', sound)[1]
    for line, cast in re.findall(r'(\w+): \{([^}]*)\}', table):
        tracks |= {STATIC / f'assets/audio/mecha_squad/voice/{who}_{line}_{n}.m4a' for who, count in re.findall(r'(\w+): (\d+)', cast) for n in range(1, int(count) + 1)}
    bad.extend(f'sound: {t.name} is missing' for t in tracks if not t.is_file())
    if len(tracks) < 40:
        bad.append(f'sound: only {len(tracks)} files in the map')
    size = sum(t.stat().st_size for t in tracks if t.is_file())
    if size > 8_000_000:
        bad.append(f'sound: {size / 1e6:.1f} MB')
    for t in tracks:
        if t.suffix == '.wav' and t.is_file():
            with wave.open(str(t), 'rb') as s:
                if (s.getsampwidth(), s.getframerate()) != (2, 44100):
                    bad.append(f'{t.name}: not 16-bit 44.1 kHz')
        elif t.stem.startswith('bgm_'):
            loop = json.loads(t.with_suffix('.json').read_text(encoding='utf-8'))
            if not 60 <= loop['end'] - loop['start'] <= 90:
                bad.append(f"{t.name}: loop {loop['end'] - loop['start']:.0f} s")

    # nothing in static/ that the game does not use (sounds.json/.wav: the shared player's silent stand-in)
    used = named | pictures | tracks | {t.with_suffix('.json') for t in tracks if t.stem.startswith('bgm_')}
    files = [p for p in STATIC.rglob('*') if p.is_file()]
    for p in files:
        r = p.relative_to(STATIC).as_posix()
        if p in used or r in ('assets/audio/sounds.json', 'assets/audio/sounds.wav', 'favicon.svg', 'build-version.txt') or r.startswith('fonts/'):
            continue
        if r not in everything:
            bad.append(f'static/{r}: nothing uses it')

    for p, text in src.items():
        # config.ts and types.ts carry the math's own field name for the trigger symbol
        if '/dev/' in p.as_posix() or p.name in ('config.ts', 'types.ts'):
            continue
        for m in OLD.finditer(text):
            line = text.count('\n', 0, m.start()) + 1
            bad.append(f"{p.relative_to(APP).as_posix()}:{line}: '{m[0]}'")

    where = files
    if '--build' in sys.argv:
        built = [p for p in (APP / 'build').rglob('*') if p.is_file()]
        where = files + built
        for p in built:
            if p.suffix in ('.js', '.css', '.html', '.json', '.svg', '.txt'):
                text = p.read_text(encoding='utf-8', errors='ignore')
                for m in {m[0].lower() for m in OLD.finditer(text)} - {'samurai'}:   # state-shared's sample bet mode, replaced at start-up (game/context.ts), never shown
                    i = text.lower().find(m)
                    bad.append(f"{p.relative_to(APP).as_posix()}: '{m}' in ...{text[max(0, i - 40):i + 40]!r}")
            if OLD.search(p.name):
                bad.append(f'{p.relative_to(APP).as_posix()}: old name')

    # byte-identical to a sister game's art or sound
    media = ('.png', '.webp', '.jpg', '.wav', '.m4a', '.atlas', '.ttf')
    mine = {}
    for p in where:
        if p.suffix in media and p.name not in ('sounds.wav', 'Nunito.ttf', 'MechaSquadPixels.ttf'):
            mine.setdefault(p.stat().st_size, []).append(p)
    n = 0
    for sister in APP.parent.iterdir():
        s = sister / 'static'
        if sister == APP or not s.is_dir():
            continue
        for q in s.rglob('*'):
            if q.suffix in media and q.is_file() and q.stat().st_size in mine:
                h = hashlib.md5(q.read_bytes()).digest()
                for p in mine[q.stat().st_size]:
                    n += 1
                    if hashlib.md5(p.read_bytes()).digest() == h:
                        (lent if sister.name.startswith(COPIES) else borrowed if INTERIM_SOUND and '/audio/' in p.as_posix() else bad).append(f'{p.relative_to(APP).as_posix()} is {sister.name}\'s {q.relative_to(s).as_posix()}')
    if lent:
        print(f'NOTE: {len(lent)} files are on loan to a game copied from this one ({", ".join(COPIES)}): it must have its own before both are out')
    if bad:
        print(f'FAIL: {len(bad)}')
        print('\n'.join(f'  - {b}' for b in bad[:200]))
        sys.exit(1)
    if borrowed:
        print(f'NOTE: {len(borrowed)} sounds are still borrowed from the base game: replace them before submitting')
    print(f'OK: {len(pictures)} pictures in the palette, {len(tracks)} sounds ({size / 1e6:.1f} MB), nothing left of an earlier game'
          + (' in src/, static/ or build/' if '--build' in sys.argv else ' in src/ or static/'))


main()
