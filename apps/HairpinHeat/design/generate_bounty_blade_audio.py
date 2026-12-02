#!/usr/bin/env python3
"""Generate Bounty Blade's own music and event sounds, reproducibly.

Theme: a lone ronin hunting three villains, a period drama played with
restraint. Daylight town, bamboo grove, a lord's gate at dusk, paper doors.

Palette (every sound is built only from these; nothing is sampled, no voice):

  shamisen  plucked additive string with a plectrum (bachi) hitting the skin,
            a small upward pitch settle on the attack and the "sawari" buzz -
            a 1.4-4.2 kHz noise band gated by the string's own phase that
            blooms ~15 ms after the pluck. Lead line and ostinati.
  koto      longer, softer plucked string (pluck point 0.27, slow decay), a
            nail click, optional press-bend (oshide). Arpeggios, answers.
  bamboo    breathy end-blown flute: near-sine with weak upper harmonics,
  flute     a pitch scoop up into each note, vibrato that arrives late, band
            noise breath riding the tone, a chiff on accents.
  taiko     membrane modes 1 / 1.59 / 2.14 / 2.65 with a pitch drop and a
            stick: odaiko (big, 58 Hz), chu-daiko (98 Hz), shime-daiko
            (tight, 340 Hz); a kotsuzumi-style shoulder drum whose pitch sags.
  hyoshigi  two hardwood blocks clapped together: three wood modes per block,
            the second block 3.5 % sharp and 1.8 ms late. Reel stops, reveals.
  bells     temple bell (kane: hum at 0.5, modes 1 / 1.21 / 1.5 / 2.02 /
            2.57 / 3.11 with slow beating doublets), a rin bowl (1 / 2.92 /
            5.53) and suzu clusters (tiny shaken bells). Wins only.
  steel     blade ring (1 / 2.61 / 4.36 with fast beating), the draw (a narrow
            resonant band sweeping up with stick-slip grain), the cut (a
            swept air band plus a short bright tear), a dropped sword.
  paper and shoji runners (rough low band noise with runner ticks), wood
  wood      knocks, paper grains (tear, fan snap, burning frame crackle),
            cloth rustle and a body thud.
  room      three synthetic impulse responses (wooden room 0.55 s, yard
            1.1 s, temple hall 2.4 s): decorrelated stereo noise tails whose
            highs die faster than the lows.

Music, all in E "in" scale (miyako-bushi: E F A B C), one motif:
  bgm_base     84 bpm, 18 bars (51.43 s): sparse shamisen motif over a low
               open-string ostinato and a chu-daiko heartbeat, koto answers,
               the flute takes the motif, then it thins back out.
  bgm_feature  126 bpm, 24 bars (45.71 s): the same motif over a driving
               odaiko / chu / shime groove and an eighth-note shamisen
               ostinato; koto doubles it, the flute takes it, a hyoshigi
               break and a shime roll lead back to the top.
  bgm_slash    126 bpm, 8 bars (15.24 s): SLASH SPIN - odaiko on every beat,
               shime sixteenths, a shamisen tremolo on the E-F half step, a
               high flute line.

Nothing here reuses the sibling set (design/generate_wild_alchemy_audio.py):
its glass / bowl / bubble / fire patches, D Dorian and A minor loops and its
parameter tables are not used.

Mix rules:
  * one RNG per sound (SEED + crc32(name)): rebuilding one file never changes
    another, and a full rebuild is bit-identical
  * one-shots start and end on silence; loops are rendered circularly (tails
    folded onto the start, reverb as a circular convolution, filters run over
    three tiled copies) so the seam is continuous
  * groups that play as one gesture are levelled TOGETHER with a deliberate
    ramp, never per-file peak normalisation: scatter_1..5, the win tiers,
    clapper_1..5, kunai_hit_1..3, score_preview + score_preview_big
  * an 8.5 kHz low-pass on every one-shot keeps steel and bells from shrilling
  * music ships as AAC .m4a (afconvert, 96 kbps), one-shots as 16-bit 44.1 kHz
    stereo WAV (the sibling folder's formats, so wiring is a folder change)

Output: static/assets/audio/bounty_blade/{bgm_base,bgm_feature,bgm_slash}.m4a
and static/assets/audio/bounty_blade/sfx/*.wav, plus a listening preview at
new-games/bounty-blade/audio/preview_1114.m4a (+ preview_1114.txt).

Run:  /Applications/anaconda3/bin/python3 design/generate_bounty_blade_audio.py
      (add --no-music to skip the three loops, --no-preview to skip the preview)
"""

from __future__ import annotations

import os

# single process, and keep numpy's FFT/BLAS on one thread: this Mac is shared with a dev server
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import subprocess
import sys
import tempfile
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, istft, lfilter, sosfilt, stft

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "static/assets/audio"
OUT = AUDIO / "bounty_blade"
SFX = OUT / "sfx"
PREVIEW_DIR = ROOT.parents[2] / "new-games/hairpin-heat/audio"
SR = 44100
SEED = 20261114
BITRATE = 96000


# ── basics ───────────────────────────────────────────────────────────────────

def rng_for(name: str) -> np.random.Generator:
    return np.random.default_rng([SEED, zlib.crc32(name.encode())])


def N(seconds: float) -> int:
    return int(round(seconds * SR))


def T(n: int) -> np.ndarray:
    return np.arange(n) / SR


def hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def gain_db(d: float) -> float:
    return 10 ** (d / 20)


@lru_cache(maxsize=None)
def _sos(kind: str, lo: float, hi: float = 0.0, order: int = 2):
    if kind == "bp":
        return butter(order, [lo, min(hi, SR / 2 - 100)], btype="bandpass", fs=SR, output="sos")
    return butter(order, lo, btype="lowpass" if kind == "lp" else "highpass", fs=SR, output="sos")


def lp(x, f, order=2):
    return sosfilt(_sos("lp", f, 0, order), x, axis=0)


def hp(x, f, order=2):
    return sosfilt(_sos("hp", f, 0, order), x, axis=0)


def bp(x, lo, hi, order=2):
    return sosfilt(_sos("bp", lo, hi, order), x, axis=0)


def circ(fn, x, warm: float = 1.5):
    """Apply a causal filter to a loop as if it repeated forever.

    The filter is run over the loop's own last `warm` seconds first, so its
    state at sample 0 is the state it would have coming round the seam (the
    filters here settle in a few ms). One channel at a time keeps memory low.
    """
    k = min(len(x), N(warm))
    if x.ndim == 2:
        return np.column_stack([circ(fn, x[:, c], warm) for c in range(x.shape[1])])
    return fn(np.concatenate([x[-k:], x]))[k:]


def fade_end(n: int, seconds: float) -> np.ndarray:
    e = np.ones(n)
    k = min(n, N(seconds))
    if k:
        e[-k:] = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, k))
    return e


def onset(t: np.ndarray, seconds: float) -> np.ndarray:
    return np.minimum(1.0, t / max(seconds, 1e-5))


def norm(x: np.ndarray) -> np.ndarray:
    return x / (np.abs(x).max() + 1e-12)


def phase_of(freq: np.ndarray) -> np.ndarray:
    return 2 * np.pi * np.cumsum(freq) / SR


def to_stereo(sig: np.ndarray, pos: float = 0.0) -> np.ndarray:
    """Equal-power placement, pos in [-1, 1]."""
    if sig.ndim == 2:
        return sig
    a = (pos + 1) * np.pi / 4
    return np.column_stack((sig * np.cos(a), sig * np.sin(a)))


def haas(sig: np.ndarray, ms: float = 9.0, lead: float = -1.0, side_db: float = -2.0) -> np.ndarray:
    """Haas widening: one side leads, the other is a few ms late and a little lower."""
    d = N(ms / 1000)
    late = np.concatenate([np.zeros(d), sig])[: len(sig)] * gain_db(side_db)
    return np.column_stack((sig, late)) if lead < 0 else np.column_stack((late, sig))


def mix(buf: np.ndarray, sig: np.ndarray, at: float, g: float = 1.0, pos: float = 0.0) -> None:
    s = N(at)
    if s >= len(buf) or s < 0:
        return
    sig = to_stereo(sig, pos) if buf.ndim == 2 else sig
    e = min(len(buf), s + len(sig))
    buf[s:e] += g * sig[: e - s]


def moving_band(dur: float, centre, width_oct: float, rng) -> np.ndarray:
    """White noise through a gaussian band whose centre `centre(u)` (u 0..1, vectorised) moves."""
    n = N(dur)
    x = rng.normal(0, 1, n + 2048)
    f, tt, Z = stft(x, fs=SR, nperseg=1024, noverlap=768)
    u = np.clip(tt / max(dur, 1e-6), 0, 1)
    fc = np.maximum(np.asarray(centre(u), dtype=float) * np.ones_like(u), 40)
    logf = np.log2(np.maximum(f, 1))[:, None]
    g = np.exp(-0.5 * ((logf - np.log2(fc)[None, :]) / (width_oct / 2)) ** 2)
    _, y = istft(Z * g, fs=SR, nperseg=1024, noverlap=768)
    y = y[:n]
    return y / (np.std(y) + 1e-12)


# ── instruments ──────────────────────────────────────────────────────────────

def shamisen(f, dur, rng, sawari=0.55, bend=18.0, bright=1.0, bachi=0.55):
    n = N(dur)
    t = T(n)
    glide = 1 + (2 ** (bend / 1200) - 1) * np.exp(-t / 0.025)
    ph = phase_of(f * glide)
    out = np.zeros(n)
    for k in range(1, 26):
        if f * k > 6200:
            break
        a = (abs(np.sin(np.pi * k * 0.11)) + 0.05) / k ** (1.05 - 0.25 * bright)
        tau = 0.8 / (1 + 0.3 * k)
        out += a * np.sin(k * ph + rng.uniform(0, 2 * np.pi)) * np.exp(-t / tau)
    out = norm(out)
    bloom = (1 - np.exp(-t / 0.014)) * np.exp(-t / 0.17)
    pulse = (0.5 + 0.5 * np.cos(ph)) ** 6
    buzz = bp(rng.normal(0, 1, n), 1400, 4200) * pulse * bloom
    out += sawari * buzz / (np.abs(buzz).max() + 1e-9)
    skin = np.sin(phase_of(185 * (1 + 0.35 * np.exp(-t / 0.008)))) * np.exp(-t / 0.03)
    click = bp(rng.normal(0, 1, n), 900, 3500) * np.exp(-t / 0.0035)
    out += bachi * (0.45 * skin + 0.35 * click / (np.abs(click).max() + 1e-9))
    out *= onset(t, 0.0008) * fade_end(n, min(0.1, dur / 3))
    return norm(out)


def koto(f, dur, rng, bend=None, bright=1.0):
    """bend = (start_s, semitones, glide_s): the left hand presses the string behind the bridge."""
    n = N(dur)
    t = T(n)
    glide = np.ones(n)
    if bend:
        s, semi, g = bend
        u = np.clip((t - s) / g, 0, 1)
        glide = 1 + (2 ** (semi / 12) - 1) * (3 * u * u - 2 * u ** 3)
    ph = phase_of(f * glide)
    out = np.zeros(n)
    for k in range(1, 19):
        fk = k * np.sqrt(1 + 0.00025 * k * k)
        if f * fk > 7000:
            break
        a = (abs(np.sin(np.pi * k * 0.27)) + 0.03) / k ** (1.35 - 0.3 * bright)
        tau = 2.6 / (1 + 0.24 * k) ** 1.25
        out += a * np.sin(fk * ph + rng.uniform(0, 2 * np.pi)) * np.exp(-t / tau)
    out = norm(out)
    nail = bp(rng.normal(0, 1, n), 2200, 5500) * np.exp(-t / 0.002)
    out += 0.18 * nail / (np.abs(nail).max() + 1e-9)
    out *= onset(t, 0.0012) * fade_end(n, min(0.12, dur / 3))
    return norm(out)


