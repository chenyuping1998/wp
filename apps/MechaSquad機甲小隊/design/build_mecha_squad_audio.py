"""Mecha Squad's own sound pack (MECHASQUAD_音效需求單.md): a 1970s giant-robot theme song played by a chip and a band.

CC0 recordings and single Lumina renders (wp/library/sounds) are resampled, filtered and layered with synthesised parts.

  bgm_base     A major 116 bpm, 32 bars: the hangar; chip lead, electric bass, brass
  bgm_rush     F minor 138 bpm, 40 bars: CORE RUSH
  bgm_titan    F sharp minor 144 bpm, 40 bars: TITAN PROTOCOL and FINAL FORM, with timpani and a low choir

Cues with a pitch are rooted on A. Sound.svelte moves the ones in its KEYED list to the key that is playing and
game/musicClock.ts walks them up that key's pentatonic, so those are made of roots and fifths only (no third).
Each robot is a material, not a transposition: rhino = plate steel and hydraulics, falcon = light alloy and a turbine,
tortoise = tracks, a wooden chest and big cogs, titan = all of it, with chains.

Run:  python design/build_mecha_squad_audio.py [name ...]     (everything: under a minute, six processes)
The pilots' voices are design/build_mecha_voices.py.
"""

import hashlib
import json
import subprocess
import sys
import wave
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

APP = Path(__file__).resolve().parents[1]
LIBRARY = APP.parents[1] / 'library/sounds'
SOURCE = APP / 'design/source/mecha_squad_audio'
OUT = APP / 'static/assets/audio/mecha_squad'
RATE = 44100
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
K = 'kenney/{}/Audio/{}.ogg'.format
V = 'cc0-raw/VCSL/{}.wav'.format
O = 'cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_{}.ogg'.format

# name -> (file under library/sounds, root midi of an instrument, low cut Hz: a phone plays nothing under 400)
SAMPLES = {
    # roots as measured: the two brass files sound an octave above their names
    'horn': ('cc0-raw/VSCO-2-CE/MOHorn_sus_C3_v1_1.wav', 60, 0),
    'trumpet': ('cc0-raw/VSCO-2-CE/Sum_SHTrumpet_stac_C3_v1_rr1.wav', 60, 0),
    'strings': ('cc0-raw/VSCO-2-CE/LLVln_ArcoVib_C4_p.wav', 60.17, 0),
    'timpani': (V('Timpani1_Hit_v3_rr3_Sum'), 41.5, 60),
    'kick': (V('BDrumNew_hit_v5_rr1_Sum'), None, 60),
    'snare': (V('snare_f1'), None, 180),
    'hat': (V('HiHat_HitC_v3_rr1_Mid'), None, 1200),
    'tamb': (V('Tamb1_Hit_v2_rr1_Mid'), None, 900),
    'tom': (V('HDrumS_Hit_v3_rr1_Sum'), None, 90),
    'cymbal': (V('Fing_Cymb'), None, 500),
    'shaker': (V('LShaker_Hit_rr1_Mid'), None, 900),
    'plate_a': (K('impact-sounds', 'impactPlate_heavy_001'), None, 150),
    'plate_b': (K('impact-sounds', 'impactPlate_heavy_004'), None, 170),
    'plate_c': (K('impact-sounds', 'impactPlate_light_002'), None, 280),
    'steel_a': (K('impact-sounds', 'impactMetal_heavy_002'), None, 180),
    'steel_b': (K('impact-sounds', 'impactMetal_heavy_003'), None, 200),
    'steel_c': (K('impact-sounds', 'impactMetal_medium_001'), None, 260),
    'tin': (K('impact-sounds', 'impactTin_medium_001'), None, 300),
    'chest': (K('impact-sounds', 'impactWood_heavy_001'), None, 140),
    'crate': (K('impact-sounds', 'impactPlank_medium_000'), None, 220),
    'glass': (K('impact-sounds', 'impactGlass_medium_001'), None, 500),
    'bell': (K('impact-sounds', 'impactBell_heavy_003'), None, 200),
    'latch': (K('rpg-audio', 'metalLatch'), None, 300),
    'click': (K('rpg-audio', 'metalClick'), None, 400),
    'pot': (K('rpg-audio', 'metalPot1'), None, 300),
    'leather': (K('rpg-audio', 'clothBelt2'), None, 350),
    'jacket': (K('rpg-audio', 'cloth2'), None, 400),
    'toggle': (K('interface-sounds', 'switch_002'), None, 500),
    'toggle2': (K('interface-sounds', 'switch_005'), None, 500),
    'tock': (K('interface-sounds', 'tick_002'), None, 600),
    'hitA': (O('metal_hit_02'), None, 220),
    'hitB': (O('metal_hit_05'), None, 220),
    'fallA': (O('metal_falling_02'), None, 300),
    'rubble': (O('rock_falling_03'), None, 250),
} | {f'L_{k}': (f'lumina:ms-{k}', None, cut) for k, cut in {
    'servo': 300, 'stall': 300, 'hydro': 220, 'ignite': 180, 'turbine': 350, 'petrol': 220, 'valve': 500, 'door': 120, 'core': 250, 'charge': 300,
    'arc': 700, 'weld': 900, 'magnet': 250, 'ratchet': 500, 'chain': 400, 'hoist': 400, 'implode': 120, 'rocket': 180, 'canister': 300, 'beam': 500, 'warn': 250}.items()}

used: set[str] = set()


# ── building blocks ──────────────────────────────────────────────────────────

def seconds(d):
    return np.arange(max(1, round(d * RATE))) / RATE


def hz(midi):
    return 440 * 2 ** ((np.asarray(midi, float) - 69) / 12)


def env(t, d, attack=0.004, release=0.06):
    return np.clip(np.minimum(t / attack, (d - t) / release), 0, 1)


def noise(name, d):
    seed = int.from_bytes(hashlib.sha256(('mecha' + name).encode()).digest()[:4], 'little')
    return np.random.default_rng(seed).standard_normal(len(seconds(d)))


def band(x, lo, hi):
    return sosfilt(butter(2, [lo, min(hi, 20000)], btype='band', fs=RATE, output='sos'), x)


def high(x, f):
    return sosfilt(butter(2, f, btype='high', fs=RATE, output='sos'), x)


def low(x, f):
    return sosfilt(butter(2, f, btype='low', fs=RATE, output='sos'), x)


def put(buf, part, at, level=1.0):
    start = round(at * RATE)
    n = min(len(part), len(buf) - start)
    if n > 0 and start >= 0:
        buf[start:start + n] += part[:n] * level


def mix(d, *parts):
    out = np.zeros(len(seconds(d)))
    for part, at, level in parts:
        put(out, part, at, level)
    return out


def both(*parts):
    """(part, level) pairs struck together, whatever their lengths"""
    out = np.zeros(max(len(p) for p, _ in parts))
    for p, v in parts:
        out[:len(p)] += p * v
    return out


@lru_cache(maxsize=None)
def raw(kind):
    path = SAMPLES[kind][0]
    used.add(kind)
    file = SOURCE / 'lumina' / f'{path[7:]}.wav' if path.startswith('lumina:') else LIBRARY / path
    x = np.frombuffer(subprocess.check_output([FFMPEG, '-v', 'error', '-i', str(file), '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-']), '<f4').astype(float)
    start = int(np.argmax(np.abs(x) > 0.02 * np.max(np.abs(x))))  # every hit lands on its put() time
    x = x[max(0, start - 30):]
    return x / max(1e-4, np.max(np.abs(x)))


def smp(kind, d, shift=0.0, *, offset=0.0, air=0.35):
    """A recording `shift` semitones away, cut to `d`, its weight trimmed and its top lifted."""
    x = raw(kind)
    at = offset * RATE + np.arange(len(seconds(d))) * 2 ** (shift / 12)
    out = np.interp(at, np.arange(len(x)), x, right=0)
    cut = SAMPLES[kind][2]
    if cut:
        out = high(out, cut) * 0.93 + out * 0.07
    out = out + air * high(out, 1700)
    return out / max(0.05, np.max(np.abs(out))) * env(seconds(d), d, 0.0015, min(0.08, d / 3))


def inst(kind, midi, d):
    return smp(kind, d, midi - SAMPLES[kind][1], air=0.1)


@lru_cache(maxsize=None)
def pulse(midi, d, duty=0.25, vibrato=0.0, slide=0.0, decay=0.0, release=0.03):
    """the chip's square: band-limited, its vibrato coming in late"""
    t = seconds(d)
    pitch = midi + slide * np.exp(-t / 0.03) + vibrato * np.sin(2 * np.pi * 6 * t) * np.clip((t - 0.16) / 0.15, 0, 1)
    phase = np.cumsum(hz(pitch)) / RATE
    top = int(min(20, 15000 / hz(midi)))
    out = sum(np.sin(2 * np.pi * phase * k) * np.sin(np.pi * k * duty) / k for k in range(1, max(2, top)))
    return out * env(t, d, 0.003, min(release, d / 3)) * (np.exp(-t / decay) if decay else 1)


@lru_cache(maxsize=None)
def saw(midi, d, detune=0.0, release=0.05, slide=0.0):
    t = seconds(d)
    phase = np.cumsum(hz(midi + detune + slide * np.exp(-t / 0.05))) / RATE
    top = int(min(22, 13000 / hz(midi)))
    return sum(np.sin(2 * np.pi * phase * k + k * k) / k for k in range(1, max(2, top))) * 0.6 * env(t, d, 0.005, min(release, d / 3))


@lru_cache(maxsize=None)
def string(midi, d, muted=False, drive=1.4, cut=60):
    """a plucked string (Karplus-Strong): the electric bass, and with more drive the guitar"""
    n, period = len(seconds(d)), RATE / hz(midi)
    size = int(period)
    frac = period - size
    burst = np.random.default_rng(int(midi * 11)).standard_normal(size)
    excite = np.zeros(n)
    m = min(n, size)
    excite[:m] = (burst - np.roll(burst, max(1, int(size * 0.22))))[:m]
    loss, soft = (0.93, 0.2) if muted else (0.996, 0.09)
    taps = np.convolve([1 - frac, frac], [soft, 1 - 2 * soft, soft])
    a = np.zeros(size + 3)
    a[0] = 1
    a[size - 1:size + 3] -= loss * taps
    out = high(lfilter([1], a, excite), cut)
    return np.tanh(out / max(1e-6, np.max(np.abs(out))) * drive) * env(seconds(d), d, 0.001, min(0.04, d / 3))


