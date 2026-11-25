#!/usr/bin/env python3
"""Wild Alchemy WIN sounds, v2 (2026-11-12).

Stake approved the game on 2026-11-13 with one minor note: "Win sounds could be
better." This module rebuilds ONLY the nine win-related files, under the same
names, so the routing in src/components/Sound.svelte does not change:

    line_win            every paying spin (sfx_winlevel_small, once per winInfo)
    win_tier_big        BIG WIN plaque   (25x)      \
    win_tier_super      SUPER WIN plaque (50x)       |  one sting at the banner
    win_tier_mega       MEGA WIN plaque  (100x)      |  slam, over the count-up
    win_tier_epic       EPIC WIN plaque  (200x)      |
    win_tier_max        MAX WIN plaque   (20,000x)  /
    coin_shimmer        the count-up bed under every plaque (loop)
    fs_outro            free-game result panel
    win_cap             the max-win stop

Everything else in the set is still built by generate_wild_alchemy_audio.py,
which calls write_win_set() from here for these nine.

What was weak in v1 (measured 2026-11-12, left channel / BS.1770):
  * the line win was LOUDER than the BIG and SUPER stings at its peak moment
    (momentary max after routing volume: line -12.8, BIG -15.5, SUPER -14.0 LUFS)
  * the tier stings reached their peak 0.35-1.5 s late, after the banner slam
  * they were in D major (F#, C#) over music that sits on F and C naturals
  * the count-up bed was louder than the BIG/SUPER stings it accompanied
  * pure-sine partials, no air, no brass/organ, almost mono (L/R corr 0.82-0.96)

Palette (every sound is synthesised here, nothing is sampled):

  handbell   tuned bell: harmonic 1-2-3 core so the pitch is clear, inharmonic
             4.16/5.43/6.79/8.21 upper modes for the metal, each a beating
             doublet, plus a mallet strike
  crystal    struck glass: modes 1, 2.32, 4.25, 6.63, 9.38 (doublets) and a
             short glassy strike tick
  harp       plucked string: 24 slightly stretched partials, pluck-position
             weighting, upper partials die first, a nail transient
  brass      warm horn section: 3 detuned sawtooth voices whose upper
             harmonics only open as the swell grows, a 30-cent scoop into the
             note, delayed vibrato, tanh saturation, low-passed
  organ      flue pipes: 8'/4'/2-2/3'/2' ranks in two slightly detuned
             choruses, a pipe chiff, tremulant, gentle saturation
  choir      "aah": additive voices shaped by vowel formants, 4 detuned singers
             with their own vibrato, breath noise
  timpani    membrane modes 1, 1.50, 1.74, 2.0, 2.24, 2.49 with a pitch settle
             and a felt-mallet thump
  great bell the brass bowl from the v1 palette (inharmonic 1, 2.71, 5.12, 8.2)
  bubbles    the v1 Minnaert bubbles - the brew under the bigger wins
  sparkle    showers of high crystal grains, scattered in time and stereo
  riser      a reversed bell chord with a rising band of noise, sucked into
             the landing of the EPIC/MAX phrases
  room       convolution with a synthesised stereo hall (per-band decay,
             early reflections, decorrelated left/right) - width without
             Haas delays, so a phone speaker's mono fold-down stays intact

Harmony: every pitch is drawn from {A B C D E F}, the notes D Dorian (base
music, 80 bpm) and A harmonic minor (feature music, 104 bpm) share, so a win
can land over either track without a semitone clash (hz() asserts it). The
wins resolve on F major 7 with a lydian B (#11) - the "wonder" colour - and the
higher tiers travel there through A minor and D minor 9.

Levels: set by BS.1770 momentary-max loudness (channel powers summed, so the
decorrelated stereo does not comb-filter the measurement), then a smooth
look-ahead limiter keeps sample peaks under -1.5 dBFS. Targets are chosen so
that, AFTER the per-cue volumes in Sound.svelte's SPRITE_TO_CN (unchanged:
line 0.72, tiers 0.86..0.94, shimmer 0.8, outro/cap 1.0), the line win sits
3 LU under BIG and every tier is 0.9-1.5 LU above the one below, on headphones
and on a phone speaker alike; each tier is also longer than the one below. design/check_wild_alchemy_audio.py re-measures this
from the files and the routing.

Reproducible: one RNG per sound, seeded from SEED_V2 and the file name.

Run:  /Applications/anaconda3/bin/python3 design/generate_wild_alchemy_win_v2.py [--preview]
      --preview also writes phone previews (AAC .m4a) and the before/after
      reel to new-games/wild-alchemy/audio-win-v2/preview/.
"""

from __future__ import annotations

import sys
import zlib
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d
from scipy.signal import butter, fftconvolve, lfilter, resample_poly

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_wild_alchemy_audio as v1  # noqa: E402  (shared primitives)

SR = v1.SR
ROOT = v1.ROOT
SFX = v1.SFX
SEED_V2 = 20261112

n_of, t_of, midi, db, place, pan, ramp_env = v1.n_of, v1.t_of, v1.midi, v1.db, v1.place, v1.pan, v1.ramp_env
filt, sos_hp, sos_lp, sos_bp = v1.filt, v1.sos_hp, v1.sos_lp, v1.sos_bp

WIN_FILES = (
    "line_win",
    "win_tier_big",
    "win_tier_super",
    "win_tier_mega",
    "win_tier_epic",
    "win_tier_max",
    "coin_shimmer",
    "fs_outro",
    "win_cap",
)


def rng_for(name: str) -> np.random.Generator:
    return np.random.default_rng([SEED_V2, zlib.crc32(name.encode())])


# ── harmony guard ────────────────────────────────────────────────────────────
# A B C D E F: the pitch classes D Dorian and A harmonic minor have in common.
SHARED_PCS = {9, 11, 0, 2, 4, 5}


def hz(note: int) -> float:
    assert int(note) % 12 in SHARED_PCS, f"MIDI {note} is outside A-B-C-D-E-F (would clash with a music bed)"
    return midi(note)


# ── loudness (BS.1770-4) ─────────────────────────────────────────────────────

def _biquad(kind, gain_db, q, fc):
    a_ = 10 ** (gain_db / 40.0)
    w0 = 2 * np.pi * fc / SR
    alpha = np.sin(w0) / (2 * q)
    c = np.cos(w0)
    if kind == "shelf":
        b = [a_ * ((a_ + 1) + (a_ - 1) * c + 2 * np.sqrt(a_) * alpha), -2 * a_ * ((a_ - 1) + (a_ + 1) * c),
             a_ * ((a_ + 1) + (a_ - 1) * c - 2 * np.sqrt(a_) * alpha)]
        a = [(a_ + 1) - (a_ - 1) * c + 2 * np.sqrt(a_) * alpha, 2 * ((a_ - 1) - (a_ + 1) * c),
             (a_ + 1) - (a_ - 1) * c - 2 * np.sqrt(a_) * alpha]
    else:
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
        a = [1 + alpha, -2 * c, 1 - alpha]
    return np.array(b) / a[0], np.array(a) / a[0]


