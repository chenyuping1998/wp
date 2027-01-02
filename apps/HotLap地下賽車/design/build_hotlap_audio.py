"""HOT LAP audio (2026-12-26): recordings from design/source/hotlap_audio/picks (PICKS.json) and wp/library/sounds
(VCSL / VSCO-2-CE / Kenney, all CC0) plus plucked-string modelling for the muted guitar and bass.
E minor. bgm_main 112 BPM, 32 bars of 4/4 = 128 beats, loops from sample 0 (tails are wrapped to the front).
usage: python design/build_hotlap_audio.py [cue ...]      -> design/source/hotlap_audio/out/*.ogg + manifest.json
"""
import json, sys, hashlib
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, lfilter, iirpeak, resample_poly

APP = Path(__file__).resolve().parents[1]; LIB = APP.parents[1] / "library/sounds"
SRC = APP / "design/source/hotlap_audio"; OUT = SRC / "out"; OUT.mkdir(exist_ok=True)
SR = 44100; R = np.random.default_rng(112); USED = {}

# ---- sources ------------------------------------------------------------------------------------------------
_c = {}
def load(p):
    p = Path(p)
    if p not in _c:
        x, sr = sf.read(p, always_2d=True); x = x.mean(1)
        if sr != SR: g = np.gcd(sr, SR); x = resample_poly(x, SR // g, sr // g)
        on = np.where(np.abs(x) > np.abs(x).max() * .02)[0]; _c[p] = x[max(0, on[0] - 60):] / np.abs(x).max()
        USED[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return _c[p]
pick = lambda n: load(SRC / f"picks/{n}.ogg")
raw = lambda n: load(LIB / f"cc0-raw/{n}.wav")
ken = lambda pack, n: load(next((LIB / f"kenney/{pack}").rglob(n + ".ogg")))
def rate(x, r): return np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x)
def semi(x, s): return rate(x, 2 ** (s / 12))
def filt(x, kind, f, o=2): return sosfilt(butter(o, np.array(f) / (SR / 2), kind, output="sos"), x)
hp = lambda x, f, o=2: filt(x, "high", f, o); lp = lambda x, f, o=2: filt(x, "low", f, o); bp = lambda x, a, b: filt(x, "band", (a, b))
def peakeq(x, f, q, db): b, a = iirpeak(f, q, SR); return x + (10 ** (db / 20) - 1) * lfilter(b, a, x)
def env(x, d, a=.002, rel=.04):
    n = int(d * SR); x = np.pad(x[:n], (0, max(0, n - len(x)))).copy()
    k = max(1, int(a * SR)); x[:k] *= np.linspace(0, 1, k); k = min(n, max(1, int(rel * SR))); x[-k:] *= np.linspace(1, 0, k) ** 1.6; return x
def hit(x, d, k=0, rel=.05):
    """`d` seconds from the k-th strongest attack"""
    e = np.convolve(np.abs(x), np.ones(220) / 220, "same")[::110]; rise = np.maximum(0, e[4:] - e[:-4]); at = 0
    for _ in range(k + 1): at = int(rise.argmax()); rise[max(0, at - 25):at + 25] = 0
    y = env(x[max(0, at * 110 - 60):], d, .001, rel); return y / np.abs(y).max()
def put(buf, x, t, g=1., pan=0., wrap=False):
    i = int(round(t * SR)); x = x * g
    s = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1) * 1.414 if x.ndim == 1 else x
    n = len(buf)
    if wrap: np.add.at(buf, np.arange(i, i + len(s)) % n, s)
    else: s = s[:max(0, n - i)]; buf[i:i + len(s)] += s
def mix(d, *layers):
    b = np.zeros((int(d * SR), 2))
    for l in layers: put(b, *l)
    return b
noise = lambda d: R.standard_normal(int(d * SR)) * .3
def whoosh(d, f0, f1, top=.5):
    x = noise(d); n = len(x); t = np.linspace(0, 1, n); out = np.zeros(n); K = 8
    for k in range(K):                                   # overlapping bands stand in for a swept filter
        c = f0 * (f1 / f0) ** (k / (K - 1)); w = np.clip(1 - abs(t * (K - 1) - k), 0, 1); out += bp(x, c * .75, min(c * 1.35, 18000)) * w
    return out * np.where(t < top, (t / top) ** 1.5, ((1 - t) / (1 - top)) ** 1.5) * 3
