"""Hero Squad's original sound pack (音效需求單 2026-12-11).

Chip melody over real CC0 recordings, every cue new: nothing here is shared with
Loot Knight (whose generator this replaced). Each hero owns a lead instrument and
a set of skill sounds:

  knight  25% pulse + French horn      metal: blade draw, sword wave, plate clang
  mage    triangle + harp              fire: ignite, launch, burst
  archer  12.5% pulse + recorder       wood/string: bow creak, twang, arrow rain

Keys: base G major 120 bpm (camp), FG E minor 132 (crystal cave), SFG C minor 144
(dragon lair). Output: static/assets/audio/hero_squad/. Deterministic.

Run:  python design/build_hero_squad_audio.py
"""

import hashlib
import json
import subprocess
import wave
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from scipy.signal import butter, sosfilt

APP = Path(__file__).resolve().parents[1]
LIBRARY = APP.parents[1] / 'library/sounds'
SOURCE = APP / 'design/source/hero_squad_audio'
OUT = APP / 'static/assets/audio/hero_squad'
SISTER = APP.parents[0] / 'LootKnight像素地城/static/assets/audio'
RATE = 44100
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
HEROES = ('knight', 'mage', 'archer')

# kind -> (file under library/sounds, root midi for pitched instruments or None)
SAMPLES = {
    # cc0-raw instruments
    'horn': ('cc0-raw/VSCO-2-CE/MOHorn_sus_C3_v1_1.wav', 48),
    'trumpet': ('cc0-raw/VSCO-2-CE/Sum_SHTrumpet_stac_C3_v1_rr1.wav', 48),
    'harp': ('cc0-raw/VCSL/KSHarp_D4_mf1.wav', 62),
    'recorder': ('cc0-raw/VCSL/AltRecorder_Stac_D4_rr1_Main.wav', 62),
    'bell': ('cc0-raw/VCSL/Clavisynth_C4_vl2.wav', 60),
    'pizz': ('cc0-raw/VSCO-2-CE/LLVln_Pizz_C4_p_RR1.wav', 60),
    'timpani': ('cc0-raw/VCSL/Timpani1_Hit_v3_rr3_Sum.wav', None),
    'tamb': ('cc0-raw/VCSL/Tamb1_Hit_v2_rr1_Mid.wav', None),
    'shaker': ('cc0-raw/VCSL/LShaker_Hit_rr1_Mid.wav', None),
    'snare': ('cc0-raw/VCSL/snare_f1.wav', None),
    'hat': ('cc0-raw/VCSL/HiHat_HitC_v3_rr1_Mid.wav', None),
    'darbuka': ('cc0-raw/VCSL/Darbuka_4_hit_vl2_rr1.wav', None),
    'cymbal': ('cc0-raw/VCSL/Fing_Cymb.wav', None),
    'clap': ('cc0-raw/VCSL/Clap_rr2.wav', None),
    # Kenney rpg-audio
    'draw': ('kenney/rpg-audio/Audio/drawKnife2.ogg', None),
    'creak': ('kenney/rpg-audio/Audio/creak1.ogg', None),
    'cloth': ('kenney/rpg-audio/Audio/cloth3.ogg', None),
    'cloth2': ('kenney/rpg-audio/Audio/cloth1.ogg', None),
    'coins': ('kenney/rpg-audio/Audio/handleCoins.ogg', None),
    'coins2': ('kenney/rpg-audio/Audio/handleCoins2.ogg', None),
    'flip': ('kenney/rpg-audio/Audio/bookFlip2.ogg', None),
    'stamp': ('kenney/rpg-audio/Audio/bookPlace2.ogg', None),
    'chest': ('kenney/rpg-audio/Audio/doorOpen_2.ogg', None),
    'latch': ('kenney/rpg-audio/Audio/metalLatch.ogg', None),
    'click': ('kenney/rpg-audio/Audio/metalClick.ogg', None),
    'belt': ('kenney/rpg-audio/Audio/beltHandle2.ogg', None),
    # Kenney impact-sounds
    'plank': ('kenney/impact-sounds/Audio/impactPlank_medium_002.ogg', None),
    'wood': ('kenney/impact-sounds/Audio/impactWood_light_003.ogg', None),
    'woodH': ('kenney/impact-sounds/Audio/impactWood_heavy_001.ogg', None),
    'metalL': ('kenney/impact-sounds/Audio/impactMetal_light_002.ogg', None),
    'metalM': ('kenney/impact-sounds/Audio/impactMetal_medium_001.ogg', None),
    'metalH': ('kenney/impact-sounds/Audio/impactMetal_heavy_003.ogg', None),
    'plate': ('kenney/impact-sounds/Audio/impactPlate_medium_002.ogg', None),
    'ringBell': ('kenney/impact-sounds/Audio/impactBell_heavy_002.ogg', None),
    'mining': ('kenney/impact-sounds/Audio/impactMining_001.ogg', None),
    'glass': ('kenney/impact-sounds/Audio/impactGlass_light_002.ogg', None),
    'stepWood': ('kenney/impact-sounds/Audio/footstep_wood_002.ogg', None),
    'stepGrass': ('kenney/impact-sounds/Audio/footstep_grass_003.ogg', None),
    'stepStone': ('kenney/impact-sounds/Audio/footstep_concrete_001.ogg', None),
    'soft': ('kenney/impact-sounds/Audio/impactSoft_medium_002.ogg', None),
    # Lumina renders (design/source/hero_squad_audio/lumina)
    'L_swing': ('lumina:hs-knight-swing', None),
    'L_wave': ('lumina:hs-knight-wave', None),
    'L_ignite': ('lumina:hs-mage-ignite', None),
    'L_burst': ('lumina:hs-mage-burst', None),
    'L_launch': ('lumina:hs-mage-launch', None),
    'L_arrow': ('lumina:hs-arrow-fly', None),
    'L_portal': ('lumina:hs-portal-open', None),
    'L_blink': ('lumina:hs-portal-blink', None),
    'L_crackle': ('lumina:hs-camp-crackle', None),
}
# Kenney impacts and drums are mostly below 400 Hz, which phone speakers drop:
# cut there and let the air layer carry the hit.
LOWCUT = {'plank': 320, 'wood': 300, 'woodH': 280, 'metalL': 250, 'metalM': 250, 'metalH': 220, 'plate': 250,
          'mining': 280, 'stepWood': 300, 'stepGrass': 300, 'stepStone': 320, 'soft': 300, 'timpani': 160,
          'darbuka': 220, 'snare': 200, 'cloth': 350, 'cloth2': 350, 'stamp': 300, 'chest': 250, 'L_burst': 200,
          'L_ignite': 300, 'L_crackle': 300}