@lru_cache(maxsize=None)
def brass(notes, d, scoop=-0.6, bite=1.0):
    """trumpets over horns: recordings under a saw section whose filter opens with the attack"""
    t = seconds(d)
    out = np.zeros(len(t))
    for p in notes:
        for cents in (-0.08, 0.0, 0.09):
            out += saw(p, d, cents, min(0.09, d / 3), scoop) * 0.14
        out += inst('trumpet', p, d) * 0.22 + inst('horn', p, d) * 0.16
    dull = low(out, 1300)
    return (dull + (out - dull) * bite * np.minimum(1, t / 0.03) * (0.45 + 0.55 * np.exp(-t / 0.25))) / max(1, len(notes) ** 0.5)


@lru_cache(maxsize=None)
def choir(notes, d):
    """low men's voices on an open O: a saw per singer through three formants"""
    t = seconds(d)
    out = np.zeros(len(t))
    for i, p in enumerate(notes):
        for s in range(3):
            wob = 0.16 * np.sin(2 * np.pi * (4.7 + 0.35 * s + 0.2 * i) * t + s * 2)
            phase = np.cumsum(hz(p + wob + (s - 1) * 0.09)) / RATE
            out += sum(np.sin(2 * np.pi * phase * k + s * k) / k for k in range(1, 26)) * 0.3
    form = band(out, 330, 560) + 0.7 * band(out, 700, 1000) + 0.4 * band(out, 2300, 3100)
    return form * env(t, d, 0.07, min(0.16, d / 3)) / max(1, len(notes) ** 0.5)


@lru_cache(maxsize=None)
def bow(midi, d):
    """the string section: the one recorded note, three desks of it"""
    t = seconds(d)
    out = sum(inst('strings', midi + c, d) for c in (-0.07, 0, 0.08)) * 0.25 + saw(midi, d, 0.05) * 0.1
    return out * env(t, d, 0.05, min(0.1, d / 3))


def thump(pitch=70, d=0.28):
    t = seconds(d)
    sweep = np.sin(2 * np.pi * np.cumsum(pitch * (1 + 2.5 * np.exp(-t / 0.016))) / RATE) * np.exp(-t / (d * 0.3))
    return sweep * 0.8 + band(noise('th', d), 1200, 3800) * np.exp(-t / 0.009) * 0.7


@lru_cache(maxsize=None)
def clang(f, d, bright=1.0, seed=0):
    """struck sheet steel: partials that do not belong together, the high ones going first"""
    t = seconds(d)
    rng = np.random.default_rng(seed + int(f))
    out = np.zeros(len(t))
    for r in (1, 1.47, 2.09, 2.56, 3.42, 4.13, 5.31, 6.8):
        r *= 1 + rng.uniform(-0.02, 0.02)
        if f * r < 16000:
            out += np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6)) * np.exp(-t * (3 + r * 2.2) / d) * (r ** -0.35 * bright if r > 1 else 0.7)
    return out * 0.35 * env(t, d, 0.0008, d * 0.3)


def chime(midi, d=0.5):
    """a lamp of the control desk: a clean FM bell"""
    t = seconds(d)
    f = hz(midi)
    return np.sin(2 * np.pi * f * t + 1.6 * np.exp(-t / 0.06) * np.sin(2 * np.pi * 3.01 * f * t)) * np.exp(-t / (d * 0.28)) * env(t, d, 0.001, d * 0.3) * 0.7


def sweep(name, d, lo, hi, up=True, shape=1.3):
    t = seconds(d)
    n, edges, u = noise(name, d), np.geomspace(lo, hi, 6), (t / d if up else 1 - t / d)
    out = sum(band(n, edges[i], edges[i + 1]) * np.clip(1 - np.abs(u * 4 - i), 0, 1) for i in range(5))
    return out * np.sin(np.pi * np.clip(t / d, 0, 1)) ** shape


def motor(d, f0, f1, teeth=7, name='m'):
    """a servo turning: its pitch is its speed, the cog's teeth chop it"""
    t = seconds(d)
    u = t / d
    f = f0 + (f1 - f0) * (3 * u * u - 2 * u ** 3)
    phase = np.cumsum(f) / RATE
    buzz = np.tanh(2.5 * np.sin(2 * np.pi * phase)) + 0.5 * np.sin(2 * np.pi * phase * 3.02) + 0.25 * np.sin(2 * np.pi * phase * 7.1)
    chop = 0.65 + 0.35 * np.sign(np.sin(2 * np.pi * phase / teeth))
    return band(buzz * chop + 0.3 * noise(name, d), 420, 6500) * env(t, d, 0.012, min(0.07, d / 3)) * 0.6


def steam(name, d, decay=0.15, lo=1800, hi=9500):
    t = seconds(d)
    return band(noise('st' + name, d), lo, hi) * np.exp(-t / decay) * env(t, d, 0.003, d * 0.3)


def clicks(d, times, kind='click', shift=0.0, step=0.5, level=0.7):
    out = np.zeros(len(seconds(d)))
    for i, at in enumerate(times):
        put(out, smp(kind, 0.07, shift + i * step), at, level)
    return out


@lru_cache(maxsize=None)
def room(length=0.7, name='hangar', lo=250, hi=5200):
    t = seconds(length)
    return band(noise(name, length), lo, hi) * np.exp(-t / (length * 0.24)) * np.minimum(1, t / 0.006) * 0.035


def hall(x, wet=0.3, tail=0.35):
    """the hangar answers"""
    out = np.concatenate([x, np.zeros(round(tail * RATE))])
    return out + wet * fftconvolve(out, room())[:len(out)]


def forward(x, f=650, rest=0.42):
    """the weight steps back behind the knock: a phone plays nothing of the lows"""
    return rest * x + 1.5 * high(x, f)


# ── cues ─────────────────────────────────────────────────────────────────────

BASE_BPM, WIN_BPM, HAUL_BPM = 116, 132, 126
B0 = 60 / BASE_BPM