def flute(f, dur, rng, scoop=-70.0, vib=14.0, breath=0.35, attack=0.1, release=0.3, chiff=0.25):
    n = N(dur)
    t = T(n)
    sc = 2 ** (scoop * np.exp(-t / 0.07) / 1200)
    depth = vib * np.clip((t - 0.35) / 0.5, 0, 1)
    v = 2 ** (depth * np.sin(2 * np.pi * 5.1 * t + rng.uniform(0, 6.28)) / 1200)
    ph = phase_of(f * sc * v)
    tone = np.sin(ph) + 0.26 * np.sin(2 * ph + 0.4) + 0.1 * np.sin(3 * ph + 1.1) + 0.04 * np.sin(4 * ph)
    env = np.ones(n)
    a = min(n // 2, N(attack))
    r = min(n // 2, N(release))
    if a:
        env[:a] = np.linspace(0, 1, a) ** 1.4
    if r:
        env[-r:] *= np.linspace(1, 0, r) ** 1.6
    # the breath rises a little as the note swells, more on long notes
    swell = 0.85 + 0.15 * np.sin(np.pi * np.clip(t / max(dur, 1e-3), 0, 1))
    br = bp(rng.normal(0, 1, n), max(180, f * 0.85), min(7000, f * 5))
    br = br / (np.std(br) + 1e-9) * 0.25
    ch = bp(rng.normal(0, 1, n), 1500, 5000) * np.exp(-t / 0.035)
    ch = ch / (np.abs(ch).max() + 1e-9)
    out = env * swell * (tone + breath * br) + chiff * ch * onset(t, 0.004)
    out *= fade_end(n, 0.02)
    return norm(out)


TAIKO = {
    #           f     modes (ratio, amp, tau)                                         drop  stick  air
    "odaiko": (58.0, ((1, 1, 0.6), (1.59, 0.45, 0.28), (2.14, 0.3, 0.17), (2.65, 0.15, 0.1)), 0.45, 0.25, 0.45),
    "chu": (98.0, ((1, 1, 0.3), (1.59, 0.5, 0.16), (2.14, 0.32, 0.1), (2.65, 0.15, 0.06)), 0.3, 0.4, 0.3),
    "shime": (340.0, ((1, 1, 0.085), (1.59, 0.6, 0.055), (2.14, 0.4, 0.04), (2.3, 0.3, 0.03)), 0.08, 0.7, 0.05),
}


def taiko(kind, rng, dur=None, tune=1.0):
    f, modes, drop, stick, air = TAIKO[kind]
    f *= tune
    dur = dur or min(2.0, modes[0][2] * 4.5)
    n = N(dur)
    t = T(n)
    ph = phase_of(f * (1 + drop * np.exp(-t / 0.018)))
    out = np.zeros(n)
    for r, a, tau in modes:
        out += a * np.sin(r * ph + rng.uniform(0, 1)) * np.exp(-t / tau)
    if air:
        boom = lp(rng.normal(0, 1, n), 170) * np.exp(-t / (modes[0][2] * 0.4))
        out += air * boom / (np.abs(boom).max() + 1e-9)
    hit = bp(rng.normal(0, 1, n), 500, 2600) * np.exp(-t / 0.004)
    out += stick * hit / (np.abs(hit).max() + 1e-9)
    out *= onset(t, 0.0006) * fade_end(n, min(0.08, dur / 3))
    return norm(out)


def tsuzumi(rng, f=290.0, sag=-5.0, dur=0.45):
    """Shoulder drum 'pon': the player squeezes the cords and the pitch sags."""
    n = N(dur)
    t = T(n)
    curve = 2 ** (sag * (1 - np.exp(-t / 0.09)) / 12)
    ph = phase_of(f * curve)
    out = np.sin(ph) * np.exp(-t / 0.16) + 0.35 * np.sin(2.31 * ph) * np.exp(-t / 0.06)
    slap = bp(rng.normal(0, 1, n), 700, 3200) * np.exp(-t / 0.006)
    out = norm(out) + 0.5 * slap / (np.abs(slap).max() + 1e-9)
    return norm(out * onset(t, 0.0006) * fade_end(n, 0.05))


def hyoshigi(rng, pitch=1.0, dur=0.22, second=True):
    n = N(dur)
    t = T(n)
    out = np.zeros(n)
    blocks = [(0.0, 1.0), (0.0018, 1.035)] if second else [(0.0, 1.0)]
    for off, det in blocks:
        tt = np.maximum(t - off, 0)
        on = (t >= off).astype(float)
        f0 = 1260 * pitch * det
        for r, a, tau in ((1, 1, 0.036), (1.71, 0.5, 0.02), (2.83, 0.22, 0.011)):
            out += on * a * np.sin(2 * np.pi * f0 * r * tt + rng.uniform(0, 6.28)) * np.exp(-tt / tau)
    body = np.sin(2 * np.pi * 430 * pitch * t) * np.exp(-t / 0.013)
    snap = bp(rng.normal(0, 1, n), 1200, 5200) * np.exp(-t / 0.0012)
    out = norm(out) + 0.3 * body + 0.7 * snap / (np.abs(snap).max() + 1e-9)
    return norm(out * onset(t, 0.0003) * fade_end(n, 0.04))


def wood_knock(rng, f=210.0, dur=0.2, click=0.4):
    n = N(dur)
    t = T(n)
    out = np.zeros(n)
    for r, a, tau in ((1, 1, 0.045), (2.4, 0.45, 0.02), (3.9, 0.2, 0.01)):
        out += a * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6.28)) * np.exp(-t / tau)
    c = bp(rng.normal(0, 1, n), 600, 3000) * np.exp(-t / 0.002)
    out = norm(out) + click * c / (np.abs(c).max() + 1e-9)
    return norm(out * onset(t, 0.0004) * fade_end(n, min(0.04, dur / 3)))


def kane(f, dur, rng, strike=0.4):
    """Temple bell, struck with a wooden beam."""
    n = N(dur)
    t = T(n)
    out = np.zeros(n)
    for r, a, frac in ((0.5, 0.55, 1.0), (1.0, 1.0, 0.7), (1.21, 0.5, 0.45), (1.5, 0.38, 0.35),
                       (2.02, 0.32, 0.25), (2.57, 0.16, 0.15), (3.11, 0.09, 0.1)):
        fr = f * r
        if fr > 7000:
            continue
        beat = 0.35 + 0.55 * r
        tau = frac * dur * 0.5
        ph = rng.uniform(0, 6.28, 2)
        mode = np.sin(2 * np.pi * fr * t + ph[0]) + 0.7 * np.sin(2 * np.pi * (fr + beat) * t + ph[1])
        out += a * mode * np.exp(-t / tau)
    out = norm(out)
    beam = lp(rng.normal(0, 1, n), 420) * np.exp(-t / 0.05)
    thud = np.sin(2 * np.pi * 88 * t) * np.exp(-t / 0.07)
    out += strike * (0.6 * beam / (np.abs(beam).max() + 1e-9) + 0.5 * thud)
    out *= onset(t, 0.002) * fade_end(n, min(0.3, dur / 3))
    return norm(out)


def rin(f, dur, rng, mallet=0.25):
    n = N(dur)
    t = T(n)
    out = np.zeros(n)
    for r, a, frac in ((1, 1, 0.45), (2.92, 0.38, 0.2), (5.53, 0.1, 0.1)):
        fr = f * r
        if fr > 7500:
            continue
        beat = 1.3 + 0.8 * r
        ph = rng.uniform(0, 6.28, 2)
        out += a * (np.sin(2 * np.pi * fr * t + ph[0]) + 0.6 * np.sin(2 * np.pi * (fr + beat) * t + ph[1])) * np.exp(-t / (frac * dur))
    out = norm(out)
    tick = bp(rng.normal(0, 1, n), 1500, 4500) * np.exp(-t / 0.0015)
    out += mallet * tick / (np.abs(tick).max() + 1e-9)
    return norm(out * onset(t, 0.001) * fade_end(n, min(0.15, dur / 3)))


def suzu(dur, rate, rng, lo=2200.0, hi=3200.0, shape=None):
    """Clusters of tiny shaken bells; `shape(u)` scales the rate (0..1)."""
    n = N(dur)
    out = np.zeros(n)
    tt = 0.0
    while True:
        tt += rng.exponential(1 / rate)
        if tt >= dur:
            break
        if shape is not None and rng.uniform() > shape(tt / dur):
            continue
        for _ in range(rng.integers(2, 4)):
            f = rng.uniform(lo, hi)
            m = N(rng.uniform(0.08, 0.16))
            tb = T(m)
            b = (np.sin(2 * np.pi * f * tb) + 0.25 * np.sin(2 * np.pi * f * 1.83 * tb)) * np.exp(-tb / (m / SR / 4))
            mix(out, b * onset(tb, 0.0005) * rng.uniform(0.3, 1.0), tt + rng.uniform(0, 0.012))
    return out


def blade_ring(f, dur, rng, decay=0.5):
    n = N(dur)
    t = T(n)
    out = np.zeros(n)
    for r, a, frac in ((1, 1, 1.0), (2.61, 0.5, 0.55), (4.36, 0.2, 0.3)):
        fr = f * r
        if fr > 7500:
            continue
        beat = 3.0 + 1.6 * r
        ph = rng.uniform(0, 6.28, 2)
        out += a * (np.sin(2 * np.pi * fr * t + ph[0]) + 0.8 * np.sin(2 * np.pi * (fr + beat) * t + ph[1])) * np.exp(-t / (decay * frac))
    return norm(out * onset(t, 0.0008) * fade_end(n, min(0.1, dur / 3)))


def swish(dur, f0, f1, rng, peak=0.5, width=1.0):
    """Air parted by a blade or a body: a swept band with a swell to `peak`."""
    n = N(dur)
    x = moving_band(dur, lambda u: f0 * (f1 / f0) ** u, width, rng)
    u = np.linspace(0, 1, n)
    env = np.where(u < peak, (u / peak) ** 2.2, np.exp(-(u - peak) / max(1e-3, (1 - peak) / 4)))
    return x * env * fade_end(n, 0.02)


def scrape(dur, f0, f1, rng):
    """Steel drawn along the scabbard mouth: a narrow rising band with stick-slip grain."""
    n = N(dur)
    t = T(n)
    band = moving_band(dur, lambda u: f0 * (f1 / f0) ** u, 0.35, rng)
    grain = np.abs(lp(rng.normal(0, 1, n), 90)) * 6 + 0.35
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.6
    return band * grain * env


def paper(dur, density, rng, lo=900.0, hi=4200.0):
    """Paper grains: `density(u)` grains per second (u 0..1)."""
    n = N(dur)
    src = bp(rng.normal(0, 1, n + N(0.02)), lo, hi)
    src /= np.std(src) + 1e-9
    out = np.zeros(n)
    tt = 0.0
    while True:
        rate = max(1.0, float(density(min(tt / dur, 1.0))))
        tt += rng.exponential(1 / rate)
        if tt >= dur:
            break
        m = N(rng.uniform(0.001, 0.006))
        s = rng.integers(0, len(src) - m)
        g = src[s : s + m] * np.exp(-np.arange(m) / (m / 3)) * rng.uniform(0.25, 1.0)
        mix(out, g, tt)
    return out * fade_end(n, min(0.03, dur / 4))