_KS = _biquad("shelf", 4.0, 1 / np.sqrt(2), 1500.0)
_KH = _biquad("hp", 0.0, 0.5, 38.0)


def loudness(x: np.ndarray) -> tuple[float, float]:
    """(integrated LUFS, momentary-max LUFS); channel powers summed (G = 1)."""
    if x.ndim == 1:
        x = np.column_stack((x, x))
    y = lfilter(*_KH, lfilter(*_KS, x, axis=0), axis=0)
    blk, hop = n_of(0.4), n_of(0.1)
    if len(y) <= blk:
        v = -0.691 + 10 * np.log10(max(np.mean(y ** 2, axis=0).sum(), 1e-20))
        return v, v
    zs = np.array([np.mean(y[s : s + blk] ** 2, axis=0).sum() for s in range(0, len(y) - blk + 1, hop)])
    lj = -0.691 + 10 * np.log10(np.maximum(zs, 1e-20))
    g1 = zs[lj > -70]
    rel = -0.691 + 10 * np.log10(g1.mean()) - 10
    g2 = zs[(lj > -70) & (lj > rel)]
    return float(-0.691 + 10 * np.log10(g2.mean())), float(lj.max())


_PHONE_HP = butter(4, 350, btype="highpass", fs=SR, output="sos")


def phone_loudness(x: np.ndarray) -> tuple[float, float]:
    """loudness() after a 4th-order 350 Hz high-pass: roughly what a phone
    speaker can reproduce."""
    return loudness(v1.filt(_PHONE_HP, x))


def blended_momentary(x: np.ndarray) -> float:
    """Mean of full-band and phone momentary max: the level target holds on
    headphones AND on a phone speaker, so the tier ramp survives both."""
    return 0.5 * (loudness(x)[1] + phone_loudness(x)[1])


def true_peak_db(x: np.ndarray) -> float:
    return 20 * np.log10(max(np.abs(resample_poly(x, 4, 1, axis=0)).max(), 1e-12))


# ── envelopes ────────────────────────────────────────────────────────────────

def adsr(n: int, attack: float, decay: float, sustain: float, release: float) -> np.ndarray:
    t = t_of(n)
    a = max(attack, 1e-3)
    rise = 1 - (1 - np.clip(t / a, 0, 1)) ** 2
    fall = sustain + (1 - sustain) * np.exp(-np.maximum(t - a, 0) / max(decay, 1e-3))
    env = np.where(t < a, rise, fall)
    r = min(n // 2, n_of(release))
    if r:
        env[-r:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, r)))
    return env


# ── instruments (mono, roughly equal loudness at amp=1; see CAL) ─────────────

def handbell(f, dur, amp=1.0, decay=1.4, rng=None, bright=1.0):
    rng = rng or np.random.default_rng(21)
    n = n_of(dur)
    t = t_of(n)
    out = np.zeros(n)
    for ratio, a in zip((1.0, 2.0, 3.0, 4.16, 5.43, 6.79, 8.21), (1.0, 0.2, 0.5, 0.2 * bright, 0.13 * bright, 0.07 * bright, 0.04 * bright)):
        fr = f * ratio
        if fr > 11000:
            continue
        d = decay / ratio ** 0.85
        beat = rng.uniform(0.4, 1.6)
        ph = rng.uniform(0, 2 * np.pi, 2)
        out += a * (np.sin(2 * np.pi * fr * t + ph[0]) + 0.6 * np.sin(2 * np.pi * (fr + beat) * t + ph[1])) * np.exp(-t / d)
    out *= np.minimum(1, t / 0.0015)
    fc = min(f * 3.2, 8000)
    out += 0.18 * bright * filt(sos_bp(fc * 0.6, min(fc * 1.5, 10000)), rng.normal(0, 1, n)) * np.exp(-t / 0.004)
    out *= ramp_env(n, 0, min(0.15, dur / 3))
    return amp * out * CAL["handbell"]


def crystal(f, dur, amp=1.0, decay=0.6, rng=None, click=0.06, attack=0.0015):
    rng = rng or np.random.default_rng(22)
    n = n_of(dur)
    t = t_of(n)
    out = np.zeros(n)
    for ratio, a in zip((1, 2.32, 4.25, 6.63, 9.38), (1, 0.42, 0.2, 0.09, 0.04)):
        fr = f * ratio
        if fr > 11000:
            continue
        d = decay / ratio ** 0.7
        ph = rng.uniform(0, 2 * np.pi, 2)
        beat = rng.uniform(0.7, 2.5)
        out += a * (np.sin(2 * np.pi * fr * t + ph[0]) + 0.5 * np.sin(2 * np.pi * (fr + beat) * t + ph[1])) * np.exp(-t / d)
    out *= np.minimum(1, t / attack)
    if click:
        out += click * filt(sos_bp(3000, 9000), rng.normal(0, 1, n)) * np.exp(-t / 0.0015)
    out *= ramp_env(n, 0, min(0.1, dur / 3))
    return amp * out * CAL["crystal"]


def harp(f, dur, amp=1.0, bright=1.0, rng=None):
    rng = rng or np.random.default_rng(23)
    n = n_of(dur)
    t = t_of(n)
    base_tau = 2.0 * (220.0 / f) ** 0.45
    out = np.zeros(n)
    for k in range(1, 25):
        fk = f * k * np.sqrt(1 + 0.00008 * k * k)
        if fk > 9500:
            break
        a = abs(np.sin(np.pi * k * 0.17)) / k ** (1.35 - 0.35 * bright)
        tau = base_tau / (1 + 0.45 * (k - 1) + fk / 3000)
        out += a * np.sin(2 * np.pi * fk * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / tau)
    out *= np.minimum(1, t / 0.0012)
    out += 0.1 * bright * filt(sos_bp(1200, 6000), rng.normal(0, 1, n)) * np.exp(-t / 0.004)
    out *= ramp_env(n, 0, min(0.08, dur / 3))
    return amp * out * CAL["harp"]


