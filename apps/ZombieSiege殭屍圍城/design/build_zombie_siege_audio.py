"""Zombie Siege's own sound pack (ZOMBIESIEGE_音效需求單.md): an 80s B-movie horror comedy, on a 16-bit console.

2027-01-02, to sit with the pixel art: the surf guitar, organ, brass and bass are FM voices (sine modulating sine, a
bright pick that dulls at once), the theremin and the arpeggio are pulse channels, noise is one bit on a clock, every
slide moves 60 times a second, and the recordings (drums, guns, cans, goo) go through an 8-bit sample channel (`dac`).
ARCADE adds the gesture a console would make (a pitch dropping, three notes up) under the cues that carry the game.
The scores, the tempi and every cue's length are as they were: the game's timing tables still hold.
CC0 recordings and single Lumina renders (wp/library/sounds) are resampled, cut, layered and mixed with the synthesis.

  bgm_base     D minor 118 bpm, 32 bars
  bgm_night    G minor 126 bpm: night_stems.m4a holds ten layers one after another (night_stems.json says where);
               Sound.svelte loops them together and opens one more with every free spin. bgm_night.m4a is the full
               mix for a browser without Web Audio.
  bgm_assault  G minor 134 bpm, a rotor under the band
  bgm_dawn     G major 126 bpm, after the sun is up

Pitched cues are rooted on D: game/musicClock.ts walks them up the minor pentatonic, which sits in both keys.
The crew's spoken lines and the nonverbal voices come from the original OpenAI Sound takes in SOURCE; the thirteen
nonverbal files in sfx/ (VOICE_SOURCES.json) are not written here.

Run:  python design/build_zombie_siege_audio.py      (about half a minute, four processes; then design/build_sfx_attack.py)
      --spoken-only cuts the spoken lines again; their hashes are in SOURCE/dialogue/manifest.json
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
from scipy.signal import butter, resample_poly, sosfilt

APP = Path(__file__).resolve().parents[1]
LIBRARY = APP.parents[1] / 'library/sounds'
SOURCE = APP / 'design/source/zombie_siege_audio'
OUT = APP / 'static/assets/audio/zombie_siege'
RATE = 44100
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
CREW = ('sheriff', 'cheer', 'courier')
K = 'kenney/{}/Audio/{}.ogg'.format
V = 'cc0-raw/VCSL/{}.wav'.format
BFH = 'cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/{}'.format

# kind -> (file under library/sounds, root midi for pitched instruments or None)
SAMPLES = {
    'horn': ('cc0-raw/VSCO-2-CE/MOHorn_sus_C3_v1_1.wav', 48),
    'trumpet': ('cc0-raw/VSCO-2-CE/Sum_SHTrumpet_stac_C3_v1_rr1.wav', 48),
    'strings': ('cc0-raw/VSCO-2-CE/LLVln_ArcoVib_C4_p.wav', 60),
    'kick': (V('BDrumNew_hit_v5_rr1_Sum'), None),
    'snare': (V('snare_f1'), None),
    'hat': (V('HiHat_HitC_v3_rr1_Mid'), None),
    'tamb': (V('Tamb1_Hit_v2_rr1_Mid'), None),
    'tom': (V('HDrumS_Hit_v3_rr1_Sum'), None),
    'clap': (V('Clap_rr2'), None),
    'cymbal': (V('Fing_Cymb'), None),
    'trolley': (K('impact-sounds', 'impactMetal_light_001'), None),
    'trolley2': (K('impact-sounds', 'impactMetal_light_004'), None),
    'rack': (K('impact-sounds', 'impactMetal_medium_004'), None),
    'plate': (K('impact-sounds', 'impactPlate_medium_003'), None),
    'plank': (K('impact-sounds', 'impactPlank_medium_002'), None),
    'board': (K('impact-sounds', 'impactWood_medium_003'), None),
    'can': (K('impact-sounds', 'impactTin_medium_004'), None),
    'bell': (K('impact-sounds', 'impactBell_heavy_001'), None),
    'glass': (K('impact-sounds', 'impactGlass_light_003'), None),
    'punch': (K('impact-sounds', 'impactPunch_medium_003'), None),
    'sack': (K('impact-sounds', 'impactSoft_heavy_002'), None),
    'step': (K('impact-sounds', 'footstep_concrete_004'), None),
    'coat': (K('rpg-audio', 'cloth4'), None),
    'strap': (K('rpg-audio', 'beltHandle1'), None),
    'creak': (K('rpg-audio', 'creak2'), None),
    'coins': (K('rpg-audio', 'handleCoins'), None),
    'pouch': (K('rpg-audio', 'handleCoins2'), None),
    'shutter': (K('rpg-audio', 'doorClose_3'), None),
    'pan': (K('rpg-audio', 'metalPot3'), None),
    'goo': (K('sci-fi-sounds', 'slime_000'), None),
    'crunch': (K('sci-fi-sounds', 'explosionCrunch_004'), None),
    'thrust': (K('sci-fi-sounds', 'thrusterFire_002'), None),
    'pop': (K('interface-sounds', 'drop_003'), None),
    'pluck': (K('interface-sounds', 'pluck_001'), None),
    'switch': (K('interface-sounds', 'switch_006'), None),
    'chip': (K('casino-audio', 'chip-lay-2'), None),
    'chips': (K('casino-audio', 'chips-collide-3'), None),
    'flap': (K('casino-audio', 'card-shove-3'), None),
    'paper': (K('casino-audio', 'cards-pack-open-1'), None),
} | {k: (f'lumina:zs-{f}', None) for k, f in {
    'L_revolver': 'revolver', 'L_scatter': 'scatter', 'L_pump': 'pump', 'L_latch': 'latch', 'L_barrel': 'barrel',
    'L_rooster': 'rooster', 'L_horn': 'horn', 'L_moped': 'moped', 'L_box': 'box', 'L_squelch': 'squelch', 'L_cork': 'cork',
    'L_heli': 'heliin', 'L_chop': 'helichop', 'L_tread': 'tread', 'L_gear': 'sprocket', 'L_cannon': 'cannon',
    'L_rocket': 'rocket', 'L_cinder': 'cinder', 'L_heart': 'heart', 'L_diesel': 'diesel', 'L_peel': 'peel', 'L_sparks': 'sparks',
}.items()}
# phone speakers drop everything under about 400 Hz: cut there, let the air layer carry the hit
LOWCUT = {'kick': 90, 'snare': 200, 'tom': 110, 'coat': 350, 'strap': 300, 'rack': 240, 'plate': 220, 'plank': 240, 'board': 220,
          'can': 260, 'punch': 240, 'sack': 220, 'step': 280, 'shutter': 220, 'pan': 260, 'goo': 260, 'crunch': 170, 'thrust': 240,
          'L_revolver': 170, 'L_scatter': 160, 'L_barrel': 170, 'L_cannon': 150, 'L_heli': 200, 'L_chop': 200, 'L_tread': 220,
          'L_gear': 240, 'L_diesel': 220, 'L_moped': 240, 'L_rocket': 260, 'L_cinder': 300, 'L_heart': 90, 'L_box': 260}

STRUCK = {'kick', 'snare', 'tom', 'clap', 'trolley', 'trolley2', 'rack', 'plate', 'plank', 'board', 'can', 'punch', 'sack', 'L_revolver', 'L_scatter', 'L_barrel', 'L_cannon', 'L_cork', 'L_box'}

used: set[str] = set()


# ── synthesis ────────────────────────────────────────────────────────────────

def seconds(duration):
    return np.arange(max(1, round(duration * RATE))) / RATE


def env(t, duration, attack=0.006, release=0.08):
    return np.clip(np.minimum(t / attack, (duration - t) / release), 0, 1)


FRAME = RATE // 60


def ticked(x):
    """A value a console writes once a frame: steps of 1/60 s."""
    return x[np.arange(len(x)) // FRAME * FRAME]


def stepped(e, levels=15):
    """A channel's volume register: sixteen steps."""
    return np.ceil(np.clip(e, 0, 1) * levels - 0.02) / levels


def dac(x, rate=13000, bits=8):
    """The sample channel: held at `rate`, a few bits deep (finer near silence, as the console packs them)."""
    n = len(x)
    peak = np.max(np.abs(x)) if n else 0
    if peak < 1e-6:
        return x
    y = sosfilt(butter(4, rate * 0.46, btype='low', fs=RATE, output='sos'), x)
    y = y[np.minimum(n - 1, np.ceil(np.floor(np.arange(n) * rate / RATE) * RATE / rate).astype(int))]
    y = np.sign(y) * np.sqrt(np.abs(y) / peak)
    y = np.round(y * 2 ** (bits - 1)) / 2 ** (bits - 1)
    return np.sign(y) * y * y * peak


def fm(pitch, ops):
    """One sine, bent by others: `pitch` is a midi number or one per sample, `ops` = ((ratio, index over time), ...)."""
    f = 440 * 2 ** ((np.asarray(pitch, float) - 69) / 12)
    n = len(ops[0][1])
    phase = 2 * np.pi * np.cumsum(np.broadcast_to(f, n)) / RATE
    bend = sum(np.sin(ratio * phase) * index * np.minimum(1, 4200 / (ratio * f)) for ratio, index in ops)
    return np.sin(phase + bend)


def tone(midi, duration, *, shape='pulse', duty=0.25, slide=0.0, release=0.08, decay=0.0, vibrato=0.0):
    t = seconds(duration)
    pitch = ticked(midi + slide * t / duration + vibrato * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.25))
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


def noise(name, duration, clock=17000):
    """The noise channel: one bit, on a clock (a number, or one per sample)."""
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:4], 'little'))
    n = len(seconds(duration))
    at = np.cumsum(np.broadcast_to(np.asarray(clock, float), n)) / RATE
    return rng.choice((-1.0, 1.0), int(at[-1]) + 2)[at.astype(int)]


def band(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], btype='band', fs=RATE, output='sos'), x)


def high(x, f):
    return sosfilt(butter(2, f, btype='high', fs=RATE, output='sos'), x)


def whoosh(name, duration, lo=600, hi=5000, up=True):
    """The noise channel's clock run up (or down), a step a frame."""
    t = seconds(duration)
    u = t / duration if up else 1 - t / duration
    clock = ticked(2.4 * lo * (hi / lo) ** u)
    return high(noise(name, duration, clock), 320) * stepped(np.sin(np.pi * t / duration) ** 1.4) * 0.22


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
    # what is struck starts sharp and falls on to its pitch: a cartoon's hit
    bend = 5 * np.exp(-seconds(duration) / 0.028) if kind in STRUCK else 0
    idx = offset * RATE + np.cumsum(np.broadcast_to(2 ** ((shift + bend) / 12), len(seconds(duration))))
    out = np.interp(idx, np.arange(len(rec)), rec, right=0)
    if kind in LOWCUT:
        out = high(out, LOWCUT[kind]) * 0.92 + out * 0.08
        air = max(air, 0.6)
    if air:
        out = out + air * high(out, 1800)
    return dac(out, 16000 if kind in STRUCK else 12000) * env(seconds(duration), duration, attack=0.002, release=min(0.06, duration / 3))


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




# ── instruments ──────────────────────────────────────────────────────────────

def layer(duration, *parts):
    out = blank(duration)
    for part, at, level in parts:
        put(out, part, at, level)
    return out


def spring(x, wet=0.35, tail=0.5):
    """The console's echo: the same again a tenth of a second on, duller and quieter each time."""
    out = np.concatenate([x, np.zeros(round(tail * RATE))])
    step, back = round(0.104 * RATE), x
    for k in range(1, 4):
        back = sosfilt(butter(1, [220, 3600], btype='band', fs=RATE, output='sos'), back)
        put(out, back, k * step / RATE, wet * 0.9 * 0.55 ** (k - 1))
    return out


