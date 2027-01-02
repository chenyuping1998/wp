"""The figures' held drawings, alive: castbig/<who>_flow.{webp,json} + src/game/castFlow.json.

    python -X utf8 design/build_cast_flow.py [out.png [who] [small_10 ...]]     (with a picture it only draws the sheet)

2027-01-01 (「人物動作流暢自然度」): an act holds its telling drawings for up to three quarters of a second, and the figure stood
there like a photograph, the cape stopped in the air. Every hold of castActs.ts gets its own run of drawings here, one every
three display frames, made from the held drawing itself, whole dots at a time:
  the body   goes a little past the pose it arrives in and comes back (rows taken out of or put into the waist, so the
             boots stay where they are and nothing is scaled), then breathes; a landing gives deeper; a laugh shakes
  the cloth  is still on its way from the pose before: it trails, swings through and goes over into the idle's wave;
             off the ground it is pressed down by the rise and lifted by the fall
watch 8, the ready pose the reels run over, is a loop. Nothing of the timing changes: the player (castActs.ts) says how long
a drawing has been up, PixelFigure.svelte takes the drawing for that moment.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_cast_idle import INK, RED, X, Y, cloth, crisp, grow, is_, over, rgb  # noqa: E402
from pixel_kit import replaced  # noqa: E402

APP = Path(__file__).resolve().parents[1]
ART = APP / 'static/assets/sprites/lootKnight/castbig'
SHEET = {'small': 'small', 'celebrate': 'win_big', 'watch': 'watch', 'lose': 'lose', 'getup': 'getup', 'flourish': 'flourish'}
STEP = 3          # display frames to a drawing
SHORTEST = 8      # a drawing up for less is movement already
READY = 40        # drawings of the ready loop
AIR = {'driver': {('celebrate', n) for n in (5, 6, 7)}, 'rival': {('celebrate', 6)}}
LAND = {'driver': {('celebrate', 8): 4, ('small', 10): 2, ('lose', 10): 3, ('watch', 4): 2},
        'rival': {('small', 6): 2, ('lose', 10): 3, ('small', 4): 2}}
LAUGH = {'driver': {('small', 10), ('small', 12)}, 'rival': {('small', 8), ('small', 10), ('small', 12), ('celebrate', 25)}}


def holds(who):
    """{(sheet, drawing): (frames it may be up, the drawing before it)} out of the acts themselves"""
    code = ("import('./src/game/castActs.ts').then(m=>{const o=[];for(const a of Object.values(m.CAST_ACTS['%s']))for(const r of [a])"
            "o.push((r.lead+' '+r.tail).split(/\\s+/));console.log(JSON.stringify(o))})" % who)
    got = subprocess.run(['node', '-e', code], cwd=APP, capture_output=True, text=True, encoding='utf-8')
    letters = {'S': 'small', 'B': 'celebrate', 'W': 'watch', 'L': 'lose', 'G': 'getup', 'F': 'flourish', 'R': 'idle'}
    out = {}
    import re
    for act in json.loads(got.stdout.strip().split('\n')[-1]):
        before = ('idle', 0)
        for word in act:
            m = re.match(r'([A-Z])(\d+)(?::(\d+))?(?:\+(\d+))?', word)
            cel, frames = (letters[m[1]], int(m[2])), int(m[3] or 3) + int(m[4] or 0)
            if frames >= SHORTEST:
                known = out.get(cel)
                out[cel] = (max(frames, known[0]) if known else frames, known[1] if known else before)
            before = cel
    return out


def drawings(who):
    out = {}
    for name, file in {**{k: ART / f'{who}_{v}' for k, v in SHEET.items()}, 'idle': ART.parent / f'people/{who}_idle'}.items():
        meta = json.loads(file.with_suffix('.json').read_text('utf-8'))
        sheet = Image.open(file.with_suffix('.webp')).convert('RGBA')
        for i, f in enumerate(meta['frames'].values()):
            r, s = f['frame'], f.get('spriteSourceSize', {'x': 0, 'y': 0})
            cel = Image.new('RGBA', (f['sourceSize']['w'], f['sourceSize']['h']))
            cel.paste(sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])), (s['x'], s['y']))
            out[name, i] = np.array(cel)
            shape = f
            if name == 'idle' and i == 0:
                break
    return out, shape


def largest(where):
    lab, n = nd.label(where, np.ones((3, 3)))
    return lab == 1 + np.argmax(nd.sum(where, lab, range(1, n + 1))) if n else where


def look(who, a):
    """where the head, the collar and the boots are, and which red is what"""
    h, w = a.shape[:2]
    y, x = Y[:h, :w], X[:h, :w]
    red = is_(a, [rgb(c) for c in (RED[:4] if who == 'driver' else RED[:3])])
    solid = a[..., 3] > 0
    foot = np.nonzero(solid.any(1))[0].max()
    boots = solid & (y > foot - 9)
    cx = (x[boots].min() + x[boots].max()) / 2
    if who == 'driver':
        # the plume: the topmost mass of red
        mass = nd.binary_opening(red, np.ones((3, 3)))
        top = np.nonzero(mass.any(1))[0].min()
        plume = largest(red & (y < top + 33) & (x > x[mass & (y < top + 12)].min() - 14))
        px = x[plume].min()
        crest = (px + 3, top + 17)
        collar = (crest[0] - 8, crest[1] + 42)
        mine = (y > collar[1] + 2) & (y < foot - 11) & ~plume
        return {'tuft': nd.binary_dilation(plume, np.ones((3, 3)), 2) & (y < top + 36), 'root': crest, 'reach': (6, 34), 'collar': collar, 'cape': mine, 'foot': foot, 'cx': cx}
    cream = largest(nd.binary_closing(is_(a, [rgb(c) for c in ('fff0d2', 'e7d8bc', 'd4c4a9', 'f3b98b')]) & (y < foot - 85), np.ones((3, 3))))
    hx, hy = (x[cream].min() + x[cream].max()) / 2, y[cream].min()
    root = (hx + 8, hy + 23)
    hair = (x > root[0] - 1) & (x < root[0] + 24) & (y > root[1] - 12) & (y < root[1] + 13)
    collar = (hx - 8, hy + 42)
    legs = (abs(x - cx) < 21) & (y > foot - 52)
    cape = (y > collar[1] + 18) & (y < foot - 4) & ~legs & ~hair
    return {'tuft': hair, 'root': root, 'reach': (3, 20), 'collar': collar, 'cape': cape, 'foot': foot, 'cx': cx}


def lifted_off(a, inside, reds):
    """(the cloth with its own line of ink, as thick as it was drawn; the figure without it)"""
    mine = inside & is_(a, [rgb(c) for c in reds])
    if not mine.any() or largest(mine).sum() <= 12:
        return np.zeros_like(a), a
    layer, body = cloth(a, inside, reds)
    ink = is_(a, [INK])
    solid = a[..., 3] > 0
    fill = (layer[..., 3] > 0) & mine
    thing = solid & ~ink & ~fill
    # the line on its outer side: nearer to the cloth than to anything else, and the air within three dots
    line = ink & nd.binary_dilation(~solid, np.ones((3, 3)), 3) & (nd.distance_transform_edt(~fill) < 3.2)
    line &= nd.distance_transform_edt(~fill) < nd.distance_transform_edt(~thing)
    layer[line] = a[line]
    body[line] = 0
    return layer, body


def carried(layer, dx, dy):
    h, w = layer.shape[:2]
    sy = np.clip(Y[:h, :w] - np.rint(dy).astype(int), 0, h - 1)
    sx = np.clip(X[:h, :w] - np.rint(dx).astype(int), 0, w - 1)
    out = layer[sy, sx]
    for _ in range(2):
        # a tooth has air on most sides, a nick has cloth on most
        solid = out[..., 3] > 0
        round_ = nd.convolve(solid.astype(int), np.ones((3, 3), int), mode='constant') - solid
        out[solid & (round_ < 3)] = 0
        nick = ~solid & (round_ > 5)
        if nick.any():
            iy, ix = nd.distance_transform_edt(~(solid & (round_ >= 3)), return_distances=False, return_indices=True)
            out[nick] = out[iy[nick], ix[nick]]
    # a red dot among the ink of the line is the line
    solid = out[..., 3] > 0
    for _ in range(2):
        red = solid & ~is_(out, [INK])
        few = nd.convolve(red.astype(int), np.ones((3, 3), int), mode='constant') - red
        out[red & (few < 4) & nd.binary_dilation(~solid, np.ones((3, 3)), 2)] = (*INK, 255)
    # where the wave tore the line, it is drawn again
    bare = solid & ~is_(out, [INK]) & nd.binary_dilation(~solid)
    out[nd.binary_dilation(bare) & ~solid] = (*INK, 255)
    return out


def rows(a, up, side, knee, chest):
    """the figure above the knees taller by `up` rows and over by `side` dots at the chest; the boots do not move"""
    h, w = a.shape[:2]
    g = np.clip((knee - np.arange(h)) / (knee - chest), 0, 1)
    sy = np.arange(h) + np.rint(up * g).astype(int)
    sx = np.rint(side * g).astype(int)
    out = np.zeros_like(a)
    for y in range(h):
        if 0 <= sy[y] < h:
            row = a[sy[y]]
            out[y] = np.roll(row, sx[y], 0) if sx[y] else row
    return out


def centre(a, foot):
    h, w = a.shape[:2]
    solid = (a[..., 3] > 0) & (Y[:h, :w] < foot - 60) & ~is_(a, [rgb(c) for c in RED[:3]])
    ys, xs = np.nonzero(solid)
    return np.array([np.median(xs), np.median(ys)]) if len(xs) else None


def alive(who, cel, a, before, count):
    at = look(who, a)
    h, w = a.shape[:2]
    y, x = Y[:h, :w], X[:h, :w]
    reds = RED[:4] if who == 'driver' else RED[:3]
    # (behind a raised cape there is no hair, and in a turn hardly a cape)
    tuft, rest = lifted_off(a, at['tuft'], reds)
    # (orange is in the plume and in the shield's rim: none of it is the cape's)
    cape, body = lifted_off(rest, at['cape'], RED[:3])
    foot = at['foot']
    knee, chest = foot - 22, foot - 62
    here, there = centre(a, foot), centre(before, foot) if before is not None else None
    came = np.clip(here - there, -40, 40) if here is not None and there is not None else np.zeros(2)
    air, ready = cel in AIR[who], cel == ('watch', 8)
    land = LAND[who].get(cel, 0)
    past = np.zeros(2) if ready or air else np.array([np.clip(came[0] * 0.14, -2, 2), np.clip(came[1] * 0.14, -2, 2)])
    lag = np.zeros(2) if ready else np.clip(-came * 0.3, -6, 6)
    far = grow(np.hypot(x - at['collar'][0], y - at['collar'][1]), 18, 86) ** 1.15
    far *= grow(y, at['collar'][1] + 4, at['collar'][1] + 34)
    d = np.hypot(x - at['root'][0], y - at['root'][1])
    tip = grow(d, *at['reach']) ** 1.2
    side = np.where(x > at['cx'], 1, -1)
    out = []
    for k in range(count):
        t = k * STEP
        ring = np.exp(-t / 7) * np.cos(2 * np.pi * t / 17)
        swing = np.exp(-t / 15) * np.cos(2 * np.pi * t / 38)
        if ready:
            # two gusts and one breath to the loop, so the end runs into the beginning
            turn = k / count * 2 * np.pi
            rise, lean, soft = -0.9 * (0.5 - 0.5 * np.cos(turn)) - 0.0, 0.9 * np.sin(turn - 0.6), 1
            phase = 2 * turn
        else:
            rise = -past[1] * ring - land * np.exp(-t / 6) * np.cos(2 * np.pi * t / 20) + (0 if air else 0.95 * (0.5 - 0.5 * np.cos(2 * np.pi * max(0, t - 9) / 84)))
            lean = past[0] * ring
            soft = min(1, (t + 4) / 16)
            phase = 2 * np.pi * t / 46
            if cel in LAUGH[who]:
                rise = -past[1] * ring + (1 if k % 4 < 2 else 0) * (1 if t > 2 else 0) - (1 if k % 16 > 12 else 0)
        nod = rise
        # the cloth hangs from the shoulders: it goes where they go, and its hem comes after
        g = np.clip((knee - y) / (knee - chest), 0, 1)
        c_wave = np.sin(phase - np.hypot(x - at['collar'][0], y - at['collar'][1]) / 13)
        p_wave = np.sin(phase - d / 9)
        if air:
            # up: pressed down; over the top it floats, and it flies up as he comes down
            lift = {5: lambda q: 3 - 2 * q, 6: lambda q: 1 - 5 * q, 7: lambda q: -4 - 4 * q}[cel[1]](k / max(1, count - 1)) if who == 'driver' else 1 - 3 * k / max(1, count - 1)
        else:
            lift = 0
        dx = lean * g + far * (lag[0] * swing + 2.7 * soft * c_wave * (1 if who == 'driver' else side) + (-0.35 * lift * side if air else 0))
        dy = -rise * g + far * (lag[1] * swing + 1.5 * soft * np.sin(phase - y / 13 + 1) + lift)
        cape_k = carried(cape, dx, dy) if cape.any() else cape
        # (the boss's locks are thin: they would come apart)
        much = 1 if who == 'driver' else 0.45
        tx = lean + much * tip * (0.9 * lag[0] * swing + 2.1 * soft * p_wave)
        ty = -nod + much * tip * (0.8 * lag[1] * swing + 2.3 * soft * p_wave + 0.6 * lift)
        tuft_k = carried(tuft, tx, ty) if tuft.any() else tuft
        cel_k = crisp(over(cape_k, tuft_k, rows(body, rise, lean, knee, chest)))
        lab, n = nd.label(cel_k[..., 3] > 0, np.ones((3, 3)))
        for i, size in enumerate(nd.sum(cel_k[..., 3] > 0, lab, range(1, n + 1)), 1):
            if size < 40:
                cel_k[lab == i] = 0
        out.append(cel_k)
    return out


def main():
    look_at = sys.argv[1] if len(sys.argv) > 1 else None
    places = {}
    for who in ('driver', 'rival'):
        if look_at and len(sys.argv) > 2 and sys.argv[2] != who:
            continue
        art, shape = drawings(who)
        plan = {cel: (-(-frames // STEP), before) for cel, (frames, before) in holds(who).items()}
        plan['watch', 8] = (READY, ('watch', 7))
        wanted = sys.argv[3:]
        runs = {}
        for cel, (count, before) in sorted(plan.items()):
            if wanted and f'{cel[0]}_{cel[1]}' not in wanted:
                continue
            runs[cel] = alive(who, cel, art[cel], art.get(before), count)
        if look_at:
            lines = []
            for cel, run in runs.items():
                line = Image.new('RGB', (122 * 14, 158), (70, 76, 100))
                for i, a in enumerate([art[cel]] + run[:13]):
                    im = Image.fromarray(a).crop((30 if who == 'driver' else 12, 48, 152 if who == 'driver' else 134, 206))
                    line.paste(im, (i * 122, 0), im)
                lines.append(line)
            page = Image.new('RGB', (122 * 14, 158 * len(lines)))
            for i, line in enumerate(lines):
                page.paste(line, (0, i * 158))
            page.save(look_at if len(sys.argv) > 2 else look_at.replace('.png', f'_{who}.png'))
            print(who, [f'{c[0]}_{c[1]}x{len(r)}' for c, r in runs.items()], sum(map(len, runs.values())), page.size)
            continue
        cels, clips = [], {}
        seen = {}
        for cel, run in runs.items():
            index = []
            for a in run:
                key = a.tobytes()
                if key not in seen:
                    seen[key] = len(cels)
                    ys, xs = np.nonzero(a[..., 3])
                    cels.append((a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], int(xs.min()), int(ys.min())))
                index.append(seen[key])
            clips[f'{cel[0]}_{cel[1]}'] = index
        spots, px, py, row, wide = {}, 0, 0, 0, 0
        for i in sorted(range(len(cels)), key=lambda i: -cels[i][0].shape[0]):
            ch, cw = cels[i][0].shape[:2]
            if px + cw > 2046:
                px, py, row = 0, py + row + 1, 0
            spots[i] = (px, py)
            px, row = px + cw + 1, max(row, ch)
            wide = max(wide, px - 1)
        sheet = Image.new('RGBA', (wide, py + row))
        frames = {}
        size = shape['sourceSize']
        for i, (a, x0, y0) in enumerate(cels):
            ch, cw = a.shape[:2]
            sheet.paste(Image.fromarray(a), spots[i])
            frames[f'{who}_flow_{i:03d}'] = {**shape, 'frame': {'x': spots[i][0], 'y': spots[i][1], 'w': cw, 'h': ch}, 'trimmed': True,
                                             'spriteSourceSize': {'x': x0, 'y': y0, 'w': cw, 'h': ch}, 'sourceSize': size}
        meta = {'frames': frames, 'meta': {'image': f'{who}_flow.webp', 'format': 'RGBA8888', 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1', 'artFactor': 1, 'source': 'design/build_cast_flow.py'}}
        replaced(ART / f'{who}_flow.webp', lambda p: sheet.save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True))
        replaced(ART / f'{who}_flow.json', lambda p: p.write_text(json.dumps(meta, separators=(',', ':')), 'utf-8'))
        places[who] = clips
        print(who, len(clips), 'holds', len(cels), 'drawings', sheet.size, (ART / f'{who}_flow.webp').stat().st_size // 1024, 'KB')
    if not look_at:
        text = json.dumps({'step': STEP, **places}, separators=(',', ':'))
        replaced(APP / 'src/game/castFlow.json', lambda p: p.write_text(text + '\n', 'utf-8'))


if __name__ == '__main__':
    main()
