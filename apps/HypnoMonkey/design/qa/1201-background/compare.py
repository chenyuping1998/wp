"""Cut matching 24fps before and after browser captures into a single review film."""
from pathlib import Path
import json
import subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
RECORDINGS = ROOT / 'recordings'
OUTPUT = ROOT / 'comparison'
OUTPUT.mkdir(exist_ok=True)
FONT = '/System/Library/Fonts/PingFang.ttc'
W, H = 1280, 840

def sources(size, scenario):
    return [RECORDINGS / release / size / scenario for release in ('before', 'after')]

def feature_start(report):
    return next(row['t'] for row in report['motion'] if row['mode'] == 1) / 1000

def watch_start(report):
    return report['mark'] / 1000 + 4.9

chapters = [
    ('1280x800', 'feature', '桌機｜主遊戲待機', 4.0, lambda report: .65),
    ('1280x800', 'feature', '桌機｜免費遊戲舞台', 5.5, lambda report: feature_start(report) + 1.5),
    ('1024x768', 'feature', '4:3｜免費遊戲舞台', 4.5, lambda report: feature_start(report) + 1.5),
    ('390x844', 'feature', '手機直式｜主遊戲待機', 4.0, lambda report: .65),
    ('390x844', 'feature', '手機直式｜免費遊戲舞台', 5.5, lambda report: feature_start(report) + 1.5),
    ('390x844', 'feature', '手機直式｜免費遊戲讀倍數', 5.0, lambda report: feature_start(report) + 20.5),
    ('1280x800', 'watch', '桌機｜百倍懷錶與結算', 6.0, watch_start),
]
plan = []
for index, (size, scenario, title, duration, start) in enumerate(chapters):
    width, height = map(int, size.split('x'))
    factor = min(620 / width, 726 / height)
    panel_w, panel_h = [2 * int(edge * factor / 2) for edge in (width, height)]
    left_x, right_x = (W - panel_w * 2 - 24) // 2, (W + 24) // 2
    top = 82 + (726 - panel_h) // 2
    plate = Image.new('RGB', (W, H), '#211829')
    draw = ImageDraw.Draw(plate)
    draw.text((26, 16), f'催眠猴背景動態｜{title}', font=ImageFont.truetype(FONT, 29), fill='#fff0d4')
    draw.text((26, H - 29), f'實際遊戲畫面 · {size} · 同一本牌局 · 原速', font=ImageFont.truetype(FONT, 17), fill='#d9c8de')
    for x, label in ((left_x, 'v25 改前'), (right_x, '背景改版')):
        draw.text((x, top - 27), label, font=ImageFont.truetype(FONT, 19), fill='#e7d3b5')
    back = OUTPUT / f'plate-{index:02}.png'
    plate.save(back)
    paths = sources(size, scenario)
    starts = [start(json.loads((p / 'report.json').read_text())) for p in paths]
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y']
    for directory, at in zip(paths, starts):
        cmd += ['-ss', f'{at:.3f}', '-i', str(directory/'actual.webm')]
    cmd += ['-loop', '1', '-framerate', '24', '-i', str(back)]
    sized = f'fps=24,scale={panel_w}:{panel_h}:flags=lanczos,setsar=1'
    filters = f'[0:v]{sized}[a];[1:v]{sized}[b];[2:v][a]overlay={left_x}:{top}[c];[c][b]overlay={right_x}:{top},format=yuv420p[out]'
    clip = OUTPUT / f'chapter-{index:02}.mp4'
    cmd += ['-filter_complex_threads', '1', '-filter_complex', filters, '-map', '[out]', '-an', '-t', str(duration), '-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-threads', '2', str(clip)]
    subprocess.run(cmd, check=True)
    plan.append({'title':title, 'size':size, 'scenario':scenario, 'start_seconds':starts, 'duration':duration, 'file':clip.name})
    print(title, starts, flush=True)
concat = OUTPUT / 'concat.txt'
concat.write_text(''.join(f"file '{c['file']}'\n" for c in plan))
video = ROOT / '催眠猴-背景動態前後對照.mp4'
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(concat), '-c', 'copy', '-movflags', '+faststart', str(video)], check=True)
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-i', str(video), '-f', 'null', '-'], check=True)
(ROOT / 'comparison-plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2) + '\n')
print(video, flush=True)
