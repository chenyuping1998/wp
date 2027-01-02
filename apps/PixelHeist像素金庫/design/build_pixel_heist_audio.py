"""Pixel Heist's own sound pack (音效需求單 2026-12-26): an 80s heist film over a synth-funk band.

Real CC0 recordings and single Lumina renders (wp/library/sounds) are resampled, cut, layered and mixed with
synthesised parts; no file is shared with Hero Squad, KO Arcade or Zombie Siege (checked at the end).

Every pitched cue is rooted on F, so game/musicClock.ts stepRate() can walk it up the key of the playing track:
  bgm_base   F minor      104 bpm  funk bass, finger snaps, synth brass
  bgm_hold   F minor      116 bpm  the same crew against a ticking clock (Hold & Spin)
  bgm_vault  A flat minor 120 bpm  gears turning (SUPER / MEGA)

Each of the crew has their own hand: hacker keys and data blips, locksmith dial, picks and key ring,
demolition plunger, crowbar and boot. The crew's lines are recorded by build_crew_voices.py.

Run:  python design/build_pixel_heist_audio.py      (about half a minute, four processes)
"""

import hashlib
import json
import subprocess
import wave
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from scipy.signal import butter, sosfilt

APP = Path(__file__).resolve().parents[1]
LIBRARY = APP.parents[1] / 'library/sounds'
SOURCE = APP / 'design/source/pixel_heist_audio'
OUT = APP / 'static/assets/audio/pixel_heist'
RATE = 44100
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
CREW = ('hacker', 'locksmith', 'demolition')
K = 'kenney/{}/Audio/{}.ogg'.format

# kind -> (file under library/sounds, root midi for pitched instruments or None)
SAMPLES = {
    'horn': ('cc0-raw/VSCO-2-CE/MOHorn_sus_C3_v1_1.wav', 48),
    'trumpet': ('cc0-raw/VSCO-2-CE/Sum_SHTrumpet_stac_C3_v1_rr1.wav', 48),
    'bass': ('cc0-raw/VSCO-2-CE/BKCtbss_Pizz_A1_v1_rr1.wav', 33),
    'clav': ('cc0-raw/VCSL/Clavisynth_C4_vl2.wav', 60),
    'epiano': ('cc0-raw/VCSL/FMPiano_C4_vl3.wav', 60),
    'epianoL': ('cc0-raw/VCSL/FMPiano_C3_vl2.wav', 48),
    'marimba': ('cc0-raw/VCSL/Marimba_hit_Outrigger_C4_med_01.wav', 60),
    'timpani': ('cc0-raw/VCSL/Timpani1_Hit_v3_rr3_Sum.wav', None),
    'kick': ('cc0-raw/VCSL/BDrumNew_hit_v5_rr1_Sum.wav', None),
    'snare': ('cc0-raw/VCSL/snare_f1.wav', None),
    'hat': ('cc0-raw/VCSL/HiHat_HitC_v3_rr1_Mid.wav', None),
    'shaker': ('cc0-raw/VCSL/LShaker_Hit_rr1_Mid.wav', None),
    'clap': ('cc0-raw/VCSL/Clap_rr1.wav', None),
    'cymbal': ('cc0-raw/VCSL/Fing_Cymb.wav', None),
    'click': (K('rpg-audio', 'metalClick'), None),
    'latch': (K('rpg-audio', 'metalLatch'), None),
    'cloth': (K('rpg-audio', 'cloth2'), None),
    'leather': (K('rpg-audio', 'handleSmallLeather'), None),
    'coins': (K('rpg-audio', 'handleCoins'), None),
    'coins2': (K('rpg-audio', 'handleCoins2'), None),
    'page': (K('rpg-audio', 'bookFlip3'), None),
    'pot': (K('rpg-audio', 'metalPot2'), None),
    'doorA': (K('sci-fi-sounds', 'doorOpen_001'), None),
    'doorB': (K('sci-fi-sounds', 'doorClose_002'), None),
    'engine': (K('sci-fi-sounds', 'engineCircular_002'), None),
    'boom': (K('sci-fi-sounds', 'explosionCrunch_002'), None),
    'boomL': (K('sci-fi-sounds', 'lowFrequency_explosion_001'), None),
    'data': (K('sci-fi-sounds', 'computerNoise_002'), None),
    'plateL': (K('impact-sounds', 'impactPlate_light_001'), None),
    'plateH': (K('impact-sounds', 'impactPlate_heavy_002'), None),
    'metalL': (K('impact-sounds', 'impactMetal_light_003'), None),
    'metalM': (K('impact-sounds', 'impactMetal_medium_002'), None),
    'metalH': (K('impact-sounds', 'impactMetal_heavy_001'), None),
    'tin': (K('impact-sounds', 'impactTin_medium_002'), None),
    'bell': (K('impact-sounds', 'impactBell_heavy_004'), None),
    'glass': (K('impact-sounds', 'impactGlass_light_000'), None),
    'step': (K('impact-sounds', 'footstep_concrete_002'), None),
    'soft': (K('impact-sounds', 'impactSoft_medium_001'), None),
    'dial': (K('interface-sounds', 'tick_002'), None),
    'dial2': (K('interface-sounds', 'click_003'), None),
    'switch': (K('interface-sounds', 'switch_004'), None),
    'toggle': (K('interface-sounds', 'toggle_002'), None),
    'bills': (K('casino-audio', 'card-slide-3'), None),
    'bills2': (K('casino-audio', 'card-fan-1'), None),
    'chips': (K('casino-audio', 'chips-stack-2'), None),
    'L_turn': ('lumina:ph-key-turn', None),
    'L_blast': ('lumina:ph-blast-door', None),
    'L_flash': ('lumina:ph-blast-flash', None),
    'L_key': ('lumina:ph-key-return', None),
    'L_clock': ('lumina:ph-clockwork', None),
}
# phone speakers drop everything under about 400 Hz: cut there, let the air layer carry the hit
LOWCUT = {'timpani': 150, 'kick': 90, 'snare': 200, 'cloth': 350, 'leather': 350, 'boom': 160, 'boomL': 120, 'plateL': 260,
          'plateH': 200, 'metalL': 260, 'metalM': 240, 'metalH': 200, 'tin': 260, 'step': 280, 'soft': 260, 'doorA': 260,
          'doorB': 220, 'engine': 260, 'L_blast': 160, 'L_flash': 160, 'pot': 260}

used: set[str] = set()


# ── synthesis ────────────────────────────────────────────────────────────────

def seconds(duration):
    return np.arange(max(1, round(duration * RATE))) / RATE