KENNEY_PAGES = {'rpg-audio': 'https://kenney.nl/assets/rpg-audio', 'impact-sounds': 'https://kenney.nl/assets/impact-sounds'}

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


# ── each hero's voice ────────────────────────────────────────────────────────

LEAD = {
    'knight': dict(kind='horn', duty=0.25, shape='pulse'),
    'mage': dict(kind='harp', duty=0.5, shape='triangle'),
    'archer': dict(kind='recorder', duty=0.125, shape='pulse'),
}
# the three calls are one phrase over G major: knight opens, archer answers, mage resolves
CALL = {
    'knight': [67, 71, 74],
    'archer': [79, 76],
    'mage': [71, 74, 79, 83, 86],
}


def lead(hero, midi, duration, level=1.0):
    spec = LEAD[hero]
    out = tone(midi, duration, shape=spec['shape'], duty=spec['duty'], release=min(0.12, duration / 2)) * 0.32
    out += inst(spec['kind'], midi, duration) * (0.55 if hero != 'mage' else 0.7)
    return out * level


def phrase(hero, pitches, step, tail=0.25):
    out = blank(step * len(pitches) + tail)
    for i, p in enumerate(pitches):
        last = i == len(pitches) - 1
        put(out, lead(hero, p, step * (2.2 if last else 1.15)), i * step)
    return out


def hero_cue(hero, part):
    if part == 'charge':
        out = blank(0.62)
        if hero == 'knight':
            put(out, smp('draw', 0.5, 1, air=0.6), 0.0, 0.9)
            put(out, tone(55, 0.6, duty=0.25, slide=12, release=0.05) * 0.22, 0)
            put(out, inst('horn', 55, 0.6) * 0.35, 0.02)
        elif hero == 'mage':
            put(out, smp('L_ignite', 0.62, 2, offset=0.15, air=0.4), 0, 0.85)
            for i, p in enumerate([62, 66, 69, 74, 78, 81]):
                put(out, inst('harp', p, 0.3) * 0.32, i * 0.075)
        else:
            put(out, smp('creak', 0.6, 3, air=0.5), 0, 0.8)
            put(out, tone(67, 0.6, duty=0.125, slide=7, release=0.04) * 0.2, 0)
            put(out, high(noise('bowstring', 0.6), 3000) * np.linspace(0, 0.08, len(seconds(0.6))), 0)
        return out
    if part == 'release':
        out = blank(0.55)
        if hero == 'knight':
            put(out, smp('L_swing', 0.43, 0), 0, 0.9)
            put(out, smp('L_wave', 0.34, -2), 0.1, 0.6)
            put(out, inst('trumpet', 62, 0.18) * 0.4, 0)
            put(out, inst('trumpet', 67, 0.3) * 0.4, 0.06)
        elif hero == 'mage':
            put(out, smp('L_launch', 0.5, 0, air=0.3), 0, 0.8)
            put(out, whoosh('fireball', 0.5, 300, 4000, up=False) * 0.6, 0.02)
            put(out, tone(79, 0.4, shape='triangle', slide=-14) * 0.22, 0)
        else:
            t = seconds(0.35)
            twang = tone(50, 0.35, shape='triangle', slide=-3, decay=0.09) * 0.6 + high(noise('twang', 0.35), 2500) * np.exp(-t / 0.02) * 0.4
            put(out, twang, 0)
            put(out, smp('L_arrow', 0.37, 0), 0.04, 0.85)
            put(out, tone(88, 0.12, duty=0.125) * 0.12, 0.0)
        return out
    if part == 'hit':
        if hero == 'knight':
            out = blank(0.45)
            put(out, smp('metalH', 0.45, 0, air=0.4), 0, 0.85)
            put(out, smp('plate', 0.3, 2), 0.01, 0.5)
            put(out, tone(79, 0.2, duty=0.25, decay=0.08) * 0.2, 0)
        elif hero == 'mage':
            out = blank(0.6)
            put(out, smp('L_burst', 0.6, 1, offset=0.0, air=0.5), 0, 0.9)
            put(out, smp('timpani', 0.5, 5, air=0.8), 0, 0.45)
        else:
            out = blank(0.6)
            for i, (at, sh) in enumerate([(0, 0), (0.07, 2), (0.12, -1), (0.2, 3), (0.27, 1), (0.36, 4)]):
                put(out, smp('wood', 0.16, sh + 4, air=0.6), at, 0.6 - i * 0.05)
                put(out, high(noise(f'arrow{i}', 0.05), 4000) * 0.15, at)
        return out
    if part == 'pave':
        out = blank(0.22)
        if hero == 'knight':
            put(out, smp('metalL', 0.2, 3, air=0.5), 0, 0.6)
            put(out, tone(79, 0.14, duty=0.25, decay=0.06) * 0.22, 0)
        elif hero == 'mage':
            put(out, inst('harp', 79, 0.22) * 0.55, 0)
            put(out, tone(67, 0.2, shape='triangle', decay=0.08) * 0.25, 0)
            put(out, smp('glass', 0.15, 7) * 0.2, 0.01)
        else:
            put(out, smp('stepGrass', 0.18, 4, air=0.7), 0, 0.6)
            put(out, inst('recorder', 79, 0.12) * 0.35, 0.01)
        return out
    if part == 'call':
        out = phrase(hero, CALL[hero], {'knight': 0.11, 'mage': 0.065, 'archer': 0.13}[hero], 0.25)
        if hero == 'knight':
            put(out, smp('snare', 0.2, 0, air=0.4), 0, 0.3)
        elif hero == 'archer':
            put(out, smp('tamb', 0.25, 0), 0, 0.3)
        else:
            put(out, smp('bell', 0.4, 26) * 0.18, 0)
        return out
    if part == 'pick':
        call = hero_cue(hero, 'call')
        out = blank(len(call) / RATE + 0.35)
        put(out, call, 0.08)
        put(out, smp({'knight': 'metalM', 'mage': 'glass', 'archer': 'woodH'}[hero], 0.4, 0, air=0.4), 0, 0.55)
        return out
    raise KeyError(part)