@lru_cache(maxsize=None)
def guitar(midi, duration, muted=False, tremolo=0.0):
    """The surf guitar as an FM patch: a bright pick that dulls at once; `tremolo` picks it again every so many seconds."""
    t = seconds(duration)
    since = t % tremolo if tremolo else t
    bright = 2.6 * np.exp(-since / (0.03 if muted else 0.07)) + (0 if muted else 0.9 * np.exp(-since / 0.5))
    wob = ticked(0.16 * np.sin(2 * np.pi * 6 * t) * np.clip((t - 0.16) / 0.2, 0, 1)) if not tremolo else 0
    out = fm(midi + wob, ((3, bright * 0.55), (1, bright * 0.8)))
    out = out * (np.exp(-since / 0.055) if muted else 0.25 + 0.75 * np.exp(-since / 0.3))
    return out * env(t, duration, attack=0.001, release=min(0.05, duration / 3)) * GAIN['guitar_muted' if muted else 'guitar']


@lru_cache(maxsize=None)
def theremin(midi, duration, slide=0.0):
    """The ghost: a hollow pulse channel, its pitch wavering a step a frame."""
    t = seconds(duration)
    vib = 0.42 * np.sin(2 * np.pi * 5.8 * t) * np.minimum(1, t / 0.25)
    pitch = ticked(midi + vib + slide * np.minimum(1, t / max(0.05, duration * 0.35)) - 1.2 * np.exp(-t / 0.05))
    phase = 2 * np.pi * np.cumsum(440 * 2 ** ((pitch - 69) / 12)) / RATE
    out = np.sin(phase) + sum(np.sin(k * phase) / k for k in (3, 5, 7)) * 0.75
    return out * stepped(env(t, duration, attack=0.06, release=min(0.14, duration / 3))) * GAIN['theremin']


@lru_cache(maxsize=None)
def organ(pitches, duration, stab=False):
    """The combo organ as FM: an octave bending each note, the reedy twelfth over it."""
    t = seconds(duration)
    out = blank(duration)
    full = np.ones(len(t))
    for p in pitches:
        out += fm(p, ((2, 1.3 * full), (1, 0.4 * full))) + 0.4 * fm(p + 19, ((1, 0.8 * full),))
    return out / max(1, len(pitches) / 3) * env(t, duration, attack=0.002, release=0.03) * (np.exp(-t / 0.16) if stab else 1) * GAIN['organ']


@lru_cache(maxsize=None)
def synth(midi, duration, cutoff=2400, decay=0.16):
    """An arpeggio note is a pulse channel, narrower the brighter it is asked for; under 1 kHz it is the slap bass (FM)."""
    t = seconds(duration)
    if cutoff < 1000:
        out = fm(midi, ((1, 1.3 + 2.6 * np.exp(-t / 0.08)), (3, 0.5 + 1.2 * np.exp(-t / 0.04)))) * (0.35 + 0.65 * np.exp(-t / decay))
        return out * env(t, duration, attack=0.002, release=0.02) * GAIN['bass']
    out = tone(midi, duration, duty=0.25 if cutoff < 2200 else 0.125, release=0.02)
    return high(out, 120) * stepped(0.2 + 0.8 * np.exp(-t / decay)) * GAIN['arp']


@lru_cache(maxsize=None)
def brass(pitches, duration, fall=0.0):
    """FM horns: the bend opens with the breath."""
    t = seconds(duration)
    breath = 2.5 * np.minimum(1, t / 0.035) * (0.55 + 0.45 * np.exp(-t / 0.22))
    out = blank(duration)
    for p in pitches:
        for cents in (-0.08, 0.09):
            out += fm(ticked(p + cents - fall * t / duration), ((1, breath), (2, 0.25 * breath)))
    return high(out, 110) * env(t, duration, release=min(0.08, duration / 3)) * GAIN['brass']


GAIN = {'guitar': 0.345, 'guitar_muted': 0.3, 'theremin': 0.42, 'organ': 0.119, 'bass': 1.0, 'arp': 0.55, 'brass': 0.136, 'bulb': 0.5}


def thump(pitch=70, duration=0.28, level=1.0):
    t = seconds(duration)
    sweep = np.sin(2 * np.pi * np.cumsum(pitch * (1 + 2.8 * np.exp(-t / 0.02))) / RATE) * np.exp(-t / 0.075)
    return dac(sweep * 0.8 + band(noise('thump', duration), 1100, 3600) * np.exp(-t / 0.011) * 0.6, 22050, 7) * level


def bulb(midi, duration=0.5):
    """A glass bell: the FM chime."""
    t = seconds(duration)
    out = fm(midi, ((3.5, 1.9 * np.exp(-t / 0.07)),)) * np.exp(-t / 0.2) + 0.4 * fm(midi + 12, ((2, np.exp(-t / 0.04)),)) * np.exp(-t / 0.1)
    return out * env(t, duration, attack=0.001) * GAIN['bulb']


def hiss(name, duration, lo=2200, hi=9000, decay=None):
    t = seconds(duration)
    out = band(noise(name, duration), lo, hi) * (0.75 + 0.25 * np.sin(2 * np.pi * 23 * t))
    return 0.75 * out * (np.exp(-t / decay) if decay else 1) * env(t, duration, attack=0.004, release=min(0.12, duration / 3))


def boing(midi, duration=0.3, drop=-7):
    """A spring let go, on a pulse channel."""
    t = seconds(duration)
    pitch = ticked(midi + drop * (t / duration) + 2.6 * np.sin(2 * np.pi * 17 * t) * np.exp(-t / 0.14))
    phase = 2 * np.pi * np.cumsum(440 * 2 ** ((pitch - 69) / 12)) / RATE
    out = sum(np.sin(k * phase) * np.sin(np.pi * k * 0.25) / k for k in range(1, 12))
    return out * stepped(np.exp(-t / (duration * 0.4))) * env(t, duration, attack=0.002) * 0.62


def siren(duration, lo=50, hi=69, rise=0.9):
    """A hand-cranked siren: up, a moment there, and down."""
    t = seconds(duration)
    wind = np.where(t < rise, 1 - np.exp(-t / (rise * 0.35)), np.exp(-(t - rise) / 0.9))
    pitch = ticked(lo + (hi - lo) * wind)
    phase = np.cumsum(440 * 2 ** ((pitch - 69) / 12)) / RATE
    saw = sum(np.sin(2 * np.pi * phase * k) / k for k in range(1, 12)) * 0.5
    return band(saw, 250, 5200) * env(t, duration, attack=0.05, release=0.35)


def cloth_rip(duration, shift=0.0):
    return smp('L_peel', duration, 4 + shift, air=0.6) + 0.35 * hiss(f'rip{shift}', duration, 1800, 7000)


def register():
    """The till: three notes up, a bell and loose change."""
    return layer(0.75, (smp('switch', 0.08, 0), 0, 0.4), (blips((86, 93, 98), 0.05), 0, 0.55), (bulb(86, 0.6), 0.09, 0.7), (bulb(93, 0.5), 0.09, 0.45), (smp('coins', 0.5, 4), 0.14, 0.5))


# ── what a console would do with it ──────────────────────────────────────────

def zap(top, end, duration, duty=0.25):
    """A pulse channel let fall (or run up): quick at first."""
    t = seconds(duration)
    pitch = ticked(end + (top - end) * np.exp(-t / (duration * 0.3)))
    phase = 2 * np.pi * np.cumsum(440 * 2 ** ((pitch - 69) / 12)) / RATE
    out = sum(np.sin(k * phase) * np.sin(np.pi * k * duty) / k for k in range(1, 9))
    return out * stepped(1 - t / duration) * env(t, duration, attack=0.001, release=0.01)


def blips(notes, step, duty=0.25, ring=0.12):
    """A chord too big for one channel: its notes one after another, the last rings."""
    out = blank(step * len(notes) + ring)
    for i, p in enumerate(notes):
        d = step if i < len(notes) - 1 else step + ring
        put(out, tone(p, d, duty=duty, release=0.008) * stepped(np.exp(-seconds(d) / 0.07)), i * step)
    return out


# cue -> the gestures under it: (sound, level). They start with the cue: its attack stays where the timing tables have it
ARCADE = {
    'btn': lambda: [(blips((86, 93), 0.022, ring=0.04), 0.3)],
    'menu_open': lambda: [(blips((74, 81, 86), 0.035, ring=0.1), 0.35)],
    'menu_close': lambda: [(blips((86, 81, 74), 0.03, ring=0.08), 0.32)],
    'buy_confirm': lambda: [(blips((62, 69, 74, 81, 86), 0.045, ring=0.25), 0.4)],
    'spin': lambda: [(zap(45, 69, 0.26, 0.5), 0.34)],
    'reel_go': lambda: [(zap(74, 45, 0.12, 0.5), 0.4)],
    'reel_heavy': lambda: [(zap(81, 38, 0.18, 0.5), 0.45)],
    **{f'reel_{i + 1}': lambda p=p: [(blips((p + 12,), 0.03, 0.5, 0.05), 0.42), (zap(p + 7, p - 12, 0.08, 0.5), 0.3)] for i, p in enumerate((62, 65, 67, 69, 72))},
    'shot_sheriff': lambda: [(zap(103, 50, 0.16), 0.55)],
    'shot_sheriff_2': lambda: [(zap(91, 33, 0.24), 0.55), (noise('boom', 0.3, ticked(9000 * np.exp(-seconds(0.3) / 0.12) + 900)) * stepped(np.exp(-seconds(0.3) / 0.09)), 0.5)],
    'shot_cheer': lambda: [(zap(62, 93, 0.14), 0.45)],
    'shot_cheer_2': lambda: [(zap(57, 86, 0.3, 0.5), 0.4)],
    'shot_courier': lambda: [(blips((69, 74, 69, 74, 69), 0.05, 0.125), 0.35)],
    'shot_courier_2': lambda: [(blips((69, 72), 0.1, 0.5), 0.35)],
    'zombie_pop': lambda: [(zap(88, 40, 0.2), 0.55)],
    'wild_flip': lambda: [(blips((74, 78, 81, 86), 0.032, ring=0.2), 0.5)],
    'wild_pin': lambda: [(zap(93, 62, 0.07), 0.4)],
    'wild_up': lambda: [(blips((74, 86), 0.045, ring=0.16), 0.4)],
    'stamp': lambda: [(zap(69, 38, 0.09, 0.5), 0.35)],
    'drop_land': lambda: [(zap(69, 28, 0.2, 0.5), 0.45)],
    'tank_fire': lambda: [(zap(76, 24, 0.34, 0.5), 0.5), (noise('shell', 0.45, ticked(7000 * np.exp(-seconds(0.45) / 0.16) + 700)) * stepped(np.exp(-seconds(0.45) / 0.13)), 0.5)],
    'glass_slap': lambda: [(zap(72, 36, 0.16, 0.5), 0.4)],
    'plant': lambda: [(zap(84, 36, 0.18, 0.5), 0.4)],
    'splat': lambda: [(zap(79, 40, 0.13, 0.5), 0.35)],
    'hat_pop': lambda: [(zap(69, 93, 0.12), 0.35)],
    'line_fly': lambda: [(zap(74, 93, 0.12), 0.35)],
    'line_hit': lambda: [(blips((74, 81), 0.03, ring=0.08), 0.35)],
    'plate_pop': lambda: [(blips((81, 86, 93), 0.03, ring=0.1), 0.35)],
    'count_tick': lambda: [(blips((93,), 0.02, ring=0.02), 0.4)],
    'stab': lambda: [(zap(74, 50, 0.2, 0.5), 0.25)],
    'act_blast': lambda: [(zap(93, 40, 0.16), 0.45)],
    'act_heart': lambda: [(blips((81, 86), 0.05, ring=0.1), 0.4)],
    'act_lid': lambda: [(zap(69, 88, 0.08), 0.35)],
    'act_spin': lambda: [(zap(67, 86, 0.2), 0.25)],
    'act_salute': lambda: [(blips((69, 74, 81), 0.05, ring=0.1), 0.3)],
    'act_pompom': lambda: [(blips((81, 86, 81), 0.05, 0.125, 0.06), 0.28)],
    'act_grab': lambda: [(zap(50, 62, 0.2, 0.5), 0.3)],
    'act_bite': lambda: [(zap(81, 50, 0.06, 0.5), 0.35)],
    'land_note': lambda: [(blips((74,), 0.05, 0.5, 0.12), 0.35)],
    'drop_body': lambda: [(zap(67, 40, 0.1, 0.5), 0.3)],
    'drop_boot': lambda: [(zap(69, 43, 0.07, 0.5), 0.28)],
    'drop_box': lambda: [(zap(72, 45, 0.07, 0.5), 0.28)],
    'drop_metal': lambda: [(zap(91, 69, 0.07), 0.25)],
}


