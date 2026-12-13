#!/usr/bin/env python3
"""Generate Obsidian Sun's own music, effects and wordless voices, reproducibly.

SINCE 2026-11-20 THE SHIPPED SET IS NOT THIS SCRIPT'S DIRECT OUTPUT. The review called the
synthesized set "AI generated", so new-games/delft-tulips/audio/tools/build_recorded.py rebuilds it
with Kenney CC0 recordings in place of the stone/jade/bead/drum/rattle/bell/gravel/whoosh
instruments (palettes A and B), and tools/assemble_final.py takes Stone's audition picks
(audition-1120/final/picks.json, the rest palette B) into static/assets/audio/dragon/. Writing
straight into the game folder from here would put the synthetic set back, so main() refuses
unless OBSIDIAN_AUDIO_ALLOW_SYNTH=1; --check (re-measure the shipped files) is always allowed.

SINCE 2026-11-26 THE GAME IS DELFT TULIPS and ships the Delft set: new-games/delft-tulips/audio/delft-1126/
tools/build_delft.py (palette H, chosen by Stone) keeps this script's cue choreography, ladders, lengths and formats
and swaps every instrument for CC0 recordings (porcelain, clogs, guilders, windmill, canal, gulls, studio clock,
music box / tubular bells / organ, harpsichord in palette G), with the vo_* lines played on instruments (no chant);
delft-1126/tools/assemble_final.py copies the chosen palette here, then --check re-measures. The Aztec theme notes
below describe the generator's original design, not what ships. build_recorded.py (palettes A-F) still reproduces
the Aztec recorded set.

SINCE 2026-12-13 THIS COPY IS FISHNET FATALE (a 1960s Las Vegas showroom on the Delft machine) and ships the
Fishnet set: new-games/fishnet-fatale/audio/tools/build_fishnet.py loads this script the way build_delft.py did
(same choreography, ladders, lengths, formats, loop handling) and plays every instrument on CC0 recordings in a
show-band / casino palette (trumpets, trombone, upright bass, brushes, piano, glockenspiel, flute, chips, cards,
glass, a little crowd), with the music, ambiences and the vo_* calls written new for the theme;
tools/install_final.py copies the build here, then --check (OBSIDIAN_AUDIO_WORK=new-games/fishnet-fatale/audio)
re-measures into new-games/fishnet-fatale/audio/validation.json, which design/check_audio.mjs reads. Delft's set
is backed up in new-games/fishnet-fatale/audio/backup_delft_before_swap/.

Theme: a highland temple top in Mesoamerica (Aztec-style), a sun priest at dawn
in the base game, the feathered-serpent priestess in the sun's inner sanctum at
noon in free spins. Brief: new-games/delft-tulips/音效需求單.md (file list,
lengths, timing and formats from new-games/sea-dragon/音效需求單.md §2-§4).

Palette (every sound is built only from these; nothing is sampled, nothing is
taken from another game or generator):

  ocarina   clay vessel flute: an almost pure tone (weak 2nd/3rd partials), a
            tongued attack with a small overshoot and a breath chiff, the
            breath riding the tone as a narrow noise band, a late vibrato and
            the pitch sagging as the breath falls away. Alto (C5 octave) for
            the motif, tenor an octave down; a double flute plays fourths, and
            a drone pipe sustains under the interludes.
  whistle   clay bird whistle: chirps (quick upward glides), trills (fast
            warble) and coos (two falling notes), far off in the open air.
  conch     atecocolli: a lip-buzzed harmonic series weighted by the shell's
            two broad resonances (~1.15 kHz and ~2.5 kHz), the upper partials
            arriving as it gets louder, a scoop up from a semitone flat, a
            subharmonic growl and a fall at the end.
  slit drum teponaztli: a hollow wooden tongue struck with rubber-tipped
            mallets - fundamental beating against the box resonance, partials
            at 2.74x and 4.95x, a short wood knock; always played as a
            two-tone pair a minor third apart.
  skin drum huehuetl: upright skin drum played by hand - membrane modes (Bessel
            ratios) with a tension pitch drop, bass / open tone / slap / muted
            strokes; the smaller panhuehuetl for fills.
  rattles   ayacachtli seed rattles: seed grains clustered after every shake,
            coloured by the gourd body (450-1000 Hz).
  ankle     dancers' ankle bells: copper crotal bells (partials 1 / 2.27 /
            bells   3.7) jostling with ayoyote nut-shell clacks.
  stone     knocks (inharmonic, heavily damped modes and a click), slab
            landings, grinding of the carved sun wheel (stick-slip grains over
            a moving friction band), gravel and sand pours, a split stone.
  jade      greenstone plaque knocks (plate partials 1 / 2.09 / 3.41 / 4.93)
            and bead strings; the "sun gems" are jade knock + a bright
            rising sun glint, thicker per tier.
  sun       the light of the sun: a fast upward glide of a few detuned
            partials with breath air on top - always paired with jade, stone
            or bells so it reads as a ray striking something.
  air       feather whooshes (a swept band with wing flutter), highland wind
            (gusts and a moving whistle), brazier fire (pops, fizz, roar), a
            low ground rumble for the x100+ quake (no thunder crack).
  voices    wordless formant-synthesised chant (see VOICE_MODE): an adult
            male priest (G2-Eb3, steady, a ring around 3 kHz) and an adult
            female priestess (G3-F4, clear chest voice, never light or
            girlish); calls on "ho", "a", "ya", "e", hums and an inhale.
  rooms     synthetic impulse responses: "summit" (short open air with slap
            echoes off distant temple walls), "court" (stone plaza, 1.3 s) and
            "sanctum" (inner stone chamber, 2.0 s, bright early reflections).

Music: C minor pentatonic (C Eb F G Bb) in the base game, D in free spins; one
four-bar motif (C Eb F G / Bb G F Eb F / G Eb C Bb / C) and its answer.
  bgm_main     64 bpm, 24 bars = 90.0 s: dawn on the temple top - wind, a low
               slit drum (C3/Eb3) with a lot of space, a single seed-rattle
               shake per bar; the alto ocarina takes the motif and the answer,
               an interlude of drone pipe and far bird whistles, the tenor
               ocarina restates it, then it thins back to the drum.
  bgm_free     96 bpm, 24 bars = 60.0 s: the inner sanctum at noon - huehuetl
               groove, a 3+3+2 slit-drum ostinato (D3/F3), ankle bells on
               every step, eighth-note rattles, conch calls at the phrase
               heads; the motif a tone up, then in fourths on the double flute.
  bgm_fg_wait  80 bpm, 4 bars = 12.0 s: slow two-tone slit drum and a heartbeat
               huehuetl under long ocarina tones climbing C-Eb-F-G and a
               circular drone; rattles swell into the top of the loop.
  jng_fg_intro / jng_fg_outro: the motif head over a conch call (accent at
               0.38 s) / the motif's cadence resolving to C.
  sfx_bigwin_loop_1..5: 120 bpm, 4 bars = 8.0 s, the motif in C / D / Eb / F
               / G with a layer added per tier.

Mix rules:
  * one RNG per sound (SEED + crc32(name)): rebuilding one file never changes
    another, and a full rebuild is bit-identical (libvorbis is deterministic)
  * one-shots start within 1 ms and end on silence; loops are rendered
    circularly (tails folded onto the start, reverb as a circular convolution,
    filters warmed on the loop's own end, modulators with whole cycles,
    sustained tones tuned to whole cycles) so the seam is continuous
  * groups that play as one gesture are levelled TOGETHER on a deliberate
    loudness ramp (LADDERS), never per-file peak normalisation: score_1..5,
    fgscore_1..5, blast_1..5, pearl_lit_s/m/l, quake/quake_top,
    bigwin_start_1..5, bigwin_loop_1..5, vo_bigwin_1..5
  * every level is integrated loudness measured on ONE channel (stereo beds
    use Haas widening; averaging L and R would comb-filter them)
  * formats are the interim set's, file for file: one-shots 16-bit 44.1 kHz
    mono WAV; music, loops and long cues Ogg Vorbis 44.1 kHz (128 kbps,
    ambience and voices 96 kbps), stereo where the interim file was stereo

Encoding: this Mac has no ffmpeg. Ogg Vorbis is written through ctypes with
libvorbis 1.3.7 / libogg as already shipped inside the anaconda install's
opencv-python package (cv2/.dylibs); nothing is installed. The preview is AAC
through macOS afconvert.

Output: static/assets/audio/dragon/*.{wav,ogg} (the folder name is the code's
key), new-games/fishnet-fatale/audio/validation.json (decoded measurements of
every shipped file, bound by md5, read by design/check_audio.mjs) and a
listening preview (the Fishnet one: new-games/fishnet-fatale/audio/builds/fishnet-1213/preview_fishnet_1213.m4a
+ .txt, written by build_fishnet.py --preview).

Run:  /Applications/anaconda3/bin/python3 design/generate_obsidian_sun_audio.py
      --only a,b    rebuild just those cues (and re-validate)
      --no-preview  skip the preview;  --check  only re-measure what is on disk
"""

from __future__ import annotations

import os

# single process, numpy's FFT/BLAS on one thread: this Mac is shared
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import ctypes as C
import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import wave
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, lfilter, resample_poly, sosfilt

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("OBSIDIAN_AUDIO_OUT", ROOT / "static/assets/audio/dragon"))
WORK = Path(os.environ.get("OBSIDIAN_AUDIO_WORK", ROOT.parents[2] / "new-games/fishnet-fatale/audio"))
SR = 44100
SEED = 7_1114_26
VOICE_MODE = "chant"  # "chant" = formant-synthesised vowels; "calls" = conch + drum calls of the same length


# ── file list: the interim set's names, lengths and formats, file for file ───
# name: (seconds, channels, loop, ogg kbps or None for 16-bit WAV)

def _spec() -> dict[str, tuple[float, int, bool, int | None]]:
    s: dict[str, tuple[float, int, bool, int | None]] = {
        "bgm_main": (90.0, 2, True, 128), "bgm_free": (60.0, 2, True, 128), "bgm_fg_wait": (12.0, 2, True, 128),
        "amb_sea": (60.0, 2, True, 96), "amb_hall": (60.0, 2, True, 96),
        "jng_fg_intro": (4.22, 1, False, 128), "jng_fg_outro": (4.22, 1, False, 128),
        "sfx_bigwin_count": (2.0, 1, True, 128), "sfx_bigwin_end": (2.25, 1, False, 128),
        "sfx_fg_retrigger": (2.93, 1, False, 128), "sfx_gate_tease": (1.6, 1, True, 128),
        "sfx_ready": (3.88, 1, False, 128), "sfx_transform": (4.66, 1, False, 128),
    }
    for i, d in enumerate((2.0, 2.3, 2.5, 2.7, 3.0), 1):
        s[f"sfx_bigwin_start_{i}"] = (d, 1, False, 128)
        s[f"sfx_bigwin_loop_{i}"] = (8.0, 2, True, 128)
    wav = {
        "sfx_board_out": 0.7, "sfx_button": 0.15, "sfx_buy_confirm": 0.85, "sfx_buy_hover": 0.22,
        "sfx_cast_king": 2.18, "sfx_cast_princess": 2.18, "sfx_entry_reveal": 0.95,
        "sfx_gate_land": 1.25, "sfx_gate_win": 2.44, "sfx_menu_close": 0.4, "sfx_menu_open": 0.3,
        "sfx_pearl_add": 1.55, "sfx_pearl_add_top": 1.96, "sfx_pearl_fly": 0.6,
        "sfx_pearl_lit_s": 0.55, "sfx_pearl_lit_m": 0.55, "sfx_pearl_lit_l": 0.55,
        "sfx_pearl_show": 0.85, "sfx_pearl_show_top": 1.85, "sfx_portal": 2.33,
        "sfx_quake": 1.6, "sfx_quake_top": 2.3, "sfx_reel_stop": 0.125, "sfx_refill": 0.8,
        "sfx_spin_press": 0.48, "sfx_strike": 0.36, "sfx_total_fly": 1.0, "sfx_total_up": 0.4,
        "sfx_win_multiply": 0.89, "sfx_win_multiply_fg": 2.06,
    }
    for i, d in enumerate((1.55, 1.55, 1.74, 1.88, 2.02), 1):
        wav[f"sfx_score_{i}"] = d
        wav[f"sfx_fgscore_{i}"] = 1.69
        wav[f"sfx_blast_{i}"] = 1.53
    for k, d in wav.items():
        s[k] = (d, 1, False, None)
    vo = {"vo_bigwin_1": 1.7, "vo_bigwin_2": 1.9, "vo_bigwin_3": 2.2, "vo_bigwin_4": 2.5, "vo_bigwin_5": 2.8,
          "vo_fg_end_1": 2.0, "vo_fg_end_2": 2.1, "vo_fg_end_big_1": 2.1, "vo_fg_end_big_2": 2.2,
          "vo_fg_in_1": 2.0, "vo_fg_in_2": 2.2, "vo_fg_in_3": 2.1}
    for who in ("king", "princess"):
        for i, d in enumerate((2.0, 2.1, 1.9, 2.3, 2.1), 1):
            vo[f"vo_{who}_cast_{i}"] = d
        vo[f"vo_{who}_cast_top"] = 2.6
    for k, d in vo.items():
        s[k] = (d, 1, False, 96)
    return s


SPEC = _spec()


def ext_of(name: str) -> str:
    return ".ogg" if SPEC[name][3] else ".wav"


# integrated loudness targets, LUFS on one channel - close to the interim set's levels so the
# mix in Sound.svelte (LEVEL, make-up gain, limiter) still holds; UI a little softer
LEVELS = {
    "bgm_main": -21.0, "bgm_free": -20.6, "bgm_fg_wait": -21.0, "amb_sea": -31.5, "amb_hall": -31.5,
    "jng_fg_intro": -14.0, "jng_fg_outro": -14.5, "sfx_bigwin_count": -18.0, "sfx_bigwin_end": -14.0,
    "sfx_fg_retrigger": -14.0, "sfx_gate_tease": -18.0, "sfx_ready": -15.0, "sfx_transform": -15.0,
    "sfx_board_out": -14.5, "sfx_button": -15.5, "sfx_buy_confirm": -15.0, "sfx_buy_hover": -17.0,
    "sfx_cast_king": -14.5, "sfx_cast_princess": -14.0, "sfx_entry_reveal": -13.5,
    "sfx_gate_land": -15.0, "sfx_gate_win": -14.0, "sfx_menu_open": -17.0, "sfx_menu_close": -17.0,
    "sfx_pearl_add": -13.5, "sfx_pearl_add_top": -12.8, "sfx_pearl_fly": -13.5,
    "sfx_pearl_show": -12.8, "sfx_pearl_show_top": -12.0, "sfx_portal": -12.5,
    "sfx_reel_stop": -13.5, "sfx_refill": -14.5, "sfx_spin_press": -15.5, "sfx_strike": -13.0,
    "sfx_total_fly": -13.0, "sfx_total_up": -15.0, "sfx_win_multiply": -12.8, "sfx_win_multiply_fg": -13.2,
}
# (members low to high, first rung LUFS, step per rung)
LADDERS = {
    "score": ([f"sfx_score_{i}" for i in range(1, 6)], -15.2, 0.5),
    "fgscore": ([f"sfx_fgscore_{i}" for i in range(1, 6)], -14.8, 0.5),
    "blast": ([f"sfx_blast_{i}" for i in range(1, 6)], -18.6, 0.5),
    "pearl_lit": (["sfx_pearl_lit_s", "sfx_pearl_lit_m", "sfx_pearl_lit_l"], -12.6, 1.0),
    "quake": (["sfx_quake", "sfx_quake_top"], -15.0, 1.0),
    "bigwin_start": ([f"sfx_bigwin_start_{i}" for i in range(1, 6)], -14.8, 1.0),
    "bigwin_loop": ([f"sfx_bigwin_loop_{i}" for i in range(1, 6)], -15.8, 0.5),
    "vo_bigwin": ([f"vo_bigwin_{i}" for i in range(1, 6)], -16.6, 0.5),
}
VOICE_LUFS = -15.6


# ── basics ───────────────────────────────────────────────────────────────────

def rng_for(name: str) -> np.random.Generator:
    return np.random.default_rng([SEED, zlib.crc32(name.encode())])


def N(seconds: float) -> int:
    return int(round(seconds * SR))


def nsamp(seconds: float) -> int:
    """File lengths: floor, as the interim set (0.125 s -> 5512)."""
    return int(seconds * SR + 1e-6)


def T(n: int, sr: int = SR) -> np.ndarray:
    return np.arange(n) / sr


def hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def db(d: float) -> float:
    return 10 ** (d / 20)


@lru_cache(maxsize=None)
def _sos(kind: str, a: float, b: float = 0.0, order: int = 2, sr: int = SR):
    top = sr / 2 - 60
    if kind == "bp":
        return butter(order, [max(a, 8.0), min(b, top)], btype="bandpass", fs=sr, output="sos")
    return butter(order, min(a, top), btype="lowpass" if kind == "lp" else "highpass", fs=sr, output="sos")


def lp(x, f, order=2, sr=SR):
    return sosfilt(_sos("lp", float(f), 0.0, order, sr), x, axis=0)


def hp(x, f, order=2, sr=SR):
    return sosfilt(_sos("hp", float(f), 0.0, order, sr), x, axis=0)


def bp(x, lo, hi, order=2, sr=SR):
    return sosfilt(_sos("bp", float(lo), float(hi), order, sr), x, axis=0)


def circ(fn, x: np.ndarray, warm: float = 1.0) -> np.ndarray:
    """Run a causal filter over a loop as if it had been repeating: warmed on its own end."""
    if x.ndim == 2:
        return np.column_stack([circ(fn, x[:, c], warm) for c in range(x.shape[1])])
    k = min(len(x), N(warm))
    return fn(np.concatenate([x[-k:], x]))[k:]


def ramp_in(t: np.ndarray, s: float) -> np.ndarray:
    x = np.clip(t / max(s, 1e-6), 0.0, 1.0)
    return 0.5 - 0.5 * np.cos(np.pi * x)


def fade_end(n: int, s: float) -> np.ndarray:
    e = np.ones(n)
    k = min(n, N(s))
    if k > 1:
        e[-k:] = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, k))
    return e


def smooth(n: int, rng, rate: float) -> np.ndarray:
    """A smooth random curve in [-1, 1] with about `rate` turns per second."""
    pos = np.arange(n) / SR * rate
    k = int(pos[-1]) + 3 if n else 3
    pts = rng.uniform(-1, 1, k)
    i = pos.astype(int)
    f = pos - i
    w = 0.5 - 0.5 * np.cos(np.pi * f)
    return pts[i] * (1 - w) + pts[i + 1] * w


def periodic(n: int, rng, cycles) -> np.ndarray:
    """A smooth curve made of whole cycles over n samples (so a loop's modulators meet at the seam)."""
    u = np.arange(n) / n
    y = np.zeros(n)
    for c in cycles:
        y += rng.normal() / c ** 0.7 * np.cos(2 * np.pi * c * u + rng.uniform(0, 2 * np.pi))
    return y / (np.abs(y).max() + 1e-12)


def put(buf: np.ndarray, sig: np.ndarray, at: float, g: float = 1.0) -> None:
    s = int(round(at * SR))
    if s < 0:
        sig = sig[-s:]
        s = 0
    e = min(len(buf), s + len(sig))
    if e > s:
        buf[s:e] += g * sig[: e - s]


def pan2(sig: np.ndarray, pos: float = 0.0) -> np.ndarray:
    a = (np.clip(pos, -1, 1) + 1) * np.pi / 4
    return np.column_stack((sig * np.cos(a), sig * np.sin(a)))


def haas(sig: np.ndarray, ms: float = 8.0, side_db: float = -1.5, lead_left: bool = True) -> np.ndarray:
    d = N(ms / 1000)
    late = np.concatenate([np.zeros(d), sig])[: len(sig)] * db(side_db)
    return np.column_stack((sig, late)) if lead_left else np.column_stack((late, sig))


