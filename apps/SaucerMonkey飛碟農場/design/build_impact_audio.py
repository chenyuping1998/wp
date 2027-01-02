"""The stops and landings, rebuilt to be heard on a phone (2026-12-26). LAST step of audio:build; system python (scipy).

The old reel_stop was a synth click whose level sat at -29 dBFS with a third of it under 400 Hz, and the cow's and the
captain's landings had 1 % of their energy above 1 kHz: a phone speaker plays almost none of that. They are made here
from CC0 recordings (Kenney impact-sounds, wp/library/sounds), retuned and layered. The win fanfares keep their tune
and get overtones. The accent of every clip is on its first milliseconds, because the reels and the wins are timed to
the beat. Running it twice changes nothing.
"""
from pathlib import Path
import wave, sys
import numpy as np
import imageio_ffmpeg, subprocess
from scipy.signal import butter, sosfilt

APP = Path(__file__).resolve().parents[1]
OUT = APP / 'static/assets/audio/saucer'
KIT = APP.parents[1] / 'library/sounds/kenney/impact-sounds/Audio'
SR = 44100


def load(name, semitones=0.0):
    raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-i', str(KIT / f'{name}.ogg'), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float)
    x = x[max(0, int(np.argmax(np.abs(x) > np.abs(x).max() * .12)) - 20):]
    k = 2 ** (semitones / 12)
    return np.interp(np.arange(0, len(x) - 1, k), np.arange(len(x)), x) / np.abs(x).max()


def band(x, lo=None, hi=None):
    if lo: x = sosfilt(butter(2, lo, 'high', fs=SR, output='sos'), x)
    if hi: x = sosfilt(butter(2, hi, 'low', fs=SR, output='sos'), x)
    return x


def mix(ms, *layers):
    y = np.zeros(int(SR * ms / 1000))
    for x, gain, at_ms, decay_ms in layers:
        i = int(SR * at_ms / 1000)
        x = x[:len(y) - i] / (np.abs(x).max() + 1e-9)
        y[i:i + len(x)] += gain * x * np.exp(-np.arange(len(x)) / SR * 1000 / decay_ms)
    return y


def finish(y, peak, drive=1.0):
    y = np.tanh(y / np.abs(y).max() * drive)
    n = int(SR * .012)
    y[-n:] *= np.linspace(1, 0, n) ** 2
    return y / np.abs(y).max() * peak


def tone(f, ms, end=None):
    t = np.arange(int(SR * ms / 1000)) / SR
    f = f * ((end or f) / f) ** (t / t[-1])
    return np.sin(np.cumsum(f) / SR * 2 * np.pi)


def share(x, a, b):
    s, f = np.abs(np.fft.rfft(x)) ** 2, np.fft.rfftfreq(len(x), 1 / SR)
    return s[(f >= a) & (f < b)].sum() / s.sum()


def rms(x): return float(np.sqrt((x ** 2).mean()))


def read(p):
    with wave.open(str(p)) as w:
        assert w.getframerate() == SR and w.getsampwidth() == 2, p
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels()).astype(float) / 32768


def write(p, x):
    x = x.reshape(len(x), -1)
    with wave.open(str(p), 'wb') as w:
        w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


made = {
    # a barn latch: a tin tick on top of a small plate, a short thump under them for the desktop
    'reel_stop': finish(mix(150, (band(load('impactTin_medium_002', 5), 900), 1.0, 0, 34), (band(load('impactPlate_light_001', 3), 500, 6000), .8, 0, 40), (tone(230, 90, 120), .4, 0, 22)), .72, 1.7),
    # the cow comes unstuck and is drawn up: a soft plate, then a short rise
    'sack_land': finish(mix(220, (band(load('impactPlate_medium_000', 2), 350, 7000), 1.0, 0, 40), (tone(620, 200, 1750), .5, 12, 90), (tone(180, 120, 110), .35, 0, 30)), .65, 1.5),
    # the captain's landing: a hull plate with a bell in it
    'bandit_land': finish(mix(380, (band(load('impactPlate_heavy_002', 3), 250), 1.0, 0, 90), (band(load('impactBell_heavy_001', 7), 700), .65, 0, 130), (tone(150, 200, 80), .4, 0, 60)), .8, 1.6),
}
bad = 0
for name, y in made.items():
    write(OUT / f'{name}.wav', y)
for name in ('win_small', 'win_mid', 'win_big', 'win_super', 'win_mega', 'win_epic', 'win_max', 'win_cap', 'sym_w'):
    p = OUT / f'{name}.wav'
    x = read(p)
    if share(x.mean(1), 1000, 5000) < .12:
        level, was = rms(x), np.abs(x).max()
        core = band(x.T, 350).T
        # the overtones of the tune itself, above where a phone starts to speak
        over = band((np.tanh(core / was * 5) - core / was).T, 1100, 6500).T
        over /= rms(over)
        g = 0.05
        while share((x / level + over * g).mean(1), 1000, 5000) < .16: g += .02
        y = x / level + over * g
        y *= level / rms(y)
        write(p, y * min(1, .89 / np.abs(y).max()))
for name in [*made, 'win_small', 'win_mid', 'win_big', 'win_super', 'win_mega', 'win_epic', 'win_max', 'win_cap', 'sym_w']:
    x = read(OUT / f'{name}.wav').mean(1)
    e = np.abs(x)
    on, hi = np.argmax(e > e.max() * .25) / SR * 1000, share(x, 1000, 5000)
    ok = on < 12 and hi > .11 and e.max() <= .9
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} {name:12s} accent {on:4.1f} ms, 1-5 kHz {hi * 100:3.0f} %, peak {e.max():.2f}, rms {rms(x):.3f}")
sys.exit(bool(bad))
