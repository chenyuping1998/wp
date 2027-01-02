"""The recorded lines -> the game: static/assets/audio/loot_knight/voice/<id>.m4a + src/game/castVoices.ts.

    python -X utf8 design/install_cast_voices.py [folder with <id>.wav|ogg|flac|mp3]
                                                 (default design/source/loot_knight_audio/voice/out)

Words and ids: design/voice_lines.json. A line without a recording stays out of the list, so the game is silent there and
asks for no file. Every line is cut to its words, levelled to the same loudness (the takes of one session differ by 6 dB),
given some presence for a phone's speaker, and its mouth is read off the loudness (castVoice.ts MOUTH_MS a step).
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from scipy import signal

APP = Path(__file__).resolve().parent.parent
SOURCE = APP / 'design/source/loot_knight_audio/voice/out'
OUT = APP / 'static/assets/audio/loot_knight/voice'
RATE = 44100
MOUTH_S = 0.05
SPEECH_DB = -16.5     # loudness of the spoken parts
PEAK = 0.84
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def read(path):
    raw = subprocess.run([FFMPEG, '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '1', '-ar', str(RATE), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def level(x, seconds=0.02):
    n = max(1, int(RATE * seconds))
    return np.sqrt(np.maximum(1e-12, signal.fftconvolve(x * x, np.ones(n) / n, 'same')))


def peaking(x, hz, db, q=0.8):
    a, w = 10 ** (db / 40), 2 * np.pi * hz / RATE
    al = np.sin(w) / (2 * q)
    b = np.array([1 + al * a, -2 * np.cos(w), 1 - al * a])
    c = np.array([1 + al / a, -2 * np.cos(w), 1 - al / a])
    return signal.lfilter(b / c[0], c / c[0], x)


def dress(x, who):
    x = signal.sosfilt(signal.butter(2, 90 if who == 'driver' else 60, 'hp', fs=RATE, output='sos'), x)
    env = level(x)
    loud = np.where(env > env.max() * 10 ** (-36 / 20))[0]
    a, b = max(0, loud[0] - int(0.012 * RATE)), min(len(x), loud[-1] + int(0.09 * RATE))
    x = x[a:b]
    x = peaking(x, 3200, 3.0)
    x = peaking(x, 300, -2.0) if who == 'driver' else peaking(x, 1400, 2.0)
    # 3:1 over the running loudness, 6 dB under the top
    env = level(x, 0.03)
    knee = np.percentile(env, 95) * 0.5
    x = x * np.minimum(1, (np.maximum(env, 1e-6) / knee) ** (1 / 3 - 1))
    env = level(x, 0.08)
    speech = np.sqrt((env[env > env.max() * 0.2] ** 2).mean())
    x = x * 10 ** (SPEECH_DB / 20) / speech
    over = np.abs(x) > PEAK * 0.7
    top = PEAK * 0.3
    x = np.where(over, np.sign(x) * (PEAK * 0.7 + top * np.tanh((np.abs(x) - PEAK * 0.7) / top)), x)
    n, m = int(0.006 * RATE), int(0.06 * RATE)
    x[:n] *= np.linspace(0, 1, n)
    x[-m:] *= np.linspace(1, 0, m) ** 1.5
    return x


def mouth(x):
    """0 shut, 1 half open, 2 open: a vowel opens it, and it never just stands open"""
    n = int(MOUTH_S * RATE)
    e = np.array([np.sqrt((x[i:i + n] ** 2).mean()) for i in range(0, len(x), n)])
    e = e / max(1e-9, np.percentile(e, 92))
    out, open_for = [], 0
    for i, v in enumerate(e):
        rising = i == 0 or v >= e[i - 1] * 0.88
        step = 2 if v > 0.55 and (rising or open_for < 2) else 1 if v > 0.14 else 0
        open_for = open_for + 1 if step == 2 else 0
        if open_for > 3:
            step, open_for = 1, 0
        out.append(step)
    return ''.join(map(str, out))


def main():
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE
    lines = json.loads((APP / 'design/voice_lines.json').read_text('utf-8'))['lines']
    found = {p.stem: p for p in sorted(source.glob('*')) if p.suffix.lower() in ('.wav', '.ogg', '.flac', '.mp3', '.m4a')} if source.is_dir() else {}
    strangers = sorted(set(found) - {line[0] for line in lines})
    if strangers:
        print('not in voice_lines.json, left out:', strangers)
    OUT.mkdir(parents=True, exist_ok=True)

    def make(line):
        name, who, cue, *_ = line
        if name not in found:
            return None
        x = dress(read(found[name]), who)
        raw = x.astype('<f4').tobytes()
        subprocess.run([FFMPEG, '-v', 'error', '-y', '-f', 'f32le', '-ac', '1', '-ar', str(RATE), '-i', '-', '-c:a', 'aac', '-b:a', '72k', '-movflags', '+faststart', str(OUT / f'{name}.m4a')], input=raw, check=True)
        return name, {'who': who, 'cue': cue, 's': round(len(x) / RATE, 2), 'gain': 1, 'mouth': mouth(x)}

    with ThreadPoolExecutor(6) as pool:
        ready = dict(filter(None, pool.map(make, lines)))
    for old in OUT.glob('*.m4a'):
        if old.stem not in ready:
            old.unlink()
    if not ready:
        OUT.rmdir()
    (APP / 'src/game/castVoices.ts').write_text('// written by design/install_cast_voices.py: the recorded lines\nexport default ' + json.dumps(ready, separators=(',', ':')) + ';\n', 'utf-8')
    size = sum(p.stat().st_size for p in OUT.glob('*.m4a')) // 1024 if ready else 0
    missing = [line[0] for line in lines if line[0] not in ready]
    print(f'{len(ready)} of {len(lines)} lines in, {size} KB', f'; not recorded: {missing}' if missing else '')
    for name, line in ready.items():
        if line['s'] > 2.9:
            print('  long:', name, line['s'])


if __name__ == '__main__':
    main()