def unit(x: np.ndarray) -> np.ndarray:
    return x / (np.abs(x).max() + 1e-12)


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x)) + 1e-24))


# ── generic sources ──────────────────────────────────────────────────────────

def click_kernel(rng, lo: float, hi: float, tau: float, length: float | None = None) -> np.ndarray:
    n = max(16, N(length if length else tau * 8))
    t = T(n)
    k = bp(rng.normal(0, 1, n + 128), lo, hi)[128:] * np.exp(-t / tau) * ramp_in(t, 0.00015)
    return unit(k)


def ping(f: float, ratios, amps, taus, length: float, rng=None, attack: float = 0.0002) -> np.ndarray:
    n = N(length)
    t = T(n)
    y = np.zeros(n)
    for r, a, tau in zip(ratios, amps, taus):
        fr = f * r
        if fr < SR * 0.45:
            ph = rng.uniform(0, 2 * np.pi) if rng is not None else 0.0
            y += a * np.exp(-t / tau) * np.sin(2 * np.pi * fr * t + ph)
    return y * ramp_in(t, attack) * fade_end(n, min(0.05, length * 0.3))


def scatter(n: int, times, amps, kernels, rng, circular: bool = False) -> np.ndarray:
    """Place grains (kernel copies) at `times`; circular wraps the tails round a loop."""
    times = np.asarray(times, dtype=float).ravel()
    amps = np.asarray(amps, dtype=float).ravel()
    y = np.zeros(n)
    if not len(times):
        return y
    which = rng.integers(0, len(kernels), len(times))
    idx_all = np.round(times * SR).astype(np.int64)
    for i, k in enumerate(kernels):
        sel = which == i
        if not sel.any():
            continue
        idx = idx_all[sel]
        a = amps[sel]
        if circular:
            idx = idx % n
        else:
            keep = (idx >= 0) & (idx < n)
            idx, a = idx[keep], a[keep]
        imp = np.zeros(n)
        np.add.at(imp, idx, a)
        if circular:
            kk = np.zeros(n)
            m = min(n, len(k))
            kk[:m] = k[:m]
            y += np.fft.irfft(np.fft.rfft(imp) * np.fft.rfft(kk), n)
        else:
            y += fftconvolve(imp, k)[:n]
    return y


_BANDS = np.geomspace(55.0, 14000.0, 25)


def swept_noise(n: int, rng, centre, width: float = 1.0, circular: bool = False, x=None) -> np.ndarray:
    """Noise through a soft band whose centre (Hz, scalar or per-sample) moves: a third-octave bank
    cross-faded by distance to the centre, in octaves."""
    x = rng.normal(0, 1, n) if x is None else x
    lc = np.log2(np.maximum(np.broadcast_to(np.asarray(centre, dtype=float), (n,)), 30.0))
    y = np.zeros(n)
    for fc in _BANDS:
        w = np.exp(-0.5 * ((np.log2(fc) - lc) / (width / 2)) ** 2)
        if w.max() < 2e-3:
            continue
        f = lambda z, fc=fc: bp(z, fc / 2 ** (1 / 6), fc * 2 ** (1 / 6))
        y += (circ(f, x, 0.5) if circular else f(x)) * w
    return y / (np.std(y) + 1e-12)


# ── instruments ──────────────────────────────────────────────────────────────

def ocarina(f: float, dur: float, rng, *, breath: float = 0.10, vib: float = 9.0, scoop: float = -28.0,
            attack: float = 0.03, release: float = 0.16, chiff: float = 0.5, bright: float = 1.0) -> np.ndarray:
    n = N(dur + release + 0.04)
    t = T(n)
    cents = scoop * np.exp(-t / 0.04) + 4.0 * smooth(n, rng, 2.5)
    cents += vib * np.clip((t - 0.28) / 0.5, 0, 1) * np.sin(2 * np.pi * rng.uniform(4.8, 5.4) * t + rng.uniform(0, 6.3))
    after = np.clip((t - dur) / release, 0, 1)
    cents -= 45.0 * after ** 2
    ph = 2 * np.pi * np.cumsum(f * 2 ** (cents / 1200)) / SR + rng.uniform(0, 6.3)
    a = ramp_in(t, attack) * (1 + 0.10 * np.exp(-np.maximum(t - attack, 0) / 0.06))
    a *= 1 + 0.04 * smooth(n, rng, 4.0)
    a *= np.where(t < dur, 1.0, np.exp(-(t - dur) / (release / 3.5)))
    tone = (np.sin(ph) + 0.05 * bright * np.sin(2 * ph + 0.4) + 0.034 * bright * np.sin(3 * ph + 1.3)
            + 0.011 * bright * np.sin(4 * ph + 2.0))
    bn = lp(rng.normal(0, 1, n), 80.0 + 0.04 * f)
    bn /= np.std(bn) + 1e-9
    hiss = hp(rng.normal(0, 1, n), 3200) * 0.012
    y = a * (tone + breath * bn * np.sin(ph + 0.9) + hiss)
    y += bp(rng.normal(0, 1, n), 1.8 * f, min(7.5 * f, 15000)) * np.exp(-t / 0.014) * 0.16 * chiff
    return y


def loop_tone(f: float, n: int, rng, *, breath: float = 0.12, wobble=(2, 3, 5)) -> np.ndarray:
    """A drone pipe sustained right round a loop: tuned to whole cycles, periodic breath swell."""
    cycles = max(1, round(f * n / SR))
    ph = 2 * np.pi * cycles * np.arange(n) / n + rng.uniform(0, 6.3)
    a = 1 + 0.12 * periodic(n, rng, wobble)
    tone = np.sin(ph) + 0.045 * np.sin(2 * ph + 0.5) + 0.03 * np.sin(3 * ph + 1.1)
    bn = circ(lambda z: lp(z, 80 + 0.04 * f), rng.normal(0, 1, n))
    bn /= np.std(bn) + 1e-9
    return a * (tone + breath * bn * np.sin(ph + 0.9))


def bird(rng, kind: str = "chirp", f0: float = 2400.0, count: int = 3) -> np.ndarray:
    """Clay bird whistle."""
    parts = []
    for i in range(count):
        if kind == "chirp":
            d = rng.uniform(0.06, 0.09)
            n = N(d)
            u = np.linspace(0, 1, n)
            f = f0 * (0.84 + 0.36 * u - 0.12 * u ** 3) * (1 + 0.03 * i)
            a = np.sin(np.pi * u) ** 0.7
            gap = rng.uniform(0.05, 0.1)
        elif kind == "trill":
            d = rng.uniform(0.32, 0.42)
            n = N(d)
            u = np.linspace(0, 1, n)
            f = f0 * (1 + 0.055 * np.sin(2 * np.pi * rng.uniform(21, 26) * u * d)) * (1 - 0.06 * u)
            a = np.sin(np.pi * u) ** 0.5
            gap = 0.25
        else:  # coo
            d = rng.uniform(0.16, 0.22)
            n = N(d)
            u = np.linspace(0, 1, n)
            f = f0 * (0.8 if i % 2 else 1.0) * (1 - 0.04 * u)
            a = np.sin(np.pi * u) ** 0.6
            gap = rng.uniform(0.08, 0.12)
        ph = 2 * np.pi * np.cumsum(f) / SR
        tone = np.sin(ph) + 0.12 * np.sin(2 * ph)
        br = hp(rng.normal(0, 1, n), 2500) * 0.05
        parts.append((tone + br) * a)
        parts.append(np.zeros(N(gap)))
    return np.concatenate(parts)


def conch(f: float, dur: float, rng, *, bend: float = -110.0, growl: float = 0.2, bright: float = 1.0,
          attack: float = 0.07, release: float = 0.28, fall: float = -80.0) -> np.ndarray:
    n = N(dur + release + 0.05)
    t = T(n)
    cents = bend * np.exp(-t / 0.06) + 6.0 * smooth(n, rng, 3.0)
    cents += 4.0 * np.sin(2 * np.pi * 5.3 * t) * np.clip((t - 0.3) / 0.4, 0, 1)
    cents += fall * np.clip((t - dur) / release, 0, 1) ** 1.5
    f0 = f * 2 ** (cents / 1200)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    a = np.clip(t / attack, 0, 1) ** 1.6 * (1 + 0.15 * np.exp(-np.maximum(t - attack, 0) / 0.12))
    a *= 1 + 0.05 * smooth(n, rng, 6.0)
    a *= np.where(t < dur, 1.0, np.exp(-(t - dur) / (release / 3.0)))
    al = np.clip(a / (a.max() + 1e-9), 1e-4, 1.0)
    y = np.zeros(n)
    phases = rng.uniform(0, 0.6, 64)
    for k in range(1, 64):
        fk = k * f
        if fk > 6800:
            break
        lf = np.log2(fk / 1150.0)
        w = k ** -0.8 * (0.3 + np.exp(-(lf / 0.85) ** 2) + 0.45 * np.exp(-(np.log2(fk / 2500.0) / 0.45) ** 2))
        w /= 1 + (fk / 4200.0) ** 4
        y += w * al ** (0.11 * (k - 1) / bright) * np.sin(k * ph + phases[k])
    y *= a * (1 + growl * 0.25 * np.sin(ph / 2 + 0.3))
    y += bp(rng.normal(0, 1, n), 900, 3200) * a * 0.03 * np.std(y) / 0.1
    return y


def slit_drum(f: float, rng, *, dur: float = 0.9, hard: float = 0.4, damp: float = 1.0) -> np.ndarray:
    """Teponaztli tongue."""
    n = N(dur)
    t = T(n)
    glide = 1 + 0.012 * np.exp(-t / 0.012)
    y = np.zeros(n)
    for r, a, tau in ((1.0, 1.0, 0.22), (0.994, 0.45, 0.30), (2.74, 0.22, 0.07), (4.95, 0.07, 0.03), (1.52, 0.06, 0.04)):
        fr = f * r * (1 + rng.normal(0, 0.003))
        if fr > 16000:
            continue
        a = a / (1 + (fr / (700 + 3000 * hard)) ** 2)
        y += a * np.exp(-t / (tau * damp)) * np.sin(2 * np.pi * np.cumsum(fr * glide) / SR + rng.uniform(0, 0.3))
    y *= ramp_in(t, 0.0012)
    y += bp(rng.normal(0, 1, n), 500, 2600) * np.exp(-t / 0.006) * (0.15 + 0.35 * hard) * 0.8
    return y * fade_end(n, 0.05)


MEMBRANE = (1.0, 1.594, 2.136, 2.296, 2.653, 2.918, 3.156, 3.501)
STROKES = {
    "bass": ((1.0, 0.25, 0.12, 0.05, 0.05, 0.02, 0.02, 0.01), (0.42, 0.2, 0.15, 0.1, 0.09, 0.07, 0.06, 0.05), 0.5, 0.0),
    "tone": ((0.45, 0.9, 0.55, 0.3, 0.25, 0.15, 0.1, 0.06), (0.3, 0.25, 0.18, 0.12, 0.1, 0.08, 0.07, 0.05), 0.15, 0.12),
    "slap": ((0.2, 0.4, 0.4, 0.3, 0.3, 0.25, 0.2, 0.15), (0.1, 0.09, 0.07, 0.05, 0.04, 0.03, 0.03, 0.02), 0.1, 0.7),
    "mute": ((0.5, 0.8, 0.4, 0.2, 0.15, 0.1, 0.05, 0.03), (0.07, 0.06, 0.05, 0.04, 0.03, 0.03, 0.02, 0.02), 0.25, 0.08),
}


def skin_drum(f: float, rng, *, stroke: str = "bass", dur: float = 0.9) -> np.ndarray:
    """Huehuetl (f ~ 60-90 Hz) or the smaller panhuehuetl (f ~ 150-220 Hz)."""
    amps, taus, thump, slap = STROKES[stroke]
    n = N(dur)
    t = T(n)
    glide = 1 + 0.05 * np.exp(-t / 0.035)
    y = np.zeros(n)
    for r, a, tau in zip(MEMBRANE, amps, taus):
        fr = f * r * (1 + rng.normal(0, 0.004))
        y += a * np.exp(-t / tau) * np.sin(2 * np.pi * np.cumsum(fr * glide) / SR + rng.uniform(0, 0.4))
    y *= ramp_in(t, 0.0015)
    y += thump * unit(lp(rng.normal(0, 1, n), 170)) * np.exp(-t / 0.03)
    y += slap * unit(bp(rng.normal(0, 1, n), 900, 5000)) * np.exp(-t / 0.012)
    y += 0.25 * unit(lp(rng.normal(0, 1, n), 2200)) * np.exp(-t / 0.004)
    return y * fade_end(n, 0.06)


def rattle(n: int, rng, shakes, *, grains: float = 36.0, lo: float = 2400.0, hi: float = 8000.0,
           gourd: float = 0.6, circular: bool = False) -> np.ndarray:
    """Seed rattle: shakes = [(at, strength, spread s)]."""
    ts, am = [], []
    for at, s, spread in shakes:
        k = rng.poisson(grains * s)
        ts.append(at + spread * rng.gamma(2.2, 0.28, k))
        am.append(s * rng.lognormal(0, 0.55, k))
    if not ts:
        return np.zeros(n)
    kern = [click_kernel(rng, lo * (1 + 0.15 * i), hi, 0.0008 + 0.0003 * i) for i in range(4)]
    y = scatter(n, np.concatenate(ts), np.concatenate(am), kern, rng, circular)
    body = (lambda z: bp(z, 420, 1000))
    y = y + gourd * 1.8 * (circ(body, y, 0.2) if circular else body(y))
    return y


@lru_cache(maxsize=None)
def bell_bank(seed: int) -> tuple:
    rng = np.random.default_rng([SEED, seed, 77])
    out = []
    for _ in range(7):
        f = rng.uniform(2900, 5300)
        out.append(ping(f, (1.0, 2.27 + rng.normal(0, 0.03), 3.7 + rng.normal(0, 0.05)), (1.0, 0.45, 0.22),
                        (0.15, 0.07, 0.035), 0.32, rng))
    return tuple(out)


def ankle_bells(n: int, rng, steps, *, copper: float = 1.0, nuts: float = 0.8, circular: bool = False,
                bank: int = 1) -> np.ndarray:
    """Dancers' ankle bells: steps = [(at, strength)]."""
    tc, ac, tn, an = [], [], [], []
    for at, s in steps:
        kc = rng.poisson(8 * s)
        tc.append(at + rng.gamma(1.6, 0.012, kc))
        ac.append(s * rng.lognormal(0, 0.5, kc))
        kn = rng.poisson(12 * s)
        tn.append(at + rng.gamma(1.4, 0.010, kn))
        an.append(s * rng.lognormal(0, 0.6, kn))
    if not tc:
        return np.zeros(n)
    yc = scatter(n, np.concatenate(tc), np.concatenate(ac), bell_bank(bank), rng, circular)
    nut_k = []
    for i in range(3):
        k = click_kernel(rng, 1300, 3800, 0.0016, 0.02)
        k[: N(0.02)] += 0.3 * ping(rng.uniform(1600, 2200), (1.0,), (1.0,), (0.006,), 0.02)[: len(k)]
        nut_k.append(k)
    yn = scatter(n, np.concatenate(tn), np.concatenate(an), nut_k, rng, circular)
    return copper * 0.5 * yc + nuts * yn


def stone_knock(rng, *, f: float = 1500.0, size: float = 1.0, dur: float = 0.25, bright: float = 1.0) -> np.ndarray:
    n = N(dur)
    t = T(n)
    ratios = np.array([1.0, 1.57, 2.23, 2.98, 3.81, 4.9, 6.2]) * (1 + rng.normal(0, 0.03, 7))
    amps = np.array([1.0, 0.8, 0.6, 0.45, 0.35, 0.25, 0.18])
    taus = np.array([0.018, 0.014, 0.011, 0.009, 0.007, 0.005, 0.004]) * size
    y = np.zeros(n)
    for r, a, tau in zip(ratios, amps, taus):
        fr = f / size * r
        if fr < 18000:
            y += a * np.exp(-t / tau) * np.sin(2 * np.pi * fr * t + rng.uniform(0, 6.3))
    y *= ramp_in(t, 0.0002)
    hit = bp(rng.normal(0, 1, n), 0.7 * f / size, min(7.0 * f / size, 16000))
    y += 0.9 * hit / (np.abs(hit).max() + 1e-12) * np.exp(-t / (0.008 * size)) * ramp_in(t, 0.0002)
    y += 0.5 * bright * unit(hp(rng.normal(0, 1, n), 2500)) * np.exp(-t / 0.0007)
    if size > 1:
        fl = 160.0 / size
        y += 0.6 * (size - 1) * np.sin(2 * np.pi * fl * t * (1 + 0.2 * np.exp(-t / 0.01))) * np.exp(-t / (0.03 * size))
    return y * fade_end(n, 0.02)


def gravel(n: int, rng, density: np.ndarray, total: int, *, bright: float = 1.0, size: float = 1.0,
           hiss: float = 0.15, circular: bool = False) -> np.ndarray:
    d = np.maximum(np.asarray(density, dtype=float), 0) + 1e-12
    c = np.cumsum(d)
    c /= c[-1]
    idx = np.searchsorted(c, rng.uniform(0, 1, total))
    ts = idx / SR
    kind = rng.uniform(size=total)
    amp = np.minimum(rng.pareto(2.2, total) + 1, 4) / 4  # capped: no single stone jumps out as a glitch
    out = np.zeros(n)
    banks = (
        (kind < 0.7, [click_kernel(rng, 3500 * bright, 11000, 0.0006) for _ in range(3)], 0.45),
        ((kind >= 0.7) & (kind < 0.95), [click_kernel(rng, 1200, 4200, 0.0016) for _ in range(3)], 0.75),
        (kind >= 0.95, [click_kernel(rng, 350 / size, 1500, 0.004, 0.03) + 0.4 * stone_knock(rng, f=900 * rng.uniform(0.8, 1.3), size=0.7, dur=0.03)[: N(0.03)] for _ in range(2)], 0.6),
    )
    for sel, kern, g in banks:
        if sel.any():
            out += g * scatter(n, ts[sel], amp[sel], kern, rng, circular)
    sand = (lambda z: bp(z, 1800, 8000))
    noise = rng.normal(0, 1, n)
    out += hiss * (circ(sand, noise, 0.2) if circular else sand(noise)) * d / d.max()
    return out


def jade(f: float, rng, *, dur: float = 0.7, hard: float = 1.0, ring: float = 1.0) -> np.ndarray:
    """Greenstone plaque knock."""
    n = N(dur)
    t = T(n)
    y = np.zeros(n)
    for r, a, tau in ((1.0, 1.0, 0.30), (2.09, 0.55, 0.16), (3.41, 0.32, 0.09), (4.93, 0.18, 0.05), (6.71, 0.1, 0.03)):
        fr = f * r * (1 + rng.normal(0, 0.004))
        if fr > 18000:
            continue
        a = a / (1 + (fr / (3000 + 6000 * hard)) ** 2)
        y += a * np.exp(-t / (tau * ring)) * np.sin(2 * np.pi * fr * t + rng.uniform(0, 6.3))
    y *= ramp_in(t, 0.0003)
    y += 0.3 * hard * unit(hp(rng.normal(0, 1, n), 5000)) * np.exp(-t / 0.0004)
    return y * fade_end(n, 0.03)


def bead_kernels(rng, k: int = 6, lo: float = 2800.0, hi: float = 6200.0) -> list:
    out = []
    for _ in range(k):
        b = ping(rng.uniform(lo, hi), (1.0, 2.43 + rng.normal(0, 0.05)), (1.0, 0.35), (0.022, 0.009), 0.08, rng)
        b[: N(0.002)] += 0.4 * click_kernel(rng, 4000, 12000, 0.0003, 0.002)[: N(0.002)]
        out.append(b)
    return out


