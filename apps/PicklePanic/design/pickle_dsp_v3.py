"""Pickle Panic sound kit v3 (2026-11-18) - the DSP building blocks for
generate_pickle_audio_v3.py and generate_pickle_music_v3.py.

Why a v3: Stake rejected the game on 2026-11-18 at 4.3/9 and two of three
reviewers tagged "Bad sound design". The v2 kit (audio_dsp.py) built every
sound from bare additive partials with one global RNG and a single mono-ish
room: clean, but it reads as DSP test tones. v3 keeps the theme and the
"everything synthesised, nothing sampled" rule, and changes the method:

  strings      Karplus-Strong waveguide (numba) with a fractional all-pass
               tuning stage, a pick-position comb, a pickup, an amp with
               drive and a cabinet - the surf guitar and the bass are real
               plucked-string physics, not sine stacks
  wavetables   band-limited single-cycle tables read with a phase
               accumulator: combo organ (Vox/Farfisa reed), horn-section saws
  svf          a per-sample state-variable filter (numba) so filters can MOVE:
               brass swells, whooshes, steam, the UFO beam
  metal        the 808-style six-square-oscillator metal bank for hats, ride,
               crash and bells' shimmer; modal objects (bells, jars, trays)
               are inharmonic doublets that beat like real metal and glass
  space        stereo convolution rooms built per band (highs die first),
               decorrelated left/right, early reflections; a dispersive
               spring tank; width comes from the room and from independent
               re-renders panned apart - never from a Haas delay, so the
               mono fold-down and single-channel measurements stay honest
  dynamics     an RMS glue compressor and a look-ahead peak limiter, true
               peak checked at 4x oversampling

Reproducible: every sound gets its own RNG, seeded from SEED and its name
(rng_for). Nothing here writes files.

Harmony guard: hz() only accepts the pitch classes G A B C D E - the notes
E natural minor (main game score) and A natural minor (free-spin score) share
- so any tonal cue can land over either score without a semitone clash.
"""
from __future__ import annotations

import zlib

import numpy as np
from numba import njit
from scipy import signal
from scipy.ndimage import minimum_filter1d

SR = 48000
SEED = 20261118

# ── basics ─────────────────────────────────────────────────────────────────


def rng_for(name: str) -> np.random.Generator:
    return np.random.default_rng([SEED, zlib.crc32(name.encode())])


def n_of(sec: float) -> int:
    return max(1, int(round(sec * SR)))


def t_of(n: int) -> np.ndarray:
    return np.arange(n) / SR


def tt(sec: float) -> np.ndarray:
    return t_of(n_of(sec))


def db(x: float) -> float:
    return 10 ** (x / 20)


def midi(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


_NOTE = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6,
         'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}

SHARED_PCS = {7, 9, 11, 0, 2, 4}  # G A B C D E


def nm(name: str) -> int:
    """'E3' -> MIDI number."""
    if name[1:2] in ('#', 'b'):
        p, o = name[:2], int(name[2:])
    else:
        p, o = name[:1], int(name[1:])
    return 12 * (o + 1) + _NOTE[p]


def hz(name: str) -> float:
    """Guarded pitch for SFX: G A B C D E only."""
    m = nm(name)
    assert m % 12 in SHARED_PCS, f'{name} is outside G-A-B-C-D-E (would clash with a score)'
    return midi(m)


def hzm(name: str) -> float:
    """Unguarded pitch, for the scores themselves (they own their key)."""
    return midi(nm(name))


def note_name(m: int) -> str:
    names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    return f'{names[m % 12]}{m // 12 - 1}'


def fade(x: np.ndarray, fin: float = 0.002, fout: float = 0.01) -> np.ndarray:
    x = x.copy()
    n = x.shape[-1]
    a, b = min(n, n_of(fin)), min(n, n_of(fout))
    if a > 1:
        x[..., :a] *= np.linspace(0, 1, a)
    if b > 1:
        x[..., -b:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, b)))
    return x


def tailfade(x: np.ndarray, frac: float = 0.3) -> np.ndarray:
    """Raised-cosine release over the last `frac` of a buffer: a resonance
    still ringing when its buffer ends dies away instead of being cut (a cut
    is a click, and a hard vertical edge on a spectrogram)."""
    n = x.shape[-1]
    k = max(2, int(n * frac))
    w = np.ones(n)
    w[-k:] = 0.5 * (1 + np.cos(np.linspace(0, np.pi, k)))
    return x * w


def env_exp(n: int, attack: float, tau: float) -> np.ndarray:
    t = t_of(n)
    a = np.clip(t / max(attack, 1e-4), 0, 1) ** 0.7
    return a * np.exp(-np.maximum(0, t - attack) / tau)


def adsr(n: int, a: float, d: float, s: float, r: float, gate: float) -> np.ndarray:
    t = t_of(n)
    rise = 1 - (1 - np.clip(t / max(a, 1e-4), 0, 1)) ** 2
    dec = s + (1 - s) * np.exp(-np.maximum(t - a, 0) / max(d, 1e-4))
    e = np.where(t < a, rise, dec)
    held = e[min(n - 1, n_of(gate))] if n else 0
    rel = held * np.exp(-np.maximum(t - gate, 0) / max(r, 1e-4))
    return np.where(t < gate, e, rel)


def sat(x: np.ndarray, drive: float = 1.5) -> np.ndarray:
    return np.tanh(x * drive) / np.tanh(drive)


def tube(x: np.ndarray, drive: float = 2.0, bias: float = 0.12) -> np.ndarray:
    """Asymmetric soft clip: even harmonics, like a pushed valve stage."""
    y = np.tanh(drive * (x + bias)) - np.tanh(drive * bias)
    return y / np.tanh(drive)


def norm(x: np.ndarray, peak: float = 1.0) -> np.ndarray:
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 0 else x


# ── filters ────────────────────────────────────────────────────────────────

_SOS: dict = {}


