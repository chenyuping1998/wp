"""Volt Monster audio, version 2: built from RECORDINGS, not oscillators.

Version 1 (build_volt_audio.py) synthesised everything: FM "glass" notes, sine organ, filtered noise, and the monster's
voice from a glottal pulse train through formant filters. A reviewer heard the result as generated. The fix is at the
source: every pitched or struck sound here starts from a microphone recording of a real instrument or object.

Sources (all CC0, already in the repo with their licence pages: design/source/mummy_audio/, fetched for Mummy Mayhem):
  VCSL (Versilian Community Sample Library): plucked psaltery, alto recorder (staccato and sustained), timpani,
    frame drum, darbuka (five strokes), tambourine, shaker, finger cymbal
  BigSoundBank (Joseph Sardin): falling stones, a blade scraped on stone, cloth, four cat calls
What is still computed: the mains hum and motor tone under the machines (that is what a transformer and a motor are),
the sparse impulse crackle inside an arc, a sub-octave sine under the bass, and the room (a convolution reverb).

The monster's voice is the cat calls slowed 2-3x: a real larynx, pitched down, the way creature voices are made.

Rebuild: python design/build_volt_audio_v2.py            (about 1 minute)
"""
from pathlib import Path
from fractions import Fraction
from functools import lru_cache
import hashlib, json, math, sys
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, resample_poly, fftconvolve
import pyloudnorm as pyln

D = Path(__file__).resolve().parent; APP = D.parent
RAW = D / 'source/mummy_audio/raw'
OUT = APP / 'static/assets/audio/volt'; SRC = D / 'source/volt_audio'; MASTERS = SRC / 'masters'
for p in (OUT, SRC, MASTERS): p.mkdir(parents=True, exist_ok=True)
SR = 44100
RNG = np.random.default_rng(13112026)
REPORT, SFX, USED = [], {}, {}

# ───────────────────────────── recordings ─────────────────────────────
def _load(key):
    a, sr = sf.read(RAW / f'{key}.wav', dtype='float64', always_2d=True); a = a.mean(axis=1)
    if sr != SR: a = resample_poly(a, SR, sr)
    a -= a.mean()
    active = np.flatnonzero(np.abs(a) > max(np.abs(a).max() * .02, 1e-5))
    a = a[max(0, active[0] - 60):min(len(a), active[-1] + 2500)]
    return a / max(np.abs(a).max(), 1e-9)

def band(x, lo=None, hi=None, order=2, zero_phase=False):
    if lo and hi: sos = butter(order, [lo, hi], btype='bandpass', fs=SR, output='sos')
    elif lo: sos = butter(order, lo, btype='highpass', fs=SR, output='sos')
    else: sos = butter(order, hi, btype='lowpass', fs=SR, output='sos')
    return (sosfiltfilt if zero_phase else sosfilt)(sos, x, axis=0)

BANK = {k: _load(k) for k in ['pluck', 'flute', 'flute_long', 'timp', 'frame', 'dum', 'tek', 'slap', 'rim', 'tap', 'riq', 'shaker', 'zill',
                              'stone', 'stone_scrape', 'cloth', 'cat_wave', 'cat_cheer', 'cat_laugh', 'cat_disappoint']}
# the finger-cymbal take carries mains hum (60/120 Hz); its ring lives above 2 kHz
BANK['zill'] = band(BANK['zill'], 1400, None, 4, True); BANK['zill'] /= np.abs(BANK['zill']).max()
# measured fundamentals (FFT of the first second), as MIDI notes
ROOT = {'pluck': 72.0, 'flute': 74.0, 'flute_long': 74.0, 'zill': 103.2, 'timp': 41.5, 'dum': 50.0, 'frame': 57.0}

def _stone_hits():
    """The stone take is half a minute of separate impacts; cut out the strongest ones."""
    a = BANK['stone']; hop = 512
    e = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a) - hop, hop)])
    hits, order = [], np.argsort(e)[::-1]
    for i in order:
        if all(abs(i - j) > SR * .9 / hop for j in hits): hits.append(i)
        if len(hits) == 6: break
    out = []
    for i in sorted(hits):
        s = max(0, i * hop - 900); seg = a[s:s + int(SR * .9)].copy()
        out.append(seg / max(np.abs(seg).max(), 1e-9))
    return out
STONES = _stone_hits()

def hz(n): return 440 * 2 ** ((n - 69) / 12)
def t(d): return np.arange(round(d * SR), dtype=np.float64) / SR
def fade(x, head=.003, tail=.04):
    x = np.array(x, dtype=np.float64, copy=True); shape = (-1,) + (1,) * (x.ndim - 1)
    a = min(len(x), max(1, round(head * SR))); b = min(len(x), max(1, round(tail * SR)))
    x[:a] *= np.linspace(0, 1, a).reshape(shape); x[-b:] *= np.linspace(1, 0, b).reshape(shape); return x

@lru_cache(maxsize=2000)
def _pitched(key, cents):
    """A recording replayed faster or slower (band-limited), like a sampler key."""
    a = BANK[key]
    if cents == 0: return a
    ratio = Fraction(2 ** (-cents / 1200)).limit_denominator(160)
    return resample_poly(a, ratio.numerator, ratio.denominator)

