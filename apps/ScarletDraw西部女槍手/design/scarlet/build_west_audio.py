"""Scarlet Draw's own western pack: three music loops, every cue and the prairie bed -> static/assets/audio/west/

    python -X utf8 design/scarlet/build_west_audio.py [--only shot_scarlett_1,bgm_main]

2027-01-02. Nothing here comes from Midnight Bloom's pack. Recordings are CC0 (VCSL, VSCO-2-CE, OGA, Kenney) or rendered
from Lumina recipes; the guitars are plucked-string models and the whistle a sung line, both written below, because the
library has no guitar. E minor throughout: base 100 BPM, Scarlett's free spins 126, Delilah's 108, 128 beats each, so
game/musicClock.ts can put wins on the beat. Sounds that have a pitch use E G A B D.
Lines are made by build_west_voices.py; verify_west_audio.py checks the result. About a minute on eight processes.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from scipy import signal

APP = Path(__file__).resolve().parents[2]
STAKE, LIB = APP.parents[2], APP.parents[1] / 'library/sounds'
LUMINA = LIB / 'lumina-sfx'
SOURCE, OUTPUT = APP / 'design/source/west_audio', APP / 'static/assets/audio/west'
WORK = Path('D:/AI-work/temp/sd-audio')
NODE = STAKE / 'tools/node-v22.23.1-win-x64/node.exe'
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SR, SEED = 44100, 270102

# id: file, midi it sounds at
SAMPLES = {
    'bass': ('cc0-raw/VSCO-2-CE/BKCtbss_Pizz_A1_v1_rr1.wav', 45),
    'violin': ('cc0-raw/VSCO-2-CE/LLVln_ArcoVib_C4_p.wav', 60),
    'pizz': ('cc0-raw/VSCO-2-CE/LLVln_Pizz_C4_p_RR1.wav', 60),
    'horn': ('cc0-raw/VSCO-2-CE/MOHorn_sus_C3_v1_1.wav', 60),
    'trumpet': ('cc0-raw/VSCO-2-CE/Sum_SHTrumpet_stac_C3_v1_rr1.wav', 60),
    'psaltery': ('cc0-raw/VCSL/BowedPsaltery_C4_Main_LongBow_rr1.wav', 72),
    'timp': ('cc0-raw/VCSL/Timpani1_Hit_v3_rr3_Sum.wav', 45),
    'bigdrum': ('cc0-raw/VCSL/BDrumNew_hit_v5_rr1_Sum.wav', None),
    'handdrum': ('cc0-raw/VCSL/HDrumS_Hit_v3_rr1_Sum.wav', None),
    'snare': ('cc0-raw/VCSL/snare_f1.wav', None),
    'clap': ('cc0-raw/VCSL/Clap_rr1.wav', None),
    'clap2': ('cc0-raw/VCSL/Clap_rr2.wav', None),
    'tamb': ('cc0-raw/VCSL/Tamb1_Hit_v2_rr1_Mid.wav', None),
    'shaker': ('cc0-raw/VCSL/LShaker_Hit_rr1_Mid.wav', None),
    'cymbal': ('cc0-raw/VCSL/Fing_Cymb.wav', None),
    'plank': ('kenney/impact-sounds/Audio/impactPlank_medium_001.ogg', None),
    'wood': ('kenney/impact-sounds/Audio/impactWood_light_002.ogg', None),
    'woodhit': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_wood_hit_02.ogg', None),
    'metalhit': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_metal_hit_03.ogg', None),
    'metalfall': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_metal_falling_02.ogg', None),
    'glasshit': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_glass_hit_02.ogg', None),
    'chip': ('kenney/casino-audio/Audio/chip-lay-1.ogg', None),
    'boomlow': ('kenney/sci-fi-sounds/Audio/lowFrequency_explosion_001.ogg', None),
    'crunch': ('kenney/sci-fi-sounds/Audio/explosionCrunch_002.ogg', None),
}
RECIPES = {
    'revolver': 'heavy-frame-revolver-close-dry-report', 'revolver2': 'heavy-revolver-shot', 'revolver3': 'light-revolver-shot',
    'powder': 'antique-powder-report', 'rifle': 'antique-long-rifle-close-dry-report', 'rifle2': 'long-rifle-shot',
    'canyon': 'antique-long-rifle-return-from-a-quarry-wall',
    'ricochet': 'arcade-ricochet-on-hanging-steel-panel', 'ricochet2': 'metal-ricochet',
    'splinter': 'arcade-round-snaps-through-old-plywood', 'zip': 'arcade-round-zip-into-soft-riverbank',
    'gunopen': 'arcade-revolver-prop-cylinder-swings-open', 'gunshut': 'arcade-revolver-prop-cylinder-latches-shut',
    'lever': 'action-lever-cycle', 'holster': 'equipment-wheel-holster', 'saddle': 'saddle-leather-settles-under-weight',
    'leather': 'leather-strap-flex', 'tear': 'paper-parcel-torn-open-at-seam', 'page': 'a-page-corner-unfolded',
    'whip': 'tracing-paper-whip-cut', 'sand': 'sand-gust-across-tile', 'dust': 'dust-whirl-across-dry-soil',
    'grit': 'handful-of-sand-on-stone', 'gust': 'gust-under-a-balcony', 'purse': 'coins-swept-into-a-purse',
    'coincount': 'coin-counter-count-batch', 'coins': 'coin-pile-drop', 'pouch': 'leather-pouch-closes-over-coins',
    'snort': 'horse-snorting-in-a-stall', 'nicker': 'horse-contact-nicker', 'whinny': 'horse-whinny',
    'gate': 'paddock-gate-swing', 'timber': 'barn-timber-creak', 'hinge': 'cupboard-door-creak', 'cork': 'bottle-cork-pull',
    'step': 'dune-sand-running-push-off', 'boots': 'wood-planks-heel-to-toe-weight-shift', 'keys': 'key-ring-jingle',
    'anvil': 'blacksmith-anvil-strike', 'raven': 'raven-caw', 'owl': 'owl-double-hoot', 'herd': 'horse-herd-breaks-into-view',
    'wind': 'howling-wind-loop', 'insects': 'summer-insects-at-a-creek-bank-loop', 'fire': 'campfire-crackle-loop',
    'chain': 'harness-strap-pulled-through-ring', 'blast': 'deep-industrial-blast', 'wave': 'close-concussion-wave',
}
MODELS = {
    'nylon': 'plucked-string model, gut strings on a small body', 'steel': 'plucked-string model, steel strings',
    'twang': 'plucked-string model, low electric guitar with tremolo and spring', 'whistle': 'whistled line, sine with breath and vibrato',
    'bell': 'cast bell, its own partials each dying at its own rate', 'tick': 'pocket watch, filtered clicks', 'whiz': 'passing bullet, falling band of noise',
}
MUSIC = {'bgm_main': 100, 'bgm_fs_scarlett': 126, 'bgm_fs_delilah': 108, 'bgm_main_drive': 100, 'bgm_fs_scarlett_drive': 126, 'bgm_fs_delilah_drive': 108}
STEMS = {'bgm_main_drive', 'bgm_fs_scarlett_drive', 'bgm_fs_delilah_drive'}     # four bars of drums laid over the music: while the reels turn, and as the cylinder's multiplier climbs (Sound.svelte)
BEATS = {n: 16 if n in STEMS else 128 for n in MUSIC}
# cues played WITH the music: one file a tempo, the name alone for the base game. LEAD: beats of pick-up before the hit.
TEMPI = {'': 100, '_126': 126, '_108': 108}
LEAD = {'win_big': .75, 'win_super': .75, 'win_mega': .75, 'win_epic': .75, 'win_max': .75, 'win_riser': 2, 'win_build': 3, 'tease_run': 4, 'standoff': 2}
LOOPS = {'reel_tension', 'amb_bed', *(f'win_rollup_loop{t}' for t in TEMPI)}
SHOTS = {f'shot_{who}_{i}' for who in ('scarlett', 'delilah') for i in (1, 2, 3)}
# a feature makes its entrance: these are driven harder and keep their lowest octave
HEAVY = SHOTS | {'wild_land', 'heroine_land', 'reel_hold', 'tally_multiply', 'tally_total', 'second_shot', 'bigwin_hit', 'fg_trigger', 'fg_intro_126', 'fg_intro_108', 'storm',
                 *(f'scatter_{i}' for i in range(1, 6)), *(f'poster_nail_{i}' for i in (1, 2, 3)), *(f'cylinder_up_{i}' for i in (2, 3, 5, 10)), 'bullet_load', 'poster_land', 'reel_respin', 'standoff'}
IMPORTANT = SHOTS | {'tally_total', 'wild_land', 'poster_land', 'btn', 'ui_buy', 'win_small', 'win_medium', 'bigwin_hit', 'fg_trigger', 'reel_hold', 'heroine_land', 'second_shot',
                     'bullet_load', 'tally_multiply', *(f'reel_stop_{i}' for i in range(1, 6)), *(f'scatter_{i}' for i in range(1, 6)),
                     *(f'poster_nail_{i}' for i in (1, 2, 3)), *(f'cylinder_up_{i}' for i in (2, 3, 5, 10))}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def band(x, hz, kind, order=2):
    return signal.sosfilt(signal.butter(order, hz, btype=kind, fs=SR, output='sos'), x, axis=0)


def edges(x, start=.003, end=.03):
    n = len(x)
    a, b = min(round(SR * start), n // 3), min(round(SR * end), n // 2)
    shape = (slice(None),) + (None,) * (x.ndim - 1)
    if a:
        x[:a] *= (np.sin(np.linspace(0, np.pi / 2, a)) ** 2)[shape]
    if b:
        x[-b:] *= (np.sin(np.linspace(np.pi / 2, 0, b)) ** 2)[shape]
    return x


# ---------------------------------------------------------------- what the library does not have
def string(note, seconds, *, damp, bright, pick, seed=0):
    """one plucked string: noise let into a loop one period long, losing its top first"""
    f0 = 440 * 2 ** ((note - 69) / 12)
    n, rng = round(seconds * SR), np.random.default_rng(SEED + round(note * 7) + seed)
    period = SR / f0 - .5 * damp * 2 - .0
    whole = int(period)
    frac = period - whole
    burst = rng.uniform(-1, 1, whole + 1)
    burst = signal.lfilter([1 - bright, 0], [1, -bright], burst)          # a softer pick
    notch = max(1, round(pick * whole))
    burst = burst - .92 * np.roll(burst, notch)                           # where on the string it is plucked
    x = np.zeros(n)
    x[:len(burst)] = burst[:n]
    keep = 10 ** (-3 / (f0 * (1.9 + 2.6 * np.exp(-(note - 40) / 22))))    # the -60 dB time, longer for low strings
    loss = np.array([damp, 1 - 2 * damp, damp]) * keep
    tap = np.convolve(loss, [1 - frac, frac])
    a = np.zeros(whole + len(tap))
    a[0] = 1
    a[whole - 1:whole - 1 + len(tap)] -= tap
    y = signal.lfilter([1], a, x)
    return y / max(1e-9, np.abs(y).max())


def body(x, peaks):
    y = x * .55
    for hz, q, gain in peaks:
        b, a = signal.iirpeak(hz, q, fs=SR)
        y = y + gain * signal.lfilter(b, a, x)
    return y


def model(key, note, seconds):
    n = round(seconds * SR)
    if key == 'nylon':
        x = string(note, seconds, damp=.17, bright=.55, pick=.24)
        x = band(body(x, ((104, 9, 1.0), (205, 7, .9), (410, 5, .5), (2300, 2, .5))), 6200, 'lowpass')
        y = string(note + .05, seconds, damp=.17, bright=.62, pick=.31, seed=3)
        return np.column_stack([x + .35 * y, x * .9 + .5 * y])
    if key == 'steel':
        x = string(note, seconds, damp=.055, bright=.18, pick=.14)
        y = string(note + .06, seconds, damp=.06, bright=.25, pick=.19, seed=5)
        x, y = (band(body(v, ((118, 8, .8), (240, 6, .7), (3100, 1.5, .8))), 95, 'highpass') for v in (x, y))
        return np.column_stack([x + .4 * y, .45 * x + y])
    if key == 'twang':
        x = string(note, seconds, damp=.07, bright=.22, pick=.09)
        x = x + .8 * np.tanh(2.2 * body(x, ((700, 1.5, .9), (2600, 1.6, .9))))
        t = np.arange(n) / SR
        x = x * (1 - .34 * (.5 + .5 * np.sin(2 * np.pi * 5.6 * t + 1.1)) * np.clip(t / .18, 0, 1))
        rng = np.random.default_rng(SEED + 99)                             # a short spring tank
        tail = round(.9 * SR)
        spring = rng.normal(size=(tail, 2)) * np.exp(-np.arange(tail) / SR * 6.5)[:, None]
        spring = band(spring, [700, 3600], 'bandpass') * .05
        wet = np.column_stack([signal.fftconvolve(x, spring[:, c])[:n] for c in (0, 1)])
        return np.column_stack([x, x]) + wet * .8
    if key == 'bell':                                                      # hum, prime, tierce, quint, nominal and what rings above them
        t, f0 = np.arange(n) / SR, 440 * 2 ** ((note - 69) / 12)
        long = 1.5 * 2 ** (-(note - 64) / 20)
        x, y = np.zeros(n), np.zeros(n)
        for i, (ratio, level, life) in enumerate(((.5, .35, 1.5), (1, .8, 1), (1.19, .55, .8), (1.5, .3, .6), (2, 1, .62), (2.51, .4, .4), (2.66, .35, .36),
                                                  (3.01, .5, .32), (4.17, .42, .22), (5.43, .34, .15), (6.79, .26, .1), (8.21, .2, .07))):
            hz = f0 * ratio
            if hz < 16000:
                beat = .6 + .25 * i                                        # a cast bell is never quite round: each partial beats
                env = level * np.exp(-t / (long * life)) * (1 - np.exp(-t * 2500))
                x += env * (np.sin(2 * np.pi * hz * t) + .3 * np.sin(2 * np.pi * (hz + beat) * t + 1))
                y += env * (np.sin(2 * np.pi * hz * t + .7) + .3 * np.sin(2 * np.pi * (hz - beat) * t + 2))
        return np.column_stack([x, y])
    if key == 'tick':
        t = np.arange(n) / SR
        rng = np.random.default_rng(SEED + round(note))
        x = rng.normal(size=n) * np.exp(-t * 900) + .6 * np.sin(2 * np.pi * (2900 + 130 * (note % 5)) * t) * np.exp(-t * 210) \
            + .35 * np.sin(2 * np.pi * 5230 * t) * np.exp(-t * 320)
        return np.column_stack([x, x])
    if key == 'whiz':
        t = np.linspace(0, 1, n)
        rng = np.random.default_rng(SEED + round(note))
        noise, out, state = rng.normal(size=n), np.zeros(n), np.zeros((1, 2))
        centre = 5200 * 2 ** (-1.9 / (1 + np.exp(-(t - .42) * 17)))        # it passes: the pitch drops
        for at in range(0, n, 256):
            sos = signal.butter(1, [centre[at] * .82, min(20000, centre[at] * 1.2)], 'bandpass', fs=SR, output='sos')
            out[at:at + 256], state = signal.sosfilt(sos, noise[at:at + 256], zi=state)
        tone = np.sin(2 * np.pi * np.cumsum(centre * .5) / SR) * .25
        near = np.exp(-((t - .42) / .19) ** 2)
        x = (out / np.abs(out).max() + tone) * near
        side = np.clip((t - .42) * 2.4, -.8, .8)
        return np.column_stack([x * (1 - side) / 2, x * (1 + side) / 2])
    raise KeyError(key)


def whistle(notes, total, wrap):
    """a melody whistled in one breath line: (start s, length s, midi, level)"""
    n = round(total * SR)
    out = np.zeros(n)
    rng = np.random.default_rng(SEED + 4)
    last = None
    for start, length, note, level in notes:
        m = round((length + .16) * SR)
        t = np.arange(m) / SR
        slide = (last - note) if last is not None and abs(last - note) <= 7 else -1.2
        pitch = note + slide * np.exp(-t / .028) + np.clip((t - .22) / .3, 0, 1) * .22 * np.sin(2 * np.pi * 5.3 * t)
        pitch = pitch + .05 * np.cumsum(rng.normal(size=m)) / np.sqrt(np.arange(1, m + 1))
        hz = 440 * 2 ** ((pitch - 69) / 12)
        phase = 2 * np.pi * np.cumsum(hz) / SR
        swell = np.clip(t / .05, 0, 1) ** .8 * (1 - .16 * np.clip(t / max(.2, length), 0, 1)) * np.clip((length + .15 - t) / .14, 0, 1)
        breath = band(rng.normal(size=m), [hz.mean() * .75, min(15000, hz.mean() * 1.5)], 'bandpass', 1)
        x = (np.sin(phase) + .035 * np.sin(2 * phase) + .09 * breath) * swell * level
        at = round(start * SR)
        idx = at + np.arange(m)
        if wrap:
            np.add.at(out, idx % n, x)
        else:
            keep = idx < n
            out[idx[keep]] += x[keep]
        last = note
    return np.column_stack([out, out])


# ---------------------------------------------------------------- sources and mixing
def catalog():
    rows = {}
    for pack in json.loads((LIB / 'cc0-raw/catalog.json').read_text('utf-8')):
        for row in pack['files']:
            rows[row['path']] = {'author': row['author'], 'license': pack['license'], 'source_url': row.get('download_url') or pack['source_url']}
    return rows


def render_recipe(item):
    key, slug = item
    meta = WORK / 'lumina' / f'sd-{key}.json'
    if not meta.exists() or not Path(json.loads(meta.read_text('utf-8'))['file']).exists():
        out = subprocess.check_output([str(NODE), '--experimental-strip-types', 'scripts/remix.mjs', slug, '--id', f'sd-{key}', '--space', 'dry',
                                       '--wetness', '.1', '--format', 'wav', '--dest', str(WORK / 'lumina')], cwd=LUMINA)
        meta.write_bytes(out)
    data = json.loads(meta.read_text('utf-8'))
    ref = f'lumina-sfx/recipes/{slug}.ts'
    return key, {'id': key, 'reference': ref, 'midi': None, 'render': data['file'], 'sha256': digest(LIB / ref), 'license': 'LuminaOGAL-1.0',
                 'author': f'Lumina SFX ({slug})', 'source_url': 'https://github.com/luminabench/lumina-sfx', 'recording_credits': data.get('credits', [])}


def sources():
    known, rows = catalog(), {}
    for key, (ref, midi) in SAMPLES.items():
        row = known.get(ref) or {'author': 'Kenney', 'license': 'CC0-1.0', 'source_url': 'https://kenney.nl/assets/' + ref.split('/')[1]}
        rows[key] = {'id': key, 'reference': ref, 'midi': midi, 'sha256': digest(LIB / ref), **row}
    (WORK / 'lumina').mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        rows.update(pool.map(render_recipe, RECIPES.items()))
    for key, what in MODELS.items():
        rows[key] = {'id': key, 'reference': 'design/scarlet/build_west_audio.py', 'midi': None, 'license': 'own work', 'author': what, 'source_url': '',
                     'sha256': ''}
    return rows


ROWS, CACHE, BALANCE = {}, {}, {}
# the parts against each other (measured part by part: a whistle near 1 kHz is heard far louder than its level says, light percussion far less)
BALANCES = {
    'bgm_main': {'nylon': 1.5, 'wood': 2.4, 'shaker': 2.2, 'tamb': 2.2, 'violin': 1.5, 'bell': 1.8, 'psaltery': 1.6, 'bass': .9},
    'bgm_fs_scarlett': {'steel': 1.4, 'bass': .75, 'handdrum': 1.5, 'snare': 2, 'wood': 2, 'clap': 2.4, 'clap2': 2.2, 'tamb': 2, 'trumpet': 1.6, 'cymbal': 1.6},
    'bgm_fs_delilah': {'nylon': 1.25, 'bass': .75, 'handdrum': 1.6, 'shaker': 2, 'bell': 1.5, 'chain': 3},
    'bgm_main_drive': {'wood': 2.3, 'handdrum': 1.5, 'shaker': 2.2, 'tamb': 2, 'snare': 1.8},
    'bgm_fs_scarlett_drive': {'handdrum': 1.5, 'snare': 2, 'wood': 2, 'clap': 2.4, 'clap2': 2.2, 'tamb': 2},
    'bgm_fs_delilah_drive': {'handdrum': 1.6, 'shaker': 2, 'clap': 2.4, 'clap2': 2.2, 'chain': 3, 'wood': 2},
}


def raw(key):
    if key not in CACHE:
        row = ROWS[key]
        path = row.get('render') or LIB / row['reference']
        data = subprocess.check_output([FFMPEG, '-hide_banner', '-v', 'error', '-i', str(path), '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'])
        x = np.frombuffer(data, '<f4').reshape(-1, 2).astype(np.float64)
        top = max(1e-6, np.abs(x).max())
        if key not in ('wind', 'insects', 'fire', 'gust', 'sand', 'dust'):
            on = np.flatnonzero(np.abs(x).max(axis=1) > top * .03)
            x = x[max(0, on[0] - 60):]
        CACHE[key] = x / top
    return CACHE[key]


def take(key, seconds, note=None, rate=1., offset=0., hp=0, lp=0, reverse=False, attack=.002, release=.04):
    if key in MODELS:
        full = max(seconds, {'nylon': 2.4, 'steel': 2.0, 'twang': 3.4, 'bell': 3.2}.get(key, 0))
        tag = (key, note or 0, round(full, 3))
        if tag not in CACHE:
            x = model(key, note or 0, full)
            CACHE[tag] = x / np.abs(x).max()
        x = CACHE[tag][:round(seconds * SR)].copy()
    else:
        root = ROWS[key]['midi']
        rate = rate * (2 ** ((note - root) / 12) if note is not None and root is not None else 1)
        x = raw(key)
        if rate > 1.1:
            tag = (key, 'lp', round(rate, 2))
            if tag not in CACHE:
                CACHE[tag] = band(x, min(17000, 18500 / rate), 'lowpass', 4)
            x = CACHE[tag]
        at = offset * SR + np.arange(round(seconds * SR)) * rate
        at = at[at < len(x) - 1]
        i = at.astype(int)
        f = (at - i)[:, None]
        x = x[i] * (1 - f) + x[i + 1] * f
    if hp:
        x = band(x, hp, 'highpass')
    if lp:
        x = band(x, lp, 'lowpass')
    if reverse:
        x = x[::-1].copy()
    return edges(x, attack, release)


class Mix:
    def __init__(self, seconds, wrap=False):
        self.audio, self.used, self.wrap = np.zeros((round(seconds * SR), 2)), set(), wrap

    def add(self, x, at, level, pan=0.):
        x = x * level * np.array([1 - max(pan, 0), 1 + min(pan, 0)])
        start, n = round(at * SR), len(self.audio)
        if self.wrap:
            np.add.at(self.audio, (start + np.arange(len(x))) % n, x)
        elif start < n:
            x = x[:n - start]
            self.audio[start:start + len(x)] += x
        return self

    def put(self, key, at, seconds, level, note=None, pan=0., **how):
        self.used.add(key)
        return self.add(take(key, seconds, note, **how), at, level * BALANCE.get(key, 1), pan)

    def strum(self, key, notes, at, seconds, level, up=False, gap=.011, pan=0., **how):
        for i, note in enumerate(reversed(notes) if up else notes):
            self.put(key, at + i * gap, seconds, level * (1 - .07 * i), note, pan=pan, **how)
        return self

    def run(self, key, notes, at, gap, seconds, level, pan=.16, **how):
        for i, note in enumerate(notes):
            self.put(key, at + i * gap, seconds, level, note, pan=pan * (-1) ** i, **how)
        return self

    def brass(self, note, at, seconds, level, pan=0.):
        """a trumpet's bite on a held horn: the library only has the trumpet short"""
        self.put('trumpet', at, min(.5, seconds), level * .85, note, pan=pan, hp=240, release=.12)
        return self.put('horn', at, seconds, level * .8, note, pan=pan, hp=330, attack=.035, release=min(.16, seconds * .4), offset=.12)

    def slam(self, at, size, pan=0.):
        """weight under a feature's entrance: a pressure front, a big skin, timber giving way, and the street giving it back.
        size 0..1 sets how low it falls and how long it rings; its harmonics carry it on a phone, which plays nothing under 200 Hz"""
        n = round((.3 + .75 * size) * SR)
        t = np.arange(n) / SR
        hz = 44 + 14 * (1 - size) + (95 + 60 * size) * np.exp(-t / .03)
        x = np.tanh(3.4 * np.sin(2 * np.pi * np.cumsum(hz) / SR) * np.exp(-t / (.09 + .2 * size)))
        x = edges(np.column_stack([x, x]), .001, .06)
        self.add(x, at, .15 + .27 * size, pan)
        self.put('bigdrum', at, .5 + .6 * size, .22 + .3 * size, rate=1.1 - .3 * size, release=.3, pan=pan)
        self.put('crunch', at, .22 + .3 * size, .2 + .42 * size, rate=1.45 - .35 * size, hp=420, release=.16, pan=pan)
        self.put('woodhit', at, .2, .3 + .2 * size, rate=.9 - .25 * size, hp=110, pan=pan)
        if size >= .5:
            self.put('boomlow', at, 1.0 + .7 * size, .5 * size, rate=1.5 - .3 * size, release=.7).put('wave', at, .8, .35 * size, hp=140, release=.4)
            self.put('canyon', at + .09, 1.0, .3 * size, rate=.9, hp=250, release=.7)
        return self

    def shot(self, key, at, level, rate=1., tail=.5):
        """a report the phone can play: the crack is lifted out of the recording and laid back on top"""
        x = take(key, tail, rate=rate, release=tail * .5)
        crack = band(x, 1500, 'highpass')
        self.used.add(key)
        return self.add(x + 1.5 * crack * np.exp(-np.arange(len(x)) / SR * 16)[:, None], at, level)


