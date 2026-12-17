# -*- coding: utf-8 -*-
"""Tanuki Tally's whole sound, arranged from recordings only (2026-12-05, Stone: 「音效給你這邊做，用音效庫做出符合此款風格的配樂」).

    python design/source/build_tanuki_audio.py

An Edo counting house at night, in G yo (the min'yo pentatonic G A C D E):
  koto      = plucked psaltery (VCSL), the lead and the arpeggios
  shakuhachi= alto recorder sustain (VCSL), breath swells and a little vibrato
  shamisen  = psaltery plucked short + a darbuka slap for the bachi
  taiko     = timpani + bass drum (VCSL); shime = frame drum / darbuka
  hyoshigi  = wood impacts (Kenney, re-pitched and layered)
  kane      = finger cymbals / hand chime (VCSL)
  coins, purse, abacus, hearth, night insects, the firework = Lumina recording recipes (CC0 sources) + Kenney chips
Nothing is an oscillator: every sound is a recording, re-pitched, layered, filtered and placed.

Writes static/assets/audio/tanuki/<name>.(m4a|wav) under the names Sound.svelte plays, the music with
MUSIC_PAD (0.5 s) of its own wrap on both sides (base: 24 bars of 4 at 96 BPM = 60 s; bonus: 24 bars at
126 BPM = 45.714 s; ambience 42 s), and design/source/tanuki_audio/LICENSES.json for every recording used.
"""
from pathlib import Path
import json, subprocess, hashlib, math
import numpy as np
from scipy import signal
from scipy.io import wavfile
import imageio_ffmpeg

SR = 44100
FF = imageio_ffmpeg.get_ffmpeg_exe()
APP = Path(__file__).resolve().parents[2]
SRC = APP / 'design/source/tanuki_audio'
OUT = APP / 'static/assets/audio/tanuki'
MASTERS = Path('D:/stake-tmp/tanuki_audio_masters')  # rebuildable intermediates stay off the repo
OUT.mkdir(parents=True, exist_ok=True)
MASTERS.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(20261205)

# id: (file, base midi or None, source url, author, license)
VCSL = ('https://github.com/sgossner/VCSL', 'Versilian Studios LLC / VCSL contributors', 'CC0-1.0')
KEN = ('https://kenney.nl', 'Kenney (www.kenney.nl)', 'CC0-1.0')
LUM = ('wp/library/sounds/lumina-sfx (recipe render; CC0 recordings, see the render credits)', 'Lumina SFX recipes', 'CC0 recordings / MIT engine')
SOURCES = {
    'koto': ('raw/BowedPsaltery_C4_Main_Pluck_rr1.wav', 60, *VCSL),
    'harp': ('raw/KSHarp_D4_mf1.wav', 62, *VCSL),
    'shaku': ('raw/AltRecorder_Sus_D4_rr1_Main.wav', 62, *VCSL),
    'fue': ('raw/AltRecorder_Stac_D4_rr1_Main.wav', 62, *VCSL),
    'timp': ('raw/Timpani1_Hit_v3_rr3_Sum.wav', None, *VCSL),
    'odaiko': ('raw/BDrumNew_hit_v5_rr1_Sum.wav', None, *VCSL),
    'shime': ('raw/HDrumS_Hit_v3_rr1_Sum.wav', None, *VCSL),
    'dum': ('raw/Darbuka_1_hit_vl2_rr1.wav', None, *VCSL),
    'rim': ('raw/Darbuka_4_hit_vl2_rr1.wav', None, *VCSL),
    'tap': ('raw/Darbuka_5_hit_vl2_rr1.wav', None, *VCSL),
    'kane': ('raw/Fing_Cymb.wav', None, *VCSL),
    'chime': ('raw/sus_C4_r01_main.wav', 60, *VCSL),
    'marimba': ('raw/Marimba_hit_Outrigger_C4_med_01.wav', 60, *VCSL),
    'bass': ('raw/BKCtbss_Pizz_A1_v1_rr1.wav', 33, 'https://github.com/sgossner/VSCO-2-CE', 'Versilian Studios LLC / VSCO-2-CE contributors', 'CC0-1.0'),
    'shaker': ('raw/LShaker_Hit_rr1_Mid.wav', None, *VCSL),
    'cloth': ('raw/0013.mp3', None, 'https://bigsoundbank.com/cloth-s0013.html', 'Joseph SARDIN', 'CC0-1.0'),
    'woodL': ('raw/impactWood_light_000.ogg', None, *KEN),
    'woodM': ('raw/impactWood_medium_002.ogg', None, *KEN),
    'woodH': ('raw/impactWood_heavy_001.ogg', None, *KEN),
    'bell': ('raw/impactBell_heavy_000.ogg', None, *KEN),
    'metal': ('raw/impactMetal_light_001.ogg', None, *KEN),
    'chips': ('raw/chips-collide-2.ogg', None, *KEN),
    'stack': ('raw/chips-stack-1.ogg', None, *KEN),
    'lay': ('raw/chip-lay-1.ogg', None, *KEN),
    'insects': ('lumina/tk-insects.wav', None, *LUM),
    'hearth': ('lumina/tk-hearth.wav', None, *LUM),
    'purse': ('lumina/tk-purse.wav', None, *LUM),
    'coinpile': ('lumina/tk-coinpile.wav', None, *LUM),
    'abacus': ('lumina/tk-countbatch.wav', None, *LUM),
    'deposit': ('lumina/tk-deposit.wav', None, *LUM),
    'coinchime': ('lumina/tk-coinchime.wav', None, *LUM),
    'wipe': ('lumina/tk-wipe.wav', None, *LUM),
    'pouch': ('lumina/tk-pouch.wav', None, *LUM),
    'boom': ('lumina/tk-boom.wav', None, *LUM),
}

