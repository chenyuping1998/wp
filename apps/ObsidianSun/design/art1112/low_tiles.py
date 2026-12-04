"""
Low-symbol tiles and the painted board well (submission check 2026-11-18: the five stone glyphs
floated frameless on a flat pale fill - the "frameless stickers on a flat board" Bounty Blade was
rejected for). Art order new-games/obsidian-sun/art/2026-11-18-low-frames-board, Claude's picks
frame-low-a, board-well-mg-a, board-well-fg-b.

  frame-low  magenta keyed, nine-sliced to the HIGH frame's outer size (corner frets untouched,
             bars shortened) so both tiers are the same tile on the board; the glyph sits in the
             dark basalt window at the highs' 86 % of the window. 512x462 like h1-h4.
  glyphs     the bare stones are kept in design/art1112/low_glyphs/ (source for re-runs) and the
             flower stone is also bigwin/coin.png (the big-win coin shower used mgL1).
  board well 16:9-ish deliveries cropped to the board's 6:5 and saved as dragonArt/well_mg.jpg /
             well_fg.jpg (drawn under the symbols by boardFrameScene).

  /Applications/anaconda3/bin/python3 design/art1112/low_tiles.py
"""
import shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_final_art as bfa  # noqa: E402

ORDER = Path('/Users/stone/stake-engine/new-games/obsidian-sun/art/2026-11-18-low-frames-board/delivery')
HERE = Path(__file__).resolve().parent
GLYPHS = HERE / 'low_glyphs'
ART = bfa.APP / 'static/assets/sprites/dragonArt'
PICK = {'frame-low': 'a', 'board-well-mg': 'a', 'board-well-fg': 'b'}


def key_magenta(im: Image.Image) -> Image.Image:
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mag = np.minimum(r, b) - g                     # high on magenta, ~0 on the warm stone
    alpha = np.clip(1 - (mag - 60) / 80, 0, 1)
    # despill: pull residual magenta out of the soft edge
    spill = np.clip(np.minimum(r, b) - g, 0, None) * (1 - alpha)
    a[..., 0] -= spill * 0.6; a[..., 2] -= spill * 0.8
    out = np.dstack([a.clip(0, 255), alpha * 255]).astype(np.uint8)
    im = Image.fromarray(out, 'RGBA')
    return bfa.clean(im, min_comp=400)


def nine(im: Image.Image, size, c: int) -> Image.Image:
    """nine-slice resize: the c-px corners keep their pixels, the bars and centre stretch"""
    W, H = im.size; w, h = size
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    xs = [(0, c, 0, c), (c, W - c, c, w - c), (W - c, W, w - c, w)]
    ys = [(0, c, 0, c), (c, H - c, c, h - c), (H - c, H, h - c, h)]
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in ys:
            piece = im.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.LANCZOS)
            out.paste(piece, (dx0, dy0))
    return out


def window_box(fr: Image.Image):
    """the dark basalt window inside the frame (luminance well below the stone)"""
    a = np.asarray(fr.convert('RGBA')).astype(np.float32)
    lum = (0.3 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2]) / 255
    dark = (lum < 0.42) & (a[..., 3] > 200)
    h, w = dark.shape
    def run(line, c):                              # the dark run through the centre only
        lo = hi = c
        while lo > 0 and line[lo - 1]: lo -= 1
        while hi < len(line) - 1 and line[hi + 1]: hi += 1
        return lo, hi
    x0, x1 = run(dark[h // 2, :], w // 2); y0, y1 = run(dark[:, w // 2], h // 2)
    return x0, y0, x1, y1


def tiles():
    high, _ = bfa.crop_pad(bfa.clean(bfa.keyed('frame-high'), min_comp=400), pad=0)
    side = 452
    fs = side / max(high.size)
    hw, hh = round(high.width * fs), round(high.height * fs)
    low, _ = bfa.crop_pad(key_magenta(Image.open(ORDER / f"frame-low-{PICK['frame-low']}.png")), pad=0)
    k = hw / low.width
    low = bfa.scaled(low, k)                       # same width as the high frame
    low = nine(low, (hw, hh), c=round(hw * 0.2))   # same height: corners kept, bars shortened
    l, t, r, b = window_box(low)
    GLYPHS.mkdir(exist_ok=True)
    out = {}
    for n in range(1, 6):
        src = GLYPHS / f'l{n}.png'
        if not src.exists():
            shutil.copyfile(bfa.SYM / f'l{n}.png', src)
        g, _ = bfa.crop_pad(Image.open(src).convert('RGBA'), pad=0)
        s = min((r - l) * 0.8 / g.width, (b - t) * 0.8 / g.height)
        g = bfa.scaled(g, s)
        tile = Image.new('RGBA', (512, 462), (0, 0, 0, 0))
        fx, fy = round((512 - hw) / 2), round((462 - hh) / 2)
        tile.alpha_composite(low, (fx, fy))
        ox, oy = round(fx + (l + r) / 2 - g.width / 2), round(fy + (t + b) / 2 - g.height / 2)
        sh = Image.new('RGBA', g.size, (0, 0, 0, 0)); sh.putalpha(g.getchannel('A').point(lambda v: int(v * 0.6)))
        shadow = Image.new('RGBA', (512, 462), (0, 0, 0, 0)); shadow.alpha_composite(sh, (ox, oy + 5))
        tile.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)))
        tile.alpha_composite(g, (ox, oy))
        out[f'l{n}'] = tile
    return out


def wells():
    for mode in ('mg', 'fg'):
        im = Image.open(ORDER / f"board-well-{mode}-{PICK[f'board-well-{mode}']}.png").convert('RGB')
        w, h = im.size
        tw = round(h * 6 / 5)                        # the board is 6:5
        if tw <= w:
            x = (w - tw) // 2; im = im.crop((x, 0, x + tw, h))
        else:
            th = round(w * 5 / 6); y = (h - th) // 2; im = im.crop((0, y, w, y + th))
        im = im.resize((1200, 1000), Image.LANCZOS)
        im.save(ART / f'well_{mode}.jpg', quality=86, optimize=True, progressive=True)
        L = np.asarray(im.convert('L')).astype(float) / 255
        print(f'well_{mode}.jpg mean L {L.mean():.2f} sd {L.std():.3f}')


if __name__ == '__main__':
    made = tiles()
    coin = ART / 'bigwin' / 'coin.png'
    if not coin.exists():
        shutil.copyfile(GLYPHS / 'l1.png', coin)
    if '--preview' in sys.argv:
        out = Path(sys.argv[sys.argv.index('--preview') + 1]); out.mkdir(parents=True, exist_ok=True)
        for k, im in made.items():
            im.save(out / f'{k}.png')
        print('preview in', out)
    else:
        for k, im in made.items():
            bfa.save(im, bfa.SYM / f'{k}.png')
            print('wrote', k)
        wells()
