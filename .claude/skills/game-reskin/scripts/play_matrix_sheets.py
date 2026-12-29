#!/usr/bin/env python3
"""play_matrix.mjs 的收尾：總覽圖＋整張單色檢查（2026-12-15）。

    play_matrix_sheets.py <play_matrix 的 --out 資料夾> [--picks 24]

- 截圖（<out>/shots/*.png）：交給 contact_sheet.build 拼「原尺寸、不縮小」的總覽（house-rules G6b），1440×900 一張就滿的列原檔。
- 每段片子（<out>/<size>/<scene>/，慢動作 frames.json 或即時 index.json）：平均挑約 --picks 格，縮小拼成一張有時間標籤的
  總覽（sheets/film_<size>_<scene>.jpg，長邊 ≤ 1568、≤ 115 萬像素）。**這張是縮圖，只拿來找要看哪一格**；1:1 看原始格。
- 整張同一色（遊戲沒畫出來；Rosetta 下整頁黑）：截圖有一張就列出；片子一半以上的格是單色才列（轉場黑一下是正常的）。
寫 <out>/sheets/index.json：{"sheets": [...], "blank": [...]}，play_matrix.mjs 讀它（blank 會讓整輪 exit 1）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contact_sheet  # noqa: E402

MAX_SIDE, MAX_PX, LABEL, GAP = 1568, 1_150_000, 16, 4


def flat(p: Path) -> bool:
    try:
        with Image.open(p) as im:
            im.draft("RGB", (im.width // 8 or 1, im.height // 8 or 1))  # JPEG: decode at 1/8, enough for "one colour"
            return all(hi - lo <= 2 for lo, hi in im.convert("RGB").getextrema())
    except OSError:
        return True


def frames_of(d: Path) -> list[tuple[int, Path]]:
    if (d / "frames.json").exists():
        fr = json.loads((d / "frames.json").read_text())["frames"]
        return [(f["gameMs"], d / f["name"]) for f in fr if (d / f["name"]).exists()]
    if (d / "index.json").exists():
        out = []
        for ms in json.loads((d / "index.json").read_text()):
            p = d / f"f_{ms:06d}.jpg"
            if p.exists():
                out.append((ms, p))
        return out
    return []


def film_sheet(d: Path, frames: list[tuple[int, Path]], dest: Path, picks: int) -> Path | None:
    if not frames:
        return None
    n = min(picks, len(frames))
    chosen = [frames[round(i * (len(frames) - 1) / max(1, n - 1))] for i in range(n)]
    with Image.open(chosen[0][1]) as im:
        w, h = im.size
    cols = max(1, min(n, 6))
    rows = (n + cols - 1) // cols
    scale = min(1.0, (MAX_SIDE - GAP * (cols - 1)) / (cols * w))
    while True:
        tw, th = max(1, int(w * scale)), max(1, int(h * scale))
        W, H = cols * tw + GAP * (cols - 1), rows * (th + LABEL) + GAP * (rows - 1)
        if W * H <= MAX_PX and max(W, H) <= MAX_SIDE:
            break
        scale *= 0.95
    sheet = Image.new("RGB", (W, H), (40, 40, 40))
    dr = ImageDraw.Draw(sheet)
    fnt = contact_sheet.font()
    for i, (ms, p) in enumerate(chosen):
        x, y = (i % cols) * (tw + GAP), (i // cols) * (th + LABEL + GAP)
        with Image.open(p) as im:
            sheet.paste(im.convert("RGB").resize((tw, th), Image.LANCZOS), (x, y + LABEL))
        dr.text((x + 2, y + 1), f"{ms} ms", fill=(255, 255, 255), font=fnt)
    sheet.save(dest, quality=88)
    return dest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--picks", type=int, default=24)
    a = ap.parse_args()
    out = a.out.resolve()
    sheets_dir = out / "sheets"
    sheets_dir.mkdir(parents=True, exist_ok=True)
    for old in sheets_dir.glob("film_*.jpg"):
        old.unlink()  # 重跑換掉舊的（H7）
    sheets: list[str] = []
    blank: list[str] = []
    shots = out / "shots"
    if shots.is_dir():
        sheets += [str(p) for p in contact_sheet.build(shots, sheets_dir, prefix="shots")]
        blank += [f"shots/{p.name}" for p in sorted(shots.glob("*.png")) if flat(p)]
    for size_dir in sorted(p for p in out.iterdir() if p.is_dir() and "x" in p.name and p.name.split("x")[0].isdigit()):
        for d in sorted(p for p in size_dir.iterdir() if p.is_dir()):
            frames = frames_of(d)
            if not frames:
                continue
            n_flat = sum(flat(p) for _, p in frames)
            if n_flat * 2 > len(frames):
                blank.append(f"{size_dir.name}/{d.name}（{n_flat}/{len(frames)} 格單色）")
            s = film_sheet(d, frames, sheets_dir / f"film_{size_dir.name}_{d.name}.jpg", a.picks)
            if s:
                sheets.append(str(s))
    (sheets_dir / "index.json").write_text(json.dumps({"sheets": sheets, "blank": blank}, ensure_ascii=False, indent=1))
    print(f"總覽 {len(sheets)} 張（{sheets_dir}）；單色 {len(blank)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
