"""Sumo Monkey sound kit (2026-11-19) - the DSP building blocks for
generate_sumo_audio.py and generate_sumo_music.py.

Everything is synthesised from first principles; nothing is sampled, and
nothing is lifted from another game's set. The generic plumbing (filters, the
Karplus-Strong string, loudness, limiter, rooms, Bus) is ported from Pickle
Panic's v3 kit; every INSTRUMENT here is new and belongs to this game:

PALETTE - a sumo tournament: the drum tower, the ring, the arena
  drums       odaiko (the big barrel drum), chu-daiko, shime-daiko (the
              high-tension rope drum that carries the 16ths), the rim "ka";
              all two-headed membranes: pitch-bending modes, the bachi's slap
              and the barrel's air
  wood        hyoshigi (the yobidashi's two oak clappers), hinoki blocks,
              sliding wooden doors on their tracks, the hanko seal
  metal       atarigane (hand gong, "chan" open / "chi" damped), hachi
              (cymbals), dora (gong), rin (bowl bell), bonsho (temple bell),
              suzu (the shrine's cluster of bells - the torii Scatter)
  strings     shamisen (Karplus-Strong string with the sawari buzz and the
              bachi hitting the skin), koto (plucked, nail tick), a 17-string
              bass koto for the low end
  winds       shakuhachi (breath-noise resonator plus tone, meri/kari scoops,
              yuri vibrato), sho (reed cluster pad)
  the ring    clay underfoot (shiko stomps), salt thrown in a granular spray,
              palms and mawashi slaps, the gunbai fan, bronze prize medallions
  the arena   a synthesised crowd: dozens of formant-filtered voices with
              their own pitch contours, a vowel-shaped roar, Poisson applause,
              finger whistles
  rooms       booth (interface), room (the wooden hall), arena (the big
              moments), plate (music); width comes from the rooms and from
              independent renders panned apart, never from a Haas delay, so
              single-channel measurements stay honest

HARMONY - one key family: the minyo / yo pentatonic D E G A B. hz() refuses any
other pitch class, so every tonal cue in the set (reel stops, scatter bells,
medallions, fanfares) can sound over either score without a semitone clash.
The main score centres on E (minyo, E G A B D), the free-spin score on A
(A B D E G); wins resolve on G (G B D, with E for colour).

Reproducible: every sound gets its own RNG, seeded from SEED and its name
(rng_for). Nothing here writes files.
"""
from __future__ import annotations

import zlib

import numpy as np
from numba import njit
from scipy import signal
from scipy.ndimage import minimum_filter1d

SR = 48000
SEED = 20261119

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

KEY_PCS = {2, 4, 7, 9, 11}  # D E G A B - the yo / minyo pentatonic
KANE_F = 1567.98  # G6: the hand gong rings on every beat, so it is tuned into the key


def nm(name: str) -> int:
    """'E3' -> MIDI number."""
    if name[1:2] in ('#', 'b'):
        p, o = name[:2], int(name[2:])
    else:
        p, o = name[:1], int(name[1:])
    return 12 * (o + 1) + _NOTE[p]


def hz(name: str) -> float:
    """Guarded pitch: D E G A B only."""
    m = nm(name)
    assert m % 12 in KEY_PCS, f'{name} is outside D-E-G-A-B (the set every cue shares)'
    return midi(m)


def hzn(m: int) -> float:
    """Guarded pitch from a MIDI number."""
    assert m % 12 in KEY_PCS, f'midi {m} is outside D-E-G-A-B'
    return midi(m)


def note_name(m: int) -> str:
    names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    return f'{names[m % 12]}{m // 12 - 1}'


SCALE = sorted(KEY_PCS)


def step(name: str, k: int) -> str:
    """The note k scale steps above (or below) `name`, inside the pentatonic."""
    m = nm(name)
    i = SCALE.index(m % 12)
    octv = m // 12
    j = i + k
    octv += j // 5
    return note_name(12 * octv + SCALE[j % 5])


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
    """Raised-cosine release over the last `frac` of a buffer, so a resonance
    still ringing when its buffer ends dies away instead of being cut."""
    n = x.shape[-1]
    k = max(2, int(n * frac))
    w = np.ones(n)
    w[-k:] = 0.5 * (1 + np.cos(np.linspace(0, np.pi, k)))
    return x * w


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
    """Simper state-variable filter, cutoff per sample. mode 0 low, 1 band, 2 high."""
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
            elif kind == 'reed':  # sho reed: odd-strong, a little even, rolled off
                a = ((1 / h) if h % 2 else 0.45 / h) / (1 + (h / 9) ** 2)
            elif kind == 'glottal':  # a voice source: -12 dB/oct
                a = 1 / h ** 2 * (1 + 0.3 * (h <= 3))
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
        v *= 1 + drift * depth * lp(rng.standard_normal(n), 3.0) * 4
    return v


def glide_curve(points, total: float) -> np.ndarray:
    """[(t, hz), ...] -> per-sample frequency, exponential between points."""
    n = n_of(total)
    t = t_of(n)
    ts = np.array([p[0] for p in points])
    fs = np.log(np.array([p[1] for p in points]))
    return np.exp(np.interp(t, ts, fs))


