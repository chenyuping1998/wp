"""KO Arcade 像素擂台 — the game's own sound pack (音效需求單 2026-12-18, made 12-19).

90s arcade fighter over real CC0 hits. Nothing is carried over from Hero Squad: new keys and tempos, new lead
voices (FM-driven "guitar" and FM bass instead of chip pulses, horn, harp and recorder), new recordings (Kenney
punches, the OGA breaking/hit set, contrabass pizz, VCSL kick / hand drum / psaltery / harpsichord / FM piano) and
new Lumina renders (laser, servo, fire, flesh, slosh, thunder, rain). The build refuses any file byte-identical to
Hero Squad's or Loot Knight's.

Each fighter owns a sound (game ids: knight = 醉拳老伯, archer = 摔角少女, mage = 拳擊機器人):
  master    psaltery / harpsichord pluck ("sanxian")   gourd slosh, fire catching, wood kicks, a burp on the call
  wrestler  driven FM guitar with a bend               ring-rope twang, body slams, crowd "oh!", cymbal on the call
  robot     square wave, three-note boot beep           servo, telescopic clacks, laser charge and shot

Keys: base E minor 128 bpm (night-market roof), FG A minor 140 (underground pit, crowd bed), super FG F# minor
150 (rooftop storm, thunder); bgm_challenger is a lead an octave up on the FG grid, layered over it.
Output: static/assets/audio/ko_arcade/ (file names = the cue names Sound.svelte maps). Deterministic.

Run:  python design/build_ko_arcade_audio.py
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
SOURCE = APP / 'design/source/ko_arcade_audio'
OUT = APP / 'static/assets/audio/ko_arcade'
OLD = [APP / 'static/assets/audio/hero_squad', APP.parents[0] / 'LootKnight像素地城/static/assets/audio',
       APP.parents[0] / 'HeroSquad英雄小隊/static/assets/audio']
RATE = 44100
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
HEROES = ('knight', 'mage', 'archer')

SAMPLES = {
    # cc0-raw instruments (none of these is in Hero Squad's pack)
    'kick': ('cc0-raw/VCSL/BDrumNew_hit_v5_rr1_Sum.wav', None),
    'handdrum': ('cc0-raw/VCSL/HDrumS_Hit_v3_rr1_Sum.wav', None),
    'darb2': ('cc0-raw/VCSL/Darbuka_2_hit_vl2_rr1.wav', None),
    'snare': ('cc0-raw/VCSL/snare_f1.wav', None),
    'hat': ('cc0-raw/VCSL/HiHat_HitC_v3_rr1_Mid.wav', None),
    'clap': ('cc0-raw/VCSL/Clap_rr1.wav', None),
    'cymbal': ('cc0-raw/VCSL/Fing_Cymb.wav', None),
    'psaltery': ('cc0-raw/VCSL/BowedPsaltery_C4_Main_Pluck_rr1.wav', 60),
    'harpsi': ('cc0-raw/VCSL/Harpsi2_Normal_C4_rr1_Main.wav', 60),
    'fmpiano': ('cc0-raw/VCSL/FMPiano_C4_vl3.wav', 60),
    'marimba': ('cc0-raw/VCSL/Marimba_hit_Outrigger_C4_med_01.wav', 60),
    'cbass': ('cc0-raw/VSCO-2-CE/BKCtbss_Pizz_A1_v1_rr1.wav', 33),
    'clar': ('cc0-raw/VSCO-2-CE/DCClar_stac_D4_v1_rr1_sum.wav', 62),
    # OGA 75 breaking / falling / hit (CC0)
    'break': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_breaking_02.ogg', None),
    'rockbreak': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_rock_breaking_01.ogg', None),
    'woodhit': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_wood_hit_02.ogg', None),
    'metalhit': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_metal_hit_03.ogg', None),
    'hit5': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_hit_05.ogg', None),
    'hit9': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_hit_09.ogg', None),
    'falling': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_falling_03.ogg', None),
    # Kenney impact-sounds (punches and the ring bell are new to this pack)
    'punchM': ('kenney/impact-sounds/Audio/impactPunch_medium_001.ogg', None),
    'punchM2': ('kenney/impact-sounds/Audio/impactPunch_medium_003.ogg', None),
    'punchH': ('kenney/impact-sounds/Audio/impactPunch_heavy_002.ogg', None),
    'punchH2': ('kenney/impact-sounds/Audio/impactPunch_heavy_004.ogg', None),
    'softH': ('kenney/impact-sounds/Audio/impactSoft_heavy_001.ogg', None),
    'ringbell': ('kenney/impact-sounds/Audio/impactBell_heavy_004.ogg', None),
    'tin': ('kenney/impact-sounds/Audio/impactTin_medium_002.ogg', None),
    'plateH': ('kenney/impact-sounds/Audio/impactPlate_heavy_001.ogg', None),
    'woodM': ('kenney/impact-sounds/Audio/impactWood_medium_003.ogg', None),
    'carpet': ('kenney/impact-sounds/Audio/footstep_carpet_002.ogg', None),
    'concrete': ('kenney/impact-sounds/Audio/footstep_concrete_003.ogg', None),
    # Kenney casino / interface / sci-fi
    'coinIn': ('kenney/casino-audio/Audio/chips-handle-3.ogg', None),
    'chips': ('kenney/casino-audio/Audio/chips-collide-2.ogg', None),
    'uiClick': ('kenney/interface-sounds/Audio/click_004.ogg', None),
    'uiSwitch': ('kenney/interface-sounds/Audio/switch_003.ogg', None),
    'laserRetro': ('kenney/sci-fi-sounds/Audio/laserRetro_002.ogg', None),
    'forceField': ('kenney/sci-fi-sounds/Audio/forceField_002.ogg', None),
    'sfImpact': ('kenney/sci-fi-sounds/Audio/impactMetal_002.ogg', None),
    # Lumina renders (design/source/ko_arcade_audio/lumina)
    'L_charge': ('lumina:ko-laser-charge', None),
    'L_shot': ('lumina:ko-laser-shot', None),
    'L_servo': ('lumina:ko-servo', None),
    'L_fire': ('lumina:ko-fire-catch', None),
    'L_thunder': ('lumina:ko-thunder', None),
    'L_flesh': ('lumina:ko-flesh', None),
    'L_slosh': ('lumina:ko-slosh', None),
    'L_rain': ('lumina:ko-rain', None),
}
# lows a phone speaker drops: cut there and let the air layer carry the hit
LOWCUT = {'kick': 140, 'handdrum': 220, 'darb2': 220, 'snare': 200, 'punchM': 260, 'punchM2': 260, 'punchH': 220,
          'punchH2': 220, 'softH': 260, 'woodM': 300, 'carpet': 300, 'concrete': 320, 'plateH': 240, 'woodhit': 260,
          'hit5': 240, 'hit9': 240, 'L_flesh': 240, 'L_thunder': 180, 'L_fire': 260, 'falling': 260, 'cbass': 60}
KENNEY_PAGES = {'impact-sounds': 'https://kenney.nl/assets/impact-sounds', 'casino-audio': 'https://kenney.nl/assets/casino-audio',
                'interface-sounds': 'https://kenney.nl/assets/interface-sounds', 'sci-fi-sounds': 'https://kenney.nl/assets/sci-fi-sounds'}

used: set[str] = set()


# ── synthesis ────────────────────────────────────────────────────────────────

def seconds(duration):
    return np.arange(max(1, round(duration * RATE))) / RATE


def env(t, duration, attack=0.004, release=0.06):
    return np.clip(np.minimum(t / attack, (duration - t) / release), 0, 1)


def hz(midi):
    return 440 * 2 ** ((np.asarray(midi) - 69) / 12)


def fm(midi, duration, *, ratio=1.0, index=2.5, idx_decay=0.12, slide=0.0, bend_at=None, drive=0.0, release=0.06,
       decay=0.0, vibrato=0.0):
    """Two-operator FM: the arcade-board voice. `drive` soft-clips it into a guitar; `bend_at` (s) bends up `slide`."""
    t = seconds(duration)
    if bend_at is None:
        pitch = midi + slide * t / duration
    else:
        pitch = midi + slide * np.clip((t - bend_at) / 0.08, 0, 1)
    pitch = pitch + vibrato * np.sin(2 * np.pi * 6 * t) * np.clip((t - 0.12) / 0.2, 0, 1)
    phase = np.cumsum(hz(pitch)) / RATE
    mod = np.sin(2 * np.pi * phase * ratio) * index * (0.35 + 0.65 * np.exp(-t / idx_decay))
    out = np.sin(2 * np.pi * phase + mod)
    if drive:
        out = np.tanh(out * (1 + drive * 4)) / np.tanh(1 + drive * 4)
    out = out * env(t, duration, release=release)
    if decay:
        out *= np.exp(-t / decay)
    return out


def square(midi, duration, *, duty=0.5, slide=0.0, release=0.03, decay=0.0):
    t = seconds(duration)
    phase = np.cumsum(hz(midi + slide * t / duration)) / RATE
    top = int(min(30, 15000 / hz(midi)))
    out = sum(np.sin(2 * np.pi * phase * k) * np.sin(np.pi * k * duty) / k for k in range(1, max(2, top))) * 1.3
    out = out * env(t, duration, release=release)
    if decay:
        out *= np.exp(-t / decay)
    return out


def noise(name, duration):
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(('ko:' + name).encode()).digest()[:4], 'little'))
    return rng.standard_normal(len(seconds(duration)))


def band(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype='band', fs=RATE, output='sos'), x)


def high(x, f):
    return sosfilt(butter(2, f, btype='high', fs=RATE, output='sos'), x)


def low(x, f):
    return sosfilt(butter(2, f, btype='low', fs=RATE, output='sos'), x)


def swish(name, duration, lo=500, hi=6000, up=True):
    """noise through a moving band: the punch's air"""
    t = seconds(duration)
    n = noise(name, duration)
    edges = np.geomspace(lo, hi, 4)
    out = np.zeros_like(t)
    u = t / duration if up else 1 - t / duration
    for i in range(3):
        out += band(n, edges[i], edges[i + 1]) * np.clip(1 - np.abs(u * 2 - i), 0, 1)
    return out * np.sin(np.pi * t / duration) ** 1.2