def beads(n: int, rng, times, amps=None, *, lo: float = 2800.0, hi: float = 6200.0, circular: bool = False) -> np.ndarray:
    times = np.asarray(times, dtype=float)
    amps = rng.lognormal(0, 0.35, len(times)) if amps is None else np.asarray(amps, dtype=float)
    return scatter(n, times, amps, bead_kernels(rng, 6, lo, hi), rng, circular)


def bead_run(rng, start: float, count: int, span: float, curve: float = 1.6) -> np.ndarray:
    """Times for a string of beads tumbling: denser at the start."""
    u = np.sort(rng.uniform(0, 1, count)) ** curve
    return start + span * u


def sun_glint(dur: float, rng, *, f0: float = 700.0, f1: float = 2600.0, rise: float = 0.05,
              stack=(1.0, 1.5, 2.0, 3.0), tail: float = 0.3, attack: float = 0.003, air: float = 0.25) -> np.ndarray:
    """The ray of the sun: a fast upward glide of detuned partials with air on top."""
    n = N(dur)
    t = T(n)
    curve = 1 - np.exp(-t / rise)
    fi = f0 * (f1 / f0) ** curve
    y = np.zeros(n)
    for i, s in enumerate(stack):
        w = (1.0, 0.6, 0.45, 0.25, 0.18)[i % 5]
        for det in (0.997, 1.003):
            if f1 * s * det < SR * 0.45:
                y += w * np.sin(2 * np.pi * np.cumsum(fi * s * det) / SR + rng.uniform(0, 6.3))
    env = ramp_in(t, attack) * np.exp(-t / tail)
    y = y * env
    a = swept_noise(n, rng, f1 * 2.2 * (0.4 + 0.6 * curve), 1.4) * env * air * 2.0
    return (y + a) * fade_end(n, max(0.03, 0.35 * dur))


def whoosh(dur: float, rng, *, f0: float = 500.0, f1: float = 2400.0, peak: float = 0.45, width: float = 1.1,
           flutter: float = 14.0, depth: float = 0.45, floor: float = 0.0) -> np.ndarray:
    """Feather wind: a swept band, swelling to `peak` (0-1 of dur), with wing flutter."""
    n = N(dur)
    t = T(n)
    u = t / dur
    centre = f0 * (f1 / f0) ** u
    env = np.where(u < peak, (u / peak) ** 1.5, ((1 - u) / (1 - peak)) ** 2)
    env = floor + (1 - floor) * env
    band = swept_noise(n, rng, centre, width)
    rate = flutter * (1 + 0.2 * smooth(n, rng, 3.0))
    fl = 1 - depth + depth * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(rate) / SR)) ** 2
    return band * env * fl * ramp_in(t, 0.004) * fade_end(n, 0.02)


def scrape(dur: float, rng, *, f0: float = 180.0, f1: float = 420.0, rate0: float = 25.0, rate1: float = 55.0,
           grit: float = 0.6, env=None) -> np.ndarray:
    """Stone grinding on stone: stick-slip grains over a moving friction band."""
    n = N(dur)
    t = T(n)
    u = t / dur
    centre = f0 * (f1 / f0) ** u
    band = swept_noise(n, rng, centre * 3.0, 1.3) * (1 + 0.35 * smooth(n, rng, 9.0))
    rate = rate0 * (rate1 / rate0) ** u
    ph = np.cumsum(rate) / SR
    ticks = np.nonzero(np.diff(np.floor(ph)) > 0)[0] / SR
    ticks = ticks + rng.normal(0, 0.15, len(ticks)) / np.maximum(np.interp(ticks, t, rate), 1)
    kern = [click_kernel(rng, 300, 2600, 0.003, 0.025) for _ in range(3)]
    gr = scatter(n, ticks, rng.lognormal(0, 0.5, len(ticks)), kern, rng)
    y = 0.6 * band / 3.0 + grit * gr
    if env is not None:
        y *= env
    return y * ramp_in(t, 0.01) * fade_end(n, 0.05)


def crackle(n: int, rng, *, rate: float = 5.0, roar: float = 0.25, circular: bool = False) -> np.ndarray:
    """Brazier fire: pops, fizz and roar."""
    k = rng.poisson(rate * n / SR)
    ts = rng.uniform(0, n / SR, k)
    am = np.minimum(rng.pareto(1.8, k) + 1, 12) / 12
    pops = [click_kernel(rng, 600, 12000, rng.uniform(0.0002, 0.0006), 0.004) for _ in range(4)]
    snaps = [click_kernel(rng, 1500, 4200, 0.002, 0.015) for _ in range(2)]
    y = scatter(n, ts, am, pops + snaps, rng, circular)
    kf = rng.poisson(rate * 2.5 * n / SR)
    fz = [click_kernel(rng, 2500, 7000, rng.uniform(0.01, 0.03), 0.09) for _ in range(3)]
    y += 0.12 * scatter(n, rng.uniform(0, n / SR, kf), rng.uniform(0.2, 1, kf), fz, rng, circular)
    flick = periodic(n, rng, range(3, 40, 3)) if circular else smooth(n, rng, 2.0)
    body = (lambda z: lp(z, 380))
    nz = rng.normal(0, 1, n)
    r = circ(body, nz, 0.5) if circular else body(nz)
    y += roar * r / (np.std(r) + 1e-12) * (0.65 + 0.35 * flick) * 0.1
    return y


def wind(n: int, rng, *, whistle: float = 0.5, circular: bool = True, gusts=(1, 2, 3, 5, 8)) -> np.ndarray:
    """Highland wind: gusts over a low band, a moving whistle in the strong gusts, high air."""
    g = periodic(n, rng, gusts) if circular else smooth(n, rng, 0.12)
    g = 0.55 + 0.45 * g
    base_f = (lambda z: bp(z, 120, 1000))
    x = rng.normal(0, 1, n)
    base = circ(base_f, x, 0.5) if circular else base_f(x)
    base /= np.std(base) + 1e-12
    wc = 820.0 * 2 ** (0.35 * (periodic(n, rng, (2, 3, 7)) if circular else smooth(n, rng, 0.2)))
    wh = swept_noise(n, rng, wc, 0.22, circular)
    air_f = (lambda z: hp(z, 3200))
    x2 = rng.normal(0, 1, n)
    air = circ(air_f, x2, 0.5) if circular else air_f(x2)
    air /= np.std(air) + 1e-12
    return base * g + whistle * wh * np.clip(g - 0.6, 0, None) * 2.5 + 0.12 * air * g


def rumble(dur: float, rng, *, f: float = 38.0, attack: float = 0.04, tau: float = 0.5, debris: float = 1.0,
           n: int | None = None) -> np.ndarray:
    """Ground rumble: sub tone + low noise + stones shaken loose. No crack, no rolling highs."""
    n = n or N(dur)
    t = T(n)
    env = ramp_in(t, attack) * np.exp(-t / tau)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.08 * smooth(n, rng, 3.0))) / SR
    sub = np.sin(ph) + 0.3 * np.sin(2 * ph + 0.4) + 0.12 * np.sin(3 * ph + 1.0)
    lo = lp(lp(rng.normal(0, 1, n), 110), 110)
    lo /= np.std(lo) + 1e-12
    mid = bp(rng.normal(0, 1, n), 150, 500)
    mid /= np.std(mid) + 1e-12
    y = (0.8 * sub + 0.6 * lo * (1 + 0.2 * smooth(n, rng, 4.0))) * env + 0.18 * mid * env ** 1.5
    thump = np.sin(2 * np.pi * 58 * t * (1 + 0.3 * np.exp(-t / 0.02))) * np.exp(-t / 0.09) * ramp_in(t, 0.002)
    y += 0.9 * thump
    if debris:
        dens = np.exp(-np.maximum(t - 0.05, 0) / (tau * 0.8)) * ramp_in(t, 0.05)
        y += debris * 0.35 * gravel(n, rng, dens, int(140 * dur), bright=0.7, hiss=0.05)
    return y * fade_end(n, 0.05)


def inhale(dur: float, rng) -> np.ndarray:
    """A sharp breath in through the mouth (no voice)."""
    n = N(dur)
    t = T(n)
    u = t / dur
    env = np.sin(np.pi * np.clip(u, 0, 1) ** 0.8) ** 1.3
    y = swept_noise(n, rng, 1100 * 2 ** (0.9 * u), 1.6) + 0.5 * swept_noise(n, rng, 2600 * 2 ** (0.5 * u), 0.7)
    return y * env * ramp_in(t, 0.004)


# ── rooms ────────────────────────────────────────────────────────────────────

ROOMS = {
    # rt60, early reflections (delay s, gain), pre-delay
    "summit": (0.65, ((0.071, 0.35), (0.123, 0.25), (0.188, 0.18), (0.262, 0.12)), 0.010),
    "court": (1.3, ((0.017, 0.40), (0.029, 0.32), (0.041, 0.25), (0.057, 0.20)), 0.012),
    "sanctum": (2.0, ((0.009, 0.45), (0.015, 0.40), (0.023, 0.32), (0.034, 0.28), (0.047, 0.20)), 0.006),
}


@lru_cache(maxsize=None)
def room_ir(kind: str) -> np.ndarray:
    rt, taps, pre = ROOMS[kind]
    rng = rng_for("room:" + kind)
    n = N(rt * 1.25)
    t = T(n)
    raw = rng.normal(0, 1, (n, 2))
    ir = (lp(raw, 500) * (10 ** (-3 * t / (rt * 1.15)))[:, None]
          + 0.9 * bp(raw, 500, 3000) * (10 ** (-3 * t / rt))[:, None]
          + 0.6 * hp(raw, 3000) * (10 ** (-3 * t / (rt * 0.4)))[:, None])
    ir *= ramp_in(t, 0.012)[:, None]
    ir = np.concatenate([np.zeros((N(pre), 2)), ir])
    e = np.sqrt(np.mean(ir ** 2)) * 60
    for i, (d, g) in enumerate(taps):
        k = N(pre + d)
        if k + N(0.003) < len(ir):
            ir[k, 0] += g * e
            ir[k + N(0.0011 * (1 + i % 3)), 1] += g * e
    ir = lp(ir, 7000)
    return ir / np.sqrt((ir ** 2).sum(axis=0).mean())


def finish(x: np.ndarray, n_out: int, *, room: str = "court", wet: float = 0.2, lo_cut: float = 30.0,
           hi_cut: float = 13000.0, taper: float = 0.06) -> np.ndarray:
    """One-shot (mono): room, band limits, a fast fade-in and a short taper to an exact length."""
    pad = max(0, n_out - len(x)) + N(0.3)
    x = np.concatenate([x, np.zeros(pad)])
    if wet > 0:
        ir = room_ir(room)[:, 0]
        x = x + wet * 0.3 * fftconvolve(x, ir)[: len(x)]
    y = lp(hp(x, lo_cut), hi_cut, 4)[:n_out]
    y *= ramp_in(T(n_out), 0.0005) * fade_end(n_out, taper)
    y[0] = 0.0
    y[-1] = 0.0
    return y


def fold(x: np.ndarray, n: int) -> np.ndarray:
    y = x[:n].copy()
    rest = x[n:]
    while len(rest):
        k = min(len(rest), n)
        y[:k] += rest[:k]
        rest = rest[k:]
    return y


def finish_loop(x: np.ndarray, n: int, *, room: str = "court", wet: float = 0.2, send: np.ndarray | None = None,
                lo_cut: float = 30.0, hi_cut: float = 13000.0) -> np.ndarray:
    """Loop (mono or stereo): tails folded onto the start, circular reverb, circular filters."""
    y = fold(x, n)
    src = fold(send, n) if send is not None else (y.mean(axis=1) if y.ndim == 2 else y)
    if wet > 0:
        ir = room_ir(room)
        spec = np.fft.rfft(src)
        chans = range(y.shape[1]) if y.ndim == 2 else [0]
        for c in chans:
            h = np.zeros(n)
            m = min(len(ir), n)
            h[:m] = ir[:m, c]
            w = np.fft.irfft(spec * np.fft.rfft(h), n)
            if y.ndim == 2:
                y[:, c] += wet * 0.3 * w
            else:
                y += wet * 0.3 * w
        del spec
    return circ(lambda z: lp(hp(z, lo_cut), hi_cut, 4), y, 1.0)


# ── loudness ─────────────────────────────────────────────────────────────────

def _k_weighting():
    """BS.1770 pre-filter (high shelf +4 dB at 1.5 kHz) and RLB high-pass (38 Hz), at 44.1 kHz."""
    a_ = 10 ** (4.0 / 40)
    w0 = 2 * np.pi * 1500 / SR
    al, c = np.sin(w0) / (2 / np.sqrt(2)), np.cos(w0)
    sq = 2 * np.sqrt(a_) * al
    b1 = [a_ * ((a_ + 1) + (a_ - 1) * c + sq), -2 * a_ * ((a_ - 1) + (a_ + 1) * c), a_ * ((a_ + 1) + (a_ - 1) * c - sq)]
    a1 = [(a_ + 1) - (a_ - 1) * c + sq, 2 * ((a_ - 1) - (a_ + 1) * c), (a_ + 1) - (a_ - 1) * c - sq]
    w0 = 2 * np.pi * 38 / SR
    al, c = np.sin(w0) / (2 * 0.5), np.cos(w0)
    b2, a2 = [(1 + c) / 2, -(1 + c), (1 + c) / 2], [1 + al, -2 * c, 1 - al]
    return (np.array(b1) / a1[0], np.array(a1) / a1[0]), (np.array(b2) / a2[0], np.array(a2) / a2[0])


_KW = _k_weighting()


def ch0(x: np.ndarray) -> np.ndarray:
    return x[:, 0] if x.ndim == 2 else x


def loudness(x: np.ndarray) -> tuple[float, float]:
    """(integrated, momentary max) LUFS of ONE channel: 400 ms blocks, 75 % overlap, both gates."""
    y = lfilter(*_KW[1], lfilter(*_KW[0], ch0(x)))
    blk, hop = N(0.4), N(0.1)
    if len(y) <= blk:
        v = -0.691 + 10 * np.log10(max(np.mean(y ** 2), 1e-20))
        return float(v), float(v)
    c = np.concatenate([[0.0], np.cumsum(y ** 2)])
    starts = np.arange(0, len(y) - blk + 1, hop)
    z = (c[starts + blk] - c[starts]) / blk
    lj = -0.691 + 10 * np.log10(np.maximum(z, 1e-20))
    g1 = z[lj > -70]
    if not len(g1):
        return -99.0, float(lj.max())
    rel = -0.691 + 10 * np.log10(g1.mean()) - 10
    return float(-0.691 + 10 * np.log10(z[(lj > -70) & (lj > rel)].mean())), float(lj.max())


def limit(x: np.ndarray, ceiling_db: float, circular: bool = False, window: float = 0.008) -> np.ndarray:
    """Peak limiter: the needed gain's moving minimum, then its moving average over the same window -
    every sample stays under the ceiling and the gain moves no faster than the window (8 ms for
    music and loops; 2 ms for one-shots, whose peaks are clicks a few ms long). A loop's gain curve
    wraps round the seam."""
    ceil = db(ceiling_db)
    mag = np.abs(x).max(axis=1) if x.ndim == 2 else np.abs(x)
    need = np.minimum(1.0, ceil / np.maximum(mag, 1e-12))
    if need.min() >= 1.0:
        return x
    w = N(window) | 1
    mode = "wrap" if circular else "nearest"
    g = uniform_filter1d(minimum_filter1d(need, w, mode=mode), w, mode=mode)
    return x * (g[:, None] if x.ndim == 2 else g)


def fit(x: np.ndarray, target: float, ceiling_db: float = -1.0, circular: bool = False,
        window: float = 0.008) -> np.ndarray:
    for _ in range(4):
        cur = loudness(x)[0]
        if abs(cur - target) < 0.03:
            break
        x = limit(x * db(target - cur), ceiling_db, circular, window)
    return limit(x, ceiling_db, circular, window)


def crest_db(x: np.ndarray) -> float:
    return float(20 * np.log10(np.abs(x).max() + 1e-12) - loudness(x)[0])


# ── voices: formant synthesis ────────────────────────────────────────────────

VSR = SR * 2  # synthesised at 88.2 kHz, then halved, to keep the glottal pulse from aliasing
VOWELS = {
    # adult male (Peterson-Barney means, F4/F5 pulled down into a ~3 kHz singer's ring)
    "priest": {
        "a": ((730, 1090, 2440, 2950, 3500), (80, 90, 120, 160, 220)),
        "o": ((570, 840, 2410, 2950, 3500), (70, 80, 110, 160, 220)),
        "u": ((330, 800, 2240, 2950, 3500), (60, 80, 110, 160, 220)),
        "e": ((530, 1840, 2480, 2950, 3500), (70, 100, 120, 160, 220)),
        "i": ((290, 2250, 2900, 3350, 3900), (50, 100, 140, 180, 220)),
        "m": ((270, 1050, 2300, 2950, 3500), (70, 320, 420, 420, 420)),
    },
    # adult female
    "priestess": {
        "a": ((850, 1220, 2810, 3700, 4500), (90, 100, 140, 200, 250)),
        "o": ((600, 920, 2700, 3700, 4500), (80, 90, 130, 200, 250)),
        "u": ((380, 900, 2650, 3700, 4500), (70, 90, 130, 200, 250)),
        "e": ((600, 2200, 2950, 3800, 4500), (80, 110, 140, 200, 250)),
        "i": ((330, 2650, 3250, 3950, 4600), (60, 110, 160, 200, 250)),
        "m": ((300, 1300, 2700, 3700, 4500), (70, 320, 420, 420, 420)),
    },
}
SINGERS = {
    # open quotient, base brightness, breathiness, vibrato cents, vibrato Hz, jitter, shimmer, formant scale
    "priest": dict(oq=0.62, bright=0.55, breath=0.05, vib=16.0, vrate=5.0, jit=0.004, shim=0.03, fs=1.0,
                   high=0.8, upper=((4600.0, 450.0, 0.25), (6400.0, 800.0, 0.22))),
    "priestess": dict(oq=0.55, bright=0.62, breath=0.07, vib=20.0, vrate=5.4, jit=0.003, shim=0.025, fs=1.0,
                      high=0.65, upper=((5300.0, 500.0, 0.22), (7200.0, 900.0, 0.22))),
}


def _resonate(x: np.ndarray, F: np.ndarray, B: np.ndarray, block: int) -> np.ndarray:
    """2-pole resonator with unity DC gain whose F/B change per block; the state is the last two outputs."""
    y = np.empty_like(x)
    y1 = y2 = 0.0
    for bi in range(len(F)):
        s = bi * block
        e = min(len(x), s + block)
        if s >= e:
            break
        r = np.exp(-np.pi * B[bi] / VSR)
        b1 = 2 * r * np.cos(2 * np.pi * F[bi] / VSR)
        b2 = -r * r
        g = 1 - b1 - b2
        a = [1.0, -b1, -b2]
        zi = [b1 * y1 + b2 * y2, b2 * y1]
        out, _ = lfilter([g], a, x[s:e], zi=zi)
        y[s:e] = out
        if e - s >= 2:
            y1, y2 = out[-1], out[-2]
        else:
            y1, y2 = out[-1], y1
    return y