def cue(name):
    # ── the control desk ──
    if name == 'btn':
        return mix(0.11, (smp('toggle', 0.08, 2), 0, 0.9), (clang(1900, 0.06), 0, 0.3), (smp('tock', 0.05, 3), 0.018, 0.5))
    if name == 'spin':  # the hoist is thrown in: a lever, and the drum winds up
        return mix(0.46, (smp('latch', 0.16, -2), 0, 0.9), (thump(105, 0.14), 0, 0.5), (motor(0.4, 210, 640, 5, 'sp'), 0.03, 0.55), (sweep('sp', 0.4, 500, 4500), 0.02, 0.5),
                   (clicks(0.4, [0.08 + 0.3 * (1 - (1 - i / 7) ** 1.6) for i in range(7)], 'click', 2), 0, 0.5))
    if name == 'buy_confirm':
        return hall(mix(0.85, (smp('toggle2', 0.08, -3), 0, 0.8), (smp('L_canister', 0.34, 3), 0.02, 0.6), (smp('steel_b', 0.3, 2), 0.3, 0.6), (brass((57, 64, 69), 0.42), 0.3, 0.9), (chime(88, 0.5), 0.3, 0.4), (smp('snare', 0.16, 1), 0.3, 0.5)), 0.3, 0.1)
    if name == 'arm_scramble':  # two rising klaxon calls
        out = np.zeros(len(seconds(1.0)))
        for i in range(2):
            t = seconds(0.4)
            p = np.cumsum(hz(64 + 9 * np.clip(t / 0.3, 0, 1))) / RATE
            put(out, band(np.tanh(3 * np.sin(2 * np.pi * p)) + 0.5 * np.sin(4 * np.pi * p), 450, 5200) * env(t, 0.4, 0.02, 0.06) * 0.5, i * 0.44, 1)
        put(out, smp('toggle2', 0.08, 0), 0, 0.7)
        return hall(out, 0.35, 0.1)
    if name == 'arm_hangar':  # bolts back, the door starts up its rail
        return hall(mix(1.05, (smp('L_door', 0.4, 4), 0, 0.5), (smp('steel_a', 0.25, 3), 0, 0.7), (smp('steel_c', 0.2, -1), 0.14, 0.7), (motor(0.8, 150, 420, 9, 'hg'), 0.2, 0.5), (smp('L_hoist', 0.8, 2), 0.2, 0.6), (steam('hg', 0.5, 0.18), 0.2, 0.4)), 0.3, 0.1)
    if name == 'doors':  # the roller shutter comes down and meets the floor at 0.4 s
        slats = clicks(0.45, [0.02 + 0.36 * (i / 13) ** 0.85 for i in range(13)], 'plate_c', -2, 0.35, 0.5)
        return hall(mix(1.0, (slats, 0, 1), (motor(0.4, 520, 260, 6, 'dr'), 0, 0.35), (smp('L_door', 0.5, 2), 0.4, 0.9), (smp('plate_a', 0.4, 0), 0.4, 0.8), (thump(68, 0.3), 0.4, 0.7), (smp('L_chain', 0.4, 3), 0.46, 0.25)), 0.35, 0.15)
    if name == 'feature_bell':
        out = np.zeros(len(seconds(1.35)))
        for i in range(6):
            put(out, both((clang(1180, 0.3, 1.2, 3), 1), (clang(1770, 0.25, 1, 4), 0.5)), i * 0.11, 0.8)
        put(out, smp('L_warn', 1.2, 4), 0, 0.35)
        return hall(out, 0.3, 0.1)
    # ── the reels: cards on a chain hoist ──
    if name in ('reel_1', 'reel_2', 'reel_3', 'reel_4', 'reel_5'):
        # a bar of drums made of the hoist: boom (1, 3) tak (2, 4) BOOM (5)
        i = int(name[-1]) - 1
        if i == 4:
            return mix(0.5, (smp('kick', 0.24, 1), 0, 0.8), (smp('plate_b', 0.34, 1), 0, 0.9), (smp('steel_b', 0.24, 1), 0.003, 0.7), (smp('snare', 0.2, -1), 0, 0.5), (clang(560, 0.45), 0, 0.5), (thump(84, 0.26), 0, 0.6), (steam('r5', 0.34, 0.08), 0.03, 0.3))
        if i % 2:
            return mix(0.2, (smp('snare', 0.15, 2 + i / 2), 0, 0.75), (smp('latch', 0.1, 3 + i), 0, 0.8), (smp('steel_c', 0.1, 4 + i), 0.002, 0.6), (clang(1150 + 60 * i, 0.12), 0, 0.3))
        return mix(0.24, (smp('kick', 0.2, 3 + i), 0, 0.8), (smp('steel_c', 0.16, i), 0, 0.8), (smp('latch', 0.1, i), 0.003, 0.55), (clang(600 + 70 * i, 0.2), 0, 0.45), (thump(112 + 8 * i, 0.13), 0, 0.5))
    if name == 'reel_heavy':
        return mix(0.44, (smp('plate_b', 0.3, 1), 0, 0.8), (smp('steel_a', 0.3, 2), 0.004, 0.7), (clang(410, 0.4), 0, 0.6), (thump(88, 0.26), 0, 0.7), (steam('rh', 0.3, 0.07), 0.04, 0.35))
    if name == 'yank':  # the strips are pulled up against their stop
        return mix(0.2, (smp('L_ratchet', 0.1, 2), 0, 0.7), (smp('steel_c', 0.14, -3), 0.01, 0.7), (thump(110, 0.1), 0, 0.5))
    if name == 'reel_bed':  # two beats: the chain over its cog, eighths with their sixteenths
        out = np.zeros(len(seconds(2 * B0)))
        for i in range(8):
            put(out, both((smp('click', 0.06, (0, 5, 2, 7)[i % 4]), 1), (smp('tin', 0.05, 7 + i % 3), 0.4)), i * B0 / 4, (1, 0.35, 0.65, 0.45)[i % 4])
            if i % 4 == 0:
                put(out, smp('steel_c', 0.09, 2), i * B0 / 4, 0.7)
        return out
    if name == 'tease_loop':  # one bar: the robot's heart on the beat, a beacon going round
        d = 4 * B0
        t = seconds(d)
        out = np.zeros(len(t))
        for i in range(4):
            for at, p, v in ((i, 78, 0.75), (i + 0.28, 66, 0.5)):
                put(out, thump(p, 0.2), at * B0, v)
                put(out, smp('plate_c', 0.09, -2), at * B0, 0.6 * v)
            put(out, smp('tock', 0.05, -2), (i + 0.5) * B0, 0.3)
            put(out, smp('tock', 0.05, 2), (i + 0.75) * B0, 0.2)
        whole = lambda f: round(f * d) / d  # whole cycles in the bar: no seam
        turn = 0.5 - 0.5 * np.cos(2 * np.pi * t * 2 / d)
        drone = sum(a * np.sin(2 * np.pi * whole(f) * t) for f, a in ((220, 1), (330, 0.7), (466, 0.5), (1320, 0.3), (1865, 0.2)))
        return out + drone * (0.05 + 0.16 * turn)
    if name == 'tease_rise':  # one bar, its last moment on the stop: a capacitor filling
        d = 4 * B0
        t = seconds(d)
        phase = np.cumsum(hz(57 + 24 * (t / d) ** 1.4)) / RATE
        tonal = band(np.tanh(2 * np.sin(2 * np.pi * phase)) * (0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(6 + 22 * (t / d) ** 2) / RATE)), 300, 6000)
        out = mix(d, (tonal, 0, 0.4), (sweep('rise', d, 400, 8000, True, 0.7), 0, 0.5), (smp('L_charge', d, -2), 0, 0.35))
        for i in range(8):
            put(out, smp('snare', 0.09, 2 + i * 0.5), (2 + i / 4) * B0, 0.12 + 0.05 * i)
        return out * np.linspace(0.3, 1, len(out))
    # ── the launch buttons ──
    if name.startswith('scatter_'):
        i = int(name[-1]) - 1
        p = (69, 73, 76, 81, 85)[i]
        return mix(0.8, (smp('L_canister', 0.16, 6 + i), 0, 0.5), (smp('latch', 0.12, 1 + i), 0, 0.8), (smp('plate_c', 0.14, 2 + i), 0.03, 0.5),
                   (pulse(p, 0.1, 0.5), 0.07, 0.35), (pulse(p + 7, 0.16, 0.5, 0.2), 0.16, 0.38), (chime(p + 12, 0.6), 0.07, 0.5 + 0.06 * i), (chime(p + 19, 0.5), 0.16, 0.4 + 0.06 * i))
    if name == 'trigger':  # three fists on three buttons
        out = mix(1.5)
        for i, p in enumerate((57, 61, 64)):
            put(out, both((smp('steel_b', 0.2, i), 1), (thump(95, 0.14), 0.6)), i * 0.13, 0.7)
            put(out, pulse(p + 12, 0.12, 0.25), i * 0.13, 0.4)
        put(out, brass((57, 64, 69, 73), 0.9), 0.39, 1)
        put(out, smp('L_core', 0.8, 3), 0.39, 0.45)
        put(out, smp('cymbal', 0.9, -3), 0.39, 0.4)
        return hall(out, 0.3, 0.1)
    if name == 'trigger_big':  # 1.05 s of breath, then the bang
        out = mix(2.4, (smp('L_turbine', 1.05, 7, offset=0.3), 0, 0.4), (sweep('tb', 1.05, 300, 8000, True, 0.6), 0, 0.8), (motor(1.05, 140, 900, 8, 'tb'), 0, 0.45),
                  (smp('L_door', 0.8, 0), 1.05, 0.9), (smp('plate_a', 0.6, -2), 1.05, 0.9), (thump(60, 0.34), 1.05, 1), (brass((45, 52, 57, 64, 69), 1.0), 1.05, 1.1), (clang(330, 1.1), 1.05, 0.6), (smp('cymbal', 1.1, -5), 1.05, 0.5), (steam('tb', 0.9, 0.3), 1.07, 0.45))
        for i in range(8):
            put(out, smp('tom', 0.15, i * 0.9), 0.5 + i * 0.066, 0.2 + i * 0.06)
        return hall(out, 0.35, 0.1)
    if name == 'name_hit':  # the feature's name drops in
        return hall(mix(1.3, (sweep('nh', 0.18, 900, 7000), 0, 0.6), (smp('plate_b', 0.5, 0), 0.16, 0.9), (clang(520, 0.9), 0.16, 0.6), (thump(72, 0.3), 0.16, 0.8), (brass((57, 64, 69), 0.5), 0.16, 0.7), (steam('nh', 0.8, 0.22), 0.2, 0.4)), 0.3, 0.1)
    if name == 'name_stamp':
        return mix(0.3, (smp('steel_a', 0.2, 4), 0, 0.8), (clang(880, 0.28), 0, 0.5), (thump(110, 0.14), 0, 0.5), (smp('toggle2', 0.08, 0), 0.02, 0.5))
    # ── the symbols (game/landCues.ts) ──
    if name == 'act_visor':  # the visor snaps down and lights
        return mix(0.34, (smp('latch', 0.1, 6), 0, 0.8), (motor(0.12, 700, 1300, 5, 'vi'), 0.03, 0.45), (chime(93, 0.24), 0.11, 0.55))
    if name == 'act_drill':
        t = seconds(0.34)
        return mix(0.36, (motor(0.34, 480, 1500, 3, 'dl') * (0.7 + 0.3 * np.sin(2 * np.pi * 31 * t)), 0, 0.9), (smp('L_stall', 0.3, 5), 0, 0.5), (smp('hitB', 0.08, 9), 0.25, 0.25))
    if name == 'act_fist':  # the wrist locks: three steel fingers
        return mix(0.26, (smp('steel_c', 0.1, 4), 0, 0.7), (smp('latch', 0.1, 0), 0.05, 0.8), (smp('steel_a', 0.14, 6), 0.11, 0.8), (steam('fi', 0.12, 0.03), 0.11, 0.4))
    if name == 'act_fire':  # and it is launched
        return mix(0.55, (smp('L_rocket', 0.5, 5), 0, 0.8), (steam('ff', 0.5, 0.12, 1100), 0, 0.8), (thump(105, 0.18), 0, 0.6), (smp('steel_c', 0.14, 3), 0, 0.5), (sweep('ff', 0.34, 900, 7000, False), 0.03, 0.5))
    if name == 'act_radio':  # the remote's stick and its two notes
        return mix(0.34, (smp('toggle', 0.07, -2), 0, 0.7), (pulse(88, 0.06, 0.5), 0.04, 0.38), (pulse(93, 0.06, 0.5), 0.11, 0.38), (pulse(88, 0.1, 0.5), 0.18, 0.34), (band(noise('rd', 0.3), 1500, 5000) * 0.1, 0, 0.6))
    if name == 'act_oil':  # a tin belly pressed in and back, and a drop
        t = seconds(0.1)
        drop = np.sin(2 * np.pi * np.cumsum(900 + 1500 * (t / 0.1) ** 2) / RATE) * np.exp(-t / 0.03)
        return mix(0.42, (smp('tin', 0.14, 2), 0, 0.8), (smp('pot', 0.12, 7), 0.1, 0.5), (drop, 0.2, 0.7), (drop, 0.31, 0.45))
    if name == 'act_gear':
        return clicks(0.32, [0, 0.055, 0.11, 0.165, 0.22], 'L_ratchet', 1, 1.0, 0.7) + mix(0.32, (clang(1450, 0.2), 0, 0.3), (motor(0.26, 300, 520, 4, 'ge'), 0, 0.35))
    if name == 'act_spring':
        t = seconds(0.42)
        p = np.cumsum(hz(74 + 5 * np.sin(2 * np.pi * (17 - 14 * t) * t) * np.exp(-t / 0.13))) / RATE
        return mix(0.44, ((np.sin(2 * np.pi * p) + 0.5 * np.sin(6 * np.pi * p)) * np.exp(-t / 0.14) * 0.6, 0, 0.8), (smp('hitA', 0.12, 9), 0, 0.5), (clang(2100, 0.25), 0, 0.25))
    if name == 'act_wrench':
        return mix(0.3, (clang(1320, 0.28, 1.1, 7), 0, 0.8), (smp('hitA', 0.16, 5), 0, 0.6), (clang(1760, 0.2, 1, 8), 0.1, 0.5))
    if name == 'act_magnet':
        t = seconds(0.28)
        hum = np.tanh(3 * np.sin(2 * np.pi * np.cumsum(118 + 130 * (t / 0.28) ** 2) / RATE))
        return mix(0.36, (high(hum, 500) * env(t, 0.28, 0.04, 0.03), 0, 0.7), (smp('L_magnet', 0.24, 5), 0.02, 0.5), (smp('steel_c', 0.1, 7), 0.25, 0.9))
    if name == 'act_core':  # glass and a charge going round
        t = seconds(0.45)
        ring = np.sin(2 * np.pi * 1245 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 19 * t)) * np.exp(-t / 0.16) * 0.5
        return mix(0.5, (ring, 0, 0.8), (smp('L_arc', 0.3, 3), 0, 0.5), (chime(88, 0.4), 0, 0.4), (smp('glass', 0.14, 7), 0, 0.35))
    if name == 'drop_metal':
        return mix(0.24, (smp('steel_c', 0.16, 0), 0, 0.8), (clang(700, 0.22), 0, 0.4), (thump(115, 0.12), 0, 0.55))
    if name == 'drop_tin':
        return mix(0.2, (smp('hitB', 0.14, 4), 0, 0.7), (smp('tin', 0.12, 4), 0.006, 0.5), (thump(140, 0.1), 0, 0.45))
    if name == 'drop_case':
        return mix(0.22, (high(smp('crate', 0.14, 4), 400), 0, 0.9), (smp('click', 0.07, 2), 0.01, 0.9), (thump(125, 0.12), 0, 0.3))
    if name == 'drop_glass':
        return mix(0.3, (smp('glass', 0.18, 3), 0, 0.5), (chime(85, 0.28), 0, 0.5), (smp('plate_c', 0.1, 3), 0, 0.6))
    if name == 'land_note':  # keyed
        return mix(0.34, (string(69, 0.3, False, 1.6, 200), 0, 0.5), (pulse(81, 0.12, 0.25, decay=0.06), 0, 0.3), (chime(81, 0.32), 0, 0.5))
    # ── the robots ──
    if name.startswith('boot_'):  # the third reel sets it down and it starts
        who = name[5:]
        if who == 'rhino':
            return mix(0.95, (smp('plate_a', 0.3, 1), 0, 0.9), (thump(78, 0.24), 0, 0.8), (smp('L_ignite', 0.8, 5, offset=0.25), 0.08, 0.7), (steam('br', 0.35, 0.1), 0.1, 0.5), (motor(0.4, 110, 260, 5, 'br'), 0.2, 0.4))
        if who == 'falcon':
            return mix(0.85, (smp('steel_c', 0.16, 5), 0, 0.8), (clang(980, 0.3), 0, 0.4), (smp('L_turbine', 0.8, 10, offset=0.8), 0.04, 0.6), (motor(0.5, 500, 1700, 11, 'bf'), 0.06, 0.4), (clicks(0.3, [0.3, 0.345, 0.39], 'tin', 8, 1), 0, 0.6))
        return mix(0.95, (smp('chest', 0.24, 0), 0, 0.9), (smp('steel_a', 0.2, -2), 0.01, 0.5), (smp('L_petrol', 0.85, 2, offset=0.9), 0.05, 0.6), (clicks(0.6, [0.2, 0.3, 0.4, 0.5], 'L_ratchet', -4, 0.3), 0, 0.7), (motor(0.5, 90, 190, 4, 'bt'), 0.15, 0.4))
    if name == 'step_rhino':
        return mix(0.34, (high(smp('plate_b', 0.24, 2), 350), 0, 1.2), (thump(82, 0.2), 0, 0.4), (smp('L_hydro', 0.2, 9, offset=0.2), 0.03, 0.6), (clang(620, 0.24, 1.5), 0, 0.6), (smp('steel_b', 0.12, 4), 0, 0.5))
    if name == 'step_falcon':
        return mix(0.26, (smp('hitB', 0.14, 6), 0, 0.6), (clang(1240, 0.18), 0, 0.5), (clicks(0.16, [0.03, 0.06, 0.09], 'tin', 9, 1.5, 0.5), 0, 0.8), (thump(150, 0.09), 0, 0.4), (sweep('sf', 0.1, 1500, 7000), 0, 0.35))
    if name == 'step_tortoise':
        return mix(0.4, (high(smp('chest', 0.2, 3), 300), 0, 1), (clicks(0.3, [0, 0.05, 0.1, 0.15, 0.2], 'L_ratchet', -3, 0), 0.02, 1.0), (thump(95, 0.18), 0, 0.3), (high(smp('crate', 0.12, 0), 400), 0.16, 0.8))
    if name == 'step_titan':
        return hall(mix(0.62, (high(smp('plate_a', 0.5, 0), 300), 0, 1.3), (thump(58, 0.34), 0, 0.6), (clang(400, 0.5, 1.5), 0, 0.7), (smp('L_chain', 0.5, 2), 0.06, 0.8), (smp('L_hydro', 0.3, 3, offset=0.2), 0.05, 0.45), (smp('rubble', 0.3, 3), 0.04, 0.25)), 0.3, 0)
    if name.startswith('absorb_'):  # about 0.45 s: it holds on, goes, and is in
        who = name[7:]
        glow = mix(0.62, (smp('L_core', 0.4, {'rhino': 1, 'falcon': 7, 'tortoise': -2, 'titan': -5}[who]), 0, 0.45), (sweep('ab' + who, 0.45, 500, 7000, True, 0.8), 0, 0.6), (smp('glass', 0.1, 6), 0, 0.3))
        if who == 'rhino':
            return glow + mix(0.62, (smp('steel_b', 0.2, 6), 0.2, 0.35), (smp('hitA', 0.2, -2), 0.3, 0.4), (smp('plate_b', 0.18, 3), 0.44, 0.9), (thump(92, 0.16), 0.44, 0.7))
        if who == 'falcon':
            return glow + mix(0.62, (smp('L_implode', 0.4, 8), 0.1, 0.5), (motor(0.34, 600, 2000, 9, 'af'), 0.1, 0.4), (smp('latch', 0.1, 7), 0.44, 0.9), (chime(97, 0.16), 0.44, 0.4))
        if who == 'tortoise':
            return glow + mix(0.62, (smp('L_canister', 0.2, 0), 0, 0.5), (smp('crate', 0.12, 4), 0.34, 0.5), (smp('chest', 0.16, 3), 0.44, 0.9), (smp('latch', 0.1, -3), 0.5, 0.7))
        return glow + mix(0.62, (smp('L_implode', 0.5, -2), 0.05, 0.7), (motor(0.4, 300, 90, 6, 'at'), 0.05, 0.4), (smp('plate_a', 0.18, 0), 0.44, 1), (thump(64, 0.18), 0.44, 0.9))
    if name.startswith('grow_'):  # 0.9 s of work; the body meets the plates at 0.56 (robot_slam)
        who = name[5:]
        if who == 'rhino':
            return mix(0.95, (smp('L_hydro', 0.6, 4), 0, 0.8), (steam('gr', 0.5, 0.2), 0, 0.5), (motor(0.55, 120, 380, 5, 'gr'), 0, 0.6), (smp('steel_a', 0.2, 1), 0.2, 0.6), (smp('steel_b', 0.2, -1), 0.38, 0.7), (steam('gr2', 0.3, 0.09), 0.6, 0.5))
        if who == 'falcon':
            return mix(0.95, (smp('L_turbine', 0.9, 9, offset=0.5), 0, 0.6), (motor(0.56, 420, 2100, 11, 'gf'), 0, 0.5), (clicks(0.6, [0.16 + 0.055 * i for i in range(7)], 'latch', 3, 1), 0, 0.7), (sweep('gf', 0.56, 900, 9000, True, 0.7), 0, 0.5))
        return mix(0.95, (clicks(0.6, [0.02, 0.15, 0.28, 0.41], 'L_ratchet', -6, 0.5), 0, 0.9), (clicks(0.6, [0.02, 0.15, 0.28, 0.41], 'chest', 2, 1, 0.5), 0, 0.8), (motor(0.56, 80, 240, 4, 'gt'), 0, 0.6), (smp('L_hoist', 0.5, 0), 0.05, 0.5), (smp('crate', 0.14, 0), 0.6, 0.5))
    if name == 'robot_slam':
        return hall(mix(0.6, (smp('plate_a', 0.45, 0), 0, 1), (smp('steel_b', 0.35, -2), 0, 0.7), (thump(66, 0.3), 0, 1), (clang(360, 0.5), 0, 0.5), (steam('rs', 0.4, 0.1), 0.02, 0.5)), 0.3, 0.1)
    if name == 'skill_rhino':  # both fists and the floor: it splits away to both sides in lumps
        return forward(hall(mix(1.15, (smp('steel_a', 0.5, -4), 0, 0.9), (smp('chest', 0.25, -2), 0, 0.8), (thump(58, 0.34), 0, 1), (clang(250, 0.7), 0, 0.5), *[(smp('crate', 0.14, 3 - i), 0.07 + 0.075 * i, 0.6 - 0.08 * i) for i in range(6)], (smp('rubble', 0.9, 2), 0.05, 0.9)), 0.3, 0.1))
    if name == 'skill_falcon':  # two rakes an eighth of a second apart, edges on plate, and the air closing behind
        out = mix(1.0, (sweep('sf', 0.45, 900, 9000, False, 0.6), 0, 0.8), (smp('L_turbine', 0.7, 12, offset=0.6), 0, 0.5))
        for at, up in ((0, 0), (0.11, 3)):
            for k in range(3):
                put(out, both((clang(2100 + 420 * k + 90 * up, 0.28), 0.8), (smp('steel_c', 0.12, 9 + k + up), 0.5)), at + 0.022 * k, 0.9 - 0.12 * k)
            put(out, both((smp('hitA', 0.25, 6 + up), 0.9), (thump(120, 0.16), 0.6)), at, 1)
        return hall(out, 0.28, 0.1)
    if name == 'skill_tortoise':  # the last of the salvo: planks, cogs and the carapace ringing
        return forward(hall(mix(1.1, (smp('chest', 0.35, -5), 0, 1), (smp('plate_b', 0.6, -3), 0, 0.8), (thump(62, 0.34), 0, 0.9), (smp('bell', 0.9, -5), 0.01, 0.5), (clicks(0.5, [0.1, 0.19, 0.28, 0.37], 'L_ratchet', -3, 0.6), 0, 0.6), (smp('rubble', 0.6, -1), 0.06, 0.5)), 0.3, 0.1))
    if name == 'mortar':  # a lid, a cough of pressure, and it is up
        return mix(0.42, (smp('L_canister', 0.3, -3), 0, 0.9), (thump(150, 0.13), 0, 0.9), (smp('chest', 0.1, 6), 0, 0.5), (sweep('mo', 0.38, 700, 5200, True, 0.6), 0.03, 0.55))
    if name == 'shell_hit':
        return hall(mix(0.62, (smp('L_rocket', 0.5, -2), 0, 0.5), (thump(84, 0.24), 0, 1), (steam('sh', 0.5, 0.12, 700, 7000), 0, 0.9), (smp('plate_c', 0.3, -2), 0.01, 0.7), (smp('rubble', 0.4, 5), 0.05, 0.5)), 0.25, 0.1)
    if name == 'cut_in':  # keyed: the shutter bangs open, the pilot's two stabs, the air goes by
        return hall(mix(0.95, (smp('L_door', 0.3, 7), 0, 0.5), (smp('plate_c', 0.2, 2), 0, 0.8), (sweep('ci', 0.7, 1200, 9500, True, 0.45), 0, 0.5), (brass((57, 64, 69), 0.1), 0, 0.9), (brass((64, 69, 76, 81), 0.5), 0.12, 1.1), (pulse(93, 0.4, 0.12, 0.3), 0.12, 0.22), (smp('snare', 0.16, 2), 0.12, 0.6), (smp('cymbal', 0.7, 0), 0.12, 0.3)), 0.25, 0.1)
    if name == 'jet_up':  # the burners catch and it is off the floor
        return mix(0.86, (smp('L_ignite', 0.4, 2), 0, 0.9), (smp('L_rocket', 0.8, 5), 0.03, 0.8), (sweep('ju', 0.84, 500, 7500, True, 0.5), 0, 0.6), (thump(90, 0.16), 0, 0.6))
    if name == 'flyby':  # past the ear: up to it and away, a tone falling as it goes
        t = seconds(0.8)
        bend = 2 ** (-5 / 12 * 1 / (1 + np.exp(-(t - 0.36) / 0.05)))
        tone = np.sin(2 * np.pi * np.cumsum(620 * bend) / RATE) + 0.6 * np.sin(2 * np.pi * np.cumsum(1245 * bend) / RATE) + 0.4 * np.sin(2 * np.pi * np.cumsum(1870 * bend) / RATE)
        near = np.exp(-((t - 0.36) / 0.15) ** 2)
        return (band(noise('fb', 0.8), 600, 6500) * 0.9 + tone * 0.22) * near + mix(0.8, (smp('L_turbine', 0.78, 7, offset=0.3), 0, 0.5)) * near
    if name == 'titan_beam':  # keyed: the chest lamp opens, a chord of light with a grain in it
        t = seconds(1.05)
        body = sum(pulse(p, 1.0, w, 0.15) * v for p, w, v in ((57, 0.5, 0.5), (64, 0.25, 0.4), (69, 0.25, 0.4), (81, 0.12, 0.3)))
        out = mix(1.05, (smp('L_beam', 0.95, 0), 0, 0.9), (body, 0, 0.8), (smp('L_core', 0.6, 3), 0, 0.5), (thump(70, 0.24), 0, 0.8), (sweep('tb', 0.9, 2500, 11000, True, 0.5), 0, 0.5))
        return hall(out * (0.72 + 0.28 * np.sign(np.sin(2 * np.pi * 27 * t)) * np.exp(-t / 0.7)) * env(t, 1.05, 0.002, 0.25), 0.3, 0.1)
    if name == 'tom_hit':  # the four into a blow
        return mix(0.24, (smp('tom', 0.22, 2), 0, 1), (smp('steel_c', 0.08, 4), 0, 0.35), (thump(130, 0.12), 0, 0.5))
    if name == 'brace':  # knees in, valves open
        return mix(0.34, (smp('L_hydro', 0.2, 8), 0, 0.6), (steam('br', 0.3, 0.08), 0.03, 0.6), (smp('latch', 0.1, -4), 0.05, 0.7))
    if name == 'rattle':  # what hangs from the roof goes on after a blow
        out = mix(1.3, (smp('L_chain', 1.1, 3), 0, 0.8))
        for i, at in enumerate(np.cumsum([0.05, 0.11, 0.07, 0.16, 0.12, 0.2, 0.17, 0.2])):
            put(out, smp(('tin', 'pot', 'latch', 'steel_c')[i % 4], 0.14, (4, 7, 2, 9, 5, 8, 3, 6)[i]), at, 0.55 * 0.82 ** i)
        return out
    if name == 'march_loop':  # four beats: boots on every eighth's floor, a street snare over them
        out = np.zeros(len(seconds(4 * B0)))
        for i, v in enumerate((1, 0, .4, .3, .8, 0, .4, 0, 1, 0, .4, .3, .8, .35, .5, .6)):
            if v:
                put(out, smp('snare', 0.1, 3 if v < 0.6 else 1), i * B0 / 4, 0.75 * v)
        for i in range(8):
            put(out, both((smp('kick', 0.16, 2), 0.7), (smp('steel_c', 0.08, -3), 0.35), (smp('shaker', 0.07, 0), 0.5)), i * B0 / 2, 0.8 if i % 2 == 0 else 0.4)
        return forward(out)
    if name == 'mult_shot':  # keyed
        return mix(0.24, (pulse(88, 0.06, 0.25), 0, 0.35), (pulse(81, 0.1, 0.25, decay=0.05), 0.03, 0.35), (smp('L_arc', 0.16, 4), 0, 0.5), (sweep('ms', 0.22, 1500, 9000, True, 0.6), 0, 0.5))
    if name == 'mult_hit':  # keyed: the plate takes it and turns over
        return hall(mix(0.5, (smp('plate_c', 0.16, 4), 0, 0.9), (brass((57, 64, 69, 76), 0.26), 0, 0.9), (chime(93, 0.45), 0, 0.6), (chime(100, 0.4), 0.05, 0.4), (smp('snare', 0.12, 3), 0, 0.5)), 0.2, 0.1)
    if name == 'merge':  # 1.6 s, the four parts at MechStage's six locks; the bang is titan_slam at 1.15 s
        out = mix(1.7, (smp('L_turbine', 1.15, 5, offset=0.4), 0, 0.4), (motor(1.15, 90, 760, 8, 'mg'), 0, 0.5), (sweep('mg', 1.15, 300, 9000, True, 0.55), 0, 0.7), (smp('L_hydro', 0.7, 0), 0, 0.5), (smp('L_hoist', 1.0, -2), 0.1, 0.4))
        for i in range(10):
            put(out, smp('tom', 0.15, i * 0.8), 0.49 + i * 0.066, 0.15 + i * 0.05)
        return hall(out, 0.3, 0)
    if name == 'lock':
        return mix(0.24, (smp('latch', 0.1, 0), 0, 0.8), (smp('steel_a', 0.18, 5), 0.012, 0.7), (clang(820, 0.2), 0.012, 0.4), (thump(120, 0.1), 0.01, 0.5))
    if name == 'titan_slam':
        return hall(mix(1.6, (smp('L_door', 1.0, -3), 0, 0.9), (smp('plate_a', 0.8, -5), 0, 1), (smp('steel_b', 0.6, -5), 0, 0.7), (thump(50, 0.42), 0, 1), (clang(220, 1.3), 0, 0.7), (smp('L_chain', 0.8, 0), 0.1, 0.4), (smp('rubble', 0.7, 0), 0.08, 0.35), (steam('ts', 1.0, 0.3), 0.04, 0.5), (smp('cymbal', 1.2, -6), 0, 0.5)), 0.4, 0.1)
    if name == 'merge_chord':  # keyed: all brass; a stab comes an eighth before it
        return hall(mix(1.25, (brass((57, 64, 69, 76, 81), 1.1), 0, 1.1), (pulse(88, 1.0, 0.25, 0.25), 0, 0.3), (inst('timpani', 45, 0.9), 0, 0.5)), 0.3, 0.1)
    if name == 'robot_fall':  # half a second from the gantry
        return mix(0.52, (smp('L_hoist', 0.4, 5), 0, 0.5), (sweep('fall', 0.5, 700, 6000, False, 0.7), 0, 0.7), (motor(0.5, 1100, 300, 7, 'fa'), 0, 0.3))
    if name == 'order':  # the pilot's arm is out: the chest lamp answers
        return mix(0.4, (smp('toggle2', 0.08, 2), 0, 0.6), (pulse(81, 0.07, 0.5), 0.0, 0.32), (pulse(88, 0.14, 0.5, 0.2), 0.08, 0.36), (chime(93, 0.3), 0.08, 0.4))
    if name == 'plate_press':
        return mix(0.26, (smp('plate_c', 0.16, -3), 0, 0.7), (smp('steel_c', 0.12, 2), 0.01, 0.6), (steam('pp', 0.16, 0.04), 0.02, 0.55), (thump(135, 0.1), 0, 0.4))
    if name == 'lamp':  # keyed: one of the cells fills
        return mix(0.36, (smp('L_arc', 0.14, 6), 0, 0.3), (chime(81, 0.34), 0, 0.7), (chime(88, 0.3), 0.03, 0.4))
    if name == 'power_up':  # keyed: the valve opens and the plate turns over at 0.35
        return mix(0.95, (steam('pu', 0.4, 0.12), 0, 0.5), (smp('L_valve', 0.34, 4), 0, 0.4), *[(pulse(p, 0.1, 0.25), 0.06 + 0.07 * i, 0.3) for i, p in enumerate((69, 76, 81, 88))], (smp('plate_c', 0.14, 5), 0.35, 0.8), (chime(93, 0.5), 0.35, 0.6), (brass((57, 64, 69), 0.4), 0.35, 0.6))
    if name == 'plus_one':  # keyed
        return mix(0.8, (pulse(76, 0.09, 0.25), 0, 0.35), (pulse(81, 0.09, 0.25), 0.1, 0.35), (brass((69, 76), 0.16), 0, 0.5), (brass((64, 69, 76, 81), 0.42), 0.2, 0.9), (chime(93, 0.5), 0.2, 0.5))
    # ── wins ──
    if name == 'line_fly':  # the welding torch runs along the line
        return mix(0.3, (smp('L_weld', 0.28, 3), 0, 0.7), (smp('L_arc', 0.16, 5), 0, 0.6), (sweep('lf', 0.28, 1500, 9000), 0, 0.4), (pulse(81, 0.14, 0.12, decay=0.06), 0, 0.2))
    if name == 'line_hit':  # keyed
        return mix(0.26, (pulse(81, 0.14, 0.25, decay=0.07), 0, 0.4), (chime(93, 0.24), 0, 0.5), (smp('hitA', 0.08, 10), 0, 0.35))
    if name == 'line_win':  # the meter takes it: a drum of digits and its bell
        return mix(0.75, (clicks(0.3, [0.03 * i for i in range(7)], 'tock', 0, 0.8), 0, 0.6), (chime(93, 0.5), 0.2, 0.7), (chime(100, 0.45), 0.2, 0.4), (smp('toggle2', 0.08, 3), 0.2, 0.6))
    if name == 'plate_pop':  # keyed
        return mix(0.34, (smp('plate_c', 0.1, 6), 0, 0.5), (chime(88, 0.32), 0.006, 0.6), (pulse(81, 0.08, 0.5), 0, 0.2))
    if name == 'stab':  # keyed
        return hall(mix(0.36, (brass((57, 64, 69, 76), 0.28), 0, 1), (smp('snare', 0.14, 1), 0, 0.5), (smp('steel_c', 0.14, 2), 0, 0.3)), 0.2, 0.1)
    if name == 'count_tick':
        return mix(0.06, (smp('tock', 0.05, 4), 0, 0.9), (clang(2600, 0.04), 0, 0.3))
    if name == 'board_number':  # keyed
        return hall(mix(1.15, (brass((57, 64, 69, 76, 81), 0.75), 0, 1), (smp('plate_b', 0.4, 2), 0, 0.5), (smp('snare', 0.18, 0), 0, 0.5), (smp('cymbal', 0.9, -4), 0, 0.4), (pulse(88, 0.6, 0.25, 0.25), 0, 0.25), (chime(93, 0.7), 0.03, 0.5)), 0.25, 0)
    if name in ('preview', 'preview_big'):  # the hit is 1.1 s in
        big = name == 'preview_big'
        out = mix(1.95 if big else 1.6, (smp('L_charge', 1.1, 3 if big else 6), 0, 0.5), (sweep('pv' + name, 1.1, 300, 8500, True, 0.6), 0, 0.6), (motor(1.1, 160, 1300 if big else 800, 7, 'pv'), 0, 0.4), (smp('plate_b', 0.4, 0), 1.1, 0.7), (chime(93, 0.5), 1.1, 0.5))
        if big:
            put(out, brass((45, 52, 57, 64), 0.75), 1.1, 1.1)
            put(out, thump(58, 0.34), 1.1, 1)
            for i in range(9):
                put(out, smp('tom', 0.15, i * 0.8), 0.5 + i * 0.066, 0.2 + i * 0.05)
        return out
    if name == 'coin_loop':  # four beats: the amount's drums turning, unpitched
        out = np.zeros(len(seconds(4 * B0)))
        for i in range(16):
            put(out, both((smp('tock', 0.05, (0, 3, 1, 5)[i % 4]), 1), (smp('click', 0.06, 6), 0.5)), i * B0 / 4, 0.8 if i % 4 == 0 else 0.5)
        return out
    if name == 'sky_blast':
        return mix(0.8, (smp('L_rocket', 0.7, 2), 0, 0.7), (steam('sb', 0.7, 0.2, 900), 0, 0.8), (thump(74, 0.28), 0, 0.8), (smp('plate_b', 0.3, -3), 0, 0.4))
    if name.startswith('win_'):
        return win(('big', 'super', 'mega', 'max').index(name[4:]))
    if name == 'haul':
        return haul()
    if name == 'crew_cloth':
        return mix(0.3, (smp('jacket', 0.28, 2), 0, 0.8), (smp('leather', 0.2, 3), 0.03, 0.4))
    if name == 'crew_snap':  # a strap buckle
        return mix(0.16, (smp('leather', 0.12, 6), 0, 0.7), (smp('click', 0.08, 3), 0.02, 0.9))
    raise KeyError(name)