def runner(dur, rng):
    """A shoji panel sliding in its wooden track."""
    n = N(dur)
    t = T(n)
    body = bp(rng.normal(0, 1, n), 220, 1700)
    body /= np.std(body) + 1e-9
    rough = np.abs(lp(rng.normal(0, 1, n), 28)) * 5 + 0.4
    out = body * rough * 0.5
    tt = 0.0
    while True:
        tt += rng.uniform(0.025, 0.05)
        if tt >= dur:
            break
        mix(out, wood_knock(rng, rng.uniform(380, 520), 0.03, click=0.2) * 0.35, tt)
    return out * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.5


def thud(rng, f=70.0, dur=0.45, cloth=0.5):
    n = N(dur)
    t = T(n)
    ph = phase_of(f * (1 + 0.6 * np.exp(-t / 0.02)))
    low = np.sin(ph) * np.exp(-t / 0.11)
    dull = lp(rng.normal(0, 1, n), 380) * np.exp(-t / 0.05)
    out = norm(low) + 0.8 * dull / (np.abs(dull).max() + 1e-9)
    rustle = bp(rng.normal(0, 1, n), 500, 3000) * np.exp(-t / 0.06)
    out += cloth * rustle / (np.abs(rustle).max() + 1e-9)
    return norm(out * onset(t, 0.001) * fade_end(n, 0.06))


# ── rooms ────────────────────────────────────────────────────────────────────

ROOMS = {"room": (0.55, 0.7, 0.008), "yard": (1.1, 1.3, 0.015), "hall": (2.4, 2.6, 0.03)}


@lru_cache(maxsize=None)
def room_ir(kind: str) -> np.ndarray:
    rt, length, pre = ROOMS[kind]
    rng = rng_for("ir_" + kind)
    n = N(length)
    t = T(n)
    raw = rng.normal(0, 1, (n, 2))
    low = lp(raw, 1800) * (10 ** (-3 * t / rt))[:, None]
    high = hp(raw, 1800) * (10 ** (-3 * t / (rt * 0.4)))[:, None]
    ir = low + 0.6 * high
    ir *= onset(t, 0.01)[:, None]
    ir = np.concatenate([np.zeros((N(pre), 2)), ir])
    for d, g in ((0.011, 0.5), (0.019, 0.35), (0.031, 0.25)):
        k = N(pre + d)
        if k < len(ir):
            ir[k, 0] += g * 30
            ir[k + N(0.0023), 1] += g * 30
    return ir / np.sqrt((ir ** 2).sum(axis=0).mean())


def finish(x: np.ndarray, room="room", wet=0.18, tail=0.3) -> np.ndarray:
    """One-shot: room, band limits, silent edges. Returns stereo float."""
    x = to_stereo(x)
    x = np.concatenate([x, np.zeros((N(tail), 2))])
    ir = room_ir(room)
    mono = x.mean(axis=1)
    w = np.column_stack([fftconvolve(mono, ir[:, c])[: len(x)] for c in (0, 1)])
    y = x + wet * w * 0.35
    y = lp(hp(y, 35), 8500, 4)
    n = len(y)
    y *= (onset(T(n), 0.0015) * fade_end(n, 0.04))[:, None]
    y[0] = 0
    y[-1] = 0
    return y


def finish_loop(x: np.ndarray, n_loop: int, room="yard", wet=0.2, send=None, send_room=None) -> np.ndarray:
    """Fold tails onto the start, then circular reverb and circular filters."""
    x = to_stereo(x)
    y = x[:n_loop].copy()
    rest = x[n_loop:]
    while len(rest):
        k = min(len(rest), n_loop)
        y[:k] += rest[:k]
        rest = rest[k:]
    src = y.mean(axis=1)
    if send is not None:
        s = send[:n_loop].copy()
        r = send[n_loop:]
        while len(r):
            k = min(len(r), n_loop)
            s[:k] += r[:k]
            r = r[k:]
        src = src + s
    ir = room_ir(send_room or room)
    spec = np.fft.rfft(src)
    w = np.empty_like(y)
    for c in (0, 1):
        h = np.zeros(n_loop)
        h[: min(len(ir), n_loop)] = ir[: n_loop, c]
        w[:, c] = np.fft.irfft(spec * np.fft.rfft(h), n_loop)
    del spec
    y = y + wet * w * 0.35
    return circ(lambda z: lp(hp(z, 32), 9000, 4), y)


def write_wav(path: Path, x: np.ndarray) -> None:  # noqa: D103
    path.parent.mkdir(parents=True, exist_ok=True)
    assert np.abs(x).max() < 0.95, (path.name, np.abs(x).max())
    wavfile.write(path, SR, np.int16(np.round(np.clip(x, -1, 1) * 32767)))


def at_peak(x: np.ndarray, dbfs: float) -> np.ndarray:
    return x * gain_db(dbfs) / (np.abs(x).max() + 1e-12)


def trim_tail(x: np.ndarray, floor_dbfs: float = -52.0, keep: float = 0.03) -> np.ndarray:
    """Cut a one-shot after its last sample above `floor_dbfs` (+ a short cosine fade).

    Run after levelling, so the floor is absolute: what is cut is below hearing
    at any sensible volume, and the folder stays inside its size budget.
    """
    loud = np.nonzero(np.abs(x).max(axis=1) > gain_db(floor_dbfs))[0]
    end = min(len(x), (loud[-1] if len(loud) else 0) + N(keep))
    y = x[:end].copy()
    y *= fade_end(len(y), keep)[:, None]
    y[-1] = 0
    return y


def _k_weighting():
    """BS.1770 K-weighting at 44.1 kHz: +4 dB high shelf at 1.5 kHz, then a 38 Hz high-pass."""
    a_ = 10 ** (4.0 / 40)
    w0 = 2 * np.pi * 1500 / SR
    q = 1 / np.sqrt(2)
    al, c = np.sin(w0) / (2 * q), np.cos(w0)
    b1 = [a_ * ((a_ + 1) + (a_ - 1) * c + 2 * np.sqrt(a_) * al), -2 * a_ * ((a_ - 1) + (a_ + 1) * c),
          a_ * ((a_ + 1) + (a_ - 1) * c - 2 * np.sqrt(a_) * al)]
    a1 = [(a_ + 1) - (a_ - 1) * c + 2 * np.sqrt(a_) * al, 2 * ((a_ - 1) - (a_ + 1) * c),
          (a_ + 1) - (a_ - 1) * c - 2 * np.sqrt(a_) * al]
    w0 = 2 * np.pi * 38 / SR
    al, c = np.sin(w0) / (2 * 0.5), np.cos(w0)
    b2, a2 = [(1 + c) / 2, -(1 + c), (1 + c) / 2], [1 + al, -2 * c, 1 - al]
    return (np.array(b1) / a1[0], np.array(a1) / a1[0]), (np.array(b2) / a2[0], np.array(a2) / a2[0])


_KW = _k_weighting()


_PHONE = butter(4, 350, btype="highpass", fs=SR, output="sos")


def loudness(x: np.ndarray, phone: bool = False) -> tuple[float, float]:
    """(integrated, momentary max) LUFS: 400 ms blocks, 75 % overlap, absolute + relative gate.
    `phone` first runs a 4th-order 350 Hz high-pass (roughly a phone speaker)."""
    x = to_stereo(x)
    if phone:
        x = sosfilt(_PHONE, x, axis=0)
    y = lfilter(*_KW[1], lfilter(*_KW[0], x, axis=0), axis=0)
    blk, hop = N(0.4), N(0.1)
    if len(y) <= blk:
        v = -0.691 + 10 * np.log10(max(np.mean(y ** 2, axis=0).sum(), 1e-20))
        return v, v
    z = np.array([np.mean(y[i : i + blk] ** 2, axis=0).sum() for i in range(0, len(y) - blk + 1, hop)])
    lj = -0.691 + 10 * np.log10(np.maximum(z, 1e-20))
    rel = -0.691 + 10 * np.log10(z[lj > -70].mean()) - 10
    return float(-0.691 + 10 * np.log10(z[(lj > -70) & (lj > rel)].mean())), float(lj.max())


def lufs(x: np.ndarray) -> float:
    return loudness(x)[0]


def rms_left_db(x: np.ndarray) -> float:
    return float(20 * np.log10(np.sqrt(np.mean(to_stereo(x)[:, 0] ** 2)) + 1e-12))


def ladder_fit(xs: list[np.ndarray], vols: list[float], first_lufs: float, step: float = 0.8,
               ceiling_dbfs: float = -1.3) -> list[np.ndarray]:
    """Level a ladder of stings so that, AS PLAYED (file x Sound.svelte volume), every rung is at
    least `step` above the one below on integrated and momentary-max loudness, on the same two
    through a phone-speaker high-pass, and on one-channel RMS. The first rung sits at
    `first_lufs` integrated; each later rung gets the smallest gain that clears all four."""
    out: list[np.ndarray] = []
    prev = None
    for x, v in zip(xs, vols):
        off = 20 * np.log10(v)
        for _ in range(5):
            (i_, m_), (_, pm) = loudness(x), loudness(x, phone=True)
            r_ = rms_left_db(x)
            if prev is None:
                need = first_lufs - (i_ + off)
            else:
                need = max(prev[0] + step - (i_ + off), prev[1] + step - (m_ + off),
                           prev[2] + step - (pm + off), prev[3] + step / 2 - r_)
            if abs(need) < 0.05:
                break
            x = limit(x * gain_db(need + (0.0 if prev is None else 0.05)), ceiling_dbfs)
        x = limit(x, ceiling_dbfs)
        (i_, m_), (_, pm) = loudness(x), loudness(x, phone=True)
        prev = (i_ + off, m_ + off, pm + off, rms_left_db(x))
        out.append(x)
    return out


def limit(x: np.ndarray, ceiling_dbfs: float) -> np.ndarray:
    """Transparent peak limiter: a gain curve that is the 10 ms moving minimum of the needed
    reduction, then averaged over the same 10 ms, so every peak is guaranteed under the ceiling."""
    ceil = gain_db(ceiling_dbfs)
    need = np.minimum(1.0, ceil / np.maximum(np.abs(x).max(axis=1), 1e-12))
    w = N(0.01) | 1
    g = uniform_filter1d(minimum_filter1d(need, w), w)
    return x * g[:, None]


def fit_lufs(x: np.ndarray, target: float, ceiling_dbfs: float = -1.3) -> np.ndarray:
    """Bring a sting to `target` LUFS, limiting peaks above the ceiling (three passes)."""
    for _ in range(3):
        x = limit(x * gain_db(target - lufs(x)), ceiling_dbfs)
    return x


def fit_rms_row(xs: list[np.ndarray], targets_db: list[float], ceiling_dbfs: float = -2.0) -> list[np.ndarray]:
    """A row that plays as one gesture: each member to its planned one-channel RMS, then ONE
    common gain if the loudest peak would pass the ceiling - the planned ramp stays intact."""
    ys = [x * gain_db(t) / np.sqrt(np.mean(x[:, 0] ** 2)) for x, t in zip(xs, targets_db)]
    pk = max(np.abs(y).max() for y in ys)
    g = min(1.0, gain_db(ceiling_dbfs) / pk)
    return [y * g for y in ys]


def level_group(xs: list[np.ndarray], top_dbfs: float) -> list[np.ndarray]:
    """One gain for the whole group, from its loudest member: the ramp stays as built."""
    g = gain_db(top_dbfs) / max(np.abs(x).max() for x in xs)
    return [x * g for x in xs]