# ── cues ─────────────────────────────────────────────────────────────────────

REEL = (62, 65, 67, 69, 72)  # D F G A C


def cue(name):
    # ── the interface: bottle caps, a shop till, a torch switch ──
    if name == 'btn':
        return layer(0.12, (smp('chip', 0.08, 3, air=0.4), 0, 0.5), (smp('pop', 0.08, 9), 0.004, 0.4), (band(noise('cap', 0.05), 1600, 3600) * np.exp(-seconds(0.05) / 0.009), 0, 1.1))
    if name == 'menu_open':
        return layer(0.4, (smp('flap', 0.3, 3, air=0.3), 0, 0.7), (smp('switch', 0.08, 2), 0.03, 0.5), (guitar(74, 0.3, True), 0.05, 0.35))
    if name == 'menu_close':
        return layer(0.34, (smp('flap', 0.22, 0, air=0.3), 0, 0.6), (smp('chip', 0.08, -1), 0.1, 0.6), (guitar(69, 0.2, True), 0.1, 0.35))
    if name == 'buy_confirm':  # a pump action, then the riff's first chord
        return spring(layer(0.75, (smp('L_pump', 0.36, 1, air=0.6), 0, 1), (guitar(62, 0.5), 0.3, 0.5), (guitar(69, 0.5), 0.315, 0.45), (guitar(74, 0.5), 0.33, 0.45), (smp('snare', 0.16, 2), 0.3, 0.5)), 0.3, 0.2)
    if name == 'arm_alarm':  # RED ALERT: the klaxon
        out = blank(1.1)
        for i in range(3):
            put(out, tone(62, 0.24, shape='saw', slide=7, release=0.03) * 0.5 + tone(69, 0.24, duty=0.5, slide=7, release=0.03) * 0.2, i * 0.32, 0.8)
        put(out, smp('bell', 0.5, 7, air=0.4), 0, 0.3)
        return out
    if name == 'arm_rescue':  # RESCUE SQUAD: a radio call and a rotor
        t = seconds(0.34)
        call = band(noise('radio', 0.34), 900, 3000) * (0.4 + 0.6 * (np.sin(2 * np.pi * 9 * t) > -0.2)) * env(t, 0.34)
        return layer(1.15, (hiss('squelch', 0.07, 1500, 6000), 0, 0.5), (call, 0.07, 0.4), (tone(86, 0.07, duty=0.5, release=0.02) * 0.4, 0.43, 0.9), (tone(81, 0.1, duty=0.5, release=0.02) * 0.4, 0.52, 0.9),
                     (smp('L_chop', 0.7, 3, air=0.6), 0.42, 0.7))
    # ── the reels: a shopping trolley let go in the car park ──
    if name == 'spin':
        out = layer(0.5, (whoosh('shove', 0.42, 500, 4200), 0, 0.45), (smp('rack', 0.2, 4, air=0.5), 0, 0.55))
        for i, at in enumerate((0.05, 0.115, 0.17, 0.22, 0.265, 0.31)):
            put(out, smp('trolley' if i % 2 else 'trolley2', 0.1, 5 + i * 0.7, air=0.5), at, 0.42 - i * 0.03)
        return out
    if name == 'reel_heavy':
        return layer(0.42, (smp('rack', 0.34, -1, air=0.6), 0, 0.9), (smp('plate', 0.3, 5, air=1.2), 0.006, 0.7), (thump(92), 0, 0.6), (guitar(62, 0.3, True), 0, 0.5), (smp('trolley', 0.2, 1, air=0.8), 0.01, 0.6))
    if name.startswith('reel_') and name[-1].isdigit():
        i = int(name[-1]) - 1
        # the five stops are a drum fill: three toms up, a snare, and the whole kit on the fifth
        drums = [(smp('tom', 0.2, k, air=0.9), 0, 0.75) for k in ((-3, 1, 5)[i:i + 1])]
        if i == 3:
            drums = [(smp('snare', 0.15, 3, air=0.6), 0, 0.6), (smp('tom', 0.18, 8, air=0.8), 0, 0.35)]
        if i == 4:
            drums = [(smp('snare', 0.2, 0, air=0.6), 0, 0.85), (thump(74, 0.24), 0, 0.9), (smp('plate', 0.24, 3, air=0.9), 0.002, 0.5), (smp('cymbal', 0.3, -2), 0, 0.3)]
        return layer(0.3 if i == 4 else 0.2, (smp('trolley', 0.13, i * 1.2, air=0.7), 0, 0.7), (smp('board', 0.12, 3 + i), 0, 0.4), (guitar(REEL[i], 0.18, True), 0, 0.5), (thump(125, 0.1), 0, 0.4), *drums)
    if name == 'reel_go':  # the strips come off their stop: the trolley's brake, a kick, and it rolls
        return layer(0.36, (smp('L_latch', 0.12, 0, air=0.8), 0, 0.7), (smp('can', 0.16, -3, air=0.8), 0, 0.6), (thump(86, 0.2), 0, 0.9), (smp('tamb', 0.12, 2), 0, 0.35),
                     (band(noise('go', 0.05), 1400, 4200) * np.exp(-seconds(0.05) / 0.012), 0, 1.5), (whoosh('roll off', 0.3, 700, 4200, up=False), 0.02, 0.35))
    if name == 'tease_loop':  # a heart on every beat and something under the floor: one bar of 118
        b = 60 / 118
        t = seconds(4 * b)
        out = blank(4 * b)
        for i in range(4):
            put(out, smp('L_heart', 0.3, 4, air=1.2), i * b, 0.55)
            put(out, thump(76, 0.2), i * b, 0.95)
            put(out, thump(64, 0.2), (i + 0.5) * b, 0.6)
            put(out, smp('hat', 0.05, 4), (i + 0.25) * b, 0.14)
            put(out, smp('hat', 0.05, 4), (i + 0.75) * b, 0.18)
        # whole cycles in the bar: no seam
        whole = lambda f: round(f * 4 * b) / (4 * b)
        drone = sum(a * np.sin(2 * np.pi * whole(f) * t) for f, a in ((220, 1), (311, 0.7), (1244, 0.35), (1760, 0.25)))
        return out + drone * (0.09 + 0.13 * (0.5 - 0.5 * np.cos(2 * np.pi * t * 2 / b)))
    # ── the flares (scatter) ──
    if name.startswith('flare_'):
        i = int(name[-1]) - 1
        p = (62, 66, 69, 72, 74)[i]
        return layer(0.88, (smp('L_cork', 0.1, 2 + i), 0, 0.5), (hiss(f'fl{i}', 0.85, 1900 + 250 * i, 8200, 0.38), 0.01, 0.55), (whoosh(f'up{i}', 0.26, 700 + 120 * i, 5200), 0, 0.5),
                     (theremin(p, 0.5, 5), 0.03, 0.5 + 0.06 * i), (bulb(p + 12, 0.7), 0.12, 0.5 + 0.05 * i), (smp('L_sparks', 0.5, 5), 0.16, 0.25))
    if name == 'trigger':
        out = layer(1.5, (smp('L_rocket', 0.9, 4, air=0.5), 0, 0.5), (smp('crunch', 0.4, 6, air=0.6), 0, 0.4))
        for i, p in enumerate((62, 65, 68, 71)):  # the diminished chord every horror film owns
            put(out, organ((p, p + 12), 0.9 - i * 0.1), i * 0.09, 0.7)
            put(out, bulb(p + 24, 0.6), i * 0.09, 0.35)
        put(out, hiss('tr', 1.3, 2000, 8000, 0.5), 0.05, 0.4)
        return spring(out, 0.25, 0.2)
    if name == 'trigger_big':
        out = layer(2.3, (whoosh('night', 1.05, 300, 7000), 0, 0.8), (theremin(62, 1.05, 12), 0, 0.7), (smp('snare', 0.3, -2, air=0.5), 1.05, 0.7), (smp('crunch', 0.7, 2, air=0.7), 1.05, 0.6), (thump(66, 0.3), 1.05, 1),
                    (brass((55, 62, 67, 70), 0.9), 1.05, 1), (guitar(43, 1.1, False, 0.055), 1.05, 0.5), (smp('cymbal', 0.9, -4), 1.05, 0.5))
        for i in range(8):
            put(out, smp('tom', 0.16, i * 0.8, air=0.5), 0.5 + i * 0.066, 0.25 + i * 0.05)
        return spring(out, 0.25, 0.2)
    if name == 'feature_bell':
        return layer(1.4, (siren(1.4, 55, 74, 0.55), 0, 0.55), (smp('bell', 0.5, 9, air=0.5), 0, 0.5), (smp('bell', 0.5, 9, air=0.5), 0.17, 0.5))
    if name == 'doors':
        out = layer(0.95, (smp('shutter', 0.3, 2, air=0.5), 0.4, 0.8), (thump(84), 0.4, 0.7), (whoosh('roll', 0.45, 500, 2600), 0, 0.3))
        for i in range(13):
            put(out, smp('trolley2' if i % 2 else 'can', 0.08, 2 + i * 0.25, air=0.5), 0.02 + i * 0.028, 0.32)
        return out
    if name == 'flare':  # the feature's name: a flare goes up and bursts as the word lands
        return spring(layer(1.5, (smp('L_rocket', 0.3, 7, air=0.7), 0, 0.5), (whoosh('fl', 0.2, 900, 7000), 0, 0.6), (smp('L_barrel', 0.3, 2, air=0.7), 0.16, 0.7), (smp('snare', 0.2, 1), 0.16, 0.5), (brass((62, 67, 74), 0.5), 0.16, 0.9),
                            (hiss('burn', 1.25, 2300, 9000, 0.5), 0.17, 0.45), (smp('L_sparks', 0.9, 4), 0.2, 0.3), (guitar(38, 0.9, False, 0.06), 0.16, 0.4)), 0.25, 0.2)
    # ── the shots ──
    if name == 'aim_sheriff':  # the hammer, twice
        return layer(0.26, (smp('L_latch', 0.12, 5, air=0.6), 0, 0.8), (smp('switch', 0.08, -1), 0.02, 0.5), (smp('L_latch', 0.14, 1, air=0.6), 0.13, 1), (smp('strap', 0.2, 2), 0, 0.3))
    if name == 'aim_cheer':  # the cannon's collar twisted, a breath in
        return layer(0.26, (smp('creak', 0.16, 12, air=0.5), 0, 0.4), (whoosh('inhale', 0.24, 1200, 5200), 0, 0.5), (smp('pop', 0.07, 2), 0.17, 0.6), (smp('tamb', 0.12, 3), 0.02, 0.3))
    if name == 'aim_courier':  # a throttle blip and a box lid
        return layer(0.28, (smp('L_moped', 0.28, 6, offset=0.12, air=0.7), 0, 0.7), (smp('flap', 0.12, 5), 0.05, 0.6))
    if name == 'shot_sheriff':
        return layer(0.62, (smp('L_revolver', 0.5, 1, air=0.7), 0, 1), (thump(95, 0.2), 0, 0.7), (smp('snare', 0.1, 5), 0, 0.4), (whoosh('tracer', 0.26, 1400, 7000, up=False), 0.02, 0.35), (smp('trolley', 0.1, 10), 0.3, 0.16), (smp('trolley', 0.1, 12), 0.38, 0.1))
    if name == 'shot_sheriff_2':
        return layer(0.8, (smp('L_scatter', 0.6, 0, air=0.8), 0, 1), (thump(78, 0.26), 0, 0.9), (smp('crunch', 0.3, 6), 0, 0.35), (smp('L_pump', 0.3, 3, air=0.6), 0.4, 0.7))
    if name == 'shot_cheer':  # a cork the size of a fist, then paper everywhere
        out = layer(0.7, (smp('L_cork', 0.14, -3, air=0.6), 0, 1), (thump(150, 0.16), 0, 0.8), (boing(79, 0.2, 9), 0.01, 0.35), (hiss('confetti', 0.5, 2500, 9500, 0.2), 0.03, 0.5), (smp('paper', 0.4, 6), 0.05, 0.4))
        for i, p in enumerate((74, 79, 81)):
            put(out, bulb(p + 12, 0.25), 0.03 + i * 0.05, 0.28)
        return out
    if name == 'shot_cheer_2':  # the megaphone: a squeal of feedback swept over the row
        t = seconds(0.5)
        ring = np.sin(2 * np.pi * np.cumsum(1250 + 1500 * (t / 0.5) ** 0.6) / RATE) * np.exp(-t / 0.22) * 0.5
        return layer(0.72, (smp('L_cork', 0.14, -5, air=0.6), 0, 0.9), (thump(130, 0.2), 0, 0.9), (ring, 0, 0.5), (np.tanh(tone(69, 0.34, shape='saw', slide=5) * 2.4) * 0.35, 0.02, 0.6), (hiss('conf2', 0.55, 2500, 9500, 0.24), 0.04, 0.5), (bulb(93, 0.3), 0.1, 0.4))
    if name == 'shot_courier':  # a box leaves the hand, turning over
        out = layer(0.55, (smp('L_box', 0.24, 3, air=0.6), 0, 0.7), (smp('flap', 0.16, 4, air=0.4), 0, 0.8), (thump(140, 0.12), 0, 0.6))
        for i in range(5):
            put(out, whoosh(f'box{i}', 0.085, 700 + i * 130, 4300), 0.03 + i * 0.062, 0.62 - i * 0.07)
        return out
    if name == 'shot_courier_2':  # the moped's horn, two short pushes
        return layer(0.72, (smp('L_horn', 0.17, 2, air=0.6), 0, 0.8), (smp('L_horn', 0.26, 2, air=0.6), 0.2, 0.9), (smp('flap', 0.16, 4), 0, 0.6), (thump(120, 0.16), 0, 0.7), (whoosh('box', 0.3, 700, 4500), 0.02, 0.5))
    if name == 'zombie_pop':  # what the round does to a zombie; its own voice is zombie_hit
        return layer(0.4, (smp('punch', 0.18, 3, air=0.7), 0, 1), (smp('L_squelch', 0.22, 7, air=1.6), 0.008, 1), (smp('goo', 0.2, 6, air=1.2), 0.01, 0.5), (smp('can', 0.14, 4, air=0.6), 0, 0.5), (thump(120, 0.16), 0, 0.5), (boing(76, 0.3), 0.05, 0.4), (band(noise('pop', 0.08), 1200, 3800) * np.exp(-seconds(0.08) / 0.014), 0, 1.2))
    if name == 'wild_flip':  # the blink: it is WILD now
        return spring(layer(0.55, (smp('plate', 0.2, 6, air=0.5), 0, 0.6), (guitar(74, 0.4), 0, 0.5), (guitar(81, 0.4), 0.02, 0.45), (bulb(86, 0.5), 0.02, 0.6), (hiss('flash', 0.2, 3000, 9000, 0.06), 0, 0.5)), 0.25, 0.15)
    if name == 'wild_pin':  # a nail gun
        return layer(0.26, (hiss('air', 0.16, 2000, 9000, 0.045), 0, 0.9), (smp('plank', 0.16, 2, air=0.7), 0.012, 0.9), (smp('L_latch', 0.1, 3), 0.01, 0.5), (thump(120, 0.12), 0.012, 0.8))
    if name == 'wild_tape':
        return layer(0.34, (cloth_rip(0.24), 0, 1), (smp('sack', 0.12, 6, air=0.6), 0.2, 0.6))
    if name == 'wild_up':  # one higher: the same note, the caller raises it a semitone a step
        return layer(0.5, (smp('flap', 0.1, 6), 0, 0.5), (smp('trolley2', 0.14, 7), 0.07, 0.4), (bulb(74, 0.45), 0.07, 0.9), (guitar(74, 0.35), 0.07, 0.45))
    if name == 'stamp':
        return layer(0.3, (smp('board', 0.2, 5, air=1.4), 0, 0.8), (thump(125, 0.16), 0, 0.6), (smp('paper', 0.14, 3), 0.01, 0.7), (band(noise('ink', 0.1), 1200, 3800) * np.exp(-seconds(0.1) / 0.016), 0, 1.1))
    # ── the deliveries ──
    if name == 'heli':
        t = seconds(2.9)
        out = blank(2.9)
        near = np.exp(-((t - 1.3) / 0.75) ** 2)
        put(out, smp('L_heli', 2.9, 2, offset=0.6, air=0.9), 0, 0.5)
        for i in range(36):  # the blades, closer and further
            put(out, band(noise(f'blade{i % 3}', 0.06), 500, 3000) * np.exp(-seconds(0.06) / 0.018), i * 0.08, 0.95 * float(near[min(len(near) - 1, round(i * 0.08 * RATE))]))
        return out * (0.12 + 0.88 * near)
    if name == 'drop_land':
        return layer(0.5, (smp('rack', 0.3, -2, air=0.6), 0, 0.7), (smp('plank', 0.24, -3, air=0.6), 0, 0.9), (thump(72, 0.26), 0, 1), (smp('trolley', 0.12, 6), 0.1, 0.25), (hiss('dust', 0.35, 900, 4200, 0.1), 0.01, 0.4))
    if name == 'tank':
        t = seconds(1.5)
        out = smp('L_tread', 1.5, 3, offset=0.3, air=0.9) * 0.5 + smp('L_diesel', 1.5, 2, offset=0.5, air=0.5) * 0.4 + smp('L_gear', 1.5, 4, air=0.6) * 0.25
        for i in range(15):
            put(out, smp('rack', 0.1, 1 + (i % 3) * 2, air=0.6), i * 0.085, 0.4)
        out = out * np.minimum(1, 0.35 + t) * env(t, 1.5, release=0.25)
        put(out, smp('creak', 0.2, 8), 1.1, 0.5)
        return out
    if name == 'tank_fire':
        return layer(0.7, (smp('L_cannon', 0.6, 2, air=0.9), 0, 1), (smp('crunch', 0.35, 4, air=0.7), 0, 0.6), (thump(64, 0.3), 0, 1), (smp('can', 0.16, 2), 0.3, 0.3), (whoosh('lob', 0.35, 600, 3800), 0.03, 0.4))
    # ── the night ──
    if name == 'night_on':  # a bulb: the relay, the buzz, the ring (the caller raises it a semitone a spin)
        t = seconds(0.5)
        buzz = np.tanh(3 * np.sin(2 * np.pi * 200 * t)) * np.exp(-t / 0.09) * (np.sin(2 * np.pi * 31 * t) > -0.3)
        return layer(0.62, (smp('switch', 0.08, 1, air=0.5), 0, 0.7), (high(buzz, 700), 0.02, 0.35), (bulb(79, 0.58), 0.05, 0.8))
    if name == 'dawn':  # cock-crow, sun on the roof at 0.8 s, four bars of daylight
        b = 60 / 126
        out = blank(4.9)
        put(out, smp('L_rooster', 1.9, 0, air=0.4), 0, 0.75)
        put(out, whoosh('sun', 0.8, 500, 7000), 0, 0.5)
        put(out, brass((55, 62, 67, 71), b * 2.4), 0.8, 1.1)
        put(out, smp('cymbal', 1.2, -5), 0.8, 0.5)
        put(out, thump(70), 0.8, 0.8)
        for i, (p, at, d) in enumerate(((74, 2.5, 0.5), (76, 3, 0.5), (79, 3.5, 1), (78, 4.5, 0.5), (79, 5, 2.6))):
            put(out, guitar(p, d * b * 1.6), 0.8 + at * b, 0.55)
            put(out, brass((p - 12, p - 8 if p != 78 else p - 9), d * b), 0.8 + at * b, 0.55)
        put(out, brass((55, 62, 67, 71, 74), 2.4 * b), 0.8 + 5 * b, 0.8)
        for i, p in enumerate((79, 83, 86, 91)):
            put(out, bulb(p, 0.9), 0.84 + i * 0.07, 0.35)
        return spring(out, 0.2, 0.1)
    if name == 'dawn_double':  # every plate over at once, sixteenths apart
        out = layer(1.15, (smp('plate', 0.3, 2, air=0.6), 0, 0.6), (thump(90), 0, 0.7))
        for i, p in enumerate((67, 71, 74, 79, 83, 86)):
            put(out, bulb(p, 0.6), 0.06 + i * 0.05, 0.6)
            put(out, smp('flap', 0.08, 4 + i), 0.02 + i * 0.05, 0.4)
        put(out, guitar(79, 0.6), 0.36, 0.4)
        return out
    # ── wins ──
    if name == 'line_fly':
        return layer(0.28, (whoosh('round', 0.2, 1100, 7000, up=False), 0, 0.55), (guitar(74, 0.24), 0, 0.6), (smp('snare', 0.06, 8), 0, 0.3))
    if name == 'line_win':
        return register()
    if name == 'board_number':  # the total: the chord the stabs were going to, and the till
        return layer(1.1, (brass((50, 62, 66, 69, 74), 0.7), 0, 0.95), (smp('snare', 0.2, 1), 0, 0.6), (smp('cymbal', 0.9, -4), 0, 0.4), (guitar(74, 0.6), 0, 0.4), (register(), 0.02, 0.6))
    if name == 'preview':
        return layer(1.6, (whoosh('pre', 1.1, 300, 6000), 0, 0.6), (theremin(62, 1.15, 7), 0, 0.7), (guitar(50, 1.1, False, 0.06), 0, 0.4), (bulb(86, 0.5), 1.1, 0.7), (smp('snare', 0.16, 3), 1.1, 0.5))
    if name == 'preview_big':
        out = layer(1.9, (siren(1.2, 57, 74, 1.1), 0, 0.4), (whoosh('pre2', 1.1, 300, 7000), 0, 0.7), (theremin(62, 1.15, 12), 0, 0.6), (brass((50, 57, 62, 65), 0.7), 1.1, 1), (smp('crunch', 0.5, 4, air=0.7), 1.1, 0.6), (thump(64, 0.3), 1.1, 1))
        for i in range(9):
            put(out, smp('tom', 0.16, i * 0.7, air=0.6), 0.5 + i * 0.066, 0.2 + i * 0.05)
        return out
    if name == 'coin_loop':  # four beats of 118 of change running through a till, no pitch: it is played at any tempo
        out = blank(4 * 60 / 118)
        for i in range(16):
            put(out, smp('chip' if i % 2 else 'pouch', 0.1, 4 + (i * 3) % 5, air=0.5), i * 15 / 118, 0.7 if i % 4 == 0 else 0.5)
        return out
    if name.startswith('win_'):
        return win(name[4:])
    if name == 'haul':
        b = 60 / 126
        out = blank(3.6)
        for i, (ch, at, d) in enumerate((((55, 59, 62), 0, 0.5), ((55, 59, 62), 0.75, 0.25), ((57, 60, 64), 1, 0.5), ((59, 62, 67), 1.5, 0.5), ((60, 64, 67), 2, 1), ((57, 62, 66), 3, 1), ((55, 62, 67, 71), 4, 2.6))):
            put(out, brass(ch, d * b * 0.95), at * b, 0.9)
            put(out, smp('snare', 0.14, 2), at * b, 0.35)
        for i, p in enumerate((67, 71, 74, 79, 74, 79, 83, 86)):
            put(out, guitar(p, 0.5), i * 0.5 * b, 0.45)
        put(out, register(), 4 * b, 0.9)
        put(out, smp('coins', 0.7, 6), 4.4 * b, 0.5)
        put(out, smp('cymbal', 1.1, -4), 4 * b, 0.5)
        return spring(out, 0.2, 0.2)
    # ── the symbols' acts (src/game/landCues.ts) ──
    click = lambda n, d=0.02: band(noise(n, d * 4), 1300, 4200) * np.exp(-seconds(d * 4) / d)
    if name == 'act_spin':
        return layer(0.26, (whoosh('tw1', 0.13, 900, 5200), 0, 0.8), (whoosh('tw2', 0.12, 1100, 6000), 0.11, 0.6))
    if name == 'act_pump':
        return layer(0.4, (smp('L_pump', 0.34, 3, air=0.9), 0, 1), (click('pump'), 0, 0.6), (smp('trolley', 0.1, 11), 0.25, 0.3))
    if name == 'act_cock':
        return layer(0.2, (smp('L_latch', 0.12, 4, air=0.9), 0, 0.9), (smp('L_latch', 0.1, 7, air=0.9), 0.07, 0.8), (click('cock'), 0, 0.5))
    if name == 'act_blast':
        return layer(0.55, (smp('L_scatter', 0.5, 3, air=0.9), 0, 1), (click('blast', 0.04), 0, 0.7), (smp('trolley', 0.1, 12), 0.3, 0.25))
    if name == 'act_lid':
        return layer(0.3, (smp('L_latch', 0.1, 9), 0, 0.7), (smp('pop', 0.1, 4), 0.01, 0.8), (smp('flap', 0.2, 6), 0.04, 0.6), (boing(81, 0.2, 7), 0.03, 0.3))
    if name == 'act_heart':
        return layer(0.3, (bulb(86, 0.28), 0, 0.8), (smp('pop', 0.08, 7), 0, 0.6), (thump(150, 0.12), 0, 0.4))
    if name == 'act_cans':
        return layer(0.5, *[(smp('can', 0.14, 3 + 3 * i, air=0.8), at, 0.9 - 0.12 * i) for i, at in enumerate((0, 0.127, 0.254, 0.381))])
    if name == 'act_ring':
        return layer(0.4, *[(tone(86 + 5 * (i % 2), 0.05, duty=0.4, release=0.01), i * 0.0636, 0.5) for i in range(6)], (hiss('static', 0.38, 1800, 6000), 0, 0.15))
    if name == 'act_fizz':
        return layer(0.6, (smp('L_cork', 0.12, 3, air=0.8), 0, 0.9), (hiss('foam', 0.58, 2600, 9500, 0.2), 0.01, 0.9), (click('cap'), 0, 0.5))
    if name == 'act_cereal':
        return layer(0.3, *[(smp('chip', 0.06, 5 + (i * 5) % 7, air=0.7), 0.012 * i * (1 + 0.08 * i), 0.8 - 0.05 * i) for i in range(10)], (smp('paper', 0.2, 5), 0, 0.5))
    if name == 'act_zap':
        t = seconds(0.3)
        buzz = np.tanh(4 * np.sin(2 * np.pi * 147 * t)) * (np.sin(2 * np.pi * 47 * t) > -0.2) * np.exp(-t / 0.09)
        return layer(0.32, (high(buzz, 1000), 0, 0.8), (smp('L_sparks', 0.3, 6, air=0.8), 0, 0.7), (click('zap'), 0, 0.9), (smp('trolley2', 0.1, 6), 0, 0.5))
    if name == 'act_strip':
        return layer(0.32, (cloth_rip(0.3, 3), 0, 1), (click('strip'), 0, 0.4))
    if name == 'act_pompom':
        return layer(0.3, (hiss('pom1', 0.12, 2400, 8500, 0.05), 0, 1), (hiss('pom2', 0.16, 2000, 8000, 0.06), 0.127, 0.8), (smp('tamb', 0.12, 3), 0, 0.4))
    if name == 'act_salute':
        return layer(0.34, (smp('strap', 0.16, 6, air=0.7), 0, 0.8), (click('sal'), 0.02, 0.8), (smp('L_horn', 0.14, 5, air=0.6), 0.127, 0.5))
    if name == 'act_grab':
        return layer(0.28, (whoosh('claw', 0.2, 700, 4200), 0, 0.9), (smp('coat', 0.2, 6), 0.02, 0.5), (smp('goo', 0.1, 9, air=1), 0.12, 0.4))
    if name == 'act_bite':
        return layer(0.18, (smp('L_latch', 0.08, -2, air=0.9), 0, 0.8), (click('teeth'), 0, 1), (smp('goo', 0.12, 8, air=1.1), 0.02, 0.5))
    if name == 'act_stretch':
        return layer(0.42, (smp('creak', 0.34, 9, air=0.7), 0, 0.8), (boing(62, 0.4, 14), 0, 0.7), (smp('pop', 0.07, 2), 0.34, 0.6))
    # ── an act's own landing: what it is made of, and a note under it ──
    if name == 'drop_metal':
        return layer(0.24, (smp('can', 0.18, 1, air=0.8), 0, 0.9), (smp('trolley2', 0.14, 3, air=0.6), 0, 0.5), (thump(120, 0.12), 0, 0.5))
    if name == 'drop_box':
        return layer(0.22, (smp('plank', 0.14, 4, air=0.8), 0, 0.8), (smp('paper', 0.14, 2), 0, 0.5), (thump(130, 0.12), 0, 0.5), (click('box'), 0, 0.5))
    if name == 'drop_glass':
        return layer(0.28, (smp('glass', 0.16, 5, air=0.5), 0, 0.5), (bulb(81, 0.25), 0, 0.4), (smp('plank', 0.1, 6, air=0.6), 0, 0.6))
    if name == 'drop_body':
        return layer(0.24, (smp('sack', 0.18, 4, air=1), 0, 0.8), (smp('L_squelch', 0.18, 6, air=1.4), 0, 0.6), (thump(110, 0.14), 0, 0.5), (click('body'), 0, 0.4))
    if name == 'drop_boot':
        return layer(0.22, (smp('step', 0.16, 3, air=1), 0, 0.9), (smp('strap', 0.14, 5), 0.01, 0.4), (thump(120, 0.12), 0, 0.5), (click('boot'), 0, 0.5))
    if name == 'land_note':
        return layer(0.32, (guitar(74, 0.3, True), 0, 0.8), (bulb(74, 0.3), 0, 0.5), (click('note', 0.008), 0, 0.3))
    if name == 'mock':  # wah, wah
        return spring(layer(0.62, (brass((65, 68), 0.2, 1.0), 0, 0.9), (brass((62, 65), 0.34, 2.5), 0.254, 0.9)), 0.15, 0.1)
    # ── wins, on the music ──
    if name == 'line_hit':
        return layer(0.24, (guitar(74, 0.22), 0, 0.7), (bulb(86, 0.22), 0, 0.5), (click('lh', 0.01), 0, 0.5))
    if name == 'plate_pop':
        return layer(0.34, (smp('switch', 0.07, 4), 0, 0.5), (bulb(81, 0.32), 0, 0.7), (bulb(86, 0.3), 0.01, 0.6), (smp('coins', 0.24, 7), 0.02, 0.4))
    if name == 'stab':
        return spring(layer(0.36, (brass((50, 57, 62, 69), 0.28), 0, 1), (smp('snare', 0.16, 2), 0, 0.5), (guitar(74, 0.3), 0, 0.3)), 0.2, 0.1)
    if name == 'count_tick':
        return layer(0.07, (smp('chip', 0.06, 6, air=0.5), 0, 0.8), (click('ct', 0.006), 0, 0.4))
    if name == 'reel_bed':  # one bar of 118: a surf band's tom roll in sixteenths, and the trolley's wheels in eighths
        out = blank(4 * 60 / 118)
        loud = (0, 3, 6, 8, 10, 12, 14, 15)
        for i in range(16):
            at, hit = i * 15 / 118, i in loud
            put(out, smp('tom', 0.12, (2, 2, 4, 0)[i // 4] + (1.5 if i % 2 else 0), air=0.9), at, 0.75 if hit else 0.3)
            if i % 2 == 0:
                put(out, smp('trolley' if i % 4 else 'trolley2', 0.1, 4 + (i * 3) % 5, air=0.6), at, 0.5)
            put(out, smp('hat', 0.05, 4), at, 0.3 if i % 4 == 2 else 0.14)
        for i in (0, 8):
            put(out, thump(84, 0.14), i * 15 / 118, 0.6)
        return out
    if name == 'burn':  # the film catches: a match's flare, celluloid going up, and it crackles out at the edges
        crack = np.random.default_rng(77).uniform(0.06, 0.66, 15)
        return layer(0.8, (click('match', 0.01), 0, 0.7), (whoosh('catch', 0.3, 500, 5200), 0, 0.9), (hiss('film', 0.7, 1500, 6500, 0.22), 0.06, 0.8), (band(noise('roar', 0.6), 260, 1100) * env(seconds(0.6), 0.6, attack=0.08, release=0.45), 0.03, 0.9),
                     *[(click(f'crack{i}', 0.005 + 0.004 * (i % 3)), at, 0.75 - 0.6 * at) for i, at in enumerate(crack)], (smp('L_sparks', 0.6, 6), 0.1, 0.35))
    if name == 'scare':  # a jaw full of loose teeth
        return layer(0.1, (smp('chip', 0.05, 2, air=0.8), 0, 0.8), (click('jaw', 0.008), 0, 0.9), (smp('plank', 0.06, 12, air=0.6), 0, 0.5))
    if name == 'glass_slap':  # flat on the front of the screen
        return layer(0.55, (smp('glass', 0.3, -3, air=0.7), 0, 0.5), (smp('punch', 0.2, 0, air=0.8), 0, 1), (smp('L_squelch', 0.26, 3, air=1.5), 0, 0.9), (thump(70, 0.28), 0, 1),
                     (click('slap', 0.016), 0, 1), (smp('goo', 0.2, 3, air=1.1), 0.05, 0.5), (boing(64, 0.4), 0.06, 0.3))
    # how a zombie leaves (ZombieStage WAYS) and the figure's stunts (crewStunts.ts)
    if name == 'boing':  # off a symbol again: a mattress spring under a soft body
        return layer(0.42, (boing(67, 0.38, 9), 0, 0.9), (boing(79, 0.24, 7), 0.01, 0.35), (smp('punch', 0.14, 5, air=0.8), 0, 0.5), (thump(130, 0.14), 0, 0.5))
    if name == 'dive':  # a slide whistle, down
        t = seconds(0.36)
        phase = np.cumsum(440 * 2 ** ((96 - 20 * (t / 0.36) ** 1.3 + 0.4 * np.sin(2 * np.pi * 9 * t) - 69) / 12)) / RATE
        return layer(0.38, ((np.sin(2 * np.pi * phase) + 0.2 * np.sin(4 * np.pi * phase)) * env(t, 0.36, attack=0.02, release=0.05), 0, 0.5), (whoosh('dive', 0.36, 1500, 5000, False), 0, 0.4))
    if name == 'plant':  # head first into sheet metal, and the legs wobble
        return layer(0.72, (smp('plate', 0.3, 1, air=0.4), 0, 0.8), (smp('punch', 0.2, 1, air=0.7), 0, 1), (thump(84, 0.3), 0, 1), (boing(60, 0.5, 2), 0.05, 0.7), (boing(72, 0.3, 2), 0.3, 0.3))
    if name == 'inflate':  # three breaths of a foot pump, each tighter
        parts = []
        for i in range(3):
            parts += [(whoosh(f'pump{i}', 0.15, 900 + 500 * i, 3600 + 900 * i), i * 0.155, 0.9), (boing(70 + 4 * i, 0.13, 6), i * 0.155 + 0.03, 0.4)]
        return layer(0.5, *parts, (smp('L_peel', 0.12, 9, air=1), 0.36, 0.3))
    if name == 'deflate':  # a balloon let go: the neck flutters, lower and lower
        t = seconds(1.2)
        u = t / 1.2
        flap = 150 - 78 * u + 26 * np.sin(2 * np.pi * 2.6 * t)
        ph = np.cumsum(flap) / RATE
        lips = np.clip(np.sin(2 * np.pi * ph) * 3, -1, 1) * (0.6 + 0.4 * np.sin(2 * np.pi * ph * 0.5))
        reed = band(lips, 500, 4200)
        squeal = np.sin(2 * np.pi * np.cumsum(1500 - 700 * u + 240 * np.sin(2 * np.pi * 5 * t)) / RATE) * (1 - u) ** 2
        return layer(1.24, (reed * env(t, 1.2, attack=0.01, release=0.2), 0, 1), (squeal * env(t, 1.2, attack=0.02, release=0.3), 0, 0.22), (hiss('leak', 1.2, 2500, 8000, 0.7), 0, 0.5))
    if name == 'splat':  # flat on the post
        return layer(0.5, (smp('L_squelch', 0.3, 2, air=1.2), 0.004, 1), (smp('plate', 0.3, 5, air=0.5), 0, 0.8), (smp('punch', 0.16, 2, air=0.8), 0, 0.9), (thump(100, 0.2), 0, 0.7))
    if name == 'whirl':  # a top: whoosh after whoosh, quicker
        parts, at, gap = [], 0.0, 0.16
        while at < 1.0:
            parts.append((whoosh(f'turn{at:.2f}', 0.15, 700 + 900 * at, 3200 + 2600 * at), at, 0.8))
            at, gap = at + gap, max(0.06, gap * 0.88)
        t = seconds(1.15)
        hum = np.sin(2 * np.pi * np.cumsum(300 + 420 * (t / 1.15) ** 1.4) / RATE) * (0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(7 + 14 * t) / RATE))
        return layer(1.2, *parts, (hum * env(t, 1.15, attack=0.08, release=0.25), 0, 0.28))
    if name == 'stunt_up':  # off the ground
        return layer(0.4, (whoosh('leap', 0.34, 500, 5200), 0, 1), (smp('coat', 0.2, 5), 0.02, 0.5), (boing(64, 0.16, 8), 0, 0.3))
    if name == 'hat_pop':  # the hat is blown off
        return layer(0.4, (boing(74, 0.2, 12), 0, 0.6), (smp('coat', 0.16, 8), 0, 0.5), (whoosh('hat', 0.34, 900, 4200), 0.03, 0.7))
    if name == 'hat_land':  # and is back
        return layer(0.26, (smp('sack', 0.14, 7, air=0.8), 0, 0.9), (thump(150, 0.12), 0, 0.6), (smp('strap', 0.1, 6), 0.02, 0.4))
    if name == 'glass_slide':  # and down it: a wet finger on a window pane
        t = seconds(0.5)
        pitch = 1500 + 900 * (t / 0.5) ** 1.5 + 60 * np.sin(2 * np.pi * 31 * t)
        rub = np.sin(2 * np.pi * np.cumsum(pitch) / RATE) * (0.55 + 0.45 * np.sin(2 * np.pi * 43 * t)) * env(t, 0.5, attack=0.03, release=0.2)
        return layer(0.52, (rub, 0, 0.4), (band(noise('rub', 0.5), 1200, 3600) * env(t, 0.5, attack=0.05, release=0.25), 0, 0.35))
    if name == 'tease_rise':  # one bar of 118, its last moment on the stop
        b = 60 / 118
        out = layer(4 * b, (whoosh('rise', 4 * b, 300, 7000), 0, 0.5), (theremin(62, 4 * b, 12), 0, 0.5))
        for i in range(8):
            put(out, smp('snare', 0.09, 3 + i * 0.4), (2 + i / 4) * b, 0.12 + 0.05 * i)
        return out * np.linspace(0.35, 1, len(out))
    if name == 'crew_cloth':
        return layer(0.3, (smp('coat', 0.28, 3), 0, 0.8), (smp('strap', 0.18, 4), 0.05, 0.3))
    if name == 'crew_snap':
        return layer(0.16, (band(smp('clap', 0.14, 4), 1100, 6000), 0, 1), (band(noise('snp', 0.1), 1700, 2500) * np.exp(-seconds(0.1) / 0.015), 0, 1.3))
    raise KeyError(name)


def win(size):
    """BIG, SUPER, MEGA, MAX: one surf riff, each level a third higher, longer and with more of the band."""
    i = ('big', 'super', 'mega', 'max').index(size)
    b = 60 / 132  # Win.svelte STING_BPM: the levels follow each other on one beat
    up = (0, 3, 5, 8)[i]
    length = (2.9, 2.9, 3.0, 3.9)[i]
    out = blank(length)
    riff = ((62, 0, .5), (62, .5, .25), (65, .75, .25), (67, 1, .5), (69, 1.5, .5), (72, 2, .25), (69, 2.25, .25), (67, 2.5, .5), (69, 3, 1), (74, 4, 2))
    for p, at, d in riff:
        put(out, guitar(p + up, d * b * 1.3, False, 0.055 if d >= 1 else 0.0), at * b, 0.6)
        if i:
            put(out, guitar(p + up + 12, d * b * 1.2), at * b, 0.25 + 0.05 * i)
    for at, ch in ((0, (50, 57, 62)), (1, (50, 57, 62)), (1.5, (53, 60, 65)), (3, (57, 61, 64)), (4, (50, 57, 62, 66))):
        put(out, brass(tuple(p + up for p in ch), (0.4 if at < 4 else 2.2) * b), at * b, 0.62 + 0.1 * i)
    for k in range(8 + 2 * i):
        put(out, smp('kick', 0.2, 2), k * 0.5 * b, 0.35 if k % 2 == 0 else 0)
        put(out, smp('snare', 0.14, 2), k * 0.5 * b, 0.4 if k % 4 == 2 or k == 8 else 0)
        put(out, smp('tamb', 0.1, 2), k * 0.5 * b, 0.25)
    for k in range(6):
        put(out, smp('tom', 0.14, k), (3.0 + k / 6) * b, 0.3 + 0.05 * k)
    put(out, smp('cymbal', 1.2, -4), 0, 0.45)
    put(out, smp('cymbal', 1.3, -5), 4 * b, 0.55)
    put(out, smp('crunch', 0.5, 4, air=0.8), 0, 0.35 + 0.12 * i)
    put(out, thump(66), 0, 0.9)
    put(out, thump(60), 4 * b, 1)
    if i >= 1:
        put(out, register(), 4 * b, 0.6)
    if i >= 2:
        put(out, theremin(74 + up, 1.9 * b, 4), 4 * b, 0.45)
        put(out, smp('coins', 0.7, 5), 4.6 * b, 0.5)
    if i == 3:
        put(out, siren(1.7, 57, 74, 0.6), 4 * b, 0.3)
        for k, p in enumerate((82, 86, 89, 94, 98)):
            put(out, bulb(p, 0.8), (4 + k * 0.25) * b, 0.4)
    return spring(out, 0.2, 0.1)


# ── music ────────────────────────────────────────────────────────────────────

MINOR = (0, 2, 3, 5, 7, 8, 10)
PENTA = (0, 3, 5, 7, 10, 12, 15, 17, 19)


def chord(tonic, deg, minor=True):
    scale = MINOR if minor else (0, 2, 4, 5, 7, 9, 11)
    def at(d):
        return tonic + scale[d % 7] + 12 * (d // 7)
    ch = [at(deg), at(deg + 2), at(deg + 4)]
    if minor and deg == 4:
        ch[1] += 1  # the leading note
    return tuple(ch)


@lru_cache(maxsize=None)
def drum(kind):
    if kind == 'kick':
        return thump(56, 0.26) + smp('kick', 0.26, 1) * 0.45
    if kind == 'snare':
        d = spring(smp('snare', 0.18, 1), 0.3, 0.12)
        return d + 0.5 * np.pad(band(noise('sn', 0.14), 1400, 6000) * np.exp(-seconds(0.14) / 0.05), (0, len(d) - len(seconds(0.14))))
    if kind == 'hat':
        return smp('hat', 0.05, 3)
    if kind == 'open':
        return smp('hat', 0.05, 1) + hiss('open', 0.05, 5000, 11000)
    if kind == 'tamb':
        return smp('tamb', 0.12, 2)
    return smp('tom', 0.24, float(kind[3:]), air=0.5)


def arp(mix, ch, t0, six, bar, level, octave=12, cutoff=2400):
    order = (0, 1, 2, 3, 2, 1, 4, 3) if bar % 2 == 0 else (0, 2, 1, 3, 4, 3, 2, 1)
    notes = (*ch, ch[0] + 12, ch[1] + 12)
    for s in range(16):
        put(mix, synth(notes[order[s % 8]] + octave, six * 1.5, cutoff), t0 + s * six, level * (1.15 if s % 4 == 0 else 0.85))


def bassline(mix, root, t0, six, level, pattern):
    for s, semis, length in pattern:
        midi, d = root + semis, length * six * 0.92
        put(mix, synth(midi, d, 900, 0.2) * 1.2 + guitar(midi + 12, d, True) * 0.45, t0 + s * six, level)


DRIVE = ((0, 0, 1), (2, 0, 1), (4, 12, 1), (6, 0, 1), (8, 0, 1), (10, 0, 1), (12, 12, 1), (14, 7, 1))
WALK = ((0, 0, 2), (3, 0, 1), (4, 12, 2), (7, 0, 1), (8, 7, 2), (11, 7, 1), (12, 10, 2), (15, 11, 1))
# surf theme: (step over two bars, pentatonic degree, length, tremolo picked)
RIFF_D = ((0, 0, 2, 0), (2, 0, 1, 0), (3, 1, 1, 0), (4, 2, 2, 0), (6, 3, 2, 0), (8, 4, 1, 0), (9, 3, 1, 0), (10, 2, 2, 0), (12, 3, 4, 1), (16, 5, 2, 0), (18, 5, 1, 0), (19, 4, 1, 0), (20, 3, 2, 0), (22, 2, 2, 0), (24, 1, 6, 1))
RIFF_G = ((0, 5, 3, 1), (3, 4, 1, 0), (4, 3, 2, 0), (6, 4, 2, 0), (8, 5, 4, 1), (12, 6, 2, 0), (14, 5, 2, 0), (16, 3, 3, 1), (19, 2, 1, 0), (20, 1, 2, 0), (22, 2, 2, 0), (24, 3, 8, 1))
LINE = ((0, 7, 6, 0), (6, 6, 2, 0), (8, 5, 8, 0), (16, 4, 4, 0), (20, 5, 4, 0), (24, 3, 8, 0))


def lead(mix, tonic, t0, six, riff, level, voice='guitar'):
    for s, d, length, trem in riff:
        if voice == 'guitar':
            put(mix, spring(guitar(tonic + PENTA[d], length * six * 1.05, False, six / 2 if trem else 0.0), 0.5, 0.25), t0 + s * six, level)
        else:
            put(mix, theremin(tonic + PENTA[d], length * six * 1.02), t0 + s * six, level)


def groan(duration, which):
    """Somebody out there on the car park, a long way off."""
    takes = zombie_takes()
    x = takes[which % 3]
    idx = np.arange(round(len(x) / 0.72)) * 0.72
    x = band(np.interp(idx, np.arange(len(x)), x), 250, 1600)
    return fit_len(spring(x, 2.2, 0.8), duration)


def fit_len(x, duration):
    n = len(seconds(duration))
    return np.pad(x, (0, max(0, n - len(x))))[:n]


@lru_cache(maxsize=None)
def zombie_takes():
    rate, x = load_voice(SOURCE / 'voices/zombies.wav')
    return tuple(resample_poly(x[round(rate * a):round(rate * b)], RATE, rate) for a, b in ((0.3, 0.8), (2.25, 2.88), (4.36, 4.86)))


def finish(mix, drive=0.9):
    mix = mix + 0.9 * band(mix, 900, 4200) + 0.4 * high(mix, 3500)
    return np.tanh(mix / np.percentile(np.abs(mix), 99.7) * drive)


def circular(bars, six, build):
    """Render with a tail and fold it back onto the start, so the loop has no seam."""
    length = bars * 16 * six
    n = round(length * RATE)
    mix = np.zeros(n + 2 * RATE)
    build(mix)
    head = mix[:n].copy()
    head[:2 * RATE] += mix[n:n + 2 * RATE]
    return head


SONGS = {'bgm_base': 118, 'bgm_night': 126, 'bgm_assault': 134, 'bgm_dawn': 126}


def music(name):
    bpm = SONGS[name]
    six = 60 / bpm / 4
    if name == 'bgm_night':
        stems = night_stems()
        full = sum(x if bars == 8 else np.tile(x, 2) for bars, x in stems.values())
        return finish(np.tile(full, 2)), bpm
    if name == 'bgm_base':
        chords = (0, 0, 5, 5, 3, 3, 4, 4)
        def build(mix):
            for bar in range(32):
                t0, deg, part = bar * 16 * six, chords[bar % 8], bar // 8
                ch = chord(50, deg)
                thin = part == 2
                arp(mix, ch, t0, six, bar, 0.13 if part else 0.17, 12, 1900 + 500 * part)
                bassline(mix, 26 + MINOR[deg], t0, six, 0.3 if not thin else 0.18, WALK if part in (1, 3) else DRIVE)
                for s in range(16):
                    at = t0 + s * six
                    if s in (0, 8) or (s == 10 and not thin) or (part == 3 and s == 6):
                        put(mix, drum('kick'), at, 0.42)
                    if s in (4, 12) and not (thin and bar % 2 == 0):
                        put(mix, drum('snare'), at, 0.3)
                    if s % 2 == 0:
                        put(mix, drum('open' if s % 8 == 6 else 'hat'), at, 0.2 if s % 4 == 2 else 0.12)
                    if part in (1, 3) and s % 4 == 2:
                        put(mix, drum('tamb'), at, 0.24)
                if part in (1, 3):
                    for s in (2, 6, 10, 14):
                        put(mix, organ(tuple(p + 12 for p in ch), six * 1.4, True), t0 + s * six, 0.6)
                if thin:
                    put(mix, organ(tuple(p + 12 for p in ch), 15 * six), t0, 0.28)
                if bar % 4 in (0, 2) and part in (1, 3) or (part == 0 and bar % 8 == 4):
                    lead(mix, 62 if part < 3 else 74, t0, six, RIFF_D, 0.3)
                if thin and bar % 4 == 0:
                    lead(mix, 62, t0, six, LINE, 0.22, 'theremin')
                if bar % 8 == 3:
                    put(mix, groan(2.2, part), t0 + 8 * six, 0.1)
                if bar % 8 == 7:
                    for i in range(6):
                        put(mix, drum(f'tom{6 - i * 2}'), t0 + (10 + i) * six, 0.26)
        return finish(circular(32, six, build)), bpm
    if name == 'bgm_assault':
        chords = (0, 0, 5, 6, 0, 0, 3, 4)
        def build(mix):
            for bar in range(40):
                t0, deg, part = bar * 16 * six, chords[bar % 8], bar // 8
                ch = chord(55, deg)
                bassline(mix, 31 + MINOR[deg], t0, six, 0.34, tuple((s, 12 if s % 4 == 3 else 0, 1) for s in range(16) if s % 4))
                arp(mix, ch, t0, six, bar, 0.1, 12 if part % 2 else 0, 2600)
                for s in range(16):
                    at = t0 + s * six
                    # the rotor: a chop on every eighth, the heavy one on the beat
                    if s % 2 == 0:
                        put(mix, band(noise('rotor', 0.07), 420, 2400) * np.exp(-seconds(0.07) / 0.02), at, 0.3 if s % 4 == 0 else 0.17)
                    if s % 4 == 0:
                        put(mix, drum('kick'), at, 0.42)
                    if s in (4, 12):
                        put(mix, drum('snare'), at, 0.34)
                    put(mix, drum('hat'), at, 0.16 if s % 4 == 2 else 0.08)
                    if part in (1, 3, 4) and s in (3, 6, 11, 14):
                        put(mix, drum('tom2' if s % 2 else 'tom-3'), at, 0.2)
                for s, d in ((0, 2), (3, 1), (6, 2)) if bar % 2 == 0 else ((0, 1), (4, 3), (10, 2)):
                    put(mix, brass(ch, d * six), t0 + s * six, 0.5)
                if bar % 2 == 0 and part in (1, 3, 4):
                    lead(mix, 67, t0, six, RIFF_G, 0.3)
                if part in (2, 4) and bar % 2 == (part == 4):
                    lead(mix, 67, t0, six, LINE, 0.24, 'theremin')
                if bar % 8 == 7:
                    for i in range(8):
                        put(mix, drum(f'tom{8 - i * 2}'), t0 + (8 + i) * six, 0.26)
        return finish(circular(40, six, build)), bpm
    chords = (0, 3, 4, 0, 5, 3, 4, 0)
    def build(mix):  # bgm_dawn: breakfast on the roof
        for bar in range(8):
            t0, deg = bar * 16 * six, chords[bar]
            ch = chord(55, deg, False)
            bassline(mix, ch[0] - 24, t0, six, 0.28, ((0, 0, 3), (6, 7, 2), (8, 12, 3), (14, 7, 2)))
            for s in range(16):
                at = t0 + s * six
                if s in (0, 8, 10):
                    put(mix, drum('kick'), at, 0.36)
                if s in (4, 12):
                    put(mix, drum('snare'), at, 0.24)
                if s % 2 == 0:
                    put(mix, drum('tamb'), at, 0.24 if s % 4 == 2 else 0.12)
            for s in (2, 6, 10, 14):
                put(mix, organ(tuple(p + 12 for p in ch), six * 1.6, True), t0 + s * six, 0.6)
            for s, p in zip((0, 3, 6, 8, 11, 14), (ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[0] + 24, ch[2] + 12, ch[1] + 12)):
                put(mix, spring(guitar(p, six * 3), 0.4, 0.2), t0 + s * six, 0.28)
            if bar % 2 == 0:
                put(mix, brass(ch, 6 * six), t0, 0.3)
    return finish(circular(8, six, build)), bpm


@lru_cache(maxsize=None)
def night_stems():
    """Ten layers, opened in this order: one on the first free spin, all ten on the last."""
    six = 60 / 126 / 4
    chords = (0, 0, 5, 5, 3, 3, 4, 4)
    def each(bars, fn):
        def build(mix):
            for bar in range(bars):
                fn(mix, bar * 16 * six, chords[bar], bar)
        return bars, circular(bars, six, build)
    def steps(mix, t0, kind, at, level):
        for s in at:
            put(mix, drum(kind), t0 + s * six, level)
    # the pitched layers are eight bars, the drums four and come round twice
    def over8(fn):
        return each(8, fn)
    def toms(mix, t0, deg, bar):
        for s, k in ((0, -3), (3, 0), (6, 2), (10, 0), (11, 0), (14, 4)):
            put(mix, drum(f'tom{k}'), t0 + s * six, 0.55)
    return {
        'arp': over8(lambda m, t0, d, b: arp(m, chord(55, d), t0, six, b, 0.17, 0, 1700)),
        'heart': each(4, lambda m, t0, d, b: (steps(m, t0, 'kick', (0, 8), 0.44), steps(m, t0, 'tom-6', (2, 10), 0.16))),
        'bass': over8(lambda m, t0, d, b: bassline(m, 31 + MINOR[d], t0, six, 0.25, DRIVE)),
        'hats': each(4, lambda m, t0, d, b: (steps(m, t0, 'hat', range(0, 16, 2), 0.24), steps(m, t0, 'open', (6, 14), 0.22), steps(m, t0, 'tamb', (4, 12), 0.32))),
        'organ': over8(lambda m, t0, d, b: [put(m, organ(tuple(p + 12 for p in chord(55, d)), six * 1.5, True), t0 + s * six, 0.85) for s in (2, 6, 10, 14)]),
        'snare': each(4, lambda m, t0, d, b: (steps(m, t0, 'snare', (4, 12), 0.6), steps(m, t0, 'kick', (10,), 0.4), steps(m, t0, 'snare', (15,) if b == 3 else (), 0.35))),
        'lead': over8(lambda m, t0, d, b: lead(m, 67, t0, six, RIFF_G, 0.34) if b % 4 == 0 else lead(m, 67, t0, six, RIFF_D, 0.3) if b % 4 == 2 else None),
        'toms': each(4, toms),
        'theremin': over8(lambda m, t0, d, b: lead(m, 67, t0, six, LINE, 0.26, 'theremin') if b % 2 == 0 else None),
        'brass': over8(lambda m, t0, d, b: [put(m, brass(chord(55, d), n * six), t0 + s * six, 0.62) for s, n in ((0, 2), (3, 1), (6, 2), (12, 3))]),
    }


PAD = 0.15


def write_stems():
    """One file, the layers one after another, each with PAD seconds of its own loop before and after it: a decoder
    may start a few ms early or late and the loop still meets itself."""
    stems = night_stems()
    full = sum(x if bars == 8 else np.tile(x, 2) for bars, x in stems.values())
    gain = 0.8 / np.percentile(np.abs(full + 0.9 * band(full, 900, 4200) + 0.4 * high(full, 3500)), 99.95)
    pad = round(PAD * RATE)
    out, rows, at = [], [], 0
    for name, (bars, x) in stems.items():
        x = np.clip((x + 0.9 * band(x, 900, 4200) + 0.4 * high(x, 3500)) * gain, -0.95, 0.95)
        out += [x[-pad:], x, x[:pad]]
        rows.append({'name': name, 'start': round((at + pad) / RATE, 5), 'seconds': round(len(x) / RATE, 5)})
        at += len(x) + 2 * pad
    audio = np.concatenate(out)
    encode(OUT / 'night_stems.m4a', audio, float(np.max(np.abs(audio))), '96k')
    (OUT / 'night_stems.json').write_text(json.dumps({'bpm': 126, 'bars': 8, 'stems': rows}) + '\n', encoding='utf-8')
    return audio


# ── output ───────────────────────────────────────────────────────────────────

def encode(path, audio, peak, bitrate='80k'):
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
                        '-c:a', 'aac', '-b:a', bitrate, '-movflags', '+faststart', '-map_metadata', '-1', str(path)],
                       input=pcm, check=True)


def loudness(audio):
    """The loudest 100 ms, A-weighted, in dB full scale."""
    n = len(audio)
    f2 = np.fft.rfftfreq(n, 1 / RATE) ** 2
    weight = 1.2589 * 12194 ** 2 * f2 ** 2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2) + 1e-9)
    y = np.fft.irfft(np.fft.rfft(audio) * weight, n)
    w = min(n, round(0.1 * RATE))
    return 10 * np.log10(np.convolve(y ** 2, np.ones(w) / w, 'same').max() + 1e-12)