def win(i):
    """BIG, SUPER, MEGA, MAX: the theme's opening line, each level higher and with more of the band. Four beats of it
    and a chord on beat 4 (Win.svelte STING_BPM and CHORD)."""
    b = 60 / WIN_BPM
    up = (0, 2, 4, 7)[i]
    out = np.zeros(len(seconds((2.9, 2.9, 3.1, 4.2)[i])))
    tune = ((76, 0, .5), (76, .5, .25), (81, .75, .25), (81, 1, .5), (85, 1.5, .5), (83, 2, .5), (85, 2.5, .25), (86, 2.75, .25), (83, 3, 1), (88, 4, 2.2))
    for p, at, d in tune:
        put(out, pulse(p + up, d * b * 0.95, 0.25, 0.25 if d >= 1 else 0), at * b, 0.34)
        if i:
            put(out, pulse(p + up + 12, d * b * 0.9, 0.5, 0.2 if d >= 1 else 0), at * b, 0.13 + 0.03 * i)
        put(out, brass((p + up - 12,), d * b), at * b, 0.45 + 0.08 * i)
    for at, ch, d in ((0, (57, 61, 64), .45), (1, (57, 61, 64), .3), (1.5, (57, 61, 66), .3), (2, (57, 62, 66), .45), (3, (56, 59, 64), .9), (4, (57, 61, 64, 69), 2.3)):
        put(out, brass(tuple(p + up for p in ch), d * b), at * b, 0.6 + 0.1 * i)
    for k in range(9):
        put(out, string(33 + up + (0, 0, 0, 0, 5, 5, 7, 7, 0)[k], b * (0.48 if k < 8 else 1.6), False, 2), k * 0.5 * b, 0.4)
        put(out, both((smp('kick', 0.2, 1), 1), (thump(70, 0.16), 0.4)), k * 0.5 * b, 0.45 if k % 2 == 0 else 0)
        put(out, smp('snare', 0.16, 1), k * 0.5 * b, 0.45 if k % 4 == 2 or k == 8 else 0)
        put(out, smp('tamb', 0.1, 1), k * 0.5 * b, 0.22)
    for k in range(6):
        put(out, smp('tom', 0.14, k), (3 + k / 6) * b, 0.28 + 0.06 * k)
    put(out, smp('plate_b', 0.5, 1), 0, 0.45 + 0.1 * i)
    put(out, smp('plate_a', 0.7, -1), 4 * b, 0.5 + 0.1 * i)
    put(out, smp('cymbal', 1.2, -4), 0, 0.4)
    put(out, smp('cymbal', 1.3, -5), 4 * b, 0.5)
    if i >= 1:
        for k in range(6):
            put(out, pulse((69, 73, 76, 81, 85, 88)[k] + up, 0.1, 0.12), (4 + k / 6) * b, 0.16)
    if i >= 2:
        put(out, choir((45 + up, 52 + up, 57 + up), 1.9 * b), 4 * b, 0.9)
        put(out, inst('timpani', 45 + up, 0.9), 4 * b, 0.6)
    if i == 3:  # MAX WIN closes: the robot bows out with steam and one more chord
        put(out, brass((52 + up, 57 + up, 61 + up, 64 + up, 69 + up), 1.3), 6 * b, 1.1)
        put(out, smp('plate_a', 0.9, -4), 6 * b, 0.8)
        put(out, steam('max', 1.3, 0.35), 6.1 * b, 0.4)
        for k, p in enumerate((81, 85, 88, 93, 97)):
            put(out, chime(p + up, 0.8), (6 + k * 0.25) * b, 0.35)
    return hall(out, 0.22, 0.1)