def room(x, wet=.12, d=.35, seed=5):
    r = np.random.default_rng(seed); n = int(d * SR); ir = r.standard_normal((n, 2)) * np.exp(-np.linspace(0, 6.5, n))[:, None]
    ir[:int(.008 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); m = len(x) + n; N = 1 << m.bit_length()
    w = np.fft.irfft(np.fft.rfft(x, N, axis=0) * np.fft.rfft(ir, N, axis=0), N, axis=0)[:m]
    return np.pad(x, ((0, n), (0, 0))) + wet * hp(w.T, 300).T

# ---- strings, amp, keys ----------------------------------------------------------------------------------------
_k = {}
def string(m, d, mute=0., bright=.5, seed=0):
    key = (m, round(d, 2), mute, bright, seed % 4)
    if key not in _k:
        r = np.random.default_rng(seed % 4 * 97 + m); f = 440 * 2 ** ((m - 69) / 12); n = int(d * SR); per = SR / f; N = int(per - .5); fr = per - .5 - N
        x = np.zeros(n); b = r.uniform(-1, 1, N + 1); b = lfilter([bright], [1, bright - 1], b); p = max(2, int(N * .13)); b = b - .9 * np.roll(b, p); x[:len(b)] = b[:n]
        g = 10 ** (-3 / (f * (2.6 if mute == 0 else .55 - .3 * mute))); a = np.zeros(N + 3); a[0] = 1
        a[N] -= g * .5 * (1 - fr); a[N + 1] -= g * .5; a[N + 2] -= g * .5 * fr
        y = lfilter([1], a, x); y /= np.abs(y).max(); _k[key] = env(y, d, .0006, min(.06, d / 3))
    return _k[key]
def amp(x, drive=6., tone=4200):
    x = hp(x, 110); x = peakeq(x, 700, 1.2, 4); y = resample_poly(x, 2, 1); y = np.tanh(y * drive + .12) - np.tanh(.12); y = resample_poly(y, 1, 2)[:len(x)]
    y = lp(hp(y, 90), tone, 4); return peakeq(peakeq(y, 2400, 1.5, 4), 420, 1.5, -2) * .6
def keys(m, d, v=.6): r = raw("VCSL/FMPiano_C4_vl3" if v > .7 else "VCSL/FMPiano_C3_vl2"); base = 60 if v > .7 else 48; return env(semi(r, m - base), d, .002, min(.3, d / 3))
def bass(m, d): p = env(semi(raw("VSCO-2-CE/BKCtbss_Pizz_A1_v1_rr1"), m - 45.38), d, .002, .05); s = string(m, d, .0, .35, m); y = .7 * p + .75 * s; return np.tanh(lp(y, 2600) * 1.7) * .7
def kick(v=1.):
    t = np.arange(int(.26 * SR)) / SR; s = np.sin(2 * np.pi * (48 * t + 5.2 * (1 - np.exp(-t * 34)))) * np.exp(-t * 15)
    return v * (.9 * s + .3 * env(semi(raw("VCSL/BDrumNew_hit_v5_rr1_Sum"), 5), .26)) + v * .22 * np.pad(hp(hit(ken("impact-sounds", "impactPlank_medium_000"), .03), 1800), (0, len(t) - int(.03 * SR)))
def snare(v=1.): return v * (env(raw("VCSL/snare_f1"), .19, .0005, .09) * .8 + np.pad(env(raw("VCSL/Clap_rr1"), .1), (0, int(.19 * SR) - int(.1 * SR))) * .35)
def hat(v=1., d=.05): return v * 1.5 * hp(env(raw("VCSL/HiHat_HitC_v3_rr1_Mid"), d, .0005, d * .7), 5000)
wrench = lambda v, k=0, s=0: v * hp(semi(hit(pick("coin_shimmer__2"), .16, k), s), 700)
ratchet = lambda v, k=0: v * hp(hit(pick("reel_stop__1"), .07, k), 1200)
air = lambda v, d=.09: v * hp(env(pick("nitro_hit__2"), d, .003, d * .6), 1800)

# ---- music -----------------------------------------------------------------------------------------------------
def finish(T, n, B, bars, drive=5, key=1.15, gtr=.5):
    S = B / 4
    if "--stems" in sys.argv: print({k: round(20 * np.log10(np.sqrt((v ** 2).mean()) + 1e-9), 1) for k, v in T.items()})
    def fx(tr, f):                                                    # filters run over two laps so the seam carries their state
        x = np.concatenate([T[tr], T[tr]]); return np.stack([f(x[:, 0]), f(x[:, 1])], 1)[n:]
    gl, gr = fx("gl", lambda x: amp(x, drive))[:, 0], fx("gr", lambda x: amp(x, 5.6, 3800))[:, 0]
    ld = fx("lead", lambda x: amp(x, 1.6, 5200)); ec = np.roll(ld, int(3 * S * SR), 0)[:, ::-1] * .28 + np.roll(ld, int(6 * S * SR), 0) * .12
    t = np.arange(n) / SR; trem = 1 + .16 * np.sin(2 * np.pi * t / (B * 2))[:, None]
    dry = T["drum"] * .95 + T["perc"] * 2.1 + fx("key", lambda x: lp(x, 3200)) * trem * key + ld * 1.05 + ec + np.stack([gl, gr * .3], 1) * gtr + np.stack([gl * .3, gr], 1) * gtr
    duck = np.ones(n)
    for b in range(bars):
        i = int(b * 4 * B * SR); d = np.exp(-np.arange(int(.18 * SR)) / (.06 * SR)); duck[i:i + len(d)] -= .35 * d
    m = dry + T["bass"] * .52 * duck[:, None]
    w = room(np.concatenate([m, m]), .1, .7)[n:2 * n]
    w = np.stack([hp(np.r_[c, c], 34)[n:] for c in w.T], 1)
    return w

def bgm_main():
    B = 60 / 112; bars = 32; n = int(round(bars * 4 * B * SR)); T = {k: np.zeros((n, 2)) for k in ("drum", "perc", "bass", "gl", "gr", "key", "lead")}
    r = np.random.default_rng(7); S = B / 4
    def at(bar, s): return (bar * 16 + s) * S + (.013 if s % 2 else 0) + r.uniform(0, .004)
    P = lambda tr, x, bar, s, g=1., pan=0.: put(T[tr], x, at(bar, s), g * r.uniform(.92, 1.), pan, True)
    #            root   chord (keys)          eight bars a section
    Em, C, D, Am, Bm, G = (40, (52, 59, 62, 67)), (36, (52, 55, 60, 64)), (38, (54, 57, 62, 66)), (33, (52, 57, 60, 64)), (35, (54, 59, 62, 66)), (43, (55, 59, 62, 66))
    form = [Em, Em, C, D, Em, Em, C, Bm] * 2 + [Am, Am, Em, Em, C, G, D, Bm] + [Em, Em, C, D, Em, G, C, Bm]
    riff = [(0, 0, 2), (3, 0, 1), (4, 12, 1), (6, 0, 2), (8, 0, 1), (10, 10, 1), (11, 12, 2), (14, 7, 2)]              # step, interval, length
    motif = [[(0, 71, 3), (3, 74, 3), (6, 76, 6)], [(4, 74, 2), (6, 71, 6)], [(0, 71, 3), (3, 72, 3), (6, 76, 4), (12, 74, 4)], [(0, 74, 3), (3, 69, 9)]]
    lead = [[(0, 76, 6), (6, 74, 2), (8, 72, 8)], [(4, 69, 4), (8, 72, 6)], [(0, 71, 6), (6, 74, 2), (8, 79, 8)], [(4, 76, 10)], [(0, 76, 4), (4, 79, 4), (8, 78, 8)], [(0, 74, 10)], [(0, 78, 4), (4, 76, 4), (8, 74, 8)], [(0, 71, 6), (8, 73, 3), (11, 75, 5)]]
    for b in range(bars):
        sec = b // 8; (root, chord) = form[b]; full = sec > 0; last = b % 8 == 7
        for s in ((0, 7, 10) if b % 2 == 0 else (0, 3, 10)): P("drum", kick(), b, s, 1 if s == 0 else .8)
        for s in (4, 12): P("drum", snare(), b, s, .8 if full else .55)
        if full and b % 2: P("drum", snare(.25), b, 15, .8)
        for s in range(0, 16, 2 if sec in (0, 2) else 1): P("drum", hat(1, .11 if s == 14 and b % 2 else .04), b, s, (.5 if s % 4 == 2 else .28 if s % 2 == 0 else .16), .25)
        if last:
            for i, s in enumerate((12, 13, 14, 15)): P("drum", semi(raw(f"VCSL/Darbuka_{1 + i}_hit_vl2_rr1")[:9000], -7), b, s, .5 + .08 * i, -.4 + .25 * i)
        # the workshop: ratchet, wrench, air tool in the gaps of the kit
        for s, x, g, p in ((2, ratchet(1, b % 3), .3, -.55), (9, ratchet(1, (b + 1) % 3), .22, .55), (6, wrench(1, b % 2, -3), .24 if b % 2 else 0, .6), (14, air(1), .3 if b % 4 == 3 else 0, -.6)): 
            if g: P("perc", x, b, s, g, p)
        for s, iv, ln in riff:                                       # bass carries the riff; two muted guitars double it from the second section
            m = root + iv if iv != 10 or root in (40, 33, 35) else root + 9
            if sec == 2 and s not in (0, 6, 8, 14): continue
            P("bass", bass(m if m >= 33 else m + 12, ln * S * (1.6 if sec == 2 else .95)), b, s, .85)
            if sec != 2 and (full or b >= 4):
                for tr, sd in (("gl", 1), ("gr", 2)):
                    P(tr, string(m + 12, ln * S * .95, .5, .55, sd + b), b, s, .75 if full else .5); P(tr, string(m + 19, ln * S * .9, .6, .5, sd + 2), b, s, .4)
        for s, d in (((0, 5), (6, 8)) if sec != 2 else ((0, 7), (8, 7))):
            for i, m in enumerate(chord): P("key", keys(m, d * S * 1.3, .5), b, s, .2 if s else .26, (i - 1.5) * .3)
        if sec in (1, 3):
            for s, m, ln in motif[b % 4]: P("lead", string(m - 12, ln * S * 1.5 + .2, 0, .6, 3), b, s, .55, .15); P("lead", keys(m, ln * S * 1.4, .8), b, s, .16, -.15)
        if sec == 2:
            for s, m, ln in lead[b % 8]: P("lead", string(m, ln * S * 1.25 + .15, 0, .65, 1), b, s, .6, .1); P("lead", keys(m + 12, ln * S * 1.2, .8), b, s, .1, -.3)
    return finish(T, n, B, bars)

def bgm_fs(role):
    """free spins, 126 BPM, 32 bars, same motif: Roxy = full kit, eighth-note chug, lead an octave up; Jade = half-lit, air tools, clean strings with echo"""
    hot = role == "roxy"; B = 60 / 126; bars = 32; n = int(round(bars * 4 * B * SR)); S = B / 4; T = {k: np.zeros((n, 2)) for k in ("drum", "perc", "bass", "gl", "gr", "key", "lead")}
    r = np.random.default_rng(11 if hot else 23)
    P = lambda tr, x, bar, s, g=1., pan=0.: put(T[tr], x, (bar * 16 + s) * S + r.uniform(0, .003), g * r.uniform(.92, 1.), pan, True)
    Em, C, D, Am, Bm, G = (40, (52, 59, 62, 67)), (36, (52, 55, 60, 64)), (38, (54, 57, 62, 66)), (33, (52, 57, 60, 64)), (35, (54, 59, 62, 66)), (43, (55, 59, 62, 66))
    form = ([Em, Em, G, D, Em, Em, C, D] * 2 + [C, C, D, D, Em, Em, Am, Bm] + [Em, G, C, D, Em, G, C, Bm]) if hot else ([Em, Em, Em, C, Am, Am, C, Bm] * 2 + [G, G, D, D, C, C, Am, Bm] + [Em, Em, C, G, Am, Em, C, Bm])
    motif = [[(0, 71, 3), (3, 74, 3), (6, 76, 6)], [(4, 74, 2), (6, 71, 6)], [(0, 71, 3), (3, 72, 3), (6, 76, 4), (12, 74, 4)], [(0, 74, 3), (3, 69, 9)]]
    climb = [[(0, 76, 4), (4, 79, 4), (8, 83, 8)], [(0, 81, 6), (6, 79, 2), (8, 76, 8)], [(0, 78, 4), (4, 81, 4), (8, 86, 8)], [(0, 83, 6), (8, 81, 8)]]
    chug = [(0, 0), (2, 0), (4, 12), (6, 0), (8, 0), (10, 10), (11, 12), (12, 0), (14, 7)]
    arp = (0, 2, 1, 3, 2, 1, 3, 2)
    for b in range(bars):
        sec = b // 8; root, chord = form[b]; last = b % 8 == 7; mel = sec in (1, 3)
        if hot:
            for s in (0, 4, 8, 12) if sec != 2 else (0, 8): P("drum", kick(), b, s, 1 if s % 8 == 0 else .82)
            if b % 2: P("drum", kick(), b, 14, .7)
            for s in (4, 12): P("drum", snare(), b, s, .92)
            for s in range(0, 16, 1 if mel else 2): P("drum", hat(1, .12 if s % 4 == 2 else .04), b, s, .55 if s % 4 == 2 else .3 if s % 2 == 0 else .15, .25)
            if last or b % 8 == 3 and sec > 0:
                for i, s in enumerate((10, 11, 12, 13, 14, 15)): P("drum", snare(.5 + .09 * i) if i % 2 else semi(raw(f"VCSL/Darbuka_{1 + i // 2}_hit_vl2_rr1")[:8000], -8), b, s, .8, -.4 + .16 * i)
            for s, k in ((2, 0), (7, 1), (10, 2)): P("perc", ratchet(1, (b + k) % 3), b, s, .22, -.55 if s < 8 else .55)
            if b % 2 == 0: P("perc", wrench(1, b // 2 % 2, -2), b, 6, .26, .6)
            for s, iv in chug:
                m = root + (iv if iv != 10 or root in (40, 33, 35) else 9); ln = 1 if s in (10, 11) else 2; m = m if m >= 33 else m + 12
                P("bass", bass(m, ln * S * .95), b, s, .85)
                if sec == 2 and s % 8: continue
                k = ln if sec != 2 else 7
                for tr, sd in (("gl", 1), ("gr", 2)):
                    mute = .45 if sec != 2 else 0; P(tr, string(m + 12, k * S * .95, mute, .62, sd + b), b, s, .8); P(tr, string(m + 19, k * S * .95, mute, .55, sd + 2), b, s, .5)
            for s in (0, 6, 12):
                for i, m in enumerate(chord): P("key", keys(m, 4 * S, .5), b, s, .17, (i - 1.5) * .3)
            for s, m, ln in (motif[b % 4] if mel else climb[b % 8 // 2] if sec == 2 and b % 2 == 0 else []):
                P("lead", string(m if sec != 2 else m - 12, ln * S * 1.4 + .15, 0, .7, 3), b, s, .62, .12); P("lead", keys(m, ln * S * 1.3, .8), b, s, .2, -.15)
        else:
            for s in ((0, 10) if b % 2 == 0 else (0, 7, 10)): P("drum", kick(), b, s, .95 if s == 0 else .7)
            P("drum", snare(), b, 8, .75); P("perc", air(1, .22), b, 8, .42, .15)
            if sec in (1, 3): P("drum", snare(.3), b, 15 if b % 2 else 5, .7)
            for s in range(0, 16, 2): P("drum", hat(1, .035), b, s, .32 if s % 4 == 2 else .16, .3)
            for s in (3, 6, 11, 14): P("perc", air(1, .06 if s != 14 else .16), b, s, .24 if (s + b) % 3 else .12, -.65 if s % 2 else .65)
            if b % 4 == 3:
                for i in range(4): P("perc", ratchet(1, i % 3), b, 12 + i, .18 + .05 * i, -.5 + .33 * i)
            if b % 4 == 1: P("perc", wrench(1, 1, 3), b, 13, .3, -.5)
            rr = root if root >= 33 else root + 12
            for s, iv, ln in ((0, 0, 6), (7, 0, 2), (10, 12, 1), (11, 7, 4)): P("bass", bass(rr + iv, ln * S * 1.1), b, s, .82)
            for i, a in enumerate(arp):
                P("key", keys(chord[a] + 12, 3 * S, .5), b, i * 2, .22 if i % 4 else .3, -.5 + i / 7); 
                if sec: P("key", string(chord[a] + 12, 2.6 * S, .25, .6, i), b, i * 2 + (1 if sec == 2 else 0), .2, .5 - i / 7)
            if sec in (1, 3) or (sec == 2 and b % 2 == 0):
                for s, m, ln in motif[b % 4]: P("lead", keys(m + 12, ln * S * 1.6, .9), b, s, .3, -.1); P("lead", string(m, ln * S * 1.8 + .2, 0, .55, 2), b, s, .42, .2)
            if b % 8 == 0 and b:
                for tr, sd in (("gl", 1), ("gr", 2)):
                    for iv in (12, 19, 24): P(tr, string(40 + iv, 14 * S, 0, .6, sd + iv), b, 0, .4)
    return finish(T, n, B, bars, 5.6, 1., .56) if hot else finish(T, n, B, bars, 3.4, 1.45, .4)
MUSIC = dict(bgm_main=(bgm_main, 112), bgm_fs_roxy=(lambda: bgm_fs("roxy"), 126), bgm_fs_jade=(lambda: bgm_fs("jade"), 126))

# ---- effects ---------------------------------------------------------------------------------------------------
E5 = 76; PEN = [0, 3, 5, 7, 10]
def lick(notes, d, drive=2.6, keyv=.25):
    b = np.zeros(int(d * SR)); k = b.copy()
    for t, m, ln in notes:
        for buf, x, g in ((b, string(m, ln, 0, .8, m), .8), (k, keys(m + 12, ln, .8), keyv)): i = int(t * SR); x = x[:len(buf) - i]; buf[i:i + len(x)] += x * g
    return amp(b, drive, 6500) + k
def tone(f0, f1, d): f = np.geomspace(f0, f1, int(d * SR)); p = 2 * np.pi * np.cumsum(f) / SR; return (np.sin(p) + .3 * np.sin(2 * p)) * .5
plate = lambda k, d=.3, s=0: semi(hit(ken("impact-sounds", f"impactMetal_{k}"), d, 0, d * .6), s)
SFX = {}
def cue(name, target=-17, gain=.8, important=False): return lambda f: SFX.__setitem__(name, (f, target, gain, important)) or f
cue("btn", -22)(lambda: mix(.12, (hit(pick("btn__1"), .1), 0, .8), (ratchet(1), .012, .35)))
cue("ui_chip", -23)(lambda: mix(.14, (semi(hit(pick("ui_chip__1"), .12), 2), 0, .8), (hat(1, .03), 0, .2)))
cue("ui_buy", -17, .8, True)(lambda: mix(.62, (hit(pick("ui_buy__1"), .2), 0, 1), (semi(env(pick("full_burn__1"), .6, .03, .3), 4), .08, .7), (hp(whoosh(.45, 1200, 5000), 900), .1, .4), (wrench(1), .1, .35)))
# Dry attacks sit on the contact frame. The longer existing cues carry
# the fire and pressure tails independently, even in a short volley.
@cue("burn_bite", -16.5, .8, True)
def burn_bite():
    return mix(.17, (env(kick(), .16, .001, .085), 0, .49),
               (hp(hit(pick("burn_wild__1"), .115), 1050), 0, 1.1),
               (hp(plate("heavy_001", .13, 3), 500), .005, .72), (hp(snare(), 1400), .008, .64))

@cue("nitro_crack", -17, .8, True)
def nitro_crack():
    return mix(.155, (hp(hit(pick("nitro_hit__2"), .12), 1250), 0, 1),
               (plate("light_002", .15, 6), 0, .8), (ratchet(.75, 1), .012, .8),
               (air(1, .1), .035, .55), (env(kick(), .12, .001, .08), 0, .38))

@cue("burn_charge", -18, .8, True)
def burn_charge():
    return mix(.28, (whoosh(.275, 600, 4300, .92), 0, 1),
               (gear(1.3, .27), 0, .4),
               *[(semi(ratchet(1, i % 3), 2*i), t, .36 + .09*i)
                 for i, t in enumerate((0, .095, .169, .221))])

@cue("burn_clutch", -16.8, .8, True)
def clutch():
    # One sharp pneumatic release, with a shorter low thump under the latch.
    return mix(.208, (hp(plate("medium_002", .142, 1), 840), 0, .85),
               (hp(hit(pick("burn_spread__1"), .145), 1400), .002, .92),
               (env(kick(), .157, .001, .083), .003, .4),
               (hp(snare(), 1500), .009, .56),
               (whoosh(.18, 3600, 850, .16), .008, .63))

@cue("spin", -15.5)
def launch():
    # The starter catches as the camera pushes in. Retain the V8 harmonics
    # and a short mechanical click for small speakers.
    motor = bend(pick("ui_buy__2"), .92, 1.24, .30)
    throttle = hit(pick("reel_tension__2"), .46, rel=.18)
    return mix(.78, (hit(pick("spin__2"), .13), 0, .26),
               (env(peakeq(hp(motor,115), 1350, .8, 4), .69, .009, .27), .01, 1.05),
               (hp(throttle,190), .14, .83),
               (whoosh(.39, 480, 4100, .58), .005, .73),
               (env(kick(), .18, .001, .12), .221, .48),
               (hp(plate("heavy_001", .21, 2), 650), .226, .42),
               (sweep(whoosh(.46, 3400, 560, .18), -.78, .76), .252, .76),
               (ratchet(1, 1), .007, .26))


def gear_stop(i):
    # Leave room between the teeth at a 117.5 ms turbo gap. Only the last
    # gear gets a full metal tail and the delayed latch of the transmission.
    last = i == 4
    d = .29 if last else .145
    pitch = (-2.5, -.8, 1.3, 3.1, 5)[i]
    body = plate("medium_00%d" % i, .23 if last else .122, pitch - 3)
    tooth = semi(hit(pick("reel_stop__1"), .095, 0, .042), pitch)
    attack = peakeq(tooth, 2150, .85, 3.5)
    layers = [(attack, 0, .88), (body, .006, .52),
              (env(kick(), .145 if last else .093, .001, .06), 0, .53 if last else .33),
              (hp(env(snare(), .064, .001, .044), 1150), .003, .38),
              (semi(ratchet(1, 1), pitch), .046, .26 if i % 2 else .38)]
    if last:
        layers += [(wrench(1, 1, -3), .092, .38), (air(1, .145), .066, .34)]
    return mix(d, *layers)


for i in range(5):
    cue(f"reel_stop_{i + 1}", (-16.5, -17.5, -16.5, -17, -15.5)[i], .8, True)(lambda i=i: gear_stop(i))
    cue(f"scatter_{i + 1}", -17, .8, True)(lambda i=i: mix(.62, (hit(pick("btn__1"), .1), 0, .9), (kick(1), .01, .6), (keys(76 + PEN[i], .55, .9), .015, .75), (string(64 + PEN[i], .5, 0, .8, i), .015, .4), (tone(659.3 * 2 ** (PEN[i] / 12), 659.3 * 2 ** (PEN[i] / 12), .16) * np.linspace(1, 0, int(.16 * SR)), .015, .3), (hat(1, .16), .01, .15 + .06 * i)))
cue("win_small", -17, .8, True)(lambda: room(mix(.62, (lick([(0, 71, .2), (.1, 74, .2), (.2, 76, .4)], .6), 0, 1), (snare(.5), 0, .4), (hat(1, .1), .2, .4)), .1, .25))
cue("win_medium", -16, .8, True)(lambda: room(mix(1.05, (lick([(0, 71, .2), (.134, 74, .2), (.268, 76, .25), (.402, 79, .6), (.402, 71, .6), (.402, 64, .6)], 1.02, 3.2), 0, 1), (kick(), 0, .6), (snare(.8), .402, .6), (wrench(1), .402, .4), (hat(1, .3), .402, .4)), .12, .3))
cue("burn_run", -18, .8, True)(lambda: mix(.2, (env(pick("burn_run__1"), .19, .004, .08), 0, .8), (env(pick("burn_run__2"), .19, .004, .08), 0, .4), (amp(string(64, .19, .3, .8, 1), 2.2, 6000), 0, .8)))
cue("burn_wild", -16, .8, True)(lambda: mix(.42, (env(pick("burn_wild__1"), .4, .002, .2), 0, .7), (hp(env(pick("burn_spread__1"), .4, .01, .25), 900), 0, 1.6), (plate("heavy_001", .3, 3), .04, .7), (whoosh(.3, 900, 5200, .25), 0, .5)))
cue("full_burn", -15, .85, True)(lambda: mix(1.05, (semi(env(pick("full_burn__1"), 1.2, .02, .3), 5), 0, .9), (rate(pick("win_big_to_max__3"), 1.5)[:int(.95 * SR)], 0, .4), (hp(env(pick("full_burn__2"), 1., .15, .35), 500), 0, 2.2), (whoosh(.8, 900, 8000, .6), 0, 1.3), (plate("heavy_000", .45, -2), .48, .8), (kick(), .48, .9), (hp(snare(), 600), .48, .6)))
cue("nitro_throw", -18)(lambda: mix(.38, (env(pick("nitro_throw__1"), .23), 0, .8), (whoosh(.36, 900, 3600, .5) * (1 + .7 * np.sin(2 * np.pi * 17 * np.arange(int(.36 * SR)) / SR)), 0, .8), (plate("light_001", .12, 6), 0, .25)))
for i, v in enumerate((2, 3, 5)):
    cue(f"nitro_hit_{v}", -17 + i, .8, True)(lambda i=i: mix(.45 + .13 * i, (plate("heavy_002", .35, 5 + 2 * i), 0, .8), (keys(76 + (0, 3, 7)[i], .4 + .1 * i, .9), 0, .4), (kick(), 0, .4 + .15 * i), (hp(env(pick(f"nitro_hit__{3 if i == 2 else 1}"), .4 + .13 * i, .006, .25), 1100), .03, .6 + .2 * i), (hp(noise(.3) * np.exp(-np.linspace(0, 6, int(.3 * SR))), 4500), .02, .3 + .2 * i)))
cue("overheat", -15, .8, True)(lambda: mix(.55, (plate("heavy_003", .25, 2), 0, .8), (hp(snare(), 500), 0, .7), (kick(), 0, .7), (hp(env(pick("nitro_hit__2"), .5, .004, .3), 1500), .02, 1), (tone(2100, 3000, .2) * np.hanning(int(.2 * SR)), .05, .3), (whoosh(.45, 5200, 1500, .12), 0, .8)))
cue("bigwin_hit", -14, .9, True)(lambda: room(mix(1.15, (env(pick("bigwin_hit__1"), 1., .001, .4), 0, .9), (env(pick("bigwin_hit__2"), .7, .001, .3), .015, .7), (kick(), 0, 1), (plate("heavy_004", .7, -5), 0, .8), (hp(env(pick("coin_shimmer__1"), 1., .001, .5), 1500), .06, .3), (hp(noise(.7) * np.exp(-np.linspace(0, 7, int(.7 * SR))), 3000), 0, .7), (amp(sum(string(m, 1.1, 0, .7, m) for m in (40, 47, 52)) / 2, 6), 0, .7)), .15, .5))
def win_big():
    B = 60 / 112; hits = [(0, (52, 59, 64)), (.75, (55, 62, 67)), (1.5, (57, 64, 69)), (2.5, (52, 59, 64, 71, 76))]
    b = mix(2.6, (env(pick("win_big_to_max__3"), 1.5, .05, .5), 0, .3))
    for i, (t, ch) in enumerate(hits):
        d = 1.2 if i == 3 else .3; g = amp(sum(string(m, d, 0, .75, m + i) for m in ch) / 2, 5, 5500)
        put(b, g, t * B, .85, -.3); put(b, np.roll(g, 420), t * B, .6, .5); put(b, kick(), t * B, .9); put(b, snare(), t * B, .6 if i else .3); put(b, hat(1, .35 if i == 3 else .1), t * B, .5)
        put(b, keys(ch[-1] + 12, d, .9), t * B, .35)
    return room(b, .14, .5)
cue("win_big", -14, .85, True)(win_big)


# ---- second batch (2026-12-27) ---------------------------------------------------------------------------------
def wrapped(d, *layers):
    b = np.zeros((int(round(d * SR)), 2))
    for l in layers: put(b, *l, wrap=True)
    return b
def sweep(x, p0, p1):                                                 # mono -> stereo, panned across
    p = (np.linspace(p0, p1, len(x)) + 1) * np.pi / 4; return np.stack([x * np.cos(p), x * np.sin(p)], 1) * 1.414
def bend(x, r0, r1, at=.5):                                           # playback rate glides from r0 to r1 around `at`: Doppler
    n = int(len(x) / max(r0, r1)); u = np.linspace(0, 1, n); return np.interp(np.cumsum(r1 + (r0 - r1) / (1 + np.exp((u - at) * 16))), np.arange(len(x)), x)
def loud(x, d):                                                       # the loudest `d` seconds
    w = int(d * SR); 
    if len(x) <= w: return x
    e = np.convolve(x ** 2, np.ones(w), "valid"); i = int(e.argmax()); y = x[i:i + w]; return y / np.abs(y).max()
def steady(x, d, seg=.5):                                             # an endless texture: random grains, equal-power overlap, wrapped
    n = int(round(d * SR)); b = np.zeros(n); k = int(seg * SR); h = k // 2; m = max(2, round(n / h)); w = np.sin(np.linspace(0, np.pi, k))
    for i in range(m): o = int(R.integers(0, max(1, len(x) - k))); g = x[o:o + k]; np.add.at(b, np.arange(i * n // m, i * n // m + len(g)) % n, g * w[:len(g)])
    return b
burst = lambda d, f, k=6.: hp(noise(d) * np.exp(-np.linspace(0, k, int(d * SR))), f)
chordg = lambda ms, d, drive=5., br=.72, s=0: amp(sum(string(m, d, 0, br, m + s) for m in ms) / 2, drive, 5600)
rpg = lambda n, d, s=0: semi(env(ken("rpg-audio", n), d, .002, d * .4), s)
gear = lambda r, d: env(rate(pick("win_big_to_max__3"), r), d, .03, d * .4)
BT = 60 / 112
cue("reel_tension", -20)(lambda: wrapped(4 * BT, (steady(hp(pick("reel_tension__1"), 90), 4 * BT), 0, .5), (steady(hp(pick("win_big_to_max__3"), 400), 4 * BT, .4), 0, .5),
    *[(ratchet(1, i % 3), i * BT / 4, .3 if i % 4 else .55, -.4 if i % 2 else .4) for i in range(16)], *[(kick(.8), i * BT / 2, .5 if i % 2 else .8) for i in range(8)], *[(string(64 if i < 8 else 67, BT / 4, .4, .8, i), i * BT / 4, .3) for i in range(16)]))
cue("line_draw", -18)(lambda: mix(.22, (string(76, .2, 0, .85, 1), 0, .7), (keys(76, .2, .9), 0, .5), (ratchet(1, 2), 0, .25)))
cue("line_lights", -21)(lambda: mix(.62, *[(hit(pick("btn__1"), .07, 0), i * .085, .5 + .1 * i, -.6 + .3 * i) for i in range(5)], *[(keys(m, .3, .9), i * .085 + .01, .3, -.6 + .3 * i) for i, m in enumerate((64, 71, 76, 79, 83))], (hp(env(pick("line_lights__1"), .6, .15, .3), 700), 0, .3)))
cue("win_rollup_loop", -23)(lambda: wrapped(2 * BT, *[(ratchet(1, i % 3), i * BT / 8, .7 if i % 4 == 0 else .4, -.3 + .2 * (i % 4)) for i in range(16)], *[(keys(m, .16, .9), i * BT / 4, .3, .2) for i, m in enumerate((76, 79, 83, 79, 76, 79, 86, 83))], (steady(hp(pick("win_rollup__1"), 1500), 2 * BT, .3), 0, .25)))
cue("win_rollup_end", -17)(lambda: room(mix(.62, (chordg((52, 59, 64, 71), .55, 3.4), 0, .8), (keys(88, .5, .9), 0, .4), (snare(.8), 0, .5), (kick(), 0, .5), (plate("medium_001", .3, 4), 0, .35)), .1, .25))
cue("coin_shimmer", -19)(lambda: mix(1.05, (hp(env(pick("coin_shimmer__1"), 1., .001, .5), 1200), 0, .5, -.3), (hp(semi(env(pick("coin_shimmer__2"), 1., .001, .4), 4), 900), .06, .5, .35), *[(keys(m, .3, .9), .05 + i * .11, .22, -.4 + .16 * i) for i, m in enumerate((88, 91, 95, 91, 98, 95))]))
def win_tier(l):                                                      # 1 super, 2 mega, 3 epic, 4 max: the motif, one gear higher each time
    B = 60 / 112; up = (0, 0, 3, 5, 7)[l]; end = (2.5, 3., 3., 3.25, 3.5)[l]; d = end * B + 1.25
    b = mix(d, (gear(1 + .17 * l, min(d - .1, 1.5)), 0, .32), (hp(whoosh(end * B, 500, 6000 + 1500 * l, .96), 700), 0, .25 + .08 * l))
    hits = [(0, (52, 59, 64)), (.75, (55, 62, 67)), (1.5, (57, 64, 69))] + ([(2.25, (59, 66, 71))] if l >= 1 else []) + ([(2.75, (62, 69, 74))] if l >= 3 else []) + [(end, (52, 59, 64, 71, 76))]
    for i, (t, ch) in enumerate(hits):
        fin = i == len(hits) - 1; dd = 1.2 if fin else .3; ch = tuple(m + (up if not fin else (0, 0, 3, 5, 12)[l] % 12) for m in ch); g = chordg(ch, dd, 5 + .4 * l, .75, i)
        put(b, g, t * B, .85, -.35); put(b, np.roll(g, 420), t * B, .6, .55); put(b, kick(), t * B, .95); put(b, snare(), t * B, .75); put(b, burst(.8 if fin else .15, 4200), t * B, .7 if fin else .3); put(b, keys(ch[-1] + 12, dd, .9), t * B, .35)
        if l >= 2: put(b, chordg((ch[0] - 12, ch[0] - 5), dd, 6), t * B, .5)
        if fin:
            put(b, plate("heavy_004", .8, -4 + l), t * B, .5)
            if l >= 2: put(b, env(pick("bigwin_hit__2"), .7, .001, .4), t * B, .45)
            if l >= 3: put(b, hp(env(pick("fg_trigger__2"), 1.1, .01, .6), 500), t * B, .5)
    for i, (t, m) in enumerate(((0, 71), (.75, 74), (1.5, 76), (2.25, 79))): put(b, amp(string(m + up, .5, 0, .8, i), 2.4, 6500), t * B, .5 + .06 * l, .1)
    for i in range(2 + 2 * l): put(b, snare(.35 + .5 * i / (2 + 2 * l)), (end - (2 + 2 * l - i) / (4 if l < 3 else 8)) * B, .8, -.3 + .1 * i)
    return room(b, .15, .55)
for i, k in enumerate(("win_super", "win_mega", "win_epic", "win_max")): cue(k, -14 + .3 * i, .85, True)(lambda i=i: win_tier(i + 1))
cue("win_panel", -17, .8, True)(lambda: room(mix(1., (env(pick("amb_chain__1"), .5, .001, .2), 0, .45, .3), (plate("heavy_001", .5, -1), .1, .8), (kick(), .1, .7), (chordg((52, 59, 64), .8, 3.6), .1, .6), (keys(83, .7, .9), .1, .3), (hp(snare(), 700), .1, .5)), .12, .35))
def win_cap():
    b = mix(2.4, *[(env(pick("bigwin_hit__2"), .6, .001, .3), t, .6, p) for t, p in ((0, 0), (.2, -.6), (.4, .6))], (env(pick("bigwin_hit__1"), 1., .001, .4), 0, .8), (hp(env(pick("fg_trigger__2"), 2., .02, 1.), 400), 0, .55), (gear(1.7, 1.4), .05, .35), (burst(1.6, 3000, 5), 0, .8), (plate("heavy_004", 1., -5), 0, .8))
    for t, ch in ((0, (40, 47, 52, 59, 64)), (.4, (43, 50, 55, 62, 67)), (.8, (40, 47, 52, 64, 71, 76))):
        g = chordg(ch, 1.4 if t == .8 else .35, 6); put(b, g, t, .8, -.4); put(b, np.roll(g, 400), t, .65, .5); put(b, kick(), t, 1); put(b, snare(), t, .8); put(b, keys(ch[-1] + 12, 1., .9), t, .35)
    return room(b, .18, .6)
cue("win_cap", -13, .9, True)(win_cap)
def fg_trigger():
    b = mix(2.7, (hp(env(pick("fg_trigger__2"), 1.1, .005, .5), 250), 1.6, .9), (gear(1.5, 1.), 1.55, .4), (sweep(whoosh(.9, 500, 7000, .35), -.6, .8), 1.6, .8), (rate(pick("ui_buy__2"), 1.1)[:int(1.4 * SR)] * np.linspace(.3, 1, int(1.4 * SR)), .1, .22))
    for i, t in enumerate((0, .48, .96)):                              # three red lights
        for l in ((hit(pick("fg_trigger__1"), .12), t, .5, -.5 + .5 * i), (hit(pick("btn__1"), .1), t, .8, -.5 + .5 * i), (kick(), t, .65), (keys(76, .4, .9), t, .7, -.5 + .5 * i), (tone(659.3, 659.3, .32) * np.linspace(1, 0, int(.32 * SR)), t, .4, -.5 + .5 * i)): put(b, *l)
    for l in ((hit(pick("btn__1"), .1), 1.44, 1.), (kick(), 1.6, 1.), (snare(), 1.6, .8), (chordg((52, 59, 64, 71, 76), 1., 5), 1.6, .75), (keys(88, .9, .9), 1.6, .4), (burst(.7, 3500), 1.6, .5)): put(b, *l)
    return room(b, .1, .35)
cue("fg_trigger", -15, .85, True)(fg_trigger)
cue("fg_intro", -17, .8, True)(lambda: room(mix(2., (hp(env(pick("amb_chain__1"), 1.2, .02, .3), 600), 0, .35, -.4), (hp(steady(pick("win_rollup__1"), .9, .2), 1800) * np.linspace(.3, 1, int(round(.9 * SR))), 0, .3, .3), (plate("heavy_003", .5, -3), .92, .7), (rate(pick("ui_buy__2"), 1.25)[:int(1.4 * SR)], .5, .45), (kick(), .92, .8), (snare(), .92, .6), (chordg((52, 59, 64), .9, 4.4), .92, .7), (lick([(.92, 71, .2), (1.09, 74, .2), (1.26, 76, .6)], 1.95), 0, .8)), .12, .4))
def transition():
    x = bend(loud(hp(pick("transition__2"), 160), 1.45), 1.12, .86, .48); x = x * np.interp(np.linspace(0, 1, len(x)), (0, .42, .55, 1), (.12, 1, .9, 0)) ** 1.3
    e = bend(rate(loud(pick("win_big_to_max__3"), 1.8), 1.3), 1.15, .82, .48); e = e[:len(x)] * np.interp(np.linspace(0, 1, min(len(e), len(x))), (0, .45, 1), (.1, 1, 0))
    return mix(1.25, (sweep(x, -.95, .95), 0, 1.), (sweep(e, -.95, .95), 0, .5), (sweep(whoosh(1.15, 900, 4200, .45), -.9, .9), 0, .8))
cue("transition", -17, .8, True)(transition)
buzz = lambda f, d: env(lp(np.sign(np.sin(2 * np.pi * f * np.arange(int(d * SR)) / SR)), 3800) * .4, d, .004, .03)
cue("red_lock", -16, .8, True)(lambda: room(mix(.9, (hit(pick("btn__1"), .1), 0, .9), (plate("heavy_002", .35, -1), .01, .8), (kick(), .01, .9), (hp(env(pick("red_lock__1"), .22, .004, .05), 500), .04, .55), (hp(env(pick("red_lock__1"), .3, .004, .1), 500), .34, .55), (chordg((52, 58, 64), .3, 4), .04, .4), (chordg((52, 58, 64), .4, 4), .34, .4), (buzz(329.6, .2), .04, .18), (buzz(329.6, .28), .34, .18)), .08, .25))
cue("red_respin", -18)(lambda: mix(.45, (hit(pick("red_respin__1"), .15), 0, .8), (semi(hit(pick("spin__2"), .3), 3), .03, .7), (whoosh(.4, 700, 5200, .4), .03, .7), (gear(1.6, .4), .02, .35)))
cue("burn_spread", -17, .8, True)(lambda: mix(.44, (sweep(env(semi(pick("burn_run__2"), -2), .42, .01, .2), -.4, .4), 0, .8), (hp(env(pick("burn_spread__1"), .42, .06, .2), 900), 0, 1.5), (whoosh(.4, 800, 4600, .5), 0, .6), (amp(string(64, .4, 0, .75, 2), 2.4, 6000), 0, .5)))
cue("sticky_lock", -18)(lambda: mix(.32, (wrench(1), 0, .8), (hit(pick("sticky_lock__1"), .22), 0, .6), (plate("medium_002", .22, 1), .055, .6), (ratchet(1, 1), .1, .5), (kick(.8)[:int(.2 * SR)], .055, .4)))
cue("nitro_stack", -18)(lambda: mix(.5, (whoosh(.3, 1200, 7000, .8), 0, .7), (tone(420, 1318.5, .26) * np.linspace(.2, 1, int(.26 * SR)), 0, .3), (keys(76, .32, .9), .18, .8), (plate("light_002", .2, 5), .18, .4), (hp(env(pick("nitro_stack__1"), .3, .002, .15), 700), .16, .4)))
cue("nitro_win", -17)(lambda: room(mix(.62, (air(1, .3), 0, .6), (plate("medium_003", .3, 7), 0, .5), *[(keys(m, .45, .9), i * .07, .5, -.3 + .2 * i) for i, m in enumerate((76, 83, 88, 91))], (amp(string(76, .5, 0, .8, 1), 2.4, 6500), 0, .5), (hp(env(pick("nitro_win__1"), .5, .02, .3), 900), .05, .35)), .1, .25))
horn = lambda d: hp(env(pick("act_h1__1"), d, .006, .03), 350)
cue("act_h1", -17)(lambda: mix(.76, (env(pick("burn_run__2"), .3, .004, .15), 0, .5), (horn(.09), .27, .7), (horn(.18), .56, .8)))
cue("act_h2", -18)(lambda: mix(.7, (tone(700, 2600, .42) * np.linspace(.1, 1, int(.42 * SR)) ** 1.5, 0, .22), (whoosh(.42, 700, 5000, .95), 0, .8), (hp(env(pick("nitro_hit__3"), .28, .003, .2), 1400), .41, .8), (gear(1.5, .45), 0, .3)))
cue("act_h3", -18)(lambda: mix(.55, (hp(hit(pick("act_h3__2"), .12), 900), 0, 1.1), (hp(rpg("beltHandle1", .2, 3), 700), .02, .5), (hp(hit(ken("impact-sounds", "impactPlank_medium_002"), .09), 500), .05, .4), (hp(hit(pick("act_h3__2"), .12), 900), .34, 1.1), (hp(hit(ken("impact-sounds", "impactPlank_medium_001"), .12), 350), .36, .45), (hp(hit(pick("act_driver__2"), .1), 1200), .35, .6)))
cue("act_h4", -17)(lambda: mix(.7, (hp(steady(pick("win_rollup__1"), .42, .12), 1200) * np.linspace(1, .5, int(round(.42 * SR))), 0, .5), (env(pick("burn_run__1"), .24, .01, .14), .38, .9), (wrench(1), .42, .3)))
cue("act_w_roxy", -16)(lambda: mix(.7, (env(pick("burn_run__2"), .5, .004, .3), 0, .7), (hp(env(pick("burn_spread__1"), .55, .03, .3), 900), .05, 1.2), (amp(string(64, .5, 0, .8, 1), 3.2, 6200), .02, .7), (amp(string(71, .4, 0, .8, 2), 3.2, 6200), .12, .6), (gear(1.45, .5), 0, .35)))
cue("act_w_jade", -16)(lambda: mix(.7, (plate("medium_002", .3, 9), 0, .5), (air(1, .3), .05, .8), (keys(83, .5, .9), .02, .5, -.3), (keys(88, .5, .9), .12, .45, .3), (hp(env(pick("nitro_hit__3"), .4, .04, .3), 2200), .18, .5), (ratchet(1, 2), .3, .4)))
cue("act_s", -16)(lambda: mix(.6, *[(hit(pick("btn__1"), .08), i * .13, .6, -.4 + .4 * i) for i in range(3)], *[(keys(m, .3, .9), i * .13 + .005, .5, -.4 + .4 * i) for i, m in enumerate((71, 71, 83))], (hp(env(pick("red_respin__1"), .3, .003, .2), 900), .26, .3)))
cue("act_low", -19)(lambda: mix(.4, (wrench(1, 1, 4), 0, .6), (plate("light_003", .18, 3), .01, .4), (ratchet(1, 1), .11, .5), (ratchet(1, 2), .17, .35)))
cue("pick_roxy", -18)(lambda: mix(.8, (rpg("handleSmallLeather", .35), 0, .8), (hit(pick("ui_buy__1"), .15), .2, .7), (gear(1.4, .5), .26, .55), (amp(string(64, .45, 0, .8, 1), 3, 6000), .3, .6), (amp(string(71, .4, 0, .8, 1), 3, 6000), .38, .5)))
cue("pick_jade", -18)(lambda: mix(.8, (rpg("handleSmallLeather2", .35), 0, .8), *[(ratchet(1, i % 3), .16 + i * .045, .4 + .07 * i) for i in range(5)], (air(1, .3), .4, .7), (keys(76, .4, .9), .4, .5), (keys(83, .35, .9), .47, .45)))
cue("act_roxy", -20)(lambda: mix(.5, (hp(env(pick("act_driver__1"), .4, .005, .2), 250), 0, .7), (rpg("clothBelt", .3, 1), .03, .5), (wrench(1), .2, .4)))
cue("act_jade", -20)(lambda: mix(.5, (hp(env(pick("act_driver__2"), .3, .005, .15), 300), 0, .5), (rpg("beltHandle2", .25), .04, .5), (ratchet(1), .16, .5), (ratchet(1, 1), .21, .5), (air(1, .14), .27, .4)))
cue("driver_win_roxy", -19)(lambda: mix(.62, (rpg("clothBelt2", .3), 0, .7), (hit(ken("impact-sounds", "impactPlank_medium_003"), .1), .12, .5), (horn(.08), .24, .4), (gear(1.75, .36), .24, .6), (wrench(1, 1, 2), .2, .35)))
cue("driver_win_jade", -19)(lambda: mix(.62, (rpg("cloth3", .25), 0, .6), *[(ratchet(1, i % 3), .1 + i * .035, .3 + .06 * i) for i in range(6)], (plate("light_004", .25, 7), .33, .6), (air(1, .22), .34, .5)))
def amb_bed():                                                        # 24 s under the flyover: rain on the deck, far traffic, a lamp tube, drips
    d = 24.; t = np.arange(int(d * SR)) / SR; a = steady(lp(pick("amb_bed__1"), 7000), d, 2.5); a2 = steady(lp(pick("amb_bed__1"), 7000), d, 2.2); w = steady(pick("amb_bed__2"), d, 3.); c = steady(lp(pick("transition__1"), 900), d, 2.)
    hum = sum(np.sin(2 * np.pi * 120 * k * t) / k ** 1.4 for k in (1, 2, 3, 4, 6, 10)) * (1 + .15 * np.sin(2 * np.pi * t * 3 / d))
    b = wrapped(d, (a, 0, .4, -.7), (a2, 0, .4, .7), (w, 0, .5), (c * (1 + .5 * np.sin(2 * np.pi * t * 2 / d)), 0, .5, .2), (hum, 0, .012, .5))
    for i in range(9): put(b, lp(hit(pick("amb_drip__1"), .25, i % 3), 5000), float(R.uniform(0, d)), .05, float(R.uniform(-.8, .8)), True)
    return b
cue("amb_bed", -31, .48)(amb_bed)
far = lambda x, cut=3800: room(mix(len(x) / SR, (lp(x, cut), 0, 1)), .3, .6)
cue("amb_car", -32, .4)(lambda: far(env(bend(pick("amb_car__1"), 1.06, .92), 3., .6, 1.4), 2600) + 0)
cue("amb_drip", -33, .4)(lambda: far(env(pick("amb_drip__1"), .7, .002, .4)))
cue("amb_tool", -33, .37)(lambda: far(np.concatenate([ratchet(1, i % 3) for i in range(6)] + [np.zeros(3000), wrench(.6)])))
cue("amb_chain", -33, .4)(lambda: far(env(semi(pick("amb_chain__1"), -3), 1.2, .02, .6)))
cue("amb_steam", -34, .38)(lambda: far(env(pick("amb_steam__1"), 1.6, .05, 1.), 5000))
def amb_static():                                                     # between stations: hiss with a few crackles, no voice
    n = int(1.2 * SR); x = bp(noise(1.2), 900, 3400) * (.5 + .5 * np.interp(np.arange(n), np.linspace(0, n, 14), R.uniform(0, 1, 14))); x = env(x, 1.2, .01, .1)
    for _ in range(9): i = int(R.integers(0, n - 4000)); c = hp(hit(pick("amb_radio_static__1"), .04), 1200); x[i:i + len(c)] += c * .5
    return far(x)
cue("amb_radio_static", -36, .4)(amb_static)
LOOPS = {"reel_tension", "win_rollup_loop", "amb_bed"}

# ---- write -----------------------------------------------------------------------------------------------------
def lufsish(x):                                                       # K-weighted level of the loud part, good enough to match cues
    y = np.stack([hp(peakeq(c, 3500, .5, 3), 80) for c in x.T], 1); w = max(1, min(len(y), int(.1 * SR))); p = np.convolve((y ** 2).sum(1), np.ones(w) / w, "valid")
    return -.7 + 10 * np.log10(np.mean(p[p > p.max() * .1]) + 1e-12)
def master(x, target):
    x = x * 10 ** ((target - lufsish(x)) / 20); c = 10 ** (-1.6 / 20); k = .7 * c; a = np.abs(x)
    return np.where(a > k, np.sign(x) * (k + (c - k) * np.tanh((a - k) / (c - k))), x)
def above1k(x): s = np.abs(np.fft.rfft(x.mean(1))) ** 2; f = np.fft.rfftfreq(len(x), 1 / SR); return round(100 * s[f > 1000].sum() / s[f > 60].sum())
def encode(n, x):                                                     # libsndfile's vorbis writer dies on long buffers
    import imageio_ffmpeg, subprocess
    w = OUT / f"{n}.wav"; sf.write(w, x, SR, subtype="FLOAT")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(w), "-c:a", "libvorbis", "-q:a", "4", str(OUT / f"{n}.ogg")], check=True); w.unlink()
LINES = "opening pick cast moon fg fgexit idle1 idle2 idle3 spin1 spin2 spin3 inside1 inside2 inside3 inside4".split()
TAKES = {"roxy": "music-44s-6a2243b2f031.wav", "jade": "music-44s-0f158fb35120.wav"}
VOICES = {f"voice_{line}_{role}": (file, i) for role, file in TAKES.items() for i, line in enumerate(LINES)}


def driver_line(n):
    file, i = VOICES[n]
    source = APP / "design/driver-voices" / file
    # Each dry take has clean pauses on a 2.75 s grid. Keep breaths and unvoiced consonants.
    with sf.SoundFile(source) as take:
        frames = round(take.samplerate * 2.75)
        take.seek(i * frames)
        raw = take.read(frames, always_2d=True).mean(1)
        x = resample_poly(raw, SR, take.samplerate)
    # Keep the attack of Roxy's voiced lines; Jade's whisper already has a strong presence band.
    x = peakeq(hp(x, 84), 2600, .85, .4 if n.endswith("_jade") else 2.2)
    x[:int(.09 * SR)] = 0
    active = np.flatnonzero(np.abs(x) > np.max(np.abs(x)) * .006)
    x = x[max(0, active[0] - int(.065 * SR)):active[-1] + int(.11 * SR)]
    if len(x) > 2 * SR:
        # Preserve pitch and the last consonant while fitting the two-second cue slot.
        import imageio_ffmpeg, subprocess
        pcm = ["-f", "f32le", "-ar", str(SR), "-ac", "1"]
        cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", *pcm, "-i", "pipe:0",
               "-af", f"atempo={len(x) / (1.95 * SR):.6f}", *pcm, "pipe:1"]
        x = np.frombuffer(subprocess.check_output(cmd, input=x.astype("<f4").tobytes()), "<f4").astype(float)
        if len(x) > 2 * SR: raise ValueError(f"{n} exceeds 2 s")
    x[:441] *= np.linspace(0, 1, 441)
    x[-1323:] *= np.linspace(1, 0, 1323)
    x = master(x[:, None], -16)
    sf.write(OUT / f"{n}.ogg", x, SR, format="OGG", subtype="VORBIS")
    meta = dict(seconds=round(len(x) / SR, 3), gain=1, above1k=above1k(x))
    return n, meta, {file: hashlib.sha256(source.read_bytes()).hexdigest()}


def render(n):
    """one file; runs in a worker process. The noise generator is seeded per cue, so a single cue rebuilds identically."""
    global R
    import zlib; R = np.random.default_rng(zlib.crc32(n.encode())); USED.clear(); _c.clear()
    if n in VOICES: return driver_line(n)
    if n in MUSIC:
        f, bpm = MUSIC[n]; x = master(f(), -17.5); encode(n, x)
        return n, dict(bpm=bpm, beat=60 / bpm, beats=128, samples=len(x), gain=.8, loop=True, above1k=above1k(x)), dict(USED)
    f, target, gain, imp = SFX[n]; x = master(f(), target); loop = n in LOOPS
    if not loop: k = int(.02 * SR); x[-k:] *= np.linspace(1, 0, k)[:, None]
    if len(x) > 4 * SR: encode(n, x)
    else: sf.write(OUT / f"{n}.ogg", x, SR, format="OGG", subtype="VORBIS")
    m = dict(seconds=round(len(x) / SR, 3), gain=gain, important=imp, above1k=above1k(x))
    if loop: m.update(loop=True, samples=len(x))
    return n, m, dict(USED)
def main():
    from concurrent.futures import ProcessPoolExecutor
    want = [a for a in sys.argv[1:] if a[0] != "-"]; names = [n for n in [*MUSIC, *SFX, *VOICES] if not want or n in want or ("voices" in want and n in VOICES)]
    mf = SRC / "manifest.json"; M = json.loads(mf.read_text("utf-8")) if mf.exists() else {}
    if len(names) > 3:
        with ProcessPoolExecutor(4) as ex: done = list(ex.map(render, names))
    else: done = [render(n) for n in names]
    U = {}
    for n, m, u in done: M[n] = {**m, "sources": sorted(u)}; U.update(u)
    mf.write_text(json.dumps(M, indent=1), "utf-8")
    P = {p["output_filename"]: p for p in json.loads((SRC / "PICKS.json").read_text("utf-8"))}; lf = SRC / "LICENSES.json"; L = {l["output_filename"]: l for l in json.loads(lf.read_text("utf-8"))} if lf.exists() else {}
    for n, h in U.items():
        if n in TAKES.values():
            L[n] = dict(output_filename=n, source_url=f"design/driver-voices/{n}", author="HOT LAP / OpenAI Sound", license="Original generated dialogue", sha256=h)
            continue
        p = P.get(n); pack = "impact-sounds" if n.startswith("impact") else "rpg-audio" if n.endswith(".ogg") else None
        L[n] = dict(output_filename=n, source_url=p["source_url"], author=p["author"], license=p["license"], sha256=h) if p else dict(output_filename=n, source_url=f"https://kenney.nl/assets/{pack}" if pack else ("https://github.com/sgossner/VSCO-2-CE" if "BKC" in n else "https://github.com/sgossner/VCSL"), author="Kenney" if pack else "Versilian Studios", license="CC0-1.0", sha256=h)
    lf.write_text(json.dumps(sorted(L.values(), key=lambda l: l["output_filename"]), indent=1, ensure_ascii=False), "utf-8")
if __name__ == "__main__": main()