# ── cue builders: interface and reels ───────────────────────────────────────

def s_btn():
    r = rng_for("btn")
    x = np.zeros(N(0.1))
    mix(x, wood_knock(r, 880, 0.06, click=0.7), 0)
    return at_peak(finish(x, "room", 0.08, 0.03), -9)


def s_spin():
    """Spin: the thumb pushes the guard (a small steel click) and the blade sighs out an inch."""
    r = rng_for("spin")
    x = np.zeros((N(0.38), 2))
    mix(x, blade_ring(2350, 0.12, r, 0.03), 0.0, 0.4)
    mix(x, wood_knock(r, 640, 0.06, 0.8), 0.0, 0.48)
    mix(x, scrape(0.16, 1200, 2400, r) * 0.18, 0.03, 1.0, 0.15)
    mix(x, swish(0.22, 300, 900, r, 0.4, 1.2) * 0.2, 0.05, 1.0, -0.2)
    return at_peak(finish(x, "room", 0.12, 0.05), -6)


def s_reel_stop():
    """Generic landing (fallback / symbols landing): a muted hollow wood block."""
    r = rng_for("reel_stop")
    x = np.zeros(N(0.18))
    mix(x, wood_knock(r, 330, 0.12, 0.35), 0)
    mix(x, taiko("shime", r, 0.12, 0.7) * 0.25, 0)
    return at_peak(finish(x, "room", 0.1, 0.04), -6)


def s_clappers():
    """clapper_1..5: hyoshigi, one per reel, each a little higher and a little brighter."""
    xs = []
    for i in range(5):
        r = rng_for(f"clapper_{i + 1}")
        x = np.zeros((N(0.2), 2))
        mix(x, hyoshigi(r, 1.0 + 0.035 * i, 0.16), 0, 0.9 + 0.025 * i, -0.3 + 0.15 * i)
        mix(x, taiko("chu", r, 0.15, 1.1) * 0.18, 0)
        xs.append(finish(x, "room", 0.12, 0.04))
    # an even row, a quarter dB brighter each reel
    return dict(zip([f"clapper_{i}" for i in range(1, 6)], fit_rms_row(xs, [-24.0 + 0.25 * i for i in range(5)], -3.0)))


def s_reel_stop_block():
    """A heavy landing (teased reel, an expanding reel, the cut, a blade striking a cell)."""
    r = rng_for("reel_stop_block")
    x = np.zeros((N(0.42), 2))
    mix(x, taiko("odaiko", r, 0.35) * 0.9, 0)
    mix(x, hyoshigi(r, 0.8, 0.16), 0, 0.55, 0.1)
    mix(x, wood_knock(r, 160, 0.2, 0.5) * 0.5, 0.004)
    return at_peak(finish(x, "room", 0.2, 0.08), -3)


def s_scatters():
    """Scatter landings: a koto note that climbs the scale, a rin above; drums join on 4 and 5."""
    notes = [59, 60, 65, 71, 76]
    lens = [0.7, 0.75, 0.8, 0.88, 0.95]
    xs = []
    for i, (m, d) in enumerate(zip(notes, lens)):
        r = rng_for(f"scatter_{i + 1}")
        x = np.zeros((N(d), 2))
        mix(x, haas(koto(hz(m), d, r) * 0.9, 7), 0)
        mix(x, rin(hz(m + 24), d, r) * (0.28 + 0.05 * i), 0.01, 1.0, 0.35)
        if i >= 2:
            mix(x, koto(hz(m + 12), d - 0.06, r) * 0.45, 0.06, 1.0, 0.3)
        if i >= 3:
            mix(x, taiko("chu", r, 0.5) * (0.35 + 0.15 * (i - 3)), 0)
        if i == 4:
            mix(x, suzu(0.5, 30, r), 0.02, 0.12, -0.3)
        xs.append(finish(x, "yard", 0.25, 0.08))
    # one gesture: a planned +1.2 dB a step (one-channel RMS), one shared ceiling
    return dict(zip([f"scatter_{i}" for i in range(1, 6)], fit_rms_row(xs, [-20.0 + 1.2 * i for i in range(5)], -1.5)))


# ── features ─────────────────────────────────────────────────────────────────

def s_multiplier_stamp(name: str, tune: float = 1.0, peak: float = -3.0):
    """multiplier_stamp (sfx_multiplier_landing): a chu-daiko stamp, a guard click, a rin over it."""
    r = rng_for(name)
    x = np.zeros((N(0.55), 2))
    mix(x, taiko("chu", r, 0.4, tune) * 0.9, 0)
    mix(x, blade_ring(1900 * tune, 0.1, r, 0.025) * 0.35, 0.002, 1.0, 0.2)
    mix(x, rin(hz(83) * tune, 0.5, r) * 0.3, 0.012, 1.0, -0.25)
    return at_peak(finish(x, "room", 0.18, 0.1), peak)


def s_volley_expand():
    """The FIRE cell grows into the reel (0.2 s) and the flame frame flares (0.6 s)."""
    r = rng_for("volley_expand")
    x = np.zeros((N(0.8), 2))
    mix(x, swish(0.5, 250, 1800, r, 0.75, 1.1) * 0.35, 0, 1.0, -0.2)
    mix(x, taiko("chu", r, 0.5) * 0.6, 0.2)
    burn = moving_band(0.5, lambda u: 400 + 700 * u, 1.2, r) * np.sin(np.pi * np.linspace(0, 1, N(0.5))) ** 2
    mix(x, burn * 0.18, 0.25, 1.0, 0.2)
    mix(x, paper(0.5, lambda u: 40 + 300 * np.sin(np.pi * u), r, 1200, 4500) * 0.5, 0.25, 1.0, 0.3)
    mix(x, flute(hz(76), 0.42, r, scoop=-180, vib=0, breath=0.9, attack=0.25, release=0.12, chiff=0.0) * 0.18, 0.2, 1.0, -0.3)
    return at_peak(finish(x, "yard", 0.2, 0.12), -4)


def s_volley_multiplier():
    """1.37 s: the multiplier slams onto its plate and her fans snap open."""
    r = rng_for("volley_multiplier")
    x = np.zeros((N(0.7), 2))
    mix(x, taiko("odaiko", r, 0.55) * 0.8, 0)
    fan = swish(0.09, 700, 3000, r, 0.3, 0.8) * 0.4 + paper(0.09, lambda u: 900, r) * 0.9
    mix(x, fan, 0.0, 1.0, -0.45)
    mix(x, fan[::-1] * 0.2 + swish(0.09, 800, 3200, rng_for("volley_multiplier_b"), 0.3, 0.8) * 0.4, 0.02, 1.0, 0.45)
    mix(x, shamisen(hz(52), 0.5, r, sawari=0.8) * 0.45, 0.01, 1.0, 0.1)
    mix(x, rin(hz(84), 0.6, r) * 0.25, 0.03)
    return at_peak(finish(x, "yard", 0.2, 0.12), -2.5)


def s_kunai_throw():
    """A blade leaves the hand: a short spinning whistle (the flight is 0.1 s)."""
    r = rng_for("kunai_throw")
    n = N(0.16)
    t = T(n)
    w = swish(0.16, 1400, 2600, r, 0.35, 0.5)
    flutter = 0.6 + 0.4 * np.sin(2 * np.pi * 38 * t)
    x = np.zeros((n, 2))
    mix(x, w * flutter * 0.6, 0, 1.0, -0.4)
    mix(x, w * flutter * 0.4, 0.004, 1.0, 0.4)
    return at_peak(finish(x, "yard", 0.1, 0.06), -6)


def s_kunai_hits():
    """kunai_hit_1..3: the blade thunks into the cell (wood bite, a short steel quiver)."""
    xs = []
    for i in range(3):
        r = rng_for(f"kunai_hit_{i + 1}")
        x = np.zeros((N(0.3), 2))
        tune = (1.0, 1.06, 0.95)[i]
        mix(x, wood_knock(r, 240 * tune, 0.2, 0.9), 0, 0.9, (-0.2, 0.15, 0.0)[i])
        mix(x, taiko("chu", r, 0.25, 1.4 * tune) * 0.35, 0)
        q = blade_ring(1600 * tune, 0.25, r, 0.08)
        q *= 0.65 + 0.35 * np.sin(2 * np.pi * (21 + 3 * i) * T(len(q)))
        mix(x, q * 0.22, 0.003, 1.0, 0.25)
        xs.append(finish(x, "room", 0.15, 0.06))
    return dict(zip([f"kunai_hit_{i}" for i in range(1, 4)], fit_rms_row(xs, [-20.5, -20.5, -20.5], -2.5)))


def s_wild_pop():
    """The cell bursts (0.18 s) and shows WILD: a paper burst and a bright rin."""
    r = rng_for("wild_pop")
    x = np.zeros((N(0.5), 2))
    mix(x, paper(0.12, lambda u: 900 * (1 - u) + 60, r, 900, 4800) * 0.55, 0, 1.0, -0.2)
    mix(x, swish(0.15, 900, 2800, r, 0.15, 0.9) * 0.25, 0, 1.0, 0.2)
    mix(x, rin(hz(88), 0.45, r) * 0.45, 0.03, 1.0, 0.15)
    mix(x, koto(hz(76), 0.4, r) * 0.3, 0.03, 1.0, -0.15)
    return at_peak(finish(x, "yard", 0.2, 0.1), -4)


def s_duel_expand():
    """The VS cell grows into the reel (0.22 s): wind, one low drum, one buzzing string."""
    r = rng_for("duel_expand")
    x = np.zeros((N(0.92), 2))
    mix(x, swish(0.7, 180, 700, r, 0.3, 1.4) * 0.3, 0, 1.0, -0.3)
    mix(x, swish(0.7, 200, 650, rng_for("duel_expand_b"), 0.35, 1.4) * 0.25, 0.01, 1.0, 0.3)
    mix(x, taiko("odaiko", r, 0.6) * 0.75, 0.2)
    mix(x, shamisen(hz(40), 0.68, r, sawari=0.9, bend=30) * 0.5, 0.22, 1.0, 0.0)
    return at_peak(finish(x, "yard", 0.22, 0.12), -4)


def s_duel_multiplier():
    """0.40 s: both multipliers slam, the lower one 0.08 s later."""
    r = rng_for("duel_multiplier")
    x = np.zeros((N(0.6), 2))
    mix(x, taiko("chu", r, 0.4, 1.05) * 0.85, 0, 1.0, -0.15)
    mix(x, taiko("chu", r, 0.4, 0.92) * 0.85, 0.08, 1.0, 0.15)
    mix(x, hyoshigi(r, 0.9, 0.12, second=False) * 0.3, 0, 1.0, -0.25)
    mix(x, hyoshigi(r, 0.85, 0.12, second=False) * 0.3, 0.08, 1.0, 0.25)
    mix(x, shamisen(hz(53), 0.5, r) * 0.25, 0.08)
    return at_peak(finish(x, "room", 0.18, 0.08), -3)


def s_duel_flash():
    """1.20 s: the white flash - a bright steel 'kiin' that hangs in the air."""
    r = rng_for("duel_flash")
    x = np.zeros((N(0.7), 2))
    mix(x, haas(blade_ring(1480, 0.65, r, 0.32) * 0.5, 11), 0)
    mix(x, blade_ring(1530, 0.6, rng_for("duel_flash_b"), 0.25) * 0.3, 0.004, 1.0, 0.4)
    mix(x, hyoshigi(r, 1.1, 0.15) * 0.45, 0)
    mix(x, swish(0.25, 2400, 1200, r, 0.05, 0.8) * 0.12, 0)
    return at_peak(finish(x, "hall", 0.25, 0.1), -5)