def haul():
    """The round's total: the engines stop, the crew goes home. Resolves on beat 4."""
    b = 60 / HAUL_BPM
    out = np.zeros(len(seconds(3.7)))
    for ch, at, d in (((57, 61, 64), 0, .5), ((57, 61, 64), .75, .25), ((57, 62, 66), 1, .5), ((59, 62, 66), 1.5, .5), ((59, 64, 68), 2, 1), ((56, 62, 64), 3, 1), ((57, 61, 64, 69), 4, 2.6)):
        put(out, brass(ch, d * b * 0.95), at * b, 0.9)
        put(out, smp('snare', 0.14, 1), at * b, 0.35)
    for p, at, d in ((81, 0, .5), (81, .5, .25), (83, .75, .25), (86, 1, .5), (85, 1.5, .5), (83, 2, 1), (80, 3, .5), (83, 3.5, .5), (81, 4, 2.4)):
        put(out, pulse(p, d * b * 0.95, 0.25, 0.22 if d >= 1 else 0), at * b, 0.34)
    for k in range(8):
        put(out, string((33, 33, 38, 38, 40, 40, 40, 40)[k], 0.45 * b), k * 0.5 * b, 0.35)
    put(out, string(33, 1.4), 4 * b, 0.4)
    put(out, smp('plate_a', 0.6, 0), 4 * b, 0.5)
    put(out, smp('cymbal', 1.1, -4), 4 * b, 0.45)
    put(out, motor(1.2, 620, 130, 6, 'off'), 4.6 * b, 0.2)
    put(out, steam('off', 0.9, 0.25), 5.2 * b, 0.28)
    return hall(out, 0.22, 0.1)