def rec(key, semis=0.0, dur=None, damp=0.0, start=0.0):
    """`key` shifted by `semis`, optionally cut to `dur` seconds and damped (a hand on the instrument)."""
    USED[key] = USED.get(key, 0) + 1
    a = _pitched(key, int(round(semis * 100)))
    if start: a = a[round(start * SR):]
    if dur is not None:
        n = round(dur * SR); a = a[:n] if len(a) >= n else np.pad(a, (0, n - len(a)))
    a = np.array(a, copy=True)
    if damp: a *= np.exp(-damp * t(len(a) / SR)[:len(a)])
    return fade(a, .0015, min(.05, len(a) / SR * .25))

def note(key, n, dur=None, damp=0.0): return rec(key, n - ROOT[key], dur, damp)

def blank(d, stereo=False): return np.zeros((round(d * SR), 2) if stereo else round(d * SR))
def add(dst, x, sec=0.0, gain=1.0, pan=0.0, wrap=False):
    x = np.asarray(x, dtype=np.float64) * gain
    if dst.ndim == 2 and x.ndim == 1: x = np.stack([x * math.sqrt((1 - pan) / 2), x * math.sqrt((1 + pan) / 2)], axis=1)
    if dst.ndim == 1 and x.ndim == 2: x = x.mean(axis=1)
    start = round(sec * SR)
    if wrap:
        idx = (np.arange(len(x)) + start) % len(dst); np.add.at(dst, idx, x); return
    if start < 0: x = x[-start:]; start = 0
    n = min(len(x), len(dst) - start)
    if n > 0: dst[start:start + n] += x[:n]

# ───────────────────────────── the room ─────────────────────────────
def _ir(seconds, seed):
    g = np.random.default_rng(seed); q = t(seconds)
    ir = np.stack([g.standard_normal(len(q)), g.standard_normal(len(q))], axis=1) * np.exp(-6.9 * q / seconds)[:, None]
    ir = band(ir, 260, 6200, 2); ir[:round(.012 * SR)] *= np.linspace(0, 1, round(.012 * SR))[:, None]   # pre-delay
    return ir / np.sqrt((ir ** 2).sum(axis=0)).mean()
IR_SMALL, IR_HALL = _ir(.55, 7), _ir(1.5, 9)       # a stone lab; the tower for the big moments

def room(x, wet=.1, ir=None, cyclic=False):
    """Convolution reverb. `cyclic` wraps the tail round a loop so its seam is silent."""
    ir = IR_SMALL if ir is None else ir
    stereo = x.ndim == 2; src = x if stereo else np.stack([x, x], axis=1)
    if cyclic:
        n = len(src); k = np.zeros((n, 2)); m = min(n, len(ir)); k[:m] = ir[:m]
        tail = np.fft.irfft(np.fft.rfft(src, axis=0) * np.fft.rfft(k, axis=0), n=n, axis=0)
    else:
        src = np.pad(src, ((0, len(ir)), (0, 0)))
        tail = np.stack([fftconvolve(src[:, c], ir[:, c])[:len(src)] for c in (0, 1)], axis=1)
    out = src + tail * wet
    return out if stereo or cyclic else out.mean(axis=1)

def soft(x, drive=1.0):
    return np.tanh(x * drive) / np.tanh(drive)

# ───────────────────────────── electricity and machines ─────────────────────────────
def crackle(d, density=90, seed=1, lo=1800, hi=9000):
    """Spark crackle: sparse impulses, uneven in size, ringing through a band. Nothing tonal."""
    g = np.random.default_rng(seed); n = round(d * SR); x = np.zeros(n)
    count = max(1, round(d * density)); at = g.integers(0, n, count)
    x[at] = g.standard_normal(count) * g.random(count) ** 2.2
    return band(x, lo, hi, 2)

def zap(d=.4, up=True, seed=1, pitch=0.0):
    """An arc: a blade scraped on stone (bright, metallic, unstable) gated by the 80-odd Hz of a discharge, with
    crackle on top and a short falling/rising buzz underneath."""
    q = t(d); body = rec('stone_scrape', pitch + (5 if up else -2), d)
    gate = .35 + .65 * np.maximum(0, np.sin(2 * np.pi * (83 + 11 * np.sin(q * 9)) * q)) ** .6
    f = np.linspace(110 if up else 520, 620 if up else 90, len(q)); ph = 2 * np.pi * np.cumsum(f) / SR
    buzz = np.sign(np.sin(ph)) * .5 + np.sin(ph * 2.01) * .3
    env = np.sin(np.pi * np.minimum(1, q / d)) ** .8
    x = (body * gate * 1.0 + crackle(d, 140, seed) * 2.6 + band(buzz, 200, 2600) * .16) * env
    return fade(x, .003, .03)

def motor(d=.65, up=True, seed=2):
    """A winch: motor tone (computed, it is a motor) with stone dragged on stone under it."""
    q = t(d); f = np.linspace(46 if up else 138, 138 if up else 36, len(q)); ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + .25 * np.sin(ph * 3) + .16 * np.sin(ph * 5) * (1 + .3 * np.sin(q * 57))
    whine = np.sin(ph * 9) * .5 + np.sin(ph * 13.02) * .3          # the gearbox: what a small speaker can reproduce
    drag = rec('stone_scrape', -14 if up else -17, d)
    grit = band(RNG.standard_normal(len(q)), 400, 3500) * .12
    return fade((tone * .34 + whine * .2 + drag * 1.5 + grit) * np.sin(np.pi * q / d) ** .7, .01, .04)