# where each cue sits, so the callers' volumes only shade: the shots on top, then the wins, the stops, the small things
TARGET = {'line_hit': -17, 'plate_pop': -16, 'land_note': -18, 'count_tick': -22, 'reel_bed': -21, 'reel_go': -17, 'scare': -20, 'glass_slap': -12, 'burn': -17, 'glass_slide': -20, 'mock': -16, 'tease_rise': -16, 'stab': -13,
          'btn': -23, 'menu_open': -22, 'menu_close': -22, 'crew_cloth': -24, 'crew_snap': -20, 'spin': -18, 'line_fly': -17, 'line_win': -14,
          'reel_heavy': -15, 'coin_loop': -22, 'tease_loop': -20, 'heli': -15, 'tank': -16, 'doors': -16, 'night_on': -16, 'stamp': -18,
          'zombie_pop': -14, 'wild_pin': -15, 'wild_tape': -17, 'wild_flip': -15, 'wild_up': -15, 'tank_fire': -11.5, 'board_number': -14, 'dawn': -12, 'haul': -13,
          'boing': -16, 'dive': -19, 'plant': -14, 'inflate': -17, 'deflate': -16, 'splat': -14, 'whirl': -18, 'stunt_up': -19, 'hat_pop': -18, 'hat_land': -19}