# ── Karplus-Strong string ─────────────────────────────────────────────────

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
             soft: float = 0.0, pickup: float = 0.0) -> np.ndarray:
    """Plucked string. decay = T60 of the fundamental (s). bright 0..1 (loop
    filter). pick = pick position (the comb). soft = low-pass on the excitation
    (finger / nail vs plectrum)."""
    n = n_of(dur)
    s = 0.5 * (1 - 0.85 * bright)
    P = SR / f
    N = int(np.floor(P - s))
    frac = P - s - N
    if frac < 0.15:
        N -= 1
        frac += 1
    C = (1 - frac) / (1 + frac)
    g = 10 ** (-3 / (decay * f))
    L = max(4, int(round(P)))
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


def limit(x: np.ndarray, ceiling_db: float = -1.6, look: float = 0.004) -> np.ndarray:
    """Look-ahead peak limiter: gain falls before the peak arrives, then a
    true-peak trim."""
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
    than a window are zero-padded to it, so a tick and a fanfare share a scale."""
    x = st(x)
    y = _kw(x)
    out = {}
    for key, win in (('M', 0.4), ('S', 3.0)):
        blk, hop = n_of(win), n_of(0.1)
        yy = y if y.shape[1] >= blk else np.pad(y, ((0, 0), (0, blk - y.shape[1])))
        p = yy ** 2
        c = np.concatenate([np.zeros((2, 1)), np.cumsum(p, axis=1)], axis=1)
        idx = np.arange(0, yy.shape[1] - blk + 1, hop)
        z = ((c[:, idx + blk] - c[:, idx]) / blk).sum(axis=0)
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


_IRS: dict = {}


def room_ir(kind: str = 'room') -> np.ndarray:
    """Stereo IRs, cached: per-band decay (highs die first), decorrelated L/R,
    early reflections, predelay.
      booth  0.3 s   the interface, close
      room   0.8 s   the wooden hall (hinoki and paper: warm, quick highs)
      arena  2.3 s   the tournament hall, for the big moments
      plate  1.5 s   dense, smooth (music)"""
    if kind in _IRS:
        return _IRS[kind]
    spec = {'booth': (0.3, 0.005, 0.7), 'room': (0.8, 0.011, 0.55), 'arena': (2.3, 0.028, 0.5),
            'plate': (1.5, 0.004, 0.85)}[kind]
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
    ir *= (1 - np.exp(-t / 0.01))[None, :]
    ir /= np.sqrt(np.sum(ir ** 2, axis=1, keepdims=True))
    early = np.zeros((2, n))
    for _ in range(12):
        d = n_of(r.uniform(0.003, 0.05 if kind == 'arena' else 0.03 if kind != 'booth' else 0.012))
        g = r.uniform(0.25, 0.7)
        side = r.uniform(0.15, 0.85)
        early[0, d] += g * np.sqrt(side)
        early[1, d] += g * np.sqrt(1 - side)
    early /= np.sqrt(np.sum(early ** 2, axis=1, keepdims=True))
    out = np.concatenate([np.zeros((2, n_of(pre))), ir + 0.5 * early], axis=1)
    _IRS[kind] = out
    return out


def verb(x: np.ndarray, kind: str = 'room', wet: float = 0.2, pre_hp: float = 150, pre_lp: float = 9000,
         circular: bool = False) -> np.ndarray:
    """Send a signal to a room and mix it back. The send is mono and
    band-limited; the return is stereo, so width comes from the room."""
    x = st(x)
    ir = room_ir(kind)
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
    """Two independent renders panned apart: width that folds to mono cleanly."""
    a = make(np.random.default_rng(int(rng.integers(1 << 31))))
    b = make(np.random.default_rng(int(rng.integers(1 << 31))))
    m = min(len(a), len(b))
    return (pan(a[:m], -spread) + pan(b[:m], spread)) / np.sqrt(2)


# ── generic struck objects ────────────────────────────────────────────────

def modal(freqs, amps, decays, dur: float, rng, beat: float = 1.2, attack: float = 0.0008, pair: float = 0.55,
          align: bool = False) -> np.ndarray:
    """Struck object: each mode a beating doublet (no real object is round).
    pair = level of the doublet's second mode; align = start both in phase, so
    a slow beat swells DOWN from the strike instead of up into it."""
    n = n_of(dur)
    t = t_of(n)
    y = np.zeros(n)
    for f, a, d in zip(freqs, amps, decays):
        if f > SR * 0.45:
            continue
        b = rng.uniform(0.3, 1.0) * beat
        ph = rng.uniform(0, 6.28)
        ph2 = ph if align else rng.uniform(0, 6.28)
        y += a * (np.sin(2 * np.pi * f * t + ph) + pair * np.sin(2 * np.pi * (f + b) * t + ph2)) * np.exp(-t / d)
    return tailfade(y * np.clip(t / attack, 0, 1), 0.3)


def strike(rng, dur: float = 0.006, lo: float = 1500, hi: float = 12000) -> np.ndarray:
    n = n_of(dur)
    return bp(rng.standard_normal(n), lo, hi) * np.exp(-t_of(n) / (dur / 5))


def onto(y: np.ndarray, s: np.ndarray, at: int = 0) -> np.ndarray:
    k = min(len(s), len(y) - at)
    y[at:at + k] += s[:k]
    return y


def thump(rng, f: float = 60, dur: float = 0.35, tau: float = 0.1, drop: float = 1.5) -> np.ndarray:
    n = n_of(dur)
    t = t_of(n)
    fr = f * (1 + drop * np.exp(-t / 0.018))
    return tailfade(np.sin(2 * np.pi * phase_of(fr)) * np.exp(-t / tau), 0.3)


def click(rng, f: float = 3000, q: float = 6, dur: float = 0.012) -> np.ndarray:
    n = n_of(dur)
    x = rng.standard_normal(n) * np.exp(-t_of(n) / 0.0012)
    return svf(x, np.full(n, f), q, 'bp') * 2.0


def whoosh(rng, dur: float, f0: float, f1: float, q: float = 1.2, shape: float = 1.0, peak: float = 0.6) -> np.ndarray:
    """Air past the mic: band-pass noise whose centre moves f0 -> f1, swelling
    to `peak` of the way through."""
    n = n_of(dur)
    t = t_of(n) / dur
    fc = f0 * (f1 / f0) ** t
    x = svf(rng.standard_normal(n), fc, q, 'bp')
    e = np.where(t < peak, (t / peak) ** (2 * shape), np.exp(-((t - peak) / (1 - peak + 1e-6)) ** 2 * 4))
    return x * e


# ── drums ──────────────────────────────────────────────────────────────────

# a two-headed barrel drum: the air inside pulls the membrane's modes toward
# a harmonic-ish series, which is why a taiko has a pitch at all
TAIKO_R = np.array([1.0, 1.50, 1.98, 2.44, 2.92, 3.45, 3.96])


def taiko(rng, f: float = 58.0, dur: float = 1.8, hit: float = 1.0, tau: float = 0.6, stick: float = 0.35,
          air: float = 0.5) -> np.ndarray:
    """Odaiko / chu-daiko. f = fundamental of the head; hit 0..1.3 (a hard
    hit is brighter and bends the pitch further); tau = decay of the
    fundamental."""
    n = n_of(dur)
    t = t_of(n)
    bend = 1 + (0.12 + 0.1 * hit) * np.exp(-t / 0.04)
    amps = np.array([1.0, 0.55, 0.34, 0.22, 0.15, 0.1, 0.07]) * (0.55 + 0.45 * hit) ** np.arange(7) * 1.0
    decs = tau * np.array([1.0, 0.5, 0.33, 0.25, 0.19, 0.15, 0.12])
    y = np.zeros(n)
    for r_, a, d in zip(TAIKO_R, amps, decs):
        ph = phase_of(f * r_ * bend * (1 + rng.uniform(-0.004, 0.004)))
        y += a * np.sin(2 * np.pi * ph + rng.uniform(0, 0.6)) * np.exp(-t / d)
    hide = lp(rng.standard_normal(n), 1800 + 1800 * hit) * np.exp(-t / 0.007) * (0.6 + 0.5 * hit)
    wood = bp(rng.standard_normal(n), 1500, 6000) * np.exp(-t / 0.0015) * stick * hit
    barrel = lp(rng.standard_normal(n), 140) * np.exp(-t / (tau * 0.45)) * air * 6
    y = (y + hide + wood + barrel) * np.clip(t / 0.0006, 0, 1)
    return tailfade(norm(sat(y * 0.7, 1.25), 0.95), 0.25)


def odaiko(rng, hit: float = 1.0, f: float = 55.0) -> np.ndarray:
    return taiko(rng, f, 2.2, hit, 0.7, 0.3, 0.6)


def chu(rng, hit: float = 1.0, f: float = 110.0) -> np.ndarray:
    return taiko(rng, f, 1.0, hit, 0.32, 0.4, 0.3)


def shime(rng, hit: float = 1.0, f: float = 493.9) -> np.ndarray:
    """Shime-daiko: rope-tensioned, tiny, dry - the 16ths ("ten" / "tsu").
    Tuned to B4: it sounds on every 16th, so its pitch has to be in the key."""
    n = n_of(0.3)
    t = t_of(n)
    y = np.zeros(n)
    for r_, a, d in zip((1.0, 1.59, 2.14, 2.65, 3.16), (1, .55, .35, .22, .12), (0.07, 0.04, 0.03, 0.022, 0.016)):
        y += a * np.sin(2 * np.pi * phase_of(f * r_ * (1 + 0.05 * hit * np.exp(-t / 0.01))) + rng.uniform(0, 6)) * np.exp(-t / d)
    crack = bp(rng.standard_normal(n), 1800, 9000) * np.exp(-t / (0.0025 + 0.002 * hit)) * (0.5 + 0.7 * hit)
    y = (y * (0.6 + 0.4 * hit) + crack) * np.clip(t / 0.0004, 0, 1)
    return tailfade(norm(y, 0.95), 0.3) * (0.45 + 0.55 * hit)


def ka(rng, f: float = 1150.0) -> np.ndarray:
    """A bachi on the drum's wooden rim (fuchi)."""
    y = modal([f, f * 2.47, f * 3.9], [1, 0.45, 0.2], [0.03, 0.014, 0.008], 0.12, rng, beat=5)
    return norm(onto(y, strike(rng, 0.003, 1500, 9000) * 0.8), 0.9)


