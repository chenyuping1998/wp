"""Symbol colour check: dominant hue, saturated share and brightness of every chosen symbol still.
Two symbols with the same dominant hue need clearly different silhouettes, or one gets regenerated.

    python design/check_symbol_colors.py            (reads PICKS from write_minerail_art_sheets.py)
    python design/check_symbol_colors.py KILL=batch6/KILL-still-a.png   (try a candidate in place of the pick)
"""
import colorsys
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from write_minerail_art_sheets import PICKS, SYMBOLS  # noqa: E402

CELS = Path(__file__).resolve().parents[4] / 'proposals/MineRail礦車矮人/cels'


def measure(path):
    a = np.asarray(Image.open(path).convert('RGB').resize((120, 120))) / 255.
    mag = (a[..., 0] > .7) & (a[..., 1] < .4) & (a[..., 2] > .7)
    hsv = np.array([colorsys.rgb_to_hsv(*p) for p in a[~mag]])
    sat = hsv[:, 1] > .35
    if sat.mean() < .5:  # mostly white, grey or black (H5 enamel: only the cap is saturated)
        return 'neutral', sat.mean(), hsv[:, 2].mean()
    hist = np.histogram(hsv[sat, 0] * 360, bins=12, range=(0, 360))[0]
    return int(hist.argmax() * 30), sat.mean(), hsv[:, 2].mean()


def main(over):
    picks = {c: PICKS[c] for c, *_ in SYMBOLS if c in PICKS}
    picks.update(dict(a.split('=') for a in over))
    seen = {}
    for code, f in picks.items():
        hue, sat, val = measure(CELS / f)
        key = hue if hue != 'neutral' else ('dark' if val < .45 else 'light')
        seen.setdefault(key, []).append(code)
        tag = f'{hue}-{hue + 30}°' if hue != 'neutral' else f'無彩 {key}'
        print(f'{code:5} {tag:>10}  彩度 {sat:4.0%}  亮度 {val:.2f}  {f}')
    print()
    for k, codes in seen.items():
        if len(codes) > 1:
            print(f'同色群 {k}: {" ".join(codes)}  → 這幾張要靠輪廓分，太像就重生')


if __name__ == '__main__':
    main(sys.argv[1:])