def sing(who: str, dur: float, syls: list[dict], rng) -> np.ndarray:
    """One singer. Each syllable: t (start), d (voiced length), v (vowel path, e.g. "oa"), p (f0 start, end Hz),
    a (level 0-1), h (aspirated onset seconds), att, rel, scoop (cents), accent (0-1)."""
    P = SINGERS[who]
    vt = VOWELS[who]
    n = int(dur * VSR)
    t = np.arange(n) / VSR
    f0 = np.full(n, syls[0]["p"][0])
    av = np.zeros(n)
    ah = np.zeros(n)
    vib_on = np.zeros(n)
    nb = 32
    nblk = (n + nb - 1) // nb
    tb = (np.arange(nblk) * nb + nb / 2) / VSR
    Fm = np.zeros((5, nblk))
    Bm = np.zeros((5, nblk))
    seg_owner = np.full(nblk, -1)
    for si, s in enumerate(syls):
        t0, d = s["t"], s["d"]
        h = s.get("h", 0.0)
        att = s.get("att", 0.05)
        rel = s.get("rel", 0.18)
        a0 = s.get("a", 1.0)
        tv = t0 + h
        m = (t >= t0) & (t < tv + d + rel * 4)
        tt = t[m]
        p0, p1 = s["p"]
        u = np.clip((tt - tv) / max(d, 1e-3), 0, 1)
        shape = 0.5 - 0.5 * np.cos(np.pi * u)
        fl = p0 * (p1 / p0) ** shape
        fl *= 2 ** ((s.get("scoop", -70.0) * np.exp(-np.maximum(tt - tv, 0) / 0.07)) / 1200)
        fl *= 2 ** ((-90.0 * np.clip((tt - tv - d) / rel, 0, 1) ** 1.5) / 1200)
        f0[m] = fl
        env = ramp_in(tt - tv, att)
        acc = s.get("accent", 0.0)
        env *= 1 + acc * 0.5 * np.exp(-np.maximum(tt - tv - att, 0) / 0.12)
        env *= np.where(tt < tv + d, 1.0, np.exp(-(tt - tv - d) / (rel / 2.5)))
        env *= 1 + s.get("swell", 0.0) * u
        av[m] = np.maximum(av[m], a0 * env * (tt >= tv))
        if h > 0:
            hm = (tt >= t0) & (tt < tv + 0.05)
            hh = ramp_in(tt[hm] - t0, h * 0.5) * np.clip((tv + 0.05 - tt[hm]) / 0.06, 0, 1)
            ah_m = ah[m]
            ah_m[hm] = np.maximum(ah_m[hm], 0.3 * a0 * hh)
            ah[m] = ah_m
        vib_on[m] = np.clip((tt - tv - 0.22) / 0.35, 0, 1)
        # formant path over the syllable
        path = s["v"]
        mb = (tb >= t0) & (tb < tv + d + rel * 4)
        if si + 1 < len(syls):
            mb &= tb < syls[si + 1]["t"]
        ub = np.clip((tb[mb] - tv) / max(d, 1e-3), 0, 1) * (len(path) - 1) if len(path) > 1 else np.zeros(mb.sum())
        for k in range(5):
            lf = np.array([np.log(vt[ch][0][k]) for ch in path])
            lb = np.array([vt[ch][1][k] for ch in path])
            if len(path) > 1:
                i0 = np.minimum(ub.astype(int), len(path) - 2)
                fr = ub - i0
                fr = 0.5 - 0.5 * np.cos(np.pi * np.clip((fr - 0.3) / 0.4, 0, 1))
                Fm[k, mb] = np.exp(lf[i0] * (1 - fr) + lf[i0 + 1] * fr) * P["fs"]
                Bm[k, mb] = lb[i0] * (1 - fr) + lb[i0 + 1] * fr
            else:
                Fm[k, mb] = np.exp(lf[0]) * P["fs"]
                Bm[k, mb] = lb[0]
        seg_owner[mb] = si
    # blocks before the first / between syllables hold the nearest formants
    for k in range(5):
        row = Fm[k]
        brow = Bm[k]
        last = None
        for i in range(nblk):
            if seg_owner[i] >= 0:
                last = i
            elif last is not None:
                row[i], brow[i] = row[last], brow[last]
        first = int(np.argmax(seg_owner >= 0))
        row[:first] = row[first]
        brow[:first] = brow[first]
    # smooth the per-block tracks (30 ms) so transitions glide
    k = max(1, int(0.03 * VSR / nb)) | 1
    Fm = uniform_filter1d(Fm, k, axis=1, mode="nearest")
    Bm = uniform_filter1d(Bm, k, axis=1, mode="nearest")
    av = uniform_filter1d(av, int(0.004 * VSR) | 1, mode="nearest")
    # pitch: drift, late vibrato, jitter
    sm = lambda rate: np.interp(t, np.arange(int(dur * rate) + 3) / rate, rng.uniform(-1, 1, int(dur * rate) + 3))
    cents = 8.0 * uniform_filter1d(sm(1.5), int(0.3 * VSR) | 1, mode="nearest")
    cents += P["vib"] * vib_on * np.sin(2 * np.pi * P["vrate"] * t + rng.uniform(0, 6.3))
    f = f0 * 2 ** (cents / 1200) * (1 + P["jit"] * uniform_filter1d(sm(70.0), int(VSR / 400) | 1, mode="nearest"))
    ph = np.cumsum(f) / VSR
    frac = ph % 1.0
    oq = P["oq"] - 0.08 * av
    tp = oq * 0.72
    tn = oq * 0.28
    flow = np.where(frac < tp, 0.5 - 0.5 * np.cos(np.pi * frac / tp),
                    np.where(frac < tp + tn, np.cos(0.5 * np.pi * (frac - tp) / tn), 0.0))
    src = np.diff(flow, prepend=0.0) * VSR / np.maximum(f, 40.0) / 20.0
    cyc = ph.astype(np.int64)
    shim = 1 + P["shim"] * rng.normal(0, 1, cyc.max() + 2)
    src *= shim[cyc]
    bright = np.clip(P["bright"] + 0.35 * av, 0, 1)
    a_ = np.exp(-2 * np.pi * 900 / VSR)
    dark = lfilter([1 - a_], [1, -a_], src) * 3.0
    src = src * bright + dark * (1 - bright)
    noise = hp(rng.normal(0, 1, n), 500, sr=VSR)
    asp = noise * (ah + P["breath"] * av * (0.3 + 0.7 * flow))
    exc = src * av + asp * 0.35
    # F1-F3 in cascade (their relative levels come out right); the cascade of only a few poles falls
    # far too steeply above F3, so F4/F5 and two fixed upper resonances run in parallel on the
    # high-passed source + breath (Klatt's "higher-pole correction" done as a parallel branch)
    y = exc
    for kk in range(3):
        y = _resonate(y, Fm[kk], Bm[kk], nb)
    hi_src = hp(src * av, 1800, sr=VSR) + asp * 1.0
    hb = np.zeros(n)
    for kk, w in ((3, 0.5), (4, 0.35)):
        hb += w * _resonate(hi_src, Fm[kk], Bm[kk], nb)
    for F, B, w in P["upper"]:
        hb += w * _resonate(hi_src, np.full(nblk, F), np.full(nblk, B), nb)
    y = y + P["high"] * hb
    y = y - np.mean(y)
    y = resample_poly(y, 1, 2)
    return hp(y, 70 if who == "priest" else 140)


def chorus(dur: float, syls: list[dict], rng, voices) -> np.ndarray:
    """Several singers on one line: voices = [(who, transpose semitones, gain, delay s)]."""
    out = np.zeros(N(dur))
    for i, (who, tr, g, dl) in enumerate(voices):
        r = np.random.default_rng([SEED, int(rng.integers(0, 2**31)), i])
        ss = []
        for s in syls:
            s2 = dict(s)
            k = 2 ** ((tr + r.normal(0, 0.06)) / 12)
            s2["p"] = (s["p"][0] * k, s["p"][1] * k)
            s2["t"] = s["t"] + dl + r.normal(0, 0.012)
            ss.append(s2)
        v = sing(who, dur, ss, r)
        put(out, v, 0.0, g)
    return out


# ── music ────────────────────────────────────────────────────────────────────

# the motif and its answer, four bars each: (beat, midi, beats) in C minor pentatonic
MOTIF = [
    [(0, 72, 1.0), (1, 75, 0.5), (1.5, 77, 0.5), (2, 79, 2.0)],
    [(0, 82, 1.0), (1, 79, 0.5), (1.5, 77, 0.5), (2, 75, 1.5), (3.5, 77, 0.5)],
    [(0, 79, 1.5), (1.5, 75, 0.5), (2, 72, 1.0), (3, 70, 1.0)],
    [(0, 72, 3.0)],
]
ANSWER = [
    [(0, 79, 1.0), (1, 82, 0.5), (1.5, 84, 0.5), (2, 82, 1.0), (3, 79, 1.0)],
    [(0, 77, 1.5), (1.5, 79, 0.5), (2, 75, 2.0)],
    [(0, 77, 1.0), (1, 75, 0.5), (1.5, 72, 0.5), (2, 70, 1.0), (3, 67, 1.0)],
    [(0, 72, 3.0)],
]


class Track:
    """A loop buffer plus a mono reverb send; notes are cached per (instrument, args, take)."""

    def __init__(self, name: str, bpm: float, bars: int, *, slit=(hz(48), hz(51)), beats: int = 4):
        self.name = name
        self.r = rng_for(name)
        self.beat = 60.0 / bpm
        self.beats = beats
        self.n = nsamp(bars * beats * self.beat)
        self.buf = np.zeros((self.n + N(6.0), 2))
        self.send = np.zeros(self.n + N(6.0))
        self.cache: dict = {}
        self.slit_hz = {"lo": slit[0], "hi": slit[1]}

    def at(self, bar: float, beat: float = 0.0) -> float:
        return (bar * self.beats + beat) * self.beat

    def add(self, key: tuple, make, t: float, g: float, pan: float = 0.0, send: float = 0.2,
            width: float = 0.0, takes: int = 3, tight: bool = False) -> None:
        take = int(self.r.integers(0, takes))
        k = key + (take,)
        if k not in self.cache:
            self.cache[k] = make(np.random.default_rng([SEED, zlib.crc32((self.name + repr(k)).encode())]))
        sig = self.cache[k]
        t = max(0.0, t + (0.0 if tight else self.r.normal(0, 0.003)))
        g *= 1 + self.r.normal(0, 0.05)
        st = haas(sig, width) if width else pan2(sig, pan)
        put(self.buf, st, t, g)
        put(self.send, sig, t, g * send)

    # instruments on the grid
    def oc(self, bar, beat, m, beats, g, pan=-0.15, low=False, send=0.4, **kw):
        d = max(0.12, beats * self.beat * 0.94)
        args = dict(breath=0.16 if low else 0.10, bright=0.8 if low else 1.0)
        args.update(kw)
        key = ("oc", m, round(d, 2), tuple(sorted(args.items())))
        self.add(key, lambda r: ocarina(hz(m), d, r, **args), self.at(bar, beat), g, pan, send)

    def conch(self, bar, beat, m, beats, g, pan=0.1, send=0.35, **kw):
        d = beats * self.beat
        key = ("conch", m, round(d, 2), tuple(sorted(kw.items())))
        self.add(key, lambda r: conch(hz(m), d, r, **kw), self.at(bar, beat), g, pan, send, takes=2)

    def slit(self, bar, beat, which, g, pan=0.15, hard=0.4):
        f = self.slit_hz[which]
        self.add(("slit", round(f, 2), hard), lambda r: slit_drum(f, r, hard=hard), self.at(bar, beat), g, pan, 0.25)

    def drum(self, bar, beat, stroke, g, f=72.0, pan=0.0):
        self.add(("drum", stroke, f), lambda r: skin_drum(f, r, stroke=stroke), self.at(bar, beat), g, pan, 0.15)

    def shake(self, bar, beat, s, g=1.0, pan=0.35, spread=0.05):
        self.add(("shake", round(s, 2), spread), lambda r: rattle(N(0.4), r, [(0.0, s, spread)]),
                 self.at(bar, beat), g, pan, 0.15, takes=5)

    def bells(self, bar, beat, s, g=1.0, pan=-0.3):
        self.add(("bells", round(s, 2)), lambda r: ankle_bells(N(0.45), r, [(0.0, s)]),
                 self.at(bar, beat), g, pan, 0.2, takes=5)

    def bird(self, bar, beat, kind, f0, g, pan):
        self.add(("bird", kind, f0), lambda r: bird(r, kind, f0, 3 if kind != "trill" else 1),
                 self.at(bar, beat), g, pan, 0.9, takes=2)

    def beads(self, bar, beat, count, g, span=0.25, pan=0.2):
        self.add(("beads", count, span), lambda r: beads(N(span + 0.15), r, bead_run(r, 0.0, count, span)),
                 self.at(bar, beat), g, pan, 0.25, takes=4)

    def phrase(self, bar0, notes, g, transpose=0, pan=-0.15, low=False, legato=0.94):
        for i, bar in enumerate(notes):
            for beat, m, beats in bar:
                self.oc(bar0 + i, beat, m + transpose, beats, g, pan, low)

    def bed(self, sig: np.ndarray, g: float, width_ms: float = 11.0, send: float = 0.0) -> None:
        """A circular bed already n samples long."""
        st = haas(sig, width_ms, -1.0)
        self.buf[: self.n] += g * st
        if send:
            self.send[: self.n] += g * send * sig

    def render(self, target: float, room: str = "summit", wet: float = 0.3, ceiling: float = -1.5) -> np.ndarray:
        y = finish_loop(self.buf, self.n, room=room, wet=wet, send=self.send)
        return fit(y, target, ceiling, circular=True)


def bgm_main() -> np.ndarray:
    s = Track("bgm_main", 64, 24, slit=(hz(48), hz(51)))
    s.bed(wind(s.n, s.r, whistle=0.35), 0.035)
    for bar in range(24):
        s.slit(bar, 0, "lo", 0.5)
        if bar % 2 == 1:
            s.slit(bar, 3.0, "hi", 0.25)
            s.slit(bar, 3.5, "lo", 0.2)
        if 12 <= bar < 20:
            s.slit(bar, 1.5, "hi", 0.2)
            s.slit(bar, 2.5, "lo", 0.16)
        if 4 <= bar < 22 and bar % 2 == 0:
            s.drum(bar, 0, "bass", 0.42, 66.0)
        if bar >= 2:
            s.shake(bar, 1.5, 0.35, 0.5)
        if 8 <= bar < 20:
            s.shake(bar, 3.5, 0.28, 0.45, pan=-0.3)
    s.phrase(4, MOTIF, 0.5)
    s.phrase(8, ANSWER, 0.46)
    # interlude: the drone pipe (C4 + G4) and bird whistles far off
    for m in (60, 67):
        s.oc(12, 0, m, 15.5, 0.11, pan=0.05, low=True, vib=0.0, attack=0.6, release=1.2, chiff=0.0)
    for bar, beat, kind, f0, pan in ((12, 1.0, "chirp", 2500, -0.6), (13, 2.5, "coo", 1500, 0.55),
                                     (14, 0.5, "trill", 2900, 0.45), (15, 2.0, "chirp", 2300, -0.5)):
        s.bird(bar, beat, kind, f0, 0.05, pan)
    s.phrase(16, MOTIF, 0.5, -12, pan=0.1, low=True)
    for bar, m in ((17, 79), (19, 75)):
        s.oc(bar, 2, m, 2, 0.18, pan=0.4)
    s.phrase(20, ANSWER[:2], 0.42)
    s.phrase(20, ANSWER[:2], 0.2, -5, pan=0.35)
    s.oc(22, 0, 72, 5.5, 0.36, attack=0.08, release=0.6)
    s.bird(23, 1.0, "coo", 1400, 0.04, 0.6)
    return s.render(LEVELS["bgm_main"], "summit", 0.38)


def bgm_free() -> np.ndarray:
    s = Track("bgm_free", 96, 24, slit=(hz(50), hz(53)))
    s.bed(crackle(s.n, s.r, rate=3.0, circular=True), 0.05)
    for bar in range(24):
        brk = bar in (15, 23)
        s.drum(bar, 0, "bass", 0.62, 70.0)
        if not brk:
            s.drum(bar, 2.5, "bass", 0.42, 70.0)
        s.drum(bar, 1, "tone", 0.36, 70.0)
        s.drum(bar, 3, "tone", 0.4, 70.0)
        if bar % 4 == 3:
            s.drum(bar, 3.5, "slap", 0.34, 70.0)
            s.drum(bar, 3.75, "slap", 0.26, 70.0)
        if bar >= 4 and not brk:
            for b, g in ((0.5, 0.18), (1.75, 0.2), (2.75, 0.17)):
                s.drum(bar, b, "tone", g, 182.0, pan=0.35)
        if brk:
            for i, b in enumerate((2.0, 2.25, 2.5, 2.75, 3.0, 3.25)):
                s.drum(bar, b, "slap" if i % 2 else "tone", 0.2 + 0.03 * i, 182.0, pan=0.3)
        for b, w, g in ((0, "lo", 0.42), (1.0, "hi", 0.22), (1.5, "lo", 0.34), (2.5, "hi", 0.3), (3.0, "lo", 0.34), (3.5, "hi", 0.26)):
            s.slit(bar, b, w, g, pan=0.2)
        for b in range(4):
            s.bells(bar, b, 0.55 if b == 0 else 0.4, 0.55, pan=-0.35)
        for e in range(8):
            s.shake(bar, e * 0.5, 0.3 if e % 2 else 0.18, 0.45, pan=0.4, spread=0.03)
    for bar, beat, m, beats in ((0, 0, 50, 3.0), (8, 0, 57, 2.0), (16, 0, 50, 3.0), (23, 2, 57, 1.6)):
        s.conch(bar, beat, m, beats, 0.34)
    s.phrase(4, MOTIF, 0.5, 2)
    s.phrase(8, ANSWER, 0.46, 2)
    s.phrase(12, MOTIF, 0.44, 2)
    s.phrase(12, MOTIF, 0.24, -3, pan=0.3)
    s.phrase(20, ANSWER, 0.46, 2)
    for bar, beat, kind, f0, pan in ((17, 0.5, "chirp", 2800, 0.5), (18, 2.0, "trill", 3100, -0.5)):
        s.bird(bar, beat, kind, f0, 0.06, pan)
    return s.render(LEVELS["bgm_free"], "sanctum", 0.3)