def kane(rng, f: float = 1568.0, open_: bool = True, hit: float = 1.0) -> np.ndarray:
    """Atarigane: the hand gong of the festival band. open = 'chan' (rings),
    damped = 'chi' (the mallet left on the face). Tuned to G6 (KANE_F)."""
    r = np.array([1.0, 1.42, 2.08, 2.68, 3.35, 4.1, 5.05])
    a = np.array([1.0, .8, .65, .5, .38, .28, .2])
    d = (np.array([0.8, .55, .42, .33, .26, .2, .16]) if open_ else np.array([.07, .055, .045, .04, .033, .028, .024]))
    y = modal(f * r, a, d, 1.2 if open_ else 0.25, rng, beat=7)
    y = onto(y, hp(rng.standard_normal(n_of(0.004)), 3000) * np.exp(-tt(0.004) / 0.0008) * 1.2 * hit)
    return norm(y, 0.9) * (0.5 + 0.5 * hit)


def hachi(rng, dur: float = 2.4) -> np.ndarray:
    """Hand cymbals (chappa / nyo-hachi): a brassy crash with a slower wash."""
    n = n_of(dur)
    t = t_of(n)
    sq = sum(np.sign(np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28))) for f in (311.7, 457.3, 529.1, 701.9, 838.3, 1093.7))
    x = bp(sq / 6.0, 2800, 12000, 2) * np.exp(-t / 0.8) + 0.5 * hp(rng.standard_normal(n), 4500) * np.exp(-t / 0.55)
    bell = modal([2190, 3310, 4870], [0.4, 0.3, 0.2], [0.9, 0.6, 0.4], dur, rng, beat=4)
    return tailfade(norm(x + 0.5 * bell, 0.9), 0.3)


