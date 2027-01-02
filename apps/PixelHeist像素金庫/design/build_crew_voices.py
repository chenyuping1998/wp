"""The crew's lines: design/crew_lines.json -> static/assets/audio/pixel_heist/voice/<id>.m4a + src/game/crewLines.ts

    python -X utf8 design/build_crew_voices.py --record hacker [ids]   say them (masters are kept), about 7 s a line
    python -X utf8 design/build_crew_voices.py                         act, level and install every master

Kokoro 82M (Apache-2.0) on this machine. It reads; the acting is done here by moving the playing speed the way a tape
does (after LootKnight's build_cast_voices.py): a shout climbs into its loudest vowel, a let-down sags.
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from scipy import signal

APP = Path(__file__).resolve().parent.parent
MASTERS = APP / 'design/source/pixel_heist_audio/voices/kokoro'
OUT = APP / 'static/assets/audio/pixel_heist/voice'
KOKORO = Path('D:/AI-work/temp/midnight-bloom/english-voice')
RATE = 44100
# the voices' mix, language, reading speed, semitones the whole voice moves, highpass
CAST = {
    'hacker': ({'af_kore': .6, 'af_nova': .4}, 'en-us', 1.0, .5, 110),
    'locksmith': ({'bm_george': .5, 'bm_fable': .5}, 'en-gb', 1.0, 0.0, 75),
    'demolition': ({'af_jessica': .6, 'af_bella': .4}, 'en-us', .97, 0.0, 120),
}
# semitones: up on the loudest syllable, down at the end; reading speed; drive
TEMPER = {'shout': (1.6, -.8, 1.04, 1.1), 'bright': (1.0, -.5, 1.02, .9), 'talk': (.6, -.4, 1.0, .7), 'sag': (.2, -1.3, .94, .6)}
MOMENT = {
    'hacker': {'pick': 'talk', 'hit': 'bright', 'open': 'talk', 'cheer': 'bright', 'tease': 'talk', 'sigh': 'sag', 'big': 'shout'},
    'locksmith': {'pick': 'talk', 'hit': 'talk', 'open': 'talk', 'cheer': 'bright', 'tease': 'talk', 'sigh': 'sag', 'big': 'bright'},
    'demolition': {'pick': 'bright', 'hit': 'shout', 'open': 'shout', 'cheer': 'shout', 'tease': 'bright', 'sigh': 'sag', 'big': 'shout'},
}
SPEECH_DB, PEAK = -17.0, .84


def lines():
    data = json.loads((APP / 'design/crew_lines.json').read_text('utf-8'))
    return [(f'{h}_{m}_{i}', h, m, text) for h in CAST for m, said in data[h].items() for i, text in enumerate(said, 1)]


def record(hero, only):
    import onnxruntime as ort
    sys.path.insert(0, str(KOKORO / 'python'))
    from kokoro_onnx import Kokoro
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4          # one process with the four real cores is the quickest
    k = Kokoro.from_session(ort.InferenceSession(str(KOKORO / 'kokoro-v1.0.int8.onnx'), opts, providers=['CPUExecutionProvider']), str(KOKORO / 'voices-v1.0.bin'))
    mix, lang, speed, _, _ = CAST[hero]
    style = sum(k.get_voice_style(v) * share for v, share in mix.items())
    MASTERS.mkdir(parents=True, exist_ok=True)
    for name, who, moment, text in lines():
        if who != hero or (only and name not in only) or (not only and (MASTERS / f'{name}.wav').exists()):
            continue
        take, rate = k.create(text, voice=style, speed=speed * TEMPER[MOMENT[hero][moment]][2], lang=lang)
        sf.write(MASTERS / f'{name}.wav', take, rate, subtype='PCM_16')
        print(name, round(len(take) / rate, 2), flush=True)


def loud(x, rate, s):
    n = max(1, int(rate * s))
    return np.sqrt(np.maximum(1e-12, signal.fftconvolve(x * x, np.ones(n) / n, 'same')))


def dress(path, hero, moment):
    x, rate = sf.read(path)
    _, _, _, tune, low = CAST[hero]
    rise, fall, _, drive = TEMPER[MOMENT[hero][moment]]
    if hero == 'demolition':                  # a high voice: pushed up any further, the words go (a recognizer was the judge)
        rise, fall = rise * .25, fall * .5
    for whistle in (4800, 9600):              # the model leaves a thin tone at these two
        x = signal.filtfilt(*signal.iirnotch(whistle / (rate / 2), 40), x)
    env = loud(x, rate, .03)
    on = np.flatnonzero(env > env.max() * .012)      # (an f or an h at the front is quiet)
    x = np.pad(x[max(0, on[0] - int(.03 * rate)):on[-1] + int(.07 * rate)], 64)
    x = signal.resample_poly(x, 147, 80)      # 24k -> 44.1k
    env = loud(x, RATE, .06)
    p = np.arange(len(x)) / len(x)
    top = np.clip(np.argmax(env) / len(x), .12, .85)
    end = np.clip((p - max(top + .1, .7)) / .3, 0, 1)
    speed = 2 ** ((tune + rise * np.exp(-.5 * ((p - top) / .16) ** 2) + fall * end * end) / 12)
    at = np.cumsum(1 / speed)
    x = np.interp(np.arange(int(at[-1])), at, x)
    x = signal.sosfilt(signal.butter(2, low, 'hp', fs=RATE, output='sos'), x)
    b, a = signal.butter(2, [1500, 4200], 'band', fs=RATE)
    x = x + (.5 if MOMENT[hero][moment] == 'shout' else .3) * signal.lfilter(b, a, x)
    x = np.tanh(x / np.abs(x).max() * drive)
    env = loud(x, RATE, .03)                  # 3:1, 6 dB under the top
    knee = np.percentile(env, 95) * .5
    x = x * np.minimum(1, (np.maximum(env, 1e-6) / knee) ** (1 / 3 - 1))
    env = loud(x, RATE, .08)
    x = x * 10 ** (SPEECH_DB / 20) / np.sqrt((env[env > env.max() * .2] ** 2).mean())
    over, room = np.abs(x) > PEAK * .7, PEAK * .3
    x = np.where(over, np.sign(x) * (PEAK * .7 + room * np.tanh((np.abs(x) - PEAK * .7) / room)), x)
    n, m = int(.005 * RATE), int(.05 * RATE)
    x[:n] *= np.linspace(0, 1, n)
    x[-m:] *= np.linspace(1, 0, m) ** 1.5
    return x


def install():
    OUT.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    def make(line):
        name, hero, moment, _ = line
        x = dress(MASTERS / f'{name}.wav', hero, moment)
        subprocess.run([ffmpeg, '-v', 'error', '-y', '-f', 'f32le', '-ac', '1', '-ar', str(RATE), '-i', '-', '-c:a', 'aac', '-b:a', '64k', '-movflags', '+faststart', str(OUT / f'{name}.m4a')], input=x.astype('<f4').tobytes(), check=True)
        return name, round(len(x) / RATE, 2)

    with ThreadPoolExecutor(6) as pool:
        made = dict(pool.map(make, [line for line in lines() if (MASTERS / f'{line[0]}.wav').exists()]))
    for old in OUT.glob('*.m4a'):
        if old.stem not in made:
            old.unlink()
    (APP / 'src/game/crewLines.ts').write_text('/** Written by design/build_crew_voices.py: every recorded line, and its seconds */\nexport const CREW_LINES: Record<string, number> = ' + json.dumps(made, indent='\t') + ';\n', 'utf-8')
    print(len(made), 'lines', sum(f.stat().st_size for f in OUT.glob('*.m4a')) // 1024, 'KB, longest', max(made.items(), key=lambda kv: kv[1]))


if __name__ == '__main__':
    if '--record' in sys.argv:
        at = sys.argv.index('--record')
        record(sys.argv[at + 1], set(sys.argv[at + 2:]))
    else:
        install()
