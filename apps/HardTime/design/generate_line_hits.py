#!/usr/bin/env python3
"""The six line-win sounds (SPEC #14, 2026-12-23): what each inmate sends along the win lines, one hit and one end each.
  /Applications/anaconda3/bin/python3 -I design/generate_line_hits.py [out-dir]
A hit is tuned to D and played one step of D minor pentatonic higher per paying cell (playbackRate, Sound.svelte), so every file is
short and dry; the end is the lead line reaching the last reel. boss = finger flick, digger = spoon on steel, bruiser = dull punch."""
import sys, wave
from pathlib import Path
import numpy as np
SR = 44100; OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'static/assets/audio/hard_time/sfx'
rng = np.random.default_rng(20261223); D3, D4, D5 = 146.83, 293.66, 587.33
T = lambda s: np.arange(int(SR * s)) / SR


def band(n, lo, hi):
    """noise between lo and hi Hz with soft edges"""
    f = np.fft.rfftfreq(n, 1 / SR); m = 1 / (1 + (lo / np.maximum(f, 1)) ** 8) / (1 + (f / hi) ** 8); return np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * m, n) * 3


def partials(f, t, table):
    return sum(a * np.sin(2 * np.pi * f * r * t + p) * np.exp(-t / d) for r, a, d, p in table)


def drop(f0, f1, t, fall):
    return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / fall)) / SR)


def put(x, y, at):
    i = int(SR * at); x[i:i + len(y)] += y[:len(x) - i]; return x


def flick(t, k=1.0):
    n = len(t); snap = band(n, 1800, 7000) * np.exp(-t / .0035); nail = band(n, 700, 2200) * np.exp(-t / .009)
    body = partials(D4, t, [(1, 1, .055 * k, 0), (2.0, .45, .035 * k, .4), (3.01, .22, .02 * k, 0), (4.2, .1, .012, 0)])
    return .8 * snap + .5 * nail + .75 * body


def steel(t, f=D5, k=1.0):
    n = len(t); tick = band(n, 3500, 10000) * np.exp(-t / .002)
    return .5 * tick + partials(f, t, [(1, 1, .13 * k, 0), (2.756, .55, .085 * k, .3), (5.404, .3, .045 * k, 1), (8.933, .14, .022 * k, 0), (1.006, .35, .13 * k, 1.4)])


def thud(t, f=D3, k=1.0):
    n = len(t); slap = band(n, 900, 2600) * np.exp(-t / .006); meat = band(n, 90, 620) * np.exp(-t / (.03 * k))
    return np.tanh(1.5 * (.95 * drop(f * 2.4, f, t, .012) * np.exp(-t / (.075 * k)) + .55 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / .045) + .28 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / .03) + .55 * meat + .32 * slap))


def flick_end():
    t = T(.62); x = flick(t, 2.2); hiss = band(len(t), 2600, 9000) * np.clip(t / .05, 0, 1) * np.exp(-np.maximum(t - .05, 0) / .13)
    low = partials(D3, t, [(1, .7, .2, 0), (2, .4, .13, 0), (3, .25, .08, 0)]); return x + .22 * hiss + .8 * low


def steel_end():
    t = T(.95); x = steel(t, D4, 3.0) * 1.0 + .5 * steel(t, D5 * 1.4983, 1.6)
    for at, a in ((.115, .42), (.195, .3), (.25, .2), (.288, .13)): put(x, a * steel(T(.5), D5, .8), at)          # the spoon rattling to rest
    return x


def thud_end():
    t = T(.6); x = thud(t, D3 / 2, 2.4) * 1.1 + .5 * thud(t, D3, 1.4); room = band(len(t), 120, 1400) * np.exp(-t / .09) * np.clip(1 - (t - .2) / .05, 0, 1); return x + .3 * room


def save(name, x, peak):
    n = len(x); fade = int(SR * .012); x = x - x.mean(); x[-fade:] *= np.linspace(1, 0, fade); x[:12] *= np.linspace(0, 1, 12); x = x / np.abs(x).max() * peak
    pcm = (np.stack([x, x], 1) * 32767).astype('<i2')
    with wave.open(str(OUT / f'{name}.wav'), 'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes(pcm.tobytes())
    spec = np.abs(np.fft.rfft(x, 1 << 16)); f = np.fft.rfftfreq(1 << 16, 1 / SR); rms = 20 * np.log10(np.sqrt((x[:int(.12 * SR)] ** 2).mean()))
    print(f'{name}: {n / SR:.2f} s, first 120 ms {rms:.1f} dBFS, strongest {f[spec.argmax()]:.0f} Hz, above 4 kHz {(spec[f > 4000] ** 2).sum() / (spec ** 2).sum():.3f}')


save('line_hit_prisoner', flick(T(.24)), .8); save('line_end_prisoner', flick_end(), .85)
save('line_hit_digger', steel(T(.42)), .7); save('line_end_digger', steel_end(), .8)
save('line_hit_bruiser', thud(T(.26)), .85); save('line_end_bruiser', thud_end(), .9)