def dora(rng, f: float = 73.4, dur: float = 5.0) -> np.ndarray:
    """Dora gong: inharmonic modes, the upper ones blooming a moment late."""
    n = n_of(dur)
    t = t_of(n)
    ratios = (1.0, 1.52, 2.02, 2.61, 3.29, 4.03, 4.96, 6.11, 7.4)
    y = np.zeros(n)
    for i, r_ in enumerate(ratios):
        fr = f * r_ * (1 + 0.006 * np.exp(-t / 0.5))
        a = 1.0 / (1 + i * 0.45)
        bloom = 1 - np.exp(-t / (0.02 + 0.05 * i))
        y += a * bloom * (np.sin(2 * np.pi * phase_of(fr) + rng.uniform(0, 6)) +
                          0.5 * np.sin(2 * np.pi * phase_of(fr + rng.uniform(0.3, 1.2)) + rng.uniform(0, 6))) \
            * np.exp(-t / (dur * 0.35 / (1 + 0.22 * i)))
    mallet = lp(rng.standard_normal(n), 700) * np.exp(-t / 0.014) * 0.8
    return tailfade(norm(sat(y * 0.4 + mallet, 1.2), 0.9), 0.3)


# ── wood ──────────────────────────────────────────────────────────────────

def hyoshigi(rng, f: float = 2350.0, hit: float = 1.0) -> np.ndarray:
    """The yobidashi's clappers: two oak bars struck flat against each other.
    A very hard, piercing KAN - two slightly different bars a fraction of a
    millisecond apart, the crack of the contact, a little low knock."""
    n = n_of(0.35)
    y = np.zeros(n)
    for ff, off in ((f, 0), (f * 1.071, 0.0004)):
        bar = modal([ff, ff * 2.71, ff * 5.2], [1, 0.38, 0.13], [0.06, 0.024, 0.011], 0.3, rng, beat=9)
        i = n_of(off) if off else 0
        y[i:i + len(bar)] += bar[:n - i]
    t = t_of(n)
    crack = hp(rng.standard_normal(n), 2500) * np.exp(-t / 0.0008) * 1.4
    knock = modal([690, 1490], [1, 0.4], [0.014, 0.008], 0.35, rng, beat=4) * 0.5
    return norm(y + crack * hit + knock, 0.95) * (0.55 + 0.45 * hit)


def wood_block(rng, f: float = 620.0, dur: float = 0.15) -> np.ndarray:
    """Hinoki block / a wooden pin: a short hollow knock."""
    y = modal([f, f * 2.57, f * 4.1], [1, 0.5, 0.25], [0.035, 0.016, 0.01], dur, rng, beat=4)
    return norm(onto(y, strike(rng, 0.003, 800, 6000) * 0.6), 0.9)


# ── metal and bells ───────────────────────────────────────────────────────

def rin(f: float, dur: float, rng, hit: float = 1.0) -> np.ndarray:
    """Rin: the temple's bowl bell, struck on the rim - a pure, long, beating tone."""
    y = modal(f * np.array([1.0, 2.71, 5.15, 8.1, 11.6]), [1, .45, .22, .1, .05],
              np.array([3.0, 1.3, .65, .33, .18]) * min(1.0, dur / 3.0), dur, rng, beat=0.9, pair=0.3, align=True)
    return norm(onto(y, strike(rng, 0.003, 3000, 14000) * 0.4 * hit), 0.9)