def target(name):
    if name.startswith('reel_') and name not in ('reel_heavy', 'reel_bed', 'reel_go'):
        return -14.5 if name == 'reel_5' else -16
    if name.startswith(('act_', 'drop_')):
        return -16
    return TARGET.get(name, -11.5 if name.startswith('shot_') else -19 if name.startswith('aim_') else -14 if name.startswith('win_') else -14.5)


def level(audio, want, ceiling=0.85):
    """Bring a cue to its loudness; what sticks out is rounded off, never more than 10 dB of it."""
    audio = audio / max(1e-6, np.max(np.abs(audio))) * ceiling
    for _ in range(4):
        gain = 10 ** (min(5, want - loudness(audio)) / 20)
        audio = audio * gain
        if np.max(np.abs(audio)) > ceiling:
            audio = np.tanh(audio / ceiling) * ceiling
    return audio


def measure(audio):
    spec = np.abs(np.fft.rfft(audio)) ** 2
    freqs = np.fft.rfftfreq(len(audio), 1 / RATE)
    total = max(1e-12, spec.sum())
    return {
        'above1k': round(float(spec[freqs > 1000].sum() / total), 3),
        'band1to4k': round(float(spec[(freqs > 1000) & (freqs < 4000)].sum() / total), 3),
        'below400': round(float(spec[freqs < 400].sum() / total), 3),
    }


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



