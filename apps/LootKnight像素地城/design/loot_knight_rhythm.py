"""Loot Knight, 12-25: the rhythm set — three music loops and every cue that has to sit on the beat.

One idea holds it together. Everything is written in D minor at 132 bpm; the free games play 2 semitones up and the
slash spin 3, and each track's tempo is raised by the SAME ratio (2 ** (semitones / 12)). So one rendered cue, played
at `musicClock.rate()`, is in tempo and in key over any of the three tracks.

    base     D minor  132.00 bpm   36 bars   eighth 227 ms (the reels' stop gap)
    feature  E minor  148.16 bpm   40 bars   eighth 202 ms
    slash    F minor  156.97 bpm   40 bars   eighth 191 ms

The loops are rendered circularly (tails wrap to the front), beat 1 at sample 0, and are written with `TAIL` seconds of
their own beginning after the end: Sound.svelte loops an AudioBuffer between two points inside the file, so the AAC
padding is never heard. build_loot_knight_audio.py is the entry point; this file only makes samples.
"""

import hashlib
from functools import lru_cache

import numpy as np
from scipy.signal import butter, sosfilt

BASE_BPM = 132.0
SEMIS = {'bgm_base': 0, 'bgm_feature': 2, 'bgm_slash': 3}
BARS = {'bgm_base': 36, 'bgm_feature': 40, 'bgm_slash': 40}
BEAT = 60 / BASE_BPM
S16 = BEAT / 4
S32 = BEAT / 8
TAIL = .25

lib = None  # build_loot_knight_audio, handed over by its main (note(), sample(), kenney(), RATE)


def bpm_of(track):
    return BASE_BPM * 2 ** (SEMIS[track] / 12)


# ── small tools ──────────────────────────────────────────────────────────────────────────────────────────────────


def secs(duration):
    return np.arange(max(1, round(duration * lib.RATE))) / lib.RATE


@lru_cache(maxsize=None)
def _sos(kind, hz):
    return butter(2, hz, kind, fs=44100, output='sos')


def hp(x, hz):
    return sosfilt(_sos('highpass', hz), x)


def lp(x, hz):
    return sosfilt(_sos('lowpass', hz), x)


def rng_of(name):
    return np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:4], 'little'))