def bonsho(f: float, dur: float, rng) -> np.ndarray:
    """Bonsho: the great temple bell, swung log against bronze. A hum an octave
    down, slow beating (unari), the log's dull thump."""
    r = np.array([0.5, 1.0, 1.19, 1.5, 2.0, 2.5, 2.92, 3.6, 4.4, 5.3])
    a = np.array([0.6, 1.0, 0.3, 0.42, 0.5, 0.25, 0.18, 0.12, 0.08, 0.05])
    d = np.array([0.55, 0.45, 0.3, 0.26, 0.2, 0.15, 0.12, 0.09, 0.07, 0.05]) * dur
    y = modal(f * r, a, d, dur, rng, beat=0.6, attack=0.003)
    n = len(y)
    t = t_of(n)
    log = lp(rng.standard_normal(n), 450) * np.exp(-t / 0.02) * 1.2 + thump(rng, f * 0.5, dur, 0.08, 0.6)[:n] * 0.6
    return tailfade(norm(y + log, 0.9), 0.3)


def suzu(rng, dur: float, rate: float = 45.0, f_lo: float = 3600, f_hi: float = 7600, shape=None) -> np.ndarray:
    """The shrine's suzu: a cluster of small round bells shaken on a rope.
    shape(u) scales the density over the clip (u = 0..1)."""
    n = n_of(dur)
    y = np.zeros(n)
    tpos = 0.0
    while True:
        tpos += rng.exponential(1 / rate)
        if tpos >= dur - 0.05:
            break
        g = shape(tpos / dur) if shape else 1.0
        if rng.random() > g:
            continue
        f = np.exp(rng.uniform(np.log(f_lo), np.log(f_hi)))
        b = modal([f, f * 1.73, f * 2.61], [1, 0.45, 0.25], [0.16, 0.08, 0.05], 0.4, rng, beat=12) * rng.uniform(0.3, 1.0)
        i = n_of(tpos)
        k = min(len(b), n - i)
        y[i:i + k] += b[:k]
    return y


def medallion(f: float, dur: float, rng, hit: float = 1.0) -> np.ndarray:
    """A heavy bronze prize medallion: a thick disc, a dense low ring under a
    bright strike."""
    y = modal(f * np.array([1, 1.55, 2.33, 3.21, 4.3]), [1, .7, .45, .25, .12],
              [0.32, 0.2, 0.12, 0.07, 0.045], dur, rng, beat=4)
    return norm(onto(y, strike(rng, 0.002, 4000, 15000) * 0.5 * hit), 0.9)


# ── strings ──────────────────────────────────────────────────────────────

def shamisen(f: float, dur: float, rng, decay: float = 0.9, sawari: float = 0.4, slap: float = 0.6,
             bright: float = 0.85, mute: float | None = None) -> np.ndarray:
    """Shamisen: a bright plucked string with the SAWARI - the low string
    grazing the neck, which turns every note into a buzzing, sustained
    'beee' - and the bachi striking the cat-skin face on every note (the
    percussive 'pa' of a tsugaru player)."""
    y = ks_pluck(f, dur, rng, decay=decay, bright=bright, pick=0.07)
    n = len(y)
    t = t_of(n)
    # sawari: a compressing waveshaper (sqrt) high-passed - odd harmonics that
    # decay at half the string's rate
    bz = hp(np.sign(y) * np.sqrt(np.abs(y)), 1700)
    y = y + sawari * bz * 0.8
    # the skin-covered body: a woody low-mid resonance and a nasal presence
    y = peq(y, 380, 4.0, 1.4)
    y = peq(y, 2700, 3.0, 1.1)
    y = lp(y, 7500)
    if mute is not None and mute < dur:
        k = n_of(mute)
        y[k:] *= np.exp(-t_of(n - k) / 0.03)
    pa = bp(rng.standard_normal(n), 700, 3800) * np.exp(-t / 0.005) + 0.7 * np.sin(2 * np.pi * 205 * t) * np.exp(-t / 0.012)
    return norm(y + slap * pa * 1.6, 0.95)


def koto(f: float, dur: float, rng, decay: float = 2.4, bright: float = 0.5, hit: float = 1.0,
         mute: float | None = None) -> np.ndarray:
    """Koto: a long silk-and-wood plucked string, picked with an ivory nail
    (tsume) - round body, a nail tick on top."""
    y = ks_pluck(f, dur, rng, decay=decay, bright=bright, pick=0.21, soft=0.12)
    n = len(y)
    t = t_of(n)
    y = peq(y, 260, 3.0, 1.0)
    y = peq(y, 1500, 2.0, 1.2)
    if mute is not None and mute < dur:
        k = n_of(mute)
        y[k:] *= np.exp(-t_of(n - k) / 0.05)
    nail = hp(rng.standard_normal(n), 3200) * np.exp(-t / 0.0015) * 0.35 * hit
    return norm(y + nail, 0.9)


def bass_koto(f: float, dur: float, rng, decay: float = 1.8, mute: float | None = None) -> np.ndarray:
    """Jushichigen, the 17-string bass koto: the low end of the ensemble."""
    y = ks_pluck(f, dur, rng, decay=decay, bright=0.32, pick=0.24, soft=0.5)
    t = t_of(len(y))
    y = y + 0.45 * np.sin(2 * np.pi * f * t) * np.exp(-t / (decay * 0.45))
    if mute is not None and mute < dur:
        k = n_of(mute)
        y[k:] *= np.exp(-t_of(len(y) - k) / 0.04)
    return norm(sat(lp(y, 2600), 1.4), 0.9)


# ── winds ─────────────────────────────────────────────────────────────────