def _sos(kind, f, order=2):
    key = (kind, f if not isinstance(f, tuple) else tuple(round(v, 3) for v in f), order)
    if key not in _SOS:
        nyq = SR / 2
        if kind == 'band':
            lo, hi = f
            _SOS[key] = signal.butter(order, [max(10, lo), min(nyq * 0.97, hi)], 'band', fs=SR, output='sos')
        else:
            _SOS[key] = signal.butter(order, min(nyq * 0.97, max(10, f)), kind, fs=SR, output='sos')
    return _SOS[key]


def lp(x, f, order=2):
    return signal.sosfilt(_sos('low', float(f), order), x, axis=-1)


def hp(x, f, order=2):
    return signal.sosfilt(_sos('high', float(f), order), x, axis=-1)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(_sos('band', (float(lo), float(hi)), order), x, axis=-1)


def _rbj(kind, f, gain_db, q):
    a_ = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * min(f, SR * 0.45) / SR
    al = np.sin(w0) / (2 * q)
    c = np.cos(w0)
    if kind == 'peak':
        b = [1 + al * a_, -2 * c, 1 - al * a_]
        a = [1 + al / a_, -2 * c, 1 - al / a_]
    elif kind == 'hs':
        sq = 2 * np.sqrt(a_) * al
        b = [a_ * ((a_ + 1) + (a_ - 1) * c + sq), -2 * a_ * ((a_ - 1) + (a_ + 1) * c), a_ * ((a_ + 1) + (a_ - 1) * c - sq)]
        a = [(a_ + 1) - (a_ - 1) * c + sq, 2 * ((a_ - 1) - (a_ + 1) * c), (a_ + 1) - (a_ - 1) * c - sq]
    else:  # low shelf
        sq = 2 * np.sqrt(a_) * al
        b = [a_ * ((a_ + 1) - (a_ - 1) * c + sq), 2 * a_ * ((a_ - 1) - (a_ + 1) * c), a_ * ((a_ + 1) - (a_ - 1) * c - sq)]
        a = [(a_ + 1) + (a_ - 1) * c + sq, -2 * ((a_ - 1) + (a_ + 1) * c), (a_ + 1) + (a_ - 1) * c - sq]
    return np.array(b) / a[0], np.array(a) / a[0]


def peq(x, f, gain_db, q=1.0):
    b, a = _rbj('peak', f, gain_db, q)
    return signal.lfilter(b, a, x, axis=-1)


def hshelf(x, f, gain_db):
    b, a = _rbj('hs', f, gain_db, 0.707)
    return signal.lfilter(b, a, x, axis=-1)


def lshelf(x, f, gain_db):
    b, a = _rbj('ls', f, gain_db, 0.707)
    return signal.lfilter(b, a, x, axis=-1)


@njit(cache=True)
def _svf(x, fc, q, mode):
    """Chamberlin/Simper state-variable filter, cutoff per sample.
    mode 0 low, 1 band, 2 high."""
    n = x.shape[0]
    y = np.zeros(n)
    ic1 = 0.0
    ic2 = 0.0
    k = 1.0 / q
    for i in range(n):
        f = fc[i]
        if f > 20000.0:
            f = 20000.0
        if f < 15.0:
            f = 15.0
        g = np.tan(np.pi * f / 48000.0)
        a1 = 1.0 / (1.0 + g * (g + k))
        a2 = g * a1
        a3 = g * a2
        v3 = x[i] - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        if mode == 0:
            y[i] = v2
        elif mode == 1:
            y[i] = v1
        else:
            y[i] = x[i] - k * v1 - v2
    return y


def svf(x: np.ndarray, fc, q: float = 0.707, mode: str = 'lp') -> np.ndarray:
    fc = np.broadcast_to(np.asarray(fc, dtype=np.float64), x.shape[-1:]).copy()
    m = {'lp': 0, 'bp': 1, 'hp': 2}[mode]
    if x.ndim == 2:
        return np.vstack([_svf(np.ascontiguousarray(x[c]), fc, q, m) for c in range(2)])
    return _svf(np.ascontiguousarray(x, dtype=np.float64), fc, q, m)


# ── oscillators ────────────────────────────────────────────────────────────

def phase_of(freq) -> np.ndarray:
    return np.cumsum(np.asarray(freq, dtype=np.float64)) / SR


_TABLES: dict = {}