# ── music ────────────────────────────────────────────────────────────────────

class Song:
    """A stereo loop of whole bars: what rings past the end comes back in at the start."""

    def __init__(self, bpm, bars):
        self.six = 60 / bpm / 4
        self.n = round(bars * 16 * self.six * RATE)
        self.buf = np.zeros((2, self.n + 3 * RATE))

    def put(self, part, bar, step, level, pan=0.0, late=0.0):
        start = round((bar * 16 + step) * self.six * RATE)
        angle = (pan + 1) * np.pi / 4
        for ch, (gain, lag) in enumerate(((np.cos(angle) * 1.414, max(0, late)), (np.sin(angle) * 1.414, max(0, -late)))):
            at = start + round(lag * RATE)
            self.buf[ch, at:at + len(part)] += part * (level * gain)

    def tune(self, bar, notes, voice, level, pan=0.0, late=0.0, up=0):
        for step, d, p in notes:
            self.put(voice(p + up, d * self.six * 0.97), bar, step, level, pan, late)

    def done(self):
        wet = np.stack([fftconvolve(self.buf[c], room(0.9, f'song{c}', 300, 6000))[:self.buf.shape[1]] for c in (0, 1)])
        x = self.buf + 0.22 * wet
        out = x[:, :self.n].copy()
        out[:, :x.shape[1] - self.n] += x[:, self.n:]
        out = out + 0.35 * np.stack([high(c, 2500) for c in out])
        out = out / np.percentile(np.abs(out), 99.8) * 0.72
        return np.tanh(out) / np.tanh(1)


@lru_cache(maxsize=None)
def drum(kind):
    if kind == 'kick':
        return both((smp('kick', 0.24, 1), 0.7), (thump(62, 0.22), 0.7))
    if kind == 'snare':
        return smp('snare', 0.22, 0) * 0.9 + band(noise('sn', 0.22), 1500, 7000) * np.exp(-seconds(0.22) / 0.05) * 0.25
    if kind == 'open':
        return both((high(noise('open', 0.26), 6000) * np.exp(-seconds(0.26) / 0.08), 0.3), (smp('hat', 0.2, 1), 0.5))
    if kind.startswith('tom'):
        return smp('tom', 0.3, float(kind[3:]))
    if kind == 'anvil':
        return smp('steel_b', 0.2, 4) * 0.6 + clang(900, 0.2) * 0.5
    return smp(kind, {'cymbal': 1.6, 'hat': 0.07, 'tamb': 0.12, 'shaker': 0.08}[kind], 0)


lead = lambda p, d: pulse(p, d, 0.25, 0.22, -1.0)
soft = lambda p, d: pulse(p, d, 0.5, 0.18, -0.5)
horns = lambda p, d: brass((p - 12,), d)
bows = lambda p, d: bow(p, d)
MAJ, MIN = (0, 4, 7), (0, 3, 7)