def shakuhachi(notes, beat: float, rng, breath: float = 0.35, extra: float = 0.6) -> np.ndarray:
    """Shakuhachi phrase. notes: (start_beat, beats, name). One continuous
    breath line: every note is scooped up from below (meri -> kari), carries a
    slow vibrato (yuri) and a noisy, breathy onset (muraiki) - the resonator
    is band-pass noise that follows the pitch, so the air is IN the note."""
    total = max(s + d for s, d, _ in notes) * beat + 0.8
    n = n_of(total)
    t = t_of(n)
    pts = []
    env = np.zeros(n)
    chiff = np.zeros(n)
    for s, d, nn in notes:
        f = hz(nn)
        t0, t1 = s * beat, (s + d) * beat
        pts += [(t0, f * 2 ** (-0.7 / 12)), (t0 + 0.09, f), (max(t0 + 0.1, t1 - 0.06), f), (t1, f * 2 ** (-0.25 / 12))]
        i0, i1 = n_of(t0), n_of(t1)
        seg = adsr(i1 - i0 + n_of(0.35), 0.07, 0.35, 0.82, 0.13, (i1 - i0) / SR * 0.94)
        k = min(len(seg), n - i0)
        env[i0:i0 + k] = np.maximum(env[i0:i0 + k], seg[:k])
        ch = np.exp(-t_of(n_of(0.18)) / 0.05)
        k2 = min(len(ch), n - i0)
        chiff[i0:i0 + k2] = np.maximum(chiff[i0:i0 + k2], ch[:k2])
    pts.sort()
    fcur = glide_curve(pts, total)
    fcur = fcur * vibrato(n, 4.6, 0.0055, rng, delay=0.3, drift=0.5)
    ph = phase_of(fcur)
    tone = (np.sin(2 * np.pi * ph) + 0.3 * np.sin(4 * np.pi * ph + 0.3) + 0.11 * np.sin(6 * np.pi * ph + 1.1)
            + 0.04 * np.sin(8 * np.pi * ph))
    yuri = 1 + 0.07 * np.sin(2 * np.pi * 4.6 * t + 0.7)
    nz = rng.standard_normal(n)
    air = svf(nz, fcur, 12.0, 'bp') * 2.2 + svf(nz, 2 * fcur, 10.0, 'bp') * 0.8 + 0.035 * bp(nz, 1800, 6000)
    y = tone * env * yuri + breath * air * (env ** 0.8 + extra * chiff)
    return lp(y, 4600) * 0.8


def sho(freqs, dur: float, rng, attack: float = 0.7, release: float = 0.9) -> np.ndarray:
    """Sho: the gagaku mouth organ - a cluster of free reeds that swells in."""
    n = n_of(dur)
    t = t_of(n)
    y = np.zeros(n)
    for f in freqs:
        v = vibrato(n, rng.uniform(0.25, 0.5), 0.0015, rng)
        y += wt_osc('reed', f * v, rng.uniform()) + 0.5 * wt_osc('reed', f * 1.0035 * v, rng.uniform())
    e = np.clip(t / attack, 0, 1) ** 1.5 * np.clip((dur - t) / release, 0, 1)
    y = lp(y * e / len(freqs), 3400) + 0.05 * bp(rng.standard_normal(n), 400, 2500) * e
    return y * 0.6


# ── the ring ──────────────────────────────────────────────────────────────

def clay_stomp(rng, weight: float = 1.0) -> np.ndarray:
    """A bare foot slammed onto the packed clay of the dohyo: no ring at all -
    a dull, heavy boom, the slap of the sole, grit jumping."""
    n = n_of(1.1)
    t = t_of(n)
    boom = np.sin(2 * np.pi * phase_of(38 + 52 * np.exp(-t / 0.05))) * np.exp(-t / (0.16 + 0.06 * weight))
    body = bp(rng.standard_normal(n), 110, 900) * np.exp(-t / 0.03) * 2.2
    thwack = bp(rng.standard_normal(n), 420, 1900) * np.exp(-t / 0.018) * 1.4
    sole = bp(rng.standard_normal(n), 700, 3600) * np.exp(-t / 0.006) * 1.3
    platform = modal([96, 151, 233], [1, 0.6, 0.35], [0.14, 0.09, 0.06], 1.1, rng, beat=2) * 0.25
    grit = np.zeros(n)
    k = int(140 * weight)
    for _ in range(k):
        at = n_of(0.004 + rng.exponential(0.06))
        if at >= n - 200:
            continue
        g = rng.uniform(0.08, 0.45) * np.exp(-at / SR / 0.15)
        c = bp(rng.standard_normal(120), 2500, 9000) * np.exp(-np.arange(120) / 18)
        grit[at:at + 120] += g * c
    y = boom * 0.85 + body + thwack + sole + platform + grit
    return tailfade(norm(sat(y * 0.8, 1.4) * np.clip(t / 0.0006, 0, 1), 0.95), 0.25)


def palm_slap(rng, size: float = 1.0) -> np.ndarray:
    """An open palm (or a mawashi) slapped hard: skin crack, a fleshy smack,
    a low body thump."""
    n = n_of(0.5)
    t = t_of(n)
    crack = bp(rng.standard_normal(n), 1400, 7000) * np.exp(-t / 0.0035)
    smack = bp(rng.standard_normal(n), 300, 1600) * np.exp(-t / (0.012 + 0.006 * size)) * 1.3
    body = np.sin(2 * np.pi * phase_of(85 + 70 * np.exp(-t / 0.02))) * np.exp(-t / (0.05 + 0.03 * size)) * 0.9 * size
    return tailfade(norm(crack + smack + body, 0.95), 0.3)