def snap(name, duration=0.05, f=2500):
    """the 1–4 kHz "pak" every hit needs on a phone"""
    t = seconds(duration)
    return band(noise(name, duration), f * 0.6, f * 1.8) * np.exp(-t / (duration / 4))


def bell(midi, duration, level=1.0):
    """a boxing-ring bell: inharmonic partials, long ring"""
    t = seconds(duration)
    f0 = hz(midi)
    out = np.zeros_like(t)
    for r, a, d in ((1.0, 1.0, 0.9), (2.76, 0.6, 0.5), (5.4, 0.4, 0.25), (8.93, 0.25, 0.12)):
        out += a * np.sin(2 * np.pi * f0 * r * t) * np.exp(-t / d)
    return out * env(t, duration, attack=0.001, release=0.05) * level


def crowd(name, duration, vowel='oh', swell=True):
    """a crowd shout: many detuned formant voices (no words)"""
    t = seconds(duration)
    out = np.zeros_like(t)
    forms = {'oh': ((480, 900), (850, 1300)), 'ah': ((700, 1150), (1100, 1600)), 'ee': ((300, 2200), (2400, 3000))}[vowel]
    for i in range(10):
        n = noise(f'{name}{i}', duration)
        voice = band(n, *forms[0]) + 0.6 * band(n, *forms[1])
        wob = 1 + 0.3 * np.sin(2 * np.pi * (3 + i * 0.7) * t + i)
        out += voice * wob
    shape = np.sin(np.pi * np.clip(t / duration, 0, 1)) ** (0.6 if swell else 2)
    return out * shape / 10


def burp(duration=0.32):
    """the old master's call: a short glottal burp (pulse train through a falling formant)"""
    t = seconds(duration)
    f = 95 * (1 - 0.25 * t / duration)
    phase = np.cumsum(f) / RATE
    pulses = (phase % 1 < 0.08).astype(float)
    out = band(pulses, 300, 1200) + 0.5 * band(pulses, 1300, 2600)
    return out * np.sin(np.pi * t / duration) ** 0.5


@lru_cache(maxsize=None)
def raw(kind):
    path, _ = SAMPLES[kind]
    used.add(kind)
    file = SOURCE / 'lumina' / f'{path[7:]}.wav' if path.startswith('lumina:') else LIBRARY / path
    cmd = [FFMPEG, '-v', 'error', '-i', str(file), '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-']
    audio = np.frombuffer(subprocess.check_output(cmd), dtype='<f4').astype(np.float64)
    start = int(np.argmax(np.abs(audio) > 0.02 * np.max(np.abs(audio))))
    audio = audio[max(0, start - 30):]
    return audio / max(1e-4, np.max(np.abs(audio)))