# G yo, midi: G3 A3 C4 D4 E4 G4 ...
YO = [0, 2, 5, 7, 9]
def yo(i, base=55):
    o, d = divmod(i, 5)
    return base + 12 * o + YO[d]

cache, used = {}, set()
def raw(key):
    used.add(key)
    if key not in cache:
        b = subprocess.check_output([FF, '-v', 'error', '-i', str(SRC / SOURCES[key][0]), '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-'])
        x = np.frombuffer(b, dtype='<f4').reshape(-1, 2).copy()
        x -= x.mean(0)
        x /= max(np.max(np.abs(x)), 1e-4)
        if key not in ('insects', 'hearth'):
            env = np.max(np.abs(x), 1)
            i = np.flatnonzero(env > 0.02)
            if len(i):
                x = x[max(0, int(i[0]) - 60):]
        cache[key] = x
    return cache[key]

def shift(x, ratio):
    if abs(ratio - 1) < 1e-4:
        return x
    n = int(len(x) / ratio)
    t = np.arange(n) * ratio
    return np.stack([np.interp(t, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)

def take(key, dur, note=None, rate=1.0, offset=0.0, fade=0.03, vib=0.0, swell=0.0, glide=0.0):
    x = raw(key)[int(offset * SR):]
    base = SOURCES[key][1]
    r = rate * (2 ** ((note - base) / 12) if (note is not None and base is not None) else 1)
    if glide or vib:
        # a time-varying rate: a glide (semitones from start to target) and/or vibrato
        n = int(dur * SR)
        tt = np.arange(n) / SR
        semi = (glide * np.maximum(0, 1 - tt / 0.35) if glide else 0) + (vib * np.sin(2 * np.pi * 5.2 * tt) * np.minimum(1, tt / 0.4) if vib else 0)
        inst = r * 2 ** (np.asarray(semi) / 12)
        pos = np.cumsum(np.broadcast_to(inst, (n,)))
        pos = pos[pos < len(x) - 1]
        y = np.stack([np.interp(pos, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
    else:
        y = shift(x[: int(dur * SR * r) + 8], r)
    n = int(dur * SR)
    y = y[:n]
    if len(y) < n:
        y = np.pad(y, ((0, n - len(y)), (0, 0)))
    y = y.copy()
    a = min(int(0.002 * SR), n // 8)
    if swell:
        a = min(int(swell * SR), n // 2)
        y[:a] *= np.linspace(0, 1, a)[:, None] ** 1.5
    elif a:
        y[:a] *= np.linspace(0, 1, a)[:, None]
    f = min(int(fade * SR), n // 2)
    if f:
        y[-f:] *= np.linspace(1, 0, f)[:, None]
    return y

def new(sec):
    return np.zeros((int(round(sec * SR)), 2), np.float64)

def put(mix, key, t, gain, dur, note=None, pan=0.0, wrap=False, **kw):
    y = take(key, dur, note, **kw) * gain
    y[:, 0] *= min(1, 1 - pan)
    y[:, 1] *= min(1, 1 + pan)
    p = int(round(t * SR))
    if wrap:
        L = len(mix)
        idx = (p + np.arange(len(y))) % L
        np.add.at(mix, idx, y)
    else:
        n = min(len(y), len(mix) - p)
        if n > 0:
            mix[p:p + n] += y[:n]

def filt(x, hp=None, lp=None, order=2):
    if hp:
        x = signal.sosfilt(signal.butter(order, hp, fs=SR, btype='highpass', output='sos'), x, axis=0)
    if lp:
        x = signal.sosfilt(signal.butter(order, lp, fs=SR, btype='lowpass', output='sos'), x, axis=0)
    return x

def room(x, amount=0.12, circular=False):
    y = x.copy()
    for sec, g in [(0.029, 0.42), (0.067, 0.3), (0.113, 0.2), (0.181, 0.12), (0.263, 0.07)]:
        d = int(sec * SR)
        if circular:
            y += np.roll(x[:, ::-1], d, 0) * amount * g
        elif d < len(x):
            y[d:] += x[:-d, ::-1] * amount * g
    return y

def presence(x, db=3.0):
    """lift 1.5-5 kHz so a phone speaker carries it"""
    band = filt(x, hp=1500, lp=5000)
    return x + band * (10 ** (db / 20) - 1)

LICENSE_ROWS, METRICS = [], {}
def provenance(fname, keys):
    for k in sorted(keys):
        f, _, url, author, lic = SOURCES[k]
        p = SRC / f
        LICENSE_ROWS.append(dict(output_filename=fname, source_file=f, source_url=url, author=author, license=lic,
                                 sha256=hashlib.sha256(p.read_bytes()).hexdigest()))

def encode(name, x, ext, bitrate='96k'):
    master = MASTERS / f'{name}.wav'
    wavfile.write(master, SR, (np.clip(x, -1, 1) * 32767).astype('<i2'))
    out = OUT / f'{name}.{ext}'
    if ext == 'wav':
        out.write_bytes(master.read_bytes())
    else:
        subprocess.run([FF, '-v', 'error', '-y', '-i', str(master), '-c:a', 'aac', '-b:a', bitrate, '-ar', str(SR), str(out)], check=True)
    return out

def finish(name, x, peak=-3.0, loop=False, ext='m4a', hp=110, lp=14000, wet=0.1, keys=None):
    x = filt(x, hp=hp, lp=lp)
    x = room(x, wet, circular=loop)
    x = presence(x, 2.5)
    x *= 10 ** (peak / 20) / max(np.max(np.abs(x)), 1e-9)
    tp = np.max(np.abs(signal.resample_poly(x, 4, 1, axis=0)))
    if tp > 10 ** (-1.2 / 20):
        x *= 10 ** (-1.2 / 20) / tp
    if not loop:
        n = min(int(0.04 * SR), len(x) // 4)
        x[-n:] *= np.linspace(1, 0, n)[:, None] ** 2
    out = encode(name, x, ext)
    provenance(out.name, keys if keys is not None else used)
    METRICS[name] = dict(seconds=round(len(x) / SR, 3), loop=loop, recordings=sorted(keys if keys is not None else used))
    return x

def cue(fn):
    """decorator: run with a fresh 'used' set"""
    def run():
        used.clear()
        fn()
    run.__name__ = fn.__name__
    return run

# ───────────────────────── interface ─────────────────────────
@cue
def ui():
    x = new(0.06); put(x, 'woodL', 0, 0.8, 0.05, rate=2.2); put(x, 'lay', 0.004, 0.25, 0.05, rate=1.6)
    finish('ui_hover', x, peak=-16, ext='wav', hp=900)
    used.clear()
    # two abacus beads meeting
    x = new(0.14); put(x, 'woodL', 0, 0.9, 0.08, rate=1.8); put(x, 'woodL', 0.045, 0.7, 0.08, rate=2.1); put(x, 'lay', 0.002, 0.3, 0.1, rate=1.3)
    finish('ui_press', x, peak=-10, ext='wav', hp=500)
    used.clear()
    # spin: a hyoshigi clack and the koto's open G
    x = new(0.32); put(x, 'woodM', 0, 0.9, 0.2, rate=1.35); put(x, 'woodM', 0.012, 0.6, 0.2, rate=1.6, pan=0.2)
    put(x, 'koto', 0.02, 0.5, 0.3, note=67); put(x, 'koto', 0.035, 0.32, 0.28, note=74, pan=-0.2)
    finish('ui_press_spin', x, peak=-6, ext='wav', hp=300)

@cue
def reels():
    notes = [yo(5), yo(6), yo(7), yo(8), yo(9)]
    for i, n in enumerate(notes):
        used.clear()
        x = new(0.22)
        put(x, 'woodM', 0, 0.9, 0.16, rate=1.1 + 0.05 * i)
        put(x, 'shime', 0.003, 0.35, 0.18, rate=1.25)
        put(x, 'koto', 0.008, 0.28, 0.2, note=n, pan=(i - 2) * 0.12)
        finish(f'reel_stop_{i + 1}', x, peak=-8, hp=180)

# ───────────────────────── coins, ores, sacks ─────────────────────────
@cue
def coins():
    # coin landing / arriving: a coin on the wooden counter, at G (Sound.svelte climbs the yo scale with rate)
    for tag, r, extra in (('a', 0.9, 'woodL'), ('b', 1.05, 'metal'), ('c', 1.2, 'chime')):
        used.clear()
        x = new(0.3)
        put(x, 'chips', 0, 0.8, 0.22, rate=r)
        put(x, 'coinchime', 0.004, 0.55, 0.26, rate=r * 0.95)
        if extra == 'chime':
            put(x, 'chime', 0.006, 0.35, 0.28, note=79)
        elif extra == 'metal':
            put(x, 'metal', 0.004, 0.3, 0.2, rate=1.8)
        else:
            put(x, 'woodL', 0.0, 0.4, 0.1, rate=1.5)
        finish(f'coin_land_{tag}', x, peak=-9, hp=400)
        used.clear()
        x = new(0.25)
        put(x, 'lay', 0, 0.7, 0.2, rate=r * 1.1)
        put(x, 'koto', 0.01, 0.4, 0.24, note=67 + {'a': 0, 'b': 5, 'c': 12}[tag])
        finish(f'coin_in_{tag}', x, peak=-10, hp=400)
    used.clear()
    x = new(0.3); put(x, 'stack', 0, 0.8, 0.28, rate=1.1); put(x, 'woodL', 0, 0.3, 0.1, rate=1.2)
    finish('coin_drop', x, peak=-10, hp=300)
    used.clear()
    x = new(1.0)
    for i in range(5):
        put(x, 'koto', i * 0.06, 0.42, 0.5, note=yo(5 + i))
    put(x, 'chime', 0.3, 0.45, 0.7, note=79); put(x, 'coinchime', 0.28, 0.5, 0.4, rate=1.2)
    finish('coin_upgrade', x, peak=-6)

@cue
def ores():
    x = new(0.28); put(x, 'coinchime', 0, 0.8, 0.25); put(x, 'woodL', 0, 0.45, 0.12, rate=1.3); put(x, 'koto', 0.005, 0.3, 0.25, note=74)
    finish('ore_land', x, peak=-9, hp=350)
    used.clear()
    # the turn: abacus beads run, the koto runs up the scale
    x = new(0.75); put(x, 'abacus', 0, 0.5, 0.6, rate=1.15)
    for i in range(6):
        put(x, 'koto', 0.05 + i * 0.07, 0.36, 0.4, note=yo(4 + i), pan=-0.3 + i * 0.12)
    finish('ore_flip', x, peak=-8)
    used.clear()
    x = new(1.09); put(x, 'coinpile', 0, 0.55, 0.9); put(x, 'koto', 0.02, 0.45, 0.6, note=67); put(x, 'koto', 0.18, 0.45, 0.6, note=72); put(x, 'koto', 0.34, 0.45, 0.7, note=79)
    put(x, 'kane', 0.34, 0.25, 0.7)
    finish('ore_prize', x, peak=-6)

@cue
def sacks():
    x = new(0.52); put(x, 'pouch', 0, 0.6, 0.4); put(x, 'dum', 0, 0.55, 0.3); put(x, 'koto', 0.01, 0.45, 0.45, note=55); put(x, 'chips', 0.04, 0.35, 0.2, rate=0.9)
    finish('sack_land', x, peak=-7, hp=140)
    used.clear()
    x = new(1.6); put(x, 'pouch', 0, 0.6, 0.5); put(x, 'timp', 0, 0.5, 0.9); put(x, 'koto', 0.01, 0.45, 0.8, note=55); put(x, 'koto', 0.12, 0.4, 0.8, note=62)
    put(x, 'chime', 0.2, 0.45, 1.2, note=79); put(x, 'coinpile', 0.05, 0.35, 0.9)
    finish('sack_land_bonus', x, peak=-5, hp=120)
    used.clear()
    # the pouch's forecast: a shake and a rising koto tremolo
    x = new(1.0); put(x, 'pouch', 0, 0.55, 0.6, rate=1.1)
    for k in range(14):
        put(x, 'koto', k * 0.06, 0.18 + 0.02 * k, 0.2, note=yo(5 + k // 3))
    finish('sack_forecast', x, peak=-8)
    used.clear()
    x = new(0.7); put(x, 'cloth', 0, 0.6, 0.5, offset=0.1, rate=1.3); put(x, 'chips', 0.18, 0.5, 0.3); put(x, 'koto', 0.2, 0.35, 0.45, note=74)
    finish('sack_cinch', x, peak=-9)
    used.clear()
    x = new(0.6); put(x, 'purse', 0, 0.7, 0.58, rate=1.05); put(x, 'koto', 0.08, 0.3, 0.45, note=79)
    finish('sack_collect', x, peak=-8)

# ───────────────────────── the fireworks (scatter) ─────────────────────────
def whistle(x, t, dur, g=0.25, start=74, rise=12):
    """a hanabi's whistle up: shakuhachi glide from `start` up `rise` semitones"""
    put(x, 'shaku', t, g, dur, note=start + rise, glide=-rise, fade=0.06)

def crackle(x, t, dur, g=0.35, rate=2.6):
    seg = take('hearth', dur, rate=rate, offset=rng.uniform(0.5, 4.0), fade=dur * 0.5) * g
    seg = filt(seg, hp=2200)
    p = int(t * SR)
    n = min(len(seg), len(x) - p)
    x[p:p + n] += seg[:n]

@cue
def fireworks():
    for i, (d, n) in enumerate([(0.9, 79), (1.0, 84), (1.3, 86)]):
        used.clear()
        x = new(d)
        put(x, 'timp', 0, 0.45 + 0.1 * i, 0.6); put(x, 'woodM', 0, 0.5, 0.15, rate=1.2)
        put(x, 'kane', 0.01, 0.35, d - 0.05); put(x, 'chime', 0.02, 0.4, d - 0.05, note=n)
        crackle(x, 0.05, d - 0.1, 0.25 + 0.08 * i)
        finish(f'dynamite_land_{i + 1}', x, peak=-6 + i, hp=120)
    used.clear()
    x = new(1.3); crackle(x, 0, 1.3, 0.6, rate=2.2); put(x, 'woodL', 0, 0.4, 0.1, rate=1.6)
    finish('fuse_light', x, peak=-10, hp=600)
    used.clear()
    # the two-firework tease bed: a soft taiko roll and koto tremolo on D, seamless 2.0 s
    x = new(2.0)
    for k in range(16):
        put(x, 'shime', k * 0.125, 0.18 + 0.1 * (k % 4 == 0), 0.2, wrap=True)
    for k in range(16):
        put(x, 'koto', k * 0.125, 0.16, 0.18, note=62 if k % 2 == 0 else 67, wrap=True)
    put(x, 'shaku', 0, 0.12, 2.0, note=74, swell=0.3, vib=0.25, wrap=True)
    finish('tease_loop', x, peak=-12, loop=True, wet=0.06)
    used.clear()
    x = new(0.84); whistle(x, 0, 0.8, 0.3, 79, 9); crackle(x, 0, 0.8, 0.25, rate=3)
    finish('spark_fly', x, peak=-10, hp=500)
    used.clear()
    x = new(1.5); put(x, 'boom', 0, 0.7, 1.0); put(x, 'timp', 0, 0.4, 0.8); crackle(x, 0.08, 1.3, 0.5)
    put(x, 'chime', 0.05, 0.4, 1.3, note=91)
    finish('spark_hit', x, peak=-5, hp=150)
    used.clear()
    # the BONUS's big firework: whistle, boom, crackling chrysanthemum, a kane shimmer
    x = new(2.0); whistle(x, 0, 0.5, 0.25, 74, 14); put(x, 'boom', 0.45, 0.85, 1.4); put(x, 'odaiko', 0.45, 0.6, 0.7); put(x, 'timp', 0.45, 0.5, 1.2)
    crackle(x, 0.55, 1.4, 0.6); put(x, 'kane', 0.5, 0.3, 1.4); put(x, 'chime', 0.55, 0.35, 1.4, note=86)
    finish('rock_blast', x, peak=-3, hp=90)
    used.clear()
    x = new(3.17)
    for t, g in ((0, 0.8), (0.28, 0.7), (0.56, 0.9)):
        put(x, 'odaiko', t, g, 0.7); put(x, 'timp', t, g * 0.6, 0.9)
    put(x, 'woodM', 0.84, 0.8, 0.2, rate=1.3); put(x, 'woodM', 0.95, 0.8, 0.2, rate=1.3)
    put(x, 'shaku', 1.0, 0.4, 2.0, note=74, glide=-2, swell=0.15, vib=0.3)
    for i in range(8):
        put(x, 'koto', 1.05 + i * 0.05, 0.35, 0.9, note=yo(5 + i))
    put(x, 'kane', 1.5, 0.35, 1.6); put(x, 'chime', 1.5, 0.4, 1.6, note=79)
    finish('bonus_trigger', x, peak=-3)

@cue
def flights():
    x = new(0.85); put(x, 'cloth', 0, 0.6, 0.6, offset=0.15, rate=1.5)
    for i in range(4):
        put(x, 'chime', 0.12 + i * 0.09, 0.3, 0.5, note=yo(8 + i))
    finish('key_fly', x, peak=-9, hp=400)
    used.clear()
    x = new(0.9)
    for i, n in enumerate([67, 72, 74]):
        put(x, 'koto', i * 0.11, 0.5, 0.6, note=n)
    put(x, 'lay', 0.22, 0.3, 0.2, rate=1.2)
    finish('line_win', x, peak=-8)

# ───────────────────────── transitions and panels ─────────────────────────
@cue
def transitions():
    # into the BONUS: the noren swishes, the kabuki tsuke clacks accelerate over a taiko roll, then the kane
    x = new(6.5)
    put(x, 'wipe', 0, 0.6, 0.5, rate=0.8); put(x, 'cloth', 0.05, 0.5, 1.2, offset=0.1)
    t, gap = 0.6, 0.42
    while t < 4.6:
        put(x, 'woodH', t, 0.75, 0.15, rate=1.4); gap = max(0.07, gap * 0.85); t += gap
    for k in range(48):
        tt = 2.2 + k * 0.05
        put(x, 'shime', tt, 0.12 + 0.012 * k, 0.15)
    put(x, 'odaiko', 4.7, 0.9, 1.0); put(x, 'timp', 4.7, 0.7, 1.4); put(x, 'woodH', 4.7, 0.9, 0.2, rate=1.2)
    put(x, 'kane', 4.75, 0.45, 1.7); put(x, 'chime', 4.78, 0.45, 1.7, note=79)
    put(x, 'shaku', 4.8, 0.32, 1.65, note=74, glide=-3, swell=0.1, vib=0.3)
    finish('transition_in', x, peak=-3)
    used.clear()
    x = new(3.77); put(x, 'wipe', 0, 0.6, 0.5, rate=0.7); put(x, 'cloth', 0, 0.45, 1.0, offset=0.1)
    for i in range(7):
        put(x, 'koto', 0.3 + i * 0.12, 0.42, 0.9, note=yo(11 - i))
    put(x, 'chime', 1.25, 0.4, 2.3, note=67); put(x, 'woodM', 1.2, 0.6, 0.2, rate=1.3)
    finish('transition_out', x, peak=-5)

def fanfare(x, t0, notes, step=0.17, inst='koto', g=0.45, hold=0.7):
    for i, n in enumerate(notes):
        put(x, inst, t0 + i * step, g, hold, note=n)

@cue
def panels():
    x = new(3.86)
    put(x, 'odaiko', 0, 0.8, 0.8); put(x, 'woodH', 0, 0.7, 0.2, rate=1.3)
    fanfare(x, 0.1, [67, 69, 72, 74, 76, 79], 0.15)
    put(x, 'shaku', 0.5, 0.35, 2.4, note=79, glide=-2, swell=0.2, vib=0.3)
    put(x, 'kane', 1.1, 0.35, 2.2); put(x, 'chime', 1.1, 0.4, 2.4, note=79)
    for t in (1.6, 1.9, 2.2):
        put(x, 'odaiko', t, 0.55, 0.6)
    finish('panel_bonus_in', x, peak=-3)
    used.clear()
    x = new(3.53)
    put(x, 'timp', 0, 0.7, 1.0); fanfare(x, 0.05, [79, 76, 74, 72, 74, 79, 84], 0.14)
    put(x, 'coinpile', 0.2, 0.45, 1.0); put(x, 'kane', 0.95, 0.35, 2.3); put(x, 'chime', 1.0, 0.4, 2.4, note=74)
    put(x, 'harp', 0.95, 0.35, 2.4, note=67); put(x, 'harp', 1.0, 0.3, 2.4, note=71 + 1)
    finish('panel_settle_in', x, peak=-3)
    used.clear()
    # waiting under the panel: a koto ostinato and shime, seamless 2.11 s (one bar at ~113.7 BPM)
    L = 2.11; beat = L / 4
    x = new(L)
    for k in range(8):
        put(x, 'koto', k * beat / 2, 0.22, 0.4, note=[67, 74, 72, 74, 69, 74, 72, 74][k], wrap=True)
    for k in range(4):
        put(x, 'shime', k * beat, 0.2 if k % 2 == 0 else 0.12, 0.2, wrap=True)
    put(x, 'bass', 0, 0.35, beat * 1.8, note=43, wrap=True); put(x, 'bass', 2 * beat, 0.3, beat * 1.8, note=38, wrap=True)
    finish('panel_loop', x, peak=-12, loop=True, wet=0.06)
    used.clear()
    x = new(0.59); put(x, 'wipe', 0, 0.6, 0.45); put(x, 'woodM', 0.02, 0.6, 0.18, rate=1.4)
    finish('panel_out', x, peak=-9)
    used.clear()
    x = new(1.46); put(x, 'kane', 0, 0.45, 1.4); put(x, 'chime', 0, 0.45, 1.4, note=79)
    for n in (55, 62, 67, 74):
        put(x, 'harp', 0.02, 0.28, 1.4, note=n)
    finish('bonus_end_flash', x, peak=-5)

# ───────────────────────── the BONUS floor ─────────────────────────
@cue
def bonus_floor():
    # 小狸 lands on a column: a soft hop and two koto notes; collects with the abacus
    x = new(1.6); put(x, 'dum', 0, 0.55, 0.3); put(x, 'woodL', 0.02, 0.5, 0.12, rate=1.2)
    put(x, 'koto', 0.05, 0.42, 0.6, note=67); put(x, 'koto', 0.2, 0.4, 0.8, note=74)
    finish('teller_land', x, peak=-7)
    used.clear()
    x = new(1.5); put(x, 'abacus', 0, 0.55, 0.7); put(x, 'purse', 0.45, 0.55, 0.9)
    for i in range(3):
        put(x, 'koto', 0.5 + i * 0.1, 0.38, 0.6, note=yo(7 + i))
    finish('teller_collect', x, peak=-6)
    used.clear()
    x = new(0.38); put(x, 'woodM', 0, 0.8, 0.2, rate=0.95); put(x, 'koto', 0.01, 0.35, 0.35, note=55)
    finish('upper_stop', x, peak=-9, hp=150)
    for tag, notes in (('key', [74, 79, 84]), ('sack', [67, 74, 79]), ('teller', [72, 76, 79])):
        used.clear()
        x = new(1.0)
        for i, n in enumerate(notes):
            put(x, 'chime', i * 0.09, 0.38, 0.75, note=n)
            put(x, 'koto', i * 0.09, 0.3, 0.6, note=n - 12)
        if tag == 'sack':
            put(x, 'pouch', 0, 0.35, 0.4)
        if tag == 'key':
            put(x, 'metal', 0.02, 0.3, 0.2, rate=1.6)
        finish(f'upper_good_{tag}', x, peak=-7)
    used.clear()
    x = new(1.55); put(x, 'cloth', 0, 0.55, 1.0, offset=0.1, rate=1.2); put(x, 'wipe', 0.1, 0.4, 0.5, rate=0.9)
    put(x, 'koto', 0.3, 0.3, 0.9, note=62)
    finish('upper_out', x, peak=-10)
    used.clear()
    # the 千両箱: a heavy wooden lid and coins
    x = new(1.0); put(x, 'woodH', 0, 0.8, 0.3, rate=0.8); put(x, 'woodM', 0.1, 0.5, 0.2, rate=0.9); put(x, 'coinpile', 0.12, 0.5, 0.8)
    put(x, 'chime', 0.15, 0.35, 0.8, note=79)
    finish('vault_open', x, peak=-6, hp=120)
    used.clear()
    x = new(1.0); put(x, 'coinpile', 0, 0.6, 0.9); put(x, 'purse', 0.1, 0.4, 0.8)
    fanfare(x, 0.05, [74, 79, 84], 0.09, 'chime', 0.35, 0.7)
    finish('vault_collect', x, peak=-6)

# ───────────────────────── the big win ─────────────────────────
@cue
def big_win():
    lens = {2: 3.09, 3: 3.09, 4: 3.09, 5: 3.34}
    for lv in (2, 3, 4, 5):
        used.clear()
        x = new(lens[lv])
        put(x, 'odaiko', 0, 0.8, 0.8); put(x, 'timp', 0, 0.6, 1.2); put(x, 'woodH', 0, 0.7, 0.2, rate=1.25)
        fanfare(x, 0.08, [67, 72, 74, 79][: 2 + min(2, lv - 1)] + ([84, 86] if lv >= 4 else []), 0.13)
        put(x, 'shaku', 0.35, 0.28 + 0.03 * lv, lens[lv] - 0.5, note=74 + (5 if lv >= 4 else 0), glide=-2, swell=0.18, vib=0.3)
        put(x, 'kane', 0.4, 0.3, lens[lv] - 0.5); put(x, 'chime', 0.45, 0.35, lens[lv] - 0.5, note=79 + (5 if lv >= 3 else 0))
        if lv >= 3:
            for t in (0.9, 1.15, 1.4):
                put(x, 'odaiko', t, 0.55, 0.5)
        if lv >= 4:
            put(x, 'coinpile', 0.3, 0.45, 1.0); put(x, 'boom', 0.0, 0.25, 0.9)
        if lv == 5:
            crackle(x, 0.5, 2.2, 0.45)
        finish(f'win_start_{lv}', x, peak=-3 + 0.4 * (lv - 2))
    # the counting beds: festival ostinato, seamless (2 bars at 138 BPM = 3.48 s; 4 bars = 6.96 s)
    for lv, L in ((2, 3.48), (3, 3.48), (4, 6.96), (5, 6.96)):
        used.clear()
        beat = 3.48 / 8
        x = new(L)
        bars = int(round(L / (4 * beat)))
        pat = [67, 74, 72, 74, 69, 74, 72, 74]
        for b in range(bars):
            t0 = b * 4 * beat
            root = [43, 48, 50, 43][b % 4] if lv >= 4 else [43, 48][b % 2]
            put(x, 'bass', t0, 0.4, beat * 1.8, note=root, wrap=True)
            put(x, 'bass', t0 + 2 * beat, 0.32, beat * 1.8, note=root + 7, wrap=True)
            for k in range(8):
                put(x, 'koto', t0 + k * beat / 2, 0.2 + 0.02 * lv, 0.35, note=pat[k] + (12 if lv == 5 and k % 2 else 0), wrap=True)
            for k in range(4):
                put(x, 'shime', t0 + k * beat, 0.25 if k % 2 == 0 else 0.15, 0.2, wrap=True)
                put(x, 'kane', t0 + (k + 0.5) * beat, 0.06 + 0.02 * (lv - 2), 0.15, wrap=True)
            if lv >= 3:
                put(x, 'odaiko', t0, 0.35, 0.5, wrap=True)
            put(x, 'chips', t0 + 3.5 * beat, 0.18, 0.2, rate=1.1, wrap=True)
        finish(f'win_loop_{lv}', x, peak=-11 + 0.6 * (lv - 2), loop=True, wet=0.06)
    used.clear()
    x = new(2.61); put(x, 'odaiko', 0, 0.85, 0.9); put(x, 'timp', 0, 0.6, 1.4); put(x, 'woodH', 0, 0.8, 0.2, rate=1.2)
    for n in (55, 62, 67, 74, 79):
        put(x, 'harp', 0.01, 0.3, 2.4, note=n)
    put(x, 'kane', 0.02, 0.4, 2.4); put(x, 'chime', 0.02, 0.45, 2.4, note=79); put(x, 'coinpile', 0.05, 0.4, 1.2)
    finish('win_end', x, peak=-3)
    used.clear()
    x = new(2.0); put(x, 'boom', 0, 0.7, 1.4); put(x, 'odaiko', 0, 0.9, 0.9); put(x, 'timp', 0, 0.7, 1.6)
    fanfare(x, 0.05, [79, 84, 86, 91], 0.08, 'chime', 0.4, 1.5)
    crackle(x, 0.1, 1.8, 0.55); put(x, 'kane', 0.05, 0.45, 1.8)
    finish('max_win', x, peak=-2)

# ───────────────────────── music ─────────────────────────
MUSIC_PAD = 0.5

def write_music(name, loopmix, lufs=-18.0):
    L = len(loopmix)
    p = int(MUSIC_PAD * SR)
    x = filt(loopmix, hp=45, lp=15000)
    x = room(x, 0.16, circular=True)
    full = np.concatenate([x[-p:], x, x[:p]])
    master = MASTERS / f'{name}.wav'
    full *= 0.5 / max(np.max(np.abs(full)), 1e-9)
    wavfile.write(master, SR, (full * 32767).astype('<i2'))
    log = subprocess.run([FF, '-hide_banner', '-i', str(master), '-af', f'loudnorm=I={lufs}:TP=-1.5:print_format=json', '-f', 'null', '-'],
                         capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
    d = json.loads(log[log.rfind('{'):log.rfind('}') + 1])
    gain = min(lufs - float(d['input_i']), -1.5 - float(d['input_tp']))
    out = OUT / f'{name}.m4a'
    subprocess.run([FF, '-v', 'error', '-y', '-i', str(master), '-af', f'volume={gain}dB', '-c:a', 'aac', '-b:a', '96k', '-ar', str(SR), str(out)], check=True)
    provenance(out.name, used)
    METRICS[name] = dict(seconds=round(len(full) / SR, 3), loop_seconds=round(L / SR, 4), pad=MUSIC_PAD, recordings=sorted(used))

# eight-bar melody in G yo (scale degrees of yo(), None = rest), two-beat cells
MEL_A = [7, None, 8, 7, 5, None, 6, 5, 4, None, 5, 7, 8, None, None, None,
         9, 8, 7, None, 8, 7, 5, None, 4, 5, 3, None, 2, None, None, None]
MEL_B = [10, None, 9, 8, 7, None, 9, 10, 12, None, 10, 9, 8, None, None, None,
         7, 8, 9, None, 8, 7, 6, None, 5, 4, 5, None, 5, None, None, None]
ROOTS = [43, 43, 48, 48, 50, 50, 43, 43]  # G G C C D D G G (per bar, 8-bar cycle)

@cue
def bgm_base():
    """the night street: 96 BPM, 24 bars (60 s). koto arpeggios, shakuhachi phrases, pizz bass, soft shime, a hyoshigi now and then"""
    bpm, bars = 96, 24
    beat = 60 / bpm
    x = new(bars * 4 * beat)
    arp = [0, 7, 12, 14, 12, 7, 16, 12]  # from the bar's root: root, 5th, octave, 9th(A), ...
    for bar in range(bars):
        t0 = bar * 4 * beat
        root = ROOTS[bar % 8]
        section = (bar // 8) % 3  # A, B, A'
        put(x, 'bass', t0, 0.42, beat * 1.9, note=root - 12 + 12, wrap=True)
        put(x, 'bass', t0 + 2 * beat, 0.3, beat * 1.6, note=root + 7, wrap=True)
        for k in range(8):
            g = 0.15 if section != 1 else 0.12
            put(x, 'koto', t0 + k * beat / 2 + (0.012 if k % 2 else 0), g, beat * 0.9, note=root + 12 + arp[k], pan=-0.25 + 0.06 * k, wrap=True)
        put(x, 'shime', t0, 0.14, 0.25, wrap=True)
        put(x, 'shime', t0 + 2.5 * beat, 0.08, 0.2, wrap=True)
        put(x, 'tap', t0 + 3 * beat, 0.07, 0.15, wrap=True)
        if bar % 4 == 3:
            put(x, 'woodH', t0 + 3 * beat, 0.16, 0.15, rate=1.4, pan=0.3, wrap=True)
            put(x, 'woodH', t0 + 3.5 * beat, 0.16, 0.15, rate=1.4, pan=0.3, wrap=True)
        if bar % 8 == 0:
            put(x, 'kane', t0, 0.07, 2.0, wrap=True)
        # shakuhachi on the A sections, the harp (koto's upper strings) carries B
        mel = MEL_A if section != 1 else MEL_B
        for c in range(4):
            deg = mel[(bar % 8) * 4 + c]
            if deg is None:
                continue
            nxt = 1
            while c + nxt < 4 and mel[(bar % 8) * 4 + c + nxt] is None:
                nxt += 1
            dur = nxt * beat * 0.98
            if section == 1:
                put(x, 'harp', t0 + c * beat, 0.24, dur + 0.4, note=yo(deg), pan=0.15, wrap=True)
            else:
                put(x, 'shaku', t0 + c * beat, 0.2, dur, note=yo(deg) + 12, glide=-1 if c == 0 else 0, swell=0.08, vib=0.22, fade=0.12, pan=0.1, wrap=True)
    write_music('bgm_base', x, lufs=-18)

@cue
def bgm_bonus():
    """the counting-house festival: 126 BPM, 24 bars (45.714 s). taiko don-doko, shime eighths, chanchiki, shamisen riff, fue melody"""
    bpm, bars = 126, 24
    beat = 60 / bpm
    x = new(bars * 4 * beat)
    riff = [0, 12, 7, 12, 10, 12, 7, 5]
    for bar in range(bars):
        t0 = bar * 4 * beat
        root = ROOTS[bar % 8]
        put(x, 'odaiko', t0, 0.45, 0.5, wrap=True); put(x, 'timp', t0, 0.25, 0.6, wrap=True)
        put(x, 'odaiko', t0 + 2 * beat, 0.35, 0.5, wrap=True)
        put(x, 'odaiko', t0 + 2.5 * beat, 0.25, 0.4, wrap=True)
        for k in range(8):
            put(x, 'dum' if k % 2 == 0 else 'rim', t0 + k * beat / 2, 0.12 if k % 2 == 0 else 0.08, 0.15, pan=0.2, wrap=True)
        for k in range(4):
            put(x, 'kane', t0 + (k + 0.5) * beat, 0.05, 0.12, pan=-0.3, wrap=True)
        put(x, 'bass', t0, 0.38, beat * 0.9, note=root, wrap=True)
        put(x, 'bass', t0 + 1.5 * beat, 0.3, beat * 0.9, note=root + 7, wrap=True)
        put(x, 'bass', t0 + 2 * beat, 0.34, beat * 0.9, note=root, wrap=True)
        # shamisen: short koto plucks with the bachi's slap
        for k in range(8):
            n = root + 24 + riff[k] - 12
            put(x, 'koto', t0 + k * beat / 2, 0.15, beat * 0.4, note=n, pan=-0.2, wrap=True)
            if k % 2 == 0:
                put(x, 'tap', t0 + k * beat / 2, 0.05, 0.08, pan=-0.2, wrap=True)
        if bar % 4 == 3:
            for k in (3, 3.5):
                put(x, 'woodH', t0 + k * beat, 0.2, 0.15, rate=1.4, pan=0.35, wrap=True)
        mel = MEL_A if (bar // 8) % 2 == 0 else MEL_B
        for c in range(4):
            deg = mel[(bar % 8) * 4 + c]
            if deg is None:
                continue
            put(x, 'fue', t0 + c * beat, 0.2, beat * 0.95, note=yo(deg) + 12, pan=0.15, wrap=True)
            put(x, 'harp', t0 + c * beat, 0.1, beat * 1.4, note=yo(deg), pan=0.15, wrap=True)
    write_music('bgm_bonus', x, lufs=-17)

def amb(name, layers, lufs=-38.0):
    L = 42.0
    x = new(L)
    for fn in layers:
        fn(x)
    p = int(MUSIC_PAD * SR)
    x = filt(x, hp=120, lp=12000)
    full = np.concatenate([x[-p:], x, x[:p]])
    master = MASTERS / f'{name}.wav'
    full *= 0.5 / max(np.max(np.abs(full)), 1e-9)
    wavfile.write(master, SR, (full * 32767).astype('<i2'))
    log = subprocess.run([FF, '-hide_banner', '-i', str(master), '-af', f'loudnorm=I={lufs}:TP=-6:print_format=json', '-f', 'null', '-'],
                         capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
    d = json.loads(log[log.rfind('{'):log.rfind('}') + 1])
    out = OUT / f'{name}.m4a'
    subprocess.run([FF, '-v', 'error', '-y', '-i', str(master), '-af', f'volume={lufs - float(d["input_i"])}dB', '-c:a', 'aac', '-b:a', '48k', '-ar', str(SR), str(out)], check=True)
    provenance(out.name, used)
    METRICS[name] = dict(seconds=round(len(full) / SR, 3), loop_seconds=L, pad=MUSIC_PAD, recordings=sorted(used))

def bed(key, gain, seg=7.0, rate=1.0, hp=None):
    """a continuous bed from overlapping windowed slices of one recording, wrapped seamlessly"""
    def f(x):
        src = raw(key)
        n = int(seg * SR)
        hop = n // 2
        w = np.hanning(n)[:, None]
        for s in range(0, len(x), hop):
            off = rng.uniform(0, max(0.1, len(src) / SR / rate - seg - 0.1))
            y = take(key, seg, rate=rate, offset=off, fade=0) * w * gain
            if hp:
                y = filt(y, hp=hp)
            idx = (s + np.arange(n)) % len(x)
            np.add.at(x, idx, y)
    return f

def scatter(key, gain, every, rate=1.0, dur=0.3, pan=0.5):
    def f(x):
        t = rng.uniform(0, every)
        while t < len(x) / SR:
            put(x, key, t, gain * rng.uniform(0.6, 1.0), dur, rate=rate * rng.uniform(0.92, 1.08), pan=rng.uniform(-pan, pan), wrap=True)
            t += every * rng.uniform(0.6, 1.4)
    return f

@cue
def ambience():
    amb('amb_street', [bed('insects', 0.8), scatter('woodL', 0.05, 9.0, rate=1.3, dur=0.12)], lufs=-36)
    used.clear()
    amb('amb_house', [bed('hearth', 0.7), bed('insects', 0.18), scatter('abacus', 0.05, 7.0, dur=0.4)], lufs=-37)

def main():
    for f in (ui, reels, coins, ores, sacks, fireworks, flights, transitions, panels, bonus_floor, big_win, bgm_base, bgm_bonus, ambience):
        f()
        print('built', f.__name__, flush=True)
    (SRC / 'LICENSES.json').write_text(json.dumps(LICENSE_ROWS, ensure_ascii=False, indent=1), encoding='utf-8')
    (SRC / 'ARRANGEMENT.json').write_text(json.dumps(dict(
        theme='Edo counting house at night', key='G yo (G A C D E)',
        policy='original arrangement from recordings only (VCSL / VSCO-2-CE CC0, Kenney CC0, bigsoundbank CC0, Lumina recipe renders of CC0 recordings); no oscillators',
        tempos=dict(base=96, bonus=126), files=METRICS), ensure_ascii=False, indent=1), encoding='utf-8')
    total = sum(p.stat().st_size for p in OUT.iterdir())
    print(len(METRICS), 'files,', round(total / 1e6, 2), 'MB ->', OUT)

if __name__ == '__main__':
    main()