# ── 12-12 音效對拍: the side hero's drawings and the scoring strike ───────────
# Each plays on the frame that shows it (src/game/heroSoundCues.ts) or on the strike's 16th-note hop
# (WinLines): short, transient first, so the ear lands on the same frame as the eye.

def hero_extra(hero, part):
    if part == 'weapon_move':
        out = blank(0.32)
        if hero == 'knight':
            put(out, smp('draw', 0.24, -2, air=0.7), 0, 0.65)
            put(out, smp('L_swing', 0.25, 3, air=0.5), 0.02, 0.54)
            put(out, smp('metalL', 0.18, 6, air=0.6), 0.08, 0.23)
        elif hero == 'mage':
            put(out, smp('L_ignite', 0.23, 7, offset=0.1, air=0.5), 0, 0.55)
            put(out, inst('harp', 79, 0.2), 0.016, 0.42)
            put(out, inst('harp', 86, 0.21), 0.06, 0.36)
        else:
            put(out, smp('creak', 0.28, 2, air=0.78), 0, 0.78)
            put(out, smp('wood', 0.12, 7, air=0.5), 0.009, 0.25)
            put(out, smp('cloth2', 0.20, 2, air=0.5), 0.035, 0.34)
        return out
    if part == 'weapon_set':
        out = blank(0.23)
        if hero == 'knight':
            put(out, smp('metalL', 0.18, 2, air=0.76), 0, 0.7)
            put(out, smp('belt', 0.15, 3, air=0.5), 0.022, 0.5)
        elif hero == 'mage':
            put(out, smp('wood', 0.12, 1, air=0.6), 0, 0.36)
            put(out, smp('glass', 0.17, 7, air=0.6), 0.025, 0.52)
            put(out, inst('harp', 81, 0.19), 0.032, 0.3)
        else:
            put(out, smp('wood', 0.12, 9, air=0.9), 0, 0.7)
            put(out, tone(84, 0.12, shape='triangle', slide=-2, decay=0.025), 0.006, 0.23)
            put(out, smp('cloth', 0.16, 4, air=0.5), 0.016, 0.28)
        return out
    if part == 'windup':
        # the wind-up drawing: knight lifts the sword, mage raises the staff, archer draws
        out = blank(0.34)
        if hero == 'knight':
            put(out, smp('belt', 0.25, 2, air=0.5), 0, 0.55)
            put(out, smp('draw', 0.3, 3, offset=0.05, air=0.6), 0.03, 0.6)
            put(out, smp('click', 0.12, 4), 0, 0.35)
        elif hero == 'mage':
            put(out, smp('cloth', 0.3, 2, air=0.5), 0, 0.6)
            for i, q in enumerate([74, 78, 81, 86]):
                put(out, inst('harp', q, 0.2) * 0.28, 0.02 + i * 0.05)
        else:
            put(out, smp('cloth2', 0.22, 3, air=0.5), 0, 0.5)
            put(out, smp('creak', 0.32, 5, offset=0.05, air=0.6), 0.02, 0.6)
        return out
    if part == 'crouch':
        out = blank(0.26)
        put(out, smp('cloth' if hero != 'archer' else 'cloth2', 0.24, 1, air=0.5), 0, 0.6)
        if hero == 'knight':
            put(out, smp('belt', 0.2, 0, air=0.4), 0.02, 0.45)
        return out
    if part == 'guard':
        out = blank(0.24)
        if hero == 'knight':
            put(out, smp('plate', 0.2, 3, air=0.5), 0, 0.5)
        elif hero == 'mage':
            put(out, smp('wood', 0.15, 2, air=0.6), 0, 0.5)
            put(out, inst('harp', 74, 0.18) * 0.2, 0.01)
        else:
            put(out, smp('creak', 0.2, 6, air=0.5), 0, 0.45)
        return out
    if part == 'flourish':
        # the small win's pump at its height: a ring and two notes of the hero's own voice
        out = blank(0.55)
        a, b = {'knight': (74, 79), 'mage': (83, 86), 'archer': (79, 83)}[hero]
        put(out, lead(hero, a, 0.09), 0, 0.7)
        put(out, lead(hero, b, 0.3), 0.08, 0.8)
        if hero == 'knight':
            put(out, smp('metalL', 0.4, 5, air=0.6), 0, 0.5)
        elif hero == 'mage':
            put(out, smp('glass', 0.3, 9, air=0.6), 0.02, 0.3)
            put(out, smp('L_ignite', 0.3, 5, offset=0.2, air=0.4), 0, 0.35)
        else:
            t = seconds(0.25)
            put(out, tone(55, 0.25, shape='triangle', slide=-3, decay=0.07) * 0.45 + high(noise('flick', 0.25), 2500) * np.exp(-t / 0.02) * 0.3, 0)
        return out
    if part == 'flourish_big':
        # everything raised overhead: a stab chord in the hero's voice over its signature texture
        out = blank(1.0)
        root = {'knight': 67, 'mage': 71, 'archer': 74}[hero]
        for i, q in enumerate((root, root + 4, root + 7, root + 12)):
            put(out, lead(hero, q, 0.07), i * 0.045, 0.55)
        put(out, lead(hero, root + 12, 0.6), 0.18, 0.75)
        put(out, lead(hero, root + 7, 0.6), 0.18, 0.45)
        put(out, smp('cymbal', 0.8, 0), 0.18, 0.35)
        if hero == 'knight':
            put(out, smp('metalM', 0.5, 2, air=0.5), 0.18, 0.55)
            put(out, inst('trumpet', root + 12, 0.4) * 0.35, 0.18)
            put(out, smp('snare', 0.2, 0, air=0.4), 0.18, 0.35)
        elif hero == 'mage':
            put(out, smp('L_burst', 0.6, 4, air=0.6), 0.16, 0.45)
            put(out, smp('bell', 0.6, 31) * 0.2, 0.18)
        else:
            t = seconds(0.3)
            put(out, tone(50, 0.3, shape='triangle', slide=-3, decay=0.08) * 0.5 + high(noise('bigflick', 0.3), 2500) * np.exp(-t / 0.02) * 0.35, 0.16)
            put(out, smp('tamb', 0.3, 0), 0.18, 0.4)
            for i in range(4):
                put(out, inst('recorder', root + 12 + (2 if i % 2 else 0), 0.06) * 0.3, 0.3 + i * 0.06)
        return out
    if part == 'line_hit':
        # one paying cell struck: rooted on G5 (WinLines steps it up the key with playbackRate)
        out = blank(0.24)
        if hero == 'knight':
            put(out, smp('metalL', 0.2, 7, air=0.7), 0, 0.55)
            put(out, tone(79, 0.16, duty=0.25, decay=0.05) * 0.35, 0)
            put(out, high(noise('slashhit', 0.06), 3500) * 0.25, 0)
        elif hero == 'mage':
            put(out, smp('L_burst', 0.2, 9, air=0.6), 0, 0.4)
            put(out, tone(79, 0.18, shape='triangle', decay=0.06) * 0.45, 0)
            put(out, inst('harp', 79, 0.2) * 0.35, 0)
        else:
            put(out, smp('wood', 0.14, 8, air=0.7), 0, 0.55)
            put(out, tone(79, 0.14, duty=0.125, decay=0.045) * 0.35, 0)
            put(out, high(noise('arrowhit', 0.04), 4500) * 0.25, 0)
        return out
    if part == 'line_end':
        # the strike arrives: the hero's cadence, D to G
        out = blank(0.6)
        put(out, lead(hero, 74, 0.1), 0, 0.7)
        put(out, lead(hero, 79, 0.42), 0.1, 0.85)
        put(out, smp({'knight': 'plate', 'mage': 'glass', 'archer': 'woodH'}[hero], 0.3, 2, air=0.5), 0.1, 0.4)
        if hero == 'mage':
            # the harp sits under 1 kHz: a bell and the octave above carry it on a phone
            put(out, smp('bell', 0.45, 31) * 0.3, 0.1)
            put(out, inst('harp', 91, 0.35) * 0.35, 0.1)
        return out
    raise KeyError(part)


