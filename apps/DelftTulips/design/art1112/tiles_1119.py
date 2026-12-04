"""
Review fix 2026-11-19 (rejected 4.0/9, "Low quality assets", "board/symbol animations"): on the board the subject
was only about half the tile - a thick carved frame round a small window, thirty times over - so the board read as
a field of brown boxes (new-games/delft-tulips/qa-1119-review/診斷_1119.jpg ①). Stone picked "重排＋開生圖單":
rebuild the tiles from the art we have now (thinner frame, subject ~0.9 of the window, lows brighter), and replace
the lows when the redraw order (art/2026-11-19-review-fix/lows) comes back.

Same 512x462 tile and layer order as high_tiles.py / low_tiles.py, so the game's sizes, the win frame and the
frame-act export (export_game_frames.py, which imports high_layout() from here) all keep working:
  thin frame  the delivered frame shrunk by KEEP and nine-sliced back to the same outer size: the carved border is
              KEEP as thick, the corner frets keep their drawing, the window grows
  highs       tier plate -> subject shadow -> thin frame -> subject at SUBJECT of the window
  lows        the dark basalt window is cut out of the low frame and a warm stone plate goes under it (lighter
              than the highs' saturated plates so the tiers still read apart); the glyph gets local contrast and
              lift, then sits at SUBJECT of the window

  /Applications/anaconda3/bin/python3 design/art1112/tiles_1119.py --preview <dir>   tiles + a 6x5 board mock (old | new)
  /Applications/anaconda3/bin/python3 design/art1112/tiles_1119.py --final           writes h1-h4, l1-l5 into dragonSymbols
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_final_art as bfa  # noqa: E402
import high_tiles as ht  # noqa: E402
import low_tiles as lt  # noqa: E402

KEEP = 0.58          # border thickness kept
SUBJECT = 0.92       # subject's share of the window
TILE = (512, 462)
SIDE = 452
LOW_PLATE = {'centre': (196, 168, 128), 'edge': (118, 92, 62)}   # warm sandstone, lighter than the high plates


def thin(frame: Image.Image, keep=KEEP, corner=0.2) -> Image.Image:
    """same outer size, border `keep` as thick: shrink, then nine-slice back up (corners keep their drawing)"""
    small = bfa.scaled(frame, keep)
    return lt.nine(small, frame.size, c=round(small.width * corner))


def high_layout():
    """frame, hole and placement every high tile (and its frame-act drawings) uses"""
    frame, _ = bfa.crop_pad(bfa.clean(bfa.keyed('frame-high'), min_comp=400), pad=0)
    fs = SIDE / max(frame.size)
    fr = thin(bfa.scaled(frame, fs))
    l, t, r, b = bfa.hole_edges(fr)
    fx, fy = round((TILE[0] - fr.width) / 2), round((TILE[1] - fr.height) / 2)
    return dict(frame=fr, frame_at=(fx, fy), hole=(fx + l, fy + t, fx + r, fy + b))


def subject_box(obj_size, hole, share=SUBJECT):
    l, t, r, b = hole
    k = min((r - l) * share / obj_size[0], (b - t) * share / obj_size[1])
    w, h = max(1, round(obj_size[0] * k)), max(1, round(obj_size[1] * k))
    return k, (round((l + r) / 2 - w / 2), round((t + b) / 2 - h / 2)), (w, h)


def shadow_of(o: Image.Image, at, strength=0.55, blur=7, drop=5):
    sh = Image.new('RGBA', TILE, (0, 0, 0, 0))
    a = Image.new('L', TILE, 0); a.paste(o.getchannel('A').point(lambda v: int(v * strength)), (at[0], at[1] + drop))
    sh.putalpha(a)
    return sh.filter(ImageFilter.GaussianBlur(blur))


def highs():
    L = high_layout()
    l, t, r, b = L['hole']
    objects = {'h1': Image.open(bfa.STYLE / 'h1.png').convert('RGBA'), 'h2': bfa.keyed('h2-serpent'),
               'h3': bfa.keyed('h3-jaguar'), 'h4': bfa.keyed('h4-mirror')}
    out = {}
    for name, obj in objects.items():
        tier = ht.TIERS[name]
        obj, _ = bfa.crop_pad(bfa.clean(obj, min_comp=400), pad=0)
        k, at, _ = subject_box(obj.size, L['hole'])
        o = bfa.scaled(obj, k)
        tile = Image.new('RGBA', TILE, (0, 0, 0, 0))
        tile.alpha_composite(ht.plate(TILE, (l - 2, t - 2, r + 2, b + 2), tier['centre'], tier['edge']))
        tile.alpha_composite(shadow_of(o, at))
        tile.alpha_composite(L['frame'], L['frame_at'])
        tile.alpha_composite(o, at)
        out[name] = tile
    return out


def lift_glyph(g: Image.Image) -> Image.Image:
    """local contrast on the carving (CLAHE on L) and a lift, colour kept"""
    a = np.array(g)
    lab = cv2.cvtColor(np.ascontiguousarray(a[..., :3]), cv2.COLOR_RGB2LAB)
    lab[..., 0] = cv2.createCLAHE(clipLimit=2.4, tileGridSize=(6, 6)).apply(lab[..., 0])
    lab = lab.astype(np.float32)
    lab[..., 0] = np.clip(lab[..., 0] * 1.06 + 10, 0, 255)
    lab[..., 1:] = 128 + (lab[..., 1:] - 128) * 1.12            # a touch more colour
    rgb = cv2.cvtColor(lab.clip(0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
    return Image.fromarray(np.dstack([rgb, a[..., 3]]))


def lows():
    high, _ = bfa.crop_pad(bfa.clean(bfa.keyed('frame-high'), min_comp=400), pad=0)
    fs = SIDE / max(high.size)
    hw, hh = round(high.width * fs), round(high.height * fs)
    low, _ = bfa.crop_pad(lt.key_magenta(Image.open(lt.ORDER / f"frame-low-{lt.PICK['frame-low']}.png")), pad=0)
    low = bfa.scaled(low, hw / low.width)
    low = lt.nine(low, (hw, hh), c=round(hw * 0.2))
    l0, t0, r0, b0 = lt.window_box(low)
    # cut the dark window out (a rounded rect a little inside its painted edge), then thin the frame
    cut = Image.new('L', low.size, 0)
    ImageDraw.Draw(cut).rounded_rectangle([l0 + 3, t0 + 3, r0 - 3, b0 - 3], radius=10, fill=255)
    a = np.array(low.getchannel('A')).astype(np.float32) * (1 - np.array(cut.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255)
    low.putalpha(Image.fromarray(a.astype(np.uint8)))
    low = thin(low)
    fx, fy = round((TILE[0] - hw) / 2), round((TILE[1] - hh) / 2)
    # the window of the thinned frame: walk the alpha from the centre
    l, t, r, b = bfa.hole_edges(low, thr=200)
    hole = (fx + l, fy + t, fx + r, fy + b)
    out = {}
    for n in range(1, 6):
        g, _ = bfa.crop_pad(Image.open(lt.GLYPHS / f'l{n}.png').convert('RGBA'), pad=0)
        g = lift_glyph(g)
        k, at, _ = subject_box(g.size, hole)
        g = bfa.scaled(g, k)
        tile = Image.new('RGBA', TILE, (0, 0, 0, 0))
        tile.alpha_composite(ht.plate(TILE, (hole[0] - 4, hole[1] - 4, hole[2] + 4, hole[3] + 4), LOW_PLATE['centre'], LOW_PLATE['edge']))
        tile.alpha_composite(shadow_of(g, at, strength=0.6, blur=6))
        tile.alpha_composite(low, (fx, fy))
        tile.alpha_composite(g, at)
        out[f'l{n}'] = tile
    return out


BOARD = ['h1 l1 h3 l4 l2 h4', 'l2 h2 l5 h1 l3 l1', 'l3 l4 h3 l2 h2 l5', 'h4 l1 l2 s l5 h3', 'l5 h2 l3 l4 h1 l2']


def mock(tiles: dict, well: Image.Image, cell=140) -> Image.Image:
    W, H = cell * 6, cell * 5
    board = well.convert('RGBA').resize((W, H), Image.LANCZOS)
    for y, row in enumerate(BOARD):
        for x, name in enumerate(row.split()):
            im = tiles[name]
            w = round(cell * (1.05 if name == 's' else 0.95)); h = round(w * im.height / im.width)
            im = im.resize((w, h), Image.LANCZOS)
            board.alpha_composite(im, (x * cell + (cell - w) // 2, y * cell + (cell - h) // 2))
    return board.convert('RGB')


if __name__ == '__main__':
    new = {**highs(), **lows()}
    if '--final' in sys.argv:
        for k, im in new.items():
            bfa.save(im, bfa.SYM / f'{k}.png'); print('wrote', k)
    else:
        out = Path(sys.argv[sys.argv.index('--preview') + 1]); out.mkdir(parents=True, exist_ok=True)
        for k, im in new.items():
            im.save(out / f'{k}.png')
        old = {n: Image.open(bfa.SYM / f'{n}.png').convert('RGBA') for n in ['h1', 'h2', 'h3', 'h4', 'l1', 'l2', 'l3', 'l4', 'l5', 's']}
        new['s'] = old['s']
        well = Image.open(bfa.APP / 'static/assets/sprites/dragonArt/well_mg.jpg')
        a, b = mock(old, well), mock(new, well)
        sheet = Image.new('RGB', (a.width * 2 + 20, a.height), (24, 24, 28)); sheet.paste(a, (0, 0)); sheet.paste(b, (a.width + 20, 0))
        sheet.save(out / 'board_old_vs_new.jpg', quality=88)
        print('preview in', out)