def brass(f, dur, amp=1.0, attack=0.08, release=0.3, bright=1.0, rng=None, sustain=0.8, voices=3):
    rng = rng or np.random.default_rng(24)
    n = n_of(dur)
    t = t_of(n)
    env = adsr(n, attack, 0.25, sustain, release)
    out = np.zeros(n)
    kmax = int(min(24, 5200 / f))
    for _ in range(voices):
        det = 2 ** (rng.uniform(-7, 7) / 1200)
        vr, vph = rng.uniform(4.8, 5.8), rng.uniform(0, 2 * np.pi)
        scoop = 2 ** (-0.3 / 12 * np.exp(-t / 0.03))
        vib = 1 + 0.004 * np.clip((t - 0.25) / 0.3, 0, 1) * np.sin(2 * np.pi * vr * t + vph)
        phase = 2 * np.pi * np.cumsum(f * det * scoop * vib) / SR + rng.uniform(0, 2 * np.pi)
        for k in range(1, kmax + 1):
            out += env ** (1 + 0.5 * (k - 1) / bright) * np.sin(k * phase) / k ** 0.9
    out /= np.abs(out).max() + 1e-12
    out = np.tanh(1.6 * out) / np.tanh(1.6)
    out = filt(sos_lp(min(4200, 9 * f + 1500), 2), out)
    out *= ramp_env(n, 0.002, 0.01)
    return amp * out * CAL["brass"]


def organ(f, dur, amp=1.0, attack=0.2, release=0.4, rng=None):
    rng = rng or np.random.default_rng(25)
    n = n_of(dur)
    t = t_of(n)
    ranks = [(1, 1.0), (2, 0.5), (3, 0.22), (4, 0.25), (5, 0.06), (6, 0.08), (8, 0.06)]
    if f >= 250:
        ranks.append((0.5, 0.35))
    out = np.zeros(n)
    for cents in (-1.2, 1.2):
        det = 2 ** (cents / 1200)
        for ratio, a in ranks:
            if f * ratio > 9000:
                continue
            out += a * np.sin(2 * np.pi * f * ratio * det * t + rng.uniform(0, 2 * np.pi))
    out *= 1 + 0.025 * np.sin(2 * np.pi * 5.4 * t)
    env = adsr(n, attack, 0.3, 1.0, release)
    fc = min(f * 4, 7000)
    chiff = filt(sos_bp(fc * 0.7, min(fc * 1.4, 10000)), rng.normal(0, 1, n)) * np.exp(-t / 0.025)
    out = out / (np.abs(out).max() + 1e-12) * env + 0.06 * chiff
    out = np.tanh(1.3 * out) / np.tanh(1.3)
    out *= ramp_env(n, 0.002, 0.01)
    return amp * out * CAL["organ"]


VOWEL_AH = ((750, 100, 1.0), (1150, 120, 0.55), (2600, 180, 0.22), (3300, 250, 0.1))


def choir(f, dur, amp=1.0, attack=0.4, release=0.6, rng=None, voices=4):
    rng = rng or np.random.default_rng(26)
    n = n_of(dur)
    t = t_of(n)
    env = adsr(n, attack, 0.4, 0.9, release)
    out = np.zeros(n)
    kmax = int(5000 / f)
    weights = []
    for k in range(1, kmax + 1):
        fk = f * k
        w = sum(g / (1 + ((fk - fc) / bw) ** 2) for fc, bw, g in VOWEL_AH) + 0.015
        weights.append(w / np.sqrt(k))
    for _ in range(voices):
        det = 2 ** (rng.uniform(-9, 9) / 1200)
        vr, vph = rng.uniform(5.0, 6.0), rng.uniform(0, 2 * np.pi)
        vib = 1 + 0.005 * np.clip(t / 0.5, 0, 1) * np.sin(2 * np.pi * vr * t + vph)
        phase = 2 * np.pi * np.cumsum(f * det * vib) / SR + rng.uniform(0, 2 * np.pi)
        for k, w in enumerate(weights, start=1):
            out += w * np.sin(k * phase)
    out /= np.abs(out).max() + 1e-12
    breath = filt(sos_bp(600, 3000), rng.normal(0, 1, n))
    out = (out + 0.03 * breath / (np.abs(breath).max() + 1e-12)) * env
    out *= ramp_env(n, 0.002, 0.01)
    return amp * out * CAL["choir"]


def timpani(f, dur, amp=1.0, rng=None):
    rng = rng or np.random.default_rng(27)
    n = n_of(dur)
    t = t_of(n)
    settle = 1 + 0.02 * np.exp(-t / 0.05)
    phase = 2 * np.pi * np.cumsum(f * settle) / SR
    out = np.zeros(n)
    for ratio, a, dk in ((1.0, 1.0, 1.0), (1.504, 0.75, 0.75), (1.742, 0.35, 0.6), (2.0, 0.5, 0.55), (2.245, 0.25, 0.45), (2.494, 0.2, 0.4)):
        out += a * np.sin(ratio * phase + rng.uniform(0, 2 * np.pi)) * np.exp(-t / (0.9 * dk))
    out *= np.minimum(1, t / 0.002)
    out += 0.5 * filt(sos_lp(1500, 2), rng.normal(0, 1, n)) * np.exp(-t / 0.006)
    out *= ramp_env(n, 0, min(0.2, dur / 3))
    return amp * out * CAL["timpani"]


def great_bell(f, dur, amp=1.0, decay=1.8, rng=None, strike=0.35):
    return amp * v1.bowl(f, dur, 1.0, decay, rng, strike) * CAL["great_bell"]


def riser(dur, notes, rng, noise=0.5):
    """A reversed bell chord with a rising band of noise; ends ON the landing."""
    n = n_of(dur)
    x = np.zeros(n)
    for note in notes:
        x += handbell(hz(note), dur, 0.5, decay=dur * 0.6, rng=rng, bright=0.8)
    x = x[::-1].copy()
    u = np.linspace(0, 1, n)
    x += noise * CAL["handbell"] * v1.shaped_noise(dur, lambda q: 700 * (6000 / 700) ** q, 0.9, rng) * u ** 3
    return x * ramp_env(n, 0.01, 0.006)


# Relative loudness trims, measured once with calibrate() (a 1.5 s note - C5
# for the bells/harp/choir, C4 for brass/organ, F2 for the drums - amp=1,
# momentary max) so that amp=1 means about -14 LUFS for every instrument. Re-run `generate_wild_alchemy_win_v2.py --calibrate` after
# changing an instrument.
CAL = {
    "handbell": 0.1436,
    "crystal": 0.3085,
    "harp": 0.3030,
    "brass": 0.2614,
    "organ": 0.2969,
    "choir": 0.4118,
    "timpani": 0.2204,
    "great_bell": 0.3088,
}