THEME = (  # (step, sixteenths, midi) for eight bars
    ((0, 3, 76), (3, 1, 76), (4, 4, 81), (8, 6, 85), (14, 2, 83)), ((0, 6, 86), (6, 2, 85), (8, 8, 81)),
    ((0, 4, 83), (4, 2, 83), (6, 2, 85), (8, 4, 83), (12, 4, 80)), ((0, 10, 81), (12, 2, 76), (14, 2, 80)),
    ((0, 4, 81), (4, 4, 85), (8, 6, 88), (14, 2, 86)), ((0, 6, 86), (6, 2, 85), (8, 4, 83), (12, 4, 81)),
    ((0, 4, 83), (4, 4, 85), (8, 4, 86), (12, 4, 88)), ((0, 8, 88), (8, 2, 83), (10, 2, 86), (12, 2, 85), (14, 2, 83)))
THEME_CHORDS = ((57, MAJ), (62, MAJ), (64, MAJ), (57, MAJ), (54, MIN), (62, MAJ), (59, MIN), (64, MAJ))
BRIDGE = (
    ((0, 6, 78), (6, 2, 81), (8, 8, 86)), ((0, 6, 80), (6, 2, 83), (8, 8, 88)), ((0, 4, 88), (4, 4, 85), (8, 4, 80), (12, 4, 85)), ((0, 12, 81),),
    ((0, 4, 83), (4, 4, 86), (8, 4, 85), (12, 4, 83)), ((0, 4, 80), (4, 4, 83), (8, 4, 86), (12, 4, 85)), ((0, 12, 81),), ())
BRIDGE_CHORDS = ((62, MAJ), (64, MAJ), (61, MIN), (54, MIN), (59, MIN), (64, MAJ), (57, MAJ), (64, MAJ))
RUSH = (
    ((0, 3, 72), (3, 3, 72), (6, 2, 75), (8, 6, 77), (14, 2, 75)), ((0, 3, 80), (3, 3, 79), (6, 2, 77), (8, 8, 72)),
    ((0, 3, 73), (3, 3, 73), (6, 2, 77), (8, 6, 80), (14, 2, 79)), ((0, 3, 79), (3, 3, 77), (6, 2, 75), (8, 8, 79)),
    ((0, 3, 80), (3, 3, 80), (6, 2, 82), (8, 6, 84), (14, 2, 82)), ((0, 3, 82), (3, 3, 80), (6, 2, 79), (8, 8, 77)),
    ((0, 4, 80), (4, 4, 77), (8, 4, 80), (12, 4, 84)), ((0, 8, 79), (8, 4, 76), (12, 4, 79)))
RUSH_CHORDS = ((53, MIN), (53, MIN), (61, MAJ), (63, MAJ), (53, MIN), (58, MIN), (61, MAJ), (60, MAJ))
TITAN = (
    ((0, 8, 73), (8, 4, 78), (12, 4, 80)), ((0, 12, 81), (12, 4, 80)), ((0, 8, 78), (8, 8, 74)), ((0, 12, 77), (12, 4, 80)),
    ((0, 8, 81), (8, 4, 83), (12, 4, 85)), ((0, 8, 86), (8, 8, 81)), ((0, 8, 83), (8, 8, 80)), ((0, 12, 85), (12, 4, 80)))
TITAN_CHORDS = ((54, MIN), (62, MAJ), (59, MIN), (61, MAJ), (54, MIN), (62, MAJ), (64, MAJ), (61, MAJ))


def triad(root, kind):
    return tuple(root + i for i in kind)


def arps(s, bar, ch, level, up=12, order=(0, 1, 2, 3, 2, 1, 0, 2), duty=0.125):
    tones = (*ch, ch[0] + 12)
    for k in range(16):
        note = pulse(tones[order[k % 8]] + up, s.six * 0.9, duty, decay=0.07)
        s.put(note, bar, k, level * (1 if k % 4 == 0 else 0.7), -0.55 if k % 2 else 0.55)


def fill(s, bar, level=0.34):
    for k in range(6):
        s.put(drum(f'tom{5 - 2 * k}'), bar, 10 + k, level, (k - 2.5) / 4)
    s.put(drum('snare'), bar, 15, level * 0.8)


def music_base():
    s = Song(116, 32)
    for bar in range(32):
        part = bar // 8
        root, kind = (BRIDGE_CHORDS if part == 2 else THEME_CHORDS)[bar % 8]
        ch = triad(root, kind)
        calm = part == 2
        arps(s, bar, ch, 0.09 if calm else 0.12)
        low_root = root - 24 if root - 24 >= 30 else root - 12
        for k, add, d in ((0, 0, 3), (3, 0, 1), (6, 7, 2), (8, 12, 2), (10, 7, 2), (12, 0, 2), (14, 7, 2)) if not calm else ((0, 0, 6), (8, 7, 3), (12, 12, 3)):
            s.put(string(low_root + add, d * s.six * 0.95, False, 1.8), bar, k, 0.42)
        for k in range(16):
            if k in (0, 8) or (k == 10 and not calm) or (k == 7 and part == 3):
                s.put(drum('kick'), bar, k, 0.5)
            if k in (4, 12) and not calm:
                s.put(drum('snare'), bar, k, 0.42)
            if k % 2 == 0:
                s.put(drum('open' if k % 8 == 6 and not calm else 'hat'), bar, k, 0.2 if k % 4 == 2 else 0.13, 0.3)
            if k % 4 == 2 and part in (1, 3):
                s.put(drum('tamb'), bar, k, 0.2, -0.4)
        if calm:  # work goes on in the hangar: a hammer two doors down
            s.put(drum('anvil'), bar, 4, 0.1, 0.6)
            s.put(drum('anvil'), bar, 12, 0.13, 0.5)
            s.tune(bar, BRIDGE[bar % 8], soft, 0.24)
            s.tune(bar, [(0, 16, ch[0]), (0, 16, ch[2])], bows, 0.34, -0.3, 0.008)
            if bar % 8 == 7:
                for k, c in ((0, (64, 68, 71)), (4, (66, 69, 74)), (8, (68, 71, 76))):
                    s.put(brass(c, (4 if k < 8 else 7) * s.six), bar, k, 0.5, 0.2)
        elif part == 0:
            s.tune(bar, THEME[bar % 8], lead, 0.26)
        else:
            s.tune(bar, THEME[bar % 8], lead, 0.27)
            if part == 3:
                s.tune(bar, THEME[bar % 8], lead, 0.1, 0.5, 0.012, 12)
                s.tune(bar, THEME[bar % 8], horns, 0.32, -0.35, 0.006)
            for k, d in ((0, 2), (6, 1), (10, 2)) if bar % 2 == 0 else ((2, 1), (8, 2), (11, 1)):
                s.put(brass(ch, d * s.six), bar, k, 0.38, 0.3)
            if part == 3:
                s.tune(bar, [(0, 16, ch[1] + 12), (0, 16, ch[2] + 12)], bows, 0.26, 0.4, -0.008)
        if bar % 8 == 0:
            s.put(drum('cymbal'), bar, 0, 0.35, -0.3)
        if bar % 8 == 7:
            fill(s, bar)
    return s.done(), 116


def music_rush():
    s = Song(138, 40)
    for bar in range(40):
        part = bar // 8
        root, kind = RUSH_CHORDS[bar % 8]
        ch = triad(root, kind)
        down = part == 3
        low_root = root - 12 if root < 58 else root - 24
        arps(s, bar, ch, 0.12 if part in (0, 3) else 0.09, 12 if part != 4 else 24, (0, 2, 3, 2, 1, 2, 3, 2))
        for k in range(16):
            if k % 2 == 0 and not (down and k % 4):
                s.put(string(low_root + (12 if k in (6, 14) else 0), s.six * 1.8, True if k % 4 else False, 2.2), bar, k, 0.42)
            if (k % 4 == 0 and not down) or k in ((6,) if part in (2, 4) else (0,)):
                s.put(drum('kick'), bar, k, 0.5)
            if k in (4, 12) and not down or (bar % 4 == 3 and k == 15):
                s.put(drum('snare'), bar, k, 0.44)
            s.put(drum('hat'), bar, k, 0.2 if k % 4 == 2 else 0.09, 0.3)
            if down and k in (0, 3, 6, 10, 12):
                s.put(drum(f'tom{(-4, 0, 3, 0, -4)[(0, 3, 6, 10, 12).index(k)]}'), bar, k, 0.34, 0.2 if k % 2 else -0.2)
        hits = ((0, 2), (3, 2), (6, 1)) if bar % 2 == 0 else ((0, 1), (6, 2), (10, 1), (12, 3))
        if part in (0, 2, 4):
            for k, d in hits:
                s.put(brass(ch, d * s.six), bar, k, 0.48 if part else 0.56, 0.25)
        if part in (1, 2, 4):
            s.tune(bar, RUSH[bar % 8], lead, 0.27, -0.05)
        if part in (2, 4):
            s.tune(bar, RUSH[bar % 8], horns, 0.34, -0.35, 0.006)
        if part == 4:
            s.tune(bar, RUSH[bar % 8], lead, 0.1, 0.5, 0.012, 12)
        if down:
            s.tune(bar, [(0, 16, p) for p in ch], bows, 0.34, 0.3, 0.008)
            s.tune(bar, [(0, 14, ch[0] + 12 if bar % 2 else ch[2])], horns, 0.3, -0.3)
        if bar % 8 == 0:
            s.put(drum('cymbal'), bar, 0, 0.38, -0.3)
        if bar % 8 == 7:
            fill(s, bar)
    return s.done(), 138