def table(kind: str, f0: float, L: int = 2048) -> np.ndarray:
    """Band-limited single cycle for a fundamental near f0."""
    nh = int(max(1, min(80, (SR * 0.45) // max(f0, 20))))
    key = (kind, nh)
    if key not in _TABLES:
        ph = np.arange(L) / L
        y = np.zeros(L)
        for h in range(1, nh + 1):
            if kind == 'saw':
                a = 1 / h
            elif kind == 'square':
                a = (1 / h) if h % 2 else 0
            elif kind == 'reed':  # Farfisa-ish: odd-strong, a little even
                a = (1 / h) if h % 2 else 0.35 / h
                a *= 1 / (1 + (h / 14) ** 2)
            elif kind == 'pulse25':
                a = abs(np.sin(np.pi * h * 0.25)) / h
            elif kind == 'tri':
                a = (1 / h ** 2) * (1 if (h // 2) % 2 == 0 else -1) if h % 2 else 0
            else:
                raise ValueError(kind)
            y += a * np.sin(2 * np.pi * h * ph)
        _TABLES[key] = y / np.max(np.abs(y))
    return _TABLES[key]


def wt_osc(kind: str, freq, phase0: float = 0.0) -> np.ndarray:
    freq = np.asarray(freq, dtype=np.float64)
    tab = table(kind, float(np.max(freq)))
    L = len(tab)
    ph = (phase_of(freq) + phase0) % 1.0 * L
    i0 = ph.astype(np.int64)
    fr = ph - i0
    return tab[i0 % L] * (1 - fr) + tab[(i0 + 1) % L] * fr


def vibrato(n: int, rate: float, depth: float, rng, delay: float = 0.0, drift: float = 0.0) -> np.ndarray:
    t = t_of(n)
    ramp = np.clip((t - delay) / 0.25, 0, 1) if delay else 1.0
    v = 1 + depth * ramp * np.sin(2 * np.pi * rate * t + rng.uniform(0, 6.28))
    if drift:
        v *= 1 + drift * lp(rng.standard_normal(n), 3.0)
    return v


def noise(n: int, rng) -> np.ndarray:
    return rng.standard_normal(n)


# ── Karplus-Strong strings ────────────────────────────────────────────────

@njit(cache=True)
def _ks(exc, n, N, C, s, g):
    buf = np.zeros(N)
    y = np.zeros(n)
    lp1 = 0.0
    apx = 0.0
    apy = 0.0
    idx = 0
    ne = exc.shape[0]
    for k in range(n):
        d = buf[idx]
        f = (1.0 - s) * d + s * lp1
        lp1 = d
        a = C * f + apx - C * apy
        apx = f
        apy = a
        e = exc[k] if k < ne else 0.0
        out = e + g * a
        buf[idx] = out
        y[k] = out
        idx += 1
        if idx >= N:
            idx = 0
    return y


def ks_pluck(f: float, dur: float, rng, decay: float = 2.0, bright: float = 0.6, pick: float = 0.2,
             soft: float = 0.0, pickup: float = 0.3) -> np.ndarray:
    """Plucked string. decay = T60 of the fundamental (s). bright 0..1 (loop
    filter: 1 = almost lossless highs). pick = pick position (comb). soft =
    low-pass on the excitation (fingers vs plectrum)."""
    n = n_of(dur)
    s = 0.5 * (1 - 0.85 * bright)  # 0.5 = classic two-point average
    P = SR / f
    N = int(np.floor(P - s))
    frac = P - s - N
    if frac < 0.15:
        N -= 1
        frac += 1
    C = (1 - frac) / (1 + frac)
    g = 10 ** (-3 / (decay * f))
    L = max(4, int(round(P)))
    # Displacement of a string plucked at `pick`: a triangle with its apex at
    # the pick point (harmonics ~ sin(pi h p) / h^2, the comb built in), plus
    # a little noise for the plectrum scrape. A flat noise burst instead gives
    # every harmonic equal weight and the note comes out as a fizzy buzz.
    u = np.arange(L) / L
    pk = min(max(pick, 0.04), 0.5)
    tri = np.where(u < pk, u / pk, (1 - u) / (1 - pk))
    tri -= tri.mean()
    scrape = rng.uniform(-1, 1, L)
    scrape = lp(scrape - scrape.mean(), 6000 * (1 - soft) + 500)
    exc2 = tri + (0.12 * (1 - soft)) * scrape / (np.max(np.abs(scrape)) + 1e-9)
    if soft > 0:
        exc2 = lp(exc2, 7000 * (1 - soft) + 900)
    y = _ks(exc2.astype(np.float64), n, int(N), float(C), float(s), float(g))
    # what a magnetic pickup hears: displacement plus some velocity (1/h
    # instead of 1/h^2), scaled so both weigh the same at the fundamental
    if pickup:
        y = y + pickup * np.diff(y, prepend=0.0) * SR / (2 * np.pi * f)
    return tailfade(y / (np.max(np.abs(y[:min(n, 4 * L)])) + 1e-9), 0.2)


# ── dynamics ──────────────────────────────────────────────────────────────

@njit(cache=True)
def _comp_gain(det, thr, ratio, att, rel):
    n = det.shape[0]
    gr = np.zeros(n)
    env = 0.0
    a_a = np.exp(-1.0 / (att * 48000.0))
    a_r = np.exp(-1.0 / (rel * 48000.0))
    for i in range(n):
        lvl = det[i]
        if lvl > env:
            env = a_a * env + (1 - a_a) * lvl
        else:
            env = a_r * env + (1 - a_r) * lvl
        ldb = 10.0 * np.log10(env + 1e-12)
        over = ldb - thr
        if over > 0:
            gr[i] = -over * (1.0 - 1.0 / ratio)
        else:
            gr[i] = 0.0
    return gr


def compress(x: np.ndarray, thr_db: float = -18, ratio: float = 2.5, att: float = 0.01, rel: float = 0.15,
             makeup_db: float = 0.0) -> np.ndarray:
    """Stereo-linked feed-forward RMS compressor (glue)."""
    x2 = x if x.ndim == 2 else x[None, :]
    det = np.mean(x2 ** 2, axis=0)
    gr = _comp_gain(det.astype(np.float64), float(thr_db), float(ratio), float(att), float(rel))
    g = 10 ** ((gr + makeup_db) / 20)
    y = x2 * g[None, :]
    return y if x.ndim == 2 else y[0]


def true_peak(x: np.ndarray) -> float:
    x = st(x)
    up = signal.resample_poly(x, 4, 1, axis=1)
    return float(20 * np.log10(np.max(np.abs(up)) + 1e-12))


def limit(x: np.ndarray, ceiling_db: float = -1.2, look: float = 0.004) -> np.ndarray:
    """Look-ahead peak limiter: gain falls before the peak arrives (no
    waveform clipping), then a true-peak trim."""
    x = st(x)
    c = db(ceiling_db)
    level = np.max(np.abs(x), axis=0)
    gain = np.minimum(1.0, c / np.maximum(level, 1e-9))
    w = n_of(2 * look) | 1
    gain = minimum_filter1d(gain, w)
    win = np.hanning(w)
    gain = np.convolve(gain, win / win.sum(), mode='same')
    y = x * gain[None, :]
    tp = true_peak(y)
    if tp > ceiling_db:
        y *= db(ceiling_db - tp)
    return y


# ── loudness (BS.1770-4, channel powers summed) ──────────────────────────────

def _kw(x):
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
    return signal.lfilter(b2, a2, signal.lfilter(b1, a1, x, axis=-1), axis=-1)


def loudness(x: np.ndarray) -> dict:
    """I (integrated), M (momentary max), S (short-term max). Clips shorter
    than a window are zero-padded to it, so a 60 ms tick and a 1 s cue are on
    one scale."""
    x = st(x)
    y = _kw(x)
    out = {}
    for key, win in (('M', 0.4), ('S', 3.0)):
        blk, hop = n_of(win), n_of(0.1)
        yy = y if y.shape[1] >= blk else np.pad(y, ((0, 0), (0, blk - y.shape[1])))
        z = np.array([np.mean(yy[:, i:i + blk] ** 2, axis=1).sum() for i in range(0, yy.shape[1] - blk + 1, hop)])
        out[key] = float(-0.691 + 10 * np.log10(z.max() + 1e-20))
        if key == 'M':
            lj = -0.691 + 10 * np.log10(z + 1e-20)
            g1 = z[lj > -70]
            if len(g1):
                rel = -0.691 + 10 * np.log10(g1.mean()) - 10
                g2 = z[(lj > -70) & (lj > rel)]
                out['I'] = float(-0.691 + 10 * np.log10(g2.mean()))
            else:
                out['I'] = -70.0
    return out


# ── space ──────────────────────────────────────────────────────────────────

def pan(x: np.ndarray, p: float = 0.0) -> np.ndarray:
    """Mono -> stereo, constant power, p in [-1, 1]."""
    a = (p + 1) * np.pi / 4
    return np.vstack([x * np.cos(a), x * np.sin(a)])


def st(x: np.ndarray) -> np.ndarray:
    return x if x.ndim == 2 else pan(x, 0.0)


def width(x: np.ndarray, amount: float) -> np.ndarray:
    """Mid/side width on a stereo signal (1 = unchanged)."""
    m = (x[0] + x[1]) / 2
    s = (x[0] - x[1]) / 2 * amount
    return np.vstack([m + s, m - s])


_IRS: dict = {}


def room_ir(kind: str = 'room') -> np.ndarray:
    """Stereo IRs, cached. Per-band decay (highs die first), decorrelated L/R
    noise, ten early reflections, predelay.
      booth  0.35 s  the counter, tight
      room   0.9 s   the diner
      hall   1.9 s   the fermentation hall (big moments)
      tank   2.6 s   inside a steel tank: metallic, ringing
      plate  1.6 s   dense, bright (music)"""
    if kind in _IRS:
        return _IRS[kind]
    spec = {'booth': (0.35, 0.006, 0.7), 'room': (0.9, 0.012, 0.6), 'hall': (1.9, 0.022, 0.55),
            'tank': (2.6, 0.018, 0.8), 'plate': (1.6, 0.004, 0.9)}[kind]
    rt60, pre, bright = spec
    r = rng_for('ir_' + kind)
    n = n_of(rt60 * 1.3 + 0.1)
    t = t_of(n)
    bands = ((None, 400, 1.0), (400, 1600, 0.9), (1600, 5000, 0.7 * bright + 0.1), (5000, None, 0.45 * bright))
    ir = np.zeros((2, n))
    for ch in range(2):
        src = r.standard_normal(n)
        for lo, hi, k in bands:
            if lo is None:
                b = lp(src, hi, 4)
            elif hi is None:
                b = hp(src, lo, 4)
            else:
                b = bp(src, lo, hi, 2)
            ir[ch] += b * np.exp(-6.91 * t / (rt60 * k))
        if kind == 'tank':  # a few resonant steel modes ringing in the tail
            for f in (311, 467, 733, 1109):
                ir[ch] += 0.04 * np.sin(2 * np.pi * f * (1 + r.uniform(-0.01, 0.01)) * t) * np.exp(-t / (rt60 * 0.3))
    ir *= (1 - np.exp(-t / 0.01))[None, :]
    ir /= np.sqrt(np.sum(ir ** 2, axis=1, keepdims=True))
    early = np.zeros((2, n))
    for _ in range(10):
        d = n_of(r.uniform(0.003, 0.04 if kind != 'booth' else 0.015))
        g = r.uniform(0.25, 0.7)
        side = r.uniform(0.15, 0.85)
        early[0, d] += g * np.sqrt(side)
        early[1, d] += g * np.sqrt(1 - side)
    early /= np.sqrt(np.sum(early ** 2, axis=1, keepdims=True))
    out = np.concatenate([np.zeros((2, n_of(pre))), ir + 0.5 * early], axis=1)
    _IRS[kind] = out
    return out


def spring_ir() -> np.ndarray:
    """Surf spring tank: dispersive chirps (highs arrive first) repeating at
    the spring's round-trip time, two springs of slightly different length."""
    if 'spring' in _IRS:
        return _IRS['spring']
    r = rng_for('ir_spring')
    dur = 2.4
    n = n_of(dur)
    out = np.zeros((2, n))
    cl = n_of(0.028)
    tc = t_of(cl)
    f = 4500 * (180 / 4500) ** (tc / tc[-1]) ** 0.6
    chirp = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(cl)
    for ch, period in ((0, 0.0337), (1, 0.0411)):
        pos = n_of(0.004 + 0.003 * ch)
        k = 0
        while pos + cl < n:
            amp = np.exp(-pos / SR / 0.55) * (1 if k % 2 == 0 else -0.85)
            out[ch, pos:pos + cl] += chirp * amp * r.uniform(0.85, 1.0)
            pos += n_of(period * r.uniform(0.96, 1.04))
            k += 1
        out[ch] += 0.12 * r.standard_normal(n) * np.exp(-t_of(n) / 0.5)
        out[ch] = bp(out[ch], 150, 5500)
    out /= np.sqrt(np.sum(out ** 2, axis=1, keepdims=True))
    _IRS['spring'] = out
    return out


def verb(x: np.ndarray, kind: str = 'room', wet: float = 0.2, pre_hp: float = 150, pre_lp: float = 9000,
         circular: bool = False) -> np.ndarray:
    """Send a signal to a room and mix it back. The send is mono (L+R) and
    band-limited; the return is stereo, so width comes from the room."""
    x = st(x)
    ir = spring_ir() if kind == 'spring' else room_ir(kind)
    send = lp(hp(x.mean(axis=0), pre_hp), pre_lp)
    n = x.shape[1]
    wl = signal.fftconvolve(send, ir[0])
    wr = signal.fftconvolve(send, ir[1])
    if circular:
        out = x.copy()
        for w, c in ((wl, 0), (wr, 1)):
            for s0 in range(0, len(w), n):
                chunk = w[s0:s0 + n]
                out[c, :len(chunk)] += wet * chunk
        return out
    m = n + ir.shape[1]
    out = np.zeros((2, m))
    out[:, :n] += x
    out[0, :len(wl)] += wet * wl[:m]
    out[1, :len(wr)] += wet * wr[:m]
    return out


# ── mixing ─────────────────────────────────────────────────────────────────

class Bus:
    """A stereo buffer you drop sounds into by time (seconds). circular=True
    wraps anything past the end back onto the start (loops)."""

    def __init__(self, seconds: float, circular: bool = False, tail: float = 3.0):
        self.L = n_of(seconds)
        self.circ = circular
        self.x = np.zeros((2, self.L + (0 if circular else n_of(tail))))

    def add(self, sig: np.ndarray, at: float, gain: float = 1.0, p: float = 0.0):
        sig = pan(sig, p) if sig.ndim == 1 else sig
        i = n_of(at) if at > 0 else 0
        if self.circ:
            i %= self.L
            pos = 0
            while pos < sig.shape[1]:
                s0 = (i + pos) % self.L
                k = min(sig.shape[1] - pos, self.L - s0)
                self.x[:, s0:s0 + k] += sig[:, pos:pos + k] * gain
                pos += k
            return
        end = min(self.x.shape[1], i + sig.shape[1])
        if end > i:
            self.x[:, i:end] += sig[:, :end - i] * gain

    def out(self) -> np.ndarray:
        if self.circ:
            return self.x
        a = np.max(np.abs(self.x), axis=0)
        idx = np.where(a > 1e-5 * max(1e-9, a.max()))[0]
        return self.x[:, :idx[-1] + 1] if len(idx) else self.x[:, :1]


def ensemble(make, rng, spread: float = 0.6) -> np.ndarray:
    """Two independent renders panned apart: chorus-width that folds to mono
    cleanly (no comb filter)."""
    a = make(np.random.default_rng(int(rng.integers(1 << 31))))
    b = make(np.random.default_rng(int(rng.integers(1 << 31))))
    m = min(len(a), len(b))
    return (pan(a[:m], -spread) + pan(b[:m], spread)) / np.sqrt(2)


# ── instruments ───────────────────────────────────────────────────────────

def amp_cab(x: np.ndarray, drive: float = 2.2, bright: float = 1.0) -> np.ndarray:
    """Small valve combo: pre-HP, asymmetric drive, mid scoop, 10" cab."""
    y = hp(x, 90)
    y = tube(y * drive, 1.0, 0.1)
    y = peq(y, 650, -3.0, 0.8)
    y = peq(y, 2400, 3.5 * bright, 1.2)
    y = lp(y, 5200 * bright + 800, 2)
    return y


def surf_gtr(f: float, dur: float, rng, decay: float = 1.6, bright: float = 0.75, drive: float = 2.4,
             mute: float | None = None) -> np.ndarray:
    """Single-coil surf guitar: KS string -> bridge pickup -> amp/cab.
    mute = seconds until a palm/left-hand damp."""
    y = ks_pluck(f, dur, rng, decay=decay, bright=bright, pick=0.12)
    if mute is not None and mute < dur:
        k = n_of(mute)
        y[k:] *= np.exp(-t_of(len(y) - k) / 0.025)
    return amp_cab(y * 0.8, drive, 1.0) * 0.8


def bass_pluck(f: float, dur: float, rng, decay: float = 1.4, mute: float | None = None) -> np.ndarray:
    y = ks_pluck(f, dur, rng, decay=decay, bright=0.35, pick=0.22, soft=0.6, pickup=0.08)
    t = t_of(len(y))
    y = y + 0.35 * np.sin(2 * np.pi * f * t) * np.exp(-t / decay * 2)  # round fundamental
    if mute is not None and mute < dur:
        k = n_of(mute)
        y[k:] *= np.exp(-t_of(len(y) - k) / 0.03)
    y = tube(lp(y, 2600), 1.6, 0.05)
    return y * 0.85


def organ_note(f: float, dur: float, gate: float, rng, vib: float = 0.004, bright: float = 1.0) -> np.ndarray:
    """Transistor combo organ (Vox/Farfisa reed): 8' + 4' + a little 2-2/3',
    vibrato, key click, slight drive."""
    n = n_of(dur)
    v = vibrato(n, 6.4, vib, rng)
    y = wt_osc('reed', f * v) + 0.55 * wt_osc('reed', 2 * f * v, 0.13) + 0.18 * wt_osc('square', 3 * f * v, 0.31)
    e = adsr(n, 0.004, 0.08, 0.9, 0.045, gate)
    click = hp(rng.standard_normal(n), 2500) * np.exp(-t_of(n) / 0.002) * 0.12
    y = y * e + click * (e > 0.01)
    y = lp(y, 3800 * bright + 1200)
    return sat(y * 0.5, 1.4)


def horn(f: float, dur: float, gate: float, rng, bright: float = 1.0, voices: int = 3) -> np.ndarray:
    """Horn section: detuned saws through a moving low-pass (swell open on
    the attack, settle), a scoop into the note, delayed vibrato."""
    n = n_of(dur)
    t = t_of(n)
    out = np.zeros(n)
    for v in range(voices):
        det = 2 ** (rng.uniform(-8, 8) / 1200)
        scoop = 2 ** (-0.35 / 12 * np.exp(-t / 0.04))
        vib = vibrato(n, rng.uniform(4.8, 5.6), 0.0045, rng, delay=0.25)
        out += wt_osc('saw', f * det * scoop * vib, rng.uniform())
    out /= voices
    e = adsr(n, 0.03, 0.18, 0.78, 0.09, gate)
    fc = f * (1.5 + bright * (7 * (1 - np.exp(-t / 0.05)) * np.exp(-t / 0.45) + 4.5)) * (0.4 + 0.6 * e)
    y = svf(out, np.minimum(fc, 9000), 0.8, 'lp') * e
    y = peq(y, 1200, 2.0, 1.0)
    return sat(y * 0.9, 1.6) * 0.8


def theremin(freq_curve: np.ndarray, rng, amp_env: np.ndarray | None = None) -> np.ndarray:
    n = len(freq_curve)
    v = vibrato(n, 5.6, 0.011, rng, delay=0.12, drift=0.3)
    ph = phase_of(freq_curve * v)
    y = np.sin(2 * np.pi * ph) + 0.16 * np.sin(4 * np.pi * ph + 0.4) + 0.05 * np.sin(6 * np.pi * ph)
    if amp_env is not None:
        y *= amp_env
    return lp(y, 4000) * 0.7


def glide_curve(points, total: float) -> np.ndarray:
    """[(t, hz), ...] -> per-sample frequency, exponential between points."""
    n = n_of(total)
    t = t_of(n)
    ts = np.array([p[0] for p in points])
    fs = np.log(np.array([p[1] for p in points]))
    return np.exp(np.interp(t, ts, fs))


# drums ------------------------------------------------------------------------

def kick(rng, f0: float = 140, f1: float = 48, dur: float = 0.5, punch: float = 1.0, tau: float = 0.22) -> np.ndarray:
    n = n_of(dur)
    t = t_of(n)
    f = f1 + (f0 - f1) * np.exp(-t / 0.03)
    body = np.sin(2 * np.pi * phase_of(f)) * np.exp(-t / tau)
    beater = hp(rng.standard_normal(n), 2000) * np.exp(-t / 0.0025) * 0.45 * punch
    knock = np.sin(2 * np.pi * 900 * t) * np.exp(-t / 0.004) * 0.2 * punch
    return tailfade(sat(body + beater + knock, 1.7), 0.25)


def snare(rng, tone: float = 190, dur: float = 0.35, snap: float = 1.0, tau: float = 0.16) -> np.ndarray:
    n = n_of(dur)
    t = t_of(n)
    shell = (np.sin(2 * np.pi * tone * t) + 0.6 * np.sin(2 * np.pi * tone * 1.71 * t + 1)) * np.exp(-t / 0.045)
    wires = bp(rng.standard_normal(n), 1800, 9500) * np.exp(-t / tau) * snap
    crack = hp(rng.standard_normal(n), 3000) * np.exp(-t / 0.006) * 0.6
    return tailfade(sat(0.75 * shell + 0.9 * wires + crack, 1.5), 0.3)


_METAL = np.array([205.3, 304.4, 369.6, 522.7, 540.0, 800.0])


def metal(rng, dur: float, scale: float = 1.0, hp_f: float = 7000, tau: float = 0.05, attack: float = 0.0) -> np.ndarray:
    n = n_of(dur)
    t = t_of(n)
    sq = sum(np.sign(np.sin(2 * np.pi * f * scale * t + rng.uniform(0, 6.28))) for f in _METAL)
    x = bp(sq / 6.0, hp_f, min(19000, hp_f * 2.2), 2) + 0.35 * hp(rng.standard_normal(n), hp_f)
    e = np.exp(-t / tau)
    if attack:
        e *= np.clip(t / attack, 0, 1)
    return tailfade(x * e, 0.3)


def hat(rng, open_: bool = False) -> np.ndarray:
    return metal(rng, 0.45 if open_ else 0.08, rng.uniform(0.98, 1.02), 7200, 0.16 if open_ else 0.022)


def ride(rng) -> np.ndarray:
    m = metal(rng, 1.4, 1.6, 4200, 0.45)
    t = tt(1.4)
    ping = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / 0.5) for f in (3120, 4710, 5830)) * 0.08
    return m * 0.6 + ping


def crash(rng, dur: float = 2.6) -> np.ndarray:
    m = metal(rng, dur, 1.35, 3200, 0.9) + metal(rng, dur, 2.1, 5000, 0.6) * 0.6
    n = n_of(dur)
    wash = hp(rng.standard_normal(n), 4000) * np.exp(-t_of(n) / 0.7) * 0.5
    return tailfade((m + wash) * 0.7, 0.3)


def tamb(rng) -> np.ndarray:
    n = n_of(0.22)
    t = t_of(n)
    j = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / d) for f, d in
            ((6100, 0.06), (7800, 0.05), (9300, 0.04), (11200, 0.035)))
    shake = bp(rng.standard_normal(n), 5000, 15000) * np.exp(-t / 0.045)
    return tailfade(0.4 * j + shake, 0.3)


def shaker(rng, dur: float = 0.09) -> np.ndarray:
    n = n_of(dur)
    t = t_of(n)
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    return bp(rng.standard_normal(n), 4500, 12000) * e


def clap(rng) -> np.ndarray:
    n = n_of(0.3)
    t = t_of(n)
    x = np.zeros(n)
    for k, off in enumerate((0, 0.008, 0.017, 0.024)):
        i = n_of(off)
        tau = 0.008 if k < 3 else 0.09
        x[i:] += bp(rng.standard_normal(n - i), 900, 6000) * np.exp(-t[:n - i] / tau)
    return tailfade(x, 0.3)


def tom(rng, f: float = 110, dur: float = 0.6) -> np.ndarray:
    n = n_of(dur)
    t = t_of(n)
    fr = f * (1 + 0.5 * np.exp(-t / 0.035))
    body = np.sin(2 * np.pi * phase_of(fr)) * np.exp(-t / 0.22) + 0.3 * np.sin(2 * np.pi * phase_of(fr * 1.5)) * np.exp(-t / 0.1)
    head = bp(rng.standard_normal(n), 300, 3000) * np.exp(-t / 0.02) * 0.4
    return tailfade(sat(body + head, 1.5), 0.3)


def gong(rng, f: float = 82.0, dur: float = 5.0) -> np.ndarray:
    n = n_of(dur)
    t = t_of(n)
    ratios = (1.0, 1.52, 2.02, 2.61, 3.29, 4.03, 4.96, 6.11)
    y = np.zeros(n)
    for i, r_ in enumerate(ratios):
        fr = f * r_ * (1 + 0.004 * np.exp(-t / 0.4))
        a = 1.0 / (1 + i * 0.5)
        y += a * (np.sin(2 * np.pi * phase_of(fr) + rng.uniform(0, 6)) +
                  0.5 * np.sin(2 * np.pi * phase_of(fr + rng.uniform(0.3, 1.5)) + rng.uniform(0, 6))) * np.exp(-t / (dur * 0.35 / (1 + 0.25 * i)))
    swell = np.clip(t / 0.25, 0, 1) ** 0.5
    mallet = lp(rng.standard_normal(n), 900) * np.exp(-t / 0.012) * 0.8
    return tailfade(sat(y * (0.5 + 0.5 * swell) * 0.4 + mallet, 1.3), 0.3)


# objects ------------------------------------------------------------------------

def modal(freqs, amps, decays, dur: float, rng, beat: float = 1.2, attack: float = 0.0008) -> np.ndarray:
    """Struck object: each mode a beating doublet (no real object is round)."""
    n = n_of(dur)
    t = t_of(n)
    y = np.zeros(n)
    for f, a, d in zip(freqs, amps, decays):
        if f > SR * 0.45:
            continue
        b = rng.uniform(0.3, 1.0) * beat
        y += a * (np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) +
                  0.55 * np.sin(2 * np.pi * (f + b) * t + rng.uniform(0, 6.28))) * np.exp(-t / d)
    return tailfade(y * np.clip(t / attack, 0, 1), 0.3)