def smp(kind, duration, shift=0.0, *, offset=0.0, air=0.0):
    rec = raw(kind)
    idx = offset * RATE + np.arange(len(seconds(duration))) * 2 ** (shift / 12)
    out = np.interp(idx, np.arange(len(rec)), rec, right=0)
    if kind in LOWCUT:
        out = high(out, LOWCUT[kind]) * 0.9 + out * 0.1
        air = max(air, 0.5)
    if air:
        out = out + air * high(out, 1800)
    return out * env(seconds(duration), duration, attack=0.002, release=min(0.06, duration / 3))


def inst(kind, midi, duration, **kw):
    return smp(kind, duration, midi - SAMPLES[kind][1], **kw)


def put(buf, part, at, level=1.0):
    start = round(at * RATE)
    n = min(len(part), len(buf) - start)
    if n > 0 and start >= 0:
        buf[start:start + n] += part[:n] * level


def blank(duration):
    return np.zeros(len(seconds(duration)))


# ── the fighters' voices ─────────────────────────────────────────────────────

def lead(hero, midi, duration, level=1.0):
    out = blank(duration)
    if hero == 'knight':     # the old master: a plucked "sanxian" (psaltery + harpsichord) over a soft FM
        put(out, inst('psaltery', midi, duration), 0, 0.6)
        put(out, inst('harpsi', midi, duration), 0, 0.35)
        put(out, fm(midi, duration, ratio=3, index=1.2, idx_decay=0.05, decay=0.25), 0, 0.18)
    elif hero == 'archer':   # the wrestler: a driven FM guitar, bending into long notes
        bend = 1 if duration > 0.2 else 0
        put(out, fm(midi - bend, duration, ratio=1, index=3.2, drive=0.7, slide=bend, bend_at=0.03, vibrato=0.25 * bend), 0, 0.42)
        put(out, inst('fmpiano', midi, min(duration, 0.4)), 0, 0.2)
    else:                    # the robot: square lead with a marimba tick
        put(out, square(midi, duration, duty=0.5, release=min(0.05, duration / 3)), 0, 0.22)
        put(out, inst('marimba', midi, min(duration, 0.3)), 0, 0.35)
    return out * level


# every call sits on the same E minor grid (爵士猴的教訓): any of them drops into the BGM in time
CALL = {'knight': [71, 74, 76], 'archer': [76, 79, 83], 'mage': [64, 71, 76]}


def phrase(hero, pitches, step, tail=0.2):
    out = blank(step * len(pitches) + tail)
    for i, p in enumerate(pitches):
        put(out, lead(hero, p, step * (2.4 if i == len(pitches) - 1 else 1.1)), i * step)
    return out


def hero_cue(hero, part):
    if part == 'charge':        # super_charge: gourd sloshing / ropes pulled tight / servos charging
        out = blank(0.66)
        if hero == 'knight':
            put(out, smp('L_slosh', 0.5, 3, offset=0.1, air=0.5), 0, 0.7)
            put(out, smp('L_fire', 0.6, 2, offset=0.4, air=0.6), 0.08, 0.55)
            put(out, fm(52, 0.62, ratio=2, index=1.5, slide=12) * 0.12, 0)
        elif hero == 'mage':
            put(out, smp('L_charge', 0.66, 2, air=0.3), 0, 0.75)
            put(out, smp('L_servo', 0.4, 3), 0, 0.45)
            for i, p in enumerate([64, 67, 71, 76]):
                put(out, square(p + 12, 0.07, duty=0.25) * 0.12, 0.1 + i * 0.11)
        else:
            for i in range(4):
                put(out, smp('woodM', 0.12, 4 + i, air=0.5), i * 0.12, 0.3 + i * 0.08)
            put(out, fm(64, 0.6, index=3, drive=0.6, slide=7, bend_at=0.1) * 0.25, 0.02)
            put(out, crowd('charge_oh', 0.62, 'oh'), 0, 0.3)
        return out
    if part == 'release':       # super_release: the heaviest hit, then a hard gap (the hit-stop lives in the gap)
        out = blank(0.5)
        put(out, smp('punchH', 0.3, -1, air=0.6), 0, 0.9)
        put(out, snap(f'rel{hero}', 0.06, 2800), 0, 0.5)
        if hero == 'knight':
            put(out, smp('L_fire', 0.3, 5, offset=0.9, air=0.6), 0, 0.6)
            put(out, inst('harpsi', 52, 0.2) * 0.4, 0)
        elif hero == 'mage':
            put(out, smp('L_shot', 0.3, 0, air=0.4), 0, 0.75)
            put(out, smp('sfImpact', 0.25, 2, air=0.5), 0, 0.4)
        else:
            put(out, smp('L_flesh', 0.3, 0, air=0.6), 0, 0.7)
            put(out, smp('plateH', 0.25, 3, air=0.4), 0.005, 0.3)
        # 6 frames (0.1 s) of silence after the transient: cut the tail hard
        cut = round(0.13 * RATE)
        out[cut:] *= 0
        return out
    if part == 'hit':           # super_cell_hit per fighter: a cell breaks under the move
        out = blank(0.4)
        put(out, smp('break', 0.32, 3, air=0.6), 0, 0.55)
        put(out, snap(f'cell{hero}', 0.05, 3000), 0, 0.4)
        if hero == 'knight':
            put(out, smp('L_fire', 0.3, 7, offset=1.2, air=0.5), 0.01, 0.45)
        elif hero == 'mage':
            put(out, smp('laserRetro', 0.25, -2, air=0.3), 0, 0.4)
        else:
            put(out, smp('softH', 0.25, 2, air=0.6), 0, 0.6)
        return out
    if part == 'pave':          # super_tile_land: wood / ring mat / metal floor tile
        out = blank(0.22)
        kind = {'knight': 'woodhit', 'archer': 'carpet', 'mage': 'tin'}[hero]
        put(out, smp(kind, 0.2, 4, air=0.6), 0, 0.65)
        put(out, lead(hero, 76, 0.12), 0.004, 0.35)
        return out
    if part == 'call':          # super_cutin: the slant band whooshes in under the fighter's call (no voice)
        out = blank(0.85)
        put(out, swish(f'cut{hero}', 0.32, 600, 7000), 0, 0.45)
        if hero == 'knight':
            put(out, burp(0.3), 0.08, 0.55)
            put(out, inst('psaltery', 71, 0.5) * 0.6, 0.36)
            put(out, inst('harpsi', 76, 0.4) * 0.35, 0.36)
        elif hero == 'archer':
            put(out, smp('cymbal', 0.6, -2), 0.08, 0.5)
            put(out, fm(76, 0.5, index=3.4, drive=0.8, slide=3, bend_at=0.12, vibrato=0.3) * 0.38, 0.12)
        else:
            for i, p in enumerate([76, 83, 88]):
                put(out, square(p, 0.09, duty=0.5, release=0.01) * 0.25, 0.1 + i * 0.1)
            put(out, smp('L_servo', 0.3, 5), 0.1, 0.35)
        return out
    if part == 'pick':          # the select screen: 1P picks this fighter
        call = hero_cue(hero, 'call')
        out = blank(len(call) / RATE + 0.25)
        put(out, smp('uiSwitch', 0.15, 0, air=0.5), 0, 0.6)
        put(out, square(88, 0.05, duty=0.25) * 0.15, 0)
        put(out, call, 0.06)
        return out
    raise KeyError(part)


