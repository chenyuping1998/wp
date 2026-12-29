#!/usr/bin/env python3
"""把一個資料夾的截圖拼成「原尺寸、不縮小」的總覽圖（2026-12-14，Stone 選「要，拼總覽」）。

    contact_sheet.py <截圖資料夾> <輸出資料夾> [--glob '*.png'] [--max-side 1568] [--max-px 1150000]

為什麼：一輪驗包要讀三十幾張截圖，一張一張讀很慢。每張總覽只放「拼起來仍不會被看圖縮小」的張數：
長邊 ≤ 1568 px、總像素 ≤ 約 115 萬（Claude 看圖的上限；超過就會被縮小，等於不是 1:1）。所以
1000×452 兩張一組、390×844 三張一組；1440×900、手機 3 倍截圖一張就到上限，不另存，直接列原檔。每格上方印原始檔名，
原始單張不動（要放大或細看時打開單張）。同尺寸的放一起，順序照檔名。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

GAP, LABEL = 6, 18


def font():
    for p in ("/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/Helvetica.ttc"):
        try:
            return ImageFont.truetype(p, 14)
        except OSError:
            pass
    return ImageFont.load_default()


def layout(w: int, h: int, max_side: int, max_px: int) -> tuple[int, int]:
    """每張總覽幾欄幾列：長邊與總像素都不超過上限；一張就超過的回 (1, 1)。"""
    cols = max(1, (max_side + GAP) // (w + GAP))
    rows = max(1, (max_side + GAP) // (h + LABEL + GAP))
    area = lambda c, r: (c * (w + GAP) - GAP) * (r * (h + LABEL + GAP) - GAP)  # noqa: E731
    while rows > 1 and area(cols, rows) > max_px:
        rows -= 1
    while cols > 1 and area(cols, rows) > max_px:
        cols -= 1
    return cols, rows


def build(src: Path, out: Path, pattern: str = "*.png", max_side: int = 1568, max_px: int = 1_150_000,
          prefix: str = "sheet") -> list[Path]:
    files = sorted(p for p in src.glob(pattern) if p.is_file())
    groups: dict[tuple[int, int], list[Path]] = {}
    for f in files:
        try:
            with Image.open(f) as im:
                groups.setdefault(im.size, []).append(f)
        except OSError:
            print(f"讀不到 {f}", file=sys.stderr)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob(f"{prefix}_*.png"):
        old.unlink()  # 同一個輸出資料夾重跑：舊總覽換掉（house-rules H7）
    fnt, made, n = font(), [], 0
    for (w, h), group in groups.items():
        cols, rows = layout(w, h, max_side, max_px)
        per = cols * rows
        if per == 1:
            made += group  # 一格就滿（1440×900、手機 3 倍截圖）：不另存一份，直接列原檔
            continue
        for i in range(0, len(group), per):
            chunk = group[i:i + per]
            c = min(cols, len(chunk))
            r = (len(chunk) + c - 1) // c
            sheet = Image.new("RGB", (c * (w + GAP) - GAP, r * (h + LABEL + GAP) - GAP), (40, 40, 40))
            d = ImageDraw.Draw(sheet)
            for j, f in enumerate(chunk):
                x, y = (j % c) * (w + GAP), (j // c) * (h + LABEL + GAP)
                d.text((x + 2, y + 1), f.name, fill=(255, 255, 255), font=fnt)
                with Image.open(f) as im:
                    sheet.paste(im.convert("RGB"), (x, y + LABEL))
            n += 1
            p = out / f"{prefix}_{n:02d}_{w}x{h}.png"
            sheet.save(p)
            made.append(p)
    return made


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--glob", default="*.png")
    ap.add_argument("--max-side", type=int, default=1568)
    ap.add_argument("--max-px", type=int, default=1_150_000)
    ap.add_argument("--prefix", default="sheet")
    a = ap.parse_args()
    made = build(a.src, a.out, a.glob, a.max_side, a.max_px, a.prefix)
    n_in = len(list(a.src.glob(a.glob)))
    print(f"{n_in} 張 → {len(made)} 張要看（總覽在 {a.out}，一張就滿的列原檔）")
    return 0 if made or not n_in else 1


if __name__ == "__main__":
    sys.exit(main())