def strike(rng, dur: float = 0.006, lo: float = 1500, hi: float = 12000) -> np.ndarray:
    n = n_of(dur)
    return bp(rng.standard_normal(n), lo, hi) * np.exp(-t_of(n) / (dur / 5))


BELL_R = np.array([0.5, 1.0, 1.19, 1.56, 2.0, 2.51, 2.66, 3.01, 4.1, 5.2])
BELL_A = np.array([0.2, 1.0, 0.25, 0.45, 0.6, 0.3, 0.22, 0.25, 0.15, 0.09])


def service_bell(f: float, dur: float, rng, damp: float = 1.0, hit: float = 1.0) -> np.ndarray:
    """Counter service bell, tuned: harmonic-ish core (1, 2) so the pitch reads,
    inharmonic upper modes for the brass, strike tick."""
    d = np.array([2.4, 1.9, 1.2, 1.0, 0.9, 0.55, 0.5, 0.42, 0.28, 0.2]) * damp
    y = modal(f * BELL_R, BELL_A, d, dur, rng, beat=1.6)
    s = strike(rng, 0.004, 2500, 14000) * 0.5 * hit
    y[:len(s)] += s
    return y


def glass(f: float, dur: float, rng, decay: float = 0.5, hit: float = 1.0) -> np.ndarray:
    """Glass jar / bottle: few clear partials + a glassy tick."""
    y = modal(f * np.array([1, 2.32, 4.25, 6.63, 9.38]), [1, 0.45, 0.22, 0.1, 0.05],
              decay / np.array([1, 1.6, 2.6, 3.8, 5.0]), dur, rng, beat=2.0)
    s = strike(rng, 0.003, 3000, 14000) * 0.35 * hit
    y[:len(s)] += s
    return y