# short, but packed: the audio budget is nearly full
ANTICS = ('boing', 'dive', 'plant', 'inflate', 'deflate', 'splat', 'whirl', 'stunt_up', 'hat_pop', 'hat_land')
CUES = (['btn', 'menu_open', 'menu_close', 'buy_confirm', 'arm_alarm', 'arm_rescue', 'spin', 'reel_heavy', 'tease_loop', 'trigger', 'trigger_big',
         'feature_bell', 'doors', 'flare', 'zombie_pop', 'wild_flip', 'wild_pin', 'wild_tape', 'wild_up', 'stamp', 'heli', 'drop_land', 'tank', 'tank_fire',
         'night_on', 'dawn', 'dawn_double', 'line_fly', 'line_win', 'board_number', 'preview', 'preview_big', 'coin_loop', 'win_big', 'win_super', 'win_mega',
         'win_max', 'haul', 'crew_cloth', 'crew_snap',
         'act_bite', 'act_blast', 'act_cans', 'act_cereal', 'act_cock', 'act_fizz', 'act_grab', 'act_heart', 'act_lid', 'act_pompom', 'act_pump', 'act_ring', 'act_salute', 'act_spin', 'act_stretch', 'act_strip', 'act_zap', 'count_tick', 'drop_body', 'drop_boot', 'drop_box', 'drop_glass', 'drop_metal', 'land_note', 'line_hit', 'mock', 'plate_pop', 'reel_bed', 'stab', 'tease_rise',
         'glass_slap', 'glass_slide', 'reel_go', 'scare', 'burn',
         *ANTICS]
        + [f'reel_{i}' for i in range(1, 6)] + [f'flare_{i}' for i in range(1, 6)]
        + [f'aim_{h}' for h in CREW] + [f'shot_{h}{n}' for h in CREW for n in ('', '_2')])
