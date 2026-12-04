"""Cut the four real game recordings around the recorded impact event."""
import json
from pathlib import Path
import subprocess as sp

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FFMPEG = Path.home() / ".local/bin/ffmpeg"
FONT = "/System/Library/Fonts/PingFang.ttc"
W, H = 1280, 720
WORK = HERE / "comparison"
WORK.mkdir(exist_ok=True)
FINAL = HERE / "催眠猴-百倍懷錶特效試片.mp4"
ENCODE = ["-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2"]


def run(*args):
    sp.run([str(FFMPEG), "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def segment(size, slow):
    mobile = size == "390x844"
    w, h = (280, 606) if mobile else (612, 382)
    xs = (344, 656) if mobile else (18, 650)
    y = 105
    key = f"{size}-{'slow' if slow else 'normal'}"
    duration = 2.8 if slow else 4.8
    before = .18 if slow else 2.65
    speed = .4 if slow else 1.0
    plate = Image.new("RGB", (W, H), "#1c1524")
    pen = ImageDraw.Draw(plate)

    def label(x, y, text, pt, color="#f8edde"):
        pen.text((x, y), text, font=ImageFont.truetype(FONT, pt), fill=color)

    label(22, 16, "催眠猴｜100× 懷錶落地", 29)
    mode = "手機直式" if mobile else "桌機"
    speed_name = "0.4 倍速" if slow else "原速"
    right = f"第 17441 局　·　{mode}　·　{speed_name}"
    font = ImageFont.truetype(FONT, 17)
    label(W - 22 - pen.textlength(right, font=font), 25, right, 17, "#d7c6bc")
    for x, title, accent in zip(xs, ("v26 現版", "Effekseer 試版"), ("#e7c690", "#d7a3ff")):
        pen.rectangle((x - 1, y - 1, x + w, y + h), outline=accent)
        label(x, 72, title, 21, accent)
    if not mobile:
        label(18, 497, "懷錶落點放大", 15, "#d7c6bc")
        for x in xs:
            pen.rectangle((x - 1, 520, x + 362, 705), outline="#634d64")

    png = WORK / f"{key}.png"
    plate.save(png)
    args = ["-loop", "1", "-framerate", "30", "-i", png]
    for variant in ("control", "trial"):
        directory = HERE / "recordings" / variant / size
        report = json.loads((directory / "report.json").read_text())
        strike = report["strikes"][0]["ms"] / 1000
        args.extend(["-ss", f"{strike - before:.5f}", "-i", directory / "actual.webm"])

    filters = []
    for index in range(2):
        n = index + 1
        take = f"trim=duration={duration * speed + .05},setpts=(PTS-STARTPTS)/{speed},fps=30"
        if mobile:
            filters.append(f"[{n}:v]{take},scale={w}:{h}:flags=lanczos,setsar=1[v{n}]")
        else:
            filters.append(f"[{n}:v]{take},split[full{n}][detail{n}]")
            filters.append(f"[full{n}]scale={w}:{h}:flags=lanczos,setsar=1[v{n}]")
            filters.append(f"[detail{n}]crop=352:176:515:74,scale=360:180:flags=lanczos,setsar=1[d{n}]")
    filters.extend([f"[0:v][v1]overlay={xs[0]}:{y}[left]",
                    f"[left][v2]overlay={xs[1]}:{y}" + ("[out]" if mobile else "[pair]")])
    if not mobile:
        filters.extend([f"[pair][d1]overlay={xs[0]}:522[detail]",
                        f"[detail][d2]overlay={xs[1]}:522[out]"])
    audio = "volume=1" if not slow else "atempo=0.5,atempo=0.8,volume=0.7"
    filters.append(f"[2:a]asetpts=PTS-STARTPTS,{audio},afade=t=in:st=0:d=0.06,afade=t=out:st={duration-.10:.2f}:d=0.10[a]")
    path = WORK / f"{key}.mp4"
    run(*args, "-filter_complex", ";".join(filters), "-map", "[out]", "-map", "[a]",
        "-t", duration, *ENCODE, path)
    return path


def main():
    files = [segment(size, slow) for size in ("1280x800", "390x844") for slow in (False, True)]
    listing = WORK / "concat.txt"
    listing.write_text("".join(f"file '{file.name}'\n" for file in files))
    run("-f", "concat", "-safe", 0, "-i", listing, "-c", "copy", "-movflags", "+faststart", FINAL)
    print(FINAL)


if __name__ == "__main__":
    main()