def jar_body(f: float, dur: float, rng) -> np.ndarray:
    """The hollow 'tok' of a full jar: cavity resonance under the glass."""
    n = n_of(dur)
    t = t_of(n)
    exc = rng.standard_normal(n) * np.exp(-t / 0.006)
    c = svf(exc, np.full(n, f), 9.0, 'bp') * 3.0
    thump = np.sin(2 * np.pi * phase_of(f * 0.5 * (1 + 0.6 * np.exp(-t / 0.01)))) * np.exp(-t / 0.035)
    return tailfade(c + 0.7 * thump, 0.3)


def tray(f: float, dur: float, rng, damp: float = 1.0) -> np.ndarray:
    """Steel tray / sheet: dense inharmonic modes."""
    r = np.array([1, 1.59, 2.14, 2.3, 2.65, 2.92, 3.5, 4.06, 4.6, 5.2, 6.1, 7.3])
    a = np.array([1, .8, .7, .6, .55, .5, .4, .35, .3, .25, .2, .15])
    d = np.array([1.0, .8, .7, .6, .55, .5, .42, .36, .3, .26, .22, .18]) * damp
    return modal(f * r, a, d, dur, rng, beat=3.0)


def thump(rng, f: float = 60, dur: float = 0.35, tau: float = 0.1, drop: float = 1.5) -> np.ndarray:
    n = n_of(dur)
    t = t_of(n)
    fr = f * (1 + drop * np.exp(-t / 0.018))
    return tailfade(np.sin(2 * np.pi * phase_of(fr)) * np.exp(-t / tau), 0.3)