def clunk(d=.2, heavy=False, seed=3):
    """A relay or lever: drum-skin thud for the body, a rim click for the contact, a stone knock for the mass."""
    x = blank(d)
    add(x, rec('dum', -5 if heavy else 2, d, 14), 0, .8 if heavy else .45)
    add(x, rec('rim', 3 if heavy else 8, min(d, .09)), .004, .5)
    add(x, rec('tek', 6, min(d, .06), 30), .012 if heavy else .0, .35)
    if heavy: add(x, band(STONES[seed % len(STONES)][:round(min(d, .25) * SR)], 90, 2600), .006, .45)
    return x

def bell(n, d, damp=0.0):
    """Finger cymbal, replayed two octaves down: the lab's glass chime."""
    return note('zill', n + 12, d, damp)

def pipes(n, d, bright=.35):
    """Sustained recorder, doubled an octave up: a small pipe organ flute stop. Each call starts at a different point
    of the nine-second take, so repeated notes are not copies of each other."""
    start = float(RNG.uniform(.05, 3.5))
    x = rec('flute_long', n - ROOT['flute_long'], d, 0, start)
    if n + 12 - ROOT['flute_long'] <= 14: x = x + bright * rec('flute_long', n + 12 - ROOT['flute_long'], d, 0, float(RNG.uniform(.05, 2)))
    return fade(x, .03, min(.09, d * .3))

def bass(n, d):
    q = t(d); string = band(note('pluck', n + 12, d), None, 1100, 2)
    sub = np.sin(2 * np.pi * hz(n) * q) * (1 - np.exp(-q / .006)) * np.exp(-q * 3.6)
    return fade(string * 1.3 + sub * .55, .002, min(.06, d * .2))

def kit(kind, velocity=1.0):
    v = velocity * float(RNG.uniform(.86, 1.0))
    if kind == 'kick': return (band(rec('dum', -6, .32), None, 900) + rec('frame', -9, .32, 6) * .5) * v
    if kind == 'snare': return (rec('slap', float(RNG.uniform(-.4, .4)), .22) + rec('riq', -3, .22, 9) * .55) * v
    if kind == 'hat': return rec('shaker', float(RNG.uniform(-1, 1)), .09) * v
    if kind == 'wood': return rec('rim', float(RNG.uniform(6.5, 7.5)), .1) * v
    if kind == 'frame': return rec('frame', -4, .7, 2.5) * v
    raise ValueError(kind)

def timp_roll(d, n=38.0, swell=True):
    x = blank(d); step = .085; i = 0; at = 0.0
    while at < d - .05:
        g = (at / d) ** 1.4 if swell else 1.0
        add(x, note('timp', n, min(.6, d - at), 5), at + float(RNG.uniform(-.006, .006)), (.25 + .75 * g) * float(RNG.uniform(.8, 1)))
        at += step * (1 if i % 2 else 1.06); i += 1
    return x

# ───────────────────────────── the monster ─────────────────────────────
def creature(key, semis, dur=None, start=0.0):
    """A cat call slowed down: the pitch falls two-plus octaves and the mew becomes a chesty groan. A second copy an
    octave lower gives it a body the size of the character."""
    top = rec(key, semis, dur, 0, start)
    low = rec(key, semis - 12, None, 0, start)[:len(top)]; low = np.pad(low, (0, len(top) - len(low)))
    x = band(top + .55 * low, 70, 3400, 2)
    return fade(soft(x * 1.6, 1.4), .012, .08)

def voice(kind, level=1):
    if kind == 'wave':               # "uh? ...ooh": a short question and an answer
        x = blank(1.5); add(x, creature('cat_wave', -15, .52), 0, .9); add(x, creature('cat_cheer', -17, .8), .5, 1)
    elif kind == 'cheer':            # a rising whoop
        x = blank(1.45); add(x, creature('cat_cheer', -13, 1.3), 0, 1)
    elif kind == 'laugh':            # four huffs, each a little lower: "huh huh huh huh"
        x = blank(1.5)
        for i, s in enumerate([-12, -13, -14.5, -17]):
            add(x, creature('cat_laugh', s, .2 + i * .03, .12), .02 + i * .27, 1 - i * .12)
    elif kind == 'disappoint':       # a long falling groan
        x = blank(2.0); add(x, creature('cat_disappoint', -18, 1.9), 0, 1)
    elif kind == 'tesla':            # startled
        x = blank(1.7); add(x, creature('cat_wave', -11, .45), 0, .9); add(x, creature('cat_cheer', -15, 1.1), .42, 1)
    elif kind == 'level':            # one step higher for every level
        x = blank(1.2); add(x, creature('cat_cheer', -16 + level * 2, 1.05), 0, 1)
    else: raise ValueError(kind)
    return x