# the side fighter's drawings (heroSoundCues.ts) and the FG jabs (WinLines / damage)
def hero_extra(hero, part):
    if part == 'weapon_move':   # moves the gourd / the belt / the gloves
        out = blank(0.3)
        put(out, swish(f'wm{hero}', 0.22, 800, 5000), 0, 0.4)
        if hero == 'knight':
            put(out, smp('L_slosh', 0.25, 5, offset=0.3, air=0.5), 0.02, 0.55)
        elif hero == 'mage':
            put(out, smp('L_servo', 0.25, 4, offset=0.1), 0.0, 0.5)
        else:
            put(out, smp('carpet', 0.15, 3, air=0.5), 0.05, 0.45)
        return out
    if part == 'weapon_set':
        out = blank(0.22)
        kind = {'knight': 'woodM', 'archer': 'softH', 'mage': 'sfImpact'}[hero]
        put(out, smp(kind, 0.18, 5, air=0.7), 0, 0.6)
        put(out, snap(f'ws{hero}', 0.04, 3200), 0, 0.25)
        return out
    if part == 'windup':
        out = blank(0.34)
        put(out, swish(f'wu{hero}', 0.3, 400, 3500, up=True), 0, 0.35)
        if hero == 'knight':
            put(out, smp('L_slosh', 0.3, 1, offset=0.05, air=0.5), 0.02, 0.5)
        elif hero == 'mage':
            put(out, smp('L_charge', 0.32, 6, offset=0.3), 0, 0.45)
        else:
            put(out, fm(64, 0.3, index=2.5, drive=0.5, slide=5, bend_at=0.05) * 0.18, 0.02)
        return out
    if part == 'crouch':
        out = blank(0.24)
        put(out, smp('carpet', 0.2, -1, air=0.5), 0, 0.5)
        if hero == 'mage':
            put(out, smp('L_servo', 0.2, 1), 0.01, 0.3)
        return out
    if part == 'guard':
        out = blank(0.22)
        put(out, smp({'knight': 'woodhit', 'archer': 'punchM2', 'mage': 'tin'}[hero], 0.18, 3, air=0.6), 0, 0.5)
        return out
    if part == 'flourish':      # small win pump
        out = blank(0.55)
        a, b = {'knight': (71, 76), 'mage': (76, 83), 'archer': (79, 83)}[hero]
        put(out, lead(hero, a, 0.09), 0, 0.75)
        put(out, lead(hero, b, 0.32), 0.09, 0.85)
        put(out, smp('punchM', 0.2, 3, air=0.6), 0, 0.35)
        return out
    if part == 'flourish_big':  # big win: stab chord in the fighter's voice + a crowd roar
        out = blank(1.1)
        root = {'knight': 64, 'mage': 71, 'archer': 67}[hero]
        for i, q in enumerate((root, root + 3, root + 7, root + 12)):
            put(out, lead(hero, q, 0.07), i * 0.045, 0.6)
        put(out, lead(hero, root + 12, 0.65), 0.18, 0.8)
        put(out, lead(hero, root + 7, 0.65), 0.18, 0.45)
        put(out, smp('punchH2', 0.3, 0, air=0.6), 0.18, 0.55)
        put(out, crowd(f'fb{hero}', 0.9, 'ah'), 0.15, 0.4)
        return out
    if part == 'line_hit':      # jab: one short punch, rooted on E5 (musicClock steps it up the key)
        out = blank(0.22)
        put(out, smp('punchM' if hero != 'mage' else 'punchM2', 0.18, 2, air=0.7), 0, 0.75)
        put(out, snap(f'jab{hero}', 0.045, 2600), 0, 0.45)
        put(out, lead(hero, 76, 0.12), 0.003, 0.3)
        if hero == 'mage':
            put(out, square(88, 0.04, duty=0.125) * 0.12, 0)
        return out
    if part == 'line_end':      # the jab lands on the opponent: B to E in the fighter's voice + thud
        out = blank(0.6)
        put(out, smp('punchH2', 0.28, 1, air=0.6), 0, 0.7)
        put(out, lead(hero, 71, 0.1), 0.02, 0.6)
        put(out, lead(hero, 76, 0.4), 0.12, 0.75)
        return out
    raise KeyError(part)


EXTRA_PARTS = ('windup', 'crouch', 'guard', 'flourish', 'flourish_big', 'weapon_move', 'weapon_set')
LINE_PARTS = ('line_hit', 'line_end')
HERO_PARTS = ('charge', 'release', 'hit', 'pave', 'call', 'pick')


# ── shared and fight cues ────────────────────────────────────────────────────

def fanfare(duration, notes, chord_at, root=64, crowd_on=False):
    """an arcade victory phrase: the three voices trade the line, then an E minor (or given) power chord"""
    out = blank(duration)
    step = (chord_at - 0.05) / max(1, len(notes))
    for i, p in enumerate(notes):
        put(out, lead(('archer', 'knight', 'mage')[i % 3], p, step * 1.5), i * step, 0.9)
        if i % 2 == 0:
            put(out, smp('snare', 0.15, 0, air=0.4), i * step, 0.22)
    hold = duration - chord_at
    put(out, fm(root, hold, index=3, drive=0.9, release=0.4) * 0.3, chord_at)
    put(out, fm(root + 7, hold, index=3, drive=0.9, release=0.4) * 0.22, chord_at)
    put(out, fm(root + 12, hold, index=2.5, drive=0.7, release=0.4, vibrato=0.2) * 0.2, chord_at)
    put(out, inst('cbass', root - 24, min(1.2, hold)) * 0.5, chord_at)
    put(out, smp('kick', 0.5, 0, air=0.5), chord_at, 0.5)
    put(out, smp('cymbal', min(1.4, hold), -3), chord_at, 0.45)
    if crowd_on:
        put(out, crowd(f'fan{duration}', hold, 'ah'), chord_at, 0.45)
    return out