def onto(y: np.ndarray, s: np.ndarray, at: int = 0) -> np.ndarray:
    """Add a short signal onto the start of a longer one."""
    k = min(len(s), len(y) - at)
    y[at:at + k] += s[:k]
    return y


def wood_knock(rng, f: float = 520, dur: float = 0.12) -> np.ndarray:
    y = modal([f, f * 2.57, f * 4.1], [1, 0.5, 0.25], [0.03, 0.015, 0.01], dur, rng, beat=4)
    return onto(y, strike(rng, 0.003, 800, 6000) * 0.6)


def click(rng, f: float = 3000, q: float = 6, dur: float = 0.012) -> np.ndarray:
    n = n_of(dur)
    x = rng.standard_normal(n) * np.exp(-t_of(n) / 0.0012)
    return svf(x, np.full(n, f), q, 'bp') * 2.0


def whoosh(rng, dur: float, f0: float, f1: float, q: float = 1.2, shape: float = 1.0, peak: float = 0.6) -> np.ndarray:
    """Air past the mic: band-pass noise whose centre moves f0 -> f1, swell
    peaking at `peak` of the way through."""
    n = n_of(dur)
    t = t_of(n) / dur
    fc = f0 * (f1 / f0) ** t
    x = svf(rng.standard_normal(n), fc, q, 'bp')
    e = np.where(t < peak, (t / peak) ** (2 * shape), np.exp(-((t - peak) / (1 - peak + 1e-6)) ** 2 * 4))
    return x * e


