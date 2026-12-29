#!/usr/bin/env python3
"""Generate Tan Lines' own music and event sounds, reproducibly.

Theme: a beach-volleyball tournament. The main game is the daytime
preliminaries on the sand (sun, surf, a relaxed stand); free spins are the
night finals under floodlights (a full stand, a driving groove). The signature
beat: the ace tosses the ball, jumps and SPIKES it into the board, a burst of
sand covers the person cards and they are revealed one by one as gold WILDs.

Palette (every sound is synthesised here; nothing is sampled, recorded, or
resynthesised from another game or recording):

  steel pan   tuned pan note: harmonic partials 1-2-3-4 (a pan note is tuned
              with its octave and twelfth), the octave blooming in ~10 ms after
              the stick, a slight pitch settle, rubber-stick tick; long notes
              are ROLLED (repeated soft strikes), as pan players do
  marimba     wooden bar: modes 1, 3.93, 9.24 x f, upper modes dying first,
              a soft mallet thump
  ukulele     nylon pluck (additive, pluck-position partials, body resonance),
              strummed down/up across re-entrant G-C-E-A voicings
  bass        round plucked bass, a touch of saturation
  pad         warm detuned-saw pad, night set only
  percussion  conga / bongo (membrane with a pitch drop, open or slapped),
              surdo (the low stadium drum), shaker, hand claps
  crowd       many "voices": a jittered glottal sawtooth plus breath through
              vowel formant band-passes (ah / eh / oh / oo / ee), each with its
              own pitch contour, onset, length and pan, over a formant-shaped
              noise "roar" and applause built from individual claps. Three
              cheer levels (1 = a few dozen fans, 2 = the stand, 3 = the whole
              arena) and a talking murmur for the night session
  surf        a wave = a band of noise opening and closing as it breaks, then
              a fizzing high wash running out
  sand        a ball landing on sand: a damped low thump with no ring, and a
              granular hiss of thrown sand
  spike       a hand slapping the ball: a sharp crack, the ball's skin ringing
              for a few ms, the palm's thump
  whistle     a referee's pealess two-chamber whistle (two close tones beating
              into the familiar rasp, breath noise, a scoop onto pitch). Used
              ONLY as a short cue: the feature trigger and the max-win stop
  stadium     scoreboard flap clacks; floodlight contactors (a clunk and a
              rising mains hum) for the night finals

Harmony: the base music is C major (C | G | Am | F, 100 bpm, 20 bars = 48.0 s:
ukulele island strum, steel-pan melody, marimba, bass, shaker, congas and a
soft surf bed). The free-spin music is A natural minor (Am | F | C | G,
120 bpm, 20 bars = 40.0 s: surdo, claps on 2 and 4, marimba ostinato, pad,
steel pan, a night-crowd murmur and distant cheers). The two keys share every
pitch class, so a win, a scatter or a chime lands cleanly over either track;
hz() asserts it.

Mix rules (the house standard, kept from the previous set):
  * one RNG seed per sound (SEED + crc32(name)), so rebuilding one file never
    changes another and a full rebuild is bit-identical
  * one-shots start and end on silence (2 ms in, at least 30 ms out) and are
    rendered to a FIXED length close to the outgoing file's
  * loops (music, coin shimmer, tension bed) are rendered CIRCULARLY: note
    tails, crowd, surf and room past the loop end are folded back onto the
    start, and filters run over three tiled copies, so the seam is continuous
  * the scatter landings (also the per-WILD reveal chimes) are levelled as a
    GROUP with a +1 dB-per-step ramp on one-channel RMS; the win tiers as a
    ladder of BS.1770 momentary-max targets against the per-cue volumes in
    Sound.svelte (line win 3 LU under BIG, each tier ~1 LU over the last)
  * every other one-shot is levelled to the outgoing file's loudness (mean of
    full-range and phone-speaker momentary max), so the in-game balance
    against the unchanged routing volumes stays where it was; the music to the
    outgoing tracks' integrated loudness (-22.4 / -21.6 LUFS), the loops by
    gain only (a limiter would break the seam)
  * a smooth look-ahead limiter keeps sample peaks under -1.5 dBFS
  * a 10 kHz low-pass on every one-shot (12 kHz on music)
  * stereo is equal-power panning plus a decorrelated synthesised room - no
    Haas delays, so a phone's mono fold-down does not comb-filter
  * music ships as AAC .m4a (afconvert, 160 kb/s; the encoder's wall-clock
    timestamps are zeroed so the files are bit-identical too), one-shots as
    16-bit 44.1 kHz stereo WAV

Output: static/assets/audio/tan_lines/{bgm_base,bgm_feature}.m4a and
static/assets/audio/tan_lines/sfx/*.wav, plus the silent howler stand-in
static/assets/audio/sounds.{wav,json}. design/check_tan_lines_audio.py checks
the result.

Run:  /Applications/anaconda3/bin/python3 design/generate_tan_lines_audio.py
      [--only name,name --out DIR]   render just those files into DIR
      [--calibrate]                  print the instrument loudness trims (CAL)
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d
from scipy.signal import butter, fftconvolve, lfilter, resample_poly, sosfilt

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "static/assets/audio"
OUT = AUDIO / "tan_lines"
SFX = OUT / "sfx"
SR = 44100
SEED = 20261217


# ── basics ───────────────────────────────────────────────────────────────────

def rng_for(name: str) -> np.random.Generator:
    return np.random.default_rng([SEED, zlib.crc32(name.encode())])


def n_of(seconds: float) -> int:
    return int(round(seconds * SR))


def t_of(n: int) -> np.ndarray:
    return np.arange(n) / SR


def midi(note: float) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


# C major and A natural minor: the same seven pitch classes.
SCALE_PCS = {0, 2, 4, 5, 7, 9, 11}


def hz(note: int) -> float:
    assert int(note) % 12 in SCALE_PCS, f"MIDI {note} is outside C major / A minor (would clash with a music bed)"
    return midi(note)


def db(x: float) -> float:
    return 10 ** (x / 20)


def place(buf: np.ndarray, sig: np.ndarray, at: float, gain: float = 1.0) -> None:
    """Mix `sig` into `buf` starting at `at` seconds (mono or stereo)."""
    s = n_of(at)
    if s >= len(buf) or s < 0:
        return
    e = min(len(buf), s + len(sig))
    if buf.ndim == 2 and sig.ndim == 1:
        buf[s:e] += gain * sig[: e - s, None]
    else:
        buf[s:e] += gain * sig[: e - s]


def pan(sig: np.ndarray, p: float) -> np.ndarray:
    """Equal-power pan, p in [-1, 1]."""
    a = (p + 1) * np.pi / 4
    return np.column_stack((sig * np.cos(a), sig * np.sin(a)))


def ramp_env(n: int, attack: float, release: float) -> np.ndarray:
    e = np.ones(n)
    a = min(n // 2, n_of(attack))
    r = min(n // 2, n_of(release))
    if a:
        e[:a] = np.linspace(0, 1, a) ** 1.5
    if r:
        e[-r:] *= np.linspace(1, 0, r) ** 1.5
    return e


def adsr(n: int, attack: float, decay: float, sustain: float, release: float) -> np.ndarray:
    t = t_of(n)
    a = max(attack, 1e-3)
    rise = 1 - (1 - np.clip(t / a, 0, 1)) ** 2
    fall = sustain + (1 - sustain) * np.exp(-np.maximum(t - a, 0) / max(decay, 1e-3))
    env = np.where(t < a, rise, fall)
    r = min(n // 2, n_of(release))
    if r:
        env[-r:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, r))
    return env


def sos_hp(f, order=2):
    return butter(order, f, btype="highpass", fs=SR, output="sos")


def sos_lp(f, order=4):
    return butter(order, f, btype="lowpass", fs=SR, output="sos")


def sos_bp(lo, hi, order=2):
    return butter(order, [lo, hi], btype="bandpass", fs=SR, output="sos")


def filt(sos, x):
    return sosfilt(sos, x, axis=0)


def filt_circular(sos, x):
    """Filter a loop as if it repeated forever: run over 3 tiled copies."""
    n = len(x)
    tiled = np.concatenate([x, x, x], axis=0)
    return sosfilt(sos, tiled, axis=0)[n : 2 * n]


def fold(x: np.ndarray, n: int) -> np.ndarray:
    """Wrap everything past the loop end back onto the start."""
    out = np.zeros((n,) + x.shape[1:])
    for s in range(0, len(x), n):
        chunk = x[s : s + n]
        out[: len(chunk)] += chunk
    return out


def loop_stream(x: np.ndarray, length: float, xfade: float) -> np.ndarray:
    """A continuous stream (a talking crowd) rendered `xfade` s past the loop
    end, made seamless with an equal-power crossfade: the overflow fades out
    over the loop start while the start fades in under it. Folding would
    double the stream there and then cut it off."""
    n, k = n_of(length), n_of(xfade)
    assert len(x) >= n + k
    y = x[:n].copy()
    u = np.linspace(0, 1, k)
    if x.ndim == 2:
        u = u[:, None]
    y[:k] = y[:k] * np.sin(u * np.pi / 2) + x[n : n + k] * np.cos(u * np.pi / 2)
    return y


def smooth_noise(n: int, rate_hz: float, rng) -> np.ndarray:
    """Band-limited random wander, about `rate_hz` new values a second."""
    m = max(2, int(n / SR * rate_hz) + 2)
    return np.interp(np.arange(n), np.linspace(0, n, m), rng.normal(0, 1, m))


class Bus:
    """A stereo mix buffer; mono sources are equal-power panned (no delays)."""

    def __init__(self, seconds: float):
        self.x = np.zeros((n_of(seconds), 2))

    def add(self, sig: np.ndarray, at: float, gain: float = 1.0, p: float = 0.0) -> None:
        place(self.x, pan(sig, p) if sig.ndim == 1 else sig, at, gain)


# ── loudness (BS.1770-4, channel powers summed) and levelling ─────────────────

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
_PHONE_HP = butter(4, 350, btype="highpass", fs=SR, output="sos")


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


def phone_loudness(x: np.ndarray) -> tuple[float, float]:
    """loudness() after a 4th-order 350 Hz high-pass: roughly a phone speaker."""
    return loudness(filt(_PHONE_HP, x))


def blended_momentary(x: np.ndarray) -> float:
    """Mean of full-range and phone momentary max: a target that holds on
    headphones AND on a phone speaker."""
    return 0.5 * (loudness(x)[1] + phone_loudness(x)[1])


def true_peak_db(x: np.ndarray) -> float:
    return 20 * np.log10(max(np.abs(resample_poly(x, 4, 1, axis=0)).max(), 1e-12))


def limit(x: np.ndarray, ceiling_db: float) -> np.ndarray:
    """Smooth look-ahead peak limiter (gain falls 4 ms before a peak)."""
    level = np.abs(x).max(axis=1)
    gain = np.minimum(1.0, db(ceiling_db) / np.maximum(level, 1e-9))
    w = n_of(0.008) | 1
    gain = minimum_filter1d(gain, w)
    win = np.hanning(w)
    gain = np.convolve(gain, win / win.sum(), mode="same")
    return x * gain[:, None]


def level(x: np.ndarray, target: float, kind: str = "momentary", ceiling: float = -1.5):
    """Scale to a loudness target ("momentary" = blended_momentary, else
    integrated); the limiter takes only peaks that would cross `ceiling`.
    Returns (signal, limiter gain reduction dB)."""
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


def rms_l(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x[:, 0] ** 2)))


# ── room (synthesised stereo IR, convolved) ──────────────────────────────────

def make_room(seconds: float, rt60: float, r: np.random.Generator, predelay: float = 0.01) -> np.ndarray:
    """Stereo IR: per-band decay (highs die first), a diffuse build-up, a few
    early reflections, independent noise per side (decorrelated, no delays)."""
    n = n_of(seconds)
    t = t_of(n)
    tail = np.zeros((n, 2))
    bands = ((None, 500, 1.0), (500, 2000, 0.8), (2000, 6000, 0.55), (6000, None, 0.3))
    for ch in range(2):
        src = r.normal(0, 1, n)
        for lo, hi, k in bands:
            if lo is None:
                sos = sos_lp(hi, 4)
            elif hi is None:
                sos = sos_hp(lo, 4)
            else:
                sos = sos_bp(lo, hi, 2)
            tail[:, ch] += filt(sos, src) * np.exp(-6.91 * t / (rt60 * k))
    tail *= (1 - np.exp(-t / 0.01))[:, None]
    tail /= np.sqrt((tail ** 2).sum(axis=0))
    early = np.zeros((n, 2))
    for _ in range(8):
        d = n_of(r.uniform(0.004, 0.04))
        g = r.uniform(0.25, 0.7)
        side = r.uniform(0.15, 0.85)
        early[d, 0] += g * np.sqrt(side)
        early[d, 1] += g * np.sqrt(1 - side)
    early /= np.sqrt((early ** 2).sum(axis=0))
    return np.concatenate([np.zeros((n_of(predelay), 2)), tail + 0.5 * early])


def with_room(x: np.ndarray, room: np.ndarray, wet: float) -> np.ndarray:
    send = filt(sos_lp(7000, 2), filt(sos_hp(160), x.mean(axis=1)))
    wl = fftconvolve(send, room[:, 0])[: len(x)]
    wr = fftconvolve(send, room[:, 1])[: len(x)]
    return x + wet * np.column_stack((wl, wr))


# ── finishing ────────────────────────────────────────────────────────────────

def finish(x: np.ndarray, length: float, room=None, wet: float = 0.0, fade: float = 0.25) -> np.ndarray:
    """One-shot: fixed length, room, 32 Hz high-pass, 10 kHz low-pass,
    2 ms fade-in and a cosine fade-out of `fade` s (at least 30 ms)."""
    n = n_of(length)
    if x.ndim == 1:
        x = np.column_stack((x, x)) * np.sqrt(0.5)
    y = np.zeros((n, 2))
    m = min(n, len(x))
    y[:m] = x[:m]
    if room is not None and wet:
        y = with_room(y, room, wet)
    y = filt(sos_hp(32), y)
    y = filt(sos_lp(10000, 4), y)
    f = max(n_of(0.03), n_of(fade))
    y[-f:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, f)))[:, None]
    i = n_of(0.002)
    y[:i] *= np.linspace(0, 1, i)[:, None]
    return y


def finish_loop(x: np.ndarray, length: float, room=None, wet: float = 0.0, lp: float = 10000) -> np.ndarray:
    """Loop: room on the full render (tail included), everything past the loop
    end folded onto the start, filters run circularly, DC removed."""
    n = n_of(length)
    if x.ndim == 1:
        x = np.column_stack((x, x)) * np.sqrt(0.5)
    if room is not None and wet:
        x = with_room(np.concatenate([x, np.zeros((len(room), 2))]), room, wet)
    y = fold(x, n)
    y = filt_circular(sos_hp(32), y)
    y = filt_circular(sos_lp(lp, 4), y)
    return y - y.mean(axis=0)


# ── instruments (mono; amp=1 is about -14 LUFS momentary for a held note) ─────
# CAL holds the trims that make that true, measured once with --calibrate.

CAL = {
    "steelpan": 0.1829,
    "marimba": 0.3342,
    "uke": 0.3352,
    "bass": 0.3507,
    "pad": 0.0898,
    "conga": 0.4630,
    "surdo": 0.5173,
}


def steelpan(f, dur, rng, decay=0.9, stick=0.1, bright=1.0):
    """A tuned pan note: the octave blooms in just after the stick."""
    n = n_of(dur)
    t = t_of(n)
    bend = 1 + 0.004 * np.exp(-t / 0.02)
    ph = 2 * np.pi * np.cumsum(f * bend) / SR
    tau = decay * (440.0 / f) ** 0.25
    out = np.zeros(n)
    for ratio, a, dk, bloom in ((1, 1.0, 1.0, 0.0), (2, 0.7 * bright, 0.7, 0.01), (3, 0.26 * bright, 0.45, 0.006),
                                (4, 0.09 * bright, 0.3, 0.0), (5.02, 0.035 * bright, 0.2, 0.0)):
        if f * ratio > 8500:
            continue
        env = np.exp(-t / (tau * dk))
        if bloom:
            env = env * (1 - np.exp(-t / bloom))
        beat = rng.uniform(0.6, 1.8)
        p0, p1 = rng.uniform(0, 2 * np.pi, 2)
        out += a * env * (np.sin(ratio * ph + p0) + 0.3 * np.sin(ratio * ph + 2 * np.pi * beat * t + p1))
    out *= np.minimum(1, t / 0.0012)
    if stick:
        out += stick * filt(sos_bp(600, 3200), rng.normal(0, 1, n)) * np.exp(-t / 0.003)
    out *= ramp_env(n, 0, min(0.1, dur / 3))
    return out * CAL["steelpan"]


def marimba(f, dur, rng, hard=0.5):
    n = n_of(dur)
    t = t_of(n)
    tau = float(np.clip(0.55 * (262.0 / f) ** 0.6, 0.1, 1.0))
    out = np.zeros(n)
    for ratio, a, dk in ((1, 1.0, 1.0), (3.93, 0.15 + 0.25 * hard, 0.22), (9.24, 0.03 + 0.07 * hard, 0.08)):
        fr = f * ratio
        if fr > 8500:
            continue
        out += a * np.sin(2 * np.pi * fr * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / (tau * dk))
    out *= np.minimum(1, t / 0.0015)
    out += (0.08 + 0.2 * hard) * filt(sos_lp(min(4 * f, 4500), 2), rng.normal(0, 1, n)) * np.exp(-t / 0.0025)
    out *= ramp_env(n, 0, min(0.06, dur / 3))
    return out * CAL["marimba"]


def uke(f, dur, rng, bright=1.0):
    """Nylon pluck: pluck-position partials, upper ones die first, a body."""
    n = n_of(dur)
    t = t_of(n)
    base = 0.6 * (262.0 / f) ** 0.35
    out = np.zeros(n)
    for k in range(1, 19):
        fk = f * k * np.sqrt(1 + 0.0001 * k * k)
        if fk > 8000:
            break
        a = abs(np.sin(np.pi * k * 0.19)) / k ** (1.25 - 0.3 * bright)
        tau = base / (1 + 0.6 * (k - 1) + fk / 2500)
        out += a * np.sin(2 * np.pi * fk * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / tau)
    out *= np.minimum(1, t / 0.001)
    out += 0.3 * filt(sos_bp(200, 480, 1), out)  # the little wooden body
    out += 0.05 * bright * filt(sos_bp(1500, 5000), rng.normal(0, 1, n)) * np.exp(-t / 0.003)
    out *= ramp_env(n, 0, min(0.06, dur / 3))
    return out * CAL["uke"]


UKE = {  # re-entrant G-C-E-A voicings, string 4 to string 1
    "C": (67, 60, 64, 72),
    "G": (67, 62, 67, 71),
    "Am": (69, 60, 64, 69),
    "F": (69, 60, 65, 69),
    "Em": (67, 64, 67, 71),
    "Dm": (69, 62, 65, 69),
}


def strum(chord: str, rng, down=True, dur=0.9, spread=0.014, bright=1.0) -> np.ndarray:
    notes = list(UKE[chord])
    order = notes if down else notes[::-1][:3]  # an up-stroke catches the top three
    out = np.zeros(n_of(dur + spread * 5))
    at = 0.0
    for note in order:
        place(out, uke(hz(note), dur, rng, bright), at, rng.uniform(0.75, 1.0))
        at += spread * rng.uniform(0.8, 1.2)
    return out


def bass(f, dur, rng):
    n = n_of(dur)
    t = t_of(n)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.01 * np.exp(-t / 0.015))) / SR + rng.uniform(0, 2 * np.pi)
    x = np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph) + 0.06 * np.sin(4 * ph)
    x = np.tanh(1.3 * x) / np.tanh(1.3)
    x *= np.exp(-t / 0.55) * np.minimum(1, t / 0.006)
    x += 0.12 * filt(sos_lp(700, 2), rng.normal(0, 1, n)) * np.exp(-t / 0.01)
    x *= ramp_env(n, 0, min(0.05, dur / 3))
    return filt(sos_lp(1400, 2), x) * CAL["bass"]


def pad(f, dur, rng, attack=0.5, release=0.6):
    """Warm detuned saw pad (night set)."""
    n = n_of(dur)
    t = t_of(n)
    out = np.zeros(n)
    kmax = int(min(14, 3500 / f))
    for cents in (-7, 0, 7):
        det = 2 ** (cents / 1200)
        ph = 2 * np.pi * f * det * t + rng.uniform(0, 2 * np.pi)
        for k in range(1, kmax + 1):
            out += np.sin(k * ph) / k
    out = filt(sos_lp(min(2200, 6 * f), 2), out)
    return out * adsr(n, attack, 0.6, 0.85, release) * CAL["pad"]


def conga(f, dur, rng, slap=0.0):
    """Hand drum: membrane modes with a pitch drop; `slap` adds the crack."""
    n = n_of(dur)
    t = t_of(n)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.12 * np.exp(-t / 0.012))) / SR
    tau = 0.18 * (200.0 / f) ** 0.5
    body = (np.sin(ph) * np.exp(-t / tau) + 0.35 * np.sin(1.59 * ph + 1.0) * np.exp(-t / (tau * 0.45))
            + 0.15 * np.sin(2.14 * ph + 2.0) * np.exp(-t / (tau * 0.3)))
    hit = filt(sos_bp(400, 2500), rng.normal(0, 1, n)) * np.exp(-t / 0.005)
    crack = filt(sos_bp(1200, 5000), rng.normal(0, 1, n)) * np.exp(-t / 0.012)
    out = (1 - 0.5 * slap) * body + 0.25 * hit + 0.9 * slap * crack
    out *= np.minimum(1, t / 0.0008) * ramp_env(n, 0, min(0.04, dur / 3))
    return out * CAL["conga"]


def surdo(f=58.0, dur=0.6, rng=None, amp=1.0):
    """The big low drum of a stand: a soft mallet on a deep membrane."""
    rng = rng or np.random.default_rng(1)
    n = n_of(dur)
    t = t_of(n)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.45 * np.exp(-t / 0.02))) / SR
    out = np.sin(ph) * np.exp(-t / 0.28) + 0.25 * np.sin(1.5 * ph) * np.exp(-t / 0.1)
    out += 0.3 * filt(sos_bp(90, 800), rng.normal(0, 1, n)) * np.exp(-t / 0.015)
    out *= np.minimum(1, t / 0.002) * ramp_env(n, 0, min(0.08, dur / 3))
    return amp * out * CAL["surdo"]


def shaker(dur, rng, accent=1.0, attack=0.012, decay=0.035):
    n = n_of(dur)
    t = t_of(n)
    env = np.where(t < attack, (t / attack) ** 2, np.exp(-(t - attack) / decay))
    noise = filt(sos_bp(2500, 5500, 3), rng.normal(0, 1, n))
    return accent * 0.5 * noise * env * ramp_env(n, 0, min(0.02, dur / 3))


def clap(rng, fc=None) -> np.ndarray:
    """One pair of hands: three micro-bursts and a short tail."""
    fc = fc or rng.uniform(900, 2000)
    n = n_of(0.12)
    t = t_of(n)
    src = filt(sos_bp(fc * 0.6, fc * 1.9), rng.normal(0, 1, n))
    env = np.zeros(n)
    at = 0.0
    for _ in range(3):
        env += np.where(t >= at, np.exp(-(t - at) / 0.0025), 0)
        at += rng.uniform(0.005, 0.01)
    env += 0.45 * np.where(t >= at, np.exp(-(t - at) / 0.03), 0)
    return src * env * ramp_env(n, 0.0004, 0.02)


def thump(f=100.0, dur=0.2, drop=0.5, decay=0.05):
    n = n_of(dur)
    t = t_of(n)
    fr = f * (1 + drop * np.exp(-t / 0.012))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / decay) * np.minimum(1, t / 0.0015) * ramp_env(n, 0, dur / 3)


def shaped_noise(dur, centre, width_oct, rng):
    """Noise through a band that moves: `centre(t01)` in Hz, overlap-add STFT."""
    n = n_of(dur)
    frame, hop = 2048, 512
    total = n + frame
    src = rng.normal(0, 1, total)
    out = np.zeros(total)
    win = np.hanning(frame)
    freqs = np.fft.rfftfreq(frame, 1 / SR)
    logf = np.log2(np.maximum(freqs, 1))
    for s in range(0, n, hop):
        fc = centre(min(1.0, s / max(n - 1, 1)))
        gain = np.exp(-0.5 * ((logf - np.log2(fc)) / (width_oct / 2)) ** 2)
        spec = np.fft.rfft(src[s : s + frame] * win) * gain
        out[s : s + frame] += np.fft.irfft(spec, frame) * win
    return out[:n] / 1.5


def whoosh(dur, f0, f1, rng, peak=0.5, width_oct=1.0):
    """Air rush: a swept band with a swell to `peak` (0..1 of dur)."""
    n = n_of(dur)
    x = shaped_noise(dur, lambda u: f0 * (f1 / f0) ** u, width_oct, rng)
    u = np.linspace(0, 1, n)
    env = np.where(u < peak, (u / peak) ** 2, np.exp(-(u - peak) / max(1e-3, (1 - peak) / 3.5)))
    return x * env * ramp_env(n, 0.004, 0.03)


# ── beach and stadium sounds ─────────────────────────────────────────────────

def sand_spray(dur, rng, density=1.0, decay=0.15, lo=1500.0, hi=5200.0):
    """Thrown sand: a granular hiss, grains thinning out as it settles."""
    n = n_of(dur)
    t = t_of(n)
    env = np.exp(-t / decay) * np.minimum(1, t / 0.003)
    grains = (rng.random(n) < 0.04 * density * env) * rng.uniform(0.2, 1.0, n)
    hiss = 0.12 * rng.normal(0, 1, n) * env
    out = filt(sos_bp(lo, hi, 3), grains * 6 + hiss)
    return out * ramp_env(n, 0, min(0.04, dur / 3))


def sand_thud(rng, f=95.0, heavy=1.0, spray=1.0, dur=0.35):
    """A ball landing on sand: a dull thump with no ring, then the spray."""
    n = n_of(dur)
    body = thump(f, dur, 0.5 + 0.3 * heavy, 0.03 + 0.05 * heavy)
    body = filt(sos_lp(500 + 200 * heavy, 2), body)
    t = t_of(n)
    thup = np.sin(2 * np.pi * 210 * t + 0.3) * np.exp(-t / 0.012) * 0.25  # the ball's own skin, damped
    out = 1.2 * body + thup
    out += spray * 0.5 * sand_spray(dur, rng, 0.6 + 0.6 * heavy, 0.05 + 0.08 * heavy)
    return out


def ball_slap(rng, hard=1.0):
    """A hand slapping a volleyball: crack, the skin ringing briefly, the palm."""
    n = n_of(0.25)
    t = t_of(n)
    crack = filt(sos_bp(900, 7000, 2), rng.normal(0, 1, n)) * np.exp(-t / 0.0035)
    shell = np.zeros(n)
    for f, a, d in ((330, 1.0, 0.03), (560, 0.6, 0.02), (910, 0.35, 0.012), (1480, 0.2, 0.008)):
        shell += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / d)
    palm = thump(150, 0.25, 0.3, 0.018)
    out = hard * (0.9 * crack + 0.45 * shell) + 0.5 * palm
    return out * np.minimum(1, t / 0.0003) * ramp_env(n, 0, 0.05)


def flap(rng):
    """A scoreboard flap turning over: plastic clack and a hollow knock."""
    n = n_of(0.09)
    t = t_of(n)
    click = filt(sos_bp(1400, 4200), rng.normal(0, 1, n)) * np.exp(-t / 0.004)
    f = rng.uniform(760, 880)
    knock = 0.4 * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.012) + 0.2 * np.sin(2 * np.pi * 2.03 * f * t) * np.exp(-t / 0.006)
    return (click + knock) * np.minimum(1, t / 0.0004) * ramp_env(n, 0, 0.02)


def floodlight(rng, dur=1.0):
    """A floodlight bank switching on: contactor clunk, mains hum swelling."""
    n = n_of(dur)
    t = t_of(n)
    contact = filt(sos_bp(1500, 5000), rng.normal(0, 1, n)) * np.exp(-t / 0.003)
    ring = 0.3 * np.sin(2 * np.pi * 2300 * t) * np.exp(-t / 0.02)
    body = 0.8 * thump(55, dur, 0.6, 0.1)
    hum = sum(np.sin(2 * np.pi * 100 * k * t + k) / k ** 0.8 for k in range(1, 6))
    hum_env = np.clip((t - 0.02) / 0.15, 0, 1) * np.exp(-np.maximum(t - 0.17, 0) / 0.5)
    return (contact + ring + body + 0.12 * hum * hum_env) * np.minimum(1, t / 0.0005) * ramp_env(n, 0, 0.15)


def whistle(blasts, rng, f1=2750.0, f2=3150.0) -> np.ndarray:
    """A referee's pealess two-chamber whistle: two close tones beat into the
    rasp, breath noise, each blast scooping up onto pitch. `blasts` is a list
    of (start, length) in seconds."""
    total = max(s + l for s, l in blasts) + 0.05
    out = np.zeros(n_of(total))
    for start, length in blasts:
        n = n_of(length)
        t = t_of(n)
        scoop = 1 - 0.035 * np.exp(-t / 0.02)
        wob = 1 + 0.002 * np.sin(2 * np.pi * 23 * t)
        p1 = 2 * np.pi * np.cumsum(f1 * scoop * wob) / SR
        p2 = 2 * np.pi * np.cumsum(f2 * scoop * wob) / SR
        tone = np.sin(p1) + 0.8 * np.sin(p2 + 1.0) + 0.05 * np.sin(2 * p1)
        breath = filt(sos_bp(2300, 3700), rng.normal(0, 1, n))
        env = adsr(n, 0.015, 0.2, 0.85, 0.03)
        place(out, (tone + 0.35 * breath) * env, start)
    return out


def surf_wave(dur, rng, crash=0.35):
    """One wave: the break (a band of noise opening and closing as it tumbles),
    then the wash fizzing up the sand and running out."""
    n = n_of(dur)
    u = np.linspace(0, 1, n)
    body = shaped_noise(dur, lambda q: 180 + 900 * np.exp(-((q - crash) / 0.22) ** 2), 1.6, rng)
    env_b = np.where(u < crash, (u / crash) ** 2, np.exp(-(u - crash) / 0.22))
    wash = filt(sos_bp(900, 4800, 2), rng.normal(0, 1, n))
    fizz = 1 + 1.5 * np.abs(smooth_noise(n, 30, rng))
    env_w = np.clip((u - crash * 0.85) / 0.1, 0, 1) * np.exp(-np.maximum(u - crash, 0) / 0.35)
    return (0.9 * body * env_b + 0.3 * wash * fizz * env_w) * ramp_env(n, 0.05, 0.1)


def surf_bed(length, rng, gap=(6.0, 10.0)) -> np.ndarray:
    """Waves rolling in at irregular intervals, folded into a loop of `length`."""
    x = np.zeros((n_of(length + 12.0), 2))
    at = rng.uniform(0, 2.0)
    while at < length:
        d = rng.uniform(5.0, 8.0)
        place(x, pan(surf_wave(d, rng, rng.uniform(0.28, 0.4)), rng.uniform(-0.5, 0.5)), at, rng.uniform(0.6, 1.0))
        at += rng.uniform(*gap)
    # a constant far-off sea under the waves
    far = np.column_stack([filt_circular(sos_bp(120, 900, 1), rng.normal(0, 1, n_of(length))) for _ in range(2)])
    return fold(x, n_of(length)) + 0.12 * far


# ── the crowd ────────────────────────────────────────────────────────────────

VOWELS = {
    "a": ((780, 1.0), (1180, 0.5), (2600, 0.15)),
    "e": ((530, 1.0), (1840, 0.4), (2480, 0.18)),
    "o": ((500, 1.0), (860, 0.55), (2400, 0.07)),
    "u": ((350, 1.0), (760, 0.3), (2300, 0.05)),
    "i": ((320, 1.0), (2250, 0.32), (2900, 0.18)),
}
CHEER_VOWELS = ("a", "e", "o", "a", "e", "o", "u")


def voice(dur, f0, vowel, rng, contour=None, female=False, breath=0.25, attack=0.05, release=0.12):
    """One person: a jittered glottal sawtooth and breath through vowel formants."""
    n = n_of(dur)
    t = t_of(n)
    shape = contour(t / dur) if contour else 1.0
    f = f0 * shape * (1 + 0.015 * smooth_noise(n, 12, rng))
    f = f * (1 + 0.01 * np.sin(2 * np.pi * rng.uniform(4.5, 6.5) * t + rng.uniform(0, 2 * np.pi)))
    ph = np.cumsum(f) / SR + rng.uniform()
    src = 2 * (ph % 1.0) - 1 + breath * rng.normal(0, 1, n)
    k = 1.15 if female else 1.0
    out = np.zeros(n)
    for fc, g in VOWELS[vowel]:
        fc *= k
        out += g * filt(sos_bp(fc / 1.13, min(fc * 1.13, 9000), 1), src)
    return out * adsr(n, attack, 0.3, 0.75, release)


def applause(dur, rate, rng, shape=None, pool=20) -> np.ndarray:
    """Claps at `rate` per second (scaled by shape(t01)), each from a small pool."""
    claps = [clap(rng) for _ in range(pool)]
    out = np.zeros((n_of(dur), 2))
    tt = 0.0
    while True:
        local = rate * (shape(tt / dur) if shape else 1.0)
        tt += rng.exponential(1 / max(local, 1.0))
        if tt >= dur:
            break
        if shape and rng.uniform() > shape(tt / dur):
            continue
        place(out, pan(claps[rng.integers(pool)], rng.uniform(-0.9, 0.9)), tt, rng.uniform(0.3, 1.0))
    return out


def cheer(dur, lvl, rng, attack=0.12, spread=0.0) -> np.ndarray:
    """Crowd cheer: lvl 1 = a few dozen fans, 2 = the stand, 3 = the arena.
    `spread` is the share of voices that shout again later (a cheer that
    carries on). Normalised so lvl 1/2/3 sit at -16/-13/-10 LUFS momentary max."""
    n = n_of(dur)
    out = np.zeros((n, 2))
    count = int(round(12 * 2 ** lvl))
    for _ in range(count):
        female = rng.uniform() < 0.5
        f0 = rng.uniform(290, 470) if female else rng.uniform(165, 285)
        if rng.uniform() < spread:
            start = rng.uniform(0.2, dur * 0.75)
        else:
            start = min(dur * 0.5, rng.gamma(2.0, 0.04 + 0.02 * lvl))
        length = min(dur - start, rng.uniform(0.45, 1.1) * (0.85 + 0.25 * lvl))
        if length < 0.15:
            continue
        pk, lift = rng.uniform(0.2, 0.5), rng.uniform(1.05, 1.25)

        def contour(u, pk=pk, lift=lift):
            return 1 + (lift - 1) * np.where(u < pk, u / pk, 1 - 1.6 * (u - pk) / (1 - pk))

        v = voice(length, f0, CHEER_VOWELS[rng.integers(len(CHEER_VOWELS))], rng, contour, female,
                  breath=0.3, attack=rng.uniform(0.03, 0.09), release=min(0.35, length / 2))
        place(out, pan(v, rng.uniform(-0.9, 0.9)), start, rng.uniform(0.3, 1.0))
    out /= np.sqrt(count)
    # the mass of the stand: noise shaped like an open "ah", swelling then easing
    t = t_of(n)
    floor = 0.45 + 0.4 * spread
    env = np.clip(t / attack, 0, 1) ** 1.5 * (floor + (1 - floor) * np.exp(-t / (0.5 + 0.4 * lvl)))
    for ch in range(2):
        src = rng.normal(0, 1, n)
        roar = sum(g * filt(sos_bp(fc / 1.25, fc * 1.25, 1), src) for fc, g in VOWELS["a"])
        out[:, ch] += (0.15 + 0.12 * lvl) * roar * env
    out += (0.25 + 0.15 * lvl) * applause(dur, 12 + 18 * lvl, rng, lambda u: min(1.0, u * 6) * (1 - 0.5 * u))
    out = filt(sos_lp(5000, 2), filt(sos_hp(150), out))
    target = (-16.0, -13.0, -10.0)[min(2, max(0, int(round(lvl)) - 1))] + 3.0 * (lvl - round(lvl))
    return out * db(target - loudness(out)[1])


def murmur(dur, people, rng) -> np.ndarray:
    """A night stand talking: people in phrases of syllables and pauses."""
    out = np.zeros((n_of(dur), 2))
    keys = tuple(VOWELS)
    for _ in range(people):
        female = rng.uniform() < 0.5
        f0 = rng.uniform(170, 260) if female else rng.uniform(95, 160)
        p = rng.uniform(-0.9, 0.9)
        g = rng.uniform(0.3, 1.0)
        tt = rng.uniform(0, 1.5)
        while tt < dur:
            for _ in range(int(rng.integers(3, 10))):
                length = rng.uniform(0.09, 0.22)
                syl = voice(length, f0 * rng.uniform(0.9, 1.15), keys[rng.integers(len(keys))], rng, None, female,
                            breath=0.35, attack=0.02, release=length / 2.5)
                place(out, pan(syl, p), tt, g)
                tt += length + rng.uniform(0.0, 0.06)
            tt += rng.uniform(0.3, 1.5)
    out = filt(sos_lp(3000, 2), filt(sos_hp(120), out))
    return out / np.sqrt(people)


# ── calibration ──────────────────────────────────────────────────────────────

def calibrate() -> None:
    r = np.random.default_rng(0)
    probes = {
        "steelpan": lambda: steelpan(midi(72), 1.5, r),
        "marimba": lambda: marimba(midi(72), 1.5, r),
        "uke": lambda: uke(midi(64), 1.5, r),
        "bass": lambda: bass(midi(36), 1.5, r),
        "pad": lambda: pad(midi(57), 1.5, r),
        "conga": lambda: conga(200.0, 1.5, r),
        "surdo": lambda: surdo(58.0, 1.5, r),
    }
    for name, make in probes.items():
        _, mm = loudness(make())
        print(f"  {name:9} momentary max {mm:6.1f} LUFS  -> CAL {CAL[name] * db(-14.0 - mm):.4f}")


def ooh(dur, count, rng, rise=1.12) -> np.ndarray:
    """The stand going "ooooh": soft o/u voices, pitch climbing, swelling in.
    Normalised to -16 LUFS momentary max."""
    out = np.zeros((n_of(dur), 2))
    for _ in range(count):
        female = rng.uniform() < 0.5
        f0 = rng.uniform(240, 380) if female else rng.uniform(130, 220)
        start = rng.uniform(0, dur * 0.35)
        length = dur - start - rng.uniform(0, 0.15)
        if length < 0.2:
            continue
        lift = rise * rng.uniform(0.97, 1.03)
        v = voice(length, f0, ("o", "u", "o")[rng.integers(3)], rng, lambda u, l=lift: 1 + (l - 1) * u ** 1.3,
                  female, breath=0.35, attack=length * 0.5, release=min(0.2, length / 3))
        place(out, pan(v, rng.uniform(-0.85, 0.85)), start, rng.uniform(0.4, 1.0))
    out = filt(sos_lp(4000, 2), filt(sos_hp(130), out))
    return out * db(-16.0 - loudness(out)[1])


# ── the sounds ───────────────────────────────────────────────────────────────

def s_btn():
    """UI tap: a dry bamboo knock."""
    r = rng_for("btn")
    n = n_of(0.14)
    t = t_of(n)
    knock = sum(a * np.sin(2 * np.pi * f * t + r.uniform(0, 6.3)) * np.exp(-t / d)
                for f, a, d in ((880, 1.0, 0.018), (2380, 0.3, 0.006), (520, 0.4, 0.01)))
    click = 0.5 * filt(sos_bp(1500, 5000), r.normal(0, 1, n)) * np.exp(-t / 0.0015)
    return finish((knock + click) * np.minimum(1, t / 0.0004), 0.14, fade=0.06)


def s_spin():
    """Spin: a palm under the ball and the toss going up."""
    r = rng_for("spin")
    bus = Bus(0.6)
    bus.add(ball_slap(r, 0.35), 0.0, 0.7)
    bus.add(whoosh(0.4, 500, 2200, r, 0.45, 0.9), 0.03, 0.5, 0.2)
    bus.add(shaker(0.12, r, 1.0, 0.02, 0.03), 0.05, 0.25, 0.4)
    return finish(bus.x, 0.52, make_room(0.6, 0.5, r), 0.08, fade=0.12)


def s_reel_stop():
    """Every reel stop (and a failed reveal, the intro count ticks): a soft
    ball-on-sand thup. Plays six times a spin, so it stays small and dry."""
    r = rng_for("reel_stop")
    return finish(sand_thud(r, 105, heavy=0.2, spray=0.6, dur=0.23), 0.23, fade=0.06)


def s_reel_stop_block():
    """A merged block lands as one wide reel: a heavy thud, sand thrown both ways."""
    r = rng_for("reel_stop_block")
    bus = Bus(0.6)
    bus.add(sand_thud(r, 70, heavy=1.0, spray=0.0, dur=0.5), 0.0, 1.0)
    bus.add(surdo(62, 0.5, r), 0.002, 0.6)
    bus.add(conga(110, 0.4, r), 0.004, 0.35)
    for p in (-0.6, 0.6):
        bus.add(sand_spray(0.5, r, 1.3, 0.14), 0.006, 0.4, p)
    return finish(bus.x, 0.56, make_room(0.5, 0.45, r), 0.08, fade=0.15)


def s_vial_fill():
    """A rally point into the scoreboard (also a merge frame lighting and the
    free-spin intro count slam): a flick of air, two flaps, a marimba plink."""
    r = rng_for("vial_fill")
    bus = Bus(0.75)
    bus.add(whoosh(0.12, 1200, 3000, r, 0.7, 0.8), 0.0, 0.25, -0.3)
    bus.add(flap(r), 0.06, 0.8, 0.15)
    bus.add(flap(r), 0.1, 0.6, 0.25)
    bus.add(marimba(hz(79), 0.6, r, 0.6), 0.05, 0.9, -0.1)     # G5
    bus.add(steelpan(hz(84), 0.6, r, 0.5), 0.085, 0.45, 0.2)   # C6
    return finish(bus.x, 0.71, make_room(0.6, 0.6, r), 0.12, fade=0.25)


SCATTER_NOTES = (72, 74, 76, 79, 81)  # C5 D5 E5 G5 A5: one pentatonic step a landing


def s_scatter(i):
    """Lifeguard-tower landing i (1..5). The same five files are the rising
    chime of the i-th gold WILD in a reveal (WildTransfer.svelte, capped at 5):
    every one is a pentatonic step above the last, and from the 3rd on the pan
    note is rolled, a fifth joins it and the stand starts to "ooh"."""
    r = rng_for(f"scatter_{i}")
    dur = 0.62 + 0.07 * i  # 0.69 .. 0.97 s
    note = SCATTER_NOTES[i - 1]
    bus = Bus(dur)
    bus.add(steelpan(hz(note), dur, r, 0.55 + 0.05 * i), 0.0, 0.9, -0.1)
    bus.add(marimba(hz(note - 12), dur, r, 0.5), 0.0, 0.5, 0.15)
    bus.add(conga(380, 0.2, r, 0.3), 0.0, 0.3, 0.35)
    if i >= 2:
        bus.add(steelpan(hz(note), dur - 0.09, r, 0.5), 0.09, 0.35, -0.1)
    if i >= 3:
        for k in range(i - 2):
            bus.add(steelpan(hz(note), dur - 0.15 - 0.06 * k, r, 0.45), 0.15 + 0.06 * k, 0.3, -0.1)
        bus.add(steelpan(hz(note + 7), dur - 0.04, r, 0.5), 0.04, 0.35, 0.3)
        bus.add(ooh(dur - 0.05, 6 * (i - 1), r, 1.06 + 0.02 * i), 0.05, 0.2 + 0.125 * (i - 3))
        bus.add(sand_spray(dur * 0.6, r, 0.5, 0.15), 0.02, 0.08 * (i - 2), 0.4)
    if i == 5:
        bus.add(steelpan(hz(note + 12), dur - 0.06, r, 0.45), 0.06, 0.3, 0.2)
    return finish(bus.x, dur, make_room(0.8, 0.7, r), 0.16, fade=0.3)


def s_wild_charge():
    """WILD forecast (0.4 s into the spin): the ace tosses the ball, the stand
    goes "ooooh", a marimba tremolo climbs and the shaker rushes."""
    r = rng_for("wild_charge")
    dur = 1.5
    bus = Bus(dur + 0.5)
    bus.add(ball_slap(r, 0.3), 0.0, 0.5)
    bus.add(whoosh(0.5, 400, 1800, r, 0.6, 1.0), 0.02, 0.35, 0.2)
    bus.add(ooh(1.4, 40, r, 1.15), 0.1, 0.66)
    climb = (60, 62, 64, 67, 69, 72)
    tt, k = 0.15, 0
    while tt < 1.3:
        u = (tt - 0.15) / 1.15
        note = climb[min(len(climb) - 1, int(u * len(climb)))]
        bus.add(marimba(hz(note), 0.3, r, 0.4), tt, 0.12 + 0.3 * u, -0.35 if k % 2 else -0.15)
        tt += 0.075 - 0.025 * u
        k += 1
    tt = 0.2
    while tt < 1.35:
        u = (tt - 0.2) / 1.15
        bus.add(shaker(0.1, r, 0.5 + 0.5 * u), tt, 0.25 * (0.3 + u), 0.45)
        tt += 0.1 - 0.05 * u
    x = bus.x * ramp_env(len(bus.x), 0.01, 0.6)[:, None]
    return finish(x, dur, make_room(0.9, 0.7, r), 0.15, fade=0.3)


def s_wild_release():
    """trans_out: the SPIKE. Hand on ball at 0.12 s, the ball into the board
    at 0.22 s (the 0.2 s event point), a burst of sand spreading out over the
    person cards, the stand shouting. (Also the FG-trigger frame burst.)"""
    r = rng_for("wild_release")
    dur = 1.1
    bus = Bus(dur)
    bus.add(ball_slap(r, 1.0), 0.12, 1.0, 0.1)
    bus.add(whoosh(0.14, 2800, 700, r, 0.4, 0.9), 0.13, 0.55, -0.1)
    bus.add(sand_thud(r, 62, 1.0, 0.0, 0.6), 0.22, 1.5)
    bus.add(surdo(55, 0.6, r), 0.222, 1.0)
    for k, p in enumerate((0.0, -0.7, 0.7)):
        bus.add(sand_spray(0.8, r, 1.6, 0.22), 0.225 + 0.04 * k, 0.55, p)
    bus.add(cheer(0.85, 1, r, attack=0.08), 0.26, 1.2)
    return finish(bus.x, dur, make_room(0.8, 0.6, r), 0.1, fade=0.3)


def s_spotlight():
    """The portrait spotlight (SPEC 期待點 #2, 12-20): a 4x4-or-bigger player card lands, the floodlights bang on
    over it - a low clunk - and the stand goes "ooooh" into a cheer, with two bright pan notes. 1.0 s: the light
    holds 0.6 s, and the set may not grow past the one it replaced (check_tan_lines_audio.py)."""
    r = rng_for("spotlight")
    dur = 1.0
    bus = Bus(dur + 0.3)
    bus.add(surdo(48, 0.6, r), 0.0, 0.85)
    for k in range(3):
        bus.add(flap(r), 0.012 * k, 0.45, 0.35 - 0.3 * k)
    bus.add(whoosh(0.35, 2400, 600, r, 0.4, 0.8), 0.0, 0.18, 0.25)
    bus.add(ooh(0.6, 36, r, 1.1), 0.05, 0.55)
    bus.add(cheer(0.85, 2, r, spread=0.2), 0.2, 0.5)
    bus.add(steelpan(hz(79), 0.6, r, 0.6), 0.1, 0.22, -0.25)
    bus.add(steelpan(hz(84), 0.6, r, 0.6), 0.22, 0.22, 0.25)
    return finish(bus.x, dur, make_room(0.8, 0.8, r), 0.15, fade=0.3)


def s_ladder_step():
    """Free-spin ladder step: the scoreboard flips, then at 0.3 s the bracket
    climbs - drum, pan chord, strum - and the stand cheers."""
    r = rng_for("ladder_step")
    dur = 1.45
    bus = Bus(dur)
    for k in range(5):
        bus.add(flap(r), 0.05 * k, 0.7, -0.5 + 0.25 * k)
    at = 0.3
    bus.add(surdo(60, 0.8, r), at, 0.9)
    bus.add(conga(220, 0.3, r, 0.9), at, 0.35, -0.3)
    for k, note in enumerate((72, 76, 79, 84)):
        bus.add(steelpan(hz(note), 1.0, r, 0.7), at + 0.012 * k, 0.3, (-0.4, 0.4, -0.15, 0.2)[k])
    bus.add(strum("C", r, True, 0.9), at, 0.3, 0.3)
    bus.add(bass(hz(36), 0.9, r), at, 0.5)
    bus.add(cheer(1.15, 2, r), at, 0.47)
    bus.add(steelpan(hz(79), 0.8, r, 0.5), at + 0.25, 0.25, 0.3)
    bus.add(steelpan(hz(84), 0.7, r, 0.5), at + 0.35, 0.25, -0.3)
    return finish(bus.x, dur, make_room(1.0, 0.8, r), 0.14, fade=0.35)


def s_plus_spins():
    """+3 spins (also the FG trigger flourish and the buy acknowledgement):
    a bongo flam, three rising pan notes, the ball bouncing on the sand."""
    r = rng_for("plus_spins")
    dur = 1.1
    bus = Bus(dur)
    bus.add(conga(400, 0.2, r, 0.5), 0.0, 0.3, 0.3)
    bus.add(conga(330, 0.2, r, 0.5), 0.03, 0.35, 0.3)
    for k, note in enumerate((79, 84, 88)):                       # G5 C6 E6
        bus.add(steelpan(hz(note), 0.8, r, 0.6), 0.09 * k, 0.5, -0.3 + 0.3 * k)
        bus.add(marimba(hz(note - 12), 0.6, r, 0.5), 0.09 * k + 0.004, 0.3, 0.3 - 0.3 * k)
    bus.add(ball_slap(r, 0.4), 0.46, 0.4, -0.2)
    bus.add(sand_thud(r, 90, 0.4, 0.6, 0.35), 0.5, 0.6)
    bus.add(shaker(0.15, r), 0.2, 0.2, 0.45)
    return finish(bus.x, dur, make_room(0.9, 0.7, r), 0.16, fade=0.35)


def s_feature_bell():
    """Free spins triggered: the referee's two-tone whistle (tweet - tweeet),
    the stand on its feet, drums, a bright pan chord."""
    r = rng_for("feature_bell")
    dur = 2.5
    bus = Bus(dur)
    # a tone pair near 3 kHz is the loudest thing per watt in the set (K-weighting,
    # and a phone plays all of it): kept low so it marks the moment without
    # setting the file's level (measured: it adds about 1 LU to blended momentary)
    bus.add(whistle([(0.0, 0.11), (0.17, 0.34)], r), 0.0, 0.15, 0.1)
    bus.add(surdo(55, 1.0, r), 0.05, 0.8)
    t = 0.25
    while t < 0.52:
        bus.add(conga(240 if int(t * 40) % 2 else 200, 0.15, r), t, 0.15 + 0.25 * (t - 0.25) / 0.27, -0.3)
        t += 0.04
    bus.add(cheer(2.35, 2, r), 0.12, 1.0)
    at = 0.55
    bus.add(surdo(55, 1.0, r), at, 0.9)
    for k, note in enumerate((72, 76, 79, 81, 86)):              # C6/9
        bus.add(steelpan(hz(note), 1.8, r, 0.9), at + 0.015 * k, 0.28, (-0.5, 0.5, -0.2, 0.25, 0.0)[k])
    bus.add(strum("C", r, True, 1.6), at, 0.3, 0.3)
    bus.add(bass(hz(36), 1.6, r), at, 0.5)
    return finish(bus.x, dur, make_room(1.4, 1.0, r), 0.18, fade=0.7)


def s_transition():
    """Scene wipe (into and out of the finals, also the loading reveal): a
    wave breaking across the screen left to right, sand hissing behind it."""
    r = rng_for("transition")
    dur = 1.9
    n = n_of(dur)
    t = t_of(n)
    a = surf_wave(dur, r, 0.42)
    b = surf_wave(dur, r, 0.45)
    p = np.clip(t / dur, 0, 1)
    x = np.column_stack((a * (1.0 - 0.6 * p), b * (0.4 + 0.6 * p)))
    rumble = filt(sos_lp(180, 2), r.normal(0, 1, n)) * np.sin(np.pi * p) ** 2
    x += 1.5 * rumble[:, None]
    bus = Bus(dur)
    bus.x += x
    bus.add(sand_spray(1.0, r, 1.0, 0.3), 0.75, 0.35, 0.4)
    return finish(bus.x, dur, make_room(1.0, 0.8, r), 0.12, fade=0.35)


def s_fs_intro():
    """Night finals open: three floodlight banks clunk on, a marimba run up A
    minor, then drums, a rolled pan chord and the stand roaring."""
    r = rng_for("fs_intro")
    dur = 3.1
    bus = Bus(dur)
    for k, p in enumerate((-0.6, 0.6, 0.0)):
        bus.add(floodlight(r), 0.22 * k, 0.7, p)
    for k, note in enumerate((57, 60, 64, 69, 72, 76, 81)):     # A3 .. A5
        bus.add(marimba(hz(note), 0.7, r, 0.6), 0.55 + 0.06 * k, 0.4, -0.6 + 0.2 * k)
    at = 0.95
    bus.add(surdo(55, 1.2, r), at, 1.0)
    bus.add(conga(200, 0.4, r, 0.9), at, 0.35, -0.3)
    for k, note in enumerate((69, 72, 76, 81, 83)):              # A minor add9
        bus.add(steelpan(hz(note), 2.0, r, 1.0), at + 0.015 * k, 0.26, (-0.5, 0.5, -0.2, 0.25, 0.0)[k])
    bus.add(strum("Am", r, True, 1.8), at, 0.3, 0.3)
    bus.add(bass(hz(45), 1.8, r), at, 0.55)
    for k, note in enumerate((57, 60, 64)):
        bus.add(pad(hz(note), 2.0, r, 0.3, 0.8), at, 0.18, (-0.4, 0.0, 0.4)[k])
    bus.add(cheer(2.1, 2, r), at, 0.6)
    return finish(bus.x, dur, make_room(1.6, 1.2, r), 0.2, fade=0.8)


def s_fs_outro():
    """Free-game result panel: a marimba glissando up into a warm C chord -
    strum, rolled pan, pad - over applause. Soft-edged on purpose: from 25x a
    tier sting plays with it and carries the hit."""
    r = rng_for("fs_outro")
    dur = 3.2
    bus = Bus(dur)
    gl = (60, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84)
    for k, note in enumerate(gl):
        bus.add(marimba(hz(note), 0.8, r, 0.5), 0.004 + 0.03 * k, 0.3, -0.7 + 1.4 * k / (len(gl) - 1))
    land = 0.33
    bus.add(surdo(55, 1.2, r), land, 0.6)
    bus.add(bass(hz(36), 2.4, r), land, 0.5)
    for k, note in enumerate((72, 76, 79, 84)):
        bus.add(steelpan(hz(note), 2.4, r, 1.1), land + 0.03 * k, 0.26, (-0.4, 0.4, -0.15, 0.2)[k])
    bus.add(strum("C", r, True, 2.2, spread=0.03), land, 0.35, 0.3)
    for k, note in enumerate((60, 64, 67)):
        bus.add(pad(hz(note), 2.6, r, 0.4, 1.2), land, 0.16, (-0.4, 0.0, 0.4)[k])
    for k, note in enumerate((88, 91, 93)):                      # E6 G6 A6
        bus.add(steelpan(hz(note), 1.0, r, 0.6, bright=0.6), 0.9 + 0.12 * k, 0.2, (0.5, -0.5, 0.2)[k])
    bus.add(applause(3.0, 50, r, lambda u: min(1.0, u * 3) * (1 - 0.6 * u)), 0.2, 0.23)
    bus.add(cheer(2.9, 2, r, attack=0.4), 0.3, 0.4)
    return finish(bus.x, dur, make_room(1.6, 1.2, r), 0.18, fade=0.8)


def s_line_win():
    """A paying spin: three quick pan notes up to C, a soft strum under the
    last. Short, no low end - it plays on almost every other spin."""
    r = rng_for("line_win")
    bus = Bus(0.75)
    notes = (76, 79, 84)
    for k, note in enumerate(notes):
        bus.add(steelpan(hz(note), 0.6, r, 0.3 if k < 2 else 0.5), 0.004 + 0.045 * k, (0.5, 0.55, 0.75)[k], (-0.3, 0.3, 0.0)[k])
    last = 0.004 + 0.045 * 2
    bus.add(marimba(hz(72), 0.5, r, 0.4), last, 0.35)
    bus.add(strum("C", r, True, 0.55, bright=0.7), last, 0.25, 0.3)
    bus.add(shaker(0.1, r), last, 0.12, 0.45)
    return finish(bus.x, 0.71, make_room(0.8, 0.7, r), 0.14, fade=0.25)


# ── the win ladder ───────────────────────────────────────────────────────────

TIER_LENGTHS = {"big": 2.2, "super": 2.8, "mega": 3.4, "epic": 4.1, "max": 5.0}
LANDING = {1: 0.42, 2: 0.58, 3: 1.2, 4: 2.0, 5: 2.43}  # MAX: the count-up's last frame
CROWD = {1: 1.0, 2: 1.5, 3: 2.0, 4: 2.5, 5: 3.0}
# The stand sits UNDER the music, a little closer each tier: crowd minus the
# rest (integrated) measured at about -6 / -5 / -4 / -3 / -2.5 LU.
CROWD_MIX = {1: 0.68, 2: 0.48, 3: 0.53, 4: 0.42, 5: 0.38}
SPARKLE = (84, 86, 88, 91, 93)  # C6 D6 E6 G6 A6


def impact(bus: Bus, r, stage: int) -> None:
    """The banner slam (Win.svelte flashes and shakes at 0-0.28 s): drums and
    a pan chord on the picture, harder every tier."""
    at = 0.004
    # the drum is felt on headphones but a phone cannot play it; past ~0.9 it
    # only buys limiter gain reduction, so the bells and the crowd carry the
    # growth from tier to tier
    bus.add(surdo(55, 1.0, r), at, 0.7 + 0.04 * stage)
    bus.add(conga(180, 0.4, r, 0.8), at, 0.45, -0.3)
    bus.add(conga(260, 0.4, r, 0.8), at + 0.01, 0.35, 0.3)
    for k, note in enumerate((60, 64, 67, 72)):
        bus.add(steelpan(hz(note), 1.2, r, 0.7), at + 0.01 * k, 0.3, (-0.4, 0.4, -0.15, 0.2)[k])
    bus.add(sand_spray(0.6, r, 1.0 + 0.2 * stage, 0.12), at, 0.2 + 0.04 * stage)
    if stage >= 3:
        bus.add(bass(hz(36), 0.8, r), at, 0.5)


def run(bus: Bus, r, notes, start: float, step: float, amp: float = 0.4) -> None:
    """Rising pan run, doubled an octave down on marimba, sweeping left to right."""
    for k, note in enumerate(notes):
        at = start + k * step
        p = -0.6 + 1.2 * k / max(1, len(notes) - 1)
        bus.add(steelpan(hz(note), 0.9, r, 0.6), at, amp, p)
        bus.add(marimba(hz(note - 12), 0.6, r, 0.5), at + 0.004, amp * 0.5, -0.5 * p)


def bloom(bus: Bus, r, at: float, stage: int, hold: float, weight: float = 1.0) -> None:
    """The landing: C6/9 rolled on the pans, the ukulele strumming on, bass
    and drum. `weight` > 1 makes the landing the loudest moment."""
    w = weight
    chord = [72, 76, 79, 84] + ([81] if stage >= 2 else []) + ([86] if stage >= 4 else [])
    for k, note in enumerate(chord):
        bus.add(steelpan(hz(note), hold + 0.8, r, 0.9 + 0.1 * stage), at + 0.016 * k, 0.26 * w, (-0.5, 0.5, -0.2, 0.25, 0.0, 0.35)[k])
    bus.add(surdo(55, 1.0, r), at, 0.7 * w)
    bus.add(bass(hz(36), hold, r), at, 0.5 * w)
    # island strum carrying on through the hold (100 bpm eighths, swung)
    beat = 0.6
    slots = ((0, True), (2, True), (3, False), (5, False), (6, True), (7, False))
    bar = 0
    while True:
        done = False
        for slot, down in slots:
            tt = at + bar * 4 * beat + slot * beat / 2 + (0.04 if slot % 2 else 0)
            if tt > at + hold * (0.4 + 0.12 * stage):
                done = True
                break
            vel = (0.3 if down else 0.2) * (1.0 - 0.4 * (tt - at) / hold) * w
            bus.add(strum("C" if bar % 2 == 0 else "F", r, down, 0.6), tt, vel, 0.3)
        if done:
            break
        bar += 1
    if stage >= 3:
        tt = at + 0.05
        while tt < at + hold * 0.5:
            bus.add(marimba(hz(76 if int((tt - at) / 0.06) % 2 else 72), 0.3, r, 0.4), tt, 0.12 * w, -0.4)
            tt += 0.06


def shower(bus: Bus, r, start: float, end: float, rate: float, amp: float) -> None:
    """High pan grains falling, thinning towards `end`."""
    tt = start
    while True:
        tt += r.exponential(1 / rate)
        if tt >= end:
            break
        u = (tt - start) / (end - start)
        note = SPARKLE[r.integers(len(SPARKLE))]
        bus.add(steelpan(hz(note), 0.45, r, 0.25, stick=0.05, bright=0.5), tt, amp * r.uniform(0.35, 1.0) * (1 - 0.6 * u), r.uniform(-0.85, 0.85))


def drum_roll(bus: Bus, r, start: float, end: float, amp: float) -> None:
    tt, k = start, 0
    while tt < end:
        u = (tt - start) / (end - start)
        bus.add(conga(260 if k % 2 else 200, 0.2, r, 0.4), tt, amp * (0.25 + 0.75 * u ** 1.5), -0.3 if k % 2 else 0.3)
        tt += 0.075 - 0.035 * u
        k += 1


def riser(bus: Bus, r, at: float, dur: float, notes, amp: float) -> None:
    """A reversed pan chord and a rising air rush, ending ON the landing."""
    x = np.zeros(n_of(dur))
    for note in notes:
        x += steelpan(hz(note), dur, r, dur * 0.5)
    x = x[::-1].copy() * ramp_env(len(x), 0.01, 0.006)
    bus.add(x, at, amp)
    bus.add(whoosh(dur, 400, 3200, r, 0.97, 0.9), at, amp * 0.6)


def s_tier(stage: int, name: str) -> np.ndarray:
    r = rng_for(f"win_tier_{name}")
    length = TIER_LENGTHS[name]
    land = LANDING[stage]
    bus = Bus(length)
    impact(bus, r, stage)
    cm = CROWD_MIX[stage]
    bus.add(cheer(length - 0.05, CROWD[stage] if stage < 4 else 2.0, r, spread=0.12 * stage), 0.02, cm)
    bus.add(applause(length - land, 15 + 15 * stage, r, lambda u: min(1.0, u * 4) * (1 - 0.35 * u)), land, cm * (0.19 + 0.06 * stage))
    if stage == 1:
        # BIG: a quick run up the C chord and a bright landing
        run(bus, r, (72, 76, 79, 84), 0.11, 0.07)
        bloom(bus, r, land, 1, 1.3)
        shower(bus, r, 0.4, 1.6, 7, 0.16)
        room, wet, fade = make_room(1.2, 0.9, r), 0.16, 0.45
    elif stage == 2:
        run(bus, r, (67, 72, 76, 79, 84, 88), 0.11, 0.07)
        bloom(bus, r, land, 2, 1.9, weight=1.1)
        shower(bus, r, 0.55, 2.1, 10, 0.17)
        room, wet, fade = make_room(1.3, 1.0, r), 0.17, 0.5
    elif stage == 3:
        # MEGA: Am - F - G stabs, then the C landing
        run(bus, r, (64, 67, 69, 72, 76, 79, 81, 84), 0.11, 0.07)
        for at, chord in ((0.72, "Am"), (0.86, "F"), (1.0, "G")):
            bus.add(strum(chord, r, True, 0.3, spread=0.008), at, 0.35, 0.3)
            bus.add(surdo(60, 0.4, r), at, 0.4)
        bloom(bus, r, land, 3, 1.8)
        shower(bus, r, 1.1, 3.0, 13, 0.18)
        room, wet, fade = make_room(1.4, 1.1, r), 0.18, 0.6
    elif stage == 4:
        # EPIC: run, Am - F stabs, a G drum roll and riser, the stand rising
        # INTO the C landing
        run(bus, r, (57, 60, 64, 69, 72, 76, 81, 84), 0.11, 0.075)
        for at, chord in ((0.8, "Am"), (0.95, "Am"), (1.1, "F"), (1.28, "F")):
            bus.add(strum(chord, r, True, 0.3, spread=0.008), at, 0.38, 0.3)
            bus.add(surdo(60, 0.4, r), at, 0.45)
        drum_roll(bus, r, 1.42, 1.98, 0.3)
        riser(bus, r, 1.4, 0.6, (67, 71, 74, 79), 0.6)
        bus.add(cheer(length - land + 0.05, 2.5, r, attack=0.08, spread=0.25), land - 0.05, cm * 1.1)
        bloom(bus, r, land, 4, 2.0, weight=1.2)
        for k, note in enumerate((93, 91, 88, 84, 79)):
            bus.add(steelpan(hz(note), 1.0, r, 0.7, bright=0.7), 2.5 + 0.12 * k, 0.18, 0.5 * np.sin(k * 1.7))
        shower(bus, r, 1.9, 3.9, 16, 0.19)
        room, wet, fade = make_room(1.5, 1.2, r), 0.19, 0.7
    else:
        # MAX: everything - run, Am / F / G stabs, the roll and riser, the
        # whole arena on the landing at 2.43 s, a pan peal running down
        run(bus, r, (60, 64, 67, 72, 76, 79, 84, 88), 0.11, 0.07)
        for at, chord in ((0.78, "Am"), (0.92, "Am"), (1.06, "Am"), (1.24, "F"), (1.38, "F"), (1.56, "G"), (1.68, "G")):
            bus.add(strum(chord, r, True, 0.3, spread=0.008), at, 0.4, 0.3)
            bus.add(surdo(60, 0.4, r), at, 0.5)
        drum_roll(bus, r, 1.8, 2.4, 0.34)
        riser(bus, r, 1.76, 0.68, (67, 71, 74, 79, 83), 0.65)
        bus.add(cheer(length - land + 0.05, 3.0, r, attack=0.08, spread=0.7), land - 0.05, cm * 1.25)
        bloom(bus, r, land, 5, 2.3, weight=1.05)
        peal = (93, 91, 88, 86, 84, 81, 79, 76, 72)
        for k, note in enumerate(peal):
            bus.add(steelpan(hz(note), 1.2, r, 0.8), 3.1 + 0.09 * k, 0.2, 0.55 * np.sin(k * 1.3))
        shower(bus, r, 2.3, 4.8, 20, 0.2)
        room, wet, fade = make_room(1.6, 1.3, r), 0.2, 0.7
    return finish(bus.x, length, room, wet, fade)


def s_win_cap() -> np.ndarray:
    """Max-win stop: the referee's final whistle (one half-second blast), the whole arena, drums,
    a C6/9 bloom, a pan peal down, a second hit and sparkles."""
    r = rng_for("win_cap")
    dur = 4.0
    bus = Bus(dur)
    at = 0.004
    bus.add(whistle([(0.0, 0.5)], r), at, 0.1, 0.1)  # low for the same reason as feature_bell
    bus.add(surdo(55, 1.2, r), at, 1.0)
    bus.add(surdo(80, 1.0, r), at + 0.01, 0.5, 0.2)
    bus.add(cheer(dur - 0.1, 3.0, r), 0.08, 0.6)
    for k, note in enumerate((60, 64, 67, 72, 76, 79)):
        bus.add(steelpan(hz(note), 2.5, r, 1.2), at + 0.012 * k, 0.24, (-0.5, 0.5, -0.2, 0.25, -0.1, 0.1)[k])
    bus.add(strum("C", r, True, 2.0), at, 0.32, 0.3)
    bus.add(bass(hz(36), 2.0, r), at, 0.55)
    for k, note in enumerate((93, 91, 88, 86, 84, 81, 79, 76, 72, 67)):
        bus.add(steelpan(hz(note), 1.4, r, 0.8), 0.6 + 0.095 * k, 0.22, 0.6 * np.sin(k * 1.3))
    bus.add(surdo(55, 1.0, r), 1.6, 0.8)
    for k, note in enumerate((72, 76, 79, 84, 88)):
        bus.add(steelpan(hz(note), 1.8, r, 1.0), 1.6 + 0.014 * k, 0.22, (-0.5, 0.5, -0.2, 0.25, 0.0)[k])
    bus.add(applause(2.5, 70, r, lambda u: 1 - 0.6 * u), 1.4, 0.24)
    shower(bus, r, 1.7, 3.6, 14, 0.14)
    return finish(bus.x, dur, make_room(1.6, 1.3, r), 0.2, fade=0.8)


# ── loops ────────────────────────────────────────────────────────────────────

COIN_LOOP_S = 3.0


def s_coin_loop() -> np.ndarray:
    """Count-up bed, seamless at 3.0 s: an even rain of high pan and marimba
    grains, the shaker on sixteenths, the stand clapping along on every half
    second, a faint chord breathing - quiet enough to sit UNDER every sting."""
    r = rng_for("coin_shimmer")
    L = COIN_LOOP_S
    n = n_of(L)
    bus = Bus(L + 2.5)
    grains = 54
    for k in range(grains):
        at = ((k + r.uniform(-0.3, 0.3)) * L / grains) % L
        note = SPARKLE[r.integers(len(SPARKLE))]
        if r.uniform() < 0.7:
            g = steelpan(hz(note), 0.7, r, r.uniform(0.15, 0.3), stick=0.05, bright=0.5)
        else:
            g = marimba(hz(note - 12), 0.5, r, 0.3)
        bus.add(g, at, r.uniform(0.28, 0.42), (1 if k % 2 else -1) * r.uniform(0.15, 0.8))
    for k in range(24):
        bus.add(shaker(0.12, r, (0.6, 0.3, 0.9, 0.35)[k % 4] * r.uniform(0.85, 1.0)), k * L / 24, 0.18, 0.45)
    claps = [clap(r) for _ in range(12)]
    for k in range(6):
        for j in range(5):
            bus.add(claps[(5 * k + j) % 12], k * L / 6 + r.uniform(0, 0.02), 0.16, r.uniform(-0.8, 0.8))
    x = fold(with_room(bus.x, make_room(1.2, 0.9, r), 0.25), n)
    t = t_of(n)
    for k, note in enumerate((72, 76, 79, 84)):
        f = round(hz(note) * L) / L  # integer cycles per loop
        tone = np.sin(2 * np.pi * f * t + r.uniform(0, 2 * np.pi))
        swell = 0.65 + 0.35 * np.sin(2 * np.pi * 2.0 * t + k * np.pi / 2)
        x += pan(tone * swell, (-0.6, 0.6, -0.25, 0.25)[k]) * 0.01
    x = filt_circular(sos_hp(32), x)
    x = filt_circular(sos_lp(10000, 4), x)
    return x - x.mean(axis=0)


def s_tension_loop() -> np.ndarray:
    """Spare tension bed (this game never teases; Anticipations.svelte is not
    mounted): a heartbeat on the low drum, the stand hushed, a low A drone."""
    r = rng_for("reel_tension")
    L = 2.4
    n = n_of(L)
    bus = Bus(L + 2.0)
    for k in range(3):
        bus.add(surdo(52, 0.6, r), k * 0.8, 0.9)
        bus.add(surdo(52, 0.5, r), k * 0.8 + 0.22, 0.6)
    bus.add(loop_stream(murmur(L + 1.0, 14, r), L, 1.0), 0.0, 0.5)
    for k in range(32):
        bus.add(shaker(0.08, r, 0.4 + 0.3 * (k % 2)), k * L / 32, 0.06, 0.45)
    x = finish_loop(bus.x, L, make_room(1.0, 0.8, r), 0.15)
    t = t_of(n)
    for note, g in ((45, 0.05), (52, 0.025)):
        f = round(hz(note) * L) / L
        tone = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)
        trem = 0.75 + 0.25 * np.sin(2 * np.pi * t / L * 3)
        x += np.column_stack((tone, tone)) * trem[:, None] * g
    return x - x.mean(axis=0)


# ── music ────────────────────────────────────────────────────────────────────

# Melody bars: (beat, MIDI note, length in beats). Chords C | G | Am | F.
_MG_A = [
    [(0, 76, 1), (1, 79, 0.5), (1.5, 81, 0.5), (2, 79, 1), (3, 76, 0.5), (3.5, 74, 0.5)],
    [(0, 74, 1.5), (1.5, 71, 0.5), (2, 74, 1), (3, 79, 1)],
    [(0, 76, 1), (1, 72, 0.5), (1.5, 76, 0.5), (2, 81, 1.5), (3.5, 79, 0.5)],
    [(0, 77, 1), (1, 76, 0.5), (1.5, 74, 0.5), (2, 72, 2)],
]
_MG_A2 = _MG_A[:3] + [[(0, 77, 1), (1, 81, 0.5), (1.5, 79, 0.5), (2, 76, 1), (3, 74, 1)]]
_MG_B = [
    [(0, 84, 1), (1, 81, 0.5), (1.5, 79, 0.5), (2, 81, 0.5), (2.5, 84, 0.5), (3, 79, 1)],
    [(0, 79, 1), (1, 74, 0.5), (1.5, 79, 0.5), (2, 83, 1), (3, 81, 0.5), (3.5, 79, 0.5)],
    [(0, 81, 1.5), (1.5, 76, 0.5), (2, 79, 0.5), (2.5, 81, 0.5), (3, 84, 1)],
    [(0, 81, 1), (1, 79, 0.5), (1.5, 77, 0.5), (2, 76, 1), (3, 74, 1)],
]
_MG_C = [
    [(0, 72, 0.5), (0.5, 76, 0.5), (1, 79, 2), (3.5, 76, 0.5)],
    [(0, 74, 0.5), (0.5, 79, 0.5), (1, 83, 2), (3.5, 79, 0.5)],
    [(0, 81, 0.5), (0.5, 79, 0.5), (1, 76, 1), (2, 72, 1), (3, 76, 1)],
    [(0, 77, 1.5), (1.5, 76, 0.5), (2, 74, 1), (3, 71, 0.5), (3.5, 74, 0.5)],
]
MG_MELODY = _MG_A + _MG_A2 + _MG_B + _MG_A + _MG_C   # 20 bars

# Chords Am | F | C | G; bars 0-3 and 16-19 carry no melody (groove, breakdown).
_FG_A = [
    [(0, 76, 1.5), (1.5, 74, 0.5), (2, 72, 1), (3, 69, 1)],
    [(0, 72, 1), (1, 74, 0.5), (1.5, 76, 0.5), (2, 77, 1.5), (3.5, 76, 0.5)],
    [(0, 79, 1), (1, 76, 1), (2, 72, 1), (3, 76, 1)],
    [(0, 74, 2), (2, 71, 1), (3, 74, 1)],
]
_FG_B = [
    [(0, 81, 1), (1, 79, 0.5), (1.5, 76, 0.5), (2, 79, 1), (3, 81, 1)],
    [(0, 84, 1.5), (1.5, 81, 0.5), (2, 77, 1), (3, 76, 1)],
    [(0, 79, 1), (1, 81, 0.5), (1.5, 79, 0.5), (2, 76, 1), (3, 72, 1)],
    [(0, 74, 1), (1, 76, 0.5), (1.5, 74, 0.5), (2, 71, 2)],
]
FG_MELODY = [[]] * 4 + _FG_A + _FG_B + _FG_A + [[]] * 4   # 20 bars


def pan_note(bus: Bus, r, note: int, at: float, beats: float, beat: float, vel: float, p: float = -0.1) -> None:
    """A melody note on the steel pan; long notes are rolled on sixteenths."""
    length = beats * beat
    if beats >= 1.5:
        tt, k = 0.0, 0
        while tt < length - beat / 8:
            v = vel if k == 0 else vel * 0.4 * r.uniform(0.85, 1.0)
            bus.add(steelpan(hz(note), (length + 0.6) if k == 0 else 0.5, r, 0.6), at + tt, v, p)
            tt += beat / 4
            k += 1
    else:
        bus.add(steelpan(hz(note), length + 0.7, r, 0.8), at, vel, p)


def music_base(stems=None) -> np.ndarray:
    """Daytime preliminaries: C major island pop, 100 bpm, 20 bars = 48.0 s."""
    want = (lambda s: True) if stems is None else (lambda s: s in stems)
    r = rng_for("bgm_base")
    beat = 0.6
    bars = 20
    L = bars * 4 * beat
    swing = 0.07 * beat
    bus = Bus(L + 4.0)

    def at8(bar, slot):
        return bar * 4 * beat + slot * beat / 2 + (swing if slot % 2 else 0)

    def at16(bar, s):
        return bar * 4 * beat + s * beat / 4 + (swing * 0.5 if s % 2 else 0)

    chords = ("C", "G", "Am", "F")
    roots = (36, 43, 45, 41)    # C2 G2 A2 F2
    fifths = (43, 50, 52, 48)
    for bar in range(bars):
        c = bar % 4
        at = bar * 4 * beat
        if want("uke"):  # island strum: D . D U . U D U
            for slot, down in ((0, True), (2, True), (3, False), (5, False), (6, True), (7, False)):
                vel = (0.21 if down else 0.14) * (1.15 if slot == 0 else 1.0) * r.uniform(0.85, 1.0)
                bus.add(strum(chords[c], r, down, 0.7 if down else 0.5, bright=0.9), at8(bar, slot), vel, 0.3)
        if want("bass"):
            for b, note, length, v in ((0, roots[c], 1.3, 0.34), (1.5, fifths[c], 0.45, 0.24),
                                       (2, roots[c], 1.0, 0.29), (3.5, roots[c] + 12, 0.45, 0.22)):
                bus.add(bass(hz(note), length * beat + 0.2, r), at + b * beat + (swing if b % 1 else 0), v)
        if want("perc"):
            for s in range(16):
                acc = (0.5, 0.25, 0.75, 0.3)[s % 4] * r.uniform(0.8, 1.0)
                bus.add(shaker(0.12, r, acc), at16(bar, s), 0.22, 0.45)
            bus.add(conga(150, 0.35, r), at, 0.2, -0.25)
            bus.add(conga(200, 0.3, r, 0.9), at + beat, 0.15, -0.25)
            bus.add(conga(200, 0.35, r), at + 3 * beat, 0.18, -0.25)
            bus.add(conga(200, 0.35, r), at8(bar, 7), 0.18, -0.25)
            for s in (3, 11):
                bus.add(conga(400, 0.2, r, 0.3), at16(bar, s), 0.1, 0.3)
            bus.add(surdo(60, 0.4, r), at, 0.3)
            bus.add(surdo(60, 0.4, r), at + 2 * beat, 0.2)
        if want("melody"):
            for b, note, beats in MG_MELODY[bar]:
                pos = at + b * beat + (swing if (b * 2) % 2 == 1 else 0)
                pan_note(bus, r, note, pos, beats, beat, 0.34)
                if 12 <= bar < 16:
                    bus.add(marimba(hz(note - 12), beats * beat + 0.4, r, 0.5), pos + 0.004, 0.2, 0.35)
        if want("marimba") and (bar < 4 or bar >= 16):
            tones = {"C": (60, 64, 67), "G": (59, 62, 67), "Am": (60, 64, 69), "F": (60, 65, 69)}[chords[c]]
            for slot in range(8):
                note = tones[(0, 1, 2, 1, 2, 0, 1, 2)[slot]] + (12 if slot in (2, 6) else 0)
                bus.add(marimba(hz(note), 0.4, r, 0.35), at8(bar, slot), 0.1 * r.uniform(0.85, 1.0), -0.35)
    if want("surf"):
        sea = surf_bed(L, r)
        bus.x[: len(sea)] += 0.1 * sea
    return finish_loop(bus.x, L, make_room(1.2, 0.8, r), 0.15, lp=12000)


def music_feature(stems=None) -> np.ndarray:
    """Night finals: A natural minor, 120 bpm, 20 bars = 40.0 s - surdo,
    claps on 2 and 4, marimba ostinato, pad, steel pan, the night crowd."""
    want = (lambda s: True) if stems is None else (lambda s: s in stems)
    r = rng_for("bgm_feature")
    beat = 0.5
    bars = 20
    L = bars * 4 * beat
    bus = Bus(L + 4.0)
    chords = ("Am", "F", "C", "G")
    roots = (45, 41, 48, 43)    # A2 F2 C3 G2
    arp = {"Am": (69, 72, 76), "F": (69, 72, 77), "C": (67, 72, 76), "G": (67, 71, 74)}
    pads = {"Am": (57, 60, 64), "F": (57, 60, 65), "C": (55, 60, 64), "G": (55, 59, 62)}
    claps = [clap(r) for _ in range(16)]
    for bar in range(bars):
        c = chords[bar % 4]
        at = bar * 4 * beat
        breakdown = bar >= 16
        if want("pad"):
            for k, note in enumerate(pads[c]):
                bus.add(pad(hz(note), 4 * beat + 0.4, r, 0.3, 0.5), at, 0.09, (-0.5, 0.0, 0.5)[k])
        if want("marimba"):
            notes = arp[c] + (arp[c][0] + 12,)
            for s, idx in enumerate((0, 1, 2, 1, 0, 1, 2, 3, 0, 1, 2, 1, 3, 2, 1, 2)):
                acc = 1.0 if s in (0, 3, 6, 8, 11, 14) else 0.6
                g = 0.18 * acc * r.uniform(0.85, 1.0) * (0.7 if breakdown else 1.0)
                bus.add(marimba(hz(notes[idx]), 0.35, r, 0.45), at + s * beat / 4, g, -0.35 if s % 2 else -0.15)
        if want("bass"):
            root = roots[bar % 4]
            if not breakdown or bar == 19:
                for e, off in enumerate((0, 0, 12, 0, 0, 12, 0, 7)):
                    bus.add(bass(hz(root + off), beat / 2 + 0.1, r), at + e * beat / 2, 0.25 if e % 2 == 0 else 0.18)
            else:  # the breakdown keeps a pedal under it, so the bed never drops out
                bus.add(bass(hz(root), 4 * beat, r), at, 0.24)
        if want("perc"):
            bus.add(surdo(55, 0.6, r), at, 0.5)
            for b in (1, 3):  # the stand clapping on 2 and 4, softer in the breakdown
                for j in range(3):
                    bus.add(claps[(bar * 6 + b * 3 + j) % 16], at + b * beat + r.uniform(0, 0.015),
                            0.11 if breakdown else 0.17, (-0.5, 0.1, 0.6)[j])
            for s in range(16):
                bus.add(shaker(0.1, r, (0.55, 0.3, 0.8, 0.35)[s % 4] * r.uniform(0.8, 1.0)), at + s * beat / 4,
                        0.1 if breakdown else 0.2, 0.45)
            if not breakdown:
                bus.add(surdo(55, 0.5, r), at + 2 * beat, 0.38)
                if bar % 2:
                    bus.add(surdo(70, 0.3, r), at + 3.75 * beat, 0.25)
                for b, f, sl in ((0.75, 220, 0.0), (1.5, 260, 0.9), (2.5, 220, 0.0), (3.0, 220, 0.0), (3.5, 260, 0.9)):
                    bus.add(conga(f, 0.3, r, sl), at + b * beat, 0.16, -0.3)
            if bar == 19:
                drum_roll(bus, r, at + 2 * beat, at + 4 * beat, 0.35)
        if want("melody"):
            for b, note, beats in FG_MELODY[bar]:
                pan_note(bus, r, note, at + b * beat, beats, beat, 0.32, 0.1)
                if 12 <= bar < 16:
                    bus.add(marimba(hz(note - 12), beats * beat + 0.3, r, 0.5), at + b * beat + 0.004, 0.16, 0.35)
    if want("crowd"):
        m = loop_stream(murmur(L + 2.0, 24, r), L, 2.0)
        bus.x[: len(m)] += 0.25 * m
        for bar, gain in ((4, 0.22), (12, 0.22), (16, 0.3)):
            ch = filt(sos_lp(2200, 2), cheer(3.0, 1, r, attack=0.6))
            place(bus.x, ch * ramp_env(len(ch), 0.6, 1.5)[:, None], bar * 4 * beat - 0.3, gain)
    if want("surf"):
        sea = surf_bed(L, r, gap=(8.0, 13.0))
        bus.x[: len(sea)] += 0.04 * sea
    return finish_loop(bus.x, L, make_room(1.6, 1.3, r), 0.2, lp=12000)


MUSIC_LENGTHS = {"bgm_base": 48.0, "bgm_feature": 40.0}
# The outgoing tracks' integrated loudness (LUFS, measured 2026-12-17). Not
# their one-channel RMS: they were bass-heavy (spectral centroid ~170 Hz), and
# at the same RMS these brighter tracks (~350-540 Hz) measured 0.3-2 LU louder
# against the effects than the music they replace.
MUSIC_TARGET_INTEGRATED = {"bgm_base": -22.4, "bgm_feature": -21.6}


# ── levels ───────────────────────────────────────────────────────────────────
# Win ladder: blended momentary max (LUFS) per file, as before. After the
# per-cue volumes in Sound.svelte (SPRITE_TO_CN, unchanged) the line win sits
# 3 LU under BIG and every tier ~1 LU over the one below.
WIN_TARGETS = {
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

# Every other one-shot: the outgoing file's blended momentary max (mean of
# full-range and phone), measured 2026-12-17 before it was replaced.
ONE_SHOT_TARGETS = {
    "btn": -17.4,
    "spin": -20.4,
    "reel_stop": -21.8,
    "reel_stop_block": -17.8,
    "vial_fill": -10.7,
    "wild_charge": -13.1,
    # the spike: the outgoing file was -16.2, but it was mostly sub-bass, and
    # at that target the brighter spike played 1.4 LU UNDER the forecast that
    # sets it up (the old one was 0.3 over); 2 dB more puts it level with it
    "wild_release": -14.2,
    "ladder_step": -10.3,
    # between the forecast and the ladder step: a beat of its own, under a ladder step
    "spotlight": -11.8,
    "plus_spins": -10.3,
    "feature_bell": -11.7,
    "transition": -12.6,
    "fs_intro": -12.1,
}
TENSION_TARGET_INTEGRATED = -17.2   # the outgoing loop's integrated loudness

BUILDERS = {
    "btn": s_btn,
    "spin": s_spin,
    "reel_stop": s_reel_stop,
    "reel_stop_block": s_reel_stop_block,
    "vial_fill": s_vial_fill,
    "wild_charge": s_wild_charge,
    "wild_release": s_wild_release,
    "ladder_step": s_ladder_step,
    "spotlight": s_spotlight,
    "plus_spins": s_plus_spins,
    "feature_bell": s_feature_bell,
    "transition": s_transition,
    "fs_intro": s_fs_intro,
    "fs_outro": s_fs_outro,
    "line_win": s_line_win,
    "win_cap": s_win_cap,
    **{f"scatter_{i}": (lambda i=i: s_scatter(i)) for i in range(1, 6)},
    **{f"win_tier_{name}": (lambda st=st, name=name: s_tier(st, name)) for st, name in enumerate(TIER_LENGTHS, start=1)},
    "coin_shimmer": s_coin_loop,
    "reel_tension": s_tension_loop,
}
MUSIC = {"bgm_base": music_base, "bgm_feature": music_feature}


def render(name: str) -> tuple[np.ndarray, str]:
    """name -> (levelled stereo float, how it was levelled)."""
    if name in MUSIC:
        y = MUSIC[name]()
        assert len(y) == n_of(MUSIC_LENGTHS[name])
        target = MUSIC_TARGET_INTEGRATED[name]
        integ, _ = loudness(np.tile(y, (2, 1)))
        y = y * min(db(target - integ), db(-3.0) / np.abs(y).max())
        return y, f"music, {target} LUFS integrated (gain only)"
    x = BUILDERS[name]()
    if name.startswith("scatter_"):
        # one gesture: one-channel RMS, +1 dB a landing, under -1.5 dBFS
        i = int(name[-1])
        gain = min(db(-23.0 + (i - 1)) / rms_l(x), db(-1.5) / np.abs(x).max())
        return x * gain, f"scatter group, {-23.0 + (i - 1):.0f} dB RMS (left)"
    if name == "coin_shimmer":
        integ, _ = loudness(np.tile(x, (3, 1)))
        y = x * db(COIN_TARGET_INTEGRATED - integ)
        assert np.abs(y).max() < db(-1.5), "coin loop peak over -1.5 dBFS"
        return y, f"loop, gain only, {COIN_TARGET_INTEGRATED} LUFS integrated"
    if name == "reel_tension":
        integ, _ = loudness(np.tile(x, (3, 1)))
        y = x * db(TENSION_TARGET_INTEGRATED - integ)
        assert np.abs(y).max() < db(-1.5), "tension loop peak over -1.5 dBFS"
        return y, f"loop, gain only, {TENSION_TARGET_INTEGRATED} LUFS integrated"
    target = WIN_TARGETS.get(name, ONE_SHOT_TARGETS.get(name))
    y, reduction = level(x, target, "momentary")
    return y, f"{target} LUFS blended momentary, limiter {reduction:.1f} dB"


def to_int16(x: np.ndarray) -> np.ndarray:
    return np.int16(np.round(np.clip(x, -1, 1) * 32767))


def write_wav(path: Path, x: np.ndarray, note: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    assert np.abs(x).max() < 0.999, (path, np.abs(x).max())
    wavfile.write(path, SR, to_int16(x))
    integ, mmax = loudness(x)
    print(f"  {path.name:20} {len(x) / SR:5.2f}s  peak {20 * np.log10(np.abs(x).max()):5.1f} dBFS  "
          f"RMS(L) {20 * np.log10(rms_l(x)):5.1f} dB  momentary max {mmax:6.1f}  integrated {integ:6.1f}  [{note}]")


def pin_mp4_times(path: Path) -> None:
    """afconvert stamps the wall clock into the mvhd/tkhd/mdhd boxes, so two
    encodes of the same audio differ in 6-12 bytes. Zero those creation and
    modification times so a rebuild is bit-identical."""
    data = bytearray(path.read_bytes())
    for tag in (b"mvhd", b"tkhd", b"mdhd"):
        i = data.find(tag)
        assert i >= 4, f"{path.name}: no {tag.decode()} box"
        width = 8 if data[i + 4] == 1 else 4  # version 1 boxes carry 64-bit times
        data[i + 8 : i + 8 + 2 * width] = bytes(2 * width)
    path.write_bytes(bytes(data))


def encode_m4a(wav_path: Path, m4a_path: Path) -> None:
    m4a_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["afconvert", "-f", "m4af", "-d", "aac", "-b", "160000", str(wav_path), str(m4a_path)],
        check=True,
    )
    pin_mp4_times(m4a_path)
    print(f"  {m4a_path.name:20} ({m4a_path.stat().st_size // 1024} KB AAC)")


def write_silent_sprite() -> None:
    """The template howler sprite stays as a silent stand-in (see Sound.svelte)."""
    path = AUDIO / "sounds.json"
    data = json.loads(path.read_text())
    data["_comment"] = (
        "Tan Lines silent stand-in for the template howler sprite. Every cue this game "
        "plays is routed to its own files in static/assets/audio/tan_lines via "
        "components/Sound.svelte (SPRITE_TO_CN); the keys stay so an unmapped name falls "
        "through to silence instead of another game's sample. Regenerated by "
        "design/generate_tan_lines_audio.py."
    )
    data["src"] = ["./assets/audio/sounds.wav"]
    path.write_text(json.dumps(data, indent="\t") + "\n")
    # 0.25 s of digital silence, 44.1 kHz mono
    wavfile.write(AUDIO / "sounds.wav", SR, np.zeros(n_of(0.25), dtype=np.int16))
    print("  static/assets/audio/sounds.{json,wav} (silent stand-in)")


def main(argv: list[str]) -> None:
    if "--calibrate" in argv:
        calibrate()
        return
    only = None
    out = OUT
    if "--only" in argv:
        only = argv[argv.index("--only") + 1].split(",")
        assert "--out" in argv, "--only renders into a scratch folder: pass --out DIR"
    if "--out" in argv:
        out = Path(argv[argv.index("--out") + 1]).resolve()
    names = list(BUILDERS) + list(MUSIC)
    if only:
        unknown = set(only) - set(names)
        assert not unknown, f"unknown sound(s): {sorted(unknown)}"
        names = [n for n in names if n in only]
    with tempfile.TemporaryDirectory() as tmp:
        for name in names:
            y, note = render(name)
            if name in MUSIC:
                wav = Path(tmp) / f"{name}.wav"
                write_wav(wav, y, note)
                encode_m4a(wav, out / f"{name}.m4a")
            else:
                write_wav(out / "sfx" / f"{name}.wav", y, note)
    if not only and out == OUT:
        write_silent_sprite()


if __name__ == "__main__":
    main(sys.argv[1:])