# ───────────────────────────── jingles ─────────────────────────────
def jingle(d=1.4, tier=1, bright=False):
    """Psaltery melody doubled by the glass chime, recorder chord underneath, timpani on the downbeat."""
    x = blank(d, True)
    phrases = [[62, 65, 69, 74], [62, 65, 69, 72, 74], [62, 69, 74, 77, 76, 74], [62, 65, 69, 74, 77, 81, 86], [50, 62, 65, 69, 74, 77, 81, 86, 89]]
    notes = phrases[min(4, max(0, tier - 1))]; step = min(.15, (d - .42) / len(notes))
    for k, n in enumerate(notes):
        at = k * step + float(RNG.uniform(0, .006))
        add(x, note('pluck', n + 12, min(1.4, d - at)), at, .5, (-1) ** k * .25)
        add(x, bell(n + (12 if bright else 0), min(1.1, d - at), 2.5), at, .34, (-1) ** (k + 1) * .35)
        if k % 2 == 0: add(x, note('pluck', n, min(.8, d - at)), at, .3, -.2)
    for n in [62, 69, 74]: add(x, pipes(n, min(1.1, d - .05)), 0, .1, .1)
    add(x, note('timp', 38, min(1.2, d), 2.2), 0, .55 + .08 * tier)
    if tier >= 2: add(x, rec('riq', 0, min(.5, d)), notes.__len__() * step, .3, .3)
    if tier >= 3: add(x, zap(min(.5, d), True, 101 + tier), .03, .12, .3)
    if tier >= 4: add(x, timp_roll(min(.9, d - .1), 38), 0, .3)
    return x

# ───────────────────────────── writing ─────────────────────────────
PROVENANCE = 'CC0 instrument and foley recordings (VCSL, BigSoundBank) arranged and processed for this game; hum, crackle and reverb computed'

def write(name, x, loop=False, music=False, target=-21.0, notes=None, wet=.1, hall=False):
    x = np.asarray(x, np.float64); x = x - x.mean(axis=0)
    x = room(x, wet, IR_HALL if hall else IR_SMALL, cyclic=loop)
    if not loop:   # keep the room's tail only while it can be heard (-54 dB)
        level = np.abs(x).max(axis=1) if x.ndim == 2 else np.abs(x)
        audible = np.flatnonzero(level > level.max() * .002)
        x = x[:min(len(x), audible[-1] + round(.03 * SR))]
    if loop: x = fade(x, .002, .002)
    else: x = np.pad(fade(x, .002, min(.06, len(x) / SR * .15)), ((0, round(.07 * SR)), (0, 0)) if x.ndim == 2 else (0, round(.07 * SR)))
    x = x / max(float(np.max(np.abs(x))), 1e-9)
    if music or (len(x) / SR >= .5 and name.startswith(('win_', 'tesla_award', 'fg_'))):
        for _ in range(3):   # loudness first; if that pushes peaks out, round them off and measure again
            loud = pyln.Meter(SR).integrated_loudness(x); x = x * 10 ** ((target - loud) / 20)
            if float(np.max(np.abs(x))) <= .7: break
            x = soft(x / .7, 1.5) * .7
    else:
        ceiling = .32 if name in ('button', 'volt_tick', 'tesla_tick', 'tesla_count') else .62
        rms_target = .115 if name.startswith(('monster_', 'voice_')) else .095
        x = x * min(ceiling / max(float(np.max(np.abs(x))), 1e-9), rms_target / max(float(np.sqrt(np.mean(x * x))), 1e-8))
    x = x.astype(np.float32)
    master = MASTERS / (name + '.wav'); sf.write(master, resample_poly(x, 160, 147, axis=0), 48000, subtype='PCM_24')
    # short loops stay PCM so their boundaries are exact
    ext = '.ogg' if music or (not loop and len(x) > SR * 1.4) else '.wav'; out = OUT / (name + ext)
    other = OUT / (name + ('.wav' if ext == '.ogg' else '.ogg'))
    if other.exists(): other.unlink()
    if ext == '.wav': sf.write(out, x, SR, subtype='PCM_16')
    else:
        with sf.SoundFile(out, 'w', SR, 1 if x.ndim == 1 else 2, format='OGG', subtype='VORBIS') as f:
            f.set_compression_level(.5) if hasattr(f, 'set_compression_level') else None
            for i in range(0, len(x), SR): f.write(x[i:i + SR])       # in blocks: libsndfile's Vorbis writer overflows on one long buffer
    a, sr = sf.read(out, always_2d=True, dtype='float32'); tp = float(np.max(np.abs(resample_poly(a, 4, 1, axis=0))))
    if tp > 10 ** (-1.6 / 20): raise ValueError(f'{name}: decoded true peak {20 * np.log10(tp):.2f}')
    row = {'name': name, 'file': out.name, 'loop': loop, 'music': music, 'duration': len(a) / sr, 'sampleRate': sr, 'channels': a.shape[1],
           'truePeakDbTP': round(20 * math.log10(max(tp, 1e-10)), 3), 'rmsDbFS': round(20 * math.log10(max(float(np.sqrt(np.mean(a * a))), 1e-10)), 3),
           'sha256': hashlib.sha256(out.read_bytes()).hexdigest(), 'bytes': out.stat().st_size, 'provenance': PROVENANCE, 'master': str(master.relative_to(SRC))}
    if music: row.update(notes); row['targetLufs'] = target; row['lufs'] = round(pyln.Meter(sr).integrated_loudness(a), 3)
    REPORT.append(row)
    if not music: SFX[name] = 'volt/' + out.name
    print(name, round(row['duration'], 2), flush=True)