def env(t, duration, attack=0.006, release=0.08):
    return np.clip(np.minimum(t / attack, (duration - t) / release), 0, 1)


def tone(midi, duration, *, shape='pulse', duty=0.25, slide=0.0, release=0.08, decay=0.0, vibrato=0.0):
    t = seconds(duration)
    pitch = midi + slide * t / duration + vibrato * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.25)
    phase = np.cumsum(440 * 2 ** ((pitch - 69) / 12)) / RATE
    if shape == 'triangle':
        wave_ = 1 - 4 * np.abs(phase % 1 - 0.5)
    elif shape == 'saw':
        top = int(min(24, 14000 / (440 * 2 ** ((midi - 69) / 12))))
        wave_ = sum(np.sin(2 * np.pi * phase * k) / k for k in range(1, max(2, top))) * 0.6
    elif shape == 'sine':
        wave_ = np.sin(2 * np.pi * phase)
    else:
        # band-limited pulse: harmonic k has amplitude sin(pi k duty)/k
        top = int(min(24, 16000 / (440 * 2 ** ((midi - 69) / 12))))
        wave_ = sum(np.sin(2 * np.pi * phase * k) * np.sin(np.pi * k * duty) / k for k in range(1, max(2, top)))
        wave_ = wave_ * 1.4
    out = wave_ * env(t, duration, release=release)
    if decay:
        out *= np.exp(-t / decay)
    return out


def noise(name, duration):
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:4], 'little'))
    return rng.standard_normal(len(seconds(duration)))


def band(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], btype='band', fs=RATE, output='sos'), x)


def high(x, f):
    return sosfilt(butter(2, f, btype='high', fs=RATE, output='sos'), x)


def whoosh(name, duration, lo=600, hi=5000, up=True):
    """Noise swept through a moving band (four overlapping bands cross-faded)."""
    t = seconds(duration)
    n = noise(name, duration)
    edges = np.geomspace(lo, hi, 5)
    out = np.zeros_like(t)
    u = t / duration if up else 1 - t / duration
    for i in range(4):
        weight = np.clip(1 - np.abs(u * 3 - i), 0, 1)
        out += band(n, edges[i], edges[i + 1]) * weight
    return out * np.sin(np.pi * t / duration) ** 1.4


@lru_cache(maxsize=None)
def raw(kind):
    path, _ = SAMPLES[kind]
    used.add(kind)
    file = SOURCE / 'lumina' / f'{path[7:]}.wav' if path.startswith('lumina:') else LIBRARY / path
    cmd = [FFMPEG, '-v', 'error', '-i', str(file), '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-']
    audio = np.frombuffer(subprocess.check_output(cmd), dtype='<f4').astype(np.float64)
    # trim leading silence so every hit lands on its put() time
    start = int(np.argmax(np.abs(audio) > 0.02 * np.max(np.abs(audio))))
    audio = audio[max(0, start - 30):]
    return audio / max(1e-4, np.max(np.abs(audio)))


def smp(kind, duration, shift=0.0, *, offset=0.0, air=0.0):
    """A recording, resampled `shift` semitones, faded to `duration`."""
    rec = raw(kind)
    idx = offset * RATE + np.arange(len(seconds(duration))) * 2 ** (shift / 12)
    out = np.interp(idx, np.arange(len(rec)), rec, right=0)
    if kind in LOWCUT:
        out = high(out, LOWCUT[kind]) * 0.92 + out * 0.08
        air = max(air, 0.6)
    if air:
        out = out + air * high(out, 1800)
    return out * env(seconds(duration), duration, attack=0.002, release=min(0.06, duration / 3))


def inst(kind, midi, duration, **kw):
    root = SAMPLES[kind][1]
    return smp(kind, duration, midi - root, **kw)


def put(buf, part, at, level=1.0):
    start = round(at * RATE)
    n = min(len(part), len(buf) - start)
    if n > 0 and start >= 0:
        buf[start:start + n] += part[:n] * level


def blank(duration):
    return np.zeros(len(seconds(duration)))



# ── small tools ──────────────────────────────────────────────────────────────

F = 65  # F4: the root of every stepped cue


def beep(midi, duration=0.07, level=0.4, duty=0.5):
    return tone(midi, duration, duty=duty, release=min(0.03, duration / 2)) * level


def ding(midi, duration=0.5, level=1.0):
    """A small struck bell: three partials and the attack of a real one."""
    t = seconds(duration)
    f = 440 * 2 ** ((midi - 69) / 12)
    out = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in ((1, 0.5, 0.2), (2.76, 0.3, 0.09), (5.4, 0.16, 0.04)))
    out[:len(seconds(0.09))] += smp('glass', 0.09, 5) * 0.3
    return out * env(t, duration, attack=0.001) * level


def snap(level=1.0):
    """Finger snap: a clap cut to its crack, ringing at 2.2 kHz."""
    d = 0.14
    t = seconds(d)
    out = band(smp('clap', d, 5), 1200, 6000) * 0.8
    return (out + band(noise('snap', d), 1900, 2700) * np.exp(-t / 0.018) * 1.6) * level


def thud(level=1.0, pitch=90, duration=0.3):
    t = seconds(duration)
    sweep = np.sin(2 * np.pi * np.cumsum(pitch * (1 + 1.6 * np.exp(-t / 0.02))) / RATE) * np.exp(-t / 0.08)
    return (sweep * 0.8 + band(noise('thud', duration), 1000, 3500) * np.exp(-t / 0.012) * 0.7) * level


def brass(pitches, duration, level=1.0, fall=0.0):
    """Synth brass: detuned saws through an opening filter, a real trumpet on top."""
    out = blank(duration)
    for p in pitches:
        for cents in (-0.08, 0.07):
            out += tone(p + cents, duration, shape='saw', slide=-fall, release=min(0.08, duration / 3)) * 0.16
        out += inst('trumpet', p, duration) * 0.12
    t = seconds(duration)
    dull = band(out, 150, 1500)
    return (dull + (out - dull) * np.minimum(1, t / 0.05)) * level


def ticks(kind, count, step, start=0.0, shift=0.0, rise=0.0, level=1.0, tail=0.15):
    out = blank(start + count * step + tail)
    for i in range(count):
        put(out, smp(kind, 0.1, shift + rise * i, air=0.4), start + i * step, level * (0.85 if i % 2 else 1))
    return out


def layer(duration, *parts):
    out = blank(duration)
    for part, at, level in parts:
        put(out, part, at, level)
    return out