def s_sword_draw():
    """1.25 s: the winner draws; the blade clears the scabbard at ~0.33 s (the cut is at 1.60)."""
    r = rng_for("sword_draw")
    x = np.zeros((N(0.55), 2))
    mix(x, blade_ring(2100, 0.08, r, 0.02) * 0.3, 0)  # koiguchi: the guard pushed off
    mix(x, scrape(0.32, 900, 2600, r) * 0.32, 0.02, 1.0, 0.1)
    mix(x, haas(blade_ring(1240, 0.22, r, 0.12) * 0.45, 8), 0.33)
    return at_peak(finish(x, "yard", 0.15, 0.08), -5)


def s_sword_cut():
    """1.60 s (duel cut): one stroke through air, the bite, a low drum under it, the blade rings."""
    r = rng_for("sword_cut")
    x = np.zeros((N(0.9), 2))
    sw = swish(0.2, 3200, 500, r, 0.55, 0.7)
    mix(x, sw * 0.5, 0, 1.0, -0.5)
    mix(x, sw * 0.35, 0.006, 1.0, 0.5)
    tear = bp(r.normal(0, 1, N(0.06)), 1500, 4500) * np.exp(-T(N(0.06)) / 0.012)
    mix(x, tear / np.abs(tear).max() * 0.5, 0.1)
    mix(x, taiko("odaiko", r, 0.7) * 0.85, 0.1)
    mix(x, haas(blade_ring(1180, 0.65, r, 0.22) * 0.32, 10), 0.11)
    return at_peak(finish(x, "yard", 0.2, 0.12), -2.0)


def s_duel_fall():
    """The loser goes down: cloth (0-0.3 s), the body hits the ground at 0.30 s, the sword after."""
    r = rng_for("duel_fall")
    x = np.zeros((N(1.0), 2))
    rustle = moving_band(0.32, lambda u: 900 + 600 * u, 1.3, r) * np.linspace(0.1, 1, N(0.32)) ** 2
    mix(x, rustle * 0.15, 0, 1.0, 0.1)
    mix(x, thud(r, 62, 0.45, 0.35), 0.3, 0.9)
    mix(x, thud(r, 80, 0.3, 0.5) * 0.4, 0.42, 1.0, 0.1)
    for k, (dt, f) in enumerate(((0.48, 1350), (0.56, 1420), (0.61, 1300))):
        mix(x, blade_ring(f, 0.28, r, 0.06), dt, 0.32 - 0.07 * k, 0.35)
        mix(x, wood_knock(r, 300, 0.05, 0.6), dt, 0.12, 0.35)
    return at_peak(finish(x, "yard", 0.18, 0.1), -4)


def s_duel_winner():
    """Winner portrait (~3.2 s on the code timeline): a shamisen flourish lands on a drum and a rin."""
    r = rng_for("duel_winner")
    x = np.zeros((N(1.3), 2))
    for i, m in enumerate((52, 53, 57, 59)):
        mix(x, shamisen(hz(m), 0.3, r, sawari=0.4) * (0.4 + 0.05 * i), 0.055 * i, 1.0, -0.15)
    mix(x, haas(shamisen(hz(64), 0.9, r, sawari=0.8) * 0.6, 9), 0.24)
    mix(x, taiko("odaiko", r, 0.8) * 0.75, 0.24)
    mix(x, taiko("chu", r, 0.4) * 0.35, 0.24)
    mix(x, rin(hz(88), 1.0, r) * 0.3, 0.26, 1.0, 0.3)
    return at_peak(finish(x, "yard", 0.22, 0.12), -2.5)


def s_door_slide():
    """0.45-0.95 s: two paper doors slide apart and knock into their stops."""
    r = rng_for("door_slide")
    x = np.zeros((N(0.65), 2))
    mix(x, runner(0.5, r) * 0.3, 0, 1.0, -0.55)
    mix(x, runner(0.5, rng_for("door_slide_b")) * 0.3, 0.015, 1.0, 0.55)
    mix(x, paper(0.5, lambda u: 50 * np.sin(np.pi * u) + 5, r, 1500, 4000) * 0.2, 0)
    mix(x, wood_knock(r, 190, 0.12, 0.4) * 0.6, 0.48, 1.0, -0.5)
    mix(x, wood_knock(r, 200, 0.12, 0.4) * 0.55, 0.5, 1.0, 0.5)
    return at_peak(finish(x, "room", 0.2, 0.08), -6)


def s_slash_startle():
    """1.15 s: the seated man notices - a sagging shoulder-drum 'pon' and a bent string."""
    r = rng_for("slash_startle")
    x = np.zeros((N(0.5), 2))
    mix(x, tsuzumi(r, 300, -5, 0.45) * 0.8, 0)
    mix(x, shamisen(hz(53), 0.46, r, sawari=0.9, bend=-60) * 0.45, 0.01, 1.0, 0.2)
    mix(x, paper(0.08, lambda u: 500, r, 400, 2400) * 0.3, 0.0, 1.0, -0.2)
    return at_peak(finish(x, "room", 0.2, 0.06), -4.5)


def s_slash_cut():
    """1.55 s (SLASH): the flash and the one cut, heavier than the duel's, the room answers."""
    r = rng_for("slash_cut")
    x = np.zeros((N(1.0), 2))
    sw = swish(0.14, 3600, 420, r, 0.5, 0.7)
    mix(x, sw * 0.6, 0, 1.0, 0.5)
    mix(x, sw * 0.42, 0.007, 1.0, -0.5)
    tear = bp(r.normal(0, 1, N(0.08)), 1300, 4200) * np.exp(-T(N(0.08)) / 0.015)
    mix(x, tear / np.abs(tear).max() * 0.55, 0.07)
    mix(x, taiko("odaiko", r, 0.85) * 0.95, 0.07)
    mix(x, hyoshigi(r, 0.75, 0.2) * 0.4, 0.07)
    mix(x, haas(blade_ring(1090, 0.85, r, 0.3) * 0.35, 12), 0.08)
    return at_peak(finish(x, "room", 0.3, 0.12), -1.8)


def s_meter_fill():
    """A WILD fills one slot of the meter: a rising koto press-bend and a small rin."""
    r = rng_for("meter_fill")
    x = np.zeros((N(0.45), 2))
    mix(x, koto(hz(71), 0.42, r, bend=(0.03, 1.0, 0.1)) * 0.7, 0, 1.0, -0.1)
    mix(x, rin(hz(95), 0.38, r) * 0.25, 0.02, 1.0, 0.3)
    mix(x, taiko("shime", r, 0.15) * 0.3, 0)
    return at_peak(finish(x, "room", 0.18, 0.06), -6)


def s_slash_unlock():
    """Full meter, SLASH SPIN unlocked (+3): a double clap, a drum run, the motif's top note on a bell."""
    r = rng_for("slash_unlock")
    x = np.zeros((N(1.4), 2))
    mix(x, hyoshigi(r, 1.0, 0.2), 0, 0.7, -0.3)
    mix(x, hyoshigi(r, 1.0, 0.2), 0.16, 0.75, 0.3)
    for i, dt in enumerate((0.3, 0.38, 0.44, 0.49, 0.53)):
        mix(x, taiko("shime", r, 0.15) * (0.3 + 0.08 * i), dt, 1.0, 0.2)
    mix(x, taiko("odaiko", r, 0.8) * 0.85, 0.58)
    mix(x, haas(shamisen(hz(64), 0.8, r, sawari=0.9) * 0.55, 9), 0.58)
    mix(x, kane(hz(64), 0.8, r, 0.15) * 0.35, 0.58, 1.0, 0.2)
    mix(x, suzu(0.6, 30, r), 0.6, 0.1, -0.3)
    return at_peak(finish(x, "yard", 0.25, 0.15), -2.0)


def s_score_previews():
    """The board frame burns for 1.7 s before a 100x+ win; the big take (500x+) adds odaiko and bell."""
    out = []
    for big in (False, True):
        name = "score_preview_big" if big else "score_preview"
        r = rng_for(name)
        dur = 1.7
        n = N(dur)
        u = np.linspace(0, 1, n)
        x = np.zeros((n, 2))
        burn = moving_band(dur, lambda v: 300 + 900 * v, 1.4, r) * (0.25 + 0.75 * u ** 1.5)
        mix(x, burn * 0.16, 0, 1.0, -0.2)
        mix(x, paper(dur, lambda v: 40 + 400 * v ** 1.5, r, 1000, 4500) * 0.45, 0, 1.0, 0.25)
        # shime roll accelerating, getting louder
        tt, k = 0.0, 0
        while tt < 1.52:
            v = tt / 1.52
            mix(x, taiko("shime", r, 0.12, 1.0 + 0.1 * v) * (0.12 + 0.35 * v), tt, 1.0, 0.3 * (-1) ** k)
            tt += 0.16 - 0.11 * v
            k += 1
        # shamisen tremolo climbing the scale
        for i, m in enumerate((40, 41, 45, 47, 48, 52, 53, 57)):
            for j in range(3):
                t0 = 0.17 * i + 0.057 * j
                if t0 < 1.5:
                    mix(x, shamisen(hz(m + (12 if big else 0)), 0.2, r, sawari=0.5) * (0.12 + 0.2 * t0 / 1.5), t0, 1.0, 0.1)
        mix(x, taiko("odaiko" if big else "chu", r, 0.5) * 0.8, 1.52)
        mix(x, hyoshigi(r, 0.9, 0.17) * 0.5, 1.52, 1.0, 0.0)
        if big:
            mix(x, taiko("odaiko", r, 0.5) * 0.5, 0.0)
            mix(x, taiko("odaiko", r, 0.5) * 0.6, 0.85)
            hum = kane(hz(40), 1.7, r, 0.0) * np.linspace(0, 1, n) ** 2
            mix(x, hum * 0.35, 0)
        y = finish(x, "yard", 0.22, 0.0)
        y *= fade_end(len(y), 0.12)[:, None]
        out.append(y * (0.82 if not big else 1.0))
    return dict(zip(["score_preview", "score_preview_big"], level_group(out, -1.5)))


def s_poster_tear():
    """A wanted poster ripped off the board."""
    r = rng_for("poster_tear")
    x = np.zeros((N(0.6), 2))
    rip = paper(0.38, lambda u: 300 + 1600 * np.sin(np.pi * u), r, 700, 4200)
    rip += moving_band(0.38, lambda u: 1200 + 1800 * u, 1.0, r) * 0.05 * np.sin(np.pi * np.linspace(0, 1, N(0.38)))
    mix(x, rip * 0.6, 0.02, 1.0, -0.3)
    mix(x, swish(0.2, 500, 1500, r, 0.4, 1.0) * 0.15, 0.32, 1.0, 0.4)
    mix(x, wood_knock(r, 260, 0.08, 0.5) * 0.2, 0.0)
    return at_peak(finish(x, "room", 0.15, 0.08), -5)


# ── game flow ────────────────────────────────────────────────────────────────

def s_wild_charge():
    """WILD forecast (sfx_anticipation): a shamisen tremolo and a shime roll that swell together."""
    r = rng_for("wild_charge")
    x = np.zeros((N(1.0), 2))
    tt = 0.0
    k = 0
    while tt < 0.85:
        v = tt / 0.85
        mix(x, shamisen(hz(40 + (1 if k % 2 else 0)), 0.18, r, sawari=0.6) * (0.15 + 0.35 * v), tt, 1.0, -0.15)
        mix(x, taiko("shime", r, 0.1) * (0.08 + 0.3 * v), tt + 0.02, 1.0, 0.25)
        tt += 0.075 - 0.03 * v
        k += 1
    mix(x, flute(hz(77), 0.8, r, scoop=-250, vib=0, breath=0.8, attack=0.6, release=0.1, chiff=0) * 0.22, 0.12, 1.0, -0.3)
    mix(x, taiko("chu", r, 0.3) * 0.5, 0.86)
    return at_peak(finish(x, "yard", 0.2, 0.0) * fade_end(N(1.0), 0.1)[:, None], -4)