EXTRA_PARTS = ('windup', 'crouch', 'guard', 'flourish', 'flourish_big', 'weapon_move', 'weapon_set')
LINE_PARTS = ('line_hit', 'line_end')


# ── shared cues ──────────────────────────────────────────────────────────────

def fanfare(duration, heroes, notes, chord_at, cymbal=False):
    out = blank(duration)
    step = (chord_at - 0.05) / max(1, len(notes))
    for i, p in enumerate(notes):
        put(out, lead(heroes[i % len(heroes)], p, step * 1.6), i * step, 0.9)
        if i % 2 == 0:
            put(out, smp('snare', 0.15, 0, air=0.4), i * step, 0.18)
    # final chord: G major, every hero on a chord tone
    hold = duration - chord_at
    for h, p in zip(('knight', 'mage', 'archer'), (67, 71, 74)):
        if h in heroes:
            put(out, lead(h, p + 12 * (h == 'archer'), hold), chord_at, 0.6)
    put(out, tone(43, hold, shape='triangle', release=0.4) * 0.35, chord_at)
    put(out, smp('timpani', 0.8, 0, air=0.6), chord_at, 0.4)
    if cymbal:
        put(out, smp('cymbal', min(1.2, hold), 0), chord_at, 0.45)
        put(out, smp('coins', min(0.9, hold), 0), chord_at + 0.05, 0.35)
    return out


def loop_bed(name, duration, pitches, step, shape, duty, kind=None):
    out = blank(duration)
    for i in range(int(duration / step)):
        p = pitches[i % len(pitches)]
        put(out, tone(p, step * 1.05, shape=shape, duty=duty, release=0.03) * 0.3, i * step)
        if kind:
            put(out, smp(kind, step * 0.9, (i % 3) * 2), i * step, 0.18)
    return out