def steam(rng, dur: float, attack: float = 0.03, tau: float = 0.4, f: float = 3500, wobble: float = 0.15) -> np.ndarray:
    n = n_of(dur)
    t = t_of(n)
    fc = f * (1 + wobble * np.sin(2 * np.pi * 3.3 * t) * np.exp(-t / 0.5)) * (1 - 0.25 * np.clip(t / dur, 0, 1))
    x = svf(rng.standard_normal(n), fc, 0.9, 'bp') + 0.4 * hp(rng.standard_normal(n), 6000)
    e = np.clip(t / attack, 0, 1) * np.exp(-np.maximum(0, t - attack) / tau)
    return tailfade(x * e, 0.35)


def bubbles(rng, dur: float, rate: float, f_lo: float = 350, f_hi: float = 1400, shape=None) -> np.ndarray:
    """Minnaert bubbles: each a sine whose pitch rises as it closes."""
    n = n_of(dur)
    y = np.zeros(n)
    tpos = 0.0
    while True:
        tpos += rng.exponential(1 / rate)
        if tpos >= dur - 0.02:
            break
        f = np.exp(rng.uniform(np.log(f_lo), np.log(f_hi)))
        bl = n_of(rng.uniform(0.02, 0.06))
        tb = t_of(bl)
        tau = bl / SR * 0.35
        b = np.sin(2 * np.pi * phase_of(f * (1 + 1.2 * tb / tb[-1]))) * np.exp(-tb / tau)
        g = rng.uniform(0.3, 1.0) * (shape(tpos / dur) if shape else 1.0)
        i = n_of(tpos)
        k = min(bl, n - i)
        y[i:i + k] += g * b[:k]
    return y