def s_wild_release():
    """Reveal accent (sfx_scatter_win_v2: FG trigger, trans_out, duel flash, slash cut): blade 'shing' + drum."""
    r = rng_for("wild_release")
    x = np.zeros((N(0.9), 2))
    mix(x, scrape(0.18, 1500, 3000, r) * 0.25, 0, 1.0, 0.2)
    mix(x, haas(blade_ring(1380, 0.7, r, 0.26) * 0.45, 9), 0.16)
    mix(x, taiko("odaiko", r, 0.6) * 0.75, 0.16)
    mix(x, hyoshigi(r, 1.05, 0.16) * 0.35, 0.16, 1.0, -0.2)
    return at_peak(finish(x, "yard", 0.22, 0.1), -2.5)


def s_board_number():
    """board_number: a 10-25x win number on the board: two shamisen notes up and a rin."""
    # seed string kept from the file's first name (ladder_step) so a rebuild stays bit-identical
    r = rng_for("ladder_step")
    x = np.zeros((N(0.9), 2))
    mix(x, shamisen(hz(59), 0.3, r) * 0.5, 0, 1.0, -0.1)
    mix(x, haas(shamisen(hz(64), 0.7, r, sawari=0.7) * 0.6, 8), 0.11)
    mix(x, taiko("chu", r, 0.4) * 0.45, 0.11)
    mix(x, rin(hz(88), 0.75, r) * 0.3, 0.12, 1.0, 0.3)
    return at_peak(finish(x, "yard", 0.22, 0.1), -4)


def s_plus_spins():
    """+3 spins: three koto notes up (one per spin) and a rin."""
    r = rng_for("plus_spins")
    x = np.zeros((N(0.9), 2))
    for i, m in enumerate((69, 71, 76)):
        mix(x, koto(hz(m), 0.6, r) * (0.55 + 0.1 * i), 0.1 * i, 1.0, -0.3 + 0.3 * i)
        mix(x, taiko("shime", r, 0.12) * 0.25, 0.1 * i, 1.0, 0.2)
    mix(x, rin(hz(88), 0.6, r) * 0.35, 0.2, 1.0, 0.2)
    return at_peak(finish(x, "yard", 0.22, 0.1), -4)


def s_line_win():
    """Lines paid: a soft koto fourth (B4 to E5) with a small bell on top."""
    r = rng_for("line_win")
    x = np.zeros((N(0.7), 2))
    mix(x, koto(hz(71), 0.5, r) * 0.45, 0, 1.0, -0.2)
    mix(x, koto(hz(76), 0.6, r) * 0.55, 0.09, 1.0, 0.2)
    mix(x, rin(hz(95), 0.55, r) * 0.2, 0.1, 1.0, 0.35)
    return at_peak(finish(x, "yard", 0.2, 0.08), -8.5)


def s_feature_bell():
    """Free game triggered: the temple bell is struck, small bells shiver after it."""
    r = rng_for("feature_bell")
    x = np.zeros((N(1.3), 2))
    mix(x, haas(kane(hz(55), 1.3, r, 0.45), 13), 0)
    mix(x, taiko("odaiko", r, 0.6) * 0.45, 0)
    mix(x, suzu(0.9, 26, r, shape=lambda u: 1 - u), 0.05, 0.1, 0.3)
    return at_peak(finish(x, "hall", 0.25, 0.0) * fade_end(N(1.3), 0.3)[:, None], -2.5)


def s_transition():
    """The scene wipe: a long blade-swept gust across the stereo field, a drum where it crosses."""
    r = rng_for("transition")
    x = np.zeros((N(1.2), 2))
    n = N(1.1)
    g = swish(1.1, 220, 2400, r, 0.55, 1.2)
    p = np.linspace(-0.9, 0.9, n)
    a = (p + 1) * np.pi / 4
    x[:n, 0] += 0.4 * g * np.cos(a)
    x[:n, 1] += 0.4 * g * np.sin(a)
    mix(x, paper(1.0, lambda u: 220 * np.sin(np.pi * u) + 10, r, 1200, 4000) * 0.35, 0.1)
    mix(x, taiko("odaiko", r, 0.6) * 0.65, 0.6)
    mix(x, flute(hz(81), 0.5, r, scoop=-300, vib=0, breath=0.7, attack=0.3, release=0.2) * 0.15, 0.3, 1.0, 0.3)
    return at_peak(finish(x, "yard", 0.2, 0.0) * fade_end(N(1.2), 0.15)[:, None], -3.5)


def s_fs_intro():
    """Free game intro: a double clap, the flute plays the motif's head, drum and bell under it."""
    r = rng_for("fs_intro")
    x = np.zeros((N(1.85), 2))
    mix(x, hyoshigi(r, 1.0, 0.2), 0, 0.6, -0.25)
    mix(x, hyoshigi(r, 1.0, 0.2), 0.2, 0.65, 0.25)
    mix(x, taiko("odaiko", r, 0.9) * 0.8, 0.45)
    mix(x, kane(hz(52), 1.5, r, 0.2) * 0.3, 0.45, 1.0, 0.15)
    for m, t0, d in ((71, 0.45, 0.32), (72, 0.75, 0.25), (71, 0.98, 0.25), (76, 1.2, 0.62)):
        mix(x, flute(hz(m), d, r, scoop=-60, vib=16, breath=0.35, attack=0.04, release=0.2, chiff=0.35) * 0.4, t0, 1.0, -0.2)
    mix(x, shamisen(hz(52), 0.8, r, sawari=0.8) * 0.4, 1.2, 1.0, 0.2)
    mix(x, taiko("chu", r, 0.4) * 0.5, 1.2)
    return at_peak(finish(x, "yard", 0.28, 0.0) * fade_end(N(1.85), 0.3)[:, None], -2.5)


def s_fs_outro():
    """Free game total: the koto walks down the scale to E and the bell closes it."""
    r = rng_for("fs_outro")
    x = np.zeros((N(1.85), 2))
    for i, m in enumerate((76, 72, 71, 69, 65, 64)):
        mix(x, koto(hz(m), 0.9 if i == 5 else 0.5, r) * (0.55 + 0.05 * i), 0.13 * i, 1.0, 0.3 - 0.1 * i)
    mix(x, taiko("chu", r, 0.5) * 0.5, 0.65)
    mix(x, kane(hz(64), 1.2, r, 0.25) * 0.45, 0.65, 1.0, 0.1)
    mix(x, rin(hz(88), 1.2, r) * 0.25, 0.68, 1.0, 0.35)
    return at_peak(finish(x, "hall", 0.25, 0.0) * fade_end(N(1.85), 0.35)[:, None], -2.5)


# The ladder as PLAYED: Sound.svelte plays BIG..MAX at volume 0.86 / 0.88 / 0.90 / 0.92 / 0.94.
# BIG sits at -16 LUFS integrated as played (the outgoing set had -15.9) and every tier clears the one below (ladder_fit).
# Line win sits about 3 LU under BIG, the count-up bed (played at 0.8) about 4 LU under it.
TIER_VOLUMES = (0.86, 0.88, 0.90, 0.92, 0.94)
TIER_FIRST_LUFS = -16.0
BED_LUFS = -19.5


def s_tiers():
    """BIG / SUPER / MEGA / EPIC / MAX stings: each adds a layer and is longer than the last."""
    lens = [1.3, 1.55, 1.8, 2.05, 2.3]
    names = ["win_tier_big", "win_tier_super", "win_tier_mega", "win_tier_epic", "win_tier_max"]
    xs = []
    for lvl, (name, d) in enumerate(zip(names, lens)):
        r = rng_for(name)
        x = np.zeros((N(d), 2))
        # pickup run on the shamisen, lands on E
        run = (52, 53, 57, 59)
        for i, m in enumerate(run):
            mix(x, shamisen(hz(m + (12 if lvl >= 2 else 0)), 0.25, r, sawari=0.5) * (0.35 + 0.05 * i), 0.05 * i, 1.0, -0.2)
        land = 0.22
        mix(x, haas(shamisen(hz(64), d - land, r, sawari=0.9) * 0.55, 9), land)
        mix(x, taiko("odaiko", r, 0.9) * (0.45 + 0.15 * lvl), land)
        mix(x, rin(hz(88), min(1.2, d - land), r) * 0.25, land + 0.02, 1.0, 0.1)
        if lvl >= 1:
            for i, m in enumerate((64, 65, 69, 71, 72, 76)):  # koto sweep up
                mix(x, koto(hz(m + 12), 0.5, r) * 0.3, land + 0.04 + 0.03 * i, 1.0, -0.4 + 0.16 * i)
            mix(x, taiko("odaiko", r, 0.6) * 0.55, land + 0.35)
            mix(x, taiko("chu", r, 0.4) * 0.6, land + 0.5)
        if lvl >= 2:
            mix(x, kane(hz(52), d - land, r, 0.3) * 0.4, land, 1.0, 0.1)
            mix(x, flute(hz(76), 0.9, r, scoop=-80, vib=18, attack=0.05, release=0.3, chiff=0.4) * 0.3, land + 0.5, 1.0, -0.3)
        if lvl >= 3:
            mix(x, hyoshigi(r, 0.95, 0.2) * 0.5, 0, 1.0, -0.3)
            for i in range(6):
                mix(x, taiko("shime", r, 0.12) * (0.25 + 0.05 * i), land + 0.8 + 0.07 * i, 1.0, 0.25)
            mix(x, taiko("odaiko", r, 0.9) * 0.7, land + 1.25)
        if lvl >= 4:
            mix(x, suzu(d - land, 30, r, shape=lambda u: 1 - 0.7 * u), land, 0.12, -0.35)
            mix(x, kane(hz(64), d - land - 1.2, r, 0.3) * 0.45, land + 1.25, 1.0, -0.1)
            mix(x, haas(shamisen(hz(76), d - land - 1.25, r, sawari=0.9) * 0.45, 9, lead=1), land + 1.25)
        y = finish(x, "hall", 0.22, 0.0)
        y *= fade_end(len(y), 0.3)[:, None]
        xs.append(y)
    return dict(zip(names, ladder_fit(xs, list(TIER_VOLUMES), TIER_FIRST_LUFS)))


def s_win_cap():
    """MAX WIN reached: a drum roll into the temple bell, a double clap to close."""
    r = rng_for("win_cap")
    x = np.zeros((N(2.0), 2))
    tt = 0.0
    while tt < 0.5:
        v = tt / 0.5
        mix(x, taiko("chu", r, 0.25) * (0.25 + 0.4 * v), tt, 1.0, 0.3 * np.sin(30 * tt))
        tt += 0.07 - 0.03 * v
    mix(x, taiko("odaiko", r, 1.0) * 0.9, 0.52)
    mix(x, haas(kane(hz(52), 1.48, r, 0.5) * 0.75, 13), 0.52)
    mix(x, haas(shamisen(hz(64), 1.1, r, sawari=0.9) * 0.4, 9, lead=1), 0.52)
    mix(x, suzu(1.3, 30, r, shape=lambda u: 1 - u), 0.55, 0.12, -0.3)
    mix(x, hyoshigi(r, 1.0, 0.2) * 0.55, 1.45, 1.0, -0.2)
    mix(x, hyoshigi(r, 1.0, 0.2) * 0.6, 1.62, 1.0, 0.2)
    return at_peak(finish(x, "hall", 0.25, 0.0) * fade_end(N(2.0), 0.3)[:, None], -1.3)


