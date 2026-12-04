"""Aurum Tower logo (Stake review 2026-11-17: "Wild Alchemy" title already exists).

Keeps the delivered Wild Alchemy logo's flask, leaves, curls and rails exactly,
clears the baked-in "WILD ALCHEMY" lettering and sets "AURUM TOWER" in the same
treatment: two-tone gold (light upper, deeper lower band) with a thick dark-brown
ink outline, standing on the bottom rail like the old letters did.

  /Applications/anaconda3/bin/python3 design/logo_aurum/build_logo_aurum.py [--font NAME] [--out PATH]
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
SRC = HERE / 'logo_wild_alchemy_original.png'
DST = APP / 'static/assets/sprites/wildAlchemyScene/brand/logo.png'

FONTS = {
    'superclarendon': ('/System/Library/Fonts/Supplemental/SuperClarendon.ttc', 3),  # Black
    'rockwell': ('/System/Library/Fonts/Supplemental/Rockwell.ttc', 2),
    'copperplate': ('/System/Library/Fonts/Supplemental/Copperplate.ttc', 2),
}

INK = (63, 34, 5)
GOLD_HI = (240, 176, 60)
GOLD_LO = (216, 146, 38)
LINE_Y0, LINE_Y1 = 327, 575          # the old lettering's band; the top rail's ink ends at 326
TEXT_TOP, TEXT_BOTTOM = 318, 586     # new letters incl. outline; bottom overlaps the rail seam
OUTLINE = 13


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--font', default='rockwell')
    ap.add_argument('--index', type=int)
    ap.add_argument('--text', default='AURUM TOWER')
    ap.add_argument('--width', type=int, default=1760)
    ap.add_argument('--out', default=str(DST))
    a = ap.parse_args()

    src = Image.open(SRC).convert('RGBA')
    W, H = src.size
    arr = np.array(src)
    # 1. clear the old lettering band, and the old W/Y feet hanging outside the rail
    arr[LINE_Y0:LINE_Y1, :, 3] = 0
    top = np.where(arr[300, :, 3] > 128)[0]
    t0, t1 = top.min() - 4, top.max() + 4
    arr[296:LINE_Y0, :t0, 3] = 0       # old W / Y tops outside the top rail
    arr[296:LINE_Y0, t1:, 3] = 0
    rail = arr[600, :, 3] > 128
    xs = np.where(rail)[0]
    r0, r1 = xs.min() - 6, xs.max() + 6
    arr[LINE_Y1:592, :r0, 3] = 0
    arr[LINE_Y1:592, r1:, 3] = 0
    base = Image.fromarray(arr)

    # 2. lettering mask at a big size, then fitted into the band
    path, idx = FONTS[a.font]
    font = ImageFont.truetype(path, 400, index=a.index if a.index is not None else idx)
    l, t, r, b = font.getbbox(a.text)
    m = Image.new('L', (r - l + 40, b - t + 40), 0)
    ImageDraw.Draw(m).text((20 - l, 20 - t), a.text, font=font, fill=255)
    m = m.crop(m.getbbox())
    th = TEXT_BOTTOM - TEXT_TOP - 2 * OUTLINE
    tw = min(a.width - 2 * OUTLINE, int(m.width * th / m.height))
    m = m.resize((tw, th), Image.LANCZOS)
    ox = (W - tw) // 2
    oy = TEXT_TOP + OUTLINE
    fill_mask = Image.new('L', (W, H), 0)
    fill_mask.paste(m, (ox, oy))
    outline_mask = fill_mask.filter(ImageFilter.MaxFilter(2 * OUTLINE + 1)).filter(ImageFilter.GaussianBlur(1.2))

    # 3. two-tone gold: light upper part, deeper band from 56 % down, soft step
    ys = np.arange(H)[:, None]
    k = np.clip((ys - (oy + th * 0.56)) / 6.0, 0, 1)
    gold = np.zeros((H, W, 4), np.uint8)
    for c in range(3):
        gold[..., c] = (GOLD_HI[c] * (1 - k) + GOLD_LO[c] * k).astype(np.uint8)
    gold[..., 3] = np.array(fill_mask)
    ink = Image.new('RGBA', (W, H), INK + (0,))
    ink.putalpha(outline_mask)

    out = base.copy()
    out.alpha_composite(ink)
    out.alpha_composite(Image.fromarray(gold))
    out.save(a.out)
    print('wrote', a.out, 'text box', ox, oy, tw, th)


if __name__ == '__main__':
    main()
