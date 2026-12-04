#!/Applications/anaconda3/bin/python3
"""Cut a recorded run (record_clip.mjs) into an X clip plus a review sheet (house-rules G9).

  # 1 s contact sheet of the whole run, to find the beat
  cut_clip.py run/ --overview                      -> run/overview.jpg

  # the clip: frames t0..t1 (seconds since rec) at their real timing, last frame held
  cut_clip.py run/ --t0 24.0 --t1 36.98 --hold 0.6 \
      --out docs/x-posts/<Game>/clip.mp4 --sheet docs/x-posts/<Game>/sheet.jpg

  # two moments of the SAME round joined by a hard cut (e.g. the feature, then the final win screen)
  cut_clip.py run/ --seg 3.2-15.4 --seg 24.7-25.6 --hold 0.8 --out ... --sheet ...

Encoding: real per-frame durations (concat demuxer) -> 30 fps, H.264 crf 18, yuv420p, faststart,
no audio. The sheet shows one frame every 0.5 s of the clip with its time, for acceptance.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def grid(items: list[tuple[Path, str]], out: Path, cols: int, thumb_w: int) -> None:
    first = Image.open(items[0][0])
    th = round(first.height * thumb_w / first.width)
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb_w, rows * (th + 22)), (24, 24, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 15)
    except OSError:
        font = ImageFont.load_default()
    for k, (p, label) in enumerate(items):
        x, y = (k % cols) * thumb_w, (k // cols) * (th + 22)
        sheet.paste(Image.open(p).convert("RGB").resize((thumb_w, th), Image.LANCZOS), (x, y + 22))
        draw.text((x + 6, y + 3), label, fill=(240, 240, 240), font=font)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=88)
    print(f"wrote {out} ({len(items)} frames)")


def at(frames: list[tuple[str, int]], ms: float) -> int:
    best = 0
    for i, (_, t) in enumerate(frames):
        if t <= ms:
            best = i
        else:
            break
    return best


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    ap.add_argument("--overview", action="store_true")
    ap.add_argument("--step", type=float, default=1.0, help="overview spacing in s")
    ap.add_argument("--t0", type=float)
    ap.add_argument("--t1", type=float)
    ap.add_argument("--seg", action="append", default=[], help="A-B in seconds; repeat for a hard cut between moments of the same round")
    ap.add_argument("--hold", type=float, default=0.6)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--sheet", type=Path)
    a = ap.parse_args()

    frames = [(f, int(t)) for f, t in json.loads((a.run / "frames.json").read_text())]
    if a.overview:
        end = frames[-1][1]
        picks, ms = [], 0.0
        while ms <= end:
            i = at(frames, ms)
            picks.append((a.run / frames[i][0], f"{ms / 1000:6.1f}s"))
            ms += a.step * 1000
        grid(picks, a.run / "overview.jpg", 8, 240)
        return 0

    segs = [tuple(float(x) for x in sg.split("-")) for sg in a.seg]
    if a.t0 is not None and a.t1 is not None:
        segs.insert(0, (a.t0, a.t1))
    if not segs or not a.out:
        ap.error("--t0/--t1 (or one or more --seg A-B) and --out are needed for a clip")
    # each segment keeps its real frame timing; segments are joined with a hard cut; the last frame is held
    clip: list[tuple[str, float, float]] = []  # (file, duration s, source time s)
    for n, (s0, s1) in enumerate(segs):
        i0, i1 = at(frames, s0 * 1000), at(frames, s1 * 1000)
        seg = frames[i0 : i1 + 1]
        for k, (f, t) in enumerate(seg):
            if k + 1 < len(seg):
                dur = (seg[k + 1][1] - t) / 1000
            else:
                dur = a.hold if n == len(segs) - 1 else 1 / 30
            clip.append((f, max(dur, 0.001), t / 1000))
    total = sum(d for _, d, _ in clip)
    with tempfile.TemporaryDirectory() as tmp:
        lst = Path(tmp) / "list.txt"
        lines = []
        for f, d, _ in clip:
            lines += [f"file '{(a.run / f).resolve()}'", f"duration {d:.4f}"]
        lines.append(f"file '{(a.run / clip[-1][0]).resolve()}'")
        lst.write_text("\n".join(lines) + "\n")
        a.out.parent.mkdir(parents=True, exist_ok=True)
        # -t: the concat demuxer shows the trailing duplicate for another `hold`; cut at the intended length
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-t", f"{total:.3f}",
                        "-vf", "fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p", "-c:v", "libx264",
                        "-crf", "18", "-preset", "slow", "-movflags", "+faststart", "-an", str(a.out)], check=True)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height",
                            "-of", "csv=p=0", str(a.out)], capture_output=True, text=True).stdout.split()
    print(f"wrote {a.out}: {' '.join(probe)} ({len(clip)} source frames, segments {segs}, hold {a.hold} s)")

    if a.sheet:
        picks, acc, nxt = [], 0.0, 0.0
        for f, d, src in clip:
            if acc >= nxt - 1e-6:
                picks.append((a.run / f, f"{acc:5.1f}s (src {src:.1f})"))
                nxt += 0.5
            acc += d
        grid(picks, a.sheet, 6, 320)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