def chip_noise(duration, name, hold=1):
    """a console's noise channel: random signs held for `hold` samples"""
    n = max(1, round(duration * lib.RATE))
    steps = rng_of(name).choice([-1.0, 1.0], n // hold + 1)
    return np.repeat(steps, hold)[:n]


def fade(x, a=.002, r=.012):
    n = len(x)
    i = np.arange(n) / lib.RATE
    return x * np.minimum(1, i / a) * np.minimum(1, (n / lib.RATE - i) / r)


def pulse(midi, duration, duty=.25, vibrato=0.0, slide=0.0, bright=11000):
    """band-limited pulse; `vibrato` semitones, coming in after 0.16 s"""
    t = secs(duration)
    bend = slide * t / duration + vibrato * np.sin(2 * np.pi * 5.8 * t) * np.clip((t - .16) / .12, 0, 1)
    f = 440 * 2 ** ((midi + bend - 69) / 12)
    phase = 2 * np.pi * np.cumsum(f) / lib.RATE
    top = max(1, min(40, int(bright / np.max(f))))
    out = np.zeros_like(t)
    for k in range(1, top + 1):
        out += np.sin(np.pi * k * duty) / k * np.cos(k * phase)
    return out * .9


def tri(midi, duration):
    t = secs(duration)
    phase = np.cumsum(np.full(len(t), 440 * 2 ** ((midi - 69) / 12))) / lib.RATE
    return 1 - 4 * np.abs(phase % 1 - .5)


def drop(f0, f1, fall, decay, duration, knock=0.0):
    """a struck body: a sine falling from f0 to f1, and a short knock a phone speaker can play"""
    t = secs(duration)
    f = f1 + (f0 - f1) * np.exp(-t / fall)
    body = np.sin(2 * np.pi * np.cumsum(f) / lib.RATE) * np.exp(-t / decay)
    if knock:
        k = 520 + 620 * np.exp(-t / .006)
        body = body + knock * np.sin(2 * np.pi * np.cumsum(k) / lib.RATE) * np.exp(-t / .013)
    return body


# ── the kit ──────────────────────────────────────────────────────────────────────────────────────────────────────


@lru_cache(maxsize=None)
def kick(soft=False):
    x = drop(185, 47, .022, .085, .27, knock=.55)
    x[:round(.012 * lib.RATE)] += hp(chip_noise(.012, 'kick'), 1800) * np.exp(-secs(.012) / .003) * .5
    x = x + .30 * np.pad(lib.sample('kick', .23), (0, len(x)))[:len(x)]
    return fade(x * (.62 if soft else 1))


@lru_cache(maxsize=None)
def snare(ghost=False):
    t = secs(.24)
    noise = hp(chip_noise(.24, 'snare', 2), 900) * (.72 * np.exp(-t / .040) + .30 * np.exp(-t / .105))
    tone = np.sin(2 * np.pi * np.cumsum(168 + 60 * np.exp(-t / .02)) / lib.RATE) * np.exp(-t / .055)
    drum = np.pad(lib.sample('step', .19, 3), (0, len(t)))[:len(t)]
    ring = np.pad(lib.sample('metal', .105, 2), (0, len(t)))[:len(t)]
    return fade((.62 * noise + .55 * tone + .42 * drum + .14 * ring) * (.30 if ghost else 1))


@lru_cache(maxsize=None)
def hat(opened=False):
    d = .17 if opened else .055
    t = secs(d)
    return fade(hp(chip_noise(d, f'hat{opened}'), 6800) * np.exp(-t / (.055 if opened else .014)), r=.008)


@lru_cache(maxsize=None)
def crash():
    t = secs(1.5)
    x = hp(chip_noise(1.5, 'crash'), 3200) * np.exp(-t / .38)
    return fade(x + .5 * np.pad(lib.sample('metal', .22, -4), (0, len(t)))[:len(t)], r=.2)


@lru_cache(maxsize=None)
def tom(step):
    """0 high .. 3 low: a chip tom over the goblet drum"""
    f = (330, 262, 208, 156)[step]
    x = drop(f * 1.5, f * .72, .03, .10, .24, knock=.35)
    return fade(.8 * x + .55 * np.pad(lib.sample('stone', .24, 3 - step * 3), (0, len(x)))[:len(x)])


# ── the tunes (scientific pitch, sixteenths per note, D minor) ───────────────────────────────────────────────────

NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def midi_of(name):
    base = NAMES[name[0]] + (name.count('#') - name.count('b'))
    return base + 12 * (int(name[-1]) + 1)


def bars(*rows):
    """'D5:6 F5:2 …' per bar -> [(sixteenth, length, midi)]"""
    out = []
    for i, row in enumerate(rows):
        at = 0
        for token in row.split():
            name, length = token.split(':')
            if name != 'r':
                out.append((i * 16 + at, int(length), midi_of(name)))
            at += int(length)
        assert at == 16, (row, at)
    return out


CHORDS = {
    'Dm': (38, (62, 65, 69)), 'C': (36, (60, 64, 67)), 'Bb': (34, (58, 62, 65)), 'A': (33, (57, 61, 64)),
    'Gm': (31, (55, 58, 62)), 'F': (41, (57, 60, 65)), 'Eb': (39, (58, 63, 67)),
}

MARCH = bars(
    'D5:6 F5:2 A5:4 G5:2 F5:2', 'E5:6 G5:2 C6:4 Bb5:2 G5:2', 'D5:4 F5:2 Bb5:6 A5:2 G5:2', 'A5:8 C#5:2 E5:2 G5:2 E5:2',
    'D5:6 F5:2 A5:4 D6:4', 'E6:6 D6:2 C6:4 G5:4', 'F5:2 G5:2 A5:2 Bb5:2 D6:4 C6:2 Bb5:2', 'A5:4 C#6:4 E6:6 r:2')
MARCH_CHORDS = ['Dm', 'C', 'Bb', 'A'] * 2
KEEP = bars(
    'F5:3 F5:3 F5:2 D5:4 F5:4', 'G5:3 G5:3 G5:2 E5:4 G5:4', 'A5:3 A5:3 A5:2 D6:6 C6:2', 'A5:8 F5:4 D5:4',
    'Bb5:3 Bb5:3 Bb5:2 G5:4 Bb5:4', 'C#6:3 C#6:3 C#6:2 A5:4 E6:4', 'D6:6 F6:2 E6:4 D6:4', 'C#6:4 E6:4 A5:2 B5:2 C#6:2 E6:2')
KEEP_CHORDS = ['Bb', 'C', 'Dm', 'Dm', 'Gm', 'A', 'Dm', 'A']
QUEST = bars(
    'A4:3 D5:3 F5:2 E5:2 D5:2 C5:2 D5:2', 'D5:6 C5:2 Bb4:4 F4:4', 'A4:3 C5:3 F5:2 E5:2 C5:2 A4:2 C5:2', 'E5:6 D5:2 C5:4 G4:4',
    'A4:3 D5:3 F5:2 A5:4 G5:2 F5:2', 'F5:6 E5:2 D5:4 Bb4:4', 'G5:3 F5:3 D5:2 Bb4:2 C5:2 D5:2 E5:2', 'E5:4 C#5:4 A4:2 C#5:2 E5:2 A5:2')
QUEST_CHORDS = ['Dm', 'Bb', 'F', 'C', 'Dm', 'Bb', 'Gm', 'A']
BANNER = bars(
    'D5:12 F5:4', 'E5:12 G5:4', 'F5:6 E5:2 D5:4 A5:4', 'A5:12 C6:4', 'Bb5:6 A5:2 G5:4 F5:4', 'G5:6 A5:2 Bb5:4 C6:4',
    'C#6:8 E6:8', 'A5:2 B5:2 C#6:2 D6:2 E6:2 C#6:2 A5:2 E5:2')
BANNER_CHORDS = ['Bb', 'C', 'Dm', 'F', 'Bb', 'C', 'A', 'A']
BLADE = bars(
    'D5:2 r:2 Eb5:2 D5:4 C5:2 D5:4', 'F5:2 r:2 Eb5:2 D5:4 C5:2 Bb4:4', 'Eb5:2 r:2 F5:2 Eb5:4 D5:2 Eb5:4', 'G5:2 r:2 F5:2 Eb5:4 D5:2 C5:4',
    'G5:3 Bb5:3 A5:2 G5:4 D5:4', 'Bb5:3 D6:3 C6:2 Bb5:4 G5:4', 'A5:3 C#6:3 E6:2 D6:2 C#6:2 Bb5:2 A5:2', 'A5:2 A5:2 Bb5:2 A5:2 C#6:2 A5:2 E6:4')
BLADE_CHORDS = ['Dm', 'Dm', 'Eb', 'Eb', 'Gm', 'Gm', 'A', 'A']

# (tune or None, chords, feel) per eight bars; feel: how much of the band plays
FORM = {
    'bgm_base': [(MARCH, MARCH_CHORDS, 1), (MARCH, MARCH_CHORDS, 2), (KEEP, KEEP_CHORDS, 2), (MARCH, MARCH_CHORDS, 3), (None, ['Dm', 'C', 'Bb', 'A'], 0)],
    'bgm_feature': [(QUEST, QUEST_CHORDS, 2), (QUEST, QUEST_CHORDS, 3), (BANNER, BANNER_CHORDS, 3), (QUEST, QUEST_CHORDS, 3), (None, BANNER_CHORDS, 2)],
    'bgm_slash': [(BLADE, BLADE_CHORDS, 2), (BLADE, BLADE_CHORDS, 3), (None, BLADE_CHORDS, 2), (BLADE, BLADE_CHORDS, 3), (KEEP, KEEP_CHORDS, 3)],
}
# sixteenths of a bar. Every beat is struck (kick or snare): the reels stop on them.
KICKS = {
    'bgm_base': ((0, 6, 8), (0, 7, 8, 10)),
    'bgm_feature': ((0, 4, 8, 12), (0, 4, 8, 11, 12)),
    'bgm_slash': ((0, 3, 6, 8, 11), (0, 3, 6, 8, 10, 14)),
}


class Loop:
    """a mix buffer whose end is joined to its start"""

    def __init__(self, seconds):
        self.n = round(seconds * lib.RATE)
        self.x = np.zeros(self.n)

    def put(self, part, at, level=1.0):
        start = round(at * lib.RATE) % self.n
        done = 0
        while done < len(part):
            take = min(len(part) - done, self.n - start)
            self.x[start:start + take] += part[done:done + take] * level
            done += take
            start = 0

    def echo(self, times):
        return sum(np.roll(self.x, round(at * lib.RATE)) * level for at, level in times)

    def room(self, name, seconds=.9, damp=4200):
        t = secs(seconds)
        ir = lp(rng_of(name).standard_normal(len(t)), damp) * np.exp(-t / (seconds / 5.2))
        ir[:round(.014 * lib.RATE)] = 0
        ir /= np.sqrt(np.sum(ir ** 2))
        return np.fft.irfft(np.fft.rfft(self.x) * np.fft.rfft(ir, self.n), self.n)


def lead_note(midi, duration, duty=.25, level=1.0):
    t = secs(duration)
    x = .72 * pulse(midi, duration, duty, vibrato=.22) + .34 * pulse(midi - .08, duration, .5, vibrato=.18)
    env = (.66 + .34 * np.exp(-t / .07)) * np.minimum(1, t / .004)
    return fade(x * env, a=.003, r=min(.05, duration / 3)) * level


def stems(track):
    semis, count = SEMIS[track], BARS[track]
    beat = 60 / bpm_of(track)
    s16 = beat / 4
    length = count * 4 * beat
    drums, bass, tune, arps = Loop(length), Loop(length), Loop(length), Loop(length)
    pump = np.ones(drums.n)
    bar = 0
    for block, (melody, chords, feel) in enumerate(FORM[track]):
        size = len(chords)
        start = bar * 16
        # ── tune ──
        if melody:
            up = 12 if track == 'bgm_feature' and block == 3 else 0
            for at, steps, pitch in melody:
                span = steps * s16
                gate = span * (.94 if steps >= 4 else .80)
                tune.put(lead_note(pitch + semis + up, gate, .25), (start + at) * s16, .90 if up == 0 else .66)
                if feel >= 3:  # the second knight riding along: the chord's own tone, a third to a sixth under the tune
                    under = max(t + 12 * o for t in CHORDS[chords[at // 16]][1] for o in range(-1, 3) if t + 12 * o <= pitch - 3)
                    tune.put(lead_note(under + semis + up, gate, .5), (start + at) * s16, .30)
        for i, chord in enumerate(chords):
            root, tones = CHORDS[chord]
            root, tones = root + semis, [tone + semis for tone in tones]
            here = (bar + i) * 16
            last = i == size - 1
            fourth = i % 4 == 3
            # ── bass: a gallop in the base game, octaves in the feature, a driven sixteenth line in the slash spin ──
            if track == 'bgm_base':
                line = [(b * 4 + s, 0 if not (b == 3 and s == 3) else 12, .95 if s == 0 else .66 if s == 2 else .74) for b in range(4) for s in (0, 2, 3)]
                gate = s16 * .82
            elif track == 'bgm_feature':
                line = [(s, 12 if s % 4 == 2 else 0, .92 if s % 4 == 0 else .74) for s in range(0, 16, 2)]
                gate = s16 * 1.55
            else:
                line = [(s, 12 if s in (6, 14) else 1 if s == 11 and chord == 'Dm' else 0, .95 if s % 4 == 0 else .60) for s in range(16) if s not in (5, 13)]
                gate = s16 * .80
            for s, up, level in line:
                low = root + up + (12 if root + up < 34 else 0)
                note = .74 * tri(low, gate) + .36 * lp(pulse(low + 12, gate, .5), 2600)
                env = .72 + .28 * np.exp(-secs(gate) / .05)
                bass.put(fade(note * env[:len(note)], a=.003, r=.014), (here + s) * s16, level)
            # ── arpeggio: chord tones on the sixteenths, accents on the off-beats ──
            if feel >= 2 or feel == 0:
                order = (0, 1, 2, 1, 0, 2, 1, 2) if track != 'bgm_slash' else (0, 0, 2, 1, 0, 0, 1, 2)
                for s in range(16):
                    tone = tones[order[s % 8]] + (12 if s >= 8 else 0) + 12
                    arps.put(fade(pulse(tone, s16 * .72, .125, bright=8500), r=.02), (here + s) * s16, .78 if s % 4 == 2 else .48)
            # ── drums ──
            fill = last or (fourth and feel >= 2 and i // 4 % 2 == 1)
            for s in KICKS[track][(bar + i) % 2]:
                if fill and s >= 10:
                    continue
                strong = s % 8 == 0 or track == 'bgm_feature' and s % 4 == 0
                drums.put(kick(soft=not strong), (here + s) * s16, 1.0)
                at = round((here + s) * s16 * lib.RATE)
                n = min(round(.20 * lib.RATE), drums.n - at)
                if n > 0:
                    pump[at:at + n] = np.minimum(pump[at:at + n], 1 - (.42 if strong else .22) * np.exp(-secs(n / lib.RATE)[:n] / .062))
            for s in (4, 12):
                if not (fill and s == 12):
                    drums.put(snare(), (here + s) * s16, .84)
            if feel >= 2:
                for s in (7, 9, 15):
                    if not (fill and s >= 10):
                        drums.put(snare(ghost=True), (here + s) * s16, .70)
            for s in range(0, 16, 2 if feel < 2 else 1):
                if fill and s >= 12:
                    continue
                off = s % 4 == 2
                opened = off and (track == 'bgm_feature' or s == 14)
                drums.put(hat(opened), (here + s) * s16, (.22 if opened else .22 if off else .15 if s % 4 == 0 else .08))
            if fill:  # down the toms into the next section
                pattern = ((10, 0), (11, 0), (12, 1), (13, 1), (14, 2), (15, 3)) if last else ((12, 1), (14, 2), (15, 3))
                for s, which in pattern:
                    drums.put(tom(which), (here + s) * s16, .72 + .04 * (s - 10))
                drums.put(snare(), (here + 12) * s16, .55)
            if i == 0:
                drums.put(crash(), here * s16, .17)
        bar += size
    assert bar == count, (track, bar)
    lead = tune.x + tune.echo(((s16 * 3, .30), (s16 * 6, .13)))
    tune_room = Loop(length)
    tune_room.x = lead
    return {'drums': drums.x, 'hall': drums.room('hall-drums'), 'bass': bass.x, 'lead': lead, 'air': tune_room.room('hall-tune', 1.1), 'arps': arps.x, 'pump': pump}


def wrapped(x, f, hz):
    """filter a loop as a loop: a second of run-up from its own end"""
    return f(np.concatenate([x[-lib.RATE:], x]), hz)[lib.RATE:]


# the drums and the bass carry it; the tune sits just behind them so the reels' own sounds have room
MIX = {
    'bgm_base': {'drums': .64, 'hall': .07, 'bass': .36, 'lead': .40, 'air': .07, 'arps': .17},
    'bgm_feature': {'drums': .54, 'hall': .06, 'bass': .33, 'lead': .50, 'air': .08, 'arps': .22},
    'bgm_slash': {'drums': .56, 'hall': .06, 'bass': .33, 'lead': .46, 'air': .07, 'arps': .22},
}


def mixdown(part, mix):
    band = mix['bass'] * part['bass'] + mix['lead'] * part['lead'] + mix['arps'] * part['arps'] + mix['air'] * part['air']
    out = mix['drums'] * wrapped(part['drums'], lp, 9500) + mix['hall'] * part['hall'] + band * part['pump']
    out = wrapped(out, hp, 40)
    out *= .92 / np.percentile(np.abs(out), 99.7)
    return np.tanh(1.2 * out) / np.tanh(1.2)


def music(track):
    return mixdown(stems(track), MIX[track])


# ── cues on the grid ─────────────────────────────────────────────────────────────────────────────────────────────

R, I = 'rpg-audio/Audio/', 'impact-sounds/Audio/'


class Cue:
    def __init__(self, seconds, loop=False):
        self.x = np.zeros(round(seconds * lib.RATE))
        self.loop = loop
        self.used = set()

    def put(self, part, at=0.0, level=1.0):
        start = round(at * lib.RATE)
        if self.loop:
            idx = (start + np.arange(len(part))) % len(self.x)
            np.add.at(self.x, idx, part * level)
            return
        n = min(len(part), len(self.x) - start)
        if n > 0:
            self.x[start:start + n] += part[:n] * level

    def rec(self, rel, at, level, shift=0.0, length=.4):
        self.put(lib.kenney(rel, length, shift), at, level)
        self.used.add('kenney:' + rel)

    def drum(self, kind, at, level, shift=0, length=.24):
        self.put(lib.sample(kind, length, shift), at, level)
        self.used.add(kind)

    def tone(self, midi, at, level, length=.12, duty=.25, decay=.06):
        t = secs(length)
        self.put(fade(pulse(midi, length, duty) * (.25 + .75 * np.exp(-t / decay)), r=min(.03, length / 3)), at, level)

    def chord(self, pitches, at, level, length=.2, strum=0.0, decay=.09):
        for i, pitch in enumerate(pitches):
            self.tone(pitch, at + i * strum, level, length, decay=decay)

    def air(self, at, length, level, lo, hi, name, peak=.6):
        """a rush of air: band noise swelling to `peak` of its length while the band moves lo -> hi"""
        t = secs(length)
        u = t / length
        noise = rng_of(name).standard_normal(len(t))
        a, b = lp(hp(noise, lo * .7), lo * 1.6), lp(hp(noise, hi * .7), min(16000, hi * 1.6))
        a, b = a / np.max(np.abs(a)), b / np.max(np.abs(b))
        env = np.where(u < peak, (u / peak) ** 1.7, ((1 - u) / (1 - peak)) ** 1.4)
        self.put((a * (1 - u) + b * u) * env, at, level)

    def done(self, low=.5, drive=1.7):
        """Master it for small speakers: they play nothing under ~350 Hz, so the body is held back, the rest pushed, and
        the soft clip turns what is left of the body into harmonics they can play."""
        run = np.concatenate([self.x, self.x]) if self.loop else self.x
        body = lp(run, 260)
        y = low * body + (run - body)
        y = np.tanh(drive * y / np.max(np.abs(y))) / np.tanh(drive)
        y = y[len(self.x):] if self.loop else fade(y, a=.0012, r=.02)
        return y, self.used


STOP_NOTES = (74, 77, 79, 81, 86)  # D F G A D: one bar's climb, home on the last reel


def stop(index):
    """reels 1-4: a stone tile dropped into its slot, each a step higher"""
    c = Cue(.30)
    c.put(drop(460 + 30 * index, 142 + 12 * index, .016, .044, .20, knock=1.0), 0, .80)
    c.drum('stone', 0, .78, index * 2 - 3)
    c.rec(R + 'metalLatch.ogg', 0, .55, 3 + index, .20)
    c.put(hp(chip_noise(.09, f'grit{index}', 2), 2300) * np.exp(-secs(.09) / .020), .002, .34)
    c.tone(STOP_NOTES[index], .004, .50, .13, decay=.05)
    c.tone(STOP_NOTES[index] - 12, .004, .34, .10, duty=.5)
    return c.done(.34, 2.6)


def last_stop():
    """reel 5: the slab that closes the row. The echo of its chord is on the sixteenths, so it hands back to the band"""
    c = Cue(.74)
    c.put(drop(230, 46, .034, .135, .50, knock=.80), 0, 1.15)
    c.drum('stone', 0, .85, -6)
    c.drum('stone', .009, .60, -2)
    c.drum('kick', 0, .50, 0, .23)
    c.rec(I + 'impactPlate_heavy_002.ogg', 0, .50, 2, .45)
    c.rec(I + 'impactMetal_medium_002.ogg', .002, .34, 4, .35)
    c.put(hp(chip_noise(.22, 'slab', 2), 1700) * np.exp(-secs(.22) / .045), .003, .30)
    for at, level in ((.004, .40), (S16, .16), (S16 * 2, .09)):
        c.chord((74, 81, 86), at, level, .17, decay=.07)
    for k, at in enumerate((S16 * 1.5, S16 * 2, S16 * 3)):
        c.drum('wood', at, .13 - .03 * k, 4 + 2 * k, .10)
    return c.done(.46, 2.6)


def tease_stop():
    """a teased reel's stop: the portcullis drops"""
    c = Cue(.80)
    c.put(drop(210, 52, .030, .12, .45, knock=.70), 0, 1.05)
    c.rec(I + 'impactMetal_heavy_001.ogg', 0, .62, 0, .5)
    c.rec(I + 'impactPlate_heavy_002.ogg', .006, .48, 3, .4)
    c.drum('stone', 0, .75, -4)
    c.put(hp(chip_noise(.20, 'gate', 2), 1900) * np.exp(-secs(.20) / .040), .002, .28)
    c.chord((69, 74, 77), .004, .34, .20, decay=.09)
    c.chord((69, 74, 77), S16 * 2, .11, .16)
    return c.done(.42, 2.4)


def launch():
    """the pull: a lever, then the five reels letting go a thirty-second apart under a rising rush"""
    c = Cue(.58)
    c.put(drop(210, 88, .018, .045, .16, knock=.6), 0, .72)
    c.rec(R + 'metalLatch.ogg', 0, .62, 1, .22)
    c.rec(I + 'impactWood_heavy_001.ogg', 0, .42, 2, .20)
    c.air(.02, .50, .52, 520, 3400, 'launch', .72)
    for i in range(5):
        c.drum('stone', S32 * i + .012, .28 + .05 * i, i * 2 - 2, .12)
        c.tone((62, 69, 74, 77, 81)[i], S32 * i + .012, .22 + .03 * i, .07, decay=.03)
    return c.done(.40, 2.2)


def bed():
    """the reels running: a wooden ratchet on the sixteenths over a low stone rumble (one bar, loops)"""
    c = Cue(BEAT * 4, loop=True)
    for s in range(16):
        beat = s % 4 == 0
        c.drum('wood', s * S16, .50 if beat else .30 if s % 2 == 0 else .22, (0, 7, 3, 7)[s % 4], .085)
        c.put(hp(chip_noise(.030, f'tick{s % 4}', 2), 2600) * np.exp(-secs(.030) / .006), s * S16, .30 if beat else .18)
        if s % 2 == 0:
            c.tone((62, 69, 65, 69)[s // 2 % 4], s * S16, .085, .07, duty=.125, decay=.03)
    t = secs(BEAT * 4)
    n = len(t)
    noise = rng_of('rumble').standard_normal(n)
    spec = np.fft.rfft(noise)
    f = np.fft.rfftfreq(n, 1 / lib.RATE)
    spec *= (f > 90) / np.maximum(1, f / 260) ** 1.3
    rumble = np.fft.irfft(spec, n)
    rumble /= np.max(np.abs(rumble))
    c.put(rumble * (.62 + .38 * np.cos(2 * np.pi * t / S16)), 0, .26)
    return c.done()


def heartbeat():
    """the tease bed: two heartbeats a bar, a frame drum rolling under them (one bar, loops)"""
    c = Cue(BEAT * 4, loop=True)
    for s, level in ((0, 1), (2, .72), (8, 1), (10, .72)):
        c.put(drop(190, 58, .025, .075, .30, knock=1.25), s * S16, level * .85)
    for s in range(16):
        c.drum('step', s * S16, .30 + .10 * (s % 4 == 0) + .014 * s, 7, .12)
        c.tone(74 if s % 2 == 0 else 75, s * S16, .20, .085, duty=.25, decay=.05)
    return c.done(.30, 2.4)


def riser():
    """one bar of rising tension that ends exactly where the teased reel lands (nothing rings past the bar line)"""
    c = Cue(BEAT * 4)
    climb = (62, 62, 63, 63, 65, 65, 67, 67, 69, 69, 70, 70, 72, 72, 73, 73)
    for s, pitch in enumerate(climb):
        k = s / 15
        c.tone(pitch, s * S16, .16 + .20 * k, S16 * .86, duty=.25, decay=.09)
        c.tone(pitch + 12, s * S16, .05 + .13 * k, S16 * .7, duty=.125, decay=.06)
        for half in ((0,) if s < 8 else (0, 1)):  # sixteenths, then thirty-seconds
            c.put(snare(ghost=True), s * S16 + half * S32, (.45 + 1.15 * k) * (.75 if half else 1))
    c.air(0, BEAT * 4, .42, 420, 5200, 'riser', .985)
    x, used = c.done(.6, 2.2)
    cut = round(.030 * lib.RATE)
    x[-cut:] *= np.linspace(1, 0, cut) ** 2
    return x, used


def line_hit():
    """the crescent cutting a winning cell. Rendered on D5: WinLines steps it up the scale, one cell a sixteenth"""
    c = Cue(.30)
    c.rec(R + 'knifeSlice.ogg', 0, .42, 4, .20)
    c.rec(I + 'impactMetal_light_001.ogg', .004, .50, 2, .28)
    c.put(drop(420, 150, .014, .028, .10, knock=.5), .002, .50)
    c.put(hp(chip_noise(.07, 'cut', 1), 3600) * np.exp(-secs(.07) / .014), 0, .22)
    c.tone(74, .003, .58, .22, decay=.07)
    c.tone(86, .003, .22, .16, duty=.125, decay=.05)
    return c.done(.40, 2.2)


def pay():
    """the amount stamped on the line: a hit, a purse of coins, a D minor chord strummed upward"""
    c = Cue(1.05)
    c.put(drop(260, 82, .020, .060, .22, knock=.55), 0, .72)
    c.chord((74, 77, 81, 86), 0, .30, .34, strum=.016, decay=.14)
    c.chord((86, 93), S16 * 2, .15, .30, decay=.12)
    c.rec(R + 'handleCoins.ogg', .01, .50, 3, .55)
    c.rec(I + 'impactBell_heavy_001.ogg', 0, .24, 14, .8)
    c.tone(93, S16 * 4, .07, .26, duty=.125, decay=.10)
    return c.done(.34, 2.2)


def tick():
    """one step of a count-up: a coin set down (WinLines / Win raise its pitch as the number climbs)"""
    c = Cue(.10)
    c.tone(86, 0, .50, .075, duty=.25, decay=.022)
    c.rec(R + 'metalClick.ogg', 0, .42, 5, .08)
    c.put(hp(chip_noise(.02, 'tick', 1), 4200) * np.exp(-secs(.02) / .004), 0, .22)
    return c.done()


def number():
    """10x-25x lands: the count's last coin and a two-beat answer"""
    c = Cue(1.35)
    c.put(drop(230, 58, .028, .11, .40, knock=.7), 0, 1.0)
    c.put(snare(), 0, .50)
    c.chord((74, 77, 81), 0, .30, .26, decay=.12)
    c.chord((77, 81, 86), S16 * 3, .30, .20, decay=.10)
    c.chord((81, 86, 89), S16 * 4, .34, .50, decay=.22)
    c.put(kick(), S16 * 4, .55)
    c.rec(R + 'handleCoins2.ogg', S16 * 4, .50, 2, .6)
    c.rec(I + 'impactBell_heavy_001.ogg', S16 * 4, .30, 7, .9)
    return c.done(.32, 2.4)


# (sixteenth, length, chord) — each level's fanfare fills its six beats, so the next one arrives on the answer
FANFARES = {
    'win_tier_big': [(0, 3, (62, 69, 74)), (3, 1, (62, 69, 74)), (4, 2, (65, 74, 77)), (6, 2, (65, 74, 77)), (8, 6, (69, 77, 81)), (14, 2, (67, 74, 79)), (16, 8, (69, 77, 81))],
    'win_tier_super': [(0, 2, (69, 74, 77)), (2, 1, (69, 74, 77)), (3, 1, (69, 74, 77)), (4, 4, (69, 77, 81)), (8, 3, (70, 77, 82)), (11, 3, (72, 79, 84)), (14, 2, (74, 81, 86)), (16, 8, (77, 81, 86))],
    'win_tier_mega': [(0, 1, (74, 81, 86)), (1, 1, (74, 81, 86)), (2, 2, (74, 81, 86)), (4, 3, (77, 84, 89)), (7, 1, (74, 81, 86)), (8, 3, (70, 82, 86)), (11, 1, (72, 84, 88)), (12, 4, (72, 84, 88)), (16, 8, (74, 86, 90))],
    'win_tier_max': [(0, 1, (74, 81, 86)), (1, 1, (74, 81, 86)), (2, 2, (74, 81, 86)), (4, 4, (77, 84, 89)), (8, 3, (70, 82, 86)), (11, 3, (72, 84, 88)), (14, 2, (74, 86, 90)), (16, 6, (74, 86, 93)), (22, 2, (72, 84, 88)), (24, 8, (74, 86, 90))],
}


def fanfare(name):
    score = FANFARES[name]
    size = {'win_tier_big': 1, 'win_tier_super': 2, 'win_tier_mega': 3, 'win_tier_max': 4}[name]
    end = max(at + length for at, length, _ in score)
    c = Cue(end * S16 + 1.1)
    # the arrival: slab, plate and crash together
    c.put(drop(200, 40, .040, .19, .7, knock=.85), 0, 1.0 + .06 * size)
    c.put(crash(), 0, .34 + .05 * size)
    c.rec(I + 'impactPlate_heavy_002.ogg', 0, .42, 0, .5)
    for at, length, notes in score:
        hold = length * S16 * .92
        for k, pitch in enumerate(notes):
            t = secs(hold)
            env = (.62 + .38 * np.exp(-t / .10)) * np.minimum(1, t / .006)
            voice = .7 * pulse(pitch, hold, .25, vibrato=.20) + .35 * pulse(pitch - .07, hold, .5)
            c.put(fade(voice * env, r=min(.09, hold / 3)), at * S16, (.27, .20, .30)[k])
        c.put(fade(tri(notes[0] - 24, min(hold, .5)), r=.05), at * S16, .30)
        c.put(snare(ghost=length < 3), at * S16, .75)
        if length >= 3:
            c.put(kick(), at * S16, .62)
    for s in range(0, end, 1 if size >= 3 else 2):  # the run under it
        c.tone((62, 69, 74, 77, 81, 77, 74, 69)[s % 8] + 12, s * S16, .055 + .012 * size, S16 * .8, duty=.125, decay=.05)
    if size >= 2:
        for k in range(4 * size):
            c.rec(R + ('handleCoins.ogg' if k % 2 else 'handleCoins2.ogg'), (4 + k * 2) * S16 if (4 + k * 2) < end else 0, .16, 2 + k % 3, .5)
    c.rec(I + 'impactBell_heavy_001.ogg', 16 * S16, .34, 7, 1.2)
    c.put(crash(), 16 * S16, .22 + .04 * size)
    return c.done(.36, 2.3)


def shimmer():
    """under the count-up: coins falling on the sixteenths (one bar, loops)"""
    c = Cue(BEAT * 4, loop=True)
    order = (86, 81, 89, 86, 93, 89, 86, 81, 84, 81, 88, 84, 93, 88, 84, 81)
    for s, pitch in enumerate(order):
        c.tone(pitch, s * S16, .30 if s % 4 == 0 else .18, .10, duty=.125, decay=.035)
        c.rec(R + 'metalClick.ogg', s * S16 + .004, .20 if s % 2 == 0 else .11, 6 + s % 4, .07)
    for s in (2, 6, 10, 14):
        c.rec(R + 'handleCoins.ogg', s * S16, .17, 4, .32)
    return c.done(.5, 1.5)


def slash():
    """the knight's cut: a short heave, then the blade. The blade is at `SLASH_AT` seconds, not at the start"""
    c = Cue(.62)
    c.air(0, .20, .55, 700, 2600, 'heave', .86)
    c.rec(R + 'cloth2.ogg', 0, .30, 2, .18)
    at = SLASH_AT
    c.rec(R + 'knifeSlice.ogg', at - .02, .80, 1, .30)
    c.rec(R + 'drawKnife2.ogg', at, .42, 4, .40)
    c.rec(I + 'impactMetal_light_003.ogg', at + .01, .40, 5, .35)
    c.put(drop(240, 90, .02, .05, .18, knock=.5), at, .55)
    c.put(hp(chip_noise(.12, 'blade', 1), 3000) * np.exp(-secs(.12) / .028), at, .34)
    c.chord((81, 86), at, .34, .24, decay=.10)
    return c.done(.45, 2.0)


SLASH_AT = .13

CUES = {
    **{f'clapper_{i + 1}': (lambda i=i: stop(i)) for i in range(4)},
    'clapper_5': last_stop, 'reel_stop_block': tease_stop, 'spin': launch, 'reel_bed': bed, 'reel_tension': heartbeat,
    'tease_riser': riser, 'line_hit': line_hit, 'line_win': pay, 'count_tick': tick, 'board_number': number,
    'coin_shimmer': shimmer, 'cast_swing': slash, **{name: (lambda name=name: fanfare(name)) for name in FANFARES},
}
LOOPS = {'reel_bed', 'reel_tension', 'coin_shimmer'}
# an m4a carries encoder silence in front: not for a loop's seam, nor for the riser, which has to END on its beat
WAV = LOOPS | {'tease_riser'}
# peak level written to the file (the rest use build_loot_knight_audio's .76)
PEAKS = {'reel_bed': .60, 'reel_tension': .62, 'coin_shimmer': .52, 'clapper_5': .92, 'reel_stop_block': .90, 'cast_swing': .86,
         'line_hit': .84, 'line_win': .84, 'board_number': .90, 'tease_riser': .80, **{f'clapper_{i}': .84 for i in range(1, 5)},
         'win_tier_big': .86, 'win_tier_super': .88, 'win_tier_mega': .90, 'win_tier_max': .92}