def calibrate() -> None:
    r = np.random.default_rng(0)
    probes = {
        "handbell": lambda: handbell(midi(72), 1.5, rng=r),
        "crystal": lambda: crystal(midi(72), 1.5, rng=r),
        "harp": lambda: harp(midi(72), 1.5, rng=r),
        "brass": lambda: brass(midi(60), 1.5, rng=r),
        "organ": lambda: organ(midi(60), 1.5, rng=r),
        "choir": lambda: choir(midi(72), 1.5, rng=r),
        "timpani": lambda: timpani(midi(41), 1.5, rng=r),
        "great_bell": lambda: great_bell(midi(41), 1.5, rng=r),
    }
    for name, make in probes.items():
        x = make()
        _, mm = loudness(x)
        print(f"  {name:11} momentary max {mm:6.1f} LUFS  -> CAL {CAL[name] * db(-14.0 - mm):.4f}")



# ── mixing ───────────────────────────────────────────────────────────────────

class Bus:
    """A stereo mix buffer; mono sources are equal-power panned (no delays)."""

    def __init__(self, seconds: float):
        self.x = np.zeros((n_of(seconds), 2))

    def add(self, sig: np.ndarray, at: float, gain: float = 1.0, p: float = 0.0) -> None:
        place(self.x, pan(sig, p) if sig.ndim == 1 else sig, at, gain)


def wide(make, r: np.random.Generator, spread: float = 0.55) -> np.ndarray:
    """Two independent renders (own detune/vibrato) panned apart: ensemble width
    that folds down to mono as a chorus, not as a comb filter."""
    a = make(np.random.default_rng(int(r.integers(1 << 31))))
    b = make(np.random.default_rng(int(r.integers(1 << 31))))
    m = min(len(a), len(b))
    return (pan(a[:m], -spread) + pan(b[:m], spread)) / np.sqrt(2)


def make_room(seconds: float, rt60: float, r: np.random.Generator, predelay: float = 0.014) -> np.ndarray:
    """Synthesised stereo hall IR: per-band decay (highs die first), a diffuse
    build-up, ten early reflections, independent noise per side."""
    n = n_of(seconds)
    t = t_of(n)
    tail = np.zeros((n, 2))
    bands = ((None, 500, 1.0), (500, 2000, 0.85), (2000, 6000, 0.6), (6000, None, 0.35))
    for ch in range(2):
        src = r.normal(0, 1, n)
        for lo, hi, k in bands:
            if lo is None:
                sos = sos_lp(hi, 4)
            elif hi is None:
                sos = butter(4, lo, btype="highpass", fs=SR, output="sos")
            else:
                sos = sos_bp(lo, hi, 2)
            tail[:, ch] += filt(sos, src) * np.exp(-6.91 * t / (rt60 * k))
    tail *= (1 - np.exp(-t / 0.012))[:, None]
    tail /= np.sqrt((tail ** 2).sum(axis=0))
    early = np.zeros((n, 2))
    for _ in range(10):
        d = n_of(r.uniform(0.004, 0.045))
        g = r.uniform(0.25, 0.7)
        side = r.uniform(0.15, 0.85)
        early[d, 0] += g * np.sqrt(side)
        early[d, 1] += g * np.sqrt(1 - side)
    early /= np.sqrt((early ** 2).sum(axis=0))
    return np.concatenate([np.zeros((n_of(predelay), 2)), tail + 0.55 * early])


def with_room(x: np.ndarray, room: np.ndarray, wet: float) -> np.ndarray:
    # the dry is equal-power panned with no delays, so the mono send is clean
    send = filt(sos_lp(7500, 2), filt(sos_hp(170), x.mean(axis=1)))
    wl = fftconvolve(send, room[:, 0])[: len(x)]
    wr = fftconvolve(send, room[:, 1])[: len(x)]
    return x + wet * np.column_stack((wl, wr))


def glue(x: np.ndarray, drive: float = 1.4) -> np.ndarray:
    """Gentle bus saturation: tanh on the peak-normalised mix."""
    pk = np.abs(x).max()
    return np.tanh(drive * x / pk) / np.tanh(drive) * pk


def limit(x: np.ndarray, ceiling_db: float) -> np.ndarray:
    """Smooth look-ahead peak limiter (gain falls 4 ms before a peak, never
    clips the waveform)."""
    level = np.abs(x).max(axis=1)
    gain = np.minimum(1.0, db(ceiling_db) / np.maximum(level, 1e-9))
    w = n_of(0.008) | 1
    gain = minimum_filter1d(gain, w)
    win = np.hanning(w)
    gain = np.convolve(gain, win / win.sum(), mode="same")
    return x * gain[:, None]


def air(x: np.ndarray, gain_db: float, fc: float = 4000.0) -> np.ndarray:
    """RBJ high shelf: lifts the glass and sparkle over the horns and organ."""
    b, a = _biquad("shelf", gain_db, 1 / np.sqrt(2), fc)
    return lfilter(b, a, x, axis=0)


def finish(x: np.ndarray, fade: float, air_db: float = 0.0) -> np.ndarray:
    x = filt(sos_hp(35), x)
    if air_db:
        x = air(x, air_db)
    x = filt(sos_lp(12000, 2), x)
    x = glue(x, 1.4)
    f = n_of(fade)
    x[-f:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, f)))[:, None]
    i = n_of(0.002)
    x[:i] *= np.linspace(0, 1, i)[:, None]
    return x


def level(x: np.ndarray, target: float, kind: str = "momentary", ceiling: float = -1.5):
    """Scale to a loudness target ("momentary" = blended_momentary, else
    integrated); a smooth limiter takes only the peaks that would cross
    `ceiling` dBFS. Returns (signal, limiter gain reduction dB)."""
    reduction = 0.0
    for _ in range(8):
        cur = blended_momentary(x) if kind == "momentary" else loudness(x)[0]
        x = x * db(target - cur)
        over = 20 * np.log10(np.abs(x).max()) - (ceiling - 0.2)
        if over <= 0 and true_peak_db(x) <= ceiling + 0.4:
            break
        reduction = max(reduction, over)
        x = limit(x, ceiling - 0.2)
    pk = np.abs(x).max()
    if pk > db(ceiling):
        x = x * db(ceiling) / pk
    tp = true_peak_db(x)
    if tp > -1.0:
        x = x * db(-1.0 - tp)
    return x, reduction


def fold(x: np.ndarray, n: int) -> np.ndarray:
    """Wrap everything past the loop end back onto the start."""
    out = np.zeros((n, 2))
    for s in range(0, len(x), n):
        chunk = x[s : s + n]
        out[: len(chunk)] += chunk
    return out


# ── phrase building blocks ───────────────────────────────────────────────────

SPARKLE_NOTES = (89, 93, 95, 96, 100, 101)  # F6 A6 B6 C7 E7 F7


def shower(bus: Bus, r, start: float, end: float, rate: float, amp: float, notes=SPARKLE_NOTES) -> None:
    """A shower of high crystal grains, thinning out towards `end`."""
    tt = start
    while True:
        tt += r.exponential(1 / rate)
        if tt >= end:
            break
        u = (tt - start) / (end - start)
        g = amp * r.uniform(0.35, 1.0) * (1 - 0.6 * u)
        grain = crystal(hz(notes[r.integers(len(notes))]), 0.5, 1.0, r.uniform(0.08, 0.22), r, click=0.02, attack=0.003)
        bus.add(grain, tt, g, r.uniform(-0.85, 0.85))