def music_titan():
    s = Song(144, 40)
    for bar in range(40):
        part = bar // 8
        root, kind = TITAN_CHORDS[bar % 8]
        ch = triad(root, kind)
        half = part == 3
        low_root = root - 12 if root < 57 else root - 24
        for k in range(16):  # the gallop
            if k % 4 != 1 and not half or half and k in (0, 6, 8):
                s.put(string(low_root, s.six * (1.8 if k % 4 == 0 else 0.9), k % 4 != 0, 2.4), bar, k, 0.44 if k % 4 == 0 else 0.3)
            if k % 4 == 2 and part in (1, 2, 4):
                s.put(string(low_root + 12, s.six * 0.9, True, 5, 220) + string(low_root + 19, s.six * 0.9, True, 5, 220), bar, k, 0.13, 0.5)
            if k in (0, 8) or (k in (6, 14) and not half):
                s.put(drum('kick'), bar, k, 0.5)
            if k == 8 if half else k in (4, 12):
                s.put(drum('snare'), bar, k, 0.46)
            if k % 2 == 0:
                s.put(drum('hat'), bar, k, 0.18 if k % 4 == 2 else 0.1, 0.3)
        for k, v in ((0, 0.42), (10, 0.22), (12, 0.3)) if bar % 2 == 0 else ((0, 0.4), (8, 0.24), (11, 0.24), (14, 0.32)):
            s.put(inst('timpani', low_root + (12 if low_root < 42 else 0), 0.9), bar, k, v, -0.2)
        if part in (0, 3, 4) or bar % 2:
            arps(s, bar, ch, 0.1 if part != 2 else 0.07, 12, (0, 1, 2, 3, 3, 2, 1, 2))
        voices = {0: (), 1: ((horns, 0.5, 0.0, 0), (lead, 0.14, 0.3, 0)), 2: ((horns, 0.42, -0.2, 0), (lead, 0.24, 0.2, 0)), 3: ((soft, 0.24, 0.0, 0),), 4: ((horns, 0.46, -0.2, 0), (lead, 0.24, 0.1, 0), (lead, 0.1, 0.5, 12))}[part]
        for voice, v, pan, up in voices:
            s.tune(bar, TITAN[bar % 8], voice, v, pan, 0.0, up)
        if part in (0, 2, 4):
            s.put(choir(tuple(p - 12 for p in ch), 15.5 * s.six), bar, 0, 0.55 if part == 0 else 0.42, 0.25)
        if part in (0, 1, 4):
            for k, d in ((0, 3), (6, 1), (8, 1)) if bar % 2 == 0 else ((0, 2), (12, 3)):
                s.put(brass(ch, d * s.six), bar, k, 0.44, 0.3)
        if half:
            s.tune(bar, [(0, 16, p) for p in ch], bows, 0.34, -0.3, 0.008)
        if bar % 8 == 0:
            s.put(drum('cymbal'), bar, 0, 0.4, -0.3)
        if bar % 8 == 7:
            fill(s, bar, 0.36)
    return s.done(), 144


SONGS = {'bgm_base': music_base, 'bgm_rush': music_rush, 'bgm_titan': music_titan}


# ── output ───────────────────────────────────────────────────────────────────

def encode(path, x, bitrate='96k'):
    """x: mono, or (2, n)"""
    x = np.atleast_2d(x)
    pcm = np.rint(np.clip(x - x.mean(axis=1, keepdims=True), -1, 1) * 32767).astype('<i2').T.tobytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == '.wav':
        with wave.open(str(path), 'wb') as stream:
            stream.setparams((len(x), 2, RATE, 0, 'NONE', 'not compressed'))
            stream.writeframes(pcm)
    else:
        subprocess.run([FFMPEG, '-y', '-v', 'error', '-f', 's16le', '-ar', str(RATE), '-ac', str(len(x)), '-i', '-', '-c:a', 'aac', '-b:a', bitrate,
                        '-movflags', '+faststart', '-map_metadata', '-1', str(path)], input=pcm, check=True)


def loudness(x, window=0.1):
    """the loudest `window` seconds, A-weighted, dB full scale"""
    n = len(x)
    f2 = np.fft.rfftfreq(n, 1 / RATE) ** 2
    weight = 1.2589 * 12194 ** 2 * f2 ** 2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2) + 1e-9)
    y = np.fft.irfft(np.fft.rfft(x) * weight, n)
    w = min(n, round(window * RATE))
    total = np.concatenate([[0], np.cumsum(y ** 2)])
    return 10 * np.log10((total[w:] - total[:-w]).max() / w + 1e-12)


# callers' volumes only shade these: growing > the core > wins > stops > steps > the room
TARGET = {
    'btn': -22, 'spin': -18, 'count_tick': -22, 'reel_bed': -21.5, 'coin_loop': -23, 'tease_loop': -20, 'tease_rise': -16, 'yank': -19, 'crew_cloth': -25, 'crew_snap': -22,
    'reel_heavy': -13.5, 'reel_5': -13.5, 'land_note': -16.5, 'line_fly': -20, 'line_hit': -17, 'line_win': -15, 'plate_pop': -16, 'stab': -13, 'board_number': -13, 'doors': -15, 'order': -17, 'lamp': -17,
    'plate_press': -17, 'lock': -15, 'robot_fall': -17, 'robot_slam': -12, 'titan_slam': -11, 'merge': -14, 'merge_chord': -12.5, 'power_up': -13.5, 'plus_one': -13.5,
    'sky_blast': -15, 'name_stamp': -16, 'haul': -13, 'feature_bell': -16, 'trigger_big': -12, 'step_titan': -14,
    'brace': -18, 'cut_in': -13, 'flyby': -16.5, 'jet_up': -16, 'march_loop': -19.5, 'mortar': -16, 'mult_hit': -13, 'mult_shot': -17, 'rattle': -20, 'shell_hit': -13.5, 'titan_beam': -14, 'tom_hit': -16}
FAMILY = {'reel_': -15, 'act_': -17, 'drop_': -17, 'step_': -16.5, 'absorb_': -14, 'grow_': -13, 'boot_': -14.5, 'win_': -12.5, 'skill_': -12.5}
LOOPS = {'march_loop', 'coin_loop', 'tease_loop', 'reel_bed'}
ROBOTS = ('rhino', 'falcon', 'tortoise')
CUES = [*dict.fromkeys([*TARGET, 'buy_confirm', 'arm_scramble', 'arm_hangar', 'trigger', 'name_hit', 'preview', 'preview_big',
        *(f'reel_{i}' for i in range(1, 6)), *(f'scatter_{i}' for i in range(1, 6)),
        *(f'act_{k}' for k in ('visor', 'drill', 'fist', 'fire', 'radio', 'oil', 'gear', 'spring', 'wrench', 'magnet', 'core')),
        *(f'drop_{k}' for k in ('metal', 'tin', 'case', 'glass')),
        *(f'{k}_{r}' for k in ('boot', 'step', 'absorb', 'grow', 'skill') for r in ROBOTS), 'absorb_titan',
        *(f'win_{k}' for k in ('big', 'super', 'mega', 'max'))])]


def target(name):
    return TARGET.get(name) or next((v for k, v in FAMILY.items() if name.startswith(k)), -14.5)


def level(x, want, ceiling):
    x = x / max(1e-6, np.max(np.abs(x))) * ceiling
    for _ in range(4):
        x = x * 10 ** (min(5, want - loudness(x)) / 20)
        if np.max(np.abs(x)) > ceiling:
            x = np.tanh(x / ceiling) * ceiling
    return x


def measure(x):
    spec = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    total = max(1e-12, spec.sum())
    return {'loud': round(float(loudness(x)), 1), 'peak': round(float(np.max(np.abs(x))), 2), 'band1to4k': round(float(spec[(f > 1000) & (f < 4000)].sum() / total), 3), 'below400': round(float(spec[f < 400].sum() / total), 3)}


def job(name):
    if name in SONGS:
        x, bpm = SONGS[name]()
        mono = x.mean(axis=0)
        gain = 10 ** ((-18.5 - loudness(mono, 3.0)) / 20)
        x = np.clip(x * gain, -0.8, 0.8)
        encode(OUT / f'{name}.m4a', x, '96k')
        (OUT / f'{name}.json').write_text(json.dumps({'bpm': bpm, 'start': 0, 'end': x.shape[1] / RATE}) + '\n', encoding='utf-8')
        return {'file': f'{name}.m4a', 'seconds': round(x.shape[1] / RATE, 3), **measure(x.mean(axis=0))}, sorted(used)
    x = cue(name)
    x = x + 0.3 * high(x, 1500)
    if name not in LOOPS:
        n = min(len(x) // 4, round(0.02 * RATE))
        x[-n:] *= np.linspace(1, 0, n)
    # loops stay wav: AAC pads the ends and the seam would click
    rel = f"sfx/{name}.{'m4a' if len(x) > 0.9 * RATE and name not in LOOPS else 'wav'}"
    x = level(x, target(name), 0.62 if rel.endswith('m4a') else 0.85)
    encode(OUT / rel, x)
    return {'file': rel, 'seconds': round(len(x) / RATE, 3), **measure(x)}, sorted(used)


def licences(kinds):
    catalog = json.loads((LIBRARY / 'cc0-raw/catalog.json').read_text(encoding='utf-8'))
    items = {item['path']: item for pack in catalog for item in pack['files']}
    rows = []
    for kind in sorted(kinds):
        path = SAMPLES[kind][0]
        if path.startswith('lumina:'):
            info = json.loads((SOURCE / 'lumina' / f'{path[7:]}.json').read_text(encoding='utf-8')) if (SOURCE / 'lumina' / f'{path[7:]}.json').exists() else {}
            rows.append({'kind': kind, 'source': f'Lumina SFX recipe render {path[7:]}', 'license': 'Lumina SFX licence (single shipped renders)', 'credits': info.get('credits', [])})
            continue
        row = {'kind': kind, 'license': 'CC0-1.0', 'sha256': hashlib.sha256((LIBRARY / path).read_bytes()).hexdigest()}
        row |= {'source_url': items[path]['download_url'], 'author': items[path]['author']} if path.startswith('cc0-raw/') else {'source_url': f"https://kenney.nl/assets/{path.split('/')[1]}", 'file': Path(path).name, 'author': 'Kenney (kenney.nl)'}
        rows.append(row)
    return rows


def main():
    asked = sys.argv[1:]
    names = asked or [*SONGS, *CUES]
    with ProcessPoolExecutor(6) as pool:
        done = list(pool.map(job, names))
    rows = [row for row, _ in done]
    for row in rows if asked else []:
        print(row)
    if asked:
        return
    kinds = {k for _, ks in done for k in ks}
    (SOURCE / 'LICENSES.json').write_text(json.dumps({'note': 'Every output file is a new mix: recordings are resampled, filtered and layered with synthesised parts.', 'sources': licences(kinds)}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    weak = [(r['file'], r['band1to4k']) for r in rows if r['band1to4k'] < 0.12]
    off = [(r['file'], r['loud'], target(Path(r['file']).stem)) for r in rows if not r['file'].startswith('bgm') and abs(r['loud'] - target(Path(r['file']).stem)) > 1.5]
    (SOURCE / 'validation.json').write_text(json.dumps({'weak1to4k': weak, 'rows': rows}, indent=1) + '\n', encoding='utf-8')
    hashes = [hashlib.sha256((OUT / r['file']).read_bytes()).hexdigest() for r in rows]
    assert len(set(hashes)) == len(hashes), 'two cues came out identical'
    size = sum((OUT / r['file']).stat().st_size for r in rows)
    print(f'{len(rows)} files, {size / 1e6:.2f} MB; weak 1-4 kHz: {weak}; off target: {off}')


if __name__ == '__main__':
    main()
