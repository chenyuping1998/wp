"""The figures' mouths, for the lines they say (src/game/castVoice.ts): castbig/<who>_talk.{webp,json} + src/game/castTalk.json.

    python -X utf8 design/build_cast_talk.py [out.png]          (with a picture it only draws a sheet of samples)

2027-01-01 (使用者：「將人物接入語音」). A figure that speaks with its mouth shut is a photograph with a radio behind it.
Every drawing whose face is the one at rest (standing, ready, the held poses' own drawings) gets two more mouths: half
open and open. The jaw hangs from the ear: the columns under the moustache / the upper teeth go down by whole dots, less
toward the hinge, and the gap is the inside of a mouth. Drawings that shout or laugh already keep the mouth they have.
Only the changed dots are stored, in a frame as large as the drawing's, so they land on it dot for dot.

Run again after any change to the cast sheets or build_cast_flow.py.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parent.parent
ART = APP / 'static/assets/sprites/lootKnight'
SHEETS = {'idle': 'people/{}_idle', 'small': 'castbig/{}_small', 'celebrate': 'castbig/{}_win_big', 'watch': 'castbig/{}_watch',
          'lose': 'castbig/{}_lose', 'getup': 'castbig/{}_getup', 'flourish': 'castbig/{}_flourish', 'flow': 'castbig/{}_flow'}
INK, DARK, TONGUE = (23, 19, 31), (61, 31, 61), (159, 38, 62)

# Measured on drawing 0 of the idle sheet, in its own dots (D:/stake-tmp/lkvoice/zoom.py).
#   face   the dots that must be there for a drawing to have this mouth: x0, y0, x1, y1
#   cut    column -> first row of the jaw
#   floor  column -> last row of the jaw (its outline)
#   hinge  the jaw goes down in full up to the first column, not at all from the second
#   mouth  columns whose gap is the inside of the mouth; the rest of the gap is skin drawn out
SPEC = {
    'driver': {
        'face': (85, 94, 101, 111),
        'cut': lambda x: 104,
        'floor': lambda x: 110,
        'columns': range(84, 101),
        'hinge': (95, 101),
        'mouth': range(88, 96),
        'drop': {1: 1, 2: 3},
    },
    'rival': {
        'face': (64, 92, 82, 104),
        'cut': lambda x: 97 if x <= 66 or x >= 78 else 98,
        'floor': lambda x: 105 if x > 75 else 112 if x < 71 else 110,
        'columns': range(63, 82),
        'hinge': (75, 82),
        'mouth': range(67, 79),
        'drop': {1: 1, 2: 3},
    },
}


def load(name):
    meta = json.loads((ART / f'{name}.json').read_text('utf-8'))
    sheet = Image.open(ART / f'{name}.webp').convert('RGBA')
    out = []
    for frame in meta['frames'].values():
        r, s, size = frame['frame'], frame['spriteSourceSize'], frame['sourceSize']
        cel = Image.new('RGBA', (size['w'], size['h']))
        cel.paste(sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])), (s['x'], s['y']))
        out.append((np.array(cel), frame.get('anchor')))
    return out


def find(cel, face, home, near):
    """where the resting face is in this drawing, as an offset from drawing 0; None when it wears another one"""
    h, w = face.shape[:2]
    best = (1.0, None)
    for dy in range(-near, near + 1):
        for dx in range(-near, near + 1):
            y, x = home[1] + dy, home[0] + dx
            if y < 0 or x < 0 or y + h > cel.shape[0] or x + w > cel.shape[1]:
                continue
            part = cel[y:y + h, x:x + w]
            off = (np.abs(part[..., :3].astype(int) - face[..., :3]).sum(-1) > 60) | (part[..., 3] != face[..., 3])
            miss = off.mean()
            if miss < best[0]:
                best = (miss, (dx, dy))
    return best


def speak(cel, spec, at, level):
    out = cel.copy()
    dx, dy = at
    drop, (full, none) = spec['drop'][level], spec['hinge']
    for x in spec['columns']:
        fall = drop if x <= full else round(drop * (none - x) / (none - full))
        if fall <= 0:
            continue
        cut, floor = spec['cut'](x) + dy, spec['floor'](x) + dy
        col = cel[:, x + dx]
        jaw = col[cut:floor + 1].copy()
        end = min(cel.shape[0], cut + fall + len(jaw))
        for i in range(len(jaw)):
            y = cut + fall + i
            if y < end and jaw[i, 3]:
                out[y, x + dx] = jaw[i]
        for i in range(fall):
            y = cut + i
            if x in spec['mouth']:
                ends = x == spec['mouth'][0] or x == spec['mouth'][-1]
                tongue = fall >= 3 and i == fall - 1 and not ends and spec['mouth'][1] < x < spec['mouth'][-1] - 1
                out[y, x + dx, :3] = INK if ends or i == 0 else TONGUE if tongue else DARK
                out[y, x + dx, 3] = 255
            else:
                out[y, x + dx] = jaw[0] if jaw[0, 3] else col[cut - 1]
    return out


# The holds that wear another closed face, and where it is: its offset from the face of idle drawing 0 (None: looked for).
HOLDS = {
    'driver': {'watch_8': None, 'flourish_2': None, 'flourish_10': None, 'flourish_12': None, 'flourish_14': None,
               'getup_6': None, 'getup_8': None, 'celebrate_23': None, 'celebrate_25': None, 'small_14': None},
    'rival': {'watch_8': None, 'flourish_2': None, 'flourish_6': None, 'flourish_10': None, 'flourish_12': None, 'flourish_14': None,
              'getup_8': None, 'celebrate_10': None, 'celebrate_11': None, 'celebrate_15': None, 'celebrate_27': None,
              'small_6': None, 'small_14': None},
}
SAME = 0.14       # share of the face's dots that may differ for it to be the same face (a blink, the breath)


def build(who):
    spec = SPEC[who]
    flows = json.loads((APP / 'src/game/castFlow.json').read_text('utf-8'))[who]
    art = {sheet: load(name.format(who)) for sheet, name in SHEETS.items()}
    x0, y0, x1, y1 = spec['face']
    rest = art['idle'][0][0][y0:y1, x0:x1]
    entries, samples, done = {}, [], set()

    def give(key, cel, anchor, at, miss):
        if key in done:
            return
        done.add(key)
        both = [speak(cel, spec, at, level) for level in (1, 2)]
        for level, new in enumerate(both, 1):
            entries[f'{key}_{level}'] = (new, cel, anchor)
        samples.append((key, cel, *both, miss, at))

    def give_run(hold, face, at):
        """the drawings made from a held one wear its face, a few dots up or down"""
        for i in flows.get(hold, []):
            cel, anchor = art['flow'][i]
            miss, here = find(cel, face, (x0 + at[0], y0 + at[1]), 5)
            if miss <= SAME:
                give(f'flow_{i}', cel, anchor, (at[0] + here[0], at[1] + here[1]), miss)

    for i, (cel, anchor) in enumerate(art['idle']):
        miss, at = find(cel, rest, (x0, y0), 4)
        if miss <= SAME:
            give(f'idle_{i}', cel, anchor, at, miss)
    for sheet in ('small', 'celebrate', 'watch', 'lose', 'getup', 'flourish'):
        for i, (cel, anchor) in enumerate(art[sheet]):
            if (cel[y0:y1, x0:x1] == rest).all():
                give(f'{sheet}_{i}', cel, anchor, (0, 0), 0)
                give_run(f'{sheet}_{i}', rest, (0, 0))
    for hold, at in HOLDS[who].items():
        sheet, i = hold.split('_')
        cel, anchor = art[sheet][int(i)]
        miss = 0
        if at is None:
            miss, at = find(cel, rest, (x0, y0), 30)
        if hold in done:
            continue
        give(hold, cel, anchor, at, miss)
        give_run(hold, cel[y0 + at[1]:y1 + at[1], x0 + at[0]:x1 + at[0]], at)
    return entries, samples


def pack(who, entries):
    """only the changed dots; equal patches share their place in the atlas"""
    patches, frames, table = {}, {}, {}
    for key, (new, old, anchor) in entries.items():
        changed = (new != old).any(-1)
        ys, xs = np.where(changed)
        bx, by, bw, bh = xs.min(), ys.min(), xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
        patch = np.where(changed[..., None], new, 0)[by:by + bh, bx:bx + bw].astype(np.uint8)
        spot = patches.setdefault((bw, bh, patch.tobytes()), len(patches))
        frames[key] = (spot, int(bx), int(by), int(bw), int(bh), new.shape[1], new.shape[0], anchor)
    wide, x, y, row, spots = 256, 1, 1, 0, []
    for (w, h, _) in patches:
        if x + w + 1 > wide:
            x, y, row = 1, y + row + 1, 0
        spots.append((x, y))
        x, row = x + int(w) + 1, max(row, int(h))
    atlas = Image.new('RGBA', (wide, y + row + 1))
    for (w, h, data), at in zip(patches, spots):
        atlas.paste(Image.fromarray(np.frombuffer(data, np.uint8).reshape(h, w, 4)), at)
    meta, known = {}, {}
    for key, (spot, bx, by, bw, bh, sw, sh, anchor) in frames.items():
        index = known.get((spot, bx, by, sw, sh))
        if index is None:
            index = known[(spot, bx, by, sw, sh)] = len(known)
            meta[f'{who}_talk_{index:03d}'] = {
                'frame': {'x': spots[spot][0], 'y': spots[spot][1], 'w': bw, 'h': bh}, 'rotated': False, 'trimmed': True,
                'spriteSourceSize': {'x': bx, 'y': by, 'w': bw, 'h': bh}, 'sourceSize': {'w': sw, 'h': sh}, 'anchor': anchor,
            }
        drawing, level = key.rsplit('_', 1)
        table.setdefault(drawing, [0, 0])[int(level) - 1] = index
    data = {'frames': meta, 'meta': {'image': f'{who}_talk.webp', 'format': 'RGBA8888', 'size': {'w': atlas.width, 'h': atlas.height}, 'scale': '1', 'artFactor': 1, 'source': 'design/build_cast_talk.py'}}
    atlas.save(ART / f'castbig/{who}_talk.webp', 'WEBP', lossless=True, quality=100, method=6, exact=True)
    (ART / f'castbig/{who}_talk.json').write_text(json.dumps(data, separators=(',', ':')), 'utf-8')
    print(who, len(table), 'drawings speak,', len(patches), 'patches,', atlas.size, (ART / f'castbig/{who}_talk.webp').stat().st_size // 1024, 'KB')
    return table


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else None
    tables, sheets = {}, []
    for who in SPEC:
        entries, samples = build(who)
        if out:
            print(who, len(samples), 'drawings speak')
            sheets.append([s for s in samples if s[0] in HOLDS[who] or s[0] == 'idle_0'])
        else:
            tables[who] = pack(who, entries)
    if not out:
        (APP / 'src/game/castTalk.json').write_text(json.dumps(tables, separators=(',', ':')) + '\n', 'utf-8')
        return
    page = Image.new('RGBA', (14 * 156, 2 * 400), (60, 64, 90, 255))
    for r, samples in enumerate(sheets):
        for c, (key, a, b, d, miss, at) in enumerate(samples):
            for k, cel in enumerate((a, b, d)):
                im = Image.fromarray(cel)
                x0, y0 = ((74 + at[0], 84 + at[1]) if r == 0 else (56 + at[0], 82 + at[1]))
                im = im.crop((x0, y0, x0 + 38, y0 + 32)).resize((152, 128), 0)
                page.paste(im, (c * 156, r * 400 + k * 131), im)
            print(r, c, key, round(float(miss), 2), at)
    page.save(out)


if __name__ == '__main__':
    main()