def bgm_fg_wait() -> np.ndarray:
    s = Track("bgm_fg_wait", 80, 4, slit=(hz(48), hz(51)))
    for m, g in ((60, 0.07), (67, 0.05)):
        s.bed(loop_tone(hz(m), s.n, s.r), g, 9.0, send=0.5)
    for bar in range(4):
        s.slit(bar, 0, "lo", 0.55)
        s.slit(bar, 2, "hi", 0.34)
        s.drum(bar, 0, "bass", 0.42, 64.0)
        s.drum(bar, 0.33, "bass", 0.2, 64.0)
        if bar == 3:
            s.slit(bar, 3.0, "hi", 0.3)
            s.slit(bar, 3.5, "lo", 0.32)
    for i in range(16):
        s.shake(2 + i // 8, (i % 8) * 0.5, 0.1 + 0.03 * i, 0.5, pan=0.35 if i % 2 else -0.35)
    for bar, beat, m, beats in ((0, 0, 72, 7.5), (2, 0, 75, 3.6), (3, 0, 77, 1.85), (3, 2, 79, 1.9)):
        s.oc(bar, beat, m, beats, 0.42, attack=0.12, release=0.45, vib=12.0)
    return s.render(LEVELS["bgm_fg_wait"], "court", 0.3)


def bigwin_loop(tier: int) -> np.ndarray:
    root = (0, 2, 3, 5, 7)[tier - 1]
    s = Track(f"sfx_bigwin_loop_{tier}", 120, 4, slit=(hz(50 + root), hz(53 + root)))
    for bar in range(4):
        for b, w, g in ((0, "lo", 0.5), (0.5, "hi", 0.28), (1.0, "lo", 0.34), (1.5, "hi", 0.3),
                        (2.0, "lo", 0.44), (2.5, "hi", 0.3), (3.0, "hi", 0.34), (3.5, "lo", 0.3)):
            s.slit(bar, b, w, g, pan=0.2)
        for e in range(8):
            s.shake(bar, e * 0.5, 0.32 if e % 2 else 0.2, 0.5, pan=0.4, spread=0.03)
        s.drum(bar, 0, "bass", 0.6, 70.0)
        if tier >= 2:
            s.drum(bar, 2, "tone", 0.4, 70.0)
            for b in range(4):
                s.bells(bar, b, 0.5, 0.55, pan=-0.35)
        if tier >= 3:
            s.drum(bar, 2.5, "bass", 0.44, 70.0)
            s.drum(bar, 1, "tone", 0.34, 70.0)
            s.drum(bar, 3, "tone", 0.38, 70.0)
        if tier >= 4 and bar % 2 == 1:
            for i, b in enumerate((3.0, 3.25, 3.5, 3.75)):
                s.drum(bar, b, "slap", 0.22 + 0.04 * i, 182.0, pan=0.3)
        if tier >= 4:  # EPIC and MAX: a ground pulse on every bar
            s.add(("rumble",), lambda r: rumble(0.9, r, f=40.0, tau=0.35, debris=0.6), s.at(bar, 0), 0.15 if tier == 4 else 0.25, 0.0, 0.1)
        for b in range(4):
            s.beads(bar, b + 0.25, 2 + tier, 0.18 + 0.03 * tier, span=0.2, pan=0.25 if b % 2 else -0.25)
    if tier == 2:
        for bar in (0, 2):
            for beat, m, beats in MOTIF[0]:
                s.oc(bar, beat, m + root, beats, 0.42)
    if tier >= 3:
        s.phrase(0, MOTIF, 0.44, root)
    if tier >= 4:
        s.phrase(0, MOTIF, 0.22, root - 5, pan=0.3)
        s.conch(0, 0, 48 + root, 2.0, 0.3)
    if tier >= 5:
        s.phrase(0, MOTIF, 0.12, root + 12, pan=-0.35)
        s.conch(2, 0, 55 + root, 2.0, 0.28)
    return s.render(-15.0, "court", 0.25, -1.5)


def ambience_summit() -> np.ndarray:
    """amb_sea (the main-game ambience key): dawn wind on the temple top, far birds, a far brazier."""
    name = "amb_sea"
    r = rng_for(name)
    n = nsamp(60.0)
    buf = np.zeros((n + N(4.0), 2))
    wl = wind(n, r, whistle=0.45, gusts=(1, 2, 3, 4, 6, 9))
    wr = wind(n, r, whistle=0.45, gusts=(1, 2, 3, 4, 6, 9))
    buf[:n, 0] += 0.5 * wl + 0.2 * wr
    buf[:n, 1] += 0.5 * wr + 0.2 * wl
    send = np.zeros(n + N(4.0))
    times = np.sort(r.uniform(0, 60.0, 11))
    for i, at in enumerate(times):
        kind = ("chirp", "coo", "trill")[i % 3]
        b = bird(r, kind, r.uniform(1400, 3000) if kind != "coo" else r.uniform(1200, 1700), 2 + i % 3)
        b = lp(b, 6000)
        put(buf, pan2(b, r.uniform(-0.8, 0.8)), at, 0.06)
        put(send, b, at, 0.12)
    fire = crackle(n, r, rate=2.0, roar=0.15, circular=True)
    buf[:n] += pan2(fire, 0.35) * 0.05
    y = finish_loop(buf, n, room="summit", wet=0.4, send=send)
    return fit(y, LEVELS[name], -6.0, circular=True)


def ambience_sanctum() -> np.ndarray:
    """amb_hall (the free-game ambience key): braziers in the inner sanctum, room tone, a draught."""
    name = "amb_hall"
    r = rng_for(name)
    n = nsamp(60.0)
    buf = np.zeros((n + N(4.0), 2))
    f1 = crackle(n, r, rate=6.0, roar=0.3, circular=True)
    f2 = crackle(n, r, rate=3.5, roar=0.2, circular=True)
    buf[:n] += pan2(f1, -0.3) * 0.12 + pan2(f2, 0.55) * 0.07
    tone = circ(lambda z: bp(z, 60, 300), r.normal(0, 1, n))
    tone /= np.std(tone) + 1e-12
    buf[:n] += haas(tone * (0.8 + 0.2 * periodic(n, r, (1, 2, 3))), 13.0) * 0.012
    draught = wind(n, r, whistle=0.2, gusts=(1, 2, 3, 5))
    buf[:n] += haas(draught, 9.0) * 0.008
    send = np.zeros(n + N(4.0))
    for at in (13.0, 34.5, 51.0):
        st = ankle_bells(N(2.5), r, [(k * 0.42 + r.normal(0, 0.02), 0.35) for k in range(5)], copper=0.8, nuts=0.6)
        st = lp(st, 5000)
        put(buf, pan2(st, r.uniform(-0.7, 0.7)), at, 0.03)
        put(send, st, at, 0.08)
    y = finish_loop(buf, n, room="sanctum", wet=0.45, send=send)
    return fit(y, LEVELS[name], -6.0, circular=True)


# ── one-shots ────────────────────────────────────────────────────────────────

class Shot:
    """A mono one-shot of an exact length."""

    def __init__(self, name: str):
        self.name = name
        self.r = rng_for(name)
        self.n = nsamp(SPEC[name][0])
        self.dur = SPEC[name][0]
        self.buf = np.zeros(self.n + N(4.0))

    def put(self, sig, at: float, g: float = 1.0) -> None:
        put(self.buf, sig, at, g)

    def done(self, room: str = "court", wet: float = 0.2, **kw) -> np.ndarray:
        return finish(self.buf, self.n, room=room, wet=wet, **kw)


def pent(deg: int, root: int = 72) -> int:
    o, d = divmod(deg, 5)
    return root + 12 * o + (0, 3, 5, 7, 10)[d]


def s_score(i: int, fg: bool) -> np.ndarray:
    """Win frame, link i: an ocarina call a pentatonic step higher each link, jade beads on top."""
    s = Shot(f"sfx_{'fg' if fg else ''}score_{i}")
    r = s.r
    root = 74 if fg else 72
    lo, hi = pent(i - 1, root), pent(i, root)
    s.put(jade(hz(hi) * 2, r, dur=0.5, hard=0.8, ring=0.6), 0.0, 0.22)
    s.put(ocarina(hz(lo), 0.08, r, attack=0.012, release=0.05, vib=0.0), 0.0, 0.5)
    hold = 0.36 + 0.05 * i
    s.put(ocarina(hz(hi), hold, r, attack=0.02, release=0.22, vib=10.0), 0.09, 0.62)
    s.put(beads(N(1.0), r, bead_run(r, 0.02, 3 + 2 * i, 0.22 + 0.04 * i)), 0.0, 0.32 + 0.03 * i)
    if i >= 2:
        s.put(slit_drum(hz(pent(i - 1, root - 24)), r, dur=0.7, hard=0.5), 0.0, 0.42)
    if i >= 3:
        s.put(ocarina(hz(hi - 5), hold, r, attack=0.03, release=0.22, vib=8.0), 0.1, 0.24)
    if i >= 4:
        s.put(skin_drum(178.0, r, stroke="tone", dur=0.6), 0.0, 0.32)
        s.put(beads(N(1.0), r, bead_run(r, 0.18, 6, 0.35)), 0.0, 0.25)
    if i >= 5:
        s.put(conch(hz(hi - 24), 0.25, r, bend=-80, release=0.2), 0.09, 0.2)
    if fg:
        s.put(ankle_bells(N(1.0), r, [(0.0, 0.45 + 0.08 * i), (0.09, 0.3 + 0.05 * i)]), 0.0, 0.32)
        s.put(ocarina(hz(hi + 12), hold * 0.8, r, attack=0.03, release=0.2, vib=8.0), 0.1, 0.1 + 0.02 * i)
    return s.done("sanctum" if fg else "court", 0.28)


def s_blast(i: int) -> np.ndarray:
    """Symbols burst: stone tiles cracking to sand, a little gold dust; bigger every link."""
    s = Shot(f"sfx_blast_{i}")
    r = s.r
    n = s.n + N(1.0)
    t = T(n)
    k = 2 + i
    for j in range(k):
        at = 0.006 + j * (0.11 + 0.01 * i) / k + r.uniform(0, 0.012)
        s.put(stone_knock(r, f=r.uniform(1300, 2300), size=1.0 + 0.12 * i + r.uniform(0, 0.3), dur=0.25), at, 0.5)
        s.put(unit(hp(r.normal(0, 1, N(0.03)), 1800)) * np.exp(-T(N(0.03)) / 0.004), at, 0.35)
    s.put(stone_knock(r, f=1800, size=1.0, dur=0.2), 0.0, 0.4)
    span = 0.45 + 0.06 * i
    dens = ramp_in(t - 0.02, 0.03) * np.exp(-np.maximum(t - 0.04, 0) / (span * 0.45))
    dens *= np.clip((1.2 - t) / 0.25, 0, 1)  # the last grains settle well before the file ends
    s.put(gravel(n, r, dens, 160 + 60 * i, hiss=0.22 + 0.03 * i), 0.0, 0.42)
    if i >= 3:
        s.put(skin_drum(96.0, r, stroke="mute", dur=0.4), 0.0, 0.18 + 0.05 * (i - 3))
    dust = bead_run(r, 0.08, 5 + 3 * i, 0.55, 1.2)
    s.put(beads(n, r, dust, lo=5200, hi=8800), 0.0, 0.12 + 0.015 * i)
    return s.done("court", 0.22)


def s_reel_stop() -> np.ndarray:
    s = Shot("sfx_reel_stop")
    r = s.r
    s.put(stone_knock(r, f=620, size=1.6, dur=0.12, bright=0.5), 0.0, 1.0)
    s.put(gravel(N(0.12), r, np.exp(-T(N(0.12)) / 0.03), 14, bright=0.8, hiss=0.05), 0.003, 0.25)
    return s.done("court", 0.05, taper=0.02)


def s_spin_press() -> np.ndarray:
    s = Shot("sfx_spin_press")
    r = s.r
    s.put(stone_knock(r, f=1700, size=0.9, dur=0.2), 0.0, 0.7)
    s.put(stone_knock(r, f=2100, size=0.8, dur=0.15), 0.045, 0.45)
    s.put(beads(N(0.4), r, bead_run(r, 0.05, 4, 0.12)), 0.0, 0.3)
    return s.done("court", 0.12)


def s_board_out() -> np.ndarray:
    """The old board drops away left to right: stone tiles sliding off in a sandy rush."""
    s = Shot("sfx_board_out")
    r = s.r
    n = s.n
    t = T(n)
    dens = ramp_in(t, 0.05) * np.exp(-np.maximum(t - 0.4, 0) / 0.08)
    s.put(gravel(n, r, dens, 220, hiss=0.35, bright=0.9), 0.0, 0.5)
    for j in range(6):
        s.put(stone_knock(r, f=r.uniform(900, 1300) * (1 - 0.04 * j), size=1.3, dur=0.14, bright=0.6), 0.02 + j * 0.085, 0.28)
    s.put(whoosh(0.62, r, f0=1600, f1=420, peak=0.35, flutter=0.0, depth=0.0), 0.0, 0.25)
    return s.done("court", 0.12, taper=0.08)


def s_refill() -> np.ndarray:
    """New tiles fall in: a gravel trickle and a few settling stones."""
    s = Shot("sfx_refill")
    r = s.r
    n = s.n
    t = T(n)
    dens = ramp_in(t, 0.04) * np.exp(-np.maximum(t - 0.25, 0) / 0.12)
    s.put(gravel(n, r, dens, 200, hiss=0.25, bright=0.95), 0.0, 0.5)
    for j in range(4):
        s.put(stone_knock(r, f=r.uniform(800, 1200), size=1.2, dur=0.12, bright=0.6), 0.1 + j * 0.13, 0.22)
    s.put(whoosh(0.5, r, f0=2400, f1=700, peak=0.3, flutter=0.0, depth=0.0), 0.0, 0.18)
    return s.done("court", 0.12, taper=0.1)


def s_cast_king() -> np.ndarray:
    """The priest's staff strikes the stone; a low hummed vowel; the sun gathers."""
    s = Shot("sfx_cast_king")
    r = s.r
    t = T(N(0.4))
    staff = np.sin(2 * np.pi * 92 * t * (1 + 0.25 * np.exp(-t / 0.015))) * np.exp(-t / 0.07) * ramp_in(t, 0.001)
    s.put(staff, 0.0, 0.8)
    s.put(slit_drum(420.0, r, dur=0.3, hard=0.9, damp=0.35), 0.0, 0.5)
    s.put(stone_knock(r, f=1200, size=1.4, dur=0.2), 0.002, 0.45)
    s.put(gravel(N(0.4), r, np.exp(-t / 0.08), 30, hiss=0.05), 0.01, 0.2)
    if VOICE_MODE == "chant":
        hum = sing("priest", 1.2, [dict(t=0.0, d=0.55, v="mo", p=(hz(48), hz(48)), a=0.9, att=0.08, rel=0.3, scoop=-50)], r)
        s.put(hum, 0.06, 0.55)
    else:
        s.put(ocarina(hz(48 + 12), 0.5, r, breath=0.2, attack=0.08, release=0.3, vib=0.0), 0.06, 0.25)
    s.put(sun_glint(1.6, r, f0=380, f1=1500, rise=0.6, tail=0.7, attack=0.25, air=0.3), 0.3, 0.3)
    s.put(rattle(N(1.3), r, [(0.0, 0.3, 0.2), (0.35, 0.45, 0.2), (0.7, 0.6, 0.15)]), 0.35, 0.22)
    s.put(jade(2400, r, dur=0.6, ring=0.8), 1.32, 0.22)
    return s.done("summit", 0.3)


def s_cast_princess() -> np.ndarray:
    """The obsidian mirror flashes (a clear ding), a quick breath in, feathers stir."""
    s = Shot("sfx_cast_princess")
    r = s.r
    s.put(jade(2950, r, dur=1.2, hard=1.0, ring=2.2), 0.0, 0.5)
    s.put(jade(4420, r, dur=0.8, hard=1.0, ring=1.4), 0.004, 0.22)
    s.put(sun_glint(0.6, r, f0=1400, f1=3600, rise=0.03, tail=0.25, air=0.2), 0.0, 0.25)
    s.put(inhale(0.42, r), 0.16, 0.35)
    s.put(whoosh(1.3, r, f0=500, f1=2200, peak=0.55, flutter=16.0), 0.55, 0.4)
    s.put(ankle_bells(N(1.4), r, [(0.0, 0.35), (0.3, 0.45), (0.6, 0.3)]), 0.62, 0.3)
    s.put(beads(N(1.0), r, bead_run(r, 0.0, 6, 0.5)), 1.1, 0.18)
    return s.done("sanctum", 0.3)


def s_pearl_show(top: bool) -> np.ndarray:
    s = Shot("sfx_pearl_show_top" if top else "sfx_pearl_show")
    r = s.r
    if not top:
        s.put(jade(2200, r, dur=0.6, ring=0.9), 0.0, 0.6)
        s.put(sun_glint(0.5, r, f0=900, f1=2700, rise=0.05, tail=0.18, air=0.25), 0.0, 0.32)
        s.put(beads(N(0.5), r, [0.03, 0.07]), 0.0, 0.25)
        return s.done("court", 0.2)
    s.put(jade(1400, r, dur=1.2, ring=1.5), 0.0, 0.6)
    s.put(jade(2800, r, dur=0.9, ring=1.2), 0.04, 0.4)
    s.put(stone_knock(r, f=700, size=1.6, dur=0.3, bright=0.4), 0.0, 0.3)
    s.put(sun_glint(1.5, r, f0=500, f1=2100, rise=0.25, tail=0.55, attack=0.05, stack=(1.0, 1.5, 2.0, 3.0, 4.0), air=0.3), 0.02, 0.4)
    s.put(ankle_bells(N(1.4), r, [(0.0, 0.5), (0.4, 0.35)]), 0.1, 0.3)
    s.put(ocarina(hz(84), 0.5, r, attack=0.04, release=0.3, vib=10.0), 0.25, 0.22)
    return s.done("court", 0.3)


def s_strike() -> np.ndarray:
    """The sun's ray hits the gem's cell: a quick bright rise, stone answering."""
    s = Shot("sfx_strike")
    r = s.r
    s.put(sun_glint(0.34, r, f0=600, f1=3200, rise=0.025, tail=0.1, attack=0.0015, air=0.35), 0.0, 0.6)
    s.put(stone_knock(r, f=900, size=1.3, dur=0.25, bright=0.7), 0.012, 0.5)
    s.put(whoosh(0.14, r, f0=1500, f1=5000, peak=0.6, flutter=0.0, depth=0.0), 0.0, 0.3)
    return s.done("court", 0.15, taper=0.05)


def s_pearl_lit(tier: int) -> np.ndarray:
    """The struck gem lights: jade knock + sun glint, thicker per tier; x100+ (l) has a low ground thump."""
    s = Shot("sfx_pearl_lit_" + "sml"[tier])
    r = s.r
    if tier == 0:
        s.put(jade(2600, r, dur=0.45, ring=0.7), 0.0, 0.6)
        s.put(sun_glint(0.3, r, f0=1500, f1=3500, rise=0.02, tail=0.1, air=0.2), 0.0, 0.28)
        s.put(beads(N(0.3), r, [0.02]), 0.0, 0.2)
    elif tier == 1:
        s.put(jade(1900, r, dur=0.5, ring=0.6), 0.0, 0.55)
        s.put(jade(2850, r, dur=0.45, ring=0.5), 0.015, 0.4)
        s.put(sun_glint(0.4, r, f0=1100, f1=3300, rise=0.025, tail=0.14, air=0.25), 0.0, 0.32)
        s.put(stone_knock(r, f=700, size=1.4, dur=0.2, bright=0.4), 0.0, 0.35)
        s.put(beads(N(0.4), r, bead_run(r, 0.02, 3, 0.1)), 0.0, 0.22)
    else:
        s.put(jade(1300, r, dur=0.52, ring=0.55), 0.0, 0.55)
        s.put(jade(1950, r, dur=0.5, ring=0.5), 0.01, 0.42)
        s.put(sun_glint(0.5, r, f0=800, f1=3000, rise=0.03, tail=0.18, air=0.3, stack=(1.0, 1.5, 2.0, 3.0, 4.0)), 0.0, 0.36)
        s.put(stone_knock(r, f=520, size=2.2, dur=0.3, bright=0.5), 0.0, 0.5)
        tt = T(N(0.5))
        s.put(np.sin(2 * np.pi * 48 * tt * (1 + 0.35 * np.exp(-tt / 0.03))) * np.exp(-tt / 0.09) * ramp_in(tt, 0.004), 0.003, 0.5)
        s.put(gravel(N(0.5), r, np.exp(-tt / 0.07), 40, hiss=0.08), 0.01, 0.25)
        s.put(beads(N(0.5), r, bead_run(r, 0.02, 5, 0.14)), 0.0, 0.22)
    return s.done("court", 0.1, taper=0.06)


def s_pearl_fly() -> np.ndarray:
    s = Shot("sfx_pearl_fly")
    r = s.r
    s.put(whoosh(0.5, r, f0=700, f1=2600, peak=0.35, flutter=18.0, depth=0.45, floor=0.08), 0.0, 0.8)
    s.put(sun_glint(0.3, r, f0=1800, f1=3000, rise=0.1, tail=0.15, attack=0.01, air=0.1), 0.0, 0.1)
    return s.done("court", 0.12, taper=0.06)


def s_total_fly() -> np.ndarray:
    s = Shot("sfx_total_fly")
    r = s.r
    s.put(whoosh(0.85, r, f0=350, f1=1600, peak=0.42, width=1.4, flutter=11.0, depth=0.5, floor=0.12), 0.0, 0.8)
    s.put(rattle(N(0.2), r, [(0.0, 0.25, 0.01)]), 0.0, 0.2)
    s.put(scrape(0.8, r, f0=140, f1=260, rate0=18, rate1=35, grit=0.3), 0.02, 0.22)
    s.put(rattle(N(0.8), r, [(0.1, 0.3, 0.3)]), 0.0, 0.15)
    return s.done("court", 0.15, taper=0.08)


def s_pearl_add(top: bool) -> np.ndarray:
    """The gem's value lands on the readout: the slit drum's two tones and jade beads."""
    s = Shot("sfx_pearl_add_top" if top else "sfx_pearl_add")
    r = s.r
    if not top:
        s.put(slit_drum(hz(55), r, dur=0.9, hard=0.5), 0.0, 0.6)
        s.put(slit_drum(hz(60), r, dur=0.9, hard=0.5), 0.11, 0.55)
        s.put(jade(2400, r, dur=0.6, ring=0.8), 0.0, 0.2)
        s.put(beads(N(1.0), r, bead_run(r, 0.05, 8, 0.3)), 0.0, 0.3)
        return s.done("court", 0.22)
    for j, m in enumerate((55, 60, 63)):
        s.put(slit_drum(hz(m), r, dur=1.0, hard=0.55), j * 0.09, 0.55)
    s.put(skin_drum(74.0, r, stroke="tone", dur=0.8), 0.0, 0.45)
    s.put(jade(1700, r, dur=0.8, ring=1.0), 0.0, 0.3)
    s.put(beads(N(1.2), r, bead_run(r, 0.05, 16, 0.55)), 0.0, 0.32)
    s.put(conch(hz(60), 0.45, r, bend=-90, release=0.3), 0.2, 0.3)
    return s.done("court", 0.25)


def s_win_multiply(fg: bool) -> np.ndarray:
    s = Shot("sfx_win_multiply_fg" if fg else "sfx_win_multiply")
    r = s.r
    if not fg:
        s.put(slit_drum(hz(60), r, dur=0.7, hard=0.6), 0.0, 0.6)
        s.put(slit_drum(hz(55), r, dur=0.7, hard=0.6), 0.12, 0.6)
        s.put(skin_drum(80.0, r, stroke="mute", dur=0.4), 0.12, 0.4)
        s.put(beads(N(0.6), r, bead_run(r, 0.12, 4, 0.12)), 0.0, 0.3)
        return s.done("court", 0.15, taper=0.08)
    for j, m in enumerate((62, 65, 69)):
        s.put(slit_drum(hz(m), r, dur=0.9, hard=0.55), j * 0.1, 0.5)
    s.put(skin_drum(72.0, r, stroke="bass", dur=1.0), 0.3, 0.6)
    s.put(conch(hz(62), 0.7, r, bend=-110, release=0.35), 0.32, 0.4)
    s.put(ankle_bells(N(1.4), r, [(0.0, 0.55), (0.3, 0.4)]), 0.3, 0.32)
    s.put(beads(N(1.4), r, bead_run(r, 0.0, 10, 0.5)), 0.32, 0.26)
    return s.done("sanctum", 0.28)


def s_total_up() -> np.ndarray:
    s = Shot("sfx_total_up")
    r = s.r
    s.put(jade(3300, r, dur=0.3, ring=0.45), 0.0, 0.45)
    s.put(jade(4100, r, dur=0.25, ring=0.4), 0.06, 0.32)
    return s.done("court", 0.12, taper=0.05)


def s_gate_land() -> np.ndarray:
    """The sun-stone calendar lands: a heavy stone disc settling with a ring and grit, a short low thud."""
    s = Shot("sfx_gate_land")
    r = s.r
    s.put(stone_knock(r, f=560, size=1.3, dur=0.4, bright=0.8), 0.0, 0.5)
    s.put(stone_knock(r, f=900, size=1.4, dur=0.25, bright=0.6), 0.035, 0.45)
    s.put(skin_drum(70.0, r, stroke="mute", dur=0.5), 0.004, 0.3)
    s.put(rumble(0.5, r, f=52.0, attack=0.006, tau=0.12, debris=0.0), 0.0, 0.12)
    # the disc's own body: stone is heavily damped, so a short inharmonic knock, never a gong-like ring
    s.put(ping(330, (1.0, 1.83, 2.61, 3.57), (1.0, 0.7, 0.45, 0.25), (0.11, 0.08, 0.06, 0.04), 0.6, r, attack=0.002), 0.002, 0.6)
    tt = T(N(0.9))
    s.put(gravel(N(0.9), r, ramp_in(tt, 0.01) * np.exp(-tt / 0.22), 180, hiss=0.18), 0.02, 0.9)
    return s.done("court", 0.25)


def s_gate_tease() -> np.ndarray:
    """Waiting on the fourth sun stone: a heartbeat on the huehuetl, a seed rattle swelling (loop)."""
    name = "sfx_gate_tease"
    r = rng_for(name)
    n = nsamp(SPEC[name][0])
    buf = np.zeros(n + N(2.0))
    put(buf, skin_drum(62.0, r, stroke="bass", dur=0.9), 0.0, 0.8)
    put(buf, skin_drum(62.0, r, stroke="bass", dur=0.8), 0.24, 0.45)
    shakes = [(0.42 + k * 0.14, 0.15 + 0.07 * k, 0.04) for k in range(8)]
    put(buf, rattle(n, r, shakes, grains=40.0), 0.0, 0.55)
    put(buf, slit_drum(hz(48), r, dur=0.8, hard=0.3), 0.0, 0.2)
    y = finish_loop(buf, n, room="court", wet=0.2)
    return fit(y, LEVELS[name], -1.5, circular=True)


def s_gate_win() -> np.ndarray:
    """Four sun stones pay: a stone disc splits open, the conch calls."""
    s = Shot("sfx_gate_win")
    r = s.r
    s.put(skin_drum(64.0, r, stroke="bass", dur=1.2), 0.0, 0.7)
    for j in range(3):
        s.put(stone_knock(r, f=r.uniform(600, 900), size=1.8, dur=0.35), j * 0.03, 0.45)
    tt = T(N(0.9))
    s.put(gravel(N(0.9), r, ramp_in(tt, 0.01) * np.exp(-tt / 0.25), 260, hiss=0.25), 0.01, 0.4)
    s.put(scrape(0.7, r, f0=140, f1=90, rate0=40, rate1=12, grit=0.5), 0.04, 0.35)
    s.put(conch(hz(50), 1.1, r, bend=-130, release=0.45), 0.25, 0.55)
    s.put(ankle_bells(N(1.4), r, [(0.0, 0.6), (0.25, 0.4)]), 0.25, 0.3)
    s.put(sun_glint(1.0, r, f0=700, f1=2400, rise=0.08, tail=0.4, air=0.25), 0.25, 0.25)
    return s.done("summit", 0.3)


def s_jng_intro() -> np.ndarray:
    """Free spins announced: rattles rush into a hit at 0.38 s, the conch and the motif head in D."""
    s = Shot("jng_fg_intro")
    r = s.r
    HIT = 0.38
    s.put(rattle(N(0.6), r, [(0.0, 0.3, 0.004), (0.02, 0.25, 0.12), (0.12, 0.4, 0.1), (0.24, 0.6, 0.08)]), 0.0, 0.4)
    s.put(sun_glint(0.5, r, f0=400, f1=1800, rise=0.3, tail=0.5, attack=0.3, air=0.3), 0.0, 0.2)
    s.put(skin_drum(68.0, r, stroke="bass", dur=1.2), HIT, 0.8)
    s.put(slit_drum(hz(50), r, dur=1.0, hard=0.6), HIT, 0.5)
    s.put(slit_drum(hz(53), r, dur=1.0, hard=0.6), HIT + 0.004, 0.4)
    s.put(ankle_bells(N(1.4), r, [(0.0, 0.7), (0.2, 0.4)]), HIT, 0.35)
    s.put(conch(hz(50), 1.3, r, bend=-140, release=0.45), HIT, 0.5)
    e = 60 / 150 / 2
    for j, m in enumerate((74, 77, 79, 81)):
        s.put(ocarina(hz(m), e * 0.92, r, attack=0.015, release=0.06, vib=0.0), 0.95 + j * e, 0.5)
    s.put(ocarina(hz(84), 0.9, r, attack=0.03, release=0.35, vib=12.0), 0.95 + 4 * e, 0.52)
    for j, b in enumerate((0.95, 1.35, 1.75, 2.15)):
        s.put(slit_drum(hz(50 if j % 2 == 0 else 53), r, dur=0.7, hard=0.5), b, 0.3)
    s.put(conch(hz(57), 0.7, r, bend=-100, release=0.4), 2.65, 0.4)
    s.put(skin_drum(68.0, r, stroke="bass", dur=1.0), 2.65, 0.5)
    s.put(ankle_bells(N(1.4), r, [(0.0, 0.5), (0.35, 0.3)]), 2.65, 0.3)
    s.put(beads(N(1.2), r, bead_run(r, 0.0, 10, 0.6)), 2.7, 0.2)
    return s.done("sanctum", 0.3, taper=0.25)


def s_jng_outro() -> np.ndarray:
    """Free spins over: the motif's cadence resolving to C over a low conch."""
    s = Shot("jng_fg_outro")
    r = s.r
    s.put(skin_drum(66.0, r, stroke="bass", dur=1.0), 0.0, 0.6)
    s.put(slit_drum(hz(55), r, dur=0.9, hard=0.5), 0.0, 0.5)
    s.put(ankle_bells(N(1.2), r, [(0.0, 0.55)]), 0.0, 0.3)
    q = 60 / 96
    for beat, m, beats in ((0, 79, 0.5), (0.5, 77, 0.5), (1.0, 75, 0.5), (1.5, 77, 0.5), (2.0, 79, 1.0), (3.0, 75, 0.5), (3.5, 72, 2.0)):
        s.put(ocarina(hz(m), beats * q * 0.92, r, attack=0.02, release=0.2 if beats < 1 else 0.5, vib=10.0), 0.05 + beat * q, 0.5)
    s.put(ocarina(hz(67), 2.0 * q, r, attack=0.08, release=0.5, vib=8.0), 0.05 + 3.5 * q, 0.22)
    for j, (b, m) in enumerate(((2.0, 55), (3.0, 60), (3.5, 55))):
        s.put(slit_drum(hz(m), r, dur=0.9, hard=0.5), 0.05 + b * q, 0.4)
    s.put(conch(hz(48), 1.0, r, bend=-90, release=0.6, fall=-60), 0.05 + 3.5 * q, 0.35)
    s.put(skin_drum(66.0, r, stroke="bass", dur=1.0), 0.05 + 3.5 * q, 0.5)
    s.put(beads(N(1.5), r, bead_run(r, 0.0, 8, 0.8)), 0.05 + 3.5 * q, 0.18)
    return s.done("court", 0.3, taper=0.25)


def s_ready() -> np.ndarray:
    """The priest winds up: the sun wheel grinding faster, rattles and ocarinas swelling."""
    s = Shot("sfx_ready")
    r = s.r
    L = 3.88
    n = N(L)
    t = T(n)
    grow = np.clip(t / 3.5, 0, 1) ** 1.6
    s.put(scrape(L, r, f0=110, f1=380, rate0=10, rate1=42, grit=0.55, env=0.3 + 0.7 * grow), 0.0, 0.5)
    shakes = [(0.25 + 3.4 * (k / 22) ** 0.8, 0.15 + 0.6 * k / 22, 0.05) for k in range(22)]
    s.put(rattle(n, r, shakes), 0.0, 0.38)
    for at, m, g in ((0.4, 72, 0.18), (1.2, 79, 0.2), (2.0, 84, 0.22), (2.6, 87, 0.22)):
        d = L - at - 0.35
        s.put(ocarina(hz(m), d, r, attack=0.9, release=0.25, vib=14.0, chiff=0.0), at, g)
    s.put(sun_glint(L, r, f0=280, f1=1300, rise=2.2, tail=8.0, attack=2.5, air=0.35), 0.0, 0.18)
    s.put(rumble(L, r, f=40.0, attack=2.6, tau=6.0, debris=0.3), 0.0, 0.3)
    s.put(slit_drum(hz(48), r, dur=0.8, hard=0.3), 0.0, 0.25)
    return s.done("court", 0.25, taper=0.3)


def s_transform() -> np.ndarray:
    """Transformation: three impacts inside 0.3 s, the carved sun wheel turns open, a bright chord swells."""
    s = Shot("sfx_transform")
    r = s.r
    for j, at in enumerate((0.0, 0.12, 0.24)):
        s.put(skin_drum(70.0 - 4 * j, r, stroke="bass", dur=1.0), at, 0.55 + 0.1 * j)
        s.put(stone_knock(r, f=700 - 60 * j, size=1.8, dur=0.35), at, 0.4 + 0.08 * j)
        s.put(slit_drum(hz(48 + 3 * j), r, dur=0.6, hard=0.7), at, 0.3)
    L = 4.66
    n = N(3.6)
    t = T(n)
    env = ramp_in(t, 0.4) * np.clip((3.6 - t) / 1.0, 0, 1)
    s.put(scrape(3.6, r, f0=90, f1=170, rate0=8, rate1=22, grit=0.6, env=env), 0.3, 0.6)
    for at, m in ((0.6, 72), (0.9, 79), (1.2, 84), (1.5, 86)):
        s.put(ocarina(hz(m), 2.6 - (at - 0.6), r, attack=0.8, release=0.6, vib=12.0, chiff=0.0), at, 0.17)
    s.put(sun_glint(1.6, r, f0=500, f1=2600, rise=0.4, tail=0.6, attack=0.4, air=0.35), 2.4, 0.35)
    s.put(ankle_bells(N(1.6), r, [(0.0, 0.5), (0.3, 0.4), (0.6, 0.3)]), 2.6, 0.3)
    s.put(rumble(2.5, r, f=38.0, attack=0.5, tau=1.2, debris=0.5), 0.3, 0.35)
    s.put(beads(N(1.5), r, bead_run(r, 0.0, 14, 1.0)), 2.7, 0.18)
    return s.done("sanctum", 0.3, taper=0.35)


def s_portal() -> np.ndarray:
    """The sun gate swirls open: feathers and the stone wheel speeding up, brightest at 1.5 s."""
    s = Shot("sfx_portal")
    r = s.r
    L = 2.33
    n = N(L)
    t = T(n)
    peak = 1.5
    env = np.where(t < peak, (t / peak) ** 2.2, np.exp(-(t - peak) / 0.15))
    centre = 300 * (2600 / 300) ** np.clip(t / peak, 0, 1)
    band = swept_noise(n, r, centre, 1.2)
    rate = 6 + 30 * np.clip(t / peak, 0, 1) ** 1.5
    fl = 0.55 + 0.45 * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(rate) / SR)) ** 2
    s.put(band * env * fl * ramp_in(t, 0.003), 0.0, 0.45)
    s.put(scrape(1.6, r, f0=120, f1=300, rate0=10, rate1=45, grit=0.5, env=np.clip(T(N(1.6)) / 1.5, 0, 1) ** 1.5), 0.0, 0.35)
    chord = np.zeros(N(L) + N(1.0))
    for m in (72, 79, 84, 88):
        put(chord, ocarina(hz(m), 1.5, r, attack=1.2, release=0.25, vib=0.0, chiff=0.0), 0.0)
    s.put(chord, 0.0, 0.14)
    s.put(jade(2200, r, dur=0.8, ring=0.8), peak, 0.4)
    s.put(ankle_bells(N(0.7), r, [(0.0, 0.6)]), peak, 0.3)
    s.put(skin_drum(66.0, r, stroke="bass", dur=0.8), peak, 0.4)
    s.put(sun_glint(0.8, r, f0=1200, f1=3200, rise=0.03, tail=0.25, air=0.3), peak, 0.3)
    s.put(stone_knock(r, f=1500, size=1.0, dur=0.05), 0.0, 0.2)
    return s.done("sanctum", 0.25, taper=0.12)