def alarm(duration, lo=77, hi=82, period=0.32, level=0.3):
    """A two-tone bank alarm."""
    out = blank(duration)
    for i in range(int(duration / (period / 2))):
        put(out, tone(hi if i % 2 == 0 else lo, period / 2, duty=0.5, release=0.012), i * period / 2, level)
    return out


def heart(level=1.0):
    return layer(0.5, (thud(1, 70), 0, level), (thud(0.75, 62), 0.17, level))


# ── cues ─────────────────────────────────────────────────────────────────────

FMIN = (65, 68, 72, 77, 80, 84)


def cue(name):
    if name == 'btn':
        return layer(0.12, (smp('toggle', 0.1, 2, air=0.4), 0, 0.8), (beep(89, 0.03, 0.12), 0.004, 1))
    if name == 'spin':  # the safe dial given a turn
        return layer(0.42, (ticks('dial', 7, 0.042, shift=1, rise=0.5), 0, 0.75), (whoosh('dial', 0.36, 900, 5200), 0, 0.3), (smp('latch', 0.12, 3), 0.01, 0.45))
    if name == 'dial_heavy':
        return layer(0.4, (smp('metalM', 0.34, 0, air=0.5), 0, 0.8), (smp('latch', 0.16, -2, air=0.5), 0.02, 0.7), (thud(0.7, 95), 0, 1))
    if name.startswith('dial_'):  # reel stops: one notch higher each
        i = int(name[-1]) - 1
        return layer(0.17, (smp('click', 0.12, i * 1.0, air=0.6), 0, 0.8), (smp('metalL', 0.15, 2 + i, air=0.4), 0.002, 0.45), (thud(0.4, 130, 0.1), 0, 1))
    if name.startswith('latch_'):  # vaults landing, 1..6
        i = int(name[-1]) - 1
        p = (65, 68, 70, 72, 75, 77)[i]
        big = i == 5
        return layer(0.95 if big else 0.5, (smp('latch', 0.16, i * 0.7, air=0.5), 0, 0.8), (smp('plateL', 0.3, i * 0.8), 0.01, 0.55), (ding(p + 12, 0.45), 0.03, 0.5 + 0.05 * i),
                     *(((smp('plateH', 0.6, 0, air=0.5), 0, 0.9), (brass((65, 72, 77), 0.5), 0.05, 0.7)) if big else ()))
    # One short travelling sound per weapon. The tool click and contact are
    # separate events, so these all decay before the contact in either speed.
    if name == 'arc_data':
        return layer(0.24, (whoosh('packet', 0.22, 720, 6000), 0, 0.56),
                     (tone(89, 0.17, shape='triangle', slide=-19, decay=0.10), 0, 0.52),
                     (smp('L_key', 0.065, 8, air=0.3), 0.06, 0.45),
                     (tone(77, 0.10, duty=0.125, slide=10, decay=0.045), 0.105, 0.18))
    if name == 'arc_brass':
        return layer(0.24, (whoosh('key-arc', 0.22, 900, 5400, up=False), 0, 0.48),
                     (smp('metalL', 0.12, 7, air=0.3), 0, 0.52),
                     (smp('coins2', 0.15, 8), 0.055, 0.32), (smp('cymbal', 0.14, 4), 0.09, 0.27))
    if name == 'arc_fuse':
        return layer(0.24, (whoosh('fuse-air', 0.23, 350, 4800), 0, 0.84),
                     (smp('snare', 0.14, -5, air=0.45), 0, 0.36),
                     (band(noise('hot', 0.21), 1650, 5300) * env(seconds(0.21), 0.21, attack=0.07), 0.02, 0.19))
    # the crew reaching a cell (one each, stepped up by the caller as a strike runs on)
    if name == 'hit_hacker':  # a line goes dead: a falling buzz and two bits of data
        return layer(0.26, (tone(84, 0.16, duty=0.125, slide=-17, decay=0.07), 0, 0.6), (band(noise('glitch', 0.1), 1800, 7000), 0, 0.5),
                     (beep(89, 0.035, 0.35, 0.25), 0.05, 1), (beep(96, 0.05, 0.3, 0.25), 0.1, 1), (thud(0.4, 150, 0.1), 0, 1))
    if name == 'hit_locksmith':  # the tumbler gives
        return layer(0.32, (smp('latch', 0.14, 3, air=0.5), 0, 0.7), (smp('metalL', 0.2, 5, air=0.4), 0, 0.6),
                     (tone(89, 0.16, shape='triangle', decay=0.06), 0.015, 0.5), (beep(96, 0.06, 0.25, 0.25), 0.07, 1), (thud(0.35, 170, 0.08), 0, 1))
    if name == 'hit_demolition':  # a small charge, crushed
        d = 0.42
        t = seconds(d)
        return layer(d, (band(noise('crunch', d), 350, 5200) * np.exp(-t / 0.07), 0, 1.0), (tone(53, 0.28, duty=0.5, slide=-19, decay=0.1), 0, 0.5),
                     (smp('boom', 0.38, 5, air=0.4), 0, 0.4), (thud(0.9, 95, 0.26), 0, 1))
    # the loot's own tricks (src/game/landCues.ts)
    if name == 'act_gold':  # a bar comes down on a bar
        return layer(0.34, (smp('plateL', 0.28, 4, air=0.4), 0, 0.7), (ding(77, 0.3), 0, 0.45), (beep(84, 0.05, 0.2, 0.25), 0.004, 1), (thud(0.45, 140, 0.1), 0, 1))
    if name == 'act_ice':  # a diamond spun on its point
        out = layer(0.5, (smp('glass', 0.16, 6), 0, 0.4))
        for i, p in enumerate((89, 92, 96, 99, 101)):
            put(out, tone(p, 0.12, shape='triangle', decay=0.05), i * 0.055, 0.4 - 0.04 * i)
        return out
    if name == 'act_watch':  # the face springs off, the train runs down
        return layer(0.55, (tone(65, 0.32, duty=0.25, slide=17, vibrato=0.9, decay=0.16), 0, 0.5), (ticks('dial', 6, 0.05, shift=4, rise=-0.6, tail=0.08), 0.12, 0.6), (smp('click', 0.1, 4), 0, 0.5))
    if name == 'act_case':  # two catches and a string of pearls
        out = layer(0.5, (smp('latch', 0.12, 5, air=0.4), 0, 0.6), (smp('latch', 0.12, 7, air=0.4), 0.06, 0.5))
        for i, p in enumerate((84, 87, 82, 89, 84, 92)):
            put(out, tone(p, 0.06, shape='triangle', decay=0.025), 0.13 + i * 0.045, 0.38)
        return out
    if name == 'act_gem':  # up and over
        return layer(0.38, (tone(72, 0.17, duty=0.25, slide=12, decay=0.11), 0, 0.42), (tone(84, 0.17, duty=0.25, slide=-9, decay=0.1), 0.16, 0.3), (whoosh('gem', 0.3, 900, 4200), 0, 0.22))
    if name == 'act_wild':  # tiptoe, tiptoe, gone
        out = layer(0.62, (band(noise('poof', 0.2), 700, 4200) * env(seconds(0.2), 0.2, attack=0.02), 0.4, 0.5))
        for i, p in enumerate((65, 68, 65, 71)):
            put(out, tone(p, 0.07, duty=0.25, decay=0.04), i * 0.1, 0.5)
        return out
    if name == 'act_down':  # five cards take their weight: a soft plucked F
        return layer(0.3, (tone(77, 0.24, shape='triangle', decay=0.09), 0, 0.6), (tone(65, 0.16, duty=0.25, decay=0.05), 0, 0.28), (smp('chips', 0.09, 2, air=0.3), 0, 0.35), (thud(0.4, 130, 0.1), 0, 1))
    if name == 'bank_in':
        return layer(0.26, (smp('latch', 0.11, 4, air=0.5), 0, 0.62),
                     (smp('coins', 0.16, 6), 0.025, 0.38),
                     (inst('marimba', 77, 0.22), 0.008, 0.66), (ding(89, 0.21), 0.018, 0.46))
    if name == 'ways_hit':  # a coin on the counter, rooted on F
        return layer(0.34, (ding(77, 0.32), 0, 0.7), (smp('chips', 0.12, 4, air=0.4), 0, 0.5), (inst('clav', 65, 0.2), 0, 0.4))
    if name == 'line_win':  # the bill counter
        return layer(0.62, (ticks('bills', 8, 0.045, rise=0.25, tail=0.1), 0, 0.6), (ding(80, 0.4), 0.2, 0.4), (ding(84, 0.4), 0.29, 0.45), (inst('epiano', 65, 0.4), 0, 0.4))
    if name == 'preview':
        return layer(0.9, (alarm(0.5), 0, 0.7), (brass((65, 68, 72), 0.45), 0.12, 0.8), (smp('plateH', 0.5, 2), 0.12, 0.5))
    if name == 'preview_big':
        return layer(1.35, (alarm(0.9), 0, 0.7), (brass((65, 72), 0.25), 0.1, 0.8), (brass((68, 75, 80), 0.75), 0.42, 1), (smp('L_flash', 0.8, 2), 0.42, 0.5), (smp('metalH', 0.6, -2), 0.42, 0.6))
    if name == 'trigger_alarm':
        return layer(1.3, (alarm(1.05, 72, 77, 0.35, 0.34), 0, 1), (smp('bell', 0.9, 3), 0, 0.3), (thud(1), 0, 0.8))
    if name == 'trigger_lock':
        return layer(1.0, *((smp('latch', 0.15, i, air=0.5), i * 0.09, 0.6) for i in range(4)), (brass((65, 72, 77), 0.5), 0.4, 0.9), (smp('plateH', 0.5, 0), 0.4, 0.7))
    if name == 'feature_bell':
        return layer(0.9, (ding(77, 0.8), 0, 0.8), (ding(84, 0.7), 0.13, 0.7), (inst('epiano', 65, 0.7), 0, 0.5))
    if name == 'lift':  # doors shut, the car goes down past the floors
        out = layer(1.4, (smp('doorB', 0.45, 0, air=0.4), 0, 0.8), (smp('metalM', 0.3, -2), 0.36, 0.6), (tone(53, 0.9, shape='saw', slide=-7) * band(noise('lift', 0.9), 300, 5000)[:len(seconds(0.9))] * 0.5, 0.42, 0.7))
        for i in range(3):
            put(out, ding(84 - 2 * i, 0.25), 0.5 + i * 0.24, 0.35)
        return out
    if name == 'doors':
        return layer(0.95, (smp('doorB', 0.42, 2, air=0.4), 0, 0.8), (smp('metalL', 0.25, 0), 0.38, 0.6), (smp('doorA', 0.5, 1, air=0.4), 0.45, 0.6))
    if name == 'board_number':
        return layer(1.1, (brass((65, 68, 72), 0.18), 0, 0.8), (brass((68, 72, 77), 0.6), 0.2, 1), (snap(), 0, 0.8), (snap(), 0.2, 0.9), (smp('coins', 0.6, 2, air=0.3), 0.2, 0.5))
    if name == 'stamp':
        return layer(0.4, (smp('metalM', 0.35, 2, air=0.5), 0, 0.7), (ding(77, 0.35), 0.01, 0.5), (thud(0.6), 0, 1))
    # ── hold & spin ──
    if name == 'vault_lock':
        return layer(0.5, (smp('latch', 0.14, 0, air=0.5), 0, 0.85), (smp('plateL', 0.25, 0), 0.01, 0.5), (ding(77, 0.45), 0.05, 0.7))
    if name == 'cell_land':
        return layer(0.35, (smp('tin', 0.25, 3), 0, 0.6), (beep(77, 0.06), 0.02, 0.6), (beep(84, 0.09), 0.08, 0.6))
    if name == 'cell_stop':
        return layer(0.09, (smp('dial2', 0.07, 0, air=0.5), 0, 0.8), (smp('soft', 0.08, 4), 0, 0.3))
    if name == 'blast':
        return layer(1.35, (smp('L_blast', 1.3, 0, air=0.4), 0, 0.8), (smp('boom', 0.9, 2, air=0.4), 0, 0.5), (thud(1, 75, 0.4), 0, 0.9), (smp('metalH', 0.5, -3), 0.06, 0.4), (smp('coins2', 0.6, 3), 0.35, 0.3))
    if name == 'double':
        return layer(0.42, (ding(77, 0.3), 0, 0.6), (ding(89, 0.32), 0.075, 0.7), (smp('chips', 0.12, 5), 0, 0.4))
    if name == 'key_pull':
        return layer(0.55, (whoosh('key', 0.45, 800, 6000), 0, 0.8), (ticks('metalL', 4, 0.07, shift=6, rise=1.5, tail=0.1), 0.05, 0.35))
    if name == 'key_gain':
        return layer(0.6, (smp('L_turn', 0.35, 4, air=0.4), 0, 0.7), (ding(77, 0.4), 0.04, 0.5), (ding(84, 0.45), 0.11, 0.6), (smp('metalL', 0.3, 5), 0, 0.4))
    if name == 'lamp_on':
        return layer(0.4, (smp('switch', 0.09, 2, air=0.4), 0, 0.7), (inst('epiano', 77, 0.38), 0.01, 0.7), (beep(89, 0.05, 0.2), 0.01, 1))
    if name == 'lamp_off':
        return layer(0.4, (smp('switch', 0.09, -4, air=0.5), 0, 0.7), (thud(0.7, 80), 0, 1), (tone(53, 0.3, slide=-5, decay=0.12) * 0.35, 0.02, 1))
    if name == 'heartbeat':
        return layer(1.25, (heart(), 0, 1), (heart(), 0.62, 0.9), (beep(77, 0.05, 0.2), 0, 1), (beep(77, 0.05, 0.2), 0.62, 1))
    if name == 'siren':
        return layer(1.25, (alarm(1.1, 77, 82, 0.55, 0.36), 0, 1), (smp('engine', 1.0, 5), 0, 0.2))
    if name == 'collect':  # the cash register: key, drawer, bell
        return layer(0.5, (smp('L_key', 0.09, 2, air=0.4), 0, 0.5), (ding(89, 0.42), 0.025, 0.7), (smp('coins', 0.24, 4, air=0.3), 0.03, 0.4))
    if name == 'crumble':
        return layer(0.5, *((smp('tin', 0.18, -2 + 2 * i), i * 0.07, 0.5) for i in range(4)), (band(noise('dust', 0.45), 900, 4500) * np.exp(-seconds(0.45) / 0.14), 0, 0.4))
    if name == 'door_run':
        return layer(1.0, (smp('L_clock', 0.9, 0, air=0.4), 0, 0.7), (ticks('metalL', 8, 0.1, shift=-3), 0, 0.4), (smp('engine', 0.9, 2), 0, 0.35))
    if name == 'door_shut':
        return layer(1.4, (smp('plateH', 0.9, -4, air=0.5), 0, 0.9), (smp('metalH', 1.0, -4, air=0.4), 0.01, 0.8), (thud(1, 65, 0.5), 0, 1), (smp('latch', 0.16, -2, air=0.5), 0.3, 0.7), (smp('bell', 1.0, -5), 0.01, 0.25))
    if name == 'grand':  # A flat major
        beat = 0.25
        out = blank(4.2)
        for i, (p, l) in enumerate((((68, 72, 75), 0.2), ((68, 72, 75), 0.2), ((73, 77, 80), 0.42), ((75, 79, 82), 0.42), ((80, 84, 87), 1.9))):
            put(out, brass(p, l, 1), (0, 1, 2, 4, 6)[i] * beat, 1)
            put(out, thud(0.8), (0, 1, 2, 4, 6)[i] * beat, 0.8)
        for i in range(12):
            put(out, ding((80, 84, 87, 92)[i % 4], 0.4), 1.6 + i * 0.125, 0.35)
        put(out, smp('cymbal', 1.6, -2), 1.5, 0.4)
        put(out, smp('coins', 0.9, 2), 1.7, 0.4)
        put(out, smp('coins2', 0.9, 0), 2.3, 0.35)
        return out
    # ── wins ──
    if name.startswith('win_') or name == 'haul':
        spec = {'win_big': (2.0, ((65, 68, 72), (68, 72, 77)), 6), 'win_super': (2.5, ((65, 68, 72), (68, 72, 77), (72, 77, 80)), 10),
                'win_mega': (3.0, ((65, 68, 72), (68, 72, 77), (72, 77, 80), (77, 80, 84)), 14),
                'win_max': (4.4, ((65, 72), (68, 75), (72, 77, 80), (75, 80, 84), (77, 84, 89)), 22), 'haul': (2.3, ((68, 72, 75), (70, 73, 77), (72, 75, 80)), 8)}[name]
        length, chords, coins = spec
        out = blank(length)
        step = 60 / 104 / 2
        for i, ch in enumerate(chords):
            last = i == len(chords) - 1
            put(out, brass(ch, step * 3.2 if last else step * 0.8), i * step, 0.9)
            put(out, snap(), i * step, 0.7)
            put(out, thud(0.8), i * step, 0.7)
        end = (len(chords) - 1) * step
        put(out, smp('cymbal', 1.2, 0), end, 0.35)
        for i in range(coins):
            put(out, ding(FMIN[(i * 2 + 3) % 6] + 12, 0.3), end + 0.1 + i * 0.09, 0.28)
        put(out, smp('coins' if name != 'haul' else 'bills2', 0.8, 1, air=0.3), end + 0.08, 0.5)
        if name in ('win_mega', 'win_max'):
            put(out, smp('L_flash', 1.4, 0), end, 0.45)
        if name == 'win_max':
            put(out, alarm(1.0, 77, 84, 0.25, 0.2), end + 0.4, 0.8)
            put(out, smp('door' + 'B', 0.4, -2), 0, 0.6)
        return out
    if name == 'cash_loop':  # a bill counter running, two bars that meet at the ends
        beat = 60 / 104
        out = blank(beat * 4)
        for i in range(32):
            put(out, smp('bills' if i % 3 else 'chips', 0.1, (i * 5) % 7 - 3, air=0.3), i * beat / 8, 0.3 if i % 4 else 0.45)
        for i in range(8):
            put(out, ding(FMIN[(i * 3) % 6] + 12, 0.25), i * beat / 2, 0.22)
        return out
    if name == 'tease_loop':  # a stethoscope on the door: heart, dial, a thin held note
        beat = 60 / 104
        out = blank(beat * 4)
        t = seconds(beat * 4)
        for i in range(4):
            put(out, heart(0.9), i * beat, 1)
        for i in range(16):
            put(out, smp('dial', 0.08, i % 4, air=0.5), i * beat / 4, 0.4)
        wob = np.sin(2 * np.pi * t * round(6 * beat * 4) / (beat * 4))
        f = round(440 * 2 ** ((77 - 69) / 12) * beat * 4) / (beat * 4)
        out += (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2 * f * t)) * 0.07 * (1 + 0.4 * wob)
        return out
    # ── buying ──
    if name == 'menu_open':
        return layer(0.4, (smp('doorA', 0.3, 5, air=0.4), 0, 0.6), (beep(77, 0.05), 0.02, 0.5), (beep(84, 0.07), 0.08, 0.5))
    if name == 'menu_close':
        return layer(0.32, (smp('doorB', 0.25, 6, air=0.4), 0, 0.6), (beep(84, 0.05), 0.0, 0.45), (beep(77, 0.07), 0.06, 0.45))
    if name == 'buy_confirm':
        return layer(0.9, (smp('L_key', 0.1, 0), 0, 0.6), (ding(84, 0.6), 0.05, 0.7), (smp('coins', 0.6, 2, air=0.3), 0.08, 0.5), (inst('epiano', 65, 0.6), 0.05, 0.5), (inst('epiano', 72, 0.6), 0.05, 0.4))
    if name == 'arm_heat':  # HOT TARGET: a scope locks on
        return layer(0.8, *((beep(77 + 3 * i, 0.06), i * 0.11, 0.7) for i in range(3)), (beep(89, 0.3, 0.35), 0.34, 0.8), (smp('metalL', 0.2, 4), 0.34, 0.5), (smp('data', 0.3, 3), 0, 0.3))
    if name == 'arm_inside':  # INSIDE MAN: a pass card, a buzz, the door is open
        return layer(0.9, (smp('bills', 0.14, 2, air=0.4), 0, 0.7), (tone(60, 0.26, duty=0.5) * 0.3, 0.16, 1), (smp('latch', 0.16, 1, air=0.5), 0.42, 0.8), (ding(80, 0.4), 0.45, 0.5))
    # ── the crew ──
    if name == 'crew_cloth':
        return layer(0.3, (smp('cloth', 0.28, 2), 0, 0.8), (smp('leather', 0.2, 3), 0.04, 0.4))
    if name == 'crew_snap':
        return snap()
    if name == 'crew_startle':
        return layer(0.4, (smp('step', 0.18, 2), 0, 0.6), (tone(72, 0.16, duty=0.5, slide=8) * 0.3, 0.02, 1), (smp('cloth', 0.24, 4), 0.02, 0.6))
    if name == 'crew_sigh':
        return layer(0.7, (whoosh('sigh', 0.5, 500, 2600, up=False), 0, 0.5), (inst('epiano', 68, 0.3), 0, 0.4), (inst('epiano', 65, 0.45), 0.2, 0.45))
    _, part, who = name.split('_')
    h = CREW.index(who)
    if part == 'grab':
        return [lambda: layer(0.25, *((beep(p, 0.04), i * 0.05, 0.7) for i, p in enumerate((84, 89, 92))), (smp('L_key', 0.08, 3), 0, 0.5)),
                lambda: layer(0.25, (smp('leather', 0.2, 2), 0, 0.6), (smp('coins', 0.2, 5), 0.02, 0.6)),
                lambda: layer(0.28, (smp('chips', 0.14, -2, air=0.5), 0, 0.7), (smp('step', 0.16, 0), 0, 0.5))][h]()
    if part == 'press':  # she sets the charge off: remote / match and fuse / plunger
        return [lambda: layer(0.45, (beep(77, 0.08), 0, 0.8), (beep(89, 0.16), 0.2, 0.9), (smp('switch', 0.08, 0), 0, 0.5)),
                lambda: layer(0.5, (band(noise('match', 0.1), 1500, 7000) * np.exp(-seconds(0.1) / 0.03), 0, 1.1), (high(noise('fuse', 0.4), 3000) * np.linspace(0.2, 1, len(seconds(0.4))) * env(seconds(0.4), 0.4), 0.09, 0.35)),
                lambda: layer(0.4, (smp('metalM', 0.18, 3, air=0.5), 0, 0.6), (smp('latch', 0.15, -3, air=0.5), 0.08, 0.9), (thud(0.7), 0.08, 0.9))][h]()
    if part == 'unlock':  # code lock / key ring and turn / crowbar
        return [lambda: layer(0.5, *((beep(p, 0.05), i * 0.075, 0.7) for i, p in enumerate((84, 84, 89))), (smp('latch', 0.15, 3, air=0.5), 0.27, 0.9)),
                lambda: layer(0.6, *((smp('metalL', 0.1, 9 + i), i * 0.045, 0.35) for i in range(4)), (smp('L_turn', 0.4, 2, air=0.4), 0.17, 0.9)),
                lambda: layer(0.55, (smp('pot', 0.2, -2, air=0.5), 0, 0.5), (smp('metalH', 0.4, 2, air=0.4), 0.11, 0.8), (smp('latch', 0.12, -1), 0.13, 0.6))][h]()
    tune = ((77, 80, 84, 89), (72, 77, 80, 84), (65, 72, 77, 80))[h]
    voice = [lambda p, d: tone(p, d, duty=0.25, release=0.03) * 0.4, lambda p, d: inst('clav', p, d) * 0.7, lambda p, d: brass((p,), d) * 1.6][h]
    if part == 'pick':
        out = layer(0.85, *((voice(p, 0.34 if i == 2 else 0.12), 0.05 + i * 0.12, 0.9) for i, p in enumerate(tune[:3])))
        put(out, cue(f'crew_unlock_{who}'), 0.32, 0.6)
        put(out, snap(), 0, 0.5)
        return out
    if part == 'cheer':
        out = layer(0.95, *((voice(p, 0.4 if i == 3 else 0.1), i * 0.1, 0.9) for i, p in enumerate(tune)))
        put(out, snap(), 0.3, 0.7)
        put(out, smp('coins' if h == 1 else 'metalL', 0.3, 4), 0.3, 0.4)
        return out
    raise KeyError(name)