def finish(cue, mix, peak, music=None, room=.10):
    x, loop = mix.audio, mix.wrap
    wet = x.copy()
    for seconds, gain in ((.029, .55), (.067, .33), (.118, .2), (.191, .11), (.283, .06)):
        d = round(seconds * SR)
        if loop:
            wet += gain * room * 1.5 * np.roll(x[:, ::-1], d, axis=0)
        elif d < len(x):
            wet[d:] += gain * room * 1.5 * x[:-d, ::-1]
    if loop:
        pad = round(.3 * SR)
        wet = band(np.concatenate((wet[-pad:], wet, wet[:pad])), 45, 'highpass')[pad:-pad]
    else:
        wet = band(wet, 36 if cue in HEAVY else 60, 'highpass')
    if cue in HEAVY:                                                         # the weight must not cover the strike: lift everything over it
        wet = wet + 2.1 * band(wet, 900, 'highpass')
    elif cue in IMPORTANT:
        wet = wet + .5 * band(wet, 1100, 'highpass')
    if music:
        wet = wet * 10 ** ((-20 if cue in STEMS else -17.5) / 20) / np.sqrt(np.mean(wet ** 2))
        wet = np.tanh(wet * 1.15) / 1.15
    else:
        top = np.abs(wet).max()
        drive = 2.9 if cue in SHOTS or cue == 'second_shot' else 1.5 if cue == 'storm' else 2.5 if cue in HEAVY else 1.35       # a report is denser than its peak says
        wet = np.tanh(wet / top * drive) / np.tanh(drive) * 10 ** (peak / 20)
    if loop:
        k = min(round(.012 * SR), len(wet) // 6)
        mid = (wet[0] + wet[-1]) / 2
        env = ((np.cos(np.linspace(0, np.pi, k)) + 1) / 2)[:, None]
        wet[:k] += (mid - wet[0]) * env
        wet[-k:] += (mid - wet[-1]) * env[::-1]
    else:
        edges(wet, .001, .02)
    true = np.abs(signal.resample_poly(wet, 4, 1, axis=0)).max()
    wet = wet * min(1, 10 ** ((-3.1 if cue in HEAVY else -1.7) / 20) / true)       # dense, clipped sound overshoots once it is Vorbis
    wav, ogg = WORK / f'{cue}.wav', OUTPUT / f'{cue}.ogg'
    for _ in range(3):
        sf.write(wav, wet, SR, subtype='PCM_24')
        subprocess.run([FFMPEG, '-y', '-v', 'error', '-i', str(wav), '-map_metadata', '-1', '-fflags', '+bitexact', '-c:a', 'libvorbis',
                        '-q:a', '2' if cue in STEMS else '4' if music else '3.5', str(ogg)], check=True)
        over = np.abs(signal.resample_poly(sf.read(ogg, always_2d=True)[0], 4, 1, axis=0)).max() if cue in HEAVY else 0
        if over <= 10 ** (-1.1 / 20):
            break
        wet = wet * 10 ** (-1.4 / 20) / over                         # a hard hit comes back from Vorbis taller than it went in
    return {'file': f'west/{cue}.ogg', 'seconds': round(len(wet) / SR, 5), 'frames': len(wet), 'loop': loop, 'important': cue in IMPORTANT,
            'sources': sorted(mix.used), 'sha256': digest(ogg), **({'bpm': music, 'loopBeats': BEATS[cue]} if music else {})}


# ---------------------------------------------------------------- music
#            bass, then the chord the guitar holds, low to high
CHORD = {
    'Em': (40, (52, 55, 59, 64)), 'G': (43, (50, 55, 59, 67)), 'C': (48, (52, 55, 60, 64)), 'D': (50, (54, 57, 62, 66)),
    'Am': (45, (52, 57, 60, 64)), 'B': (47, (51, 54, 57, 63)), 'F': (41, (53, 57, 60, 65)), 'A': (45, (52, 57, 61, 64)),
}
BASE = 'Em C G D Am Em B B  G D Am Em C G Am B  Em C G D Am Em B Em  C G Am Em F C B B'.split()
WHISTLE_A = (((0, 1.5, 83), (1.5, .5, 81), (2, 2, 79)), ((.5, .5, 76), (1, 1, 79), (2, 2, 84)), ((0, 3, 83),), ((0, 1, 81), (1, 1, 78), (2, 1.8, 74)),
             ((0, 1.5, 84), (1.5, .5, 83), (2, 1, 81), (3, 1, 76)), ((0, 1.5, 79), (1.5, .5, 78), (2, 2, 76)),
             ((0, 1, 78), (1, 1, 75), (2, 1, 78), (3, 1, 83)), ((0, 2.6, 81),))
TWANG_B = (((0, .5, 55), (.5, .5, 59), (1, 1, 62), (2.5, .5, 59), (3, 1, 62)), ((0, 1.5, 57), (1.5, .5, 54), (2, 2, 50)),
           ((0, .5, 57), (.5, .5, 60), (1, 1, 64), (2.5, .5, 62), (3, 1, 60)), ((0, 3, 59),),
           ((0, .5, 60), (.5, .5, 64), (1, 1, 67), (2.5, .5, 64), (3, 1, 60)), ((0, 1.5, 62), (1.5, .5, 59), (2, 2, 55)),
           ((0, 1, 57), (1, 1, 60), (2, 1, 59), (3, 1, 57)), ((0, 2, 54), (3, .5, 57), (3.5, .5, 59)))
WHISTLE_C = (((0, 1, 76), (1, .5, 79), (1.5, .5, 83), (2, 2, 88)), ((0, 1, 88), (1, 1, 86), (2, 2, 84)), ((0, 1.5, 86), (1.5, .5, 84), (2, 2, 83)),
             ((0, 2.8, 81),), ((0, 1, 84), (1, 1, 83), (2, 1, 81), (3, 1, 84)), ((0, 1.5, 83), (1.5, .5, 79), (2, 2, 76)),
             ((0, 1, 78), (1, 1, 79), (2, 2, 75)), ((0, 3, 76),))
NYLON_D = (((0, 2, 76), (2, 2, 72)), ((0, 3, 71),), ((0, 1, 69), (1, 1, 72), (2, 2, 76)), ((0, 3, 71),), ((0, 1.5, 72), (1.5, .5, 69), (2, 2, 77)),
           ((0, 3, 76),), ((0, 1, 75), (1, 1, 78), (2, 2, 71)), ((0, 2, 69), (2.5, .5, 71), (3, .5, 75), (3.5, .5, 78)))
PICKING = ((0, 1, 2, 3, 2, 1, 2, 3), (0, 2, 1, 3, 2, 3, 1, 2), (0, 1, 3, 2, 3, 1, 2, 1))


def bgm_main():
    """A rider in no hurry: fingerpicked guitar and a whistle, a low electric tune over a trot, the whistle again with
    strings under it, and a quiet guitar answer that leads back to the top."""
    beat = 60 / MUSIC['bgm_main']
    mix, rng = Mix(128 * beat, True), np.random.default_rng(SEED)
    sung = []
    for bar, name in enumerate(BASE):
        root, chord = CHORD[name]
        part, i, t0 = bar // 8, bar % 8, bar * 4 * beat

        def put(key, when, length, level, note=None, pan=0., **how):
            mix.put(key, t0 + when * beat + rng.uniform(-.004, .004), length * beat, level * rng.uniform(.9, 1.08), note, pan, **how)

        put('bass', 0, 1.7, .30, root, lp=900, release=.16)
        put('bass', 2, 1.3, .21, root + (7 if root + 7 < 53 else -5), lp=900, release=.14)
        if i in (3, 7):
            put('bass', 3.5, .45, .17, CHORD[BASE[(bar + 1) % 32]][0] - 2, lp=900)
        if part in (0, 3):                                         # picked, the figure changing every two bars
            figure = PICKING[(bar // 2) % 3]
            for k, s in enumerate(figure):
                if part == 3 and k in (1, 5):
                    continue
                put('nylon', k / 2 + (.03 if k % 2 else 0), 1.7, .15 if k % 4 == 0 else .10, chord[s], .18, release=.2)
        else:                                                      # bass and strum, with a ghost on the way back up
            for when, level, up in ((1, .085, False), (1.5, .035, True), (3, .085, False), (3.5, .045, True)):
                if when == 1.5 and bar % 2:
                    continue
                mix.strum('nylon', chord, t0 + when * beat, (.55 if not up else .3) * beat, level, up, pan=.2, release=.07)
        if part == 0:
            sung += [(t0 + a * beat, b * beat, n, .065) for a, b, n in WHISTLE_A[i]]
        if part == 2:
            sung += [(t0 + a * beat, b * beat, n, .07) for a, b, n in WHISTLE_C[i]]
            for k, note in enumerate(chord[1:3]):
                put('violin', 0, 4.15, .05, note + 12, -.3 + .5 * k, offset=1.2, attack=.35, release=.45, lp=5200)
        if part == 1:
            for a, b, n in TWANG_B[i]:
                put('twang', a, b + .7, .25, n, -.14, release=.3)
            if i in (3, 7):
                put('psaltery', 1, 2.6, .028, chord[2] + 24, .35, attack=.2, release=.5, lp=6000)
        if part == 3:
            for a, b, n in NYLON_D[i]:
                put('nylon', a, b + .6, .25, n, -.12, release=.3)
            if i % 4 == 0:
                put('bell', 0, 3.6, .05, 76, .32, release=1.0)
        if part in (1, 2):                                         # a trot: hooves on wood, light, never quite even
            for when, level in ((0, .05), (.5, .03), (1, .04), (1.5, .028), (2, .05), (2.5, .03), (3, .04), (3.5, .03)):
                put('wood', when, .2, level * 1.1, None, .28 if when % 1 else .12, rate=.72 if when % 1 == 0 else .82, hp=260, lp=3600)
            put('tamb', 1, .4, .035, None, -.25, hp=1400, lp=7800)
            put('tamb', 3, .4, .042, None, -.25, hp=1400, lp=7800)
        else:
            for when in (1, 3):
                put('shaker', when, .25, .035, None, -.24, hp=1400, lp=7200)
        if i == 7:
            put('cymbal', 3, 1, .035, None, .3, hp=1400, reverse=True, attack=.3, release=.02)
    mix.used.add('whistle')
    mix.add(whistle(sung, 128 * beat, True), 0, 1, -.06)
    return mix


S_CHORDS = 'Em D C B Em D C B  G D Am Em C G B B  Am Em B Em Am C B B  Em D C B Em C B Em'.split()
S_TRUMPET = (((0, .5, 71), (.5, .5, 76), (1, 1.5, 79), (2.5, .5, 78), (3, 1, 76)), ((0, 1, 74), (1, .5, 76), (1.5, .5, 78), (2, 2, 74)),
             ((0, .5, 72), (.5, .5, 76), (1, 1.5, 79), (2.5, .5, 76), (3, 1, 72)), ((0, 3, 75),),
             ((0, .5, 76), (.5, .5, 79), (1, 1.5, 83), (2.5, .5, 81), (3, 1, 79)), ((0, 1, 78), (1, 1, 74), (2, 2, 81)),
             ((0, 1, 79), (1, 1, 76), (2, 1, 72), (3, 1, 76)), ((0, 1, 75), (1, 1, 78), (2, 2, 83)))
S_TWANG = (((0, 1.5, 62), (1.5, .5, 59), (2, 2, 55)), ((0, 1.5, 62), (1.5, .5, 57), (2, 2, 54)), ((0, 1, 57), (1, 1, 60), (2, 2, 64)), ((0, 3, 59),),
           ((0, 1, 60), (1, 1, 64), (2, 2, 67)), ((0, 1.5, 62), (1.5, .5, 59), (2, 2, 55)), ((0, 1, 54), (1, 1, 57), (2, 1, 59), (3, 1, 63)),
           ((0, 2, 66), (2, 2, 59)))
S_WHISTLE = (((0, 2, 88), (2, 2, 84)), ((0, 2, 83), (2, 2, 79)), ((0, 1.5, 78), (1.5, .5, 75), (2, 2, 83)), ((0, 3, 88),),
             ((0, 1, 93), (1, 1, 91), (2, 2, 88)), ((0, 1, 91), (1, 1, 88), (2, 2, 84)), ((0, 1, 83), (1, 1, 87), (2, 2, 90)), ((0, 3.4, 83),))
S_LAST = (((0, .5, 79), (.5, .5, 83), (1, 1, 84), (2, 1, 83), (3, 1, 79)), ((0, 1, 76), (1, 1, 79), (2, 2, 84)),
          ((0, 1, 83), (1, 1, 81), (2, 1, 78), (3, 1, 75)), ((0, 2.5, 76),))


def bgm_fs_scarlett():
    """Full gallop: strummed steel, hand claps, two trumpets; a low guitar takes the second part, the whistle flies over the third."""
    beat = 60 / MUSIC['bgm_fs_scarlett']
    mix, rng = Mix(128 * beat, True), np.random.default_rng(SEED + 1)
    sung = []
    for bar, name in enumerate(S_CHORDS):
        root, chord = CHORD[name]
        part, i, t0 = bar // 8, bar % 8, bar * 4 * beat

        def put(key, when, length, level, note=None, pan=0., **how):
            mix.put(key, t0 + when * beat + rng.uniform(-.003, .003), length * beat, level * rng.uniform(.9, 1.08), note, pan, **how)

        for when, off in ((0, 0), (1.5, 0), (2, 7), (3.5, 7)):
            put('bass', when, .9 if when % 1 == 0 else .45, .26 if when % 1 == 0 else .17, root + (off if root + off < 54 else off - 12), lp=1000, release=.08)
        for q in range(4):                                         # da, da-da
            on = .075 if q % 2 else .06
            mix.strum('steel', chord, t0 + q * beat, .42 * beat, on, pan=.24, release=.05)
            mix.strum('steel', chord[1:], t0 + (q + .5) * beat, .2 * beat, on * .6, True, .007, pan=.24, release=.04)
            mix.strum('steel', chord[1:], t0 + (q + .75) * beat, .2 * beat, on * .7, False, .007, pan=.24, release=.04)
        melody = {0: S_TRUMPET[i], 3: S_TRUMPET[i] if i < 4 else S_LAST[i - 4]}.get(part, ())
        for a, b, n in melody:
            mix.brass(n, t0 + a * beat, (b * .96) * beat, .16, -.12)
            under = max((m for m in (c + 12 * o for c in chord for o in (0, 1, 2)) if n - 10 <= m <= n - 3), default=n - 12)
            mix.brass(under, t0 + a * beat, (b * .9) * beat, .085, .2)
        if part == 1:
            for a, b, n in S_TWANG[i]:
                put('twang', a, b + .6, .27, n, -.16, release=.25)
            put('violin', 0, 4.1, .045, chord[2] + 12, .3, offset=1.5, attack=.2, release=.3)
        if part == 2:
            sung += [(t0 + a * beat, b * beat, n, .06) for a, b, n in S_WHISTLE[i]]
            for k, note in enumerate(chord[1:3]):
                put('violin', 0, 4.1, .055, note + 12, -.3 + .6 * k, offset=1.5, attack=.2, release=.3)
            for q in range(4):
                put('pizz', q + .5, .4, .06, chord[q % 4] + 12, -.3)
        for q in range(4):
            put('handdrum', q, .5, .11 if q % 2 == 0 else .07, rate=.8 if q % 2 == 0 else 1.0, lp=3200)
            put('wood', q + .5, .15, .04, pan=.3, rate=.85, hp=300, lp=4000)
            put('wood', q + .75, .15, .05, pan=.2, rate=.95, hp=300, lp=4000)
        for when in (1, 3):
            put('snare', when, .35, .07, pan=-.1, hp=280, lp=6500)
            put('clap' if when == 1 else 'clap2', when, .4, .055 if part != 1 else .03, pan=-.28, hp=600, lp=8000)
            put('tamb', when + .5, .35, .04, pan=.3, hp=1500, lp=8200)
        if i == 7:
            for k in range(4):
                put('snare', 3 + k / 4, .2, .035 + .018 * k, pan=-.1, hp=300)
        if i == 0:
            put('cymbal', 0, 2, .05, pan=.2, hp=1700, release=.6)
            put('bigdrum', 0, 1.6, .13, release=.4)
    mix.used.add('whistle')
    mix.add(whistle(sung, 128 * beat, True), 0, 1, .05)
    return mix


D_CHORDS = 'Em F Em F C G Am B  Em F Em F Am Em B Em  Am Em C G Am F B B  Em F G F Am Em B Em'.split()
D_VIOLIN = (((0, 1.5, 71), (1.5, 1, 72), (2.5, 1.5, 71)), ((0, 1.5, 69), (1.5, .5, 67), (2, 2, 65)), ((0, 1, 64), (1, .5, 67), (1.5, .5, 69), (2, 2, 71)),
            ((0, 3.4, 72),), ((0, 1.5, 76), (1.5, .5, 74), (2, 2, 72)), ((0, 1.5, 74), (1.5, .5, 72), (2, 2, 71)),
            ((0, 1, 72), (1, 1, 71), (2, 1, 69), (3, 1, 72)), ((0, 3, 75),))
D_TWANG = (((0, 1.5, 52), (1.5, .5, 55), (2, 2, 59)), ((0, 1.5, 60), (1.5, .5, 57), (2, 2, 53)), ((0, .5, 52), (.5, .5, 55), (1, 1, 59), (2, 2, 64)),
           ((0, 1, 65), (1, 1, 64), (2, 2, 60)), ((0, 1.5, 64), (1.5, .5, 60), (2, 2, 57)), ((0, 1, 59), (1, 1, 55), (2, 2, 52)),
           ((0, 1, 54), (1, 1, 57), (2, 1, 59), (3, 1, 63)), ((0, 3, 64),))
D_DUET = (((0, 2, 76), (2, 2, 72)), ((0, 1, 71), (1, 1, 74), (2, 2, 79)), ((0, 1.5, 79), (1.5, .5, 76), (2, 2, 72)), ((0, 3, 74),),
          ((0, 1, 76), (1, 1, 77), (2, 1, 76), (3, 1, 72)), ((0, 1.5, 77), (1.5, .5, 76), (2, 2, 72)), ((0, 1, 71), (1, 1, 75), (2, 2, 78)), ((0, 3, 83),))


def bgm_fs_delilah():
    """Night: a slow habanera on gut strings and a hand drum, a violin that stays low, and her low guitar answering it."""
    beat = 60 / MUSIC['bgm_fs_delilah']
    mix, rng = Mix(128 * beat, True), np.random.default_rng(SEED + 2)
    sung = []
    for bar, name in enumerate(D_CHORDS):
        root, chord = CHORD[name]
        part, i, t0 = bar // 8, bar % 8, bar * 4 * beat

        def put(key, when, length, level, note=None, pan=0., **how):
            mix.put(key, t0 + when * beat + rng.uniform(-.004, .004), length * beat, level * rng.uniform(.9, 1.08), note, pan, **how)

        for when, off, level in ((0, 0, .30), (1.5, 7, .19), (2.5, 0, .22), (3.5, 7, .15)):
            put('bass', when, 1.1 if when == 0 else .8, level, root + (off if root + off < 54 else off - 12), lp=900, release=.1)
        for when, s, level in ((0, 1, .10), (.5, 2, .08), (1, 3, .11), (1.5, 2, .07), (2, 1, .09), (2.5, 3, .11), (3, 2, .07), (3.5, 1, .06)):
            put('nylon', when + (.02 if when % 1 else 0), 1.1, level, chord[s], .22, release=.15)
        if bar % 2:
            mix.strum('nylon', chord, t0 + 2.5 * beat, .8 * beat, .06, gap=.02, pan=.22, release=.12)
        if part in (0, 3):
            for a, b, n in D_VIOLIN[i]:
                put('violin', a, b + .12, .19, n, -.14, offset=.35, attack=.07, release=.14, hp=180)
        if part == 1:
            for a, b, n in D_TWANG[i]:
                put('twang', a, b + .8, .27, n, -.12, release=.3)
        if part == 2:
            for a, b, n in D_DUET[i]:
                put('violin', a, b + .12, .15, n, -.2, offset=.35, attack=.07, release=.14, hp=180)
                put('pizz', a, .8, .09, n - 12, .3)
            sung += [(t0 + a * beat, b * beat, n + 12, .03) for a, b, n in D_DUET[i]]
        for when, level, rate in ((0, .12, .74), (1.5, .06, 1.05), (2.5, .08, .95), (3.5, .05, 1.1)):
            put('handdrum', when, .8, level, rate=rate, lp=2600)
        for when in np.arange(0, 4, .5):
            put('shaker', when, .2, .028 if when % 1 else .016, pan=-.3, hp=1600, lp=7200)
        if bar % 2:
            put('chain', 3, .5, .05, pan=.34, rate=1.4, hp=1800, lp=8500)
        if i == 0:
            put('bell', 0, 4, .05, 76, .34, release=1.4)
    mix.used.add('whistle')
    mix.add(whistle(sung, 128 * beat, True), 0, 1, .2)
    return mix


def bgm_main_drive():
    """The rider puts his heels in: the trot of bgm_main turns into a gallop (long, short-short) on wood, a low skin under
    the first and third beat, brushes between; the last bar rolls over into the next four."""
    beat = 60 / MUSIC['bgm_main_drive']
    mix, rng = Mix(16 * beat, True), np.random.default_rng(SEED + 10)
    for bar in range(4):
        t0 = bar * 4 * beat

        def put(key, when, length, level, note=None, pan=0., **how):
            mix.put(key, t0 + when * beat, length * beat, level * rng.uniform(.92, 1.06), note, pan, **how)

        for q in range(4):
            for when, level, rate in ((0, .10, .66), (.5, .055, .9), (.75, .075, .8)):
                put('wood', q + when, .2, level, None, .2 if when else .08, rate=rate, hp=220, lp=4200)
                put('plank', q + when, .16, level * .5, None, -.16 if when else -.05, rate=1.5 * rate, hp=260, lp=5200)
            put('shaker', q + .5, .2, .05, None, -.3, hp=1500, lp=7600)
            put('shaker', q + .25, .14, .024, None, -.3, hp=1500, lp=7600)
        for when, level, rate in ((0, .19, .66), (1.5, .07, 1.05), (2, .15, .72), (2.75, .09, 1.0), (3.5, .08, 1.1)):
            put('handdrum', when, .6, level, rate=rate, lp=3000, pan=-.05)
        for when in (1, 3):
            put('snare', when, .28, .05, pan=-.14, hp=420, lp=6000)
            put('tamb', when, .32, .055, pan=.3, hp=1500, lp=8000)
        if bar == 3:
            for k in range(6):
                put('handdrum', 2.5 + k / 4, .3, .06 + .018 * k, rate=1.25 - .07 * k, lp=3600, pan=.14 * (-1) ** k)
    return mix


def bgm_fs_scarlett_drive():
    """What the gallop puts on when the cylinder is turning: drum sixteenths, a kick, hands on two and four."""
    beat = 60 / MUSIC['bgm_fs_scarlett_drive']
    mix, rng = Mix(16 * beat, True), np.random.default_rng(SEED + 11)
    for bar in range(4):
        t0 = bar * 4 * beat

        def put(key, when, length, level, note=None, pan=0., **how):
            mix.put(key, t0 + when * beat, length * beat, level * rng.uniform(.92, 1.06), note, pan, **how)

        for k in range(16):
            strong = k % 4 == 0
            put('handdrum', k / 4, .3, .17 if strong else .11 if k % 4 == 3 else .06, rate=.72 if strong else 1.12, lp=3600, pan=.12 * (-1) ** k)
        for k in range(8):
            put('tamb', k / 2, .22, .05 if k % 2 else .03, pan=.34, hp=1500, lp=8200)
        for when in (0, 1.75, 2):
            put('bigdrum', when, .5, .2 if when != 1.75 else .1, rate=1.3, lp=2600, release=.2)
        for when in (1, 3):
            put('snare', when, .35, .13, pan=-.08, hp=240, lp=7000)
            put('clap', when, .35, .08, pan=.24, hp=600)
            put('clap2', when + .01, .35, .06, pan=-.3, hp=600)
        if bar % 4 == 3:
            for k in range(6):
                put('snare', 2.5 + k / 4, .2, .05 + .02 * k, pan=-.08, hp=280)
    return mix


def bgm_fs_delilah_drive():
    """The night warms up: hands clapping the habanera against a running shaker, a deeper drum, a boot heel."""
    beat = 60 / MUSIC['bgm_fs_delilah_drive']
    mix, rng = Mix(16 * beat, True), np.random.default_rng(SEED + 12)
    for bar in range(4):
        t0 = bar * 4 * beat

        def put(key, when, length, level, note=None, pan=0., **how):
            mix.put(key, t0 + when * beat, length * beat, level * rng.uniform(.92, 1.06), note, pan, **how)

        for k in range(16):
            put('shaker', k / 4, .18, .05 if k % 4 == 2 else .03, pan=-.28, hp=1500, lp=7600)
        for when, level, rate in ((0, .2, .62), (.75, .09, 1.1), (1.5, .14, .8), (2, .17, .66), (2.75, .08, 1.15), (3.25, .09, 1.0), (3.5, .12, .85)):
            put('handdrum', when, .6, level, rate=rate, lp=2800)
        for when, key, pan in ((1, 'clap', .3), (1.5, 'clap2', -.3), (2.5, 'clap', .3), (3, 'clap2', -.3), (3.5, 'clap', .2)):
            put(key, when, .3, .07, pan=pan, hp=650)
        for when in (0, 1.5, 2.5):
            put('boots', when, .3, .12, pan=-.1, rate=.9, hp=90)
        if bar % 4 == 3:
            put('chain', 3, .6, .07, pan=.34, rate=1.4, hp=1800, lp=8500)
    return mix


# ---------------------------------------------------------------- cues: (seconds, peak dBFS, what goes in)
CUES = {}


def cue(name, seconds, peak, loop=False, room=.10):
    def keep(fn):
        CUES[name] = (seconds, peak, loop, room, fn)
        return fn
    return keep


def define():
    @cue('btn', .12, -8)
    def _(m):                                                        # a latch on leather
        m.put('gunshut', 0, .09, .6, rate=1.55, hp=700).put('wood', .004, .07, .4, rate=1.5, hp=500)

    @cue('ui_chip', .16, -7)
    def _(m):                                                        # a silver dollar on the bar
        m.put('chip', 0, .1, .6, rate=.92, hp=450).put('metalhit', .01, .14, .25, rate=1.9, hp=1800, release=.08)

    @cue('ui_buy', .72, -4)
    def _(m):
        m.put('gunopen', 0, .22, .5, rate=1.15, hp=400).put('gunshut', .2, .2, .7, rate=1.1, hp=350)
        m.strum('steel', (64, 71, 76, 79), .22, .46, .25, gap=.016, release=.2).put('pouch', .1, .5, .22, hp=900)

    @cue('spin', .42, -5.5)
    def _(m):                                                        # the cylinder spun by a thumb
        for i in range(8):
            at = .012 + .018 * i + .0028 * i * i
            m.put('tick', at, .05, .42 - .02 * i, i).put('wood', at, .035, .16, rate=1.9, hp=1100)
        m.put('whip', 0, .2, .28, rate=.8, hp=500).put('saddle', .02, .3, .12, hp=400)

    for i, note in enumerate((64, 67, 69, 71, 76), 1):                # a run of sixteenths up to the beat; the fifth lands on it
        @cue(f'reel_stop_{i}', .2 if i < 5 else .42, -6.4 + i * .3 if i < 5 else -3.6)
        def _(m, i=i, note=note):                                    # a plank drops into its slot, a string damped under the hand
            m.put('plank', 0, .15, .55, rate=.95 + .04 * i, hp=190, release=.06).put('gunshut', .003, .07, .2, rate=1.3 + .05 * i, hp=1200)
            m.put('steel', .002, .17, .6, note, hp=250, release=.09).put('steel', .002, .11, .24, note + 12, hp=900, release=.07)
            if i == 5:                                               # the whole frame takes it: a low drum and the open fifth under the top note
                m.put('handdrum', 0, .4, .5, rate=.66, lp=2400, release=.2).put('woodhit', 0, .14, .4, rate=.8, hp=160)
                m.strum('steel', (52, 59, 64), .002, .4, .26, gap=.004, hp=160, release=.24)

    @cue('wild_land', .95, -3.4)
    def _(m):                                                        # her silver dollar drops flat on the bar and rings; the bar jumps
        m.slam(0, .42)
        m.put('chip', 0, .12, .5, rate=.8, hp=350).put('metalhit', .004, .5, .3, rate=1.15, hp=1300, release=.3)
        m.put('keys', .03, .4, .26, rate=1.3, hp=2000, release=.2).run('steel', (71, 76, 83), .0, .035, .6, .3, release=.3)

    @cue('poster_land', .42, -5)
    def _(m):                                                        # a sheet of paper slaps the board on its nail
        m.slam(0, .1)
        m.put('page', 0, .22, .6, rate=1.5, hp=800).put('woodhit', .004, .1, .4, rate=1.4, hp=300).put('metalhit', .006, .16, .14, rate=1.9, hp=2200, release=.1)

    for i, note in enumerate((76, 79, 81, 83, 88), 1):
        @cue(f'scatter_{i}', 1.0 + .1 * i, -4 + i * .3)
        def _(m, i=i, note=note):                                    # a tin star hammered into wood, ringing; each one shakes the wall harder
            m.slam(0, .2 + .15 * i)
            m.put('anvil', 0, .6, .4, rate=1.25 + .09 * i, hp=900, release=.3).put('bell', .012, .76, .5, note, hp=500, release=.3)
            m.put('woodhit', 0, .1, .3, rate=1.3, hp=350).put('keys', .05, .4, .14 + .02 * i, rate=1.25, hp=2200, release=.2)
            if i >= 3:
                m.run('steel', (note - 12, note - 5, note), .07, .07, .5, .26, release=.2)

    @cue('reel_tension', 2.4, -8, True)
    def _(m):                                                        # noon: a pocket watch, strings held on one bow, a heart
        for k in range(8):
            m.put('tick', k * .3, .09, .5 if k % 2 == 0 else .34, k % 2, pan=.1 if k % 2 else -.1)
        for k in range(48):
            m.put('violin', k * .05, .075, (.10 if k % 2 else .13), 76, pan=-.25, offset=2 + (k % 7) * .31, hp=400, attack=.012, release=.03)
            m.put('violin', k * .05 + .02, .075, .08, 77 if k >= 24 else 71, pan=.25, offset=3 + (k % 5) * .27, hp=400, attack=.012, release=.03)
        for at in (0, 1.2):
            m.put('handdrum', at, .5, .42, rate=.62, lp=1800).put('handdrum', at + .22, .4, .24, rate=.6, lp=1800)

    @cue('line_draw', .3, -6)
    def _(m):                                                        # E5, one string; the fuse crackles under it
        m.put('steel', 0, .29, .8, 76, hp=300, release=.16).put('grit', 0, .12, .16, rate=1.7, hp=2600)

    @cue('line_bullet', .46, -8)
    def _(m):
        m.put('whiz', 0, .46, .8, 1).put('ricochet2', .17, .28, .12, rate=1.35, hp=1800, release=.15)

    @cue('win_small', .75, -4.2)
    def _(m):
        m.run('steel', (71, 76, 79), 0, .085, .5, .5, release=.25).put('coincount', .05, .3, .2, rate=1.1, hp=1500)

    @cue('win_medium', 1.15, -4.6)
    def _(m):
        m.run('steel', (64, 71, 76, 79, 83), 0, .085, .7, .42, release=.35).strum('steel', (64, 71, 76, 83), .46, .66, .2, release=.35)
        m.put('coins', .3, .7, .2, rate=1.15, hp=1400, release=.3).put('clap', .46, .3, .2, hp=700)

    for tag, bpm in TEMPI.items():
        @cue(f'win_rollup_loop{tag}', 2 * 60 / bpm, -8, True)
        def _(m, q=15 / bpm):                                        # coins counted onto a table, a sixteenth-note figure
            for k, note in enumerate((76, 79, 83, 79, 81, 83, 86, 83)):
                m.put('steel', k * q, .2, .34, note, pan=.14 * (-1) ** k, hp=500, release=.1)
                m.put('chip', k * q, .09, .3, rate=1.25 + .05 * (k % 3), hp=1100)
            m.put('coincount', 4 * q, .28, .2, rate=1.2, hp=1700)

        @cue(f'win_riser{tag}', 2 * 60 / bpm + .05, -6)
        def _(m, q=15 / bpm):                                        # two beats of drum and bowed string swelling into the next plaque
            for k in range(8):
                lift = (k + 2) / 9
                m.put('snare', k * q, .2, .5 * lift ** 1.6, hp=260, pan=-.1).put('handdrum', k * q, .2, .34 * lift, rate=.8 + .05 * k, lp=3400, pan=.1)
                if k >= 4:
                    m.put('snare', (k + .5) * q, .15, .34 * lift ** 1.6, hp=320, pan=.1)
            for k in range(16):
                m.put('violin', k * q / 2, .09, .05 + .012 * k, 76 + (k // 4) * (3 if k < 8 else 2), pan=.2 * (-1) ** k, offset=2 + (k % 7) * .31, hp=400, attack=.01, release=.03)
            m.put('cymbal', 0, 8 * q, .34, hp=1700, reverse=True, release=.02)

        @cue(f'win_build{tag}', 3 * 60 / bpm + .05, -4.6)
        def _(m, b=60 / bpm):                                        # three stamps of the boot up to the plaque, each heavier, the strings climbing with them
            for k in range(3):
                m.put('bigdrum', k * b, .5, .26 + .1 * k, rate=1.1 + .06 * k, release=.25).put('boots', k * b, .22, .5 + .12 * k, rate=.85, hp=180, pan=-.1)
                m.put('handdrum', k * b, .4, .3 + .08 * k, rate=.7 + .08 * k, lp=3000, pan=.1).put('steel', k * b, .3, .3 + .05 * k, (52, 55, 59)[k], hp=150, release=.15)
                for s in ((.5,), (.5, .75), (.25, .5, .75))[k]:
                    m.put('snare', (k + s) * b, .16, .12 + .07 * k + .05 * s, hp=280, pan=.1 * (-1) ** k)
            for k in range(36):
                m.put('violin', k * b / 12, .08, .03 + .0032 * k, (71, 74, 76)[k // 12], pan=.2 * (-1) ** k, offset=2 + (k % 7) * .31, hp=400, attack=.01, release=.03)
            m.put('cymbal', 1.25 * b, 1.72 * b, .3, hp=1700, reverse=True, release=.02)

    @cue('tease_run', 4 * .6, -6.5)
    def _(m):                                                        # a beat, a beat, then eighths, then sixteenths, and a breath of nothing before the reel drops
        for k, at in enumerate((0, 1, 2, 2.5, 3, 3.25, 3.5)):
            m.put('handdrum', at * .6, .4, .3 + .055 * k, rate=.62 + .04 * k, lp=2400, release=.15)
            m.put('bigdrum' if at % 1 == 0 else 'snare', at * .6, .3, (.16 if at % 1 == 0 else .1) + .02 * k, rate=1.2, hp=150, release=.15, pan=.1 * (-1) ** k)
            m.put('wood', at * .6, .07, .12 + .03 * k, rate=1.3 + .05 * k, hp=700, pan=-.1 * (-1) ** k)

    @cue('standoff', 2 * .6, -5)
    def _(m):                                                        # high noon: a watch, one low string, and a hammer pulled back half a beat before the shot
        for k in range(6):
            m.put('tick', k * .15, .09, .6 if k % 2 == 0 else .38, k % 2, pan=.12 * (-1) ** k)
        m.put('twang', 0, 1.0, .34, 40, release=.3).put('bass', 0, .9, .2, 40, release=.2)
        for at, size in ((0, .5), (.15, .3), (.6, .58), (.75, .36)):          # a heart that can be heard across the street
            m.slam(at, size * .6)
        for k in range(20):
            m.put('violin', k * .05, .075, .05 + .006 * k, 76, pan=.2 * (-1) ** k, offset=2 + (k % 7) * .31, hp=400, attack=.012, release=.03)
        m.put('gunopen', .9, .2, .6, rate=1.25, hp=500, release=.05)

    @cue('win_rollup_end', .7, -5)
    def _(m):
        m.strum('steel', (64, 71, 76, 79, 88), 0, .68, .3, gap=.014, release=.35).put('pouch', .02, .6, .4, hp=600)

    @cue('coin_shimmer', 1.1, -6.5)
    def _(m):
        m.put('coins', 0, 1.05, .5, rate=1.05, hp=900, release=.3).put('purse', .2, .8, .3, rate=1.2, hp=1200)

    @cue('bigwin_hit', 1.7, -2)
    def _(m):                                                        # the medal comes down with a shot behind it
        m.shot('revolver', 0, .8, .9, .8).slam(0, 1).put('anvil', .01, 1.0, .4, rate=.85, hp=600, release=.5)
        m.strum('steel', (40, 52, 59, 64, 71, 76), .03, 1.2, .3, gap=.012, release=.5).put('cymbal', .02, 1.2, .25, hp=1700, release=.5)

    fanfares = {                                                     # beats from the hit: a pick-up of sixteenths, the plaque lands on 0
        'win_big': (2.2, ((-.5, .22, 71), (-.25, .22, 71), (0, 1.9, 76))),
        'win_super': (2.9, ((-.75, .2, 71), (-.5, .2, 74), (-.25, .2, 76), (0, 1, 79), (1, .5, 78), (1.5, 1.3, 79))),
        'win_mega': (3.4, ((-.75, .2, 71), (-.5, .2, 76), (-.25, .2, 79), (0, 1, 83), (1, .5, 81), (1.5, 1.8, 83))),
        'win_epic': (4, ((-.75, .2, 76), (-.5, .2, 79), (-.25, .2, 81), (0, 1, 83), (1, .5, 84), (1.5, .5, 81), (2, 1.9, 83))),
        'win_max': (4.8, ((-.75, .2, 76), (-.5, .2, 79), (-.25, .2, 81), (0, .95, 83), (1, .5, 84), (1.5, .5, 86), (2, 2.7, 88))),
    }
    for step, (name, (beats, tune)) in enumerate(fanfares.items()):
        for tag, bpm in TEMPI.items():
            @cue(name + tag, (beats + LEAD[name]) * 60 / bpm, -4 + step * .4)
            def _(m, step=step, beats=beats, tune=tune, b=60 / bpm, hit=LEAD[name] * 60 / bpm):   # trumpets in thirds; more guns go up every tier
                for at, length, note in tune:
                    under = note - (4 if (note % 12) in (11, 7, 2) else 3)
                    m.brass(note, hit + at * b, length * b, .36 if at >= 0 else .26, -.16).brass(under, hit + at * b, length * b, .22 if at >= 0 else .15, .2)
                last = tune[-1][0] * b
                m.strum('steel', (40, 52, 59, 64, 67, 76), hit, 1.1 * b, .24, gap=.008, release=.3)
                m.put('bigdrum', hit, 1.2, .34, release=.4).put('timp', hit, 1, .4, 40, release=.4).put('cymbal', hit, min(1.4, beats * b), .22, hp=1600, release=.5)
                if last:
                    m.strum('steel', (40, 52, 59, 64, 71, 76), hit + last, beats * b - last - .05, .2, gap=.014, release=.5)
                    m.put('timp', hit + last, .9, .32, 40, release=.4)
                for k in range(step):
                    m.shot(('revolver', 'revolver2', 'rifle', 'revolver')[k], hit + (1 + k * .5) * b, .3, 1 + .05 * k, .45)
                for k in range(int(beats * 2)):
                    m.put('tamb', hit + k * b / 2, .2, .07 if k % 2 else .1, hp=1700, pan=.3)
                m.put('coins', hit + .1, min(1.1, beats * b - .1), .16, hp=1300, release=.4)

    @cue('win_panel', 1.1, -5)
    def _(m):
        m.put('page', 0, .4, .5, rate=.85, hp=400).put('woodhit', .1, .15, .45, rate=.9, hp=200)
        m.strum('steel', (52, 59, 64, 71, 76), .12, .95, .3, gap=.03, release=.45)

    @cue('win_cap', 3.2, -3)
    def _(m):                                                        # the most a round can hold
        for k, note in enumerate((64, 71, 76, 79, 83, 88)):
            m.brass(note if note < 84 else note - 12, .08 * k, 2.4 - .08 * k, .17, (-1) ** k * .2)
        m.strum('steel', (40, 52, 59, 64, 71, 76), .5, 2.5, .28, gap=.02, release=.8).put('bell', .5, 2.6, .3, 88, release=1)
        m.put('timp', .5, 1.4, .5, 40, release=.5).put('cymbal', .5, 2.2, .3, hp=1500, release=.9)
        for k in range(6):
            m.shot('revolver' if k % 2 else 'revolver2', .55 + .13 * k, .3, .95 + .03 * k, .4)

    @cue('fg_trigger', 3.1, -2)
    def _(m):                                                        # the church bell: everyone off the street; the ground answers each stroke
        m.slam(0, 1).slam(.9, .7).slam(1.72, .95).put('timp', 1.5, .3, .3, 47, release=.15).put('timp', 1.72, 1.3, .5, 40, release=.7).put('cymbal', .9, .82, .3, hp=1500, reverse=True, release=.02)
        m.put('bell', 0, 2.6, .7, 64, release=1).put('bell', .9, 1.8, .55, 64, release=.9).put('anvil', 0, 1, .3, rate=.7, hp=500, release=.5)
        m.run('steel', (64, 67, 71, 76, 79, 83), .3, .1, .9, .3, release=.4).put('whinny', 1.0, 1.5, .26, hp=500, release=.3)
        m.brass(71, 1.5, .2, .24).brass(76, 1.72, .9, .28).brass(67, 1.72, .9, .17, .2)
        m.strum('steel', (40, 52, 59, 64, 71), 1.72, .9, .22, release=.4)

    for tag in ('_126', '_108'):
        @cue(f'fg_intro{tag}', 4.4 * 60 / TEMPI[tag], -2.6)
        def _(m, q=15 / TEMPI[tag]):                                 # the sign drops on its chains; a low guitar runs up to the next beat but one
            m.slam(0, .95).slam(8 * q, .8).brass(64, 8 * q, 5 * q, .2, -.15).brass(71, 8 * q, 5 * q, .18, .15).put('cymbal', 4 * q, 4 * q, .26, hp=1600, reverse=True, release=.02)
            m.put('woodhit', 0, .18, .6, rate=.8, hp=160).put('plank', 0, .2, .4, rate=.7, hp=140).put('chain', .01, .5, .4, rate=1.1, hp=1200, release=.25)
            m.put('page', .03, .4, .24, hp=500).run('twang', (52, 55, 59, 64, 67, 71), 2 * q, q, 1.2, .34, release=.5)
            m.put('bell', 8 * q, 1.2, .3, 76, release=.6).strum('steel', (52, 59, 64, 71, 76), 8 * q, 1.2, .2, gap=.01, release=.5).put('keys', 8 * q, .5, .14, rate=1.2, hp=2000, release=.3)

    @cue('storm', 2.3, -4.5)
    def _(m):                                                        # the wall of dust of every change of scene; it arrives like a train
        m.put('blast', .3, 1.9, .7, rate=.7, lp=900, attack=.3, release=.9).put('boomlow', .38, 1.6, .5, rate=.9, attack=.08, release=.8)
        m.put('sand', 0, 1.1, .6, rate=.8, hp=300, attack=.35, release=.5).put('gust', .1, 1.7, .5, rate=1.1, hp=220, attack=.5, release=.7)
        m.put('dust', .3, 1.5, .5, rate=1.15, hp=500, attack=.3, release=.6).put('grit', .55, .6, .25, rate=.9, hp=1500, release=.3)
        m.put('grit', .85, .6, .18, rate=1.1, hp=1800, release=.3, pan=.4)

    @cue('doors', 2.0, -5)
    def _(m):                                                        # batwing doors: pushed, then flapping to rest
        m.put('woodhit', 0, .22, .6, rate=.75, hp=130).put('hinge', .02, .55, .55, rate=1.3, hp=500, release=.2)
        for k, (at, level) in enumerate(((.52, .36), (.9, .24), (1.24, .15), (1.52, .08))):
            m.put('hinge', at, .26, level, rate=1.55 + .12 * k, offset=.2 + .1 * k, hp=700, release=.12, pan=(-1) ** k * .4)
            m.put('wood', at + .12, .12, level * .9, rate=.62 + .05 * k, hp=170, pan=(-1) ** k * .4)
        m.put('boots', .55, .5, .2, hp=200).put('keys', .62, .3, .14, rate=1.35, hp=2400)

    @cue('reel_hold', 1.5, -2.6)
    def _(m):                                                        # two stars hold their reels: nails, a rope drawn tight
        m.slam(0, .62, -.15).slam(.11, .8, .15).put('chain', .02, .7, .5, rate=.85, hp=600, release=.3)
        m.put('woodhit', 0, .14, .5, rate=1.15, hp=250).put('woodhit', .11, .14, .55, rate=1.22, hp=250).put('leather', .16, .6, .35, rate=1.2, hp=500)
        m.put('bell', .1, .95, .4, 76, release=.4).put('bell', .2, .85, .3, 83, release=.4).run('twang', (52, 59), .1, .14, .8, .26, release=.3)

    @cue('reel_respin', .62, -4)
    def _(m):
        m.slam(0, .22)
        m.put('whip', 0, .24, .5, rate=.7, hp=500)
        for i in range(7):
            m.put('tick', .08 + .03 * i, .05, .3, i)
        m.put('gunopen', .05, .25, .3, rate=1.3, hp=600)

    for i in (1, 2, 3):
        @cue(f'poster_nail_{i}', .6, -3.2)
        def _(m, i=i):                                               # paper slapped on the board, one blow of a hammer
            m.slam(.03, .3 + .05 * i)
            m.put('page', 0, .2, .35, rate=1.3 + .1 * i, hp=900).put('woodhit', .03, .16, .6, rate=.95 + .07 * i, hp=180)
            m.put('metalhit', .032, .22, .3, rate=1.25 + .13 * i, hp=1500, release=.14)

    @cue('heroine_land', 1.6, -2.4)
    def _(m):                                                        # boots on the boards, spurs, a chord
        m.slam(0, .88).put('dust', .05, 1.2, .3, hp=400, attack=.06, release=.7).brass(64, .04, .7, .2, -.15).brass(71, .04, .7, .16, .15)
        m.put('boots', 0, .25, .6, rate=1.1, hp=150).put('plank', 0, .2, .5, rate=.7, hp=120).put('keys', .03, .45, .4, rate=1.3, hp=1900, release=.25)
        m.strum('steel', (52, 59, 64, 71, 76), .04, .78, .26, gap=.012, release=.4)

    for i, (rate, spang) in enumerate(((1.0, 1.25), (1.07, 1.5), (.95, 1.05)), 1):
        @cue(f'shot_scarlett_{i}', .62, -3.4, room=.16)
        def _(m, rate=rate, spang=spang):                            # a revolver, dry and close; the ball sings off a nail
            m.slam(0, .3).shot('revolver', 0, .8, rate, .5).shot('revolver3', .001, .35, rate * 1.1, .2)
            m.put('ricochet2', .05, .5, .2, rate=spang, hp=1700, release=.3).put('splinter', .045, .2, .2, rate=1.2, hp=900)

        @cue(f'shot_delilah_{i}', .95, -3.2, room=.2)
        def _(m, rate=rate, spang=spang):                            # a long rifle: lower, and the canyon gives it back
            m.slam(0, .5).shot('rifle', 0, .8, rate * .96, .7).shot('rifle2', .002, .35, rate, .35)
            m.put('canyon', .12, .8, .26, rate=rate, hp=350, release=.5).put('ricochet', .06, .5, .12, rate=spang, hp=1900, release=.3)

    @cue('gun_up', .5, -7)
    def _(m):                                                        # the big-win salute: a hammer back before it
        m.put('gunshut', 0, .15, .5, rate=1.2, hp=700).put('leather', 0, .3, .3, rate=1.3, hp=600)

    @cue('poster_catch', .45, -5)
    def _(m):                                                        # E5; torn paper into a hand, one coin
        m.put('tear', 0, .16, .4, rate=1.4, hp=1000).put('steel', .01, .42, .6, 76, hp=300, release=.25).put('chip', .012, .1, .35, rate=1.3, hp=1200)

    @cue('coin_in', .5, -5)
    def _(m):                                                        # E5: a silver dollar on the bar, and it stays there
        m.put('woodhit', 0, .1, .4, rate=1.25, hp=260).put('coincount', 0, .2, .5, rate=1.15, hp=1500, release=.1)
        m.put('steel', .002, .45, .55, 76, hp=300, release=.22).put('chip', .004, .1, .3, rate=1.5, hp=1400)

    @cue('cylinder_throw', .62, -4)
    def _(m):                                                        # run up click by click, let go at .42: the plate takes it there
        for i in range(10):
            m.put('tick', .34 * (1 - (1 - i / 10) ** 1.7), .05, .28 + .03 * i, i)
        m.put('whiz', .12, .36, .7, 1).put('gunshut', 0, .12, .4, rate=1.2, hp=500)

    @cue('tally_multiply', 1.2, -2.8)
    def _(m):                                                        # a branding iron stamped down, and a strum
        m.slam(0, .66).put('anvil', .004, .8, .3, rate=.95, hp=700, release=.4)
        m.put('woodhit', 0, .16, .6, rate=.8, hp=140).put('coincount', .02, .3, .25, hp=1300)
        m.strum('steel', (52, 59, 64, 71, 76), .01, .78, .34, gap=.009, release=.4).brass(76, .01, .5, .16)

    @cue('tally_total', 2.0, -2, room=.16)
    def _(m):                                                        # the last stamp: branded with a shot behind it, the chord left open, the pay swept up
        m.shot('revolver2', 0, .5, .92, .5).slam(0, 1).put('timp', 0, 1.6, .4, 40, release=.8).put('cymbal', .01, 1.6, .24, hp=1500, release=.9)
        m.strum('steel', (40, 52, 59, 64, 71, 76, 83), .006, 1.8, .3, gap=.008, release=.5).brass(83, .01, .6, .18).brass(79, .01, .6, .12, .2)
        m.put('coins', .12, .9, .26, rate=1.1, hp=1200, release=.35)

    @cue('bullet_load', .36, -4)
    def _(m):                                                        # a round pushed home, the cylinder turned one click
        m.slam(0, .12)
        m.put('gunshut', 0, .12, .55, rate=1.3, hp=500).put('tick', .075, .06, .5, 2).put('metalhit', .004, .2, .2, rate=2.1, hp=2200, release=.14)

    for step, mult in enumerate((2, 3, 5, 10)):
        @cue(f'cylinder_up_{mult}', 1.5 + .2 * step, -3.2 + .4 * step)
        def _(m, step=step):                                         # shut, spun, and a chord that climbs with the multiplier
            m.slam(0, .35).slam(.33, .58 + .14 * step).put('timp', .33, 1.1, .2 + .06 * step, 40, release=.6)
            m.put('gunshut', 0, .2, .6, rate=.95, hp=300)
            for i in range(9 + 2 * step):
                m.put('tick', .07 + .02 * i + .0016 * i * i, .05, .34, i)
            base = (64, 67, 71, 76)[step]
            m.strum('steel', (base - 12, base - 5, base, base + 7, base + 12), .32, .66 + .15 * step, .3, gap=.018, release=.4)
            m.brass(base + (7 if step < 3 else 0), .34, .5 + .1 * step, .12 + .05 * step)
            if step >= 2:
                m.put('bell', .34, .9, .2 + .08 * step, 88, release=.4).put('anvil', .33, .7, .2, rate=1.2, hp=900, release=.4)

    @cue('second_shot', 1.7, -2.4, room=.2)
    def _(m):                                                        # Delilah fires again and works the lever
        m.slam(0, .8)
        m.shot('rifle', 0, .85, .94, .8).shot('rifle2', .002, .4, 1, .4).put('canyon', .14, .9, .3, hp=350, release=.5)
        m.put('lever', .42, .4, .5, rate=1.1, hp=400, release=.1)

    @cue('holster', .42, -9)
    def _(m):
        m.put('holster', 0, .2, .5, hp=300).put('leather', .05, .34, .4, rate=1.1, hp=400)

    @cue('blow', .9, -11)
    def _(m):                                                        # smoke off the barrel
        m.put('gust', 0, .8, .6, rate=2.2, hp=1100, attack=.12, release=.4)

    @cue('pick_scarlett', .95, -4.8)
    def _(m):
        for i in range(8):
            m.put('tick', .02 * i + .002 * i * i, .05, .34, i)
        m.put('gunshut', .3, .15, .6, hp=400).strum('steel', (64, 71, 76, 79, 83), .31, .62, .3, gap=.012, release=.35).put('clap', .31, .3, .25, hp=700)

    @cue('pick_delilah', 1.1, -4.8)
    def _(m):
        m.put('lever', 0, .36, .6, hp=350).strum('nylon', (52, 59, 64, 67, 71), .32, .76, .34, gap=.045, release=.4).put('keys', .36, .4, .16, rate=1.2, hp=2200)

    @cue('act_scarlett', .5, -6)
    def _(m):                                                        # leather, hammer
        m.put('holster', 0, .18, .5, rate=1.15, hp=350).put('leather', 0, .3, .35, rate=1.3, hp=600).put('gunshut', .2, .14, .6, rate=1.25, hp=600)

    @cue('act_delilah', .5, -6)
    def _(m):
        m.put('saddle', 0, .3, .3, hp=400).put('lever', .1, .32, .65, rate=1.05, hp=400)

    @cue('hostess_win_scarlett', .8, -6)
    def _(m):
        m.run('steel', (71, 76, 79, 83), 0, .06, .5, .36, release=.3).put('clap', .0, .25, .26, hp=700).put('clap2', .24, .25, .26, hp=700)

    @cue('hostess_win_delilah', .9, -6)
    def _(m):
        m.strum('nylon', (59, 64, 67, 71, 76), 0, .85, .34, gap=.04, release=.45).put('keys', .04, .4, .16, rate=1.15, hp=2200)

    @cue('act_h1', .75, -4.8)
    def _(m):                                                        # twin revolvers
        for i in range(7):
            m.put('tick', .03 * i, .05, .3, i, pan=(-1) ** i * .4)
        m.put('gunshut', .24, .14, .6, hp=500).run('steel', (64, 71, 76), .24, .05, .45, .32, release=.25)

    @cue('act_h2', .7, -4.8)
    def _(m):
        m.put('chain', 0, .5, .4, rate=1.2, hp=900).put('metalhit', .1, .4, .3, rate=1.5, hp=1500, release=.25).run('steel', (67, 74, 79), .1, .05, .5, .32, release=.25)

    @cue('act_h3', .7, -5)
    def _(m):
        m.put('cork', 0, .2, .5, hp=300).put('glasshit', .12, .3, .35, rate=1.1, hp=900, release=.2).run('steel', (62, 69, 74), .1, .05, .5, .32, release=.25)

    @cue('act_h4', .7, -5)
    def _(m):
        m.put('boots', 0, .2, .5, hp=180).put('keys', .03, .4, .4, rate=1.25, hp=1800, release=.2).run('steel', (59, 64, 71), .08, .05, .5, .3, release=.25)

    @cue('act_w_scarlett', .8, -4.6)
    def _(m):
        m.shot('revolver3', 0, .4, 1.1, .3).strum('steel', (64, 71, 76, 83), .06, .7, .32, release=.35).brass(83, .06, .4, .12)

    @cue('act_w_delilah', .9, -4.6)
    def _(m):
        m.put('lever', 0, .24, .5, rate=1.2, hp=500).strum('twang', (52, 59, 64, 71), .14, .74, .3, gap=.03, release=.35)

    @cue('act_s', .85, -4.6)
    def _(m):
        m.put('anvil', 0, .7, .4, rate=1.5, hp=1000, release=.35).put('bell', .01, .82, .5, 83, release=.35)

    @cue('act_low', .45, -6.5)
    def _(m):
        m.put('wood', 0, .1, .35, rate=1.1, hp=400).put('nylon', .01, .42, .6, 71, hp=250, release=.2)

    # now and then, far off to one side
    @cue('amb_horse', 1.7, -14, room=.3)
    def _(m):
        m.put('snort', 0, 1, .5, hp=300, lp=4200, release=.3).put('chain', .8, .5, .15, hp=1500, lp=6000).put('step', 1.1, .3, .25, rate=.8, lp=2600)

    @cue('amb_sign', 2.3, -15, room=.3)
    def _(m):                                                        # a board swinging on two hooks
        m.put('gate', 0, 1.1, .5, rate=1.15, hp=500, lp=5000, attack=.08, release=.3).put('hinge', 1.1, .9, .3, rate=1.2, hp=700, lp=5000, attack=.1, release=.3)

    @cue('amb_raven', 1.8, -15, room=.35)
    def _(m):
        m.put('raven', 0, 1.6, .5, hp=500, lp=4200, release=.4)

    @cue('amb_bell', 3.2, -16, room=.35)
    def _(m):
        m.put('bell', 0, 3.1, .5, 64, hp=250, lp=3200, attack=.02, release=1.4)

    @cue('amb_steps', 2.2, -15, room=.3)
    def _(m):                                                        # someone crosses the porch
        for k in range(4):
            m.put('boots', k * .5, .3, .5 - .07 * k, rate=.95 + .03 * (k % 2), hp=180, lp=4200).put('keys', k * .5 + .04, .25, .16 - .03 * k, rate=1.4, hp=2400, lp=8000)

    @cue('amb_gust', 2.8, -15, room=.2)
    def _(m):
        m.put('dust', 0, 1.5, .5, hp=400, lp=5200, attack=.5, release=.6).put('sand', .7, 1.1, .4, rate=.7, hp=600, lp=5600, attack=.4, release=.5)

    @cue('amb_owl', 2.4, -15, room=.35)
    def _(m):
        m.put('owl', 0, 2.2, .5, hp=200, lp=3600, release=.5)

    @cue('amb_bed', 24, -20, True, 0.)
    def _(m):                                                        # wind over flat ground, insects, a fire kept low
        rng = np.random.default_rng(SEED + 9)
        for key, step, seconds, level, hp, lp in (('wind', 2.3, 3.6, .30, 170, 3800), ('insects', 1.9, 3.1, .10, 1500, 8200), ('fire', 1.7, 2.6, .07, 700, 6500)):
            have = len(raw(key)) / SR
            seconds = min(seconds, have * .95)
            step = min(step, seconds * .66)
            for at in np.arange(0, 24, 24 / round(24 / step)):
                m.put(key, at, seconds, level * rng.uniform(.85, 1.15), pan=float(rng.uniform(-.25, .25)), offset=rng.uniform(0, max(0, have - seconds - .02)),
                      hp=hp, lp=lp, attack=seconds * .33, release=seconds * .33)


define()


def start(rows):
    ROWS.update(rows)


def build(name):
    BALANCE.clear()
    if name in MUSIC:
        BALANCE.update(BALANCES[name])
        return name, finish(name, globals()[name](), None, MUSIC[name], .13)
    seconds, peak, loop, room, fn = CUES[name]
    mix = Mix(seconds, loop)
    fn(mix)
    return name, finish(name, mix, peak, room=room)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only')
    args = ap.parse_args()
    for folder in (SOURCE, OUTPUT, WORK):
        folder.mkdir(parents=True, exist_ok=True)
    rows = sources()
    names = args.only.split(',') if args.only else [*MUSIC, *CUES]
    kept = json.loads((SOURCE / 'manifest.json').read_text('utf-8'))['cues'] if args.only else {}
    with ProcessPoolExecutor(min(8, os.cpu_count() or 4), initializer=start, initargs=(rows,)) as pool:
        for name, entry in pool.map(build, names):
            kept[name] = entry
    kept = {name: kept[name] for name in [*MUSIC, *CUES]}
    used = {key for entry in kept.values() for key in entry['sources']}
    for row in rows.values():
        row.pop('render', None)
    credits = [{'output_filename': entry['file'], 'source_id': key, **{k: rows[key][k] for k in ('source_url', 'author', 'license', 'sha256', 'reference')}}
               for entry in kept.values() for key in entry['sources']]
    for file, data in (('manifest.json', {'key': 'E minor', 'sampleRate': SR, 'cues': kept}), ('SOURCES.json', [rows[k] for k in sorted(used)]), ('LICENSES.json', credits)):
        (SOURCE / file).write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', 'utf-8')
    print(f'{len(names)} built, {sum(p.stat().st_size for p in OUTPUT.glob("*.ogg")) / 1e6:.2f} MB in west/')


if __name__ == '__main__':
    sys.exit(main())