LOOPS = {'coin_loop', 'tease_loop', 'reel_bed'}


def job(name):
    if name == 'night_stems':
        audio, rel = write_stems(), 'night_stems.m4a'
    elif name in SONGS:
        audio, bpm = music(name)
        encode(OUT / f'{name}.m4a', audio, 0.72)
        (OUT / f'{name}.json').write_text(json.dumps({'bpm': bpm, 'start': 0, 'end': len(audio) / RATE}) + '\n', encoding='utf-8')
        rel = f'{name}.m4a'
    else:
        audio = cue(name)
        loud = np.max(np.abs(audio))
        for part, much in ARCADE.get(name, list)():
            put(audio, part, 0, much * loud / max(1e-6, np.max(np.abs(part))))
        audio = audio + 0.35 * high(audio, 1500)
        # loops stay wav: AAC pads the ends and the seam would click
        rel = f"sfx/{name}.{'m4a' if (len(audio) > 0.9 * RATE or name in ANTICS) and name not in LOOPS else 'wav'}"
        audio = level(audio, target(name), 0.6 if rel.endswith('m4a') else 0.85)  # AAC overshoots
        encode(OUT / rel, audio, float(np.max(np.abs(audio))), '96k')
    return {'file': rel, 'seconds': round(len(audio) / RATE, 3), **measure(audio)}, sorted(used)


