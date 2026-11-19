"""Pickle Panic - the two scores, v3 (2026-11-18). Called by
generate_pickle_audio_v3.py; also runnable alone:

    /Applications/anaconda3/bin/python3 design/generate_pickle_music_v3.py

Main game  "Brine Diner Stomp"   E minor, 133.33 bpm, 36 bars = 64.8 s
           stems  bed         bass + combo organ                 always on
                  percussion  drums, tambourine                  0.45 idle, 1 while spinning
                  lead        surf guitar riffs, theremin        while spinning
Free spins "Panic in the Brine"  A minor, 160 bpm, 44 bars = 66.0 s
           stems  bed   drums + galloping bass                   always on
                  l2    organ stabs, tremolo guitar              0.65, full from Cook rung 1
                  l3    theremin/horn hook, crashes              from Cook rung 1, full from 2

Same instruments as the SFX (pickle_dsp_v3): Karplus-Strong surf guitar and
bass through a valve combo and a spring tank, a reed combo organ, a horn
section, a theremin, synthesised drums with round-robin variations.

Not an audible loop: every section is written out, no bar is a copy of
another (riffs move an octave, answer each other, drop out for a breakdown,
fills change), timing and velocity are humanised from a fixed seed, and the
loop is long (over a minute) - the v2 bed's first complaint.

Sits under the SFX: the main score keeps its melodies in E minor pentatonic
+ C (exactly the G A B C D E set the SFX use) and avoids sustained F#; the
free-spin score is A minor with F only inside chords. Both are carved -2.5 dB
around 2.8 kHz, where the interface and the bells speak, and the full mix of
all stems is set to -20 LUFS integrated (true peak <= -1 dBTP).

Loops are rendered circularly (notes and reverb tails that run past the end
wrap onto the start), then padded with PAD seconds of their own wrap on both
sides before AAC encoding; Sound.svelte loops [PAD, PAD + L] and its MUSIC
table must carry these exact L values (64.8 and 66).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pickle_dsp_v3 import (SR, Bus, adsr, bass_pluck, crash, glide_curve, hat, horn, hzm, kick, lp, hp, loudness,  # noqa: E402
                           n_of, nm, note_name, organ_note, peq, rng_for, ride, shaker, snare, surf_gtr, tamb, theremin,
                           tom, true_peak, verb, db, clap)

APP = Path(__file__).resolve().parents[1]
OUT = APP / 'static/assets/audio/pickle'
PAD = 0.5

CHORD = {
    'Em': ['E', 'G', 'B'], 'C': ['C', 'E', 'G'], 'Am': ['A', 'C', 'E'], 'G': ['G', 'B', 'D'],
    'Em7': ['E', 'G', 'B', 'D'], 'Cmaj7': ['C', 'E', 'G', 'B'], 'Am7': ['A', 'C', 'E', 'G'],
    'F': ['F', 'A', 'C'], 'Dm': ['D', 'F', 'A'], 'Fmaj7': ['F', 'A', 'C', 'E'], 'Esus4': ['E', 'A', 'B'],
    'Gsus4': ['G', 'C', 'D'], 'Asus2': ['A', 'B', 'E'],
}


def voicing(chord, octave):
    tones = CHORD[chord]
    base = nm(f'{tones[0]}{octave}')
    out = []
    for tn in tones:
        m = nm(f'{tn}{octave}')
        while m < base:
            m += 12
        out.append(m)
    return out


class Kit:
    """Round-robin drum hits, rendered once."""

    def __init__(self, r):
        self.r = r
        self.v = {
            'k': [kick(np.random.default_rng([1, i]), 140 + 5 * i, 47, 0.5) for i in range(4)],
            's': [snare(np.random.default_rng([2, i]), 188 + 4 * i) for i in range(4)],
            'g': [snare(np.random.default_rng([3, i]), 200, 0.15, 0.6, 0.06) * 0.35 for i in range(3)],
            'h': [hat(np.random.default_rng([4, i])) for i in range(6)],
            'o': [hat(np.random.default_rng([5, i]), True) for i in range(3)],
            't': [tamb(np.random.default_rng([6, i])) for i in range(3)],
            'sh': [shaker(np.random.default_rng([7, i])) for i in range(4)],
            'c': [crash(np.random.default_rng([8, i]), 2.6) for i in range(2)],
            'rd': [ride(np.random.default_rng([9, i])) for i in range(3)],
            'cl': [clap(np.random.default_rng([10, i])) for i in range(2)],
            'tl': [tom(np.random.default_rng([11, 0]), 98)], 'tm': [tom(np.random.default_rng([11, 1]), 131)],
            'th': [tom(np.random.default_rng([11, 2]), 175)],
        }

    def __call__(self, name):
        v = self.v[name]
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
        self.t[stem].add(sig, max(0.0, at + jit) if at + jit >= 0 else self.L + at + jit, g * vel, p)

    def hit(self, stem, name, at, g=1.0, p=0.0):
        self.add(stem, self.kit(name), at, g, p)

    def gtr(self, stem, note, at, beats, g, p=-0.3, bright=0.8, drive=2.4):
        m = note if isinstance(note, int) else nm(note)
        # x3: a muted eighth through the amp carries ~10 LU less than a held
        # theremin note at the same gain (measured per section, 2026-11-18)
        self.add(stem, surf_gtr(hzm(note_name(m)), beats * self.beat + 0.35, self.r, 1.3, bright, drive,
                                mute=beats * self.beat * 0.95), at, g * 3.0, p)

    def bass(self, stem, m, at, beats, g=0.6):
        self.add(stem, bass_pluck(hzm(note_name(m)), beats * self.beat + 0.2, self.r, 1.1, mute=beats * self.beat * 0.9),
                 at, g, 0.0, human=0.003)

    def organ(self, stem, chord, octave, at, beats, g, p=0.3, gate=0.95):
        y = sum(organ_note(hzm(note_name(m)), beats * self.beat + 0.1, beats * self.beat * gate,
                           np.random.default_rng(self.r.integers(1 << 30))) for m in voicing(chord, octave))
        self.add(stem, y / 2.0, at, g, p)

    def theremin_phrase(self, stem, notes, at, g, p=0.15, oct_shift=0):
        """notes: (start_beat, beats, name) - one continuous gliding voice."""
        beat = self.beat
        total = max(s + d for s, d, _ in notes) * beat + 0.6
        pts = []
        env = np.zeros(n_of(total))
        for s, d, nn in notes:
            f = hzm(note_name(nm(nn) + 12 * oct_shift))
            pts += [(s * beat, f * 0.97), (s * beat + 0.07, f), ((s + d) * beat, f)]
            i0, i1 = n_of(s * beat), n_of((s + d) * beat)
            seg = adsr(i1 - i0 + n_of(0.3), 0.06, 0.25, 0.85, 0.15, (i1 - i0) / SR * 0.92)
            k = min(len(seg), len(env) - i0)
            env[i0:i0 + k] = np.maximum(env[i0:i0 + k], seg[:k])
        pts.sort()
        f = glide_curve(pts, total)
        self.add(stem, theremin(f, self.r, env), at, g, p, human=0)

    def horn_line(self, stem, notes, at, g, p=-0.05):
        for s, d, nn in notes:
            self.add(stem, horn(hzm(nn), d * self.beat + 0.2, d * self.beat * 0.9, np.random.default_rng(self.r.integers(1 << 30)), 1.0),
                     at + s * self.beat, g, p)


# ═══════════════════════════════════════════════════════════════════════════
#  MAIN — "Brine Diner Stomp"  (E minor, 133.33 bpm, 36 bars)
# ═══════════════════════════════════════════════════════════════════════════

MAIN_PROG = (['Em', 'Em', 'C', 'G', 'Em', 'Em', 'Am', 'Esus4'] +        # A   0-7
             ['C', 'G', 'Am', 'Em', 'C', 'G', 'Am', 'Esus4'] +          # B   8-15
             ['Em', 'Em', 'C', 'G', 'Em', 'Em', 'Am', 'Esus4'] +        # A2 16-23
             ['Am7', 'Am7', 'Cmaj7', 'Cmaj7', 'Am7', 'Esus4'] +         # C  24-29 breakdown
             ['Em', 'C', 'Am', 'G', 'Am', 'Esus4'])                     # D  30-35 build + turnaround

# guitar riffs (E minor pentatonic + C): per bar, (eighth, note, eighths)
RIFF_A = [
    [(0, 'E4', 1), (1, 'E4', 1), (2, 'G4', 1), (3, 'A4', 1), (4, 'B4', 2), (6, 'A4', 1), (7, 'G4', 1)],
    [(0, 'E4', 1), (2, 'D5', 1), (3, 'B4', 1), (4, 'A4', 1), (5, 'G4', 1), (6, 'E4', 2)],
    [(0, 'C5', 1), (1, 'C5', 1), (2, 'B4', 1), (3, 'G4', 1), (4, 'E4', 2), (6, 'G4', 2)],
    [(0, 'D5', 1), (1, 'B4', 1), (2, 'G4', 1), (3, 'D4', 1), (4, 'G4', 1), (5, 'A4', 1), (6, 'B4', 2)],
    [(0, 'E4', 1), (1, 'E4', 1), (2, 'G4', 1), (3, 'A4', 1), (4, 'B4', 1), (5, 'D5', 1), (6, 'E5', 2)],
    [(0, 'D5', 1), (1, 'B4', 1), (2, 'A4', 1), (3, 'G4', 1), (4, 'A4', 1), (5, 'G4', 1), (6, 'E4', 2)],
    [(0, 'A4', 1), (1, 'C5', 1), (2, 'E5', 1), (3, 'D5', 1), (4, 'C5', 1), (5, 'A4', 1), (6, 'G4', 1), (7, 'A4', 1)],
    [(0, 'B4', 2), (2, 'A4', 1), (3, 'G4', 1), (4, 'E4', 1), (5, 'D4', 1), (6, 'E4', 2)],
]
THEREMIN_B = [(0, 3, 'G5'), (3, 1, 'E5'), (4, 4, 'D5'), (8, 3, 'C5'), (11, 1, 'D5'), (12, 4, 'E5'),
              (16, 3, 'G5'), (19, 1, 'A5'), (20, 4, 'B5'), (24, 2, 'A5'), (26, 2, 'G5'), (28, 4, 'E5')]
THEREMIN_C = [(0, 4, 'A5'), (4, 2, 'G5'), (6, 2, 'E5'), (8, 6, 'B5'), (14, 2, 'G5'), (16, 4, 'E5'),
              (20, 4, 'B4')]


def render_main():
    sc = Score('bgm_main_v3', 400 / 3, len(MAIN_PROG), ['bed', 'percussion', 'lead'])
    beat, bar = sc.beat, sc.bar
    for b, ch in enumerate(MAIN_PROG):
        t0 = b * bar
        sect = 0 if b < 8 else 1 if b < 16 else 2 if b < 24 else 3 if b < 30 else 4
        last_of_sect = b in (7, 15, 23, 29, 35)
        root = nm(f'{CHORD[ch][0]}2')
        if root < nm('E2'):
            root += 12
        # ── drums ──
        if sect == 3:  # breakdown: half-time, rim and shaker, kick on 1
            sc.hit('percussion', 'k', t0, 0.8)
            sc.hit('percussion', 's', t0 + 2 * beat, 0.45, 0.05)
            for e in range(8):
                sc.hit('percussion', 'sh', t0 + e * beat / 2 + 0.01, 0.35 if e % 2 else 0.5, 0.35)
            if b == 29:
                for i, (tn, tb) in enumerate((('th', 2.5), ('th', 2.75), ('tm', 3.0), ('tm', 3.25), ('tl', 3.5), ('tl', 3.75))):
                    sc.hit('percussion', tn, t0 + tb * beat, 0.55, -0.3 + 0.12 * i)
        else:
            sc.hit('percussion', 'k', t0, 1.0)
            sc.hit('percussion', 'k', t0 + 2 * beat, 0.9)
            if b % 2 == 1 or sect == 4:
                sc.hit('percussion', 'k', t0 + 2.5 * beat, 0.6)
            sc.hit('percussion', 's', t0 + beat, 0.8, 0.05)
            sc.hit('percussion', 's', t0 + 3 * beat, 0.85, 0.05)
            sc.hit('percussion', 'g', t0 + 1.75 * beat, 0.5, 0.05)
            if b % 4 == 3:
                sc.hit('percussion', 'g', t0 + 3.5 * beat, 0.6, 0.05)
            cym = 'rd' if sect == 1 else 'h'
            for e in range(8):
                g = (0.45 if e % 2 == 0 else 0.3) * (0.75 if cym == 'rd' else 1.0)
                sc.hit('percussion', cym, t0 + e * beat / 2, g, 0.25)
            if b % 4 == 1 and sect != 1:
                sc.hit('percussion', 'o', t0 + 3.5 * beat, 0.35, 0.25)
            sc.hit('percussion', 't', t0 + 1.5 * beat, 0.25, -0.4)
            sc.hit('percussion', 't', t0 + 3.5 * beat, 0.25, -0.4)
            if last_of_sect:
                fills = [('th', 3.0), ('th', 3.25), ('tm', 3.5), ('tl', 3.75)] if b != 23 else \
                    [('s', 2.0), ('s', 2.5), ('th', 3.0), ('tm', 3.25), ('tl', 3.5), ('tl', 3.75)]
                for i, (tn, tb) in enumerate(fills):
                    sc.hit('percussion', tn, t0 + tb * beat, 0.6, -0.3 + 0.15 * i)
        if b in (0, 8, 16, 30):
            sc.hit('percussion', 'c', t0, 0.42, -0.3)
        # ── bass ──
        if sect == 3:
            sc.bass('bed', root, t0, 3.5, 0.55)
            sc.bass('bed', root + 7, t0 + 3.5 * beat, 0.5, 0.4)
        else:
            pat = [(0, 0, 1), (1, 0, 0.5), (1.5, 7, 0.5), (2, 12, 1), (3, 7, 0.5), (3.5, 10 if ch in ('Em', 'Am') else 0, 0.5)]
            if sect == 1:
                pat = [(0, 0, 1.5), (1.5, 0, 0.5), (2, 7, 1), (3, 12, 0.5), (3.5, 7, 0.5)]
            for off, dm, ln in pat:
                m = root + dm
                if (m % 12) not in (7, 9, 11, 0, 2, 4):
                    m = root
                sc.bass('bed', m, t0 + off * beat, ln, 0.62)
        # ── organ ──
        if sect in (0, 2, 4):
            for q in range(4):
                sc.organ('bed', ch, 4, t0 + (q + 0.5) * beat, 0.3, 0.42 if sect != 4 else 0.48, 0.35, 0.9)
        else:
            sc.organ('bed', ch, 4, t0, 4, 0.34, 0.35, 0.97)
        # ── lead: riffs, theremin, guitar answers ──
        if sect == 0 and b >= 0:
            for e8, nn, ln in RIFF_A[b % 8]:
                sc.gtr('lead', nn, t0 + e8 * beat / 2, ln / 2, 0.85)
        if sect == 2:  # the riff an octave up, with a low double
            for e8, nn, ln in RIFF_A[b % 8]:
                hi = nm(nn) + 12
                if hi <= nm('E6'):
                    sc.gtr('lead', hi, t0 + e8 * beat / 2, ln / 2, 0.7, p=-0.35)
                sc.gtr('lead', nn, t0 + e8 * beat / 2, ln / 2, 0.36, p=0.35, bright=0.6)
        if sect == 1 and b % 2 == 1:  # guitar answers the theremin
            lick = [(2, 'B4', 0.5), (2.5, 'D5', 0.5), (3, 'E5', 1)] if b % 4 == 1 else [(2, 'G4', 0.5), (2.5, 'A4', 0.5), (3, 'B4', 1)]
            for s, nn, ln in lick:
                sc.gtr('lead', nn, t0 + s * beat, ln, 0.6, p=-0.4)
        if sect == 4:
            for q in range(8):
                nn = note_name(voicing(ch, 4)[q % len(CHORD[ch])])
                sc.gtr('lead', nn, t0 + q * beat / 2, 0.5, 0.5, p=-0.35)
    sc.theremin_phrase('lead', THEREMIN_B, 8 * bar, 0.5)
    sc.theremin_phrase('lead', THEREMIN_C, 24 * bar, 0.42)
    # a quiet low ghost of the B line under A2, so the second A is not a copy
    sc.theremin_phrase('lead', THEREMIN_B[:6], 18 * bar, 0.16, oct_shift=-1)

    bed = sc.t['bed'].out()
    bed = verb(bed, 'plate', 0.14, circular=True)
    perc = verb(sc.t['percussion'].out(), 'room', 0.16, circular=True)
    lead = verb(verb(sc.t['lead'].out(), 'spring', 0.32, circular=True), 'room', 0.14, circular=True)
    # stem balance (measured, I): bass+organ had sat 4 LU under the drums
    return sc.L, {'bed': bed * db(3.0), 'percussion': perc * db(-1.0), 'lead': lead}


# ═══════════════════════════════════════════════════════════════════════════
#  FREE SPINS — "Panic in the Brine"  (A minor, 160 bpm, 44 bars)
# ═══════════════════════════════════════════════════════════════════════════

FS_PROG = (['Am', 'Am', 'F', 'G', 'Am', 'Am', 'Dm', 'Esus4'] +       # A   0-7
           ['Am', 'F', 'G', 'Em', 'Am', 'F', 'G', 'Esus4'] +          # B   8-15 hook
           ['F', 'G', 'Am', 'Am', 'F', 'G', 'Em', 'Esus4'] +          # C  16-23 call/response
           ['Am', 'F', 'G', 'Em', 'Dm', 'F', 'G', 'Esus4'] +          # D  24-31 climax
           ['Am7', 'Am7', 'Fmaj7', 'Fmaj7', 'Am7', 'Am7', 'Dm', 'Esus4'] +  # E 32-39 breakdown/build
           ['Am', 'F', 'G', 'Esus4'])                                 # T  40-43 turnaround

FS_HOOK = [(0, 1.5, 'E5'), (1.5, 0.5, 'D5'), (2, 1, 'C5'), (3, 1, 'A4'), (4, 2, 'E5'), (6, 1, 'G5'), (7, 1, 'E5'),
           (8, 1.5, 'C5'), (9.5, 0.5, 'D5'), (10, 1, 'E5'), (11, 1, 'G5'), (12, 4, 'A5'),
           (16, 1.5, 'E5'), (17.5, 0.5, 'D5'), (18, 1, 'C5'), (19, 1, 'A4'), (20, 2, 'G4'), (22, 1, 'A4'), (23, 1, 'C5'),
           (24, 1, 'B4'), (25, 1, 'A4'), (26, 1, 'G4'), (27, 1, 'E4'), (28, 4, 'A4')]
FS_ANSWER = [(0, 2, 'A5'), (2, 1, 'G5'), (3, 1, 'E5'), (4, 2, 'D5'), (6, 2, 'C5'),
             (8, 2, 'D5'), (10, 1, 'E5'), (11, 1, 'G5'), (12, 4, 'E5'),
             (16, 2, 'A5'), (18, 1, 'B5'), (19, 1, 'C6'), (20, 2, 'B5'), (22, 2, 'G5'),
             (24, 2, 'A5'), (26, 1, 'E5'), (27, 1, 'D5'), (28, 4, 'E5')]


def render_fs():
    sc = Score('bgm_fs_v3', 160, len(FS_PROG), ['bed', 'l2', 'l3'])
    beat, bar = sc.beat, sc.bar
    for b, ch in enumerate(FS_PROG):
        t0 = b * bar
        sect = b // 8 if b < 40 else 5
        last_of_sect = b in (7, 15, 23, 31, 39, 43)
        root = nm(f'{CHORD[ch][0]}2')
        if root < nm('E2'):
            root += 12
        breakdown = sect == 4 and b < 36
        # ── drums (bed) ──
        if breakdown:
            sc.hit('bed', 'k', t0, 0.85)
            sc.hit('bed', 'k', t0 + 2.5 * beat, 0.6)
            for s16 in range(16):
                sc.hit('bed', 'sh', t0 + s16 * beat / 4, (0.4, 0.2, 0.3, 0.2)[s16 % 4], 0.3)
            sc.hit('bed', 'cl', t0 + 3 * beat, 0.4, -0.1)
        else:
            four = sect >= 3 or b >= 36
            for q in range(4):
                if q in (0, 2) or four:
                    sc.hit('bed', 'k', t0 + q * beat, 1.0 if q in (0, 2) else 0.8)
            sc.hit('bed', 'k', t0 + 2.75 * beat, 0.55)
            sc.hit('bed', 's', t0 + beat, 0.88, 0.05)
            sc.hit('bed', 's', t0 + 3 * beat, 0.92, 0.05)
            sc.hit('bed', 'g', t0 + 1.5 * beat, 0.45, 0.05)
            sc.hit('bed', 'g', t0 + 3.75 * beat, 0.4, 0.05)
            for s16 in range(16):
                g = (0.42, 0.2, 0.3, 0.2)[s16 % 4]
                sc.hit('bed', 'h' if sect != 3 else 'rd', t0 + s16 * beat / 4, g * (0.8 if sect == 3 else 1), 0.25)
            if b % 4 == 3:
                sc.hit('bed', 'o', t0 + 3.5 * beat, 0.4, 0.25)
        if b >= 36 and b < 40:  # build: snare 8ths then 16ths into the turnaround
            n = 8 if b < 38 else 16
            for i in range(n):
                sc.hit('bed', 's', t0 + i * 4 * beat / n, 0.25 + 0.4 * (b - 36 + i / n) / 4, 0.05)
        if last_of_sect:
            for k, tb in enumerate([2, 2.25, 2.5, 2.75, 3, 3.25, 3.5, 3.75]):
                sc.hit('bed', ('th', 'th', 'tm', 'tm', 'tl', 'tl', 'tl', 'tl')[k], t0 + tb * beat, 0.55, -0.3 + 0.08 * k)
        # ── gallop bass ──
        if breakdown:
            sc.bass('bed', root, t0, 2, 0.55)
            sc.bass('bed', root + 7, t0 + 2 * beat, 2, 0.45)
        else:
            for q in range(4):
                for off, dm, ln in ((0, 0, 0.45), (0.5, 0, 0.22), (0.75, 7 if q == 3 else 0, 0.22)):
                    sc.bass('bed', root + dm, t0 + (q + off) * beat, ln, 0.6)
        # ── l2: organ stabs + tremolo guitar ──
        if breakdown:
            sc.organ('l2', ch, 4, t0, 4, 0.36, 0.4, 0.97)
        else:
            for q in range(4):
                sc.organ('l2', ch, 4, t0 + (q + 0.5) * beat, 0.25, 0.42, 0.4, 0.85)
            tones = voicing(ch, 3)
            step = beat / 4
            for i in range(16):
                for m in (tones[0], tones[0] + 7):
                    sc.gtr('l2', m, t0 + i * step, 0.3, 0.16 * (1.0 if i % 4 == 0 else 0.75), p=-0.35, bright=0.75)
        # ── l3: crashes and brass hits at section heads ──
        if b % 8 == 0:
            sc.hit('l3', 'c', t0, 0.5, 0.3)
            if not breakdown:
                notes = [note_name(m) for m in voicing(ch, 3)] + [note_name(voicing(ch, 3)[0] + 12)]
                for nn in notes:
                    sc.add('l3', horn(hzm(nn), beat * 0.9, beat * 0.8, np.random.default_rng(sc.r.integers(1 << 30)), 1.1),
                           t0, 0.22, 0.0)
    # lead lines: theremin hook in B, guitar answering it in C, both in D, the
    # breakdown gets the answer low and slow, the turnaround a horn call
    # A: a low surf-guitar lead outlining the hook, so l3 is never empty
    for s_, d_, nn in FS_HOOK:
        sc.gtr('l3', nm(nn) - 12, s_ * beat, d_ * 0.95, 0.5, p=-0.3)
    sc.theremin_phrase('l3', FS_HOOK, 8 * bar, 0.52)
    for s, d, nn in FS_ANSWER:
        sc.gtr('l3', nn, 16 * bar + s * beat, d * 0.95, 0.38, p=-0.3)
    sc.theremin_phrase('l3', FS_ANSWER, 24 * bar, 0.48)
    sc.horn_line('l3', [(s, d, note_name(nm(nn) - 12)) for s, d, nn in FS_ANSWER], 24 * bar, 0.2)
    sc.theremin_phrase('l3', [(s * 2, d * 2, nn) for s, d, nn in FS_HOOK[:8]], 32 * bar, 0.3, oct_shift=-1)
    for i, nn in enumerate(['E5', 'D5', 'C5', 'A4', 'G4', 'A4', 'C5', 'D5', 'E5', 'G5', 'A5', 'B5', 'C6', 'B5', 'A5', 'E5']):
        sc.gtr('l3', nn, 38 * bar + i * beat / 2, 0.5, 0.45, p=-0.3)
    sc.horn_line('l3', [(0, 2, 'A4'), (2, 2, 'G4'), (4, 2, 'E4'), (6, 2, 'C5'), (8, 4, 'B4'), (12, 2, 'A4'), (14, 2, 'E4')], 40 * bar, 0.3)

    bed = verb(sc.t['bed'].out(), 'room', 0.14, circular=True)
    l2 = verb(verb(sc.t['l2'].out(), 'spring', 0.3, circular=True), 'plate', 0.1, circular=True)
    l3 = verb(sc.t['l3'].out(), 'plate', 0.2, circular=True)
    # stem balance (measured, I): the Cook-meter layers have to be heard
    # arriving, so they sit level with the bed rather than 8 LU under it
    return sc.L, {'bed': bed * db(-1.5), 'l2': l2 * db(4.5), 'l3': l3 * db(4.5)}


# ═══════════════════════════════════════════════════════════════════════════

def _carve(x):
    """Leave room for the SFX: a broad dip where the bells and the interface
    speak, and nothing below 35 Hz."""
    return peq(hp(x, 35), 2800, -2.5, 0.8)


def _encode(name, x, L, rows):
    from generate_pickle_audio_v3 import write_m4a
    p = n_of(PAD)
    padded = np.concatenate([x[:, -p:], x, x[:, :p]], axis=1)
    m4a = OUT / f'{name}.m4a'
    write_m4a(m4a, padded, 160000)
    Ls = loudness(x)
    rows[m4a.name] = {'seconds': round(x.shape[1] / SR, 3), 'loop_seconds': round(L, 4), 'pad_seconds': PAD,
                      'I': round(Ls['I'], 1), 'M': round(Ls['M'], 1), 'S': round(Ls['S'], 1), 'TP': round(true_peak(x), 2)}
    print(f'  {name:22s} loop {L:6.2f}s  I {Ls["I"]:6.1f}  TP {true_peak(x):6.2f}  -> {m4a.stat().st_size // 1024} KB')


def _master(name, L, stems, rows, target=-20.0):
    stems = {k: _carve(v) for k, v in stems.items()}
    mixd = sum(stems.values())
    g = db(target - loudness(mixd)['I'])
    tp = true_peak(mixd * g)
    if tp > -1.2:
        g *= db(-1.2 - tp)
    full = mixd * g
    print(f'  {name} full mix: I {loudness(full)["I"]:.1f} LUFS, TP {true_peak(full):.2f}')
    rows[f'{name}__mix'] = {'I': round(loudness(full)['I'], 1), 'TP': round(true_peak(full), 2), 'loop_seconds': round(L, 4)}
    for k, v in stems.items():
        _encode(f'{name}_{k}', v * g, L, rows)


def music_all(only, rows):
    want = (lambda n: True) if not only else (lambda n: n in only)
    print('MUSIC')
    if want('bgm_main'):
        L, stems = render_main()
        _master('bgm_main', L, stems, rows)
    if want('bgm_fs'):
        L, stems = render_fs()
        _master('bgm_fs', L, stems, rows)


if __name__ == '__main__':
    import json
    rep = APP / 'design/audio_v3_report.json'
    data = json.loads(rep.read_text()) if rep.exists() else {'files': {}}
    music_all(None, data['files'])
    rep.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n')