def s_fg_retrigger() -> np.ndarray:
    """+5 spins: three slit-drum strokes climbing, a short conch."""
    s = Shot("sfx_fg_retrigger")
    r = s.r
    for j, m in enumerate((50, 53, 57)):
        s.put(slit_drum(hz(m), r, dur=1.0, hard=0.6), j * 0.17, 0.55)
    s.put(skin_drum(70.0, r, stroke="bass", dur=1.0), 0.34, 0.55)
    s.put(conch(hz(62), 0.8, r, bend=-120, release=0.4), 0.5, 0.5)
    s.put(ankle_bells(N(1.4), r, [(0.0, 0.6), (0.3, 0.4)]), 0.5, 0.32)
    s.put(beads(N(1.6), r, bead_run(r, 0.0, 12, 0.7)), 0.5, 0.25)
    s.put(sun_glint(0.9, r, f0=800, f1=2600, rise=0.06, tail=0.35, air=0.25), 0.5, 0.22)
    return s.done("sanctum", 0.3, taper=0.25)


BW_HIT = 0.33


def s_bigwin_start(tier: int) -> np.ndarray:
    """Big-win tier banner: a run-up into a hit at 0.33 s, then a fanfare; a layer per tier, a key up."""
    name = f"sfx_bigwin_start_{tier}"
    s = Shot(name)
    r = s.r
    root = (0, 2, 3, 5, 7)[tier - 1]
    L = s.dur
    H = BW_HIT
    s.put(rattle(N(0.6), r, [(0.0, 0.3, 0.004), (0.02, 0.2 + 0.05 * tier, 0.1), (0.12, 0.35 + 0.05 * tier, 0.08),
                            (0.22, 0.5 + 0.05 * tier, 0.06)]), 0.0, 0.4)
    if tier >= 2:
        for j in range(4 + 2 * tier):
            at = H * (1 - (1 - j / (4 + 2 * tier)) ** 0.7) - 0.02
            s.put(skin_drum(182.0, r, stroke="slap" if j % 2 else "tone", dur=0.4), max(0.0, at), 0.12 + 0.02 * j)
    if tier >= 4:
        s.put(sun_glint(H + 0.1, r, f0=300, f1=1800, rise=H * 0.8, tail=1.0, attack=H * 0.9, air=0.3), 0.0, 0.22)
    s.put(skin_drum(66.0, r, stroke="bass", dur=1.2), H, 0.7)
    s.put(slit_drum(hz(48 + root), r, dur=1.0, hard=0.6), H, 0.45)
    s.put(slit_drum(hz(51 + root), r, dur=1.0, hard=0.6), H + 0.003, 0.4)
    if tier >= 2:
        s.put(ankle_bells(N(1.6), r, [(0.0, 0.7), (0.25, 0.45)]), H, 0.32)
        s.put(skin_drum(70.0, r, stroke="tone", dur=0.9), H + 0.01, 0.4)
    if tier >= 3:
        s.put(conch(hz(48 + root), 0.8 + 0.12 * tier, r, bend=-140, release=0.4), H, 0.42)
    if tier >= 4:
        s.put(conch(hz(55 + root), 0.7 + 0.1 * tier, r, bend=-120, release=0.4), H + 0.03, 0.3)
    if tier >= 4:  # EPIC and MAX: the ground answers
        s.put(rumble(1.6, r, f=40.0, attack=0.01, tau=0.6, debris=1.0), H, 0.3 if tier == 4 else 0.45)
    if tier >= 5:
        s.put(skin_drum(58.0, r, stroke="bass", dur=1.2), H + 0.005, 0.5)
    e = 60 / 150 / 2
    start = H + 0.12
    for j, d in enumerate((0, 1, 2, 3)):
        s.put(ocarina(hz(pent(d, 72 + root)), e * 0.9, r, attack=0.012, release=0.05, vib=0.0), start + j * e, 0.45)
        if tier >= 3:
            s.put(ocarina(hz(pent(d, 72 + root) - 5), e * 0.9, r, attack=0.012, release=0.05, vib=0.0), start + j * e, 0.18)
    last = max(0.3, L - (start + 4 * e) - 0.75)
    s.put(ocarina(hz(pent(5, 72 + root)), last, r, attack=0.03, release=0.3, vib=12.0), start + 4 * e, 0.5)
    if tier >= 3:
        s.put(ocarina(hz(pent(5, 72 + root) - 5), last, r, attack=0.03, release=0.3, vib=10.0), start + 4 * e, 0.2)
    if tier >= 5:
        s.put(ocarina(hz(pent(5, 72 + root) + 12), last * 0.8, r, attack=0.05, release=0.3, vib=10.0), start + 4 * e, 0.1)
    s.put(beads(N(1.5), r, bead_run(r, 0.0, 6 * tier, 0.7 + 0.1 * tier)), H, 0.25)
    s.put(skin_drum(66.0, r, stroke="bass", dur=1.0), start + 4 * e, 0.4)
    return s.done("court", 0.28, taper=0.3)