def shared(name):
    if name == 'btn':
        out = blank(0.1)
        put(out, smp('uiClick', 0.08, 2, air=0.5), 0, 0.7)
        put(out, square(88, 0.03, duty=0.25) * 0.1, 0)
        return out
    if name == 'spin':          # arcade coin drop + short riser
        out = blank(0.4)
        put(out, smp('coinIn', 0.25, 3, air=0.5), 0, 0.6)
        put(out, fm(64, 0.3, ratio=2, index=2, slide=12, release=0.04) * 0.18, 0.08)
        return out
    if name.startswith('clapper_'):   # reel stop: ring-floor thud + a high snap, a step up each reel
        i = int(name[-1]) - 1
        out = blank(0.22)
        put(out, smp('softH', 0.2, i * 0.8 - 1, air=0.6), 0, 0.7)
        put(out, snap(f'stop{i}', 0.04, 2200 + i * 250), 0, 0.4)
        put(out, inst('cbass', (40, 43, 45, 47, 50)[i], 0.15) * 0.25, 0)
        return out
    if name == 'reel_stop_block':
        out = blank(0.32)
        put(out, smp('punchH', 0.3, -2, air=0.5), 0, 0.7)
        put(out, smp('softH', 0.25, 1), 0.004, 0.45)
        put(out, snap('block', 0.05, 2400), 0, 0.4)
        return out
    if name.startswith('scatter_'):   # the ring bell, one strike higher each S
        i = int(name[-1]) - 1
        out = blank(0.8)
        p = (76, 79, 83, 86, 88)[i]
        put(out, bell(p, 0.75), 0, 0.45)
        put(out, smp('ringbell', 0.6, i * 1.5, air=0.3), 0, 0.4)
        put(out, smp('punchM2', 0.15, 2), 0, 0.3)
        return out
    if name == 'line_win':
        out = blank(0.5)
        put(out, smp('chips', 0.35, 1, air=0.4), 0, 0.45)
        put(out, lead('mage', 76, 0.25), 0.02, 0.6)
        put(out, lead('mage', 83, 0.35), 0.1, 0.6)
        return out
    if name == 'coin_shimmer':  # count-up loop: 16ths on E minor pentatonic
        out = blank(2.0)
        for i, p in enumerate([76, 79, 81, 83, 86, 83, 81, 79] * 2):
            put(out, square(p, 0.11, duty=0.25, release=0.02) * 0.2, i * 0.125)
            if i % 2 == 0:
                put(out, smp('chips', 0.15, i % 5), i * 0.125, 0.15)
        return out
    if name == 'reel_tension':  # crowd builds + heartbeat drum (2 s loop)
        out = blank(2.0)
        put(out, crowd('tension', 2.0, 'oh', swell=False), 0, 0.5)
        for beat in range(4):
            put(out, smp('handdrum', 0.25, -2, air=0.7), beat * 0.5, 0.45)
            put(out, smp('handdrum', 0.2, 1, air=0.7), beat * 0.5 + 0.16, 0.3)
        put(out, fm(40, 2.0, index=1, release=0.01) * 0.15, 0)
        return out
    if name == 'board_number':
        out = blank(0.14)
        put(out, square(88, 0.05, duty=0.5) * 0.25, 0)
        put(out, square(95, 0.07, duty=0.5, decay=0.03) * 0.2, 0.05)
        return out
    if name in ('score_preview', 'score_preview_big'):
        notes = [64, 67, 71, 76] if name == 'score_preview' else [64, 67, 71, 76, 79, 83, 88]
        out = blank(0.08 * len(notes) + 0.4)
        for i, p in enumerate(notes):
            put(out, lead('archer', p, 0.16), i * 0.08, 0.6)
        return out
    if name == 'plus_spins':    # +2 SPINS flies into the counter: coin into the slot
        out = blank(0.7)
        put(out, smp('coinIn', 0.3, 0, air=0.5), 0, 0.7)
        for i, p in enumerate([76, 79, 83, 88]):
            put(out, square(p, 0.08, duty=0.25) * 0.2, 0.1 + i * 0.07)
        return out
    if name == 'feature_bell':  # FG trigger: ring bell rung three times
        out = blank(1.2)
        for i in range(3):
            put(out, bell(81, 0.5), i * 0.18, 0.4)
            put(out, smp('ringbell', 0.45, 3), i * 0.18, 0.35)
        return out
    if name == 'transition':
        out = blank(0.6)
        put(out, swish('transition', 0.5, 300, 7000), 0, 0.6)
        put(out, smp('punchH2', 0.3, -3, air=0.5), 0.42, 0.45)
        return out
    if name == 'fs_intro':      # bell ×3 → VS → ROUND 1 FIGHT!
        out = blank(4.0)
        put(out, shared('feature_bell'), 0, 0.8)
        put(out, swish('vs', 0.5, 300, 6000), 0.85, 0.5)
        put(out, smp('punchH', 0.4, -3, air=0.6), 1.3, 0.7)
        put(out, fm(52, 1.0, index=3, drive=0.9, release=0.3) * 0.25, 1.3)
        put(out, shared('round_fight'), 2.4, 0.85)
        return out
    if name == 'fs_outro':
        return fanfare(3.6, [64, 67, 71, 76, 74, 76, 79, 83], 1.5, crowd_on=True)
    if name == 'fs_chest':      # the poster tears (FG intro): paper + a punch
        out = blank(0.7)
        put(out, swish('tear', 0.3, 1500, 8000), 0, 0.5)
        put(out, smp('punchM', 0.25, 0, air=0.6), 0.22, 0.6)
        return out
    if name.startswith('multiplier_stamp'):   # mult up: rising arpeggio, higher the higher it goes
        grade = int(name[-1]) if name[-1].isdigit() else 1
        out = blank(0.5 + 0.2 * grade)
        notes = [[71, 76, 79], [76, 79, 83, 88], [79, 83, 88, 91, 95]][grade - 1]
        for i, p in enumerate(notes):
            put(out, square(p, 0.09, duty=0.25) * 0.22, i * 0.06)
            put(out, inst('marimba', p, 0.2) * 0.3, i * 0.06)
        put(out, smp('plateH', 0.35, 2 - grade, air=0.5), len(notes) * 0.06, 0.55)
        if grade == 3:
            put(out, smp('cymbal', 0.6, 0), len(notes) * 0.06, 0.4)
        return out
    if name == 'mult_flip':
        out = blank(0.28)
        put(out, swish('mflip', 0.2, 1000, 6000), 0, 0.4)
        put(out, square(86, 0.1, duty=0.25, decay=0.04) * 0.2, 0.08)
        return out
    if name == 'hero_levelup':  # the KO counter lights a fist
        out = blank(0.6)
        put(out, smp('punchM2', 0.2, 3, air=0.6), 0, 0.5)
        for i, p in enumerate([76, 83, 88]):
            put(out, square(p, 0.1, duty=0.5) * 0.18, 0.1 + i * 0.07)
        return out
    if name == 'hero_walk':     # opponent steps in
        out = blank(0.42)
        for i in range(2):
            put(out, smp('concrete', 0.15, -1 + 2 * i, air=0.5), i * 0.2, 0.55)
        return out
    if name == 'hero_exit':
        out = blank(0.6)
        for i in range(3):
            put(out, smp('concrete', 0.15, 2 - i, air=0.5), i * 0.16, 0.5 - i * 0.12)
        return out
    if name == 'banner_open':   # the marquee lights up bulb by bulb
        out = blank(0.45)
        for i in range(6):
            put(out, square(76 + i * 2, 0.04, duty=0.25) * 0.14, i * 0.05)
            put(out, smp('uiClick', 0.05, 6 + i), i * 0.05, 0.2)
        return out
    if name == 'banner_close':
        out = blank(0.45)
        for i in range(4):
            put(out, square(86 - i * 3, 0.05, duty=0.25) * 0.12, i * 0.06)
        put(out, swish('bclose', 0.3, 800, 4000, up=False), 0, 0.3)
        return out
    if name == 'banner_fg_all':   # TRIPLE KO: the three calls in turn, then a stab
        out = blank(1.9)
        at = 0.0
        for hero, step in (('knight', 0.1), ('archer', 0.1), ('mage', 0.08)):
            put(out, phrase(hero, CALL[hero], step, 0.08), at, 0.9)
            at += step * 3 + 0.08
        put(out, smp('punchH', 0.4, -2, air=0.6), at, 0.7)
        put(out, fm(64, 0.7, index=3, drive=0.9, release=0.3) * 0.3, at)
        return out
    if name == 'wild_charge':   # W forecast
        out = blank(0.7)
        put(out, fm(52, 0.7, ratio=2, index=2, slide=12) * 0.18, 0)
        put(out, crowd('wcharge', 0.7, 'oh'), 0, 0.35)
        for i in range(8):   # a tightening hat roll carries it on a phone
            put(out, smp('hat', 0.05, 3 + i * 0.5), i * 0.08, 0.1 + i * 0.03)
        return out
    if name == 'wild_release':  # the W tile slams down
        out = blank(0.45)
        put(out, swish('wrel', 0.25, 600, 6000, up=False), 0, 0.45)
        put(out, smp('punchH2', 0.35, -2, air=0.6), 0.08, 0.7)
        return out
    if name == 'cast_land':
        out = blank(0.3)
        put(out, smp('softH', 0.25, -3, air=0.4), 0, 0.7)
        put(out, snap('land', 0.04, 2200), 0, 0.3)
        return out
    if name == 'cast_nod':
        out = blank(0.2)
        put(out, smp('punchM2', 0.12, 5, air=0.5), 0, 0.4)
        put(out, square(79, 0.06, duty=0.25) * 0.12, 0)
        return out
    if name == 'cast_pump':
        out = blank(0.6)
        for i, (h, p) in enumerate((('knight', 64), ('archer', 71), ('mage', 76))):
            put(out, lead(h, p, 0.3), i * 0.08, 0.7)
        put(out, crowd('pump', 0.5, 'ah'), 0.05, 0.3)
        return out
    if name == 'cast_sigh':     # 2 S and nothing: the crowd goes "aww"
        out = blank(0.8)
        put(out, crowd('sigh', 0.75, 'oh', swell=False), 0, 0.5)
        put(out, fm(71, 0.5, index=1.5, slide=-3, release=0.15) * 0.15, 0.1)
        return out
    if name == 'crest_flip':
        out = blank(0.5)
        put(out, swish('crest', 0.28, 1200, 7000), 0, 0.35)
        put(out, smp('tin', 0.3, 4, air=0.6), 0.2, 0.5)
        put(out, square(88, 0.15, duty=0.25, decay=0.06) * 0.2, 0.28)
        return out
    if name == 'board_cheer':
        out = blank(0.6)
        put(out, crowd('cheer', 0.55, 'ah'), 0, 0.5)
        put(out, smp('clap', 0.2, 2, air=0.3), 0.1, 0.25)
        return out
    # ── the fight (音效需求單 §2-3) ──
    if name in ('hit_small', 'hit_big'):
        big = name == 'hit_big'
        out = blank(0.6 if big else 0.35)
        put(out, smp('punchH' if big else 'punchM', 0.3, -2 if big else 0, air=0.7), 0, 0.85)
        put(out, smp('L_flesh', 0.25, 0 if big else 3, air=0.5), 0.005, 0.5)
        put(out, snap(name, 0.05, 2700), 0, 0.5)
        if big:
            put(out, crowd('hitbig', 0.5, 'oh'), 0.05, 0.45)
        return out
    if name == 'hp_drain':      # falling square glide, as long as the ghost bar
        out = blank(0.36)
        put(out, square(84, 0.34, duty=0.5, slide=-14, release=0.05) * 0.2, 0)
        return out
    if name == 'ko_word':       # KO! slams: burst + crowd roar + the bell ringing on
        out = blank(2.2)
        put(out, smp('punchH2', 0.4, -4, air=0.7), 0, 0.85)
        put(out, smp('rockbreak', 0.5, 0, air=0.5), 0, 0.4)
        put(out, crowd('koroar', 1.8, 'ah'), 0.05, 0.6)
        for i in range(5):
            put(out, bell(81, 0.4), 0.15 + i * 0.13, 0.32)
        return out
    if name == 'ko_slowmo':     # everything sinks: a low tape-stop whoosh
        out = blank(0.9)
        put(out, low(swish('slowmo', 0.9, 200, 2500, up=False), 1800), 0, 0.6)
        put(out, fm(52, 0.9, index=2, slide=-12, release=0.2) * 0.2, 0)
        return out
    if name == 'round_fight':   # ROUND n → FIGHT!: two drum hits
        out = blank(1.2)
        put(out, smp('kick', 0.3, 0, air=0.6), 0, 0.6)
        put(out, smp('snare', 0.3, 0, air=0.4), 0, 0.55)
        put(out, smp('punchH', 0.3, -1, air=0.6), 0.6, 0.75)
        put(out, smp('snare', 0.3, 2, air=0.4), 0.6, 0.6)
        put(out, smp('cymbal', 0.5, -2), 0.6, 0.35)
        return out
    if name == 'perfect':       # the boss is down: a short victory horn line
        return fanfare(2.2, [76, 79, 83, 88], 0.6, root=64, crowd_on=True)
    if name == 'challenger':    # warning-style rising tone
        out = blank(1.4)
        for i in range(3):
            put(out, square(76 + i * 5, 0.3, duty=0.5, slide=4, release=0.04) * 0.22, i * 0.32)
            put(out, square(64 + i * 5, 0.3, duty=0.25, slide=4, release=0.04) * 0.14, i * 0.32)
        put(out, smp('punchH2', 0.4, -3, air=0.6), 0.96, 0.7)
        return out
    tiers = {
        'win_tier_big': (2.5, [64, 67, 71, 76, 71, 76], 1.3, False),
        'win_tier_super': (3.5, [64, 67, 71, 76, 79, 76, 79, 83], 1.9, False),
        'win_tier_mega': (5.0, [64, 67, 71, 76, 74, 76, 79, 83, 79, 83, 88], 2.7, True),
        'win_tier_max': (6.0, [64, 67, 71, 76, 79, 83, 88, 83, 79, 83, 88, 91, 88, 91], 3.3, True),
    }
    if name in tiers:
        duration, notes, chord_at, roar = tiers[name]
        out = fanfare(duration, notes, chord_at, crowd_on=roar)
        beat = 60 / 128
        for i in range(int(chord_at / beat)):
            put(out, smp('kick', 0.2, 0, air=0.4), i * beat, 0.3)
            put(out, smp('hat', 0.08, 2), i * beat + beat / 2, 0.15)
        if name == 'win_tier_max':
            put(out, smp('L_thunder', 2.0, 0, offset=0.0), chord_at, 0.4)
        return out
    raise KeyError(name)