def shared(name):
    if name == 'btn':
        out = blank(0.12)
        put(out, smp('click', 0.1, 4, air=0.6), 0, 0.6)
        put(out, tone(91, 0.06, duty=0.5) * 0.15, 0)
        return out
    if name == 'spin':
        out = blank(0.36)
        put(out, smp('cloth', 0.3, 2, air=0.5), 0, 0.6)
        for i, p in enumerate([67, 71, 74]):
            put(out, tone(p, 0.1, duty=0.5, release=0.03) * 0.2, 0.03 + i * 0.07)
        return out
    if name.startswith('clapper_'):
        i = int(name[-1]) - 1
        out = blank(0.24)
        put(out, smp('plank', 0.22, i * 0.7 - 1, air=0.6), 0, 0.75)
        put(out, tone((67, 69, 71, 72, 74)[i], 0.08, duty=0.25, decay=0.04) * 0.25, 0.004)
        return out
    if name == 'reel_stop_block':
        out = blank(0.32)
        put(out, smp('woodH', 0.3, 0, air=0.5), 0, 0.7)
        put(out, smp('plank', 0.2, 3), 0.004, 0.5)
        put(out, tone(67, 0.14, duty=0.25, decay=0.06) * 0.3, 0)
        put(out, tone(74, 0.1, duty=0.25, decay=0.05) * 0.2, 0.02)
        return out
    if name.startswith('scatter_'):
        i = int(name[-1]) - 1
        out = blank(0.55)
        put(out, smp('mining', 0.3, i, air=0.6), 0, 0.55)
        p = (67, 71, 74, 78, 81)[i]
        put(out, smp('bell', 0.5, p + 12 - 60) * 0.4, 0.01)
        put(out, inst('harp', p, 0.45) * 0.35, 0.02)
        return out
    if name == 'line_win':
        out = blank(0.5)
        put(out, smp('coins', 0.35, 2, air=0.4), 0, 0.5)
        put(out, inst('harp', 79, 0.4) * 0.4, 0.03)
        put(out, inst('harp', 83, 0.4) * 0.4, 0.12)
        return out
    if name == 'coin_shimmer':
        out = loop_bed(name, 2.0, [79, 83, 86, 91, 86, 83, 79, 74], 0.125, 'pulse', 0.25)
        for i in range(8):
            put(out, smp('coins2', 0.2, i % 4, offset=0.05 * (i % 3)), i * 0.25, 0.16)
        return out
    if name == 'reel_tension':
        out = blank(2.0)
        t = seconds(2.0)
        out += tone(40, 2.0, shape='triangle', release=0.01) * 0.25 * (0.8 + 0.2 * np.sin(2 * np.pi * 2 * t))
        out += loop_bed(name, 2.0, [64, 67, 71, 74, 76, 74, 71, 67], 0.125, 'pulse', 0.125)
        for beat in range(4):
            put(out, smp('timpani', 0.3, 7, air=0.8), beat * 0.5, 0.3)
            put(out, smp('timpani', 0.25, 9, air=0.8), beat * 0.5 + 0.16, 0.18)
        return out
    if name == 'board_number':
        out = blank(0.16)
        put(out, tone(88, 0.05, duty=0.125) * 0.3, 0)
        put(out, tone(95, 0.08, duty=0.125, decay=0.04) * 0.25, 0.05)
        return out
    if name in ('score_preview', 'score_preview_big'):
        notes = [67, 71, 74, 79] if name == 'score_preview' else [67, 71, 74, 79, 83, 86, 91]
        out = blank(0.09 * len(notes) + 0.4)
        for i, p in enumerate(notes):
            put(out, inst('harp', p, 0.4) * 0.45, i * 0.09)
            put(out, tone(p, 0.12, duty=0.25, decay=0.06) * 0.15, i * 0.09)
        return out
    if name == 'plus_spins':
        out = blank(0.85)
        put(out, smp('stamp', 0.3, 0, air=0.6), 0, 0.7)
        for i, p in enumerate([74, 76, 79, 83]):
            put(out, lead(('knight', 'archer', 'mage', 'knight')[i], p, 0.25), 0.1 + i * 0.1, 0.7)
        return out
    if name == 'feature_bell':
        out = blank(0.9)
        put(out, smp('ringBell', 0.8, 5, air=0.3), 0, 0.4)
        for i, p in enumerate([79, 83, 86]):
            put(out, smp('bell', 0.5, p - 60) * 0.35, 0.05 + i * 0.12)
        return out
    if name == 'transition':
        out = blank(0.7)
        put(out, smp('L_blink', 0.34, -1), 0, 0.8)
        put(out, whoosh('transition', 0.6, 400, 6000) * 0.5, 0.05)
        return out
    if name == 'fs_intro':
        out = blank(3.0)
        put(out, smp('L_portal', 1.76, 0, air=0.3), 0, 0.75)
        put(out, whoosh('portal-suck', 1.2, 200, 7000) * 0.4, 0.2)
        # the trio's shout follows as its own cue (banner_fg_all) when the squad banner opens
        put(out, fanfare(1.6, ('knight', 'mage', 'archer'), [64, 67, 71, 74], 0.55), 1.3, 0.75)
        return out
    if name == 'fs_outro':
        return fanfare(3.5, ('knight', 'archer', 'mage'), [67, 71, 74, 79, 76, 79, 83], 1.4, cymbal=True)
    if name == 'fs_chest':
        out = blank(0.9)
        put(out, smp('chest', 0.5, 2, air=0.4), 0, 0.6)
        put(out, smp('coins', 0.7, 0, air=0.3), 0.18, 0.6)
        for i, p in enumerate([74, 79, 83, 86]):
            put(out, inst('harp', p, 0.35) * 0.35, 0.2 + i * 0.07)
        return out
    if name.startswith('multiplier_stamp'):
        grade = int(name[-1]) if name[-1].isdigit() else 1
        out = blank(0.45 + 0.25 * grade)
        put(out, smp(('metalL', 'metalM', 'metalH')[grade - 1], 0.4, 2 - grade, air=0.5), 0, 0.75)
        put(out, tone((74, 79, 86)[grade - 1], 0.18, duty=0.25, decay=0.08) * 0.25, 0)
        if grade >= 2:
            put(out, smp('timpani', 0.4, 5, air=0.6), 0, 0.35)
        if grade == 3:
            put(out, smp('cymbal', 0.6, 0), 0.02, 0.4)
            put(out, inst('horn', 67, 0.18) * 0.4, 0.08)
            put(out, inst('horn', 74, 0.35) * 0.4, 0.2)
        return out
    if name == 'mult_flip':
        out = blank(0.3)
        put(out, smp('flip', 0.25, 2, air=0.5), 0, 0.6)
        put(out, tone(86, 0.12, duty=0.25, decay=0.05) * 0.2, 0.05)
        return out
    if name == 'hero_levelup':
        out = blank(0.75)
        put(out, whoosh('levelup', 0.3, 800, 7000) * 0.5, 0)
        for i, p in enumerate([72, 76, 79, 84]):
            put(out, tone(p, 0.12, duty=0.25, release=0.03) * 0.25, 0.25 + i * 0.07)
        put(out, smp('bell', 0.4, 31) * 0.3, 0.5)
        return out
    if name == 'hero_walk':
        out = blank(0.4)
        put(out, smp('stepStone', 0.15, -1, air=0.5), 0, 0.55)
        put(out, smp('stepGrass', 0.15, 3, air=0.5), 0.03, 0.4)
        put(out, smp('cloth2', 0.18, 4), 0.02, 0.25)
        put(out, smp('stepStone', 0.15, 1, air=0.5), 0.19, 0.5)
        put(out, smp('stepGrass', 0.15, 5, air=0.5), 0.22, 0.35)
        return out
    if name == 'hero_exit':
        out = blank(0.7)
        for i in range(3):
            put(out, smp('stepGrass', 0.15, 3 - i, air=0.5), i * 0.17, 0.5 - i * 0.13)
        for i, p in enumerate([74, 71, 67]):
            put(out, tone(p, 0.14, duty=0.25, release=0.04) * 0.18, 0.1 + i * 0.12)
        return out
    if name == 'banner_open':
        out = blank(0.5)
        put(out, smp('cloth', 0.35, -2, air=0.4), 0, 0.7)
        for i in range(6):
            put(out, smp('snare', 0.1, 0, air=0.5), 0.05 + i * 0.05, 0.12 + i * 0.03)
        return out
    if name == 'banner_close':
        out = blank(0.6)
        put(out, smp('cloth2', 0.3, 0, air=0.4), 0, 0.6)
        put(out, smp('cymbal', 0.5, 2), 0.04, 0.3)
        return out
    if name == 'banner_fg_all':
        out = blank(1.85)
        at = 0.0
        for hero, step in (('knight', 0.11), ('archer', 0.13), ('mage', 0.065)):
            part = phrase(hero, CALL[hero], step, 0.1)
            put(out, part, at, 0.9)
            at += step * len(CALL[hero]) + 0.06
        put(out, fanfare(0.7, ('knight', 'mage', 'archer'), [], 0.0), at, 0.7)
        return out
    if name == 'wild_charge':
        out = blank(0.75)
        put(out, tone(55, 0.75, duty=0.25, slide=12, release=0.05) * 0.2, 0)
        for i in range(10):
            put(out, smp('shaker', 0.08, i * 0.4), i * 0.065, 0.1 + i * 0.03)
        return out
    if name == 'wild_release':
        out = blank(0.45)
        put(out, whoosh('wild_release', 0.35, 500, 6000, up=False) * 0.55, 0)
        put(out, smp('timpani', 0.4, 3, air=0.6), 0.05, 0.5)
        return out
    if name == 'cast_land':
        out = blank(0.3)
        put(out, smp('stepStone', 0.2, -3, air=0.4), 0, 0.7)
        put(out, smp('belt', 0.2, 0), 0.03, 0.35)
        return out
    if name == 'cast_nod':
        out = blank(0.2)
        put(out, smp('latch', 0.15, 2, air=0.5), 0, 0.5)
        put(out, tone(76, 0.08, duty=0.25, decay=0.04) * 0.15, 0)
        return out
    if name == 'cast_pump':
        out = blank(0.6)
        for i, (h, p) in enumerate((('knight', 67), ('archer', 74), ('mage', 79))):
            put(out, lead(h, p, 0.3), i * 0.08, 0.7)
        put(out, smp('clap', 0.2, 0, air=0.3), 0, 0.3)
        return out
    # 12-11 second delivery: the side figure's sigh (§3-1), the free-game crest turning to its owner, the board
    # hero's level-up cheer (§3-2)
    if name == 'cast_sigh':
        out = blank(0.75)
        put(out, smp('cloth2', 0.3, -2, air=0.4), 0, 0.45)
        put(out, inst('recorder', 74, 0.22) * 0.4, 0.05)
        put(out, tone(71, 0.42, duty=0.25, slide=-3, release=0.12) * 0.22, 0.22)
        put(out, smp('belt', 0.2, -3), 0.3, 0.3)
        return out
    if name == 'crest_flip':
        out = blank(0.55)
        put(out, whoosh('crest_flip', 0.28, 1200, 7000) * 0.35, 0)
        put(out, smp('metalL', 0.3, 5, air=0.6), 0.2, 0.55)
        put(out, smp('flip', 0.2, 4, air=0.5), 0.02, 0.35)
        put(out, tone(79, 0.08, duty=0.25, release=0.03) * 0.2, 0.22)
        put(out, tone(86, 0.18, duty=0.25, decay=0.06) * 0.22, 0.3)
        return out
    if name == 'board_cheer':
        out = blank(0.5)
        for i, p in enumerate([79, 83, 86]):
            put(out, tone(p, 0.09, duty=0.125, release=0.03) * 0.22, i * 0.06)
        put(out, smp('clap', 0.2, 3, air=0.3), 0.12, 0.25)
        put(out, smp('tamb', 0.25, 2), 0.14, 0.2)
        return out
    tiers = {
        'win_tier_big': (2.5, ('knight',), [67, 71, 74, 79, 74, 79], 1.3, False),
        'win_tier_super': (3.5, ('knight', 'mage'), [67, 71, 74, 79, 83, 79, 83, 86], 1.9, False),
        'win_tier_mega': (5.0, ('knight', 'mage', 'archer'), [67, 71, 74, 79, 76, 79, 83, 86, 83, 86, 91], 2.7, True),
        'win_tier_max': (6.0, ('knight', 'mage', 'archer'), [67, 71, 74, 79, 83, 86, 91, 86, 83, 86, 91, 95, 91, 95], 3.3, True),
    }
    if name in tiers:
        duration, heroes, notes, chord_at, cymbal = tiers[name]
        out = fanfare(duration, heroes, notes, chord_at, cymbal)
        beat = 0.5
        for i in range(int(chord_at / beat)):
            put(out, smp('tamb', 0.2, 0), i * beat, 0.18)
            put(out, tone(43 if i % 2 == 0 else 50, beat * 0.9, shape='triangle', release=0.05) * 0.3, i * beat)
        return out
    raise KeyError(name)


