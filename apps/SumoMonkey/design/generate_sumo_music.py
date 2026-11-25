"""Sumo Monkey - the two scores (2026-11-19). Called by generate_sumo_audio.py;
also runnable alone:

    /Applications/anaconda3/bin/python3 design/generate_sumo_music.py [bgm_main|bgm_fs]

Main game  "Dohyo Matsuri"    E minyo (E G A B D), 120 bpm, 32 bars = 64.0 s
           stems  bed         odaiko + chu-daiko, bass koto, sho      always on
                  percussion  shime-daiko 16ths, atarigane, hyoshigi  0.45 idle, 1 while spinning
                  lead        shamisen riffs, shakuhachi, koto        while spinning
Free spins "Yokozuna Rush"    A yo (A B D E G), 150 bpm, 40 bars = 64.0 s
           stems  bed   the drum ensemble, bass koto gallop            always on
                  l2    shamisen 16th ostinato, atarigane              0.65, full from meter rung 1
                  l3    shakuhachi hook, koto answers, cymbals, gong   from rung 1, full from rung 2

A festival band (matsuri-bayashi) rather than a pop track: the drums carry
the groove the way a taiko group does - odaiko on the big beats, chu-daiko on
the backbeat, the shime-daiko's 'ten-tsuku' 16ths, the hand gong's
'chan-chiki' - and the melody passes between a tsugaru-style shamisen, a
breathy shakuhachi and the koto. Same instruments as the SFX
(sumo_audio_dsp), same five notes (D E G A B), so a cue never clashes.

Not an audible loop: every section is written out (riff, theme, riff up an
octave, breakdown, build), timing and velocity are humanised from a fixed
seed, and each loop is over a minute. Carved -2.5 dB around 2.8 kHz where the
interface and the bells speak; the full mix of all stems is set to -20 LUFS
integrated with true peak <= -2.2 dBTP before encoding.

Loops are rendered circularly (notes and tails past the end wrap onto the
start), then padded with PAD seconds of their own wrap on both sides before
AAC encoding; Sound.svelte loops [PAD, PAD + L], and its MUSIC table must
carry exactly LOOPS below (64 and 64).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sumo_audio_dsp import (KANE_F, SR, Bus, bass_koto, chu, db, dora, hachi, hp, hyoshigi, hz, hzn, ka, kane, koto,  # noqa: E402
                            loudness, n_of, nm, note_name, odaiko, peq, rng_for, shakuhachi, shamisen, shime, sho,
                            step, true_peak, verb)

APP = Path(__file__).resolve().parents[1]
OUT = APP / 'static/assets/audio/sumo'
PAD = 0.5
LOOPS = {'bgm_main': 64.0, 'bgm_fs': 64.0}
STEMS = {'bgm_main': ('bed', 'percussion', 'lead'), 'bgm_fs': ('bed', 'l2', 'l3')}
STEM_FILES = [f'{k}_{s}.m4a' for k, v in STEMS.items() for s in v]

FIFTH = {'E': 'B', 'G': 'D', 'D': 'A', 'A': 'E', 'B': 'E'}  # B has no fifth in the set: the fourth
PAD_CHORD = {'E': ['E4', 'B4', 'D5'], 'G': ['G4', 'B4', 'D5'], 'D': ['D4', 'A4', 'E5'], 'A': ['A4', 'B4', 'E5'],
             'B': ['B3', 'E4', 'A4']}


class Kit:
    """Round-robin drum hits in velocity layers, rendered once."""

    LAYERS = (0.5, 0.8, 1.1)

    def __init__(self, r):
        self.r = r
        g = lambda i, j: np.random.default_rng([31, i, j])  # noqa: E731
        self.v = {
            'od': [[odaiko(g(1, j * 3 + k), v, 55.0 * (1 + 0.006 * (k - 1))) for k in range(3)] for j, v in enumerate(self.LAYERS)],
            'ch': [[chu(g(2, j * 3 + k), v, 110 * (1 + 0.008 * (k - 1))) for k in range(3)] for j, v in enumerate(self.LAYERS)],
            'sh': [[shime(g(3, j * 4 + k), v, 493.9 * (1 + 0.004 * (k - 1.5))) for k in range(4)] for j, v in enumerate(self.LAYERS)],
            'ka': [[ka(g(4, k), 1100 + 50 * k) for k in range(3)]] * 3,
            'kc': [[kane(g(5, k), KANE_F, True, 0.85) for k in range(3)]] * 3,
            'kd': [[kane(g(6, k), KANE_F, False, 0.55) for k in range(3)]] * 3,
            'hy': [[hyoshigi(g(7, k), 2350, 0.9) for k in range(3)]] * 3,
            'hc': [[hachi(g(8, k), 2.4) for k in range(2)]] * 3,
        }

    def __call__(self, name, vel=0.8):
        layers = self.v[name]
        j = int(np.argmin([abs(vel - L) for L in self.LAYERS]))
        v = layers[j]
        return v[self.r.integers(len(v))]


class Score:
    def __init__(self, name, bpm, bars, stems):
        self.r = rng_for(name)
        self.beat = 60 / bpm
        self.bar = 4 * self.beat
        self.L = bars * self.bar
        self.t = {s: Bus(self.L, circular=True) for s in stems}
        self.kit = Kit(self.r)

    def add(self, stem, sig, at, g=1.0, p=0.0, human=0.004):
        jit = self.r.normal(0, human) if human else 0.0
        vel = 1 + self.r.normal(0, 0.06) if human else 1.0
        at = at + jit
        self.t[stem].add(sig, at if at >= 0 else self.L + at, g * vel, p)

    def hit(self, stem, name, at, g=1.0, p=0.0, vel=0.8):
        self.add(stem, self.kit(name, vel), at, g, p)

    def sham(self, stem, nn, at, beats, g, p=-0.3, sawari=0.4, slap=0.6):
        m = nn if isinstance(nn, int) else nm(nn)
        self.add(stem, shamisen(hzn(m), beats * self.beat + 0.45, self.r, 0.9, sawari, slap, mute=beats * self.beat * 0.95),
                 at, g, p)

    def strum(self, stem, notes, at, g, p=-0.3, dur=None):
        dur = dur or self.bar
        for i, nn in enumerate(notes):
            self.add(stem, shamisen(hz(nn), dur, self.r, 1.0, 0.45, 0.5 if i == 0 else 0.15) * g / np.sqrt(len(notes)),
                     at + i * 0.014, 1.0, p, human=0.002 if i else 0.004)

    def koto(self, stem, nn, at, beats, g, p=0.3):
        self.add(stem, koto(hz(nn), max(1.2, beats * self.beat + 0.8), self.r, 2.2, 0.5), at, g, p)

    def bass(self, stem, nn, at, beats, g=0.6):
        self.add(stem, bass_koto(hz(nn), beats * self.beat + 0.3, self.r, 1.6, mute=beats * self.beat * 0.92),
                 at, g, 0.0, human=0.003)

    def pad(self, stem, centre, at, bars, g, p=-0.2):
        dur = bars * self.bar + 0.8
        self.add(stem, sho([hz(n_) for n_ in PAD_CHORD[centre]], dur, np.random.default_rng(self.r.integers(1 << 30)),
                           0.7, 0.9), at, g, p, human=0)

    def shaku(self, stem, notes, at, g, p=0.2, shift=0):
        notes = [(s, d, step(nn, 5 * shift) if shift else nn) for s, d, nn in notes]
        self.add(stem, shakuhachi(notes, self.beat, np.random.default_rng(self.r.integers(1 << 30)), 0.3), at, g, p,
                 human=0)


def root_of(centre: str, octave: int) -> str:
    return f'{centre}{octave}'


# ═══════════════════════════════════════════════════════════════════════════
#  MAIN - "Dohyo Matsuri" (E minyo, 120 bpm, 32 bars)
# ═══════════════════════════════════════════════════════════════════════════

MAIN_CENTRES = (['E', 'E', 'G', 'D', 'E', 'E', 'A', 'B'] +     # A   0-7   shamisen riff
                ['G', 'D', 'E', 'E', 'G', 'D', 'A', 'B'] +     # B   8-15  shakuhachi theme
                ['E', 'E', 'G', 'D', 'E', 'E', 'A', 'B'] +     # A2 16-23  riff up an octave
                ['A', 'A', 'G', 'G'] +                         # C  24-27  breakdown
                ['E', 'G', 'A', 'B'])                          # D  28-31  build + turnaround

# shamisen riffs, E minyo: per bar, (eighth, note, eighths)
RIFF = [
    [(0, 'E4', 1), (1, 'E4', 1), (2, 'B4', 1), (3, 'A4', 1), (4, 'B4', 1), (5, 'D5', 1), (6, 'B4', 1), (7, 'A4', 1)],
    [(0, 'G4', 1), (1, 'A4', 1), (2, 'B4', 2), (4, 'A4', 1), (5, 'G4', 1), (6, 'E4', 2)],
    [(0, 'G4', 1), (1, 'B4', 1), (2, 'D5', 1), (3, 'B4', 1), (4, 'D5', 1), (5, 'E5', 1), (6, 'D5', 1), (7, 'B4', 1)],
    [(0, 'A4', 1), (1, 'D5', 1), (2, 'A4', 1), (3, 'G4', 1), (4, 'E4', 2), (6, 'D4', 1), (7, 'E4', 1)],
    [(0, 'E4', 1), (1, 'E4', 1), (2, 'B4', 1), (3, 'A4', 1), (4, 'B4', 1), (5, 'E5', 1), (6, 'D5', 1), (7, 'B4', 1)],
    [(0, 'A4', 1), (1, 'B4', 1), (2, 'D5', 2), (4, 'B4', 1), (5, 'A4', 1), (6, 'G4', 2)],
    [(0, 'A4', 1), (1, 'A4', 1), (2, 'E5', 1), (3, 'D5', 1), (4, 'B4', 1), (5, 'A4', 1), (6, 'G4', 1), (7, 'A4', 1)],
    [(0, 'B4', 2), (2, 'A4', 1), (3, 'G4', 1), (4, 'E4', 1), (5, 'D4', 1), (6, 'E4', 2)],
]
THEME_B = [(0, 2, 'D5'), (2, 1, 'E5'), (3, 1, 'D5'), (4, 4, 'B4'),
           (8, 3, 'A4'), (11, 1, 'B4'), (12, 4, 'E5'),
           (16, 2, 'G5'), (18, 1, 'E5'), (19, 1, 'D5'), (20, 4, 'E5'),
           (24, 2, 'D5'), (26, 2, 'B4'), (28, 3, 'A4'), (31, 1, 'B4')]
SOLO_C = [(0, 4, 'E5'), (4, 2, 'D5'), (6, 2, 'B4'), (8, 6, 'A4'), (14, 2, 'B4')]


def render_main():
    sc = Score('bgm_main_sumo', 120, len(MAIN_CENTRES), STEMS['bgm_main'])
    beat, bar = sc.beat, sc.bar
    for b, c in enumerate(MAIN_CENTRES):
        t0 = b * bar
        sect = 0 if b < 8 else 1 if b < 16 else 2 if b < 24 else 3 if b < 28 else 4
        last = b in (7, 15, 23, 27, 31)
        # ── big drums (bed) ──
        if sect == 3:
            sc.hit('bed', 'od', t0, 0.9, vel=0.8)
            if b == 27:
                for i, at in enumerate((2.0, 2.5, 3.0, 3.25, 3.5, 3.75)):
                    sc.hit('bed', 'ch', t0 + at * beat, 0.5 + 0.06 * i, -0.2, vel=0.6 + 0.08 * i)
        else:
            sc.hit('bed', 'od', t0, 1.0, vel=1.0)
            sc.hit('bed', 'od', t0 + 1.5 * beat, 0.45, vel=0.5)
            sc.hit('bed', 'od', t0 + 2 * beat, 0.85, vel=0.8)
            if b % 2 == 1 or sect == 4:
                sc.hit('bed', 'od', t0 + 3.5 * beat, 0.5, vel=0.5)
            sc.hit('bed', 'ch', t0 + beat, 0.6, -0.15, vel=0.8)
            sc.hit('bed', 'ch', t0 + 3 * beat, 0.65, -0.15, vel=0.8)
            if last:
                fill = [(2.5, 'ch'), (2.75, 'ch'), (3.0, 'od'), (3.25, 'ch'), (3.5, 'ch'), (3.75, 'od')]
                for i, (at, d) in enumerate(fill):
                    sc.hit('bed', d, t0 + at * beat, 0.55 + 0.05 * i, -0.3 + 0.12 * i, vel=0.7 + 0.06 * i)
        # ── small drums and metal (percussion) ──
        dense = sect in (2, 4)
        if sect == 3:
            for e in range(8):
                sc.hit('percussion', 'sh', t0 + e * beat / 2, 0.28 if e % 2 else 0.36, 0.25, vel=0.5)
            sc.hit('percussion', 'hy', t0 + 3 * beat, 0.42, -0.1)
        else:
            for s16 in range(16):
                on = s16 % 2 == 0 or dense or s16 in (6, 7, 14, 15)  # ten-tsuku pickups
                if on:
                    acc = 1.0 if s16 % 4 == 0 else 0.75 if s16 % 2 == 0 else 0.5
                    sc.hit('percussion', 'sh', t0 + s16 * beat / 4, 0.36 * acc, 0.25, vel=acc)
            for e in range(8):
                sc.hit('percussion', 'kc' if e % 2 == 0 else 'kd', t0 + e * beat / 2, 0.13 if e % 2 == 0 else 0.09, 0.35)
            sc.hit('percussion', 'ka', t0 + 3.5 * beat, 0.25, -0.25)
            if b % 4 == 3:
                sc.hit('percussion', 'hy', t0 + 3 * beat, 0.4, -0.1)
        if b in (0, 16, 28):
            sc.hit('percussion', 'hc', t0, 0.3, 0.3)
        # ── low end and pad (bed) ──
        if sect == 3:
            sc.bass('bed', root_of(c, 2), t0, 3.5, 0.55)
        else:
            pat = [(0, 0, 1.5), (1.5, 1, 0.5), (2, 2, 1.0), (3, 1, 0.5), (3.5, 0, 0.5)]
            for off, which, ln in pat:
                nn = root_of(c, 2) if which == 0 else root_of(FIFTH[c], 2) if which == 1 else root_of(c, 3)
                if nm(nn) > nm('B2') and which == 1:
                    nn = step(nn, -5)
                sc.bass('bed', nn, t0 + off * beat, ln, 0.6)
        if sect in (1, 3, 4):
            sc.pad('bed', c, t0, 1, 0.22 if sect != 3 else 0.3)
        # ── lead ──
        if sect == 0:
            for e8, nn, ln in RIFF[b % 8]:
                sc.sham('lead', nn, t0 + e8 * beat / 2, ln / 2, 0.55)
            if b % 2 == 0:
                sc.sham('lead', 'E3', t0, 0.5, 0.22, p=-0.35, sawari=0.6, slap=0.9)
        elif sect == 1:
            sc.strum('lead', [root_of(c, 3), root_of(FIFTH[c], 3 if FIFTH[c] in 'AB' else 4), root_of(c, 4)], t0, 0.4)
            sc.strum('lead', [root_of(c, 3), root_of(c, 4)], t0 + 1.5 * beat, 0.25, dur=0.6)
            if b in (11, 15):
                lick = [(2, 'B4', 0.5), (2.5, 'D5', 0.5), (3, 'E5', 1)] if b == 11 else [(2, 'G4', 0.5), (2.5, 'A4', 0.5), (3, 'B4', 1)]
                for s, nn, ln in lick:
                    sc.koto('lead', nn, t0 + s * beat, ln, 0.45, p=0.35)
        elif sect == 2:
            for e8, nn, ln in RIFF[b % 8]:
                hi = step(nn, 5)
                sc.sham('lead', hi if nm(hi) <= nm('E6') else nn, t0 + e8 * beat / 2, ln / 2, 0.48, p=-0.35)
                sc.koto('lead', nn, t0 + e8 * beat / 2, ln / 2, 0.16, p=0.35)
        elif sect == 3:
            for q in range(0, 4, 2):
                sc.koto('lead', PAD_CHORD[c][q % 3], t0 + q * beat + 0.5 * beat, 1.5, 0.22, p=0.4)
        else:  # build: shamisen tremolo, crescendo, a run up into the loop
            g = 0.22 + 0.06 * (b - 28)
            for s16 in range(16):
                nn = root_of(c, 4) if s16 % 2 == 0 else root_of(c, 3)
                sc.sham('lead', nn, t0 + s16 * beat / 4, 0.25, g * (1.0 if s16 % 4 == 0 else 0.75), p=-0.3)
            if b == 31:
                for i, nn in enumerate(['E4', 'G4', 'A4', 'B4', 'D5', 'E5', 'G5', 'A5']):
                    sc.koto('lead', nn, t0 + 2 * beat + i * beat / 4, 0.25, 0.3, p=-0.3 + 0.08 * i)
    sc.shaku('lead', THEME_B, 8 * bar, 0.55)
    sc.shaku('lead', SOLO_C, 24 * bar, 0.6)
    # a quiet low koto ghost of the theme under A2, so the second A is not a copy
    for s_, d_, nn in THEME_B[:7]:
        sc.koto('lead', step(nn, -5), 18 * bar + s_ * beat, d_, 0.16, p=0.4)

    bed = verb(sc.t['bed'].out(), 'room', 0.14, circular=True)
    perc = verb(sc.t['percussion'].out(), 'room', 0.12, circular=True)
    lead = verb(verb(sc.t['lead'].out(), 'plate', 0.18, circular=True), 'arena', 0.06, circular=True)
    return sc.L, {'bed': bed, 'percussion': perc, 'lead': lead}


# ═══════════════════════════════════════════════════════════════════════════
#  FREE SPINS - "Yokozuna Rush" (A yo, 150 bpm, 40 bars)
# ═══════════════════════════════════════════════════════════════════════════

FS_CENTRES = (['A', 'A', 'G', 'E', 'A', 'A', 'D', 'E'] +     # A   0-7
              ['A', 'G', 'E', 'D', 'A', 'G', 'D', 'E'] +     # B   8-15  hook
              ['G', 'A', 'E', 'A', 'G', 'A', 'D', 'E'] +     # C  16-23  answer
              ['A', 'G', 'E', 'D', 'A', 'G', 'D', 'E'] +     # D  24-31  climax
              ['A', 'A', 'G', 'G'] +                         # E  32-35  breakdown
              ['A', 'G', 'D', 'E'])                          # T  36-39  build / turnaround

FS_HOOK = [(0, 1.5, 'E5'), (1.5, 0.5, 'D5'), (2, 1, 'B4'), (3, 1, 'A4'), (4, 2, 'E5'), (6, 1, 'G5'), (7, 1, 'E5'),
           (8, 1.5, 'D5'), (9.5, 0.5, 'E5'), (10, 1, 'G5'), (11, 1, 'A5'), (12, 4, 'E5'),
           (16, 1.5, 'E5'), (17.5, 0.5, 'D5'), (18, 1, 'B4'), (19, 1, 'A4'), (20, 2, 'G4'), (22, 1, 'A4'), (23, 1, 'B4'),
           (24, 1, 'D5'), (25, 1, 'B4'), (26, 1, 'A4'), (27, 1, 'G4'), (28, 4, 'A4')]
FS_ANSWER = [(0, 2, 'A5'), (2, 1, 'G5'), (3, 1, 'E5'), (4, 2, 'D5'), (6, 2, 'B4'),
             (8, 2, 'D5'), (10, 1, 'E5'), (11, 1, 'G5'), (12, 4, 'E5'),
             (16, 2, 'A5'), (18, 1, 'B5'), (19, 1, 'D6'), (20, 2, 'B5'), (22, 2, 'G5'),
             (24, 2, 'A5'), (26, 1, 'E5'), (27, 1, 'D5'), (28, 4, 'E5')]


def render_fs():
    sc = Score('bgm_fs_sumo', 150, len(FS_CENTRES), STEMS['bgm_fs'])
    beat, bar = sc.beat, sc.bar
    for b, c in enumerate(FS_CENTRES):
        t0 = b * bar
        sect = b // 8 if b < 32 else 4 if b < 36 else 5
        last = b in (7, 15, 23, 31, 35, 39)
        breakdown = sect == 4
        # ── drums (bed) ──
        if breakdown:
            sc.hit('bed', 'od', t0, 0.85, vel=0.8)
            sc.hit('bed', 'od', t0 + 2.5 * beat, 0.5, vel=0.5)
            for s16 in range(8):
                sc.hit('bed', 'sh', t0 + s16 * beat / 2, 0.22 if s16 % 2 else 0.3, 0.3, vel=0.5)
        else:
            four = sect >= 3
            for q in range(4):
                if q in (0, 2) or four:
                    sc.hit('bed', 'od', t0 + q * beat, 1.0 if q in (0, 2) else 0.75, vel=1.0 if q in (0, 2) else 0.8)
            sc.hit('bed', 'od', t0 + 2.75 * beat, 0.45, vel=0.5)
            sc.hit('bed', 'ch', t0 + beat, 0.62, -0.15, vel=0.9)
            sc.hit('bed', 'ch', t0 + 3 * beat, 0.66, -0.15, vel=0.9)
            sc.hit('bed', 'ch', t0 + 3.5 * beat, 0.35, -0.2, vel=0.5)
            for s16 in range(16):
                acc = (1.0, 0.45, 0.7, 0.45)[s16 % 4]
                sc.hit('bed', 'sh', t0 + s16 * beat / 4, 0.34 * acc, 0.25, vel=acc)
        if 36 <= b < 40:  # build: chu-daiko 8ths then 16ths into the turnaround
            k = 8 if b < 38 else 16
            for i in range(k):
                sc.hit('bed', 'ch', t0 + i * 4 * beat / k, 0.2 + 0.35 * (b - 36 + i / k) / 4, -0.2, vel=0.5 + 0.12 * (b - 36))
        if last:
            for i, at in enumerate((2, 2.25, 2.5, 2.75, 3, 3.25, 3.5, 3.75)):
                sc.hit('bed', 'ch' if i < 6 else 'od', t0 + at * beat, 0.5 + 0.04 * i, -0.3 + 0.08 * i, vel=0.7 + 0.05 * i)
        # ── gallop bass (bed) ──
        if breakdown:
            sc.bass('bed', root_of(c, 2), t0, 2, 0.55)
            sc.bass('bed', step(root_of(FIFTH[c], 2), -5) if nm(root_of(FIFTH[c], 2)) > nm('B2') else root_of(FIFTH[c], 2),
                    t0 + 2 * beat, 2, 0.45)
        else:
            for q in range(4):
                for off, ln in ((0, 0.45), (0.5, 0.22), (0.75, 0.22)):
                    sc.bass('bed', root_of(c, 2), t0 + (q + off) * beat, ln, 0.58)
        # ── l2: shamisen ostinato + hand gong ──
        if breakdown:
            sc.strum('l2', [root_of(c, 3), root_of(c, 4)], t0, 0.35)
            sc.pad('l2', c, t0, 1, 0.3)
        else:
            f5 = root_of(FIFTH[c], 3) if nm(root_of(FIFTH[c], 3)) > nm(root_of(c, 3)) else root_of(FIFTH[c], 4)
            pat = [root_of(c, 3), root_of(c, 4), f5, root_of(c, 4)]
            for s16 in range(16):
                sc.sham('l2', pat[s16 % 4], t0 + s16 * beat / 4, 0.25, 0.26 * (1.0 if s16 % 4 == 0 else 0.7), p=-0.35,
                        sawari=0.35, slap=0.5)
            for e in range(8):
                sc.hit('l2', 'kc' if e % 2 == 0 else 'kd', t0 + e * beat / 2, 0.12 if e % 2 == 0 else 0.08, 0.35)
        # ── l3: section heads ──
        if b % 8 == 0 and b < 32:
            sc.hit('l3', 'hc', t0, 0.42, 0.3)
            sc.hit('l3', 'hy', t0, 0.35, -0.2)
        if b == 24:
            sc.add('l3', dora(np.random.default_rng([41, 1]), hz('A1'), 5.0), t0, 0.32, 0.0, human=0)
        if b == 36:
            sc.hit('l3', 'hc', t0, 0.35, -0.3)
        if b % 4 == 3 and not breakdown:
            sc.hit('l3', 'hy', t0 + 3 * beat, 0.3, 0.2)
    # A: the koto outlines the hook low, so l3 is never empty
    for s, d, nn in FS_HOOK:
        sc.koto('l3', step(nn, -5), s * beat, d, 0.32, p=0.3)
    sc.shaku('l3', FS_HOOK, 8 * bar, 0.6)
    for s, d, nn in FS_ANSWER:
        sc.koto('l3', nn, 16 * bar + s * beat, d, 0.38, p=0.3)
        sc.sham('l3', nn, 16 * bar + s * beat, min(d, 1.0), 0.22, p=-0.2)
    sc.shaku('l3', FS_ANSWER, 24 * bar, 0.55)
    for s, d, nn in FS_HOOK:
        sc.koto('l3', nn, 24 * bar + s * beat, d, 0.22, p=0.35)
    sc.shaku('l3', [(s * 2, d * 2, nn) for s, d, nn in FS_HOOK[:7]], 32 * bar, 0.3)
    for i, nn in enumerate(['E5', 'D5', 'B4', 'A4', 'G4', 'A4', 'B4', 'D5', 'E5', 'G5', 'A5', 'B5', 'D6', 'B5', 'A5', 'E5']):
        sc.koto('l3', nn, 38 * bar + i * beat / 2, 0.5, 0.35, p=-0.3 + 0.04 * i)

    bed = verb(sc.t['bed'].out(), 'room', 0.13, circular=True)
    l2 = verb(sc.t['l2'].out(), 'room', 0.14, circular=True)
    l3 = verb(verb(sc.t['l3'].out(), 'plate', 0.2, circular=True), 'arena', 0.06, circular=True)
    return sc.L, {'bed': bed, 'l2': l2, 'l3': l3}


# ═══════════════════════════════════════════════════════════════════════════

def _carve(x):
    """Leave room for the SFX: a broad dip where the bells and the interface
    speak, and nothing below 35 Hz. Filtered CIRCULARLY - the loop's own last
    second runs through the filters first, so their state at sample 0 is what
    it is at the wrap. Filtering the loop as a plain array starts the filters
    cold at 0 and leaves a step at the seam (measured on the first build)."""
    k = n_of(1.0)
    y = np.concatenate([x[:, -k:], x], axis=1)
    return peq(hp(y, 35), 2800, -2.5, 0.8)[:, k:]


def _encode(name, x, L, rows):
    from generate_sumo_audio import write_m4a
    p = n_of(PAD)
    padded = np.concatenate([x[:, -p:], x, x[:, :p]], axis=1)
    m4a = OUT / f'{name}.m4a'
    write_m4a(m4a, padded, 160000)
    Ls = loudness(x)
    rows[m4a.name] = {'loop_seconds': L, 'pad_seconds': PAD, 'I_render': round(Ls['I'], 1)}
    print(f'  {name:22s} loop {L:6.2f}s  I {Ls["I"]:6.1f}  TP {true_peak(x):6.2f}  -> {m4a.stat().st_size // 1024} KB',
          flush=True)


# Each stem's integrated loudness relative to the bed (measured, then set):
# the small drums and the hand gong sit under the big drums like a hi-hat
# layer would, the melody just under the bed. Raw renders were 15-17 LU
# apart (a shime stroke or a muted 16th carries very little energy).
STEM_REL = {'bgm_main': {'bed': 0.0, 'percussion': -6.0, 'lead': -1.5},
            'bgm_fs': {'bed': 0.0, 'l2': -4.0, 'l3': -1.5}}


def _master(name, L, stems, rows, target=-20.0, ceiling=-2.2):
    stems = {k: _carve(v) for k, v in stems.items()}
    ref = loudness(stems['bed'])['I']
    for k, v in list(stems.items()):
        raw = loudness(v)['I']
        stems[k] = v * db(ref + STEM_REL[name][k] - raw)
        print(f'    stem {k:11s} raw I {raw:6.1f} -> {loudness(stems[k])["I"]:6.1f}', flush=True)
    mixd = sum(stems.values())
    g = db(target - loudness(mixd)['I'])
    tp = true_peak(mixd * g)
    if tp > ceiling:
        g *= db(ceiling - tp)
    full = mixd * g
    Lf = loudness(full)
    print(f'  {name} full mix: I {Lf["I"]:.1f} LUFS, TP {true_peak(full):.2f}', flush=True)
    rows[f'{name}__mix_render'] = {'I': round(Lf['I'], 1), 'TP': round(true_peak(full), 2), 'loop_seconds': L}
    for k, v in stems.items():
        _encode(f'{name}_{k}', v * g, L, rows)


def music_all(only=None, rows=None):
    rows = {} if rows is None else rows
    want = (lambda n: True) if not only else (lambda n: n in only)
    OUT.mkdir(parents=True, exist_ok=True)
    print('MUSIC', flush=True)
    if want('bgm_main'):
        L, stems = render_main()
        assert abs(L - LOOPS['bgm_main']) < 1e-9, L
        _master('bgm_main', L, stems, rows)
    if want('bgm_fs'):
        L, stems = render_fs()
        assert abs(L - LOOPS['bgm_fs']) < 1e-9, L
        _master('bgm_fs', L, stems, rows)
    return rows


if __name__ == '__main__':
    music_all(set(sys.argv[1:]) or None)