# ── music ────────────────────────────────────────────────────────────────────

MINOR = (0, 2, 3, 5, 7, 8, 10)


def degree(d):
    return MINOR[d % 7] + 12 * (d // 7)


SONGS = {
    # name: bpm, tonic, chord degrees per bar, riff (scale degrees per 8th; None rest), bars
    'bgm_base': (128, 52, (0, 0, 5, 6, 0, 0, 3, 4),
                 ((0, None, 3, 4, None, 4, 6, 4), (7, None, 6, 4, None, 3, 4, None),
                  (5, None, 4, 3, None, 2, 0, None), (4, 4, 6, None, 7, None, 6, None)), 32),
    'bgm_feature': (140, 57, (0, 6, 5, 4, 0, 6, 3, 4),
                    ((7, None, 7, 6, 4, None, 6, 7), (9, None, 7, None, 6, 4, 6, None),
                     (4, 6, 7, None, 4, 3, 2, None), (7, None, 9, 7, 6, None, 4, None)), 36),
    'bgm_super': (150, 54, (0, 0, 6, 6, 5, 5, 4, 4),
                  ((0, 0, None, 3, 4, None, 6, 7), (8, None, 7, 6, None, 4, 3, None),
                   (7, None, 6, 7, None, 9, 10, None), (11, 10, 9, None, 7, None, 6, None)), 40),
}


def music(name, *, challenger=False):
    bpm, tonic, chords, riffs, bars = SONGS[name]
    mode = list(SONGS).index(name)
    beat = 60 / bpm
    mix = blank(bars * 4 * beat)
    if challenger:
        # the extra time layer: the riff an octave up in the wrestler's driven guitar, every bar
        for bar in range(bars):
            start = bar * 4 * beat
            riff = riffs[bar % len(riffs)]
            for step, d in enumerate(riff):
                if d is not None:
                    put(mix, lead('archer', tonic + 24 + degree(d), beat * 0.45), start + step * beat / 2, 0.3)
            put(mix, smp('hat', 0.06, 5), start, 0.05)
        mix = mix + 0.2 * high(mix, 1500)
        return mix, bpm
    for bar in range(bars):
        start = bar * 4 * beat
        root = chords[bar % len(chords)]
        triad = [degree(root + k) for k in (0, 2, 4)]
        hero = ('archer', 'knight', 'mage')[(bar // 8) % 3]
        for step in range(8):
            at = start + step * beat / 2
            # driving 8th-note bass: contrabass pizz + FM bass
            b = tonic - 12 + triad[0] + (12 if step in (3, 7) else 0)
            put(mix, inst('cbass', b, beat * 0.45), at, 0.32)
            put(mix, fm(b, beat * 0.42, ratio=1, index=1.8, idx_decay=0.04, release=0.02), at, 0.1)
            # neon pad stab on the off-beats (base) / power chords (FG)
            if step in (1, 5) and mode == 0:
                for k in triad:
                    put(mix, fm(tonic + 12 + k, beat * 0.4, ratio=2, index=0.8, release=0.05, decay=0.2), at, 0.035)
            if step == 0 and mode >= 1:
                put(mix, fm(tonic + triad[0], beat * 3.6, index=3, drive=0.8, release=0.2) * 0.5, at, 0.12)
                put(mix, fm(tonic + triad[0] + 7, beat * 3.6, index=3, drive=0.8, release=0.2) * 0.5, at, 0.09)
            # drums: rock beat, faster hats in the FG
            if step in (0, 4) or (mode >= 1 and step == 3) or (mode == 2 and step == 7):
                put(mix, smp('kick', 0.25, 0, air=0.4), at, 0.3)
            if step in (2, 6):
                put(mix, smp('snare', 0.18, 0, air=0.3), at, 0.2)
                put(mix, smp('clap', 0.12, 1), at, 0.06)
            put(mix, smp('hat', 0.05, 2 + (step % 2)), at, 0.05 if mode == 0 else 0.07)
            if mode >= 1:
                put(mix, smp('hat', 0.04, 5), at + beat / 4, 0.035)
        # riff: two bars on, two answer; bar 8 of every phrase a fill
        riff = riffs[(bar // 2) % len(riffs)]
        if bar % 2 == 0 or bar % 8 == 7:
            for step, d in enumerate(riff):
                if d is None:
                    continue
                length = beat * 0.5 * (2 if step + 1 < 8 and riff[step + 1] is None else 1)
                put(mix, lead(hero, tonic + 12 + degree(d), length * 0.95), start + step * beat / 2, 0.3)
        if bar % 8 == 7:
            for k in range(4):
                put(mix, smp('handdrum', 0.15, k, air=0.5), start + (2 + k * 0.5) * beat, 0.18)
    if mode == 1:   # the pit: a crowd bed under it all
        bed = crowd('pitbed', len(mix) / RATE, 'oh', swell=False)
        mix += bed * 0.12
    if mode == 2:   # the rooftop storm: rain bed and a thunder roll every 16 bars
        rain = smp('L_rain', 7.0, 0)
        for at in np.arange(0, len(mix) / RATE, 6.5):
            put(mix, rain * np.sin(np.pi * np.linspace(0, 1, len(rain))) ** 0.3, at, 0.1)
        for bar in range(0, bars, 16):
            put(mix, smp('L_thunder', 3.0, -2), bar * 4 * beat + beat, 0.22)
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
    return {'above1k': round(float(spec[freqs > 1000].sum() / total), 3),
            'band1to4k': round(float(spec[(freqs > 1000) & (freqs < 4000)].sum() / total), 3),
            'below400': round(float(spec[freqs < 400].sum() / total), 3)}


CUES = (['btn', 'spin', 'reel_stop_block', 'line_win', 'coin_shimmer', 'reel_tension', 'board_number', 'score_preview',
         'score_preview_big', 'plus_spins', 'feature_bell', 'transition', 'fs_intro', 'fs_outro', 'fs_chest',
         'multiplier_stamp_1', 'multiplier_stamp_2', 'multiplier_stamp_3', 'mult_flip', 'hero_levelup', 'hero_walk',
         'hero_exit', 'banner_open', 'banner_close', 'banner_fg_all', 'wild_charge', 'wild_release', 'cast_land',
         'cast_nod', 'cast_pump', 'cast_sigh', 'crest_flip', 'board_cheer', 'win_tier_big', 'win_tier_super',
         'win_tier_mega', 'win_tier_max', 'hit_small', 'hit_big', 'hp_drain', 'ko_word', 'ko_slowmo', 'round_fight',
         'perfect', 'challenger']
        + [f'clapper_{i}' for i in range(1, 6)] + [f'scatter_{i}' for i in range(1, 6)])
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
        # phone speakers: a cue with too little above 1 kHz gets more air until it has 18 % (the slow-mo stays dull)
        for _ in range(5):
            if name == 'ko_slowmo' or measure(audio)['above1k'] >= 0.18:
                break
            audio = audio + 0.6 * high(audio, 1500)
        suffix = 'm4a' if len(audio) > 0.9 * RATE else 'wav'  # 6 MB budget: anything past 0.9 s is AAC
        rel = f'sfx/{name}.{suffix}'
        encode(OUT / rel, audio, 0.5 if name in LOOPS else 0.88)
        files[name] = rel
        rows.append({'file': rel, 'seconds': round(len(audio) / RATE, 3), **measure(audio)})
    for name in SONGS:
        audio, bpm = music(name)
        encode(OUT / f'{name}.m4a', audio, 0.72)
        (OUT / f'{name}.json').write_text(json.dumps({'bpm': bpm, 'start': 0, 'end': len(audio) / RATE}) + '\n', encoding='utf-8')
        rows.append({'file': f'{name}.m4a', 'seconds': round(len(audio) / RATE, 2), **measure(audio)})
    audio, bpm = music('bgm_feature', challenger=True)
    encode(OUT / 'bgm_challenger.m4a', audio, 0.6)
    (OUT / 'bgm_challenger.json').write_text(json.dumps({'bpm': bpm, 'start': 0, 'end': len(audio) / RATE}) + '\n', encoding='utf-8')
    rows.append({'file': 'bgm_challenger.m4a', 'seconds': round(len(audio) / RATE, 2), **measure(audio)})

    catalog = json.loads((LIBRARY / 'cc0-raw/catalog.json').read_text(encoding='utf-8'))
    raw_items = {item['path']: item for pack in catalog for item in pack['files']}
    sources = []
    for kind in sorted(used):
        path = SAMPLES[kind][0]
        if path.startswith('lumina:'):
            rid = path[7:]
            info = json.loads((SOURCE / 'lumina' / f'{rid}.json').read_text(encoding='utf-8'))
            sources.append({'kind': kind, 'source': f'Lumina SFX recipe render {rid}',
                            'license': 'Lumina SFX licence (single shipped renders)', 'credits': info.get('credits', [])})
        elif path.startswith('cc0-raw/'):
            item = raw_items.get(path, {})
            sources.append({'kind': kind, 'source_url': item.get('download_url', ''), 'author': item.get('author', ''),
                            'license': 'CC0-1.0', 'sha256': hashlib.sha256((LIBRARY / path).read_bytes()).hexdigest()})
        else:
            pack = path.split('/')[1]
            sources.append({'kind': kind, 'source_url': KENNEY_PAGES[pack], 'file': Path(path).name, 'author': 'Kenney (kenney.nl)',
                            'license': 'CC0-1.0', 'sha256': hashlib.sha256((LIBRARY / path).read_bytes()).hexdigest()})
    SOURCE.mkdir(parents=True, exist_ok=True)
    (SOURCE / 'LICENSES.json').write_text(json.dumps({'note': 'Every output file is a new mix: recordings are resampled, filtered and layered under original FM / square melodies.', 'sources': sources}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    old = {hashlib.sha256(f.read_bytes()).hexdigest() for d in OLD if d.exists() for f in d.rglob('*') if f.is_file()}
    clash = [f.name for f in OUT.rglob('*') if f.is_file() and f.suffix != '.json' and hashlib.sha256(f.read_bytes()).hexdigest() in old]
    assert not clash, clash
    size = sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file())
    assert size <= 6_500_000, size
    weak = [r['file'] for r in rows if r['above1k'] < 0.12]
    (SOURCE / 'validation.json').write_text(json.dumps({'bytes': size, 'files': len(rows), 'weakAbove1k': weak, 'rows': rows}, indent=2) + '\n', encoding='utf-8')
    (SOURCE / 'files.json').write_text(json.dumps(files, indent=2) + '\n', encoding='utf-8')
    print(f'{len(rows)} files, {size / 1e6:.2f} MB, clashes with Hero Squad / Loot Knight 0, weak >1k: {weak}')


if __name__ == '__main__':
    main()
