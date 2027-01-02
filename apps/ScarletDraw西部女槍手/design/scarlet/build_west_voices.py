"""The two gunslingers' English lines -> static/assets/audio/west/voice_<use>_<who>.ogg + src/game/voiceLines.ts

    python -X utf8 design/scarlet/build_west_voices.py [--only scarlett] [--lines fg,big1] [--again]

Kokoro 82M (Apache-2.0), on this machine. 2027-01-02, second version (user: more life in how they say it): a line is acted
phrase by phrase. Every phrase has its own pace, pitch, width of melody, weight and the silence after it; the model reads it
several ways and the liveliest clean reading is kept; then the melody is redrawn on the voice's own pulses (pitch-synchronous
overlap-add), so a word can climb or drop without her throat changing size, and the word she leans on is held longer.
Readings are kept in D:/AI-work/temp/sd-acting/takes (a rerun only acts and masters again), the chosen phrases joined dry in
design/source/west_audio/dialogue. voiceLines.ts carries each line's length and mouth track (30 a second) for the rig.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from imageio_ffmpeg import get_ffmpeg_exe
from scipy import signal

APP = Path(__file__).resolve().parents[2]
SOURCE, OUT = APP / 'design/source/west_audio/dialogue', APP / 'static/assets/audio/west'
TAKES = Path('D:/AI-work/temp/sd-acting/takes')
KOKORO = Path('D:/AI-work/temp/midnight-bloom/english-voice')
SR = 24000


def P(text, pace=1.0, st=0.0, wide=1.25, bend=((0, 0), (1, 0)), hold=None, gap=0.0, w=1.0, hush=0.0):
    """text | pace x the speaker's own | semitones up | melody width | bend [(0..1, semitones)] | hold (from, to, x longer) |
    silence after, s | weight | hush = how much of the breathy voice is mixed in"""
    return dict(text=text, pace=pace, st=st, wide=wide, bend=bend, hold=hold, gap=gap, w=w, hush=hush)


FALL = ((0, .6), (.55, .6), (1, -2.4))            # said and done
LIFT = ((0, -.6), (.6, 0), (1, 3.2))              # a brow goes up
PURR = ((0, -.4), (.45, 1.8), (.75, .4), (1, -2.2))   # rolls over the word she likes
PUNCH = ((0, 2.4), (.3, 3.0), (1, -1.8))          # thrown away from her
CLIMB = ((0, -1.2), (.7, 2.6), (1, 2.0))
SINK = ((0, .4), (1, -3.0))

# temper: talk = across a table, close = for one person, call = across the street
LINES = {
    'scarlett': {
        'pick': ('talk', [P('Mm-hm.', .9, .6, 1.3, LIFT, gap=.12), P('Saddle up, darling!', .98, .8, 1.4, PURR, (.62, .95, 1.22))]),
        'cast': ('close', [P("Don't you blink.", .86, -.4, 1.4, FALL, (.55, .95, 1.25), hush=.12)]),
        'moon': ('call', [P('Hold it!', 1.1, 2.6, 1.4, PUNCH, gap=.16), P('Right there.', .84, -.8, 1.3, SINK, (.5, .95, 1.2), w=.8, hush=.1)]),
        'opening': ('talk', [P('Well, well.', .84, .2, 1.45, PURR, (.5, .95, 1.25), gap=.22), P('Look who rode in!', 1.0, 1.2, 1.4, CLIMB)]),
        'fg': ('call', [P("It's showdown time!", 1.02, 3.0, 1.45, CLIMB, (.66, .96, 1.35))]),
        'fgexit': ('call', [P("And that,", .96, 1.6, 1.35, PUNCH, (.4, .95, 1.2), gap=.16), P("is how it's done!", .98, 2.0, 1.4, CLIMB, (.7, .97, 1.25))]),
        'idle1': ('close', [P('Take your time.', .88, -.2, 1.4, FALL, gap=.24), P('Sugar.', .84, -.6, 1.4, PURR, (.3, .95, 1.3), w=.85, hush=.15)]),
        'idle2': ('talk', [P('Hot out here.', .9, .2, 1.35, FALL, (.05, .4, 1.25), gap=.2), P("Isn't it?", .94, 1.0, 1.5, LIFT, w=.9)]),
        'idle3': ('close', [P("I don't bite.", .96, .6, 1.4, FALL, gap=.52), P('Much.', .8, -1.6, 1.3, SINK, (.2, .9, 1.35), w=.85, hush=.2)]),
        'idle4': ('talk', [P('You know,', .92, .4, 1.3, LIFT, gap=.14), P('this town was quiet before I got here.', 1.02, 0, 1.45, PURR)]),
        'spin1': ('close', [P('Watch this hand.', .92, 0, 1.45, PURR, (.3, .6, 1.25))]),
        'spin2': ('close', [P('Steady.', .82, -.8, 1.3, SINK, (.1, .6, 1.25), gap=.22, hush=.12), P('Steady now.', .88, .2, 1.3, CLIMB, w=.9)]),
        'spin3': ('talk', [P('Make it a good one!', 1.06, 1.2, 1.5, PUNCH)]),
        'spin4': ('talk', [P('Here we go!', 1.02, 1.6, 1.5, CLIMB, (.6, .95, 1.25))]),
        'tease1': ('close', [P("Don't keep me waiting,", .92, .4, 1.35, LIFT, gap=.12), P('darling.', .86, -.4, 1.35, PURR, (.1, .5, 1.25), hush=.12)]),
        'tease2': ('talk', [P('Come on.', .96, .6, 1.3, LIFT, gap=.16), P('Come on!', 1.06, 2.4, 1.4, CLIMB, (.4, .9, 1.2))]),
        'nice1': ('talk', [P('Oh!', 1.0, 2.0, 1.4, PUNCH, gap=.14), P('I like that.', .92, .2, 1.45, PURR, (.3, .6, 1.25))]),
        'nice2': ('call', [P('Bullseye!', 1.02, 2.4, 1.45, PUNCH, (.05, .45, 1.2))]),
        'nice3': ('talk', [P('You see that?', .98, 1.2, 1.35, LIFT, gap=.2), P('I told you so.', .92, 0, 1.3, FALL)]),
        'big1': ('call', [P('Woo hoo!', 1.0, 4.0, 1.4, CLIMB, (.5, .95, 1.4), gap=.12), P("Now that's what I'm talking about!", 1.1, 2.2, 1.5, PUNCH)]),
        'big2': ('call', [P('Oh my!', .98, 2.8, 1.5, PUNCH, (.3, .9, 1.25), gap=.16), P('Would you look at that!', 1.06, 2.2, 1.5, CLIMB)]),
        'level1': ('call', [P("Now I'm warmed up!", 1.06, 2.2, 1.5, CLIMB)]),
        'level2': ('call', [P("Ha! Keep 'em coming!", 1.08, 2.4, 1.5, PUNCH)]),
        'inside1': ('close', [P('One more', .9, .2, 1.3, LIFT, gap=.14), P('in the chamber.', .88, -.5, 1.4, FALL, hush=.1)]),
        'inside2': ('talk', [P('Honey,', .88, .6, 1.5, PURR, (.1, .7, 1.25), gap=.16), P('I never miss.', .96, 0, 1.45, FALL, (.35, .65, 1.2))]),
        'inside3': ('close', [P('Stay close,', .9, .2, 1.35, FALL, gap=.14), P('darling.', .84, -.6, 1.4, PURR, (.1, .6, 1.25), hush=.15)]),
        'inside4': ('talk', [P("Oh, we're just warming up!", 1.02, 1.0, 1.5, CLIMB)]),
    },
    'delilah': {
        'pick': ('talk', [P('Good choice.', .92, 0, 1.4, FALL, gap=.24), P('Stranger.', .86, -.9, 1.4, SINK, (.05, .5, 1.25), w=.85, hush=.1)]),
        'cast': ('close', [P('One breath.', .88, .3, 1.3, LIFT, gap=.34, hush=.15), P('One shot.', .86, -1.2, 1.3, SINK, (.4, .9, 1.2))]),
        'moon': ('call', [P('Nobody!', 1.0, 1.8, 1.4, PUNCH, gap=.18), P('Move.', .84, -1.2, 1.3, SINK, (.2, .85, 1.3))]),
        'opening': ('close', [P('Evening,', .88, .4, 1.45, PURR, (.1, .6, 1.2), gap=.2), P('stranger.', .86, -.8, 1.4, SINK, hush=.12)]),
        'fg': ('call', [P('The night', .96, 1.6, 1.4, CLIMB, (.35, .95, 1.2), gap=.1), P('is mine!', .96, 2.4, 1.45, PUNCH, (.35, .95, 1.35))]),
        'fgexit': ('close', [P('Quiet again.', .9, .2, 1.35, FALL, gap=.5), P('Pity.', .84, -.6, 1.5, PURR, (.05, .5, 1.3), w=.9, hush=.15)]),
        'idle1': ('close', [P("I've got", .94, .2, 1.3, LIFT, gap=.08), P('all night.', .84, -.6, 1.4, SINK, (.05, .4, 1.3), hush=.12)]),
        'idle2': ('close', [P('Come sit by the fire.', .9, 0, 1.45, PURR, hush=.15)]),
        'idle3': ('talk', [P("You're staring.", .92, .5, 1.45, FALL, (.35, .7, 1.25), gap=.3), P("I don't mind.", .88, -.7, 1.4, PURR, w=.88, hush=.12)]),
        'idle4': ('close', [P('Hear that?', .96, .9, 1.45, LIFT, gap=.5), P('Nothing. I like it.', .88, -.7, 1.35, SINK, hush=.15)]),
        'spin1': ('close', [P('Easy.', .84, .2, 1.3, FALL, (.05, .6, 1.25), gap=.2), P('Easy does it.', .9, -.6, 1.35, SINK, hush=.1)]),
        'spin2': ('close', [P('Wait for it.', .82, .2, 1.4, LIFT, (.1, .35, 1.25), hush=.15)]),
        'spin3': ('talk', [P('Let them come to me.', .9, -.2, 1.45, FALL, (.7, .95, 1.2))]),
        'spin4': ('talk', [P('Go on.', .94, .8, 1.4, LIFT, gap=.16), P('Show me.', .88, -.4, 1.4, SINK, (.1, .5, 1.2))]),
        'tease1': ('close', [P('Shh.', .86, -.4, 1.1, SINK, gap=.28, hush=.3), P('Listen.', .84, .2, 1.4, PURR, (.05, .5, 1.25), hush=.2)]),
        'tease2': ('close', [P('There it is.', .88, .8, 1.4, CLIMB, gap=.18, hush=.1), P('Hold.', .84, -1.0, 1.2, SINK, (.2, .85, 1.3))]),
        'nice1': ('talk', [P('Mm.', .84, .2, 1.4, PURR, gap=.16), P('Not bad, stranger.', .92, .2, 1.45, FALL, (.18, .42, 1.25))]),
        'nice2': ('talk', [P('Clean shot.', .94, 1.0, 1.45, PUNCH, (.05, .45, 1.2))]),
        'nice3': ('close', [P("Now that'll do nicely.", .92, .2, 1.45, PURR, (.65, .95, 1.2))]),
        'big1': ('call', [P('Well, now!', .96, 1.8, 1.5, PUNCH, (.45, .95, 1.25), gap=.2), P('Look at that!', 1.0, 2.6, 1.5, CLIMB, (.1, .45, 1.2))]),
        'big2': ('call', [P('Oh, yes!', .96, 2.6, 1.45, PUNCH, (.4, .95, 1.3), gap=.16), P('That was beautiful!', .98, 1.8, 1.5, PURR)]),
        'level1': ('talk', [P('Now', .84, 1.2, 1.3, CLIMB, (.1, .9, 1.3), gap=.14), P('it gets interesting.', .94, .6, 1.5, PURR)]),
        'level2': ('call', [P("I'm not done yet!", .98, 1.9, 1.5, PUNCH, (.25, .5, 1.2))]),
        'inside1': ('close', [P('I see', .88, .2, 1.3, LIFT, gap=.12), P('every one of them.', .9, -.5, 1.4, FALL, (.02, .35, 1.25), hush=.1)]),
        'inside2': ('close', [P('Breathe out.', .86, .2, 1.3, FALL, gap=.3, hush=.2), P('Slow.', .8, -1.2, 1.2, SINK, (.2, .85, 1.35), hush=.2)]),
        'inside3': ('talk', [P('Right where I want it.', .92, 0, 1.45, FALL, (.42, .7, 1.2))]),
        'inside4': ('close', [P('Just you, me,', .9, .4, 1.35, LIFT, gap=.18), P('and the moon.', .84, -.8, 1.4, PURR, (.55, .95, 1.25), hush=.15)]),
    },
}
# her voices, her own pace, semitones, and the breathy voice `hush` adds
CAST = {
    'scarlett': ({'af_aoede': .5, 'af_bella': .5}, .98, .5, 'af_sky'),
    'delilah': ({'af_kore': .6, 'af_nicole': .4}, .92, -.8, 'af_nicole'),
}


# ------------------------------------------------------------ the voice's own pulses
def melody(x):
    """pitch every 5 ms (0 = no voice), by normalised correlation with a path through the candidates"""
    hop, win = SR // 200, int(.03 * SR)
    lo, hi = SR // 460, SR // 105
    x = np.pad(x, (win, win + hi))
    frames = (len(x) - 2 * win - hi) // hop
    level = np.sqrt(np.mean(x * x))
    cand = []
    for i in range(frames):
        a = x[i * hop + win // 2: i * hop + win // 2 + win]
        b = x[i * hop + win // 2: i * hop + win // 2 + win + hi]
        e = np.sqrt((a * a).mean())
        if e < level * .09:
            cand.append([(0., .5)])
            continue
        c = np.correlate(b, a, 'valid')[lo:hi]
        s = np.concatenate([[0], np.cumsum(b * b)])
        n = c / np.sqrt((a * a).sum() * (s[lo + win: hi + win] - s[lo: hi]) + 1e-12)
        pk = [q for q in range(1, len(n) - 1) if n[q] > n[q - 1] and n[q] >= n[q + 1] and n[q] > .45]
        pk = sorted(pk, key=lambda q: -n[q])[:6]
        cand.append([(0., .5)] + [(SR / (lo + q), n[q] + .03 * (1 - q / len(n))) for q in pk])
    cost, back = [np.array([-c[1] for c in cand[0]])], []
    for a, b in zip(cand, cand[1:]):
        step = np.array([[(.35 if (p == 0) != (q == 0) else 0 if p == 0 else min(1.2, abs(np.log2(p / q)) * 3.2)) for p, _ in a] for q, _ in b])
        t = step + cost[-1][None]
        back.append(t.argmin(1))
        cost.append(t.min(1) - np.array([c[1] for c in b]))
    i = int(cost[-1].argmin())
    path = [i]
    for bk in back[::-1]:
        i = int(bk[i])
        path.append(i)
    f = np.array([c[i][0] for c, i in zip(cand, path[::-1])])
    on = f > 0
    edges = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
    for a, b in zip(edges[::2], edges[1::2]):       # a voiced scrap under 25 ms is not a note
        if b - a < 5:
            f[a:b] = 0
        else:
            k = min(5, (b - a) // 2 * 2 - 1)
            f[a:b] = signal.medfilt(f[a:b], k)
    return f


def span(f):
    v = f[f > 0]
    return 12 * np.log2(np.percentile(v, 95) / np.percentile(v, 5)) if len(v) > 8 else 0


def redraw(x, f, p, top):
    """move the melody of a phrase: PSOLA. returns the phrase with the melody `p` asks for"""
    n = len(x)
    t5 = (np.arange(len(f)) + .5) / 200
    on = f > 0
    if on.sum() < 6:
        return x
    mid = np.exp(np.median(np.log(f[on])))
    lf = np.interp(t5, t5[on], np.log2(f[on] / mid))
    lf = signal.savgol_filter(lf, 7, 2) if len(lf) > 9 else lf
    va, vb = t5[on][0], t5[on][-1]
    pos = np.clip((t5 - va) / max(.05, vb - va), 0, 1)
    knots = np.array(p['bend'], float)
    from scipy.interpolate import PchipInterpolator
    bend = PchipInterpolator(knots[:, 0], knots[:, 1])(pos)
    want = np.clip(lf * p['wide'], -.75, .8) + (p['st'] + top + bend) / 12
    ratio = np.clip(2 ** (want - lf), .68, 1.55)
    ratio = np.where(on, ratio, 1)
    longer = np.ones(len(f))
    if p['hold']:
        a, b, k = p['hold']
        ease = np.clip(np.minimum(pos - a, b - pos) / .08, 0, 1)
        longer += (k - 1) * ease * on               # only the voiced part stretches: a stretched S whistles
    # pulses
    period = lambda s: SR / np.interp(s / SR, t5[on], f[on])
    voiced = lambda s: on[min(len(on) - 1, max(0, int(s / SR * 200)))]
    marks, s = [], 0.
    last = None
    while s < n:
        if voiced(s):
            T = period(s)
            r = int(T * (.5 if last is None else .18))
            a, b = max(0, int(s) - r), min(n, int(s) + r + 1)
            if b - a < 3:
                break
            if last is None:
                m = a + int(np.argmax(np.abs(x[a:b])))
            else:                                    # the spot most like the pulse before
                h = int(T * .5)
                ref = x[max(0, last - h): last + h]
                best, m = -9, int(s)
                for q in range(a, b):
                    seg = x[max(0, q - h): q + h]
                    if len(seg) != len(ref):
                        continue
                    c = np.dot(seg, ref) / np.sqrt(np.dot(seg, seg) * np.dot(ref, ref) + 1e-12)
                    if c > best:
                        best, m = c, q
            if marks and m <= marks[-1][0] + 8:
                m = marks[-1][0] + int(T * .8)
            marks.append((m, T, True))
            last, s = m, m + T
        else:
            marks.append((int(s), SR * .005, False))
            last, s = None, s + SR * .005
    at = np.array([m[0] for m in marks])
    warp = np.concatenate([[0], np.cumsum(longer)]) / 200 * SR       # input time -> output time
    grid = np.arange(len(warp)) / 200 * SR
    total = int(np.interp(n, grid, warp) if n < grid[-1] else warp[-1] + n - grid[-1])
    y, norm = np.zeros(total + 4000), np.zeros(total + 4000)
    s = 0.
    while s < total:
        src = np.interp(s, warp, grid) if s < warp[-1] else grid[-1] + s - warp[-1]
        i = int(np.clip(np.searchsorted(at, src), 0, len(at) - 1))
        if i and src - at[i - 1] < at[i] - src:
            i -= 1
        m, T, v = marks[i]
        h = int(T)
        a, b = max(0, m - h), min(n, m + h)
        g = x[a:b]
        wn = np.hanning(2 * h + 1)[a - (m - h): a - (m - h) + len(g)]
        o = int(round(s)) - (m - a) if v else int(round(s + m - src)) - (m - a)
        if o >= 0:
            y[o:o + len(g)] += g * wn
            norm[o:o + len(g)] += wn
        s += T / (ratio[min(len(ratio) - 1, int(m / SR * 200))] if v else 1)
    return y[:total] / np.maximum(norm[:total], .6)


# ------------------------------------------------------------ acting and the master
def loud(x, seconds):
    n = max(1, int(SR * seconds))
    return np.sqrt(np.maximum(1e-12, signal.fftconvolve(x * x, np.ones(n) / n, 'same')))


def clean(x):
    for whistle in (4800, 9600):                     # the model leaves a thin tone at these two
        x = signal.filtfilt(*signal.iirnotch(whistle / (SR / 2), 40), x)
    env = loud(x, .02)
    on = np.flatnonzero(env > env.max() * .03)
    return x[max(0, on[0] - int(.02 * SR)): on[-1] + int(.07 * SR)]


TEMPER = {'talk': dict(rms=-14.6, drive=1.3, edge=1.0, low=0., room=0.), 'close': dict(rms=-15.6, drive=1., edge=.8, low=2.6, room=0.),
          'call': dict(rms=-12.6, drive=2.1, edge=1.5, low=-2., room=.1)}


def master(x, temper):
    q = TEMPER[temper]
    x = signal.sosfilt(signal.butter(2, [95, 10800], 'bandpass', fs=SR, output='sos'), x)
    if q['low']:                                     # near the ear: a little more chest; across the street: less
        x = x + (10 ** (q['low'] / 20) - 1) * signal.sosfilt(signal.butter(1, [150, 420], 'bandpass', fs=SR, output='sos'), x)
    x = x + q['edge'] * signal.sosfilt(signal.butter(1, [2000, 5200], 'bandpass', fs=SR, output='sos'), x)   # consonants, for a phone
    if q['room']:                                    # the front of the saloon throws a shout back
        wet = signal.sosfilt(signal.butter(1, [500, 3200], 'bandpass', fs=SR, output='sos'), np.pad(x, (0, int(.36 * SR))))
        x = np.pad(x, (0, int(.36 * SR)))
        for d, g in ((.092, 1.), (.163, .6), (.241, .34)):
            k = int(d * SR)
            x[k:] += wet[:-k] * q['room'] * g
    x = np.tanh(x / np.abs(x).max() * q['drive']) / np.tanh(q['drive'])
    env = loud(x, .05)
    rms = np.sqrt(np.mean(x[env > env.max() * .12] ** 2))
    x = x * 10 ** (q['rms'] / 20) / rms
    over = np.maximum(1, loud(x, .004) * 1.5 / .8)
    x = x / signal.fftconvolve(over, np.hanning(481) / np.hanning(481).sum(), 'same')
    x = np.where(np.abs(x) > .7, np.sign(x) * (.7 + .14 * np.tanh((np.abs(x) - .7) / .14)), x)
    e = int(.01 * SR)
    x[:e] *= np.linspace(0, 1, e)
    x[-6 * e:] *= np.linspace(1, 0, 6 * e)
    return x


def mouth(x):
    """thirty a second: 0..9 how far her mouth is open (loudness below 3 kHz, quick to open, slower to close); a..i the same
    with the lips wide (ee, ay, s: more of it above 1.7 kHz than in the throat)"""
    low = signal.sosfilt(signal.butter(2, [250, 3000], 'bandpass', fs=SR, output='sos'), x)
    env = loud(low, .03)[::SR // 30]
    env = np.clip(env / np.percentile(env, 92), 0, 1) ** .8
    part = lambda a, b: loud(signal.sosfilt(signal.butter(2, [a, b], 'bandpass', fs=SR, output='sos'), x), .04)[::SR // 30]
    wide = signal.medfilt(part(1700, 3400) / (part(450, 1100) + 1e-5), 5)
    bar = max(.5, np.percentile(wide[env > .25], 62)) if (env > .25).sum() > 4 else 9
    out, v = [], 0.
    for e, k in zip(env, wide):
        v = v + (e - v) * (.85 if e > v else .6)
        n = int(round(v * 9))
        out.append(chr(96 + n) if n and k > bar else str(n))
    return ''.join(out).rstrip('0')


def readings(who, p, kokoro, again):
    """the model says it at three paces and with two lengths of style; the liveliest one without a broken melody wins"""
    mix, speed, _, airy = CAST[who]
    best = None
    for k, (dv, row) in enumerate(((1., None), (.93, 24), (1.06, 60))):
        key = hashlib.md5(json.dumps([who, mix, p['text'], round(speed * p['pace'] * dv, 3), p['hush'], row]).encode()).hexdigest()[:16]
        f = TAKES / f'{key}.wav'
        if again or not f.exists():
            k_ = kokoro()
            style = sum(k_.get_voice_style(v) * s for v, s in mix.items()) * (1 - p['hush']) + k_.get_voice_style(airy) * p['hush']
            if row is not None:
                style = np.repeat(style[row:row + 1], len(style), 0)
            x, rate = k_.create(p['text'], voice=style.astype(np.float32), speed=speed * p['pace'] * dv, lang='en-us')
            assert rate == SR
            sf.write(f, x, rate, subtype='FLOAT')
        x = clean(sf.read(f)[0])
        m = melody(x)
        v = m[m > 0]
        jump = np.mean(np.abs(np.diff(np.log2(v))) > .12) if len(v) > 8 else .5
        score = -abs(min(span(m), 14) - 11) - 60 * jump - 4 * abs(np.mean(m > 0) - .62)
        if best is None or score > best[0]:
            best = (score, x, m, k)
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', choices=CAST)
    ap.add_argument('--lines', default='')
    ap.add_argument('--again', action='store_true')
    a = ap.parse_args()
    SOURCE.mkdir(parents=True, exist_ok=True)
    TAKES.mkdir(parents=True, exist_ok=True)
    box = []

    def kokoro():
        if not box:
            sys.path.insert(0, str(KOKORO / 'python'))
            from kokoro_onnx import Kokoro
            box.append(Kokoro(str(KOKORO / 'kokoro-v1.0.int8.onnx'), str(KOKORO / 'voices-v1.0.bin')))
        return box[0]
    for who, lines in LINES.items():
        if a.only and who != a.only:
            continue
        book = SOURCE / f'{who}.json'
        meta = json.loads(book.read_text('utf-8')) if a.lines and book.exists() else {}
        top = CAST[who][2]
        for use, (temper, phrases) in lines.items():
            if a.lines and use not in a.lines.split(','):
                continue
            cue, dry, note = f'voice_{use}_{who}', [], []
            for i, p in enumerate(phrases):
                _, x, m, k = readings(who, p, kokoro, a.again)
                y = redraw(x, m, p, top)
                mm = melody(y)
                note.append(f"{chr(97 + k)} {span(m):.0f}>{span(mm):.0f}st @{np.median(mm[mm > 0]) if (mm > 0).any() else 0:.0f}")
                e = int(.008 * SR)
                y[:e] *= np.linspace(0, 1, e)
                y[-3 * e:] *= np.linspace(1, 0, 3 * e)
                env = loud(y, .05)
                y = y * p['w'] * .1 / np.sqrt(np.mean(y[env > env.max() * .12] ** 2))
                dry += [y, np.zeros(int((p['gap'] if i < len(phrases) - 1 else 0) * SR))]
            dry = np.concatenate(dry)
            sf.write(SOURCE / f'{cue}.wav', dry / max(1, np.abs(dry).max() / .95), SR, subtype='PCM_16')
            out = master(np.pad(dry, (0, int(.1 * SR))), temper)
            ogg = OUT / f'{cue}.ogg'
            subprocess.run([get_ffmpeg_exe(), '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '44100',
                            '-map_metadata', '-1', '-fflags', '+bitexact', '-c:a', 'libvorbis', '-q:a', '5', str(ogg)],
                           input=out.astype('<f4').tobytes(), check=True)
            meta[cue] = {'file': ogg.name, 'source': f'{cue}.wav', 'script': ' '.join(p['text'] for p in phrases), 'temper': temper, 'voiceMix': CAST[who][0],
                         'ms': round(len(out) / SR * 1000), 'mouth': mouth(out),
                         'sourceType': 'Kokoro 82M v1.0 synthetic English speech, acted by design/scarlet/build_west_voices.py',
                         'sourceUrl': 'https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1',
                         'license': 'Apache-2.0 (model), MIT (kokoro-onnx)',
                         'sourceSha256': hashlib.sha256((SOURCE / f'{cue}.wav').read_bytes()).hexdigest(),
                         'sha256': hashlib.sha256(ogg.read_bytes()).hexdigest()}
            print(f'{cue:24s} {len(out) / SR:.2f}s peak {20 * np.log10(np.abs(out).max()):.1f} {" | ".join(note)}', flush=True)
        book.write_text(json.dumps(meta, indent=2) + '\n', 'utf-8')
    books = [json.loads((SOURCE / f'{w}.json').read_text('utf-8')) for w in LINES if (SOURCE / f'{w}.json').exists()]
    rows = [f"\t{c}: [{m['ms']}, '{m['mouth']}']," for b in books for c, m in b.items() if 'mouth' in m]
    (APP / 'src/game/voiceLines.ts').write_text('// written by design/scarlet/build_west_voices.py: [length in ms, her mouth 30 times a second: 0-9 how far open, a-i the same with the lips wide]\n'
                                               'export const VOICE_LINES: Record<string, readonly [number, string]> = {\n' + '\n'.join(rows) + '\n};\n', 'utf-8')


if __name__ == '__main__':
    main()
