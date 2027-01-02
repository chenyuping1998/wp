"""Putt Monkey: the cues that carry the beat (2026-12-26).

The reels now land ON the music's beat (src/game/reelBeat.ts), which is exactly where the music is loudest. The old stop
was 6-8 dB under every other cue with a quarter of its energy above 1 kHz, the reel-by-reel win note had 8 %: both sank
into the kit, on a phone altogether. These are layered from CC0 recordings (raw files, sources and licences in
design/source/putt/audio/beat_raw):

  reel_stop   a wooden knock with a struck marimba bar on C5; the runtime plays C D E G up the reels
  reel_last   the fifth reel closes the row: the same wood an octave down, a drum under it, a small cymbal on top
  win_wake    the marimba bar on G5 with a harder stick; the runtime takes it up the scale reel by reel

Every layer is trimmed to its own attack, so the hit is the first thing in the file and a cue scheduled on a beat is
heard on it. Runs after generate_putt_audio_v2.py in audio:build.

    python design/build_beat_audio.py [other output folder]
"""
from __future__ import annotations

import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, r'E:/stake/tools/pyshim')
import imageio_ffmpeg  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'design/source/putt/audio/beat_raw'
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'static/assets/audio/putt'
SR = 44100


def raw(name):
    """The recording, mono, from its attack on."""
    done = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-i', str(RAW / name), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                          capture_output=True, check=True)
    x = np.frombuffer(done.stdout, '<f4').astype(float)
    x = x / np.abs(x).max()
    at = max(0, int(np.argmax(np.abs(x) > 0.12)) - 12)
    x = x[at:]
    return x / np.abs(x[:SR // 10]).max()


def pitch(x, ratio):
    return np.interp(np.arange(0, len(x) - 1, ratio), np.arange(len(x)), x)


def band(x, lo=0.0, hi=1e9):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    keep = 1 / (1 + (np.maximum(lo, 1e-9) / np.maximum(f, 1e-9)) ** 6) / (1 + (f / hi) ** 6)
    return np.fft.irfft(np.fft.rfft(x) * keep, len(x))


def mix(seconds, *layers):
    """layers of (sound, gain, decay in seconds)"""
    n = round(seconds * SR)
    out = np.zeros(n)
    for x, gain, decay in layers:
        x = x[:n]
        out[:len(x)] += gain * x * np.exp(-np.arange(len(x)) / SR / decay)
    out[-600:] *= np.linspace(1, 0, 600)
    return out


def level(x, loud_db, peak_db=-2.2):
    """to a loudness over the first 50 ms of the hit; a soft knee keeps the peak under the ceiling"""
    k = round(0.05 * SR)
    loud = lambda a: np.sqrt(np.convolve(a * a, np.ones(k) / k, 'valid').max())
    top = 10 ** (peak_db / 20)
    lo, hi = 0.0, 100.0
    for _ in range(40):  # one pass of the knee, its gain found by halving
        g = (lo + hi) / 2
        lo, hi = (g, hi) if loud(top * np.tanh(g * x / top)) < 10 ** (loud_db / 20) else (lo, g)
    return top * np.tanh(g * x / top)


def write(name, x):
    OUT.mkdir(parents=True, exist_ok=True)
    x = np.concatenate([x[:8] * np.linspace(0, 1, 8), x[8:]])
    with wave.open(str(OUT / f'{name}.wav'), 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
    print(name, f'{len(x) / SR * 1000:.0f} ms')


def main():
    bar, knock, block, drum, cymbal = (raw(n) for n in ('marimba_c4.wav', 'wood_medium.ogg', 'wood_light.ogg', 'darbuka.wav', 'fing_cymb.wav'))
    stick = band(block, 1600)
    stick /= np.abs(stick).max()
    crisp = band(cymbal, 2500)
    crisp /= np.abs(crisp).max()
    # the bar is filed as C4 and sounds at 524 Hz, C5
    octave = lambda n: pitch(bar, 2 ** (n / 12))
    write('reel_stop', level(mix(0.2, (bar, 0.36, 0.07), (octave(12), 0.5, 0.06), (octave(24), 0.2, 0.03), (knock, 0.7, 0.05), (stick, 1.1, 0.04)), -14))
    write('reel_last', level(mix(0.42, (octave(-12), 0.55, 0.13), (octave(12), 0.55, 0.09), (octave(24), 0.2, 0.04), (pitch(knock, 0.75), 0.7, 0.08), (drum, 0.5, 0.09), (stick, 1.5, 0.045), (crisp, 0.3, 0.13)), -11.4))
    write('win_wake', level(mix(0.36, (octave(7), 0.55, 0.14), (octave(19), 0.55, 0.09), (stick, 0.9, 0.022)), -13.6))


if __name__ == '__main__':
    main()