# ── music ────────────────────────────────────────────────────────────────────

MINOR = (0, 2, 3, 5, 7, 8, 10)
SONGS = {
    # name: bpm, tonic midi (bass octave), bars, chord degrees per bar
    'bgm_base': (104, 29, 32, (0, 0, 3, 0, 5, 6, 0, 4)),
    'bgm_hold': (116, 29, 36, (0, 0, 5, 4)),
    'bgm_vault': (120, 32, 32, (0, 0, 5, 6, 0, 3, 5, 4)),
}
# sixteenths of a bar: (step, semitones above the chord root, length in sixteenths)
BASS = {
    'bgm_base': (((0, 0, 2), (3, 0, 1), (6, 12, 1), (7, 10, 1), (10, 0, 2), (13, 7, 1), (14, 10, 2)), ((0, 0, 2), (3, 12, 1), (4, 0, 1), (7, 7, 2), (10, 10, 1), (11, 12, 1), (14, 0, 1), (15, 10, 1))),
    'bgm_hold': (((0, 0, 1), (2, 0, 1), (3, 12, 1), (6, 0, 1), (8, 0, 1), (10, 10, 1), (11, 12, 1), (14, 7, 2)), ((0, 0, 1), (2, 0, 1), (3, 12, 1), (6, 7, 1), (8, 0, 1), (10, 3, 1), (12, 5, 1), (14, 7, 2))),
    'bgm_vault': (((0, 0, 1), (1, 0, 1), (4, 12, 1), (6, 0, 1), (8, 0, 1), (9, 0, 1), (12, 10, 1), (14, 7, 2)), ((0, 0, 1), (1, 0, 1), (4, 12, 1), (7, 0, 1), (8, 3, 2), (11, 5, 1), (12, 7, 2), (15, 10, 1))),
}
STABS = {'bgm_base': ((4, 1), (7, 2)), 'bgm_hold': ((0, 1), (6, 1), (11, 2)), 'bgm_vault': ((0, 2), (3, 1), (10, 3))}
# (step, minor pentatonic degree, length): two bars of theme, answered two bars later
PENTA = (0, 3, 5, 7, 10, 12, 15, 17, 19)
THEME = {
    'bgm_base': ((0, 5, 2), (3, 4, 1), (4, 3, 2), (7, 2, 1), (8, 3, 3), (14, 1, 1), (15, 2, 1), (16, 3, 4), (22, 4, 1), (23, 3, 1), (24, 1, 4)),
    'bgm_hold': ((0, 3, 1), (2, 3, 1), (4, 4, 2), (7, 5, 2), (10, 4, 1), (12, 3, 2), (16, 6, 2), (19, 5, 1), (20, 4, 2), (24, 3, 1), (26, 1, 1), (28, 2, 3)),
    'bgm_vault': ((0, 5, 3), (4, 6, 2), (7, 5, 1), (8, 4, 3), (12, 3, 3), (16, 7, 3), (20, 6, 2), (23, 5, 1), (24, 6, 6)),
}