def brew(bus: Bus, r, start: float, dur: float, rate: float, amp: float) -> None:
    """The cauldron under the bigger wins (v1 Minnaert bubbles), swelling and fading."""
    b = v1.bubbles(dur, rate, 420, 1300, 1.0, r, shape=lambda u: 0.3 + 0.7 * np.sin(np.pi * u))
    bus.add(b, start, amp * 0.5, -0.35)
    b = v1.bubbles(dur, rate, 420, 1300, 1.0, r, shape=lambda u: 0.3 + 0.7 * np.sin(np.pi * u))
    bus.add(b, start, amp * 0.5, 0.35)


def impact(bus: Bus, r, stage: int) -> None:
    """The banner slam (Win.svelte flashes and shakes at 0-0.28 s): it lands
    with the picture, every tier, harder each tier."""
    at = 0.004
    # the drums are felt on headphones; on a phone speaker (nothing under
    # ~300 Hz) the bells and horns have to carry the hit, so they lead
    bus.add(timpani(hz(41), 1.8, 1.0, r), at, 0.4 + 0.07 * stage)                    # F2
    bus.add(timpani(hz(48), 1.4, 1.0, r), at + 0.002, 0.2 + 0.04 * stage, 0.2)       # C3
    if stage >= 3:
        bus.add(great_bell(hz(53), 2.6, 1.0, 1.6 + 0.2 * stage, r, 0.35), at, 0.2 + 0.05 * stage)  # F3
    for k, note in enumerate((65, 69, 72, 77)):                                     # F4 A4 C5 F5
        bus.add(handbell(hz(note), 2.0, 1.0, 1.3, r, bright=0.9), at + 0.014 * k, 0.36, (-0.4, 0.4, -0.15, 0.2)[k])
    if stage >= 2:
        for note in (57, 60, 65, 69):                                               # brass stab A C F A
            bus.add(wide(lambda rr: brass(hz(note), 0.5, 1.0, 0.012, 0.3, 1.25, rr, sustain=0.55), r), at, 0.18 + 0.04 * stage)
    if stage >= 3:
        for note in (69, 72, 76):                                                   # choir "ha!"
            bus.add(wide(lambda rr: choir(hz(note), 0.9, 1.0, 0.03, 0.5, rr), r, 0.6), at, 0.1 + 0.03 * stage)


def run(bus: Bus, r, notes, start: float, step: float, amp: float = 0.42) -> None:
    """Rising harp arpeggio, each note doubled an octave up on crystal, sweeping
    left to right."""
    for k, note in enumerate(notes):
        at = start + k * step
        p = -0.6 + 1.2 * k / max(1, len(notes) - 1)
        bus.add(harp(hz(note), 1.5, 1.0, 1.0, r), at, amp, p)
        bus.add(crystal(hz(note + 12), 0.9, 1.0, 0.45, r, click=0.04), at + 0.004, amp * 0.55, -0.5 * p)


def stabs(bus: Bus, r, hits, amp: float) -> None:
    """Brass fanfare stabs: (time, chord, timpani root) each."""
    for at, chord, root in hits:
        for note in chord:
            bus.add(wide(lambda rr: brass(hz(note), 0.34, 1.0, 0.012, 0.18, 1.2, rr, sustain=0.6), r, 0.5), at, amp)
        bus.add(timpani(hz(root), 0.9, 1.0, r), at, 0.26)


def drum_roll(bus: Bus, r, start: float, end: float, note: int, amp: float) -> None:
    tt = start
    while tt < end:
        u = (tt - start) / (end - start)
        bus.add(timpani(hz(note), 0.5, 1.0, r), tt, amp * (0.25 + 0.75 * u ** 1.5), r.uniform(-0.2, 0.2))
        tt += 0.075 - 0.03 * u


class _Scaled:
    """A Bus view that scales every add() by `k`."""

    def __init__(self, bus: Bus, k: float):
        self.bus, self.k = bus, k

    def add(self, sig, at, gain=1.0, p=0.0):
        self.bus.add(sig, at, gain * self.k, p)


def pad_under(bus: Bus, r, segments, amp: float) -> None:
    """Organ + choir holding the fanfare's chords: (start, length, chord) each."""
    for start, length, chord in segments:
        for note in chord:
            bus.add(wide(lambda rr: organ(hz(note), length + 0.08, 1.0, 0.06, 0.08, rr), r, 0.4), start, amp)
            bus.add(wide(lambda rr: choir(hz(note + 12), length + 0.08, 1.0, 0.08, 0.08, rr), r, 0.6), start, amp * 0.6)