# ───────────────────────────── the score ─────────────────────────────
# 32 bars in D minor / dorian, swung eighths, A A B A'. Three arrangements of one tune: the workshop (base), the
# overcharge (free game: faster, the tune on the glass chimes, timpani pushing every phrase) and the battery bank
# (hold and spin: sparse, the chime answering itself).
def score(name, bpm, mode):
    beat = 60 / bpm; bars = 32; dur = bars * 4 * beat; mix = blank(dur, True)
    progression = [(50, 3), (50, 3), (58, 4), (57, 4), (55, 3), (53, 4), (57, 4), (57, 4)]
    A = [[74, 77, 76, 69], [72, 69, 65, 69], [74, 77, 81, 79], [76, 73, 69, 73]]
    B = [[81, 79, 77, 74], [79, 77, 76, 72], [77, 74, 72, 69], [73, 76, 81, 76]]
    human = lambda: float(RNG.uniform(-.007, .009))           # nobody plays on the grid
    for bar in range(bars):
        root, third = progression[(bar // 2) % 8]; base = bar * 4 * beat; section = 'B' if 16 <= bar < 24 else 'A'
        last = bar % 8 == 7
        for k, interval in enumerate([0, 7, 12, 7]):
            add(mix, bass(root - 12 + interval, beat * .9), base + k * beat + human(), .5, 0, True)
            if k % 2 == 0: add(mix, kit('kick'), base + k * beat + human(), .5, 0, True)
        for k in (1, 3): add(mix, kit('snare'), base + k * beat + human(), .26 if mode != 'hold' else .16, .1, True)
        for k in range(8):
            pos = (k * .5 + (1 / 6 if k % 2 else 0)) * beat
            add(mix, kit('hat', 1 if k % 2 == 0 else .6), base + pos + human(), .16, .4, True)
            if mode != 'hold' and k in (3, 6): add(mix, kit('wood'), base + pos + human(), .1, -.5, True)
        if bar % 4 == 0: add(mix, kit('frame'), base + human(), .3, -.2, True)
        # psaltery chords on the off-beats, strummed (each string a few ms after the last)
        for k in (.5, 1.5, 2.5, 3.5):
            pos = (k + (1 / 6)) * beat if mode != 'hold' else k * beat
            for i, n in enumerate([root + 12, root + 12 + third, root + 19]):
                add(mix, note('pluck', n, beat * .6, 5), base + pos + i * .011 + human(), .1 * float(RNG.uniform(.8, 1)), -.35, True)
        # the organ breathes on alternate bars
        if bar % 2 == 0:
            for n in (root + 12, root + 12 + third, root + 19): add(mix, pipes(n, beat * 3.2, .2), base, .05, .25, True)
        if mode == 'hold':
            if bar % 2 == 0:
                for k, n in enumerate([root + 24, root + 19, root + 24 + third, root + 19]):
                    add(mix, bell(n, beat * 1.6, 2), base + (k * .75 + .25) * beat + human(), .2, .35 if k % 2 else -.35, True)
        else:
            melody = (B if section == 'B' else A)[bar % 4]
            if bar % 4 != 3 or mode == 'feature':
                for k, n in enumerate(melody):
                    at = base + (k * .75 + .25) * beat + human()
                    if mode == 'feature':
                        add(mix, bell(n, beat * 1.5, 2.5), at, .26, -.1, True); add(mix, note('pluck', n + 12, beat * .7), at, .12, .2, True)
                    else:
                        add(mix, pipes(n + 12, beat * .7, .3), at, .19, -.1, True); add(mix, note('pluck', n, beat * .6), at, .09, .25, True)
            if bar % 4 == 3:     # the answer: one long recorder note, like a theremin trying to be polite
                add(mix, pipes(93 if section == 'B' else 88, beat * 1.5, 0), base + 1.5 * beat, .07, .35, True)
        if mode == 'feature':
            for k, n in enumerate([root + 24, root + 27, root + 31, root + 36]): add(mix, note('pluck', n + 12, beat * .25, 12), base + (k * .5 + 1.75) * beat, .07, .45, True)
            if bar % 2 == 1: add(mix, note('timp', root - 12, beat * 1.2, 2.5), base + 3 * beat, .26, 0, True)
        if last:
            add(mix, timp_roll(beat * 1.9, root - 12), base + 2 * beat, .34, 0, True)
            for k in range(4): add(mix, kit('snare'), base + (3 + k * .25) * beat, .14 + k * .03, (-1) ** k * .25, True)
            add(mix, rec('riq', 0, .6), base + 3.75 * beat, .22, .3, True)
    write(name, mix, True, True, -21 if mode == 'feature' else -22, {
        'bpm': bpm, 'bars': bars, 'meter': '4/4 swing eighths', 'key': 'D minor / D dorian',
        'instruments': ['plucked psaltery', 'alto recorder (organ voicing)', 'finger cymbal (replayed low)', 'timpani', 'darbuka', 'frame drum', 'tambourine', 'shaker'],
        'arrangement': 'A A B A-prime, eight-bar B section at bars 17-24', 'composition': 'Original motifs and score in build_volt_audio_v2.py'}, wet=.07)

# ───────────────────────────── effects ─────────────────────────────
PENT = [50, 53, 55, 57, 60]          # reel stops: D F G A C, one per reel
def effect(name):
    seed = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16) % 10 ** 6; loop = False; wet = .1; hall = False
    if name == 'button':
        x = blank(.11); add(x, rec('tek', 5, .07, 20), 0, .8); add(x, rec('rim', 9, .06), .003, .4)
    elif name == 'spin':             # lever down, mechanism takes up
        x = blank(.6); add(x, clunk(.2, True, seed), 0, .8); add(x, rec('stone_scrape', -7, .42)[::-1].copy(), .1, .5); add(x, rec('shaker', -3, .2), .34, .3); add(x, motor(.5, True, seed), .08, .3)
    elif name.startswith('reel_stop_'):
        i = int(name[-1]); x = blank(.26 + i * .012)
        add(x, clunk(.22, True, seed + i), 0, .8); add(x, bell(PENT[i - 1] + 12, .2, 16), .012, .8); add(x, rec('rim', 10, .05), .002, .5); add(x, note('frame', PENT[i - 1] + 12, .2, 9), 0, .35)
    elif name.startswith('plasma_land_'):
        i = int(name[-1]); x = blank(.62 + i * .06, True); n = [74, 77, 79, 81, 86][i - 1]
        add(x, bell(n + 12, .6 + i * .05, 3), 0, .7, -.2); add(x, bell(n + 19, .5, 5), .012, .3, .3); add(x, note('timp', 38 + (i - 1), .5, 4), 0, .5); add(x, zap(.2, True, seed), .02, .16, .2)
    elif name in ('win_small', 'win_medium'): x = jingle(.9 if name == 'win_small' else 1.5, 1 if name == 'win_small' else 2, True)
    elif name == 'current_line': x = zap(.32, True, seed, 3)
    elif name == 'monster_land':     # two boots on a stone floor
        x = blank(.42); add(x, band(STONES[1], 60, 1800)[:round(.4 * SR)], 0, .9); add(x, rec('dum', -9, .35, 8), .004, .9); add(x, rec('frame', -12, .38, 5), .01, .6)
    elif name == 'monster_clap':     # big palms: two slaps a few milliseconds apart
        x = blank(.2); add(x, rec('slap', -4, .16, 10), 0, .9); add(x, rec('slap', -2.5, .14, 14), .009, .6); add(x, rec('tek', -3, .08, 25), .004, .35)
    elif name in ('volt_lift', 'volt_lower'): x = motor(.72 if name == 'volt_lift' else .46, name == 'volt_lift', seed)
    elif name == 'volt_press': x = clunk(.2, True, seed)
    elif name in ('volt_tick', 'tesla_tick'):
        x = blank(.07); add(x, rec('tap' if name == 'volt_tick' else 'rim', 9 if name == 'volt_tick' else 14, .05, 30), 0, .8); add(x, bell(91 if name == 'volt_tick' else 98, .06, 40), 0, .3)
    elif name in ('volt_stop', 'tesla_stop'):
        x = blank(.7); add(x, motor(.24, False, seed), 0, .3); add(x, clunk(.25, True, seed), .06, .85); add(x, bell(74 if name == 'volt_stop' else 86, .55, 4), .1, .5); add(x, note('frame', 50, .4, 5), .06, .4)
    elif name == 'volt_transfer': x = zap(.45, True, seed, 1)
    elif name.startswith('volt_charge_'): x = jingle(.85 + int(name[-1]) * .17, int(name[-1]), True)
    elif name == 'tesla_count':
        x = blank(.18); add(x, bell(93, .17, 9), 0, .7); add(x, rec('tap', 7, .08, 20), 0, .35)
    elif name.startswith('tesla_award_'): x = jingle(1.3 + int(name[-1]) * .5, int(name[-1]), True); hall = True; wet = .12
    elif name == 'energy_coin_land':
        x = blank(.5); add(x, bell(98, .45, 5), 0, .7); add(x, rec('rim', 5, .1), .004, .4); add(x, rec('dum', 0, .2, 14), 0, .3)
    elif name == 'energy_pop':
        x = blank(.22); add(x, zap(.2, True, seed, 6), 0, .5); add(x, rec('slap', 2, .12, 14), 0, .5)
    elif name == 'bigwin_hit':       # the tower shakes
        x = blank(1.2, True); add(x, note('timp', 38, 1.15, 1.2), 0, 1); add(x, rec('frame', -12, 1.0, 2), 0, .7, -.2); add(x, band(STONES[0], 50, 1400), .01, .6, .2); add(x, zap(.6, True, seed), .04, .5, .3); add(x, rec('zill', -17, 1.1, 1.5), 0, .7, -.3); add(x, rec('riq', -2, .9, 2), 0, .6, .25); add(x, rec('slap', -5, .3, 8), 0, .6)
        hall = True; wet = .16
    elif name in ('win_big', 'win_super', 'win_mega', 'win_epic', 'win_max'):
        tier = ['win_big', 'win_super', 'win_mega', 'win_epic', 'win_max'].index(name) + 1; x = jingle(1.5 + tier * .55, tier); hall = True; wet = .14
    elif name == 'win_panel': x = jingle(.8, 1, True)
    elif name == 'win_cap': x = jingle(1.7, 4, True); hall = True; wet = .14
    elif name in ('fg_trigger', 'fg_intro'): x = jingle(2.1 if name == 'fg_trigger' else 2.6, 3 if name == 'fg_trigger' else 4, True); hall = True; wet = .14
    elif name == 'energy_reset':
        x = blank(.65); add(x, clunk(.18, True, seed), 0, .5)
        for i, n in enumerate([74, 79, 86]): add(x, bell(n + 12, .4, 6), i * .1, .4)
    elif name == 'energy_tally':
        x = blank(.36)
        for i in range(4): add(x, rec('tap', 6 + i * 2, .07, 25), i * .055, .5)
        add(x, bell(98, .2, 10), .14, .45)
    elif name == 'win_rollup_end': x = jingle(.72, 2, True)
    elif name in ('volt_idle_loop', 'tesla_wait_loop', 'reel_tension_loop', 'tesla_score_loop', 'win_rollup_loop'):
        loop = True; dur = 4 if name == 'tesla_wait_loop' else 2; x = blank(dur, True); q = t(dur)
        if name == 'tesla_wait_loop':            # a big transformer idling: hum, and the cabinet rattling with it
            for f, g in [(60, .11), (120, .08), (180, .05), (300, .03)]: add(x, np.sin(2 * np.pi * f * q) * (.65 + .35 * np.cos(np.pi * q)), 0, g, .1)
            for i in range(8): add(x, rec('shaker', -9, .3, 6), i * .5 + .05, .12, (-1) ** i * .4, True)
            add(x, np.sin(2 * np.pi * 480 * q) * (.5 + .5 * np.cos(np.pi * q)), 0, .08, -.2); add(x, np.sin(2 * np.pi * 960 * q), 0, .025, .2)   # the coil's whine
            add(x, crackle(dur, 14, seed, 2500, 8000), 0, 1.2, -.3)
        elif name == 'reel_tension_loop':        # a timpani roll: the oldest suspense there is
            step = .125
            for i in range(round(dur / step)):
                add(x, note('timp', 50, .5, 5), i * step, .34 * (1 if i % 2 else .8), 0, True)
                # a psaltery tremolo a semitone apart over the roll: the part a phone speaker carries
                add(x, note('pluck', 86 if i % 2 else 85, .14, 16), i * step, .3, .3 if i % 2 else -.3, True)
            for i in range(round(dur / .25)): add(x, rec('riq', -2, .2, 10), i * .25 + .06, .3, .3, True)
            add(x, np.sin(2 * np.pi * 88 * q) * (.6 + .25 * np.sin(2 * np.pi * 4 * q)), 0, .05)
        else:
            step = .5 if name == 'volt_idle_loop' else .125 if name == 'tesla_score_loop' else .25
            for i in range(round(dur / step)):
                n = [74, 79, 81, 79][i % 4]
                if name == 'volt_idle_loop': add(x, bell(n + 12, .45, 5), i * step, .3, (-1) ** i * .25, True)
                else:
                    add(x, note('pluck', n + 12, .2, 14), i * step, .32, (-1) ** i * .25, True); add(x, rec('tap', 8, .05, 30), i * step, .2, 0, True)
        wet = .06
    elif name.startswith('monster_'): x = voice(name[8:]); wet = .12
    elif name == 'voice_tesla_start': x = voice('tesla'); wet = .12
    elif name.startswith('voice_levelup_'): x = voice('level', int(name[-1])); wet = .12
    elif name == 'lightning_sweep':  # the strike, then the thunder rolling round the tower
        x = blank(1.3, True); add(x, motor(.3, True, seed), 0, .3); add(x, zap(.62, True, seed), .22, .6, -.2)
        thunder = np.concatenate([rec('stone', -14, .75, 0, s) for s in (2.2, 9.5)])[:round(.72 * SR)]
        add(x, band(thunder, 35, 900), .56, 1.1, .15); add(x, note('timp', 33, .7, 2), .58, .7); add(x, rec('frame', -14, .6, 3), .6, .5, -.3)
        hall = True; wet = .2
    elif name == 'generator_rumble':
        x = motor(.85, True, seed) * .5; add(x, band(rec('stone', -19, .85, 0, 6.0), 30, 500), 0, 1.1)
    elif name == 'tesla_show':       # a reversed cymbal swell into the first arc
        x = blank(1.45, True); swell = rec('zill', -14, 1.0)[::-1].copy()
        add(x, fade(swell, .2, .02), 0, .6, -.2); add(x, motor(1.0, True, seed), 0, .4, -.25); add(x, zap(.7, True, seed), .56, .5, .25); add(x, note('timp', 38, .8, 2.5), .98, .5)
        hall = True; wet = .16
    elif name == 'tesla_start':
        x = motor(1.15, True, seed); add(x, zap(1.15, True, seed), 0, .3); add(x, timp_roll(1.1, 38), 0, .3)
    elif name == 'tesla_levelup': x = jingle(1.5, 3, True)
    elif name == 'energy_shimmer':
        x = blank(1.5, True)
        for i, n in enumerate([98, 93, 101, 98, 105]): add(x, bell(n, .7, 3), i * .17, .3, (-1) ** i * .4)
        hall = True; wet = .16
    else: raise ValueError(name)
    write(name, x, loop, wet=wet, hall=hall)

NAMES = (['button', 'spin'] + [f'reel_stop_{i}' for i in range(1, 6)] + [f'plasma_land_{i}' for i in range(1, 6)]
         + ['win_small', 'win_medium', 'current_line', 'monster_land', 'monster_clap', 'volt_lift', 'volt_press', 'volt_tick', 'volt_stop', 'volt_transfer', 'volt_lower',
            'tesla_tick', 'tesla_count', 'tesla_stop', 'energy_coin_land', 'energy_pop']
         + [f'volt_charge_{i}' for i in range(1, 4)] + [f'tesla_award_{i}' for i in range(1, 5)]
         + ['bigwin_hit', 'win_big', 'win_super', 'win_mega', 'win_epic', 'win_max', 'win_panel', 'win_cap', 'fg_trigger', 'fg_intro', 'energy_reset', 'energy_tally',
            'win_rollup_end', 'volt_idle_loop', 'reel_tension_loop', 'tesla_wait_loop', 'tesla_score_loop', 'win_rollup_loop',
            'monster_wave', 'monster_laugh', 'monster_cheer', 'monster_disappoint', 'voice_tesla_start', 'voice_levelup_1', 'voice_levelup_2', 'voice_levelup_3',
            'lightning_sweep', 'generator_rumble', 'tesla_show', 'tesla_start', 'tesla_levelup', 'energy_shimmer'])

if __name__ == '__main__':
    only = [a for a in sys.argv[1:] if not a.startswith('-')]
    if only:   # audition a few cues without touching the manifest:  python build_volt_audio_v2.py reel_stop_1 monster_laugh
        for n in only: effect(n)
        raise SystemExit
    for stale in list(OUT.glob('*')) + list(MASTERS.glob('*')): stale.unlink()
    score('bgm_workshop', 100, 'base'); score('bgm_overcharge', 128, 'feature'); score('bgm_battery_bank', 112, 'hold')
    for n in NAMES: effect(n)
    BGM = {'base': 'volt/bgm_workshop.ogg', 'feature': 'volt/bgm_overcharge.ogg', 'hold': 'volt/bgm_battery_bank.ogg'}
    (APP / 'src/game/voltAudio.ts').write_text('/** Volt Monster audio, built from CC0 recordings. Rebuild: design/build_volt_audio_v2.py. */\nexport const VOLT_SFX_FILES = ' + json.dumps(SFX, indent=2) + ' as const;\nexport type VoltSfxName = keyof typeof VOLT_SFX_FILES;\nexport const VOLT_MUSIC_FILES = ' + json.dumps(BGM, indent=2) + ' as const;\nexport type VoltMusicScene = keyof typeof VOLT_MUSIC_FILES;\n', encoding='utf-8')
    licences = json.loads((D / 'source/mummy_audio/SOURCES.json').read_text())
    sources = [{k: s[k] for k in ('id', 'source_url', 'download_url', 'author', 'license', 'original_filename', 'sha256')} | {'uses': USED.get(s['id'], 0)} for s in licences if USED.get(s['id'])]
    missing = sorted(set(USED) - {s['id'] for s in sources})
    if missing: raise SystemExit(f'recordings without a licence record: {missing}')
    (SRC / 'audio_manifest.json').write_text(json.dumps({'creation': 'Arranged and processed from CC0 recordings of real instruments and objects; see sources. Mains hum, motor tone, spark crackle, sub-bass and reverb are computed.', 'seed': 13112026, 'sources': sources, 'music': BGM, 'effects': SFX, 'files': REPORT}, indent=2), encoding='utf-8')
    (SRC / 'PROVENANCE.md').write_text('# Volt Monster audio (version 2)\n\nEvery pitched or struck sound starts from a CC0 recording of a real instrument or object: plucked psaltery, alto recorder, timpani, frame drum, darbuka, tambourine, shaker and finger cymbal from the Versilian Community Sample Library (VCSL), and falling stones, a blade scraped on stone and four cat calls from BigSoundBank (Joseph Sardin). The licence pages and source hashes are in `../mummy_audio/` (the files were fetched for Mummy Mayhem); `audio_manifest.json` lists which recordings this build used. The monster\'s voice is the cat calls replayed two to three times slower. Computed parts: mains hum, motor tone, spark crackle, a sub-octave under the bass, and the reverb. The score is an original composition. Source: `../../build_volt_audio_v2.py`. Masters: 48 kHz / 24-bit WAV. Runtime: 44.1 kHz WAV/Vorbis.\n\nVersion 1 (`../../build_volt_audio.py`) was fully synthesised and is kept for reference only.\n', encoding='utf-8')
    print('DONE', len(REPORT), 'files', round(sum(r['bytes'] for r in REPORT) / 1024 ** 2, 2), 'MiB', flush=True)