def s_bigwin_count() -> np.ndarray:
    """The amount running up: fast jade ticks over a soft rattle (loop)."""
    name = "sfx_bigwin_count"
    r = rng_for(name)
    n = nsamp(2.0)
    buf = np.zeros(n + N(1.0))
    kerns = [ping(f, (1.0, 2.43), (1.0, 0.3), (0.018, 0.008), 0.07, r) for f in (4600, 5200, 4900, 5500)]
    times = np.arange(32) / 16.0 + r.normal(0, 0.002, 32)
    amps = np.where(np.arange(32) % 4 == 0, 1.0, 0.7) * r.lognormal(0, 0.12, 32)
    buf[:n] += scatter(n, times, amps, kerns, r, circular=True)
    buf[:n] += 0.15 * rattle(n, r, [(k * 0.25, 0.25, 0.04) for k in range(8)], circular=True)
    y = finish_loop(buf, n, room="court", wet=0.12)
    return fit(y, LEVELS[name], -1.5, circular=True)


def s_bigwin_end() -> np.ndarray:
    s = Shot("sfx_bigwin_end")
    r = s.r
    s.put(skin_drum(64.0, r, stroke="bass", dur=1.2), 0.0, 0.75)
    s.put(slit_drum(hz(60), r, dur=1.0, hard=0.6), 0.0, 0.45)
    s.put(slit_drum(hz(55), r, dur=1.0, hard=0.6), 0.1, 0.45)
    s.put(conch(hz(60), 0.35, r, bend=-80, release=0.35), 0.0, 0.4)
    s.put(ankle_bells(N(1.4), r, [(0.0, 0.7)]), 0.0, 0.32)
    s.put(beads(N(1.6), r, bead_run(r, 0.0, 18, 0.8)), 0.0, 0.3)
    s.put(jade(2600, r, dur=1.0, ring=1.2), 0.0, 0.3)
    return s.done("court", 0.3, taper=0.25)


def s_button() -> np.ndarray:
    s = Shot("sfx_button")
    r = s.r
    s.put(stone_knock(r, f=1900, size=0.8, dur=0.08, bright=0.5), 0.0, 1.0)
    return s.done("court", 0.04, taper=0.03)


def s_buy_hover() -> np.ndarray:
    s = Shot("sfx_buy_hover")
    r = s.r
    s.put(jade(2900, r, dur=0.18, hard=0.5, ring=0.35), 0.0, 1.0)
    return s.done("court", 0.06, taper=0.04)


def s_buy_confirm() -> np.ndarray:
    s = Shot("sfx_buy_confirm")
    r = s.r
    s.put(stone_knock(r, f=560, size=1.8, dur=0.35, bright=0.6), 0.0, 0.6)
    s.put(slit_drum(hz(55), r, dur=0.7, hard=0.5), 0.0, 0.5)
    s.put(skin_drum(70.0, r, stroke="mute", dur=0.5), 0.0, 0.4)
    s.put(beads(N(0.8), r, bead_run(r, 0.04, 6, 0.25)), 0.0, 0.3)
    return s.done("court", 0.18, taper=0.1)


def s_entry_reveal() -> np.ndarray:
    s = Shot("sfx_entry_reveal")
    r = s.r
    s.put(sun_glint(0.9, r, f0=500, f1=2400, rise=0.12, tail=0.3, attack=0.004, air=0.35), 0.0, 0.5)
    s.put(whoosh(0.85, r, f0=400, f1=2200, peak=0.3, flutter=14.0), 0.0, 0.5)
    s.put(slit_drum(hz(55), r, dur=0.7, hard=0.4), 0.0, 0.35)
    s.put(beads(N(0.8), r, bead_run(r, 0.1, 6, 0.3)), 0.0, 0.2)
    return s.done("summit", 0.25, taper=0.12)


def s_menu(open_: bool) -> np.ndarray:
    s = Shot("sfx_menu_open" if open_ else "sfx_menu_close")
    r = s.r
    if open_:
        s.put(whoosh(0.25, r, f0=800, f1=2600, peak=0.4, flutter=0.0, depth=0.0), 0.0, 0.6)
        s.put(jade(3300, r, dur=0.2, hard=0.5, ring=0.35), 0.0, 0.3)
    else:
        s.put(whoosh(0.32, r, f0=2400, f1=700, peak=0.35, flutter=0.0, depth=0.0), 0.0, 0.6)
        s.put(stone_knock(r, f=1500, size=0.9, dur=0.1, bright=0.4), 0.16, 0.35)
    return s.done("court", 0.08, taper=0.05)


def s_quake(top: bool) -> np.ndarray:
    """x100+ gem: the ground rumbles under the shaking board (x250+: an aftershock)."""
    s = Shot("sfx_quake_top" if top else "sfx_quake")
    r = s.r
    s.put(rumble(1.5, r, f=38.0, attack=0.03, tau=0.45, debris=1.0), 0.0, 0.8)
    s.put(skin_drum(56.0, r, stroke="bass", dur=1.2), 0.0, 0.45)
    s.put(scrape(1.0, r, f0=150, f1=110, rate0=30, rate1=12, grit=0.4, env=np.exp(-T(N(1.0)) / 0.4)), 0.02, 0.25)
    if top:
        s.put(rumble(1.2, r, f=34.0, attack=0.06, tau=0.4, debris=0.8), 0.95, 0.55)
        s.put(stone_knock(r, f=480, size=2.2, dur=0.4), 0.95, 0.35)
    return s.done("court", 0.18, taper=0.2)


# ── voices: the 24 wordless lines ───────────────────────────────────────────

def _sy(t, d, v, p0, p1=None, a=1.0, **kw):
    return dict(t=t, d=d, v=v, p=(hz(p0), hz(p1 if p1 is not None else p0)), a=a, **kw)


VO_LINES = {
    # the sun priest (adult male, low and steady): G2=43 C3=48 Eb3=51 F3=53 G3=55
    "vo_king_cast_1": ("priest", [_sy(0.0, 0.62, "o", 48, h=0.07, swell=0.2), _sy(0.8, 0.6, "a", 43, rel=0.3)]),
    "vo_king_cast_2": ("priest", [_sy(0.0, 0.2, "a", 51, h=0.06, accent=0.8), _sy(0.36, 0.95, "om", 48, rel=0.35)]),
    "vo_king_cast_3": ("priest", [_sy(0.0, 0.55, "o", 43, att=0.08), _sy(0.62, 0.7, "e", 48, rel=0.3)]),
    "vo_king_cast_4": ("priest", [_sy(0.0, 0.2, "a", 48, accent=0.5), _sy(0.28, 0.26, "io", 51, att=0.03),
                                  _sy(0.64, 0.95, "o", 48, h=0.07, rel=0.35)]),
    "vo_king_cast_5": ("priest", [_sy(0.0, 0.26, "e", 48, accent=0.5), _sy(0.34, 1.05, "io", 43, 48, rel=0.35)]),
    "vo_king_cast_top": ("priest", [_sy(0.0, 0.95, "o", 43, 48, h=0.08, swell=0.5, att=0.15),
                                    _sy(1.02, 1.0, "a", 48, 51, accent=0.9, rel=0.4)]),
    "vo_fg_in_1": ("priest", [_sy(0.0, 1.45, "uo", 48, 53, h=0.08, swell=0.6, att=0.2, rel=0.35)]),
    "vo_fg_in_2": ("priest", [_sy(0.0, 0.26, "a", 53, h=0.07, accent=0.9), _sy(0.36, 1.35, "o", 48, rel=0.4)]),
    "vo_fg_in_3": ("priest", [_sy(0.0, 0.36, "a", 48), _sy(0.42, 0.4, "o", 51), _sy(0.9, 0.62, "a", 55, accent=0.4, rel=0.3)]),
    # the feathered-serpent priestess (adult female, clear and strong): G3=55 C4=60 D4=62 Eb4=63 F4=65
    "vo_princess_cast_1": ("priestess", [_sy(0.0, 0.62, "a", 60, 62, h=0.06), _sy(0.72, 0.68, "e", 55, rel=0.3)]),
    "vo_princess_cast_2": ("priestess", [_sy(0.0, 0.24, "ia", 63, accent=0.8), _sy(0.36, 1.1, "a", 60, rel=0.35)]),
    "vo_princess_cast_3": ("priestess", [_sy(0.0, 0.55, "o", 55, att=0.07), _sy(0.62, 0.72, "a", 60, rel=0.3)]),
    "vo_princess_cast_4": ("priestess", [_sy(0.0, 0.2, "e", 60), _sy(0.26, 0.26, "ia", 63, accent=0.5),
                                         _sy(0.6, 1.05, "a", 60, h=0.06, rel=0.35)]),
    "vo_princess_cast_5": ("priestess", [_sy(0.0, 0.22, "a", 60, h=0.05), _sy(0.28, 0.22, "a", 63, h=0.05),
                                         _sy(0.62, 0.9, "a", 60, 55, rel=0.35)]),
    "vo_princess_cast_top": ("priestess", [_sy(0.0, 0.95, "a", 55, 60, h=0.06, swell=0.5, att=0.15),
                                           _sy(1.04, 1.0, "ia", 63, 65, accent=0.9, rel=0.4)]),
    "vo_fg_end_1": ("priestess", [_sy(0.0, 0.36, "m", 60, att=0.08), _sy(0.42, 1.1, "a", 60, 55, rel=0.4)]),
    "vo_fg_end_2": ("priestess", [_sy(0.0, 0.46, "o", 63, h=0.06), _sy(0.58, 1.05, "u", 60, rel=0.4)]),
    "vo_fg_end_big_1": ("priestess", [_sy(0.0, 0.52, "ia", 65, accent=0.9), _sy(0.66, 0.95, "a", 63, 60, h=0.05, rel=0.4)]),
    "vo_fg_end_big_2": ("priestess", [_sy(0.0, 0.22, "a", 63, accent=0.7), _sy(0.28, 0.28, "ia", 65, accent=0.5),
                                      _sy(0.68, 0.85, "o", 63, h=0.06, rel=0.35)]),
}
# big-win calls: priest and priestess together, a key up and more voices each tier
BIGWIN_CALLS = {
    1: ([_sy(0.0, 0.32, "o", 48, h=0.06, accent=0.8), _sy(0.44, 0.75, "o", 48, rel=0.35)],
        [("priest", 0, 1.0, 0.0), ("priestess", 12, 0.7, 0.01)]),
    2: ([_sy(0.0, 0.3, "e", 50, h=0.06, accent=0.8), _sy(0.38, 0.95, "a", 50, rel=0.35)],
        [("priest", 0, 1.0, 0.0), ("priestess", 12, 0.75, 0.01), ("priest", 7, 0.5, 0.015)]),
    3: ([_sy(0.0, 0.34, "a", 51, h=0.06, accent=0.8), _sy(0.44, 1.15, "o", 51, 55, rel=0.4)],
        [("priest", 0, 1.0, 0.0), ("priestess", 12, 0.8, 0.01), ("priest", 7, 0.55, 0.015), ("priestess", 7, 0.5, 0.02)]),
    4: ([_sy(0.0, 0.85, "a", 53, h=0.07, swell=0.4, att=0.12), _sy(0.95, 0.95, "ia", 53, 57, accent=0.9, rel=0.4)],
        [("priest", 0, 1.0, 0.0), ("priestess", 12, 0.8, 0.01), ("priest", 7, 0.55, 0.015), ("priestess", 7, 0.5, 0.02),
         ("priest", -12, 0.4, 0.008)]),
    5: ([_sy(0.0, 0.85, "a", 55, h=0.07, swell=0.5, att=0.12), _sy(0.95, 0.4, "ia", 55, 60, accent=0.9),
         _sy(1.45, 0.72, "o", 60, h=0.06, accent=0.6, rel=0.35)],
        [("priest", 0, 1.0, 0.0), ("priestess", 12, 0.85, 0.01), ("priest", 7, 0.6, 0.015), ("priestess", 7, 0.55, 0.02),
         ("priest", -12, 0.45, 0.008), ("priestess", 0, 0.5, 0.025)]),
}


def v_line(name: str) -> np.ndarray:
    r = rng_for(name)
    dur = SPEC[name][0]
    n = nsamp(dur)
    if name.startswith("vo_bigwin_"):
        tier = int(name[-1])
        syls, voices = BIGWIN_CALLS[tier]
        if VOICE_MODE == "chant":
            y = chorus(dur, syls, r, voices)
        else:
            y = call_line(dur, syls, r, tier)
        y = finish(y, n, room="court", wet=0.3, lo_cut=60.0, hi_cut=11000.0, taper=0.15)
        return y
    who, syls = VO_LINES[name]
    if VOICE_MODE == "chant":
        y = sing(who, dur, syls, r)
    else:
        y = call_line(dur, syls, r, 0 if who == "priest" else 1)
    room = "summit" if who == "priest" else "sanctum"
    return finish(y, n, room=room, wet=0.22, lo_cut=60.0, hi_cut=11000.0, taper=0.15)


def call_line(dur: float, syls: list[dict], r, kind: int) -> np.ndarray:
    """Instrumental stand-in for a voice line: the same syllables played on conch (priest) or ocarina."""
    out = np.zeros(N(dur) + N(1.0))
    for s in syls:
        f = s["p"][0]
        if kind == 0:
            sig = conch(f * 2, s["d"], r, bend=-120, release=0.3)
        else:
            sig = ocarina(f * 2, s["d"], r, attack=0.04, release=0.3, vib=14.0)
        put(out, sig, s["t"], s.get("a", 1.0))
        put(out, skin_drum(70.0, r, stroke="tone", dur=0.6), s["t"], 0.3)
    return out[: N(dur)]


# ── build ────────────────────────────────────────────────────────────────────

BUILDERS = {
    "bgm_main": bgm_main, "bgm_free": bgm_free, "bgm_fg_wait": bgm_fg_wait,
    "amb_sea": ambience_summit, "amb_hall": ambience_sanctum,
    "jng_fg_intro": s_jng_intro, "jng_fg_outro": s_jng_outro,
    "sfx_bigwin_count": s_bigwin_count, "sfx_bigwin_end": s_bigwin_end,
    "sfx_fg_retrigger": s_fg_retrigger, "sfx_gate_tease": s_gate_tease, "sfx_ready": s_ready,
    "sfx_transform": s_transform, "sfx_board_out": s_board_out, "sfx_button": s_button,
    "sfx_buy_confirm": s_buy_confirm, "sfx_buy_hover": s_buy_hover, "sfx_cast_king": s_cast_king,
    "sfx_cast_princess": s_cast_princess, "sfx_entry_reveal": s_entry_reveal, "sfx_gate_land": s_gate_land,
    "sfx_gate_win": s_gate_win, "sfx_menu_open": lambda: s_menu(True), "sfx_menu_close": lambda: s_menu(False),
    "sfx_pearl_add": lambda: s_pearl_add(False), "sfx_pearl_add_top": lambda: s_pearl_add(True),
    "sfx_pearl_fly": s_pearl_fly, "sfx_pearl_show": lambda: s_pearl_show(False),
    "sfx_pearl_show_top": lambda: s_pearl_show(True), "sfx_portal": s_portal,
    "sfx_quake": lambda: s_quake(False), "sfx_quake_top": lambda: s_quake(True),
    "sfx_reel_stop": s_reel_stop, "sfx_refill": s_refill, "sfx_spin_press": s_spin_press, "sfx_strike": s_strike,
    "sfx_total_fly": s_total_fly, "sfx_total_up": s_total_up, "sfx_win_multiply": lambda: s_win_multiply(False),
    "sfx_win_multiply_fg": lambda: s_win_multiply(True),
}
for _i in range(1, 6):
    BUILDERS[f"sfx_score_{_i}"] = (lambda i=_i: s_score(i, False))
    BUILDERS[f"sfx_fgscore_{_i}"] = (lambda i=_i: s_score(i, True))
    BUILDERS[f"sfx_blast_{_i}"] = (lambda i=_i: s_blast(i))
    BUILDERS[f"sfx_bigwin_start_{_i}"] = (lambda i=_i: s_bigwin_start(i))
    BUILDERS[f"sfx_bigwin_loop_{_i}"] = (lambda i=_i: bigwin_loop(i))
for _k in list(SPEC):
    if _k.startswith("vo_"):
        BUILDERS[_k] = (lambda k=_k: v_line(k))
for _i, _k in enumerate("sml"):
    BUILDERS[f"sfx_pearl_lit_{_k}"] = (lambda i=_i: s_pearl_lit(i))
assert set(BUILDERS) == set(SPEC), sorted(set(SPEC) ^ set(BUILDERS))


# dB of peak limiting a cue may take to reach its loudness; past that its target comes down.
# One-shots' peaks are a few ms of click (2 ms limiter); loops and voices are limited gently.
MAX_GR = {"shot": 6.0, "loop": 3.0, "voice": 3.0}


def kind_of(name: str) -> str:
    return "voice" if name.startswith("vo_") else "loop" if SPEC[name][2] else "shot"


def ceiling_of(name: str) -> float:
    return -1.5 if SPEC[name][2] or name.startswith("vo_") else -1.0


def ladder_of(name: str):
    for lname, (members, first, step) in LADDERS.items():
        if name in members:
            return lname, members, first, step
    return None


def targets(built: dict[str, np.ndarray]) -> dict[str, float]:
    """Loudness per cue. A cue whose crest factor would need more than MAX_GR of limiting at its nominal
    level comes down; a ladder comes down AS A WHOLE (one offset), so its ramp is never squeezed."""
    out: dict[str, float] = {}
    cap = {k: ceiling_of(k) - crest_db(y) + MAX_GR[kind_of(k)] for k, y in built.items()}
    for name in built:
        lad = ladder_of(name)
        if lad:
            _, members, first, step = lad
            nominal = {m: first + step * i for i, m in enumerate(members)}
            off = min(0.0, min(cap[m] - nominal[m] for m in members))
            out[name] = nominal[name] + off
        elif name.startswith("vo_"):
            out[name] = min(VOICE_LUFS, cap[name])
        elif SPEC[name][2]:
            out[name] = loudness(built[name])[0]  # loops are levelled inside their builder
        else:
            out[name] = min(LEVELS[name], cap[name])
    return out


def nominal_target(name: str) -> float:
    lad = ladder_of(name)
    if lad:
        return lad[2] + lad[3] * lad[1].index(name)
    if name.startswith("vo_"):
        return VOICE_LUFS
    return LEVELS.get(name, 0.0) if not SPEC[name][2] else 0.0


def level(name: str, y: np.ndarray, target: float) -> np.ndarray:
    if SPEC[name][2] and not ladder_of(name):
        return y
    return fit(y, target, ceiling_of(name), circular=SPEC[name][2], window=0.002 if kind_of(name) == "shot" else 0.008)


# ── encoding ─────────────────────────────────────────────────────────────────

_CV2 = Path("/Applications/anaconda3/lib/python3.9/site-packages/cv2/.dylibs")


class _Page(C.Structure):
    _fields_ = [("header", C.POINTER(C.c_ubyte)), ("header_len", C.c_long),
                ("body", C.POINTER(C.c_ubyte)), ("body_len", C.c_long)]


class _Packet(C.Structure):
    _fields_ = [("packet", C.POINTER(C.c_ubyte)), ("bytes", C.c_long), ("b_o_s", C.c_long),
                ("e_o_s", C.c_long), ("granulepos", C.c_int64), ("packetno", C.c_int64)]