# ── music ────────────────────────────────────────────────────────────────────

MAJOR = (0, 2, 4, 5, 7, 9, 11)
MINOR = (0, 2, 3, 5, 7, 8, 10)


def degree(scale, d):
    return scale[d % 7] + 12 * (d // 7)


SONGS = {
    # name: bpm, tonic midi, scale, chord degrees per bar, melody (scale degrees per eighth; None = rest)
    'bgm_base': (120, 67, MAJOR, (0, 4, 5, 3, 0, 4, 3, 4),
                 ((0, None, 2, 4, None, 4, 5, 4), (2, None, 1, 0, None, 1, 2, None),
                  (5, None, 4, 2, None, 4, 7, None), (6, 5, 4, None, 2, None, 1, None))),
    'bgm_feature': (132, 64, MINOR, (0, 5, 2, 6, 0, 3, 4, 4),
                    ((7, None, 4, None, 2, 4, 7, 9), (8, None, 7, 4, None, 2, 4, None),
                     (4, 2, 0, None, 2, 4, 6, None), (7, None, 6, 4, 3, None, 1, None))),
    'bgm_super': (144, 60, MINOR, (0, 0, 5, 5, 3, 3, 4, 4),
                  ((0, 0, None, 3, None, 4, 3, None), (5, None, 4, None, 3, 2, 0, None),
                   (7, None, 6, 4, None, 6, 7, None), (8, 7, 6, None, 4, None, 6, None))),
}


def music(name):
    bpm, tonic, scale, chords, motifs = SONGS[name]
    mode = list(SONGS).index(name)
    beat = 60 / bpm
    bars = {0: 32, 1: 36, 2: 40}[mode]
    mix = blank(bars * 4 * beat)
    for bar in range(bars):
        start = bar * 4 * beat
        root_deg = chords[bar % len(chords)]
        triad = [degree(scale, root_deg + k) for k in (0, 2, 4)]
        section = (bar // 8) % 3
        hero = ('knight', 'mage', 'archer')[section]
        # bass
        for step in range(8):
            at = start + step * beat / 2
            if step % 2 == 0 or (mode == 2 and step in (3, 7)):
                bass = tonic - 24 + (triad[0] if step % 4 != 2 else triad[2])
                put(mix, tone(bass, beat * 0.45, shape='triangle', release=0.03), at, 0.2)
                put(mix, tone(bass + 12, beat * 0.3, duty=0.5, release=0.03, decay=0.08), at, 0.035)
            # arpeggio
            arp = tonic - 12 + triad[(step + bar) % 3] + (12 if mode == 1 and step % 4 == 3 else 0)
            put(mix, tone(arp, beat * 0.3, duty=0.5 if mode != 2 else 0.25, release=0.03, decay=0.12), at, 0.07 if mode == 0 else 0.09)
            # drums
            if step in (0, 4) or (mode == 2 and step == 6):
                put(mix, smp('timpani' if mode == 2 else 'darbuka', 0.25, -3 if mode == 2 else -2, air=0.5), at, 0.22)
            if step in (2, 6):
                put(mix, smp('snare' if mode else 'clap', 0.16, 0, air=0.3), at, 0.13)
            if mode == 0 and step % 2 == 1:
                put(mix, smp('tamb', 0.12, 0), at, 0.06)
            if mode >= 1:
                put(mix, smp('hat', 0.06, 2), at, 0.035)
        # melody: two bars on, two bars answer, last bar of 8 a fill
        motif = motifs[(bar // 2) % len(motifs)]
        if bar % 2 == 0 or bar % 8 == 7:
            for step, d in enumerate(motif):
                if d is None:
                    continue
                length = beat * 0.5 * (2 if step + 1 < 8 and motif[step + 1] is None else 1)
                pitch = tonic + degree(scale, d) + (12 if mode >= 1 else 0)
                put(mix, lead(hero, pitch, length * 0.95), start + step * beat / 2, 0.32)
        if mode == 1 and bar % 2 == 1:
            # crystal drips on the answer bars
            for k in range(3):
                put(mix, smp('bell', 0.5, tonic + 24 + triad[k] - 60), start + (k * 1.25 + 0.5) * beat, 0.08)
        if mode == 2 and bar % 8 == 0 and bar:
            put(mix, smp('L_burst', 1.5, -7, offset=0.0), start, 0.14)
    mix = mix + 0.25 * high(mix, 1500)
    edge = round(0.012 * RATE)
    mix[:edge] *= np.linspace(0, 1, edge)
    mix[-edge:] *= np.linspace(1, 0, edge)
    return mix, bpm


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


CUES = (['btn', 'spin', 'reel_stop_block', 'line_win', 'coin_shimmer', 'reel_tension', 'board_number',
         'score_preview', 'score_preview_big', 'plus_spins', 'feature_bell', 'transition', 'fs_intro', 'fs_outro',
         'fs_chest', 'multiplier_stamp_1', 'multiplier_stamp_2', 'multiplier_stamp_3', 'mult_flip', 'hero_levelup',
         'hero_walk', 'hero_exit', 'banner_open', 'banner_close', 'banner_fg_all', 'wild_charge', 'wild_release',
         'cast_land', 'cast_nod', 'cast_pump', 'cast_sigh', 'crest_flip', 'board_cheer', 'win_tier_big', 'win_tier_super', 'win_tier_mega', 'win_tier_max']
        + [f'clapper_{i}' for i in range(1, 6)] + [f'scatter_{i}' for i in range(1, 6)])
HERO_PARTS = ('charge', 'release', 'hit', 'pave', 'call', 'pick')
LOOPS = {'coin_shimmer', 'reel_tension'}


def main():
    if OUT.exists():
        for f in OUT.rglob('*'):
            if f.is_file():
                f.unlink()
    rows, files = [], {}
    jobs = [(n, lambda n=n: shared(n)) for n in CUES]
    jobs += [(f'hero_{p}_{h}', lambda h=h, p=p: hero_cue(h, p)) for h in HEROES for p in HERO_PARTS]
    jobs += [(f'hero_{p}_{h}', lambda h=h, p=p: hero_extra(h, p)) for h in HEROES for p in EXTRA_PARTS]
    jobs += [(f'{p}_{h}', lambda h=h, p=p: hero_extra(h, p)) for h in HEROES for p in LINE_PARTS]
    for name, make in jobs:
        audio = make()
        audio = audio + 0.3 * high(audio, 1500)
        suffix = 'm4a' if len(audio) > 1.5 * RATE else 'wav'
        rel = f'sfx/{name}.{suffix}'
        encode(OUT / rel, audio, 0.5 if name in LOOPS else 0.85)
        files[name] = rel
        rows.append({'file': rel, 'seconds': round(len(audio) / RATE, 3), **measure(audio)})
    for name in SONGS:
        audio, bpm = music(name)
        encode(OUT / f'{name}.m4a', audio, 0.72)
        (OUT / f'{name}.json').write_text(json.dumps({'bpm': bpm, 'start': 0, 'end': len(audio) / RATE}) + '\n', encoding='utf-8')
        rows.append({'file': f'{name}.m4a', 'seconds': round(len(audio) / RATE, 2), **measure(audio)})

    # licences: every recording the pack touched
    catalog = json.loads((LIBRARY / 'cc0-raw/catalog.json').read_text(encoding='utf-8'))
    raw_items = {item['path']: item for pack in catalog for item in pack['files']}
    sources = []
    for kind in sorted(used):
        path = SAMPLES[kind][0]
        if path.startswith('lumina:'):
            rid = path[7:]
            info = json.loads((SOURCE / 'lumina' / f'{rid}.json').read_text(encoding='utf-8'))
            sources.append({'kind': kind, 'source': f'Lumina SFX recipe render {rid}', 'license': 'Lumina SFX licence (single shipped renders)', 'credits': info.get('credits', [])})
        elif path.startswith('cc0-raw/'):
            item = raw_items[path]
            sources.append({'kind': kind, 'source_url': item['download_url'], 'author': item['author'], 'license': 'CC0-1.0', 'sha256': hashlib.sha256((LIBRARY / path).read_bytes()).hexdigest()})
        else:
            pack = path.split('/')[1]
            sources.append({'kind': kind, 'source_url': KENNEY_PAGES[pack], 'file': Path(path).name, 'author': 'Kenney (kenney.nl)', 'license': 'CC0-1.0', 'sha256': hashlib.sha256((LIBRARY / path).read_bytes()).hexdigest()})
    SOURCE.mkdir(parents=True, exist_ok=True)
    (SOURCE / 'LICENSES.json').write_text(json.dumps({'note': 'Every output file is a new mix: recordings are resampled, filtered and layered under original chip melodies.', 'sources': sources}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    # no byte-identical file with the sister game
    sister = {hashlib.sha256(f.read_bytes()).hexdigest() for f in SISTER.rglob('*') if f.is_file()} if SISTER.exists() else set()
    clash = [f.name for f in OUT.rglob('*') if f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() in sister]
    assert not clash, clash
    size = sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file())
    # 12-12: +21 short synced cues (README: one game's pack fills at about 10 MB)
    assert size <= 7_000_000, size
    weak = [r['file'] for r in rows if r['above1k'] < 0.12]
    (SOURCE / 'validation.json').write_text(json.dumps({'bytes': size, 'files': len(rows), 'weakAbove1k': weak, 'rows': rows}, indent=2) + '\n', encoding='utf-8')
    (SOURCE / 'files.json').write_text(json.dumps(files, indent=2) + '\n', encoding='utf-8')
    print(f'{len(rows)} files, {size / 1e6:.2f} MB, sister clashes 0, weak >1k: {weak}')


if __name__ == '__main__':
    main()