def sizzle(rng, dur: float, density: float = 900, tau: float = 0.4) -> np.ndarray:
    """Griddle fat: dense crackle grains over a hiss."""
    n = n_of(dur)
    t = t_of(n)
    pops = (rng.random(n) < density / SR) * rng.uniform(-1, 1, n)
    pops = hp(pops, 2500) * 3
    hiss_ = bp(rng.standard_normal(n), 3000, 11000) * 0.35
    return tailfade((pops + hiss_) * np.exp(-t / tau) * np.clip(t / 0.01, 0, 1), 0.3)


def slosh(rng, dur: float, rate: float = 6.0) -> np.ndarray:
    n = n_of(dur)
    t = t_of(n)
    x = lp(rng.standard_normal(n), 700) * (0.4 + 0.6 * np.sin(np.pi * rate * t) ** 2) * np.exp(-t / (dur * 0.4))
    return tailfade(x * 2.0 + 0.5 * bubbles(rng, dur, 30, 400, 1100, lambda u: 1 - u), 0.3)


def servo(rng, dur: float, f0: float, f1: float) -> np.ndarray:
    n = n_of(dur)
    t = t_of(n) / dur
    f = f0 * (f1 / f0) ** t
    y = wt_osc('saw', f) * 0.5 + 0.3 * wt_osc('square', f * 2.01)
    y = bp(y, 300, 4000)
    return y * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.5


def ufo(rng, dur: float, f: float, depth: float = 0.08, rate: float = 7.0, rise: float = 1.0) -> np.ndarray:
    """B-movie saucer: a sine-ish tone wobbling fast, through a moving filter."""
    n = n_of(dur)
    t = t_of(n)
    fr = f * (1 + depth * np.sin(2 * np.pi * rate * t)) * rise ** (t / dur)
    ph = phase_of(fr)
    y = np.sin(2 * np.pi * ph) + 0.3 * np.sin(4 * np.pi * ph) + 0.1 * np.sin(6 * np.pi * ph)
    return y


def zap(rng, dur: float, f0: float, f1: float, mod: float = 3.0) -> np.ndarray:
    """Ray-gun: FM sweep."""
    n = n_of(dur)
    t = t_of(n) / dur
    fc = f0 * (f1 / f0) ** t
    fm = fc * mod
    ph = phase_of(fc + fc * 2.0 * np.sin(2 * np.pi * phase_of(fm)))
    return tailfade(np.sin(2 * np.pi * ph) * np.exp(-t * 2.5), 0.3)


def coin(rng, f: float, dur: float = 0.35) -> np.ndarray:
    """A metal token on glass: bright modal chip."""
    y = modal(f * np.array([1, 1.51, 2.36, 3.17]), [1, .6, .35, .2], [0.12, 0.08, 0.05, 0.03], dur, rng, beat=5)
    return onto(y, strike(rng, 0.002, 4000, 15000) * 0.4)


# ── finishing ─────────────────────────────────────────────────────────────

_PHONE_SOS = signal.butter(4, 350, 'highpass', fs=SR, output='sos')


def blended_m(x: np.ndarray) -> float:
    """Mean of full-band and phone-band (350 Hz high-pass) momentary max: a
    level that holds on headphones AND on a phone speaker, so a bass-heavy
    hit is not levelled into inaudibility on the platform most people play on."""
    return 0.5 * (loudness(x)['M'] + loudness(signal.sosfilt(_PHONE_SOS, st(x), axis=1))['M'])


def finish(x: np.ndarray, target_m: float, ceiling: float = -1.2, hp_f: float = 30, tail: float = 0.03,
           glue: tuple | None = None, blend: bool = False) -> np.ndarray:
    """One-shot mastering: HP, optional glue, trim the silent tail, level by
    momentary max (BS.1770, power-summed channels) - or by blended_m for the
    board cues that must hold up on a phone - then look-ahead limit."""
    x = hp(st(x), hp_f)
    if glue:
        x = compress(x, *glue)
    a = np.max(np.abs(x), axis=0)
    idx = np.where(a > db(-70) * max(1e-9, a.max()))[0]
    if len(idx):
        x = x[:, :min(x.shape[1], idx[-1] + n_of(tail))]
    x = fade(x, 0.0008, min(tail, x.shape[1] / SR / 4))
    for _ in range(6):
        cur = blended_m(x) if blend else loudness(x)['M']
        x = x * db(target_m - cur)
        if true_peak(x) <= ceiling:
            break
        x = limit(x, ceiling - 0.15)
    if true_peak(x) > ceiling:
        x *= db(ceiling - true_peak(x))
    return x