@lru_cache(maxsize=None)
def _vorbis():
    ogg = C.CDLL(str(_CV2 / "libogg.0.dylib"), mode=C.RTLD_GLOBAL)
    vb = C.CDLL(str(_CV2 / "libvorbis.0.dylib"), mode=C.RTLD_GLOBAL)
    ve = C.CDLL(str(_CV2 / "libvorbisenc.2.dylib"), mode=C.RTLD_GLOBAL)
    vb.vorbis_analysis_buffer.restype = C.POINTER(C.POINTER(C.c_float))
    vb.vorbis_analysis_buffer.argtypes = [C.c_void_p, C.c_int]
    vb.vorbis_synthesis_pcmout.argtypes = [C.c_void_p, C.POINTER(C.POINTER(C.POINTER(C.c_float)))]
    vb.vorbis_version_string.restype = C.c_char_p
    ve.vorbis_encode_init.argtypes = [C.c_void_p, C.c_long, C.c_long, C.c_long, C.c_long, C.c_long]
    return ogg, vb, ve


def vorbis_version() -> str:
    return _vorbis()[1].vorbis_version_string().decode()


def ogg_encode(x: np.ndarray, kbps: int, serial: int) -> bytes:
    """Ogg Vorbis, managed nominal bitrate (ABR), via libvorbis."""
    ogg, vb, ve = _vorbis()
    x = np.asarray(x, dtype=np.float32)
    if x.ndim == 1:
        x = x[:, None]
    ch = x.shape[1]
    vi, vc, vd, blk, os_ = (C.create_string_buffer(8192) for _ in range(5))
    og, op, h1, h2, h3 = _Page(), _Packet(), _Packet(), _Packet(), _Packet()
    vb.vorbis_info_init(vi)
    assert ve.vorbis_encode_init(vi, ch, SR, -1, kbps * 1000, -1) == 0
    vb.vorbis_comment_init(vc)
    vb.vorbis_analysis_init(vd, vi)
    vb.vorbis_block_init(vd, blk)
    ogg.ogg_stream_init(os_, C.c_int(serial & 0x7FFFFFFF))
    vb.vorbis_analysis_headerout(vd, vc, C.byref(h1), C.byref(h2), C.byref(h3))
    for h in (h1, h2, h3):
        ogg.ogg_stream_packetin(os_, C.byref(h))
    out = bytearray()

    def page():
        out.extend(C.string_at(og.header, og.header_len))
        out.extend(C.string_at(og.body, og.body_len))

    while ogg.ogg_stream_flush(os_, C.byref(og)):
        page()
    pos, eos, ended = 0, False, False
    while not eos:
        if pos >= len(x):
            if ended:
                while ogg.ogg_stream_flush(os_, C.byref(og)):
                    page()
                break
            vb.vorbis_analysis_wrote(vd, 0)
            ended = True
        else:
            k = min(1024, len(x) - pos)
            buf = vb.vorbis_analysis_buffer(vd, k)
            for c in range(ch):
                col = np.ascontiguousarray(x[pos:pos + k, c])
                C.memmove(buf[c], col.ctypes.data, k * 4)
            vb.vorbis_analysis_wrote(vd, k)
            pos += k
        while vb.vorbis_analysis_blockout(vd, blk) == 1:
            vb.vorbis_analysis(blk, None)
            vb.vorbis_bitrate_addblock(blk)
            while vb.vorbis_bitrate_flushpacket(vd, C.byref(op)):
                ogg.ogg_stream_packetin(os_, C.byref(op))
                while not eos:
                    if ogg.ogg_stream_pageout(os_, C.byref(og)) == 0:
                        break
                    page()
                    if ogg.ogg_page_eos(C.byref(og)):
                        eos = True
    ogg.ogg_stream_clear(os_)
    vb.vorbis_block_clear(blk)
    vb.vorbis_dsp_clear(vd)
    vb.vorbis_comment_clear(vc)
    vb.vorbis_info_clear(vi)
    return bytes(out)


def ogg_decode(data: bytes) -> tuple[np.ndarray, int]:
    """Decode an Ogg Vorbis file to float32 [n, ch] (trimmed to the final granule position)."""
    _, vb, _ = _vorbis()
    pkts = []
    off, cur = 0, bytearray()
    while off < len(data):
        assert data[off:off + 4] == b"OggS", off
        htype = data[off + 5]
        gran = struct.unpack_from("<q", data, off + 6)[0]
        nseg = data[off + 26]
        segs = data[off + 27: off + 27 + nseg]
        p = off + 27 + nseg
        done = []
        for sz in segs:
            cur.extend(data[p:p + sz])
            p += sz
            if sz < 255:
                done.append(bytes(cur))
                cur = bytearray()
        for i, pk in enumerate(done):
            last = i == len(done) - 1
            pkts.append((pk, gran if last else -1, bool(htype & 4) and last))
        off = p
    vi, vc, vd, blk = (C.create_string_buffer(8192) for _ in range(4))
    vb.vorbis_info_init(vi)
    vb.vorbis_comment_init(vc)
    keep = []

    def packet(i, pk, gran, last):
        b = (C.c_ubyte * len(pk)).from_buffer_copy(pk)
        keep.append(b)
        op = _Packet()
        op.packet = C.cast(b, C.POINTER(C.c_ubyte))
        op.bytes, op.b_o_s, op.e_o_s, op.granulepos, op.packetno = len(pk), int(i == 0), int(last), gran, i
        return op

    for i in range(3):
        assert vb.vorbis_synthesis_headerin(vi, vc, C.byref(packet(i, *pkts[i]))) == 0
    ch = struct.unpack_from("<i", vi.raw, 4)[0]
    rate = struct.unpack_from("<q", vi.raw, 8)[0]
    vb.vorbis_synthesis_init(vd, vi)
    vb.vorbis_block_init(vd, blk)
    pcm = C.POINTER(C.POINTER(C.c_float))()
    chunks, last_gran = [], -1
    for i in range(3, len(pkts)):
        pk, gran, last = pkts[i]
        if gran >= 0:
            last_gran = gran
        if vb.vorbis_synthesis(blk, C.byref(packet(i, pk, gran, last))) == 0:
            vb.vorbis_synthesis_blockin(vd, blk)
        while True:
            k = vb.vorbis_synthesis_pcmout(vd, C.byref(pcm))
            if k <= 0:
                break
            a = np.empty((k, ch), np.float32)
            for c in range(ch):
                a[:, c] = np.ctypeslib.as_array(pcm[c], shape=(k,))
            chunks.append(a)
            vb.vorbis_synthesis_read(vd, k)
        keep.clear()
    vb.vorbis_block_clear(blk)
    vb.vorbis_dsp_clear(vd)
    vb.vorbis_comment_clear(vc)
    vb.vorbis_info_clear(vi)
    y = np.concatenate(chunks) if chunks else np.zeros((0, ch), np.float32)
    if 0 <= last_gran < len(y):
        y = y[:last_gran]
    return y, int(rate)


def write(name: str, y: np.ndarray) -> Path:
    secs, ch, loop, kbps = SPEC[name]
    n = nsamp(secs)
    y = np.asarray(y, dtype=np.float64)
    if ch == 1 and y.ndim == 2:
        y = y[:, 0]
    if ch == 2 and y.ndim == 1:
        y = haas(y, 7.0)
    assert len(y) == n, (name, len(y), n)
    assert np.abs(y).max() < 0.95, (name, float(np.abs(y).max()))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / (name + ext_of(name))
    if kbps:
        path.write_bytes(ogg_encode(y, kbps, zlib.crc32(name.encode())))
    else:
        wavfile.write(path, SR, np.int16(np.round(np.clip(y, -1, 1) * 32767)))
    return path


def read(name: str) -> tuple[np.ndarray, int]:
    path = OUT / (name + ext_of(name))
    if path.suffix == ".wav":
        sr, a = wavfile.read(path)
        y = a.astype(np.float64) / 32768.0
        return (y if y.ndim == 2 else y[:, None]), sr
    y, sr = ogg_decode(path.read_bytes())
    return y.astype(np.float64), sr


# ── validation ───────────────────────────────────────────────────────────────

def measure(name: str) -> dict:
    path = OUT / (name + ext_of(name))
    data = path.read_bytes()
    y, sr = read(name)
    x = y[:, 0]
    secs, ch, loop, kbps = SPEC[name]
    integ, mmax = loudness(x)
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    fr = np.fft.rfftfreq(len(x), 1 / sr)
    loud = np.nonzero(np.abs(x) > 16 / 32768)[0]
    m = {
        "file": path.name, "bytes": len(data), "md5": hashlib.md5(data).hexdigest(),
        "rate": sr, "channels": y.shape[1], "samples": len(y), "seconds": round(len(y) / sr, 4),
        "target_seconds": secs, "loop": loop, "codec": "vorbis" if kbps else "pcm16",
        "peak_dbfs": round(20 * np.log10(np.abs(y).max() + 1e-12), 2),
        "rms_l_db": round(20 * np.log10(rms(x)), 2), "lufs_l": round(integ, 2), "mmax_l": round(mmax, 2),
        "centroid_l_hz": round(float((spec * fr).sum() / (spec.sum() + 1e-12))),
        "onset_ms": round(loud[0] / sr * 1000, 2) if len(loud) else None,
        "tail10ms_dbfs": round(20 * np.log10(np.abs(y[-N(0.01):]).max() + 1e-12), 1),
        # level 60-120 ms before the end, relative to the peak: a sound cut short shows up here
        "pre_end_rel_db": round(20 * np.log10(rms(x[-N(0.12):-N(0.06)]) / (np.abs(x).max() + 1e-12)), 1),
    }
    if loop:
        # a step at the seam shows as a spike in the second difference (the error of predicting the
        # next sample from the last two) against the same measure in the 30 ms either side
        k = N(0.03)
        xc = np.concatenate([x[-k:], x[:k]])
        d2 = np.abs(xc[2:] - 2 * xc[1:-1] + xc[:-2])
        near = np.ones(len(d2), bool)
        near[k - 4: k + 2] = False
        m["seam_d2_ratio"] = round(float(d2[[k - 2, k - 1]].max() / (np.percentile(d2[near], 99.5) + 1e-12)), 3)
        m["seam_jump"] = round(float(abs(x[0] - x[-1])), 5)
        h = circ(lambda z: hp(z, 6000, 4), x, 0.2)
        w = N(0.002)
        e_seam = float(np.mean(np.concatenate([h[-w:], h[:w]]) ** 2))
        k = N(0.004)
        blocks = (h[: len(h) // k * k] ** 2).reshape(-1, k).mean(axis=1)
        m["seam_hf_vs_p99"] = round(e_seam / (float(np.percentile(blocks, 99)) + 1e-20), 3)
    return m


def validate() -> dict:
    """Measure every shipped file as decoded (what the browser gets) and check it."""
    WORK.mkdir(parents=True, exist_ok=True)
    vpath = WORK / "validation.json"
    files = {name: measure(name) for name in sorted(SPEC) if (OUT / (name + ext_of(name))).exists()}
    problems = []
    for name, m in files.items():
        secs = SPEC[name][0]
        if abs(m["seconds"] - secs) > 0.01 * secs + 0.001:
            problems.append(f"{name}: {m['seconds']} s vs {secs}")
        if m["peak_dbfs"] > -0.5:
            problems.append(f"{name}: peak {m['peak_dbfs']} dBFS")
        if not m["loop"]:
            if m["onset_ms"] is None or m["onset_ms"] > 5:
                problems.append(f"{name}: onset {m['onset_ms']} ms")
            if m["tail10ms_dbfs"] > -45:
                problems.append(f"{name}: tail {m['tail10ms_dbfs']} dBFS")
            if m["pre_end_rel_db"] > -30 and m["seconds"] > 0.3:
                problems.append(f"{name}: still {m['pre_end_rel_db']} dB re peak 0.1 s before the end")
        else:
            if m["seam_d2_ratio"] > 3.0:
                problems.append(f"{name}: step at the loop seam ({m['seam_d2_ratio']}x the local curvature)")
            if m["seam_hf_vs_p99"] > 1.0:
                problems.append(f"{name}: high-frequency burst at the seam ({m['seam_hf_vs_p99']})")
    ramps = {}
    for lname, (members, first, step) in LADDERS.items():
        if all(k in files for k in members):
            rows = [{k: files[n][k] for k in ("lufs_l", "mmax_l", "rms_l_db", "centroid_l_hz")} | {"name": n} for n in members]
            ramps[lname] = rows
            for a, b in zip(rows, rows[1:]):
                if b["lufs_l"] < a["lufs_l"] + 0.3:
                    problems.append(f"ramp {lname}: {b['name']} {b['lufs_l']} LUFS not above {a['name']} {a['lufs_l']}")
    report = {
        "generator": "design/generate_obsidian_sun_audio.py", "voice_mode": VOICE_MODE,
        "encoder": f"libvorbis via ctypes ({vorbis_version()}), cv2/.dylibs", "measured_on": "channel 0 (left)",
        "files": files, "ramps": ramps, "problems": problems,
    }
    vpath.write_text(json.dumps(report, indent=1, ensure_ascii=False))
    return report


# ── preview ──────────────────────────────────────────────────────────────────

PREVIEW_ORDER = [
    ("sfx_entry_reveal", 1, "loading done, START"), ("bgm_main", 1, "base-game music (loop, once)"),
    ("amb_sea", 1, "base-game ambience (loop, once; plays at 1/3 under the music)"),
    ("sfx_button", 1, ""), ("sfx_menu_open", 1, ""), ("sfx_menu_close", 1, ""), ("sfx_buy_hover", 1, ""), ("sfx_buy_confirm", 1, ""),
    ("sfx_spin_press", 1, "SPIN"), ("sfx_board_out", 1, "old board drops"), ("sfx_cast_king", 1, "priest casts (gems on board)"),
    *[(f"vo_king_cast_{i}", 1, "") for i in range(1, 6)], ("vo_king_cast_top", 1, "x250+ gem on board"),
    ("sfx_reel_stop", 1, "one reel lands (game repitches 0.92-1.3)"),
    ("sfx_pearl_show", 1, "gem appears"), ("sfx_pearl_show_top", 1, "x250+ gem appears"), ("sfx_strike", 1, "sun ray strikes"),
    ("sfx_pearl_lit_s", 1, "x2-14 lights"), ("sfx_pearl_lit_m", 1, "x15-99"), ("sfx_pearl_lit_l", 1, "x100+"),
    ("sfx_quake", 1, "x100+ board shake"), ("sfx_quake_top", 1, "x250+ board shake"),
    *[(f"sfx_score_{i}", 1, f"win frame, link {i}") for i in range(1, 6)],
    *[(f"sfx_blast_{i}", 1, f"burst, link {i}") for i in range(1, 6)],
    ("sfx_refill", 1, "refill"), ("sfx_pearl_fly", 1, "gem value flies"), ("sfx_pearl_add", 1, "value lands"),
    ("sfx_pearl_add_top", 1, "x250+ lands"), ("sfx_win_multiply", 1, "win x multiplier = paid"),
    *[x for i in range(1, 6) for x in ((f"sfx_bigwin_start_{i}", 1, f"big-win tier {i} starts"),
                                        (f"vo_bigwin_{i}", 1, ""), (f"sfx_bigwin_loop_{i}", 2, "tier loop, twice to hear the seam"))],
    ("sfx_bigwin_count", 2, "count-up loop, twice"), ("sfx_bigwin_end", 1, "count reaches the total"),
    ("sfx_gate_land", 1, "sun stone lands (game repitches 1-1.26)"), ("sfx_gate_tease", 3, "waiting on the 4th (loop, three times)"),
    ("sfx_gate_win", 1, "sun stones pay"), ("jng_fg_intro", 1, "free-spins plaque"), ("sfx_ready", 1, "priest winds up"),
    ("bgm_fg_wait", 1, "plaque bed (loop, once)"), ("sfx_transform", 1, "transformation"),
    *[(f"vo_fg_in_{i}", 1, "") for i in range(1, 4)], ("sfx_portal", 1, "sun gate (peak at 1.5 s)"),
    ("bgm_free", 1, "free-spins music (loop, once)"), ("amb_hall", 1, "free-spins ambience (loop, once)"),
    ("sfx_cast_princess", 1, "priestess casts"), *[(f"vo_princess_cast_{i}", 1, "") for i in range(1, 6)],
    ("vo_princess_cast_top", 1, "x250+ gem on board"),
    *[(f"sfx_fgscore_{i}", 1, f"free-spins win frame, link {i}") for i in range(1, 6)],
    ("sfx_total_fly", 1, "TOTAL flies in"), ("sfx_total_up", 1, "badge takes the new total"),
    ("sfx_win_multiply_fg", 1, "free-spins win x multiplier"), ("sfx_fg_retrigger", 1, "+5 spins"),
    ("jng_fg_outro", 1, "free spins over"), ("vo_fg_end_1", 1, ""), ("vo_fg_end_2", 1, ""),
    ("vo_fg_end_big_1", 1, "free spins won 50x+"), ("vo_fg_end_big_2", 1, ""),
]


def build_preview() -> None:
    assert sorted(n for n, _, _ in PREVIEW_ORDER) == sorted(SPEC), sorted(set(SPEC) ^ {n for n, _, _ in PREVIEW_ORDER})
    WORK.mkdir(parents=True, exist_ok=True)
    gap = np.zeros((N(1.0), 2), np.int16)
    sheet = ["Obsidian Sun audio preview 2026-11-14 - every shipped file once, in game order, 1 s apart.",
             "Levels are the files' own (no game mix). Start times in m:ss.ss.", ""]
    t = 0.0
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = Path(tmp) / "preview.wav"
        with wave.open(str(wav_path), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            for name, times, note in PREVIEW_ORDER:
                y, _ = read(name)
                if y.shape[1] == 1:
                    y = np.repeat(y, 2, axis=1)
                y = np.tile(y, (times, 1))
                sheet.append(f"{int(t // 60)}:{t % 60:05.2f}  {name + ext_of(name):28s} {SPEC[name][0]:6.2f} s{'  x' + str(times) if times > 1 else ''}"
                             f"{'  - ' + note if note else ''}")
                w.writeframes(np.int16(np.round(np.clip(y, -1, 1) * 32767)).tobytes())
                w.writeframes(gap.tobytes())
                t += len(y) / SR + 1.0
        dst = WORK / "preview_1114.m4a"
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "128000", str(wav_path), str(dst)], check=True)
    (WORK / "preview_1114.txt").write_text("\n".join(sheet) + f"\n\ntotal {int(t // 60)}:{t % 60:05.2f}\n", encoding="utf-8")
    print(f"  preview {dst}  {t / 60:.1f} min")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--no-preview", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    names = [n for n in args.only.split(",") if n] or list(SPEC)
    for n in names:
        assert n in SPEC, n
    if not args.check and OUT.resolve() == (ROOT / "static/assets/audio/dragon").resolve() \
            and os.environ.get("OBSIDIAN_AUDIO_ALLOW_SYNTH") != "1":
        raise SystemExit("The game ships the recorded Fishnet Fatale set (see the docstring): rebuild it with "
                         "new-games/fishnet-fatale/audio/tools/build_fishnet.py + install_final.py, "
                         "or set OBSIDIAN_AUDIO_ALLOW_SYNTH=1 to overwrite it with the synthetic set.")
    if not args.check:
        todo = list(dict.fromkeys(m for n in names for m in (ladder_of(n)[1] if ladder_of(n) else [n])))
        built = {}
        for name in todo:
            built[name] = BUILDERS[name]()
        tg = targets(built)
        for name in todo:
            y = level(name, built.pop(name), tg[name])
            p = write(name, y)
            note = "" if (SPEC[name][2] and not ladder_of(name)) or abs(tg[name] - nominal_target(name)) < 0.05 \
                else f"  (target {tg[name]:.1f}, nominal {nominal_target(name):.1f})"
            print(f"  {p.name:28s} {SPEC[name][0]:6.2f} s  {p.stat().st_size // 1024:5d} KB{note}", flush=True)
    rep = validate()
    for lname, rows in rep["ramps"].items():
        print(f"  ramp {lname:13s} " + "  ".join(f"{r['lufs_l']:6.1f}" for r in rows) + "  LUFS")
    print("  problems:", rep["problems"] or "none")
    if not args.no_preview and not args.only and not args.check:
        build_preview()


if __name__ == "__main__":
    main()