LINES = ('pick', 'act', 'sigh', 'feature', 'dawn', 'win')


def load_voice(path):
    from scipy.io.wavfile import read
    rate, x = read(path)
    x = x.astype(float)
    x = x.mean(axis=1) if x.ndim > 1 else x
    return rate, x / np.max(np.abs(x))


def spoken_rows():
    """Each take is six lines, one every four seconds. The pauses inside a line are closed up to 0.2 s."""
    for hero in CREW:
        rate, x = load_voice(SOURCE / f'dialogue/{hero}.wav')
        hop = rate // 100
        for k, line in enumerate(LINES):
            y = x[4 * k * rate:4 * (k + 1) * rate]
            loud = np.sqrt(np.add.reduceat(y ** 2, np.arange(0, len(y), hop)) / hop) > 0.012
            spans, start = [], None
            for i, on in enumerate([*loud, False]):
                if on and start is None:
                    start = i
                if not on and start is not None:
                    if spans and i and start - spans[-1][1] < 20:
                        spans[-1][1] = i
                    else:
                        spans.append([start, i])
                    start = None
            spans = [s for s in spans if s[1] - s[0] >= 8]
            parts = []
            for a, b in spans:
                part = y[max(0, a - 6) * hop:min(len(loud), b + 12) * hop].copy()
                edge = min(len(part) // 4, rate // 100)
                part[:edge] *= np.linspace(0, 1, edge)
                part[-edge * 3:] *= np.linspace(1, 0, edge * 3)
                parts.append(part)
            v = resample_poly(np.concatenate(parts), RATE, rate)
            v = high(v, 110)
            v = np.tanh(1.7 * v / np.max(np.abs(v)))
            rel = f'dialogue/voice_{line}_{hero}.m4a'
            encode(OUT / rel, v, 0.64, '72k')  # leave headroom for AAC overshoot
            yield {'file': rel, 'seconds': round(len(v) / RATE, 3), **measure(v)}


def only(name):
    """One cue, when the others are as they were."""
    row, _ = job(name)
    known = json.loads((SOURCE / 'validation.json').read_text(encoding='utf-8'))['rows']
    validate([r for r in known if r['file'] != row['file']] + [row])


def main(spoken_only=False):
    if spoken_only:
        for row in spoken_rows():
            print(row['file'], row['seconds'])
        return
    with ProcessPoolExecutor(4) as pool:
        done = list(pool.map(job, ['night_stems', *SONGS, *CUES]))
    rows = [row for row, _ in done]
    # only what an earlier run of this script wrote, and this one no longer does, goes; nobody else's file is touched
    before = SOURCE / 'validation.json'
    mine = {r['file'] for r in json.loads(before.read_text(encoding='utf-8'))['rows']} if before.exists() else set()
    for rel in sorted(mine - {r['file'] for r in rows}):
        if not rel.startswith('dialogue/') and (OUT / rel).exists():
            print('dropped', rel)
            (OUT / rel).unlink()
    kinds = {k for _, ks in done for k in ks}
    (SOURCE / 'LICENSES.json').write_text(json.dumps({'note': 'Every output file is a new mix: recordings are resampled, filtered and layered with synthesised parts. Voices: VOICE_SOURCES.json and dialogue/ (OpenAI Sound, original takes).', 'sources': licences(kinds)}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    validate(rows)


def validate(rows):
    files = [f for f in OUT.rglob('*') if f.suffix in ('.wav', '.m4a')]
    mine = {hashlib.sha256(f.read_bytes()).hexdigest(): f.name for f in files}
    assert len(mine) == len(files), 'two cues came out identical'
    sisters = [f for game in APP.parent.iterdir() if game != APP and game.name.startswith(('HeroSquad', 'KOArcade', 'PixelHeist', 'LootKnight', 'MineRail')) for f in (game / 'static/assets/audio').rglob('*') if f.suffix in ('.wav', '.m4a')]
    clash = [f.name for f in sisters if hashlib.sha256(f.read_bytes()).hexdigest() in mine]
    assert sisters and not clash, clash
    size = sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file())
    weak = [(r['file'], r['band1to4k']) for r in rows if r['band1to4k'] < 0.12]
    (SOURCE / 'validation.json').write_text(json.dumps({'bytes': size, 'files': len(files), 'weak1to4k': weak, 'rows': rows}, indent=2) + '\n', encoding='utf-8')
    print(f'{len(files)} files, {size / 1e6:.2f} MB, compared with {len(sisters)} sister files: 0 identical; weak 1-4 kHz: {weak}')
    assert size <= 8_000_000, size


if __name__ == '__main__':
    import sys
    if '--only' in sys.argv:
        only(sys.argv[sys.argv.index('--only') + 1])
    else:
        main('--spoken-only' in sys.argv)