def salt_spray(rng, dur: float = 1.2, density: float = 2600.0, throw_at: float = 0.12, land_at: float = 0.42) -> np.ndarray:
    """A handful of salt thrown across the ring: the arm's swing, thousands of
    grains hissing through the air, a dry patter as they land on clay. Stereo:
    the grains travel from left to right."""
    n = n_of(dur)
    t = t_of(n)
    u = t / dur
    fly = np.exp(-((t - throw_at - 0.12) / 0.11) ** 2)
    land = np.clip((t - land_at) / 0.05, 0, 1) * np.exp(-np.maximum(0, t - land_at) / 0.22)
    out = np.zeros((2, n))
    for ch in range(2):
        rate = density * (fly * (1.2 - 0.6 * ch + 0.3 * u) + 0.8 * land * (0.4 + 0.6 * ch)) / SR
        imp = (rng.random(n) < rate) * rng.uniform(-1, 1, n) * rng.uniform(0.2, 1.0, n)
        hiss_grains = bp(imp, 3500, 12000, 2) * 2.0
        tick = bp((rng.random(n) < rate * 0.4) * rng.uniform(-1, 1, n), 1800, 6000) * 1.4 * land
        out[ch] = hiss_grains * (fly + 0.4 * land) + tick
    swing = whoosh(rng, 0.38, 500, 2600, 1.0, peak=0.75)
    out[:, :len(swing)] += pan(swing * 0.5, -0.3)
    return out


def fan_swish(rng, dur: float = 0.24, f0: float = 900, f1: float = 4200) -> np.ndarray:
    """The gyoji's gunbai (a lacquered war fan) cutting the air: a quick swish
    with the flutter of its edge."""
    x = whoosh(rng, dur, f0, f1, 1.1, peak=0.55)
    t = t_of(len(x))
    return x * (1 + 0.35 * np.sin(2 * np.pi * 34 * t))


def paper(rng, dur: float = 0.12) -> np.ndarray:
    """Washi paper flicked / pressed: a soft crackle."""
    n = n_of(dur)
    t = t_of(n)
    imp = (rng.random(n) < 900 / SR) * rng.uniform(-1, 1, n)
    return bp(imp, 1200, 9000) * 3 * np.exp(-t / (dur * 0.4)) + 0.2 * bp(rng.standard_normal(n), 2000, 8000) * np.exp(-t / (dur * 0.3))


def door_rumble(rng, dur: float, f: float = 180.0) -> np.ndarray:
    """A heavy wooden sliding door running in its track: the roll, the
    lattice rattling, the paper panes humming."""
    n = n_of(dur)
    t = t_of(n)
    roll = lp(rng.standard_normal(n), f) * 2.0
    rattle = bp(rng.standard_normal(n), 600, 2200) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 17 * t + rng.uniform(0, 3)))) * 0.35
    hum = bp(rng.standard_normal(n), 250, 900) * 0.3
    return roll + rattle + hum


# ── the arena ─────────────────────────────────────────────────────────────

VOWELS = {  # F1, F2, F3 (Hz) and bandwidths
    'a': ((800, 110), (1250, 120), (2600, 170)),
    'o': ((520, 90), (880, 100), (2500, 160)),
    'e': ((560, 90), (1750, 110), (2550, 160)),
    'u': ((360, 80), (820, 100), (2350, 150)),
}


def voice_shout(rng, dur: float, f0: float, vowel: str = 'o', rise: float = 0.25, scale: float = 1.0,
                breath: float = 0.25) -> np.ndarray:
    """One member of the crowd: a glottal source with its own pitch contour
    ("oh!" rising and falling) through three vowel formants."""
    n = n_of(dur)
    t = t_of(n)
    u = t / dur
    contour = f0 * (1 + rise * np.sin(np.pi * np.clip(u * 1.3, 0, 1)) ** 1.5)
    contour *= 1 + 0.012 * lp(rng.standard_normal(n), 8) * 30
    src = wt_osc('glottal', contour, rng.uniform()) + breath * hp(rng.standard_normal(n), 900) * 0.6
    y = np.zeros(n)
    for (F, bw), g in zip(VOWELS[vowel], (1.0, 0.65, 0.3)):
        Fs = F * scale
        y += g * svf(src, np.full(n, Fs), Fs / (bw * scale), 'bp')
    e = np.clip(t / rng.uniform(0.03, 0.12), 0, 1) * np.clip((dur - t) / (0.15 + 0.25 * rng.random()), 0, 1)
    return y * e