@lru_cache(maxsize=None)
def note(kind, *args):
    """Every repeated part of the band is rendered once."""
    if kind == 'bass':
        midi, d = args
        t = seconds(d)
        slap = tone(midi, d, shape='saw', release=0.02)
        low = band(slap, 35, 500)
        return low * 0.9 + (slap - low) * np.exp(-t / 0.05) * 0.9 + inst('bass', midi, d) * 0.5
    if kind == 'clav':
        return inst('clav', args[0], args[1])
    if kind == 'ep':
        return sum(inst('epianoL', p, args[-1]) for p in args[:-1]) * 0.33
    if kind == 'brass':
        return brass(args[:-1], args[-1])
    if kind == 'lead':
        midi, d, voice = args
        body_ = tone(midi, d, duty=0.25 if voice == 0 else 0.5, vibrato=0.12, release=0.05) * 0.4
        return body_ + (inst('clav', midi, d) * 0.4 if voice == 0 else inst('horn', midi, d) * 0.35)
    if kind == 'kick':
        return thud(1, 58, 0.28) + smp('kick', 0.28, 2) * 0.4
    if kind == 'snap':
        return snap()
    return smp(kind, *args)


def triad(tonic, scale_deg, seventh=True):
    def at(d):
        return tonic + MINOR[d % 7] + 12 * (d // 7)
    ch = [at(scale_deg), at(scale_deg + 2), at(scale_deg + 4)] + ([at(scale_deg + 6)] if seventh else [])
    if scale_deg == 4:
        ch[1] += 1  # the leading note: C7 going home
    return ch


def music(name):
    bpm, tonic, bars, chords = SONGS[name]
    mode = list(SONGS).index(name)
    six = 60 / bpm / 4
    mix = blank(bars * 16 * six)
    for bar in range(bars):
        t0 = bar * 16 * six
        deg = chords[bar % len(chords)]
        ch = triad(tonic + 36, deg)
        root = tonic + MINOR[deg % 7]
        part = bar // 8  # each eight bars has its own arrangement
        thin = mode == 0 and part == 2  # base: a breakdown before the last eight
        for step, semis, length in BASS[name][bar % 2]:
            put(mix, note('bass', root + semis, length * six * 0.92), t0 + step * six, 0.34)
        for step in range(16):
            at = t0 + step * six
            if step % 4 == 0 and not (thin and step % 8):
                if mode or step in (0, 8):
                    put(mix, note('kick'), at, 0.42)
            if mode == 0 and step == 10 and not thin:
                put(mix, note('kick'), at, 0.3)
            if step in (4, 12):
                put(mix, note('snap'), at, 0.34)
                if not thin:
                    put(mix, note('snare', 0.16, 1), at, 0.17 if mode else 0.11)
            if step % 2 == 0 or mode:
                put(mix, note('hat', 0.05, 2 if step % 4 else 0), at, 0.07 if step % 4 == 2 else 0.04)
            if mode == 1 and step % 4 == 0:  # the clock on the wall
                put(mix, note('dial', 0.08, 3 if step % 8 == 0 else 0), at, 0.24)
            if mode == 2 and step in (2, 5, 8, 11, 14):  # gears
                put(mix, note('metalL', 0.12, -4 if step % 2 else 1), at, 0.13)
            if mode == 2 and step % 4 == 0:
                put(mix, note('dial2', 0.06, 0), at, 0.14)
        # clavinet: the off-beat scratch
        for step in (2, 5, 9, 14) if bar % 2 == 0 else (2, 6, 9, 11, 13):
            put(mix, note('clav', ch[step % 3], six * 0.9), t0 + step * six, 0.13)
        if mode < 2:
            put(mix, note('ep', *ch, 14 * six), t0, 0.2)
        if (part % 2 == 1 and not thin) or mode == 2 or bar % 8 == 7:
            for step, length in STABS[name]:
                put(mix, note('brass', *ch[:3], length * six), t0 + step * six, 0.2)
        # the theme: bars 1-2 of each four, an octave up the second time round
        if bar % 4 == 0 and (part or mode) and not thin:
            for step, d, length in THEME[name]:
                put(mix, note('lead', tonic + 36 + PENTA[d], length * six * 0.95, part % 2), t0 + step * six, 0.24)
        if thin and bar % 2 == 1:
            for i, d in enumerate((4, 3, 1, 0)):
                put(mix, note('ep', tonic + 48 + PENTA[d], six * 3), t0 + (4 + i * 3) * six, 0.35)
        if bar % 8 == 7:
            for i in range(4):
                put(mix, note('snare', 0.12, i), t0 + (12 + i) * six, 0.1 + 0.03 * i)
    mix = mix + 0.3 * high(mix, 1500)
    edge = round(0.008 * RATE)
    mix[:edge] *= np.linspace(0, 1, edge)
    mix[-edge:] *= np.linspace(1, 0, edge)
    return np.tanh(mix / np.percentile(np.abs(mix), 99.7) * 0.9), bpm


# ── output ───────────────────────────────────────────────────────────────────

def encode(path, audio, peak):
    audio = audio - np.mean(audio)
    factor = peak / max(1e-4, np.max(np.abs(audio)))
    pcm = np.rint(np.clip(audio * factor, -1, 1) * 32767).astype('<i2').tobytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == '.wav':
        with wave.open(str(path), 'wb') as stream:
            stream.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
            stream.writeframes(pcm)
    else:
        subprocess.run([FFMPEG, '-y', '-v', 'error', '-f', 's16le', '-ar', str(RATE), '-ac', '1', '-i', '-',
                        '-c:a', 'aac', '-b:a', '80k', '-movflags', '+faststart', '-map_metadata', '-1', str(path)],
                       input=pcm, check=True)


def measure(audio):
    spec = np.abs(np.fft.rfft(audio)) ** 2
    freqs = np.fft.rfftfreq(len(audio), 1 / RATE)
    total = max(1e-12, spec.sum())
    return {
        'above1k': round(float(spec[freqs > 1000].sum() / total), 3),
        'band1to4k': round(float(spec[(freqs > 1000) & (freqs < 4000)].sum() / total), 3),
        'below400': round(float(spec[freqs < 400].sum() / total), 3),
    }


CUES = (['hit_hacker', 'hit_locksmith', 'hit_demolition', 'act_gold', 'act_ice', 'act_watch', 'act_case', 'act_gem', 'act_wild', 'act_down', 'arc_data', 'arc_brass', 'arc_fuse', 'bank_in', 'btn', 'spin', 'dial_heavy', 'ways_hit', 'line_win', 'preview', 'preview_big', 'trigger_alarm', 'trigger_lock', 'feature_bell',
         'lift', 'doors', 'board_number', 'stamp', 'vault_lock', 'cell_land', 'cell_stop', 'blast', 'double', 'key_pull', 'key_gain',
         'lamp_on', 'lamp_off', 'heartbeat', 'siren', 'collect', 'crumble', 'door_run', 'door_shut', 'grand', 'win_big', 'win_super',
         'win_mega', 'win_max', 'haul', 'cash_loop', 'tease_loop', 'menu_open', 'menu_close', 'buy_confirm', 'arm_heat', 'arm_inside',
         'crew_cloth', 'crew_snap', 'crew_startle', 'crew_sigh']
        + [f'dial_{i}' for i in range(1, 6)] + [f'latch_{i}' for i in range(1, 7)]
        + [f'crew_{p}_{h}' for p in ('grab', 'press', 'unlock', 'pick', 'cheer') for h in CREW])
LOOPS = {'cash_loop', 'tease_loop'}


def job(name):
    if name in SONGS:
        audio, bpm = music(name)
        encode(OUT / f'{name}.m4a', audio, 0.72)
        (OUT / f'{name}.json').write_text(json.dumps({'bpm': bpm, 'start': 0, 'end': len(audio) / RATE}) + '\n', encoding='utf-8')
        rel = f'{name}.m4a'
    else:
        audio = cue(name)
        audio = audio + 0.3 * high(audio, 1500)
        # loops stay wav: AAC pads the ends and the seam would click
        rel = f"sfx/{name}.{'m4a' if len(audio) >= RATE and name not in LOOPS else 'wav'}"
        encode(OUT / rel, audio, 0.5 if name in LOOPS else 0.85)
    return {'file': rel, 'seconds': round(len(audio) / RATE, 3), **measure(audio)}, sorted(used)


def licences(kinds):
    catalog = json.loads((LIBRARY / 'cc0-raw/catalog.json').read_text(encoding='utf-8'))
    raw_items = {item['path']: item for pack in catalog for item in pack['files']}
    rows = []
    for kind in sorted(kinds):
        path = SAMPLES[kind][0]
        if path.startswith('lumina:'):
            side = SOURCE / 'lumina' / f'{path[7:]}.json'
            info = json.loads(side.read_text(encoding='utf-8')) if side.exists() else {}
            rows.append({'kind': kind, 'source': f'Lumina SFX recipe render {path[7:]}', 'license': 'Lumina SFX licence (single shipped renders)', 'credits': info.get('credits', [])})
            continue
        row = {'kind': kind, 'license': 'CC0-1.0', 'sha256': hashlib.sha256((LIBRARY / path).read_bytes()).hexdigest()}
        if path.startswith('cc0-raw/'):
            row |= {'source_url': raw_items[path]['download_url'], 'author': raw_items[path]['author']}
        else:
            row |= {'source_url': f"https://kenney.nl/assets/{path.split('/')[1]}", 'file': Path(path).name, 'author': 'Kenney (kenney.nl)'}
        rows.append(row)
    return rows


# Hand-selected cuts with a short pre-roll. Omit unclear alternate reads.
def main():
    # only what this script wrote before (voice/ belongs to build_crew_voices.py)
    if OUT.exists():
        for f in OUT.rglob('*'):
            if f.is_file() and f.parent.name != 'voice':
                f.unlink()
    with ProcessPoolExecutor(4) as pool:
        done = list(pool.map(job, [*SONGS, *CUES]))
    rows = [row for row, _ in done]
    kinds = {k for _, ks in done for k in ks}
    (SOURCE / 'LICENSES.json').write_text(json.dumps({'note': 'Every output file is a new mix: recordings are resampled, filtered and layered with synthesised parts.', 'sources': licences(kinds)}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    validate(rows)


def validate(rows):
    # no byte-identical file with a sister game
    mine = {hashlib.sha256(f.read_bytes()).hexdigest(): f.name for f in OUT.rglob('*') if f.suffix in ('.wav', '.m4a') and f.parent.name != 'voice'}
    assert len(mine) == len(rows), 'two cues came out identical'
    sisters = [f for game in APP.parent.iterdir() if game != APP and game.name.startswith(('HeroSquad', 'KOArcade', 'ZombieSiege', 'LootKnight')) for f in (game / 'static/assets/audio').rglob('*') if f.suffix in ('.wav', '.m4a')]
    clash = [f.name for f in sisters if hashlib.sha256(f.read_bytes()).hexdigest() in mine]
    assert sisters and not clash, clash
    size = sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file())
    assert size <= 7_000_000, size
    weak = [(r['file'], r['band1to4k']) for r in rows if r['band1to4k'] < 0.1]
    (SOURCE / 'validation.json').write_text(json.dumps({'bytes': size, 'files': len(rows), 'weak1to4k': weak, 'rows': rows}, indent=2) + '\n', encoding='utf-8')
    print(f'{len(rows)} files, {size / 1e6:.2f} MB, compared with {len(sisters)} sister files: 0 identical; weak 1-4 kHz: {weak}')


if __name__ == '__main__':
    main()