def bloom(bus: Bus, r, at: float, stage: int, hold: float, weight: float = 1.0) -> None:
    """The landing chord: F major 7, the lydian B on top from EPIC up.
    `weight` > 1 makes the landing, not the opening slam, the loudest moment."""
    bus = _Scaled(bus, weight)
    bells = [77, 81, 84] + ([88] if stage >= 2 else []) + ([95] if stage >= 4 else [])
    for k, note in enumerate(bells):                                                # F5 A5 C6 (E6) (B6)
        bus.add(handbell(hz(note), hold + 0.8, 1.0, 1.2 + 0.15 * stage, r), at + 0.016 * k, 0.3, (-0.5, 0.5, -0.2, 0.25, 0.0)[k])
    strum = (53, 60, 65, 69, 72, 76)[: 4 + min(2, stage // 2)]                      # F3 C4 F4 A4 (C5 E5)
    for k, note in enumerate(strum):
        bus.add(harp(hz(note), 2.0, 1.0, 0.9, r), max(0.0, at - 0.05 + 0.022 * k), 0.35, -0.5 + 0.2 * k)
    if stage >= 2:
        for note, g in ((53, 0.5), (60, 1.0), (64, 1.0), (65, 1.0), (69, 0.8)):     # brass swell F C E F A
            bus.add(wide(lambda rr: brass(hz(note), hold, 1.0, 0.09, hold * 0.45, 0.9 + 0.08 * stage, rr, sustain=0.75), r), at, g * (0.14 + 0.04 * stage))
    if stage >= 3:
        for note in (60, 65, 69, 72):                                               # organ C F A C
            bus.add(wide(lambda rr: organ(hz(note), hold, 1.0, 0.18, hold * 0.5, rr), r, 0.4), at, 0.1 + 0.03 * stage)
        for note in (69, 72, 76) + ((83,) if stage >= 4 else ()):                   # choir A C E (B)
            bus.add(wide(lambda rr: choir(hz(note), hold, 1.0, 0.25, hold * 0.5, rr), r, 0.6), at, 0.1 + 0.03 * stage)
    if stage >= 4:
        bus.add(great_bell(hz(53), hold + 1.0, 1.0, 1.8, r, 0.3), at, 0.13)          # F3


# ── the sounds ───────────────────────────────────────────────────────────────

# Line-count variants. Only "b" ships today (one sfx_winlevel_small per winInfo);
# a/c are rendered for the preview so Stone can judge the idea first.
LINE_VARIANTS = {
    "a": (84, 89),          # C6 F6           1-2 lines
    "b": (81, 84, 89),      # A5 C6 F6        3-5 lines  (ships as line_win)
    "c": (77, 81, 84, 89),  # F5 A5 C6 F6     6+ lines
}


def s_line_win(notes=LINE_VARIANTS["b"], name: str = "line_win") -> np.ndarray:
    """A paying spin: a quick rising grace of crystal + soft handbell landing on
    F, a harp under the last note, two specks of sparkle. Short, soft mallet,
    no low end - it plays on almost every other spin."""
    r = rng_for(name)
    step = 0.045
    last_at = 0.004 + step * (len(notes) - 1)
    bus = Bus(0.62 + step * (len(notes) - 1))
    for k, note in enumerate(notes):
        at = 0.004 + k * step
        last = k == len(notes) - 1
        p = 0.0 if last else (-0.3, 0.3, -0.15)[k % 3]
        bus.add(crystal(hz(note), 0.6, 1.0, 0.32 if last else 0.18, r, click=0.03, attack=0.002), at, 0.55, p)
        bus.add(handbell(hz(note), 0.6, 1.0, 0.45 if last else 0.25, r, bright=0.5), at, 0.35, p)
    bus.add(harp(hz(notes[-1] - 12), 0.6, 1.0, 0.8, r), last_at, 0.45)
    for k, note in enumerate((93, 100)):                                            # A6 E7
        bus.add(crystal(hz(note), 0.3, 1.0, 0.07, r, click=0.0, attack=0.003), last_at + 0.05 + 0.04 * k, 0.12, (0.5, -0.5)[k])
    x = with_room(bus.x, make_room(0.8, 0.9, r), 0.22)
    return finish(x, fade=0.25)


TIER_LENGTHS = {"big": 2.2, "super": 2.8, "mega": 3.4, "epic": 4.1, "max": 5.0}

D_M9 = (62, 65, 69, 72)   # D4 F4 A4 C5
A_M = (57, 60, 64, 69)    # A3 C4 E4 A4
B_DIM = (59, 62, 65)      # B3 D4 F4
E_SUS4 = (57, 59, 64, 69)  # A3 B3 E4 A4 - E sus4 voiced without its low E


def s_tier(stage: int, name: str) -> np.ndarray:
    r = rng_for(f"win_tier_{name}")
    length = TIER_LENGTHS[name]
    bus = Bus(length)
    impact(bus, r, stage)
    if stage == 1:
        # BIG: a quick run up the F chord and a bright landing
        run(bus, r, (72, 77, 81, 84), 0.11, 0.07)
        bloom(bus, r, 0.42, 1, 1.3)
        shower(bus, r, 0.4, 1.5, 7, 0.17)
        room, wet, fade = make_room(1.6, 1.4, r), 0.22, 0.45
    elif stage == 2:
        # SUPER: two octaves of F and a brass swell under the landing
        run(bus, r, (65, 69, 72, 77, 81, 84), 0.11, 0.07)
        bloom(bus, r, 0.58, 2, 1.9, weight=1.1)
        shower(bus, r, 0.55, 2.0, 10, 0.18)
        brew(bus, r, 0.3, 2.1, 10, 0.06)
        room, wet, fade = make_room(1.8, 1.6, r), 0.24, 0.5
    elif stage == 3:
        # MEGA: D minor 9 rising into F, three brass stabs, organ and choir land
        run(bus, r, (62, 65, 69, 72, 76, 77, 81, 84), 0.11, 0.07)
        stabs(bus, r, ((0.72, D_M9, 50), (0.86, D_M9, 50), (1.0, A_M, 45)), 0.22)
        bloom(bus, r, 1.2, 3, 1.8)
        shower(bus, r, 1.1, 2.9, 13, 0.19)
        brew(bus, r, 0.4, 2.6, 13, 0.07)
        room, wet, fade = make_room(2.0, 1.8, r), 0.25, 0.6
    elif stage == 4:
        # EPIC: A minor run, D minor 9 fanfare, E sus4 held over a timpani roll
        # and a reversed-bell riser, then the deceptive lift onto F major 7 #11
        run(bus, r, (57, 60, 64, 69, 72, 76, 81, 84), 0.11, 0.075)
        stabs(bus, r, ((0.8, D_M9, 50), (0.95, D_M9, 50), (1.1, D_M9, 50), (1.28, A_M, 45)), 0.25)
        # a held chord under the fanfare and the build, so it rises, never sags
        pad_under(bus, r, ((0.8, 0.48, D_M9), (1.28, 0.12, A_M)), 0.08)
        pad_under(bus, r, ((1.4, 0.6, E_SUS4),), 0.12)
        for note in E_SUS4:                                                         # swells INTO the landing
            bus.add(wide(lambda rr: brass(hz(note), 0.6, 1.0, 0.56, 0.04, 1.1, rr, sustain=1.0), r), 1.4, 0.3)
            bus.add(wide(lambda rr: choir(hz(note + 12), 0.6, 1.0, 0.5, 0.05, rr), r, 0.6), 1.4, 0.1)
        drum_roll(bus, r, 1.45, 1.98, 45, 0.22)                                     # on A2
        bus.add(riser(0.6, (77, 81, 84, 89), r), 1.4, 0.75)
        bloom(bus, r, 2.0, 4, 2.0, weight=1.2)
        for k, note in enumerate((89, 88, 84, 81, 77)):                             # F6 E6 C6 A5 F5
            bus.add(handbell(hz(note), 1.2, 1.0, 0.9, r, bright=0.8), 2.5 + 0.12 * k, 0.18, 0.5 * np.sin(k * 1.7))
        shower(bus, r, 1.9, 3.9, 16, 0.2)
        brew(bus, r, 0.5, 3.4, 15, 0.08)
        room, wet, fade = make_room(2.2, 2.0, r), 0.27, 0.7
    else:
        # MAX: everything - F run, D minor 9 / A minor / B dim fanfare, E sus4
        # roll and riser, the F major 7 #11 bloom on the count-up's last frame
        # (2.43 s), a harp glissando through it and a descending bell peal
        run(bus, r, (65, 69, 72, 76, 77, 81, 84, 88), 0.11, 0.07)
        for note in A_M[:3]:
            bus.add(wide(lambda rr: organ(hz(note), 1.2, 1.0, 0.4, 0.4, rr), r, 0.4), 0.55, 0.08)
        stabs(bus, r, ((0.78, D_M9, 50), (0.92, D_M9, 50), (1.06, D_M9, 50), (1.24, A_M, 45),
                       (1.38, A_M, 45), (1.56, B_DIM, 47), (1.68, B_DIM, 47)), 0.28)
        pad_under(bus, r, ((0.78, 0.46, D_M9), (1.24, 0.32, A_M), (1.56, 0.24, B_DIM), (1.8, 0.63, E_SUS4)), 0.09)
        for note in E_SUS4:                                                         # swells INTO the landing
            bus.add(wide(lambda rr: brass(hz(note), 0.64, 1.0, 0.6, 0.04, 1.15, rr, sustain=1.0), r), 1.8, 0.32)
            bus.add(wide(lambda rr: choir(hz(note + 12), 0.64, 1.0, 0.55, 0.05, rr), r, 0.6), 1.8, 0.12)
        drum_roll(bus, r, 1.8, 2.4, 45, 0.26)                                       # on A2
        bus.add(riser(0.68, (77, 81, 84, 89, 95), r), 1.76, 0.8)
        bloom(bus, r, 2.43, 5, 2.3, weight=1.3)
        gliss = (65, 69, 71, 72, 74, 76, 77, 81, 83, 84, 86, 88, 89)                  # F lydian, no G
        for k, note in enumerate(gliss):
            bus.add(harp(hz(note), 1.4, 1.0, 1.0, r), 2.45 + 0.027 * k, 0.24, -0.7 + 1.4 * k / (len(gliss) - 1))
        peal = (89, 88, 86, 84, 83, 81, 77, 76, 72)                                 # F6 down to C5
        for k, note in enumerate(peal):
            bus.add(handbell(hz(note), 1.4, 1.0, 1.0, r), 3.1 + 0.09 * k, 0.2, 0.55 * np.sin(k * 1.3))
        bus.add(great_bell(hz(53), 1.8, 1.0, 1.6, r, 0.3), 3.1, 0.2, -0.2)
        shower(bus, r, 2.3, 4.8, 20, 0.21)
        brew(bus, r, 0.5, 4.2, 18, 0.09)
        room, wet, fade = make_room(2.6, 2.3, r), 0.28, 0.9
    x = with_room(bus.x, room, wet)
    return finish(x, fade=fade, air_db=3.0)


COIN_LOOP_S = 3.0


def s_coin_loop() -> np.ndarray:
    """Count-up bed, seamless at 3.0 s: an even rain of crystal and handbell
    grains on F lydian, a faint glass-harmonica chord breathing at 2 Hz, a
    breath of high "fairy dust", the brew bubbling - quiet enough to sit UNDER
    every tier sting."""
    r = rng_for("coin_shimmer")
    L = COIN_LOOP_S
    n = n_of(L)
    bus = Bus(L + 1.6)
    notes = (77, 81, 83, 84, 88, 89, 93, 96)                                       # F5 A5 B5 C6 E6 F6 A6 C7
    # 20 grains a second on a jittered grid with a narrow level spread: an even
    # rain, so no single glint marks the 3 s repeat
    grains = 60
    for k in range(grains):
        at = ((k + r.uniform(-0.3, 0.3)) * L / grains) % L
        note = notes[r.integers(len(notes))]
        dec = r.uniform(0.14, 0.28)
        if r.uniform() < 0.7:
            g = crystal(hz(note), 0.8, 1.0, dec, r, click=0.025, attack=0.003)
        else:
            g = handbell(hz(note), 0.8, 1.0, dec * 1.3, r, bright=0.6)
        bus.add(g, at, r.uniform(0.28, 0.42), (1 if k % 2 else -1) * r.uniform(0.15, 0.8))
    for side in (-0.4, 0.4):
        bus.add(v1.bubbles(L, 7, 500, 1400, 1.0, r), 0.0, 0.03, side)
    x = fold(with_room(bus.x, make_room(1.5, 1.2, r), 0.3), n)
    # the breathing chord: integer cycles per loop and a 2 Hz swell (6 per loop),
    # so it is periodic by construction, not by folding
    t = t_of(n)
    for k, note in enumerate((77, 81, 84, 88)):
        f = round(hz(note) * L) / L
        ph = r.uniform(0, 2 * np.pi)
        tone = np.sin(2 * np.pi * f * t + ph) + 0.12 * np.sin(4 * np.pi * f * t + 2 * ph)
        swell = 0.65 + 0.35 * np.sin(2 * np.pi * 2.0 * t + k * np.pi / 2)
        x += pan(tone * swell, (-0.6, 0.6, -0.25, 0.25)[k]) * 0.012
    # fairy dust: a breath of high noise, filtered circularly so it loops clean
    dust = v1.filt_circular(sos_bp(3500, 7500), r.normal(0, 1, (n, 2)))
    x += 0.004 * dust / np.abs(dust).max()
    x = v1.filt_circular(sos_hp(35), x)
    x = v1.filt_circular(sos_lp(12000, 2), x)
    return x - x.mean(axis=0)


def s_fs_outro() -> np.ndarray:
    """Free-game result panel: a harp glissando up F lydian into a warm swell -
    organ, horns and choir on F major 7 over a low bell - with crystal on top.
    Soft-edged on purpose: when the total is 25x+ a tier sting plays with it and
    carries the hit."""
    r = rng_for("fs_outro")
    bus = Bus(3.4)
    gl = (65, 69, 71, 72, 76, 77, 81, 83, 84, 88, 89)                               # F4 .. F6
    for k, note in enumerate(gl):
        bus.add(harp(hz(note), 1.6, 1.0, 0.9, r), 0.004 + 0.028 * k, 0.3, -0.7 + 1.4 * k / (len(gl) - 1))
    land = 0.33
    bus.add(great_bell(hz(41), 3.0, 1.0, 2.0, r, 0.2), land, 0.35)                  # F2
    for k, note in enumerate((77, 81, 84)):                                         # F5 A5 C6
        bus.add(handbell(hz(note), 2.6, 1.0, 1.6, r, bright=0.8), land + 0.02 * k, 0.3, (-0.4, 0.4, 0.0)[k])
    for note in (53, 60, 65, 69):
        bus.add(wide(lambda rr: organ(hz(note), 2.6, 1.0, 0.35, 1.2, rr), r, 0.45), land, 0.16)
    for note in (53, 57, 60, 64):
        bus.add(wide(lambda rr: brass(hz(note), 2.4, 1.0, 0.45, 1.1, 0.75, rr, sustain=0.85), r, 0.5), land, 0.14)
    for note in (69, 72, 76):
        bus.add(wide(lambda rr: choir(hz(note), 2.5, 1.0, 0.5, 1.2, rr), r, 0.6), land + 0.05, 0.12)
    for k, note in enumerate((88, 93, 95)):                                         # E6 A6 B6
        bus.add(crystal(hz(note), 1.2, 1.0, 0.5, r, click=0.03), 0.9 + 0.12 * k, 0.18, (0.5, -0.5, 0.2)[k])
    brew(bus, r, 0.5, 2.2, 12, 0.06)
    x = with_room(bus.x, make_room(2.2, 1.9, r), 0.26)
    return finish(x, fade=0.6, air_db=3.0)


def s_win_cap() -> np.ndarray:
    """Max-win stop: the great bell tolls twice, horns + organ + choir hold F
    major 7 #11, a handbell peal runs down and a burst of crystal flies up. Less
    sub-bass than v1 (that was 70 % of its energy - gone on a phone speaker)."""
    r = rng_for("win_cap")
    bus = Bus(4.2)
    at = 0.004
    bus.add(great_bell(hz(41), 4.0, 1.0, 2.4, r, 0.45), at, 0.45)                   # F2
    bus.add(great_bell(hz(53), 3.5, 1.0, 2.0, r, 0.3), at + 0.01, 0.3, 0.2)         # F3
    bus.add(timpani(hz(41), 2.0, 1.0, r), at, 0.7)
    bus.add(timpani(hz(48), 1.6, 1.0, r), at, 0.3, 0.2)
    for note in (53, 57, 60, 65):
        bus.add(wide(lambda rr: brass(hz(note), 3.0, 1.0, 0.03, 1.4, 1.2, rr, sustain=0.8), r, 0.5), at, 0.26)
    for note in (53, 60, 65, 69, 72):
        bus.add(wide(lambda rr: organ(hz(note), 3.2, 1.0, 0.1, 1.5, rr), r, 0.45), at, 0.14)
    for note in (69, 72, 76, 83):
        bus.add(wide(lambda rr: choir(hz(note), 3.2, 1.0, 0.25, 1.5, rr), r, 0.6), at + 0.05, 0.13)
    for k, note in enumerate((89, 88, 84, 83, 81, 77, 76, 72, 69, 65)):             # F6 down to F4
        bus.add(handbell(hz(note), 1.8, 1.0, 1.2, r), 0.15 + 0.095 * k, 0.3, 0.6 * np.sin(k * 1.3))
    bus.add(timpani(hz(41), 1.6, 1.0, r), 1.6, 0.45)
    bus.add(great_bell(hz(53), 2.4, 1.0, 1.8, r, 0.3), 1.6, 0.3, -0.2)
    for k, note in enumerate((89, 93, 95, 96, 100)):                                # F6 .. E7, flying up
        bus.add(crystal(hz(note), 1.0, 1.0, 0.4, r, click=0.03), 1.65 + 0.06 * k, 0.2, -0.6 + 0.3 * k)
    shower(bus, r, 1.7, 3.6, 14, 0.13)
    x = with_room(bus.x, make_room(2.5, 2.3, r), 0.28)
    return finish(x, fade=0.8, air_db=3.0)


# ── levels ───────────────────────────────────────────────────────────────────
# File-level momentary max (LUFS; mean of full-band and phone, see
# blended_momentary). After the per-cue volumes in
# Sound.svelte (SPRITE_TO_CN, unchanged) the effective peaks are
#   line -16.0 | BIG -13.0  SUPER -11.5  MEGA -10.3  EPIC -9.2  MAX -8.1
# i.e. the line win 3 LU under BIG and +0.9..1.5 LU per tier (v1: line -12.8
# was louder than BIG -15.5). Spaced so that every tier also clears the one
# below in integrated loudness and in one-channel RMS (the gate's measure).
# The shimmer is set by INTEGRATED loudness so it sits under the stings:
# -19.0 file, -20.9 at its 0.8 loop volume.
MOMENTARY_TARGETS = {
    "line_win": -13.2,
    "win_tier_big": -11.7,
    "win_tier_super": -10.4,
    "win_tier_mega": -9.4,
    "win_tier_epic": -8.5,
    "win_tier_max": -7.6,
    "fs_outro": -12.0,
    "win_cap": -9.5,
}
COIN_TARGET_INTEGRATED = -19.0


def build_win_set() -> dict[str, tuple[np.ndarray, float]]:
    """name -> (levelled stereo float, limiter reduction dB)."""
    out: dict[str, tuple[np.ndarray, float]] = {}
    raw = {"line_win": s_line_win()}
    for stage, name in enumerate(TIER_LENGTHS, start=1):
        raw[f"win_tier_{name}"] = s_tier(stage, name)
    raw["fs_outro"] = s_fs_outro()
    raw["win_cap"] = s_win_cap()
    for name, x in raw.items():
        out[name] = level(x, MOMENTARY_TARGETS[name], "momentary")
    # the loop: gain only (a limiter would break the seam), measured on 3 laps
    loop = s_coin_loop()
    integ, _ = loudness(np.tile(loop, (3, 1)))
    loop = loop * db(COIN_TARGET_INTEGRATED - integ)
    assert np.abs(loop).max() < db(-1.5), "coin loop peak over -1.5 dBFS"
    out["coin_shimmer"] = (loop, 0.0)
    assert set(out) == set(WIN_FILES)
    return out


def to_int16(x: np.ndarray) -> np.ndarray:
    return np.int16(np.round(np.clip(x, -1, 1) * 32767))


def write_win_set(dest: Path = SFX) -> dict[str, np.ndarray]:
    """Render and write the nine win files (called by generate_wild_alchemy_audio.py too)."""
    dest.mkdir(parents=True, exist_ok=True)
    built = build_win_set()
    print("win set v2 (generate_wild_alchemy_win_v2.py)")
    for name in WIN_FILES:
        x, reduction = built[name]
        assert np.abs(x).max() < 0.999
        wavfile.write(dest / f"{name}.wav", SR, to_int16(x))
        integ, mmax = loudness(x)
        pmax = phone_loudness(x)[1]
        print(f"  {name:15} {len(x) / SR:5.2f}s  momentary max {mmax:6.1f} (phone {pmax:6.1f})  integrated {integ:6.1f} LUFS"
              f"  peak {20 * np.log10(np.abs(x).max()):5.1f} dBFS  limiter {reduction:4.1f} dB")
    return {k: v[0] for k, v in built.items()}


if __name__ == "__main__":
    if "--calibrate" in sys.argv:
        calibrate()
        sys.exit(0)
    write_win_set()
    if "--preview" in sys.argv:
        import build_win_v2_preview  # noqa: E402

        build_win_v2_preview.main()