def crowd(rng, dur: float, env_pts, voices: int = 40, claps: float = 0.0, whistles: int = 0,
          roar: float = 0.6, vowels=('o', 'a', 'o', 'e')) -> np.ndarray:
    """An arena crowd. env_pts: [(t, level 0..1), ...] - the swell. Voices
    start where the swell is high; the roar bed and the applause follow it."""
    n = n_of(dur)
    t = t_of(n)
    ts = np.array([p[0] for p in env_pts])
    ls = np.array([p[1] for p in env_pts])
    env = np.interp(t, ts, ls)
    out = np.zeros((2, n))
    # individual voices
    placed = 0
    tries = 0
    while placed < voices and tries < voices * 8:
        tries += 1
        at = rng.uniform(0, max(0.01, dur - 0.3))
        lvl = float(np.interp(at, ts, ls))
        if rng.random() > lvl:
            continue
        vd = rng.uniform(0.35, 1.3)
        vd = min(vd, dur - at)
        if vd < 0.2:
            continue
        female = rng.random() < 0.22
        f0 = rng.uniform(210, 330) if female else rng.uniform(105, 205)
        v = voice_shout(rng, vd, f0, vowels[rng.integers(len(vowels))], rng.uniform(0.1, 0.45),
                        1.17 if female else 1.0)
        v = v * rng.uniform(0.35, 1.0) * lvl / (np.max(np.abs(v)) + 1e-9)
        i = n_of(at)
        k = min(len(v), n - i)
        out[:, i:i + k] += pan(v[:k], rng.uniform(-0.85, 0.85))
        placed += 1
    out /= max(1.0, np.sqrt(voices) / 2.2)
    # the roar: the mass of voices too many to hear one by one
    if roar:
        for ch in range(2):
            nz = lp(rng.standard_normal(n), 3500)
            bed = np.zeros(n)
            for vw, g in (('a', 0.6), ('o', 0.8)):
                for (F, bw), gg in zip(VOWELS[vw], (1.0, 0.6, 0.25)):
                    am = 1 + 0.25 * lp(rng.standard_normal(n), 4) * 25
                    bed += g * gg * svf(nz, np.full(n, F * rng.uniform(0.95, 1.05)), F / (bw * 2.2), 'bp') * am
            out[ch] += roar * bed * env * 0.9
    # applause
    if claps:
        tpos = 0.0
        while True:
            tpos += rng.exponential(1 / max(1.0, claps))
            if tpos >= dur - 0.05:
                break
            lvl = float(np.interp(tpos, ts, ls))
            if rng.random() > lvl:
                continue
            m = n_of(0.03)
            c = bp(rng.standard_normal(m), rng.uniform(700, 1400), rng.uniform(3500, 7000)) * np.exp(-t_of(m) / 0.006)
            i = n_of(tpos)
            k = min(m, n - i)
            out[:, i:i + k] += pan(c[:k] * rng.uniform(0.1, 0.35), rng.uniform(-0.9, 0.9))
    # finger whistles
    for _ in range(whistles):
        wd = rng.uniform(0.35, 0.7)
        at = rng.uniform(0.2, max(0.25, dur - wd - 0.1))
        f0 = rng.uniform(1900, 2600)
        fc = glide_curve([(0, f0 * 0.82), (wd * 0.3, f0 * 1.12), (wd, f0 * 0.93)], wd)
        m = len(fc)
        w = np.sin(2 * np.pi * phase_of(fc * (1 + 0.01 * np.sin(2 * np.pi * 6.5 * t_of(m))))) \
            + 0.15 * bp(rng.standard_normal(m), 1800, 3800)
        w *= np.sin(np.pi * t_of(m) / wd) ** 0.6 * rng.uniform(0.05, 0.12)
        i = n_of(at)
        k = min(m, n - i)
        out[:, i:i + k] += pan(w[:k], rng.uniform(-0.7, 0.7))
    # a crowd dies away, it does not switch off: whatever the swell's last
    # point, the buffer ends in a raised-cosine release (a hard stop showed as
    # a vertical edge on every spectrogram, 2026-11-19)
    return tailfade(out, 0.15)


# ── finishing ─────────────────────────────────────────────────────────────

_PHONE_SOS = signal.butter(4, 350, 'highpass', fs=SR, output='sos')


def blended_m(x: np.ndarray) -> float:
    """Mean of full-band and phone-band (350 Hz high-pass) momentary max: a
    level that holds on headphones AND on a phone speaker, so a drum-heavy hit
    is not levelled into inaudibility on the platform most people play on."""
    return 0.5 * (loudness(x)['M'] + loudness(signal.sosfilt(_PHONE_SOS, st(x), axis=1))['M'])


BLEND_CAP_DB = 3.0


def finish(x: np.ndarray, target_m: float, ceiling: float = -1.6, hp_f: float = 30, tail: float = 0.03,
           glue: tuple | None = None, blend: bool = False) -> np.ndarray:
    """One-shot mastering: HP, optional glue, trim the silent tail, level by
    momentary max (or blended_m, capped at BLEND_CAP_DB over the target on the
    full band, so a sub-heavy hit is not pushed into the limiter), then
    look-ahead limit to the ceiling."""
    x = hp(st(x), hp_f)
    if glue:
        x = compress(x, *glue)
    a = np.max(np.abs(x), axis=0)
    idx = np.where(a > db(-60) * max(1e-9, a.max()))[0]
    if len(idx):
        x = x[:, :min(x.shape[1], idx[-1] + n_of(tail))]
    x = fade(x, 0.0008, min(tail, x.shape[1] / SR / 4))
    for _ in range(6):
        full = loudness(x)['M']
        gain = target_m - (blended_m(x) if blend else full)
        if blend:  # never more than 3 dB over target on full-band headphones
            gain = min(gain, target_m + BLEND_CAP_DB - full)
        x = x * db(gain)
        if true_peak(x) <= ceiling:
            break
        x = limit(x, ceiling - 0.15)
    if true_peak(x) > ceiling:
        x *= db(ceiling - true_peak(x))
    return x