def s_coin_shimmer(length=1.6):
    """Count-up bed (loop): koto tremolo on B4 / E5 sixteenths and a faint suzu rustle."""
    r = rng_for("coin_shimmer")
    n = N(length)
    x = np.zeros((n + N(1.0), 2))
    step = length / 16
    cache = {m: [koto(hz(m), 0.5, r) for _ in range(2)] for m in (71, 76, 83)}
    for i in range(16):
        m = (76, 71, 76, 83)[i % 4]
        mix(x, cache[m][i % 2] * (0.45 if i % 4 == 0 else 0.3), i * step, 1.0, 0.25 if i % 2 else -0.25)
    bells = suzu(length + 1.0, 18, r)
    bells[n:] = 0  # the bells are drawn on the loop only; their tails fold back
    mix(x, bells, 0, 0.08)
    y = finish_loop(x, n, "yard", 0.3)
    return y * gain_db(BED_LUFS - lufs(np.tile(y, (3, 1))))


def s_reel_tension(length=1.2):
    """Spare loop (the anticipation bed): low E-F shamisen tremolo and a shime roll."""
    r = rng_for("reel_tension")
    n = N(length)
    x = np.zeros((n + N(0.8), 2))
    steps = 16
    step = length / steps
    for i in range(steps):
        mix(x, shamisen(hz(40 + (i // 2) % 2), 0.25, r, sawari=0.7) * 0.35, i * step, 1.0, -0.2)
        mix(x, taiko("shime", r, 0.12, 0.9) * (0.25 if i % 4 else 0.4), i * step + 0.01, 1.0, 0.25)
    mix(x, taiko("chu", r, 0.5) * 0.5, 0)
    mix(x, taiko("chu", r, 0.5) * 0.4, length / 2)
    return at_peak(finish_loop(x, n, "room", 0.25), -5)


# ── music ────────────────────────────────────────────────────────────────────

# the motif, four bars: (beat, midi, beats)
MOTIF = [
    [(0, 59, 1), (1, 60, 0.5), (1.5, 59, 0.5), (2, 53, 1.5), (3.5, 52, 0.5)],
    [(0, 57, 0.5), (0.5, 59, 0.5), (1, 60, 1), (2, 64, 2)],
    [(0, 65, 1), (1, 64, 0.5), (1.5, 60, 0.5), (2, 59, 2)],
    [(0, 57, 1), (1, 53, 1), (2, 52, 2)],
]


class Score:
    """A loop buffer plus a reverb send; notes are cached per (instrument, pitch, length, take)."""

    def __init__(self, name: str, bpm: float, bars: int):
        self.r = rng_for(name)
        self.beat = 60 / bpm
        self.length = bars * 4 * self.beat
        self.n = N(self.length)
        self.buf = np.zeros((self.n + N(4.0), 2))
        self.send = np.zeros(self.n + N(4.0))
        self.cache: dict = {}

    def at(self, bar, beat):
        return (bar * 4 + beat) * self.beat

    def note(self, key, make, t, g, pos=0.0, send=0.2, width=0.0):
        take = int(self.r.integers(0, 3))
        k = key + (take,)
        if k not in self.cache:
            self.cache[k] = make(np.random.default_rng([SEED, zlib.crc32(repr(k).encode())]))
        sig = self.cache[k]
        t = max(0.0, t + self.r.normal(0, 0.004))
        g *= 1 + self.r.normal(0, 0.06)
        st = haas(sig, width) if width else to_stereo(sig, pos)
        mix(self.buf, st, t, g)
        mix(self.send, sig, t, g * send)

    def sham(self, bar, beat, m, beats, g, pos=-0.15, sawari=0.55):
        d = min(1.6, max(0.25, beats * self.beat + 0.15))
        self.note(("sham", m, round(d, 2), sawari), lambda r: shamisen(hz(m), d, r, sawari=sawari), self.at(bar, beat), g, pos, 0.2, 7.0 if pos == 0 else 0.0)

    def koto(self, bar, beat, m, beats, g, pos=0.35, bend=None):
        d = min(2.4, max(0.4, beats * self.beat + 0.4))
        self.note(("koto", m, round(d, 2), bend), lambda r: koto(hz(m), d, r, bend=bend), self.at(bar, beat), g, pos, 0.3)

    def flute(self, bar, beat, m, beats, g, pos=-0.3):
        d = beats * self.beat + 0.05
        self.note(("flute", m, round(d, 2)), lambda r: flute(hz(m), d, r, attack=min(0.12, d / 4), release=min(0.35, d / 3)), self.at(bar, beat), g, pos, 0.45)

    def drum(self, bar, beat, kind, g, pos=0.0, tune=1.0):
        self.note(("drum", kind, tune), lambda r: taiko(kind, r, None, tune), self.at(bar, beat), g, pos, 0.12)

    def clap(self, bar, beat, g, pos=0.0):
        self.note(("clap",), lambda r: hyoshigi(r, 1.0, 0.2), self.at(bar, beat), g, pos, 0.3)

    def motif(self, bar0, inst, g, transpose=0, stretch=1, pos=None):
        for i, bar in enumerate(MOTIF):
            for beat, m, beats in bar:
                b = (i * 4 + beat) * stretch
                fn = getattr(self, inst)
                kw = {} if pos is None else {"pos": pos}
                fn(bar0 + int(b // 4), b % 4, m + transpose, beats * stretch, g, **kw)

    def bed(self, lo, hi, level):
        """Circular wind bed: band noise with a slow swell of whole cycles over the loop."""
        x = circ(lambda z: bp(z, lo, hi), self.r.normal(0, 1, self.n))
        u = np.arange(self.n) / self.n
        sw = 0.6 + 0.4 * np.sin(2 * np.pi * 3 * u) * np.sin(2 * np.pi * 2 * u + 1)
        x = x / np.std(x) * sw * level
        d = N(0.013)
        self.buf[: self.n, 0] += x
        self.buf[: self.n, 1] += np.roll(x, d) * 0.9

    def render(self, rms_db=-22.0, room="yard", wet=0.25):
        y = finish_loop(self.buf, self.n, room, wet, send=self.send)
        rms = np.sqrt(np.mean(y[:, 0] ** 2))
        y *= gain_db(rms_db) / rms
        pk = np.abs(y).max()
        if pk > gain_db(-1.5):  # gentle soft knee on the loudest hits only
            th = gain_db(-4.0)
            a = np.abs(y)
            over = a > th
            y[over] = np.sign(y[over]) * (th + (gain_db(-1.5) - th) * np.tanh((a[over] - th) / (gain_db(-1.5) - th)))
        return y


def bgm_base():
    s = Score("bgm_base", 84, 18)
    s.bed(250, 900, 0.006)
    for bar in range(18):
        if bar in (0, 6, 10, 14):
            s.drum(bar, 0, "odaiko", 0.55)
        s.drum(bar, 0, "chu", 0.32 if 2 <= bar < 16 else 0.22, 0.1)
        if 6 <= bar < 16:
            s.drum(bar, 2.5, "chu", 0.16, 0.1)
        if 10 <= bar < 16:
            s.drum(bar, 3, "shime", 0.1, 0.35)
    s.clap(0, 0, 0.3)
    # open-string ostinato (E2 B2 C3 B2), sparse
    ost = [(0, 40), (1.5, 47), (2, 48), (3.5, 47)]
    for bar in list(range(0, 2)) + list(range(6, 14)):
        for beat, m in ost:
            s.sham(bar, beat, m, 1.0, 0.32 if beat == 0 else 0.2, pos=-0.35, sawari=0.4)
    for bar in range(2, 6):
        s.sham(bar, 0, 40, 2.0, 0.3, pos=-0.35, sawari=0.4)
    s.motif(2, "sham", 0.5, pos=0)  # bars 2-5: shamisen states the motif
    arps = {6: [64, 71, 72, 76], 7: [65, 69, 72, 77], 8: [64, 71, 72, 76], 9: [57, 64, 65, 71]}
    for bar, notes in arps.items():  # koto answers
        for i, m in enumerate(notes):
            s.koto(bar, i * 0.25, m, 1.5, 0.25 + 0.04 * i)
        s.koto(bar, 2, notes[1], 2, 0.3, bend=(0.25, 1.0, 0.15) if bar == 9 else None)
    s.motif(10, "flute", 0.32, transpose=12)  # bars 10-13: the flute takes it
    s.motif(14, "sham", 0.42, pos=0)
    for i, bar in enumerate(MOTIF[2:]):  # bars 14-15: koto doubles the answer
        for beat, m, beats in bar:
            s.koto(14 + i, beat, m + 12, beats, 0.25)
    s.sham(16, 0, 52, 2.5, 0.4, pos=0)
    s.sham(16, 2.5, 47, 1.5, 0.3, pos=0)
    s.flute(16, 2, 64, 5.0, 0.18)
    s.drum(17, 3.5, "shime", 0.14, 0.3)
    return s.render(-22.0)


def bgm_feature():
    s = Score("bgm_feature", 126, 24)
    s.bed(300, 1100, 0.004)
    shime = [(0, 0.8), (0.5, 0.3), (1, 0.55), (1.5, 0.3), (2, 0.7), (2.5, 0.3), (3, 0.55), (3.5, 0.45)]
    for bar in range(24):
        if bar < 20:
            s.drum(bar, 0, "odaiko", 0.62)
            s.drum(bar, 2, "odaiko", 0.42)
            if bar % 4 == 3:
                s.drum(bar, 3.5, "odaiko", 0.38)
            s.drum(bar, 1, "chu", 0.3, -0.15)
            s.drum(bar, 3, "chu", 0.3, -0.15)
            for beat, g in shime:
                s.drum(bar, beat, "shime", 0.22 * g, 0.3)
            if bar % 2:
                s.drum(bar, 3.75, "shime", 0.1, 0.3)
        elif bar < 22:
            s.drum(bar, 0, "odaiko", 0.55)
            s.drum(bar, 2.5, "chu", 0.25)
        else:
            for k in range(16):
                s.drum(bar, k * 0.25, "shime", 0.06 + 0.012 * (k + 16 * (bar - 22)), 0.3 * (-1) ** k)
            if bar == 23:
                s.drum(bar, 3.5, "odaiko", 0.4)
    s.clap(0, 0, 0.32)
    s.clap(20, 0, 0.35, -0.2)
    s.clap(23, 2, 0.3, 0.2)
    s.clap(23, 3, 0.34, -0.2)
    pattern = [52, 52, 59, 52, 53, 52, 59, 57]
    for bar in range(20):
        for i, m in enumerate(pattern):
            s.sham(bar, i * 0.5, m - 12, 0.5, 0.26 if i % 2 == 0 else 0.17, pos=-0.4, sawari=0.35)
    s.motif(4, "sham", 0.5, pos=0)
    s.motif(8, "sham", 0.46, pos=0)
    for i, bar in enumerate(MOTIF):
        for beat, m, beats in bar:
            s.koto(8 + i, beat, m + 12, beats, 0.24)
    s.motif(12, "flute", 0.34, transpose=12, stretch=2)
    for bar in range(12, 20):
        s.koto(bar, 0, (64, 65, 64, 57)[bar % 4], 1.0, 0.2)
        s.koto(bar, 0.25, (71, 72, 71, 64)[bar % 4], 1.0, 0.18)
    for i, (beat, m, beats) in enumerate(MOTIF[3]):
        s.koto(20, beat, m + 12, beats, 0.3)
        s.koto(21, beat, m + 12, beats, 0.22)
    s.sham(22, 0, 40, 4.0, 0.35, pos=0)
    return s.render(-21.5)


def bgm_slash():
    s = Score("bgm_slash", 126, 8)
    for bar in range(8):
        for beat in range(4):
            s.drum(bar, beat, "odaiko", 0.6 if beat == 0 else 0.4)
            s.drum(bar, beat + 0.5, "chu", 0.18, -0.2)
        for k in range(16):
            s.drum(bar, k * 0.25, "shime", 0.07 if k % 4 else 0.16, 0.3)
        lo, hi = (52, 53) if bar < 4 else (57, 59)
        for k in range(16):
            s.sham(bar, k * 0.25, lo if k % 2 == 0 else hi, 0.25, 0.2 + (0.08 if k % 4 == 0 else 0), pos=-0.3, sawari=0.6)
    s.clap(0, 0, 0.35)
    s.clap(4, 0, 0.32)
    s.flute(0, 0.5, 77, 15.0, 0.3)
    s.flute(4, 0.5, 76, 11.0, 0.3)
    s.flute(7, 0, 71, 2.0, 0.25)
    s.flute(7, 2, 72, 1.9, 0.27)
    return s.render(-21.0, room="room", wet=0.22)


def write_m4a(name: str, y: np.ndarray) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / f"{name}.wav"
        wavfile.write(wav, SR, np.int16(np.round(np.clip(y, -1, 1) * 32767)))
        dst = OUT / f"{name}.m4a"
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", str(BITRATE), str(wav), str(dst)], check=True)
    print(f"  {dst.relative_to(ROOT)}  {len(y) / SR:6.2f}s  {dst.stat().st_size // 1024} KB")


# ── build ────────────────────────────────────────────────────────────────────

LOOPS = {"coin_shimmer", "reel_tension"}

def build_sfx() -> dict[str, np.ndarray]:
    sfx: dict[str, np.ndarray] = {}
    sfx["btn"] = s_btn()
    sfx["spin"] = s_spin()
    sfx["reel_stop"] = s_reel_stop()
    sfx["reel_stop_block"] = s_reel_stop_block()
    # seed name "vial_fill" kept from the file's first name so a rebuild stays bit-identical
    sfx["multiplier_stamp"] = s_multiplier_stamp("vial_fill")
    sfx.update(s_scatters())
    sfx["wild_charge"] = s_wild_charge()
    sfx["wild_release"] = s_wild_release()
    sfx["board_number"] = s_board_number()
    sfx["plus_spins"] = s_plus_spins()
    sfx["line_win"] = s_line_win()
    sfx["feature_bell"] = s_feature_bell()
    sfx["transition"] = s_transition()
    sfx["fs_intro"] = s_fs_intro()
    sfx["fs_outro"] = s_fs_outro()
    sfx.update(s_tiers())
    sfx["win_cap"] = s_win_cap()
    sfx["coin_shimmer"] = s_coin_shimmer()
    sfx["reel_tension"] = s_reel_tension()
    # new cues
    sfx["volley_expand"] = s_volley_expand()
    sfx["volley_multiplier"] = s_volley_multiplier()
    sfx["kunai_throw"] = s_kunai_throw()
    sfx.update(s_kunai_hits())
    sfx["wild_pop"] = s_wild_pop()
    sfx["duel_expand"] = s_duel_expand()
    sfx["duel_multiplier"] = s_duel_multiplier()
    sfx["duel_flash"] = s_duel_flash()
    sfx["sword_draw"] = s_sword_draw()
    sfx["sword_cut"] = s_sword_cut()
    sfx["duel_fall"] = s_duel_fall()
    sfx["duel_winner"] = s_duel_winner()
    sfx["door_slide"] = s_door_slide()
    sfx["slash_startle"] = s_slash_startle()
    sfx["slash_cut"] = s_slash_cut()
    sfx["slash_multiplier"] = s_multiplier_stamp("slash_multiplier", 0.94, -2.5)
    sfx["meter_fill"] = s_meter_fill()
    sfx["slash_unlock"] = s_slash_unlock()
    sfx.update(s_score_previews())
    sfx["poster_tear"] = s_poster_tear()
    sfx.update(s_clappers())
    return sfx


def build_preview(sfx: dict[str, np.ndarray], music: dict[str, np.ndarray]) -> None:
    """Strings the cues together in game order; writes preview_1114.m4a and the cue sheet."""
    total = 95.0  # working buffer; trimmed to the last cue + 0.7 s below
    buf = np.zeros((N(total), 2))
    sheet: list[str] = []

    def put(name, t, g=1.0, note=""):
        src = sfx[name] if name in sfx else None
        mix(buf, src, t, g)
        sheet.append(f"{t:6.2f}  {name}{'  - ' + note if note else ''}")

    def put_music(name, t, start, dur, note):
        y = music[name][N(start) : N(start + dur)].copy()
        y *= (np.minimum(1, np.arange(len(y)) / N(0.6)) * fade_end(len(y), 1.2))[:, None]
        mix(buf, y, t)
        sheet.append(f"{t:6.2f}  {name} {start:.0f}-{start + dur:.0f} s of the loop  - {note}")

    t = 0.5
    put_music("bgm_base", t, 0, 11, "base game music")
    t += 11.5
    put("btn", t, note="button")
    put("spin", t + 0.5, note="spin")
    for i in range(5):
        put(f"clapper_{i + 1}", t + 1.4 + 0.22 * i, note=f"reel {i + 1} stops")
    put("line_win", t + 2.7, note="line win")
    put("board_number", t + 3.7, note="10-25x number on the board")
    t += 5.3
    put("wild_charge", t, note="WILD forecast")
    t += 1.4
    v0 = t
    put("volley_expand", v0, note="VOLLEY: FIRE cell grows into the reel")
    put("volley_multiplier", v0 + 0.2 + 1.37, note="VOLLEY multiplier slams (+1.57)")
    for i in range(3):
        th = v0 + 0.2 + 1.37 + 1.0 + 0.4 * i
        put("kunai_throw", th, note=f"throw {i + 1}")
        put(f"kunai_hit_{i + 1}", th + 0.1, note=f"blade {i + 1} thunks in")
        put("wild_pop", th + 0.13, 0.8, note="cell turns WILD")
        put("meter_fill", th + 0.3, 0.8, note="meter slot fills (super free game)")
    t = v0 + 0.2 + 1.37 + 1.0 + 0.8 + 1.2
    d0 = t
    put("duel_expand", d0, note="DUEL: VS cell grows into the reel")
    put("duel_multiplier", d0 + 0.4, note="both multipliers slam (+0.40)")
    put("duel_flash", d0 + 1.2, note="white flash (+1.20)")
    put("sword_draw", d0 + 1.25, note="winner draws (+1.25)")
    put("sword_cut", d0 + 1.5, note="the cut: file starts +1.50, the bite lands on the cut frame +1.60")
    put("duel_fall", d0 + 2.1, note="loser falls, hits the ground at +2.40")
    put("duel_winner", d0 + 3.18, note="winner portrait (+3.18)")
    t = d0 + 5.0
    put("score_preview", t, note="score preview (100x+): frame burns 1.7 s")
    put("win_tier_big", t + 1.7, note="BIG WIN")
    for k in range(3):
        mix(buf, sfx["coin_shimmer"] * 0.55, t + 1.7 + 1.6 * k)
    sheet.append(f"{t + 1.7:6.2f}  coin_shimmer x3 (count-up bed, 0.55)")
    t += 6.8
    put("feature_bell", t, note="free game triggered")
    put("wild_release", t + 0.6, note="trigger reveal accent")
    put("transition", t + 1.8, note="scene wipe")
    put("fs_intro", t + 3.1, note="free game intro")
    t += 5.6
    put_music("bgm_feature", t, 0, 10, "free game music")
    t += 10.4
    put("plus_spins", t, note="+3 spins")
    for i in range(6):
        put("meter_fill", t + 1.2 + 0.35 * i, note=f"meter slot {i + 1}")
    put("slash_unlock", t + 3.5, note="meter full: SLASH SPIN unlocked")
    t += 5.4
    put_music("bgm_slash", t, 0, 6, "SLASH SPIN music")
    t += 6.4
    s0 = t
    put("door_slide", s0 + 0.45, note="SLASH: doors slide open (+0.45)")
    put("slash_startle", s0 + 1.15, note="the seated man startles (+1.15)")
    put("slash_cut", s0 + 1.48, note="the cut: file starts +1.48, the bite lands on the flash +1.55")
    put("slash_multiplier", s0 + 2.42, note="multiplier plate turns up (+2.42)")
    t = s0 + 3.6
    put("score_preview_big", t, note="score preview, 500x+ take")
    put("win_tier_super", t + 1.7, note="SUPER WIN")
    put("win_tier_mega", t + 1.7 + 3.0, note="MEGA WIN (3 s per level)")
    put("win_tier_epic", t + 1.7 + 6.0, note="spare tier (EPIC, not used by this game)")
    put("win_tier_max", t + 1.7 + 9.0, note="MAX WIN")
    put("win_cap", t + 1.7 + 12.0, note="win cap")
    t += 1.7 + 14.6
    put("fs_outro", t, note="free game total")
    put("poster_tear", t + 2.3, note="wanted poster torn")
    put("reel_stop", t + 3.2, note="spare generic landing")
    put("reel_stop_block", t + 3.6, note="heavy landing (teased reel)")
    put("multiplier_stamp", t + 4.2, note="multiplier stamp (sfx_multiplier_landing)")
    put("btn", t + 4.9, note="button")
    end = t + 5.6
    buf = buf[: N(end)]
    pk = np.abs(buf).max()
    if pk > gain_db(-1.0):
        buf *= gain_db(-1.0) / pk
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "preview.wav"
        wavfile.write(wav, SR, np.int16(np.round(buf * 32767)))
        dst = PREVIEW_DIR / "preview_1114.m4a"
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "128000", str(wav), str(dst)], check=True)
    head = [
        "Bounty Blade - audio preview 2026-11-14",
        "Built by apps/BountyBlade/design/generate_bounty_blade_audio.py (synthesized, no samples).",
        f"Length {end:.1f} s. Seconds below are where each file starts in the preview.",
        "Feature beats use the code timelines: VOLLEY t=0 is the FIRE cell growing,",
        "DUEL t=0 the VS cell growing, SLASH t=0 the KILL cell growing.",
        "",
    ]
    (PREVIEW_DIR / "preview_1114.txt").write_text("\n".join(head + sheet) + "\n")
    print(f"  {dst}  {end:.1f}s  {dst.stat().st_size // 1024} KB")


def main() -> None:
    print("sfx:")
    sfx = build_sfx()
    for name in sfx:
        if name not in LOOPS:
            sfx[name] = trim_tail(sfx[name])
    for name, y in sorted(sfx.items()):
        write_wav(SFX / f"{name}.wav", y)
    print(f"  {len(sfx)} files in {SFX.relative_to(ROOT)}")
    music = {}
    if "--no-music" not in sys.argv:
        print("music:")
        for name, fn in (("bgm_base", bgm_base), ("bgm_feature", bgm_feature), ("bgm_slash", bgm_slash)):
            music[name] = fn()
            write_m4a(name, music[name])
    if "--no-preview" not in sys.argv and music:
        print("preview:")
        build_preview(sfx, music)


if __name__ == "__main__":
    main()
