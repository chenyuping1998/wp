"""Pickle Panic - sound set v3 (2026-11-18). Replaces generate_pickle_audio_v2.py,
generate_v2_audio_extras.py and ingest_human_voices.py for the shipped files.

Why: Stake rejected the game on 2026-11-18 at 4.3/9; two of three reviewers
tagged "Bad sound design". Measured on the v2 set (design/audio_measure_
2026-11-18.md, old columns): the five big-win fanfares sat within 3 LU of each
other and the shared blast was louder than all of them, so the ladder did not
climb; reel stops were dull thuds (centroid 400-560 Hz) whose "rise" was a
playbackRate an <audio> element time-stretches without changing pitch; medium
wins, the ways reveal and the buy menu had no sound; most cues were bare
partials in a mono room.

PALETTE - an underground sci-fi comic diner run by pickle cooks
  the band      surf guitar (Karplus-Strong string, single-coil pickup, valve
                combo, spring tank), combo organ (Vox/Farfisa reed), bass, a
                horn section for the stabs, drums; a theremin and a B-movie
                saucer warble for the "space window"
  the hardware  the counter's service bell (the Order Bell scatter), glass
                pickle jars full of brine, steel trays, the cash register and
                its drawer, the griddle, a cleaver on a butcher block, steam
                valves, fermentation tanks bubbling, blast doors and hatch
                wheels
  the room      a tight booth for the interface, the diner room for the board,
                the fermentation hall for the big moments; width comes from the
                rooms and from re-rendered doubles panned apart, never from a
                Haas delay

HARMONY - every tonal cue uses only G A B C D E (pickle_dsp_v3.hz asserts it):
the notes the main score (E minor, 133.33 bpm) and the free-spin score
(A minor, 160 bpm) share, so nothing clashes with either. Wins resolve on
C major. Tempo: the fanfares are at 133.33 bpm, where a bar is exactly 1.8 s
- the BIG count-up - so super/mega are 2 bars, epic 4, max 5.

LEVELS - file levels ARE the mix (Sound.svelte plays nearly everything at
volume 1). Targets are BS.1770 momentary max (channel powers summed, short
clips zero-padded to 400 ms). The board cues with real low end (reel stops,
Cook and jar landings) are levelled on the mean of full-band and phone-band
(350 Hz high-pass) momentary max instead, so they hold their place on a phone
speaker without the sub being pushed up on headphones. True peak <= -1.2 dBTP (fanfares
-2.2, so the slam + fanfare stack stays under -1). Interface -30..-17,
board -20..-13, the win ladder climbs about 0.8 LU a tier from -15 to -11.6,
music beds -20 LUFS integrated (generate_pickle_music_v3.py).

REPRODUCIBLE - one RNG per file, seeded from pickle_dsp_v3.SEED and the file
name; the same command writes byte-identical audio.

    /Applications/anaconda3/bin/python3 design/generate_pickle_audio_v3.py [--only a,b] [--no-music]

Writes static/assets/audio/pickle/<name>.wav|.m4a and design/audio_v3_report.json.
The v2 files it replaces are kept once in design/_audio_backup_1118/pickle/
(a backup, not an input: the voice takes it re-masters live in
design/source/production_v2/voice_sources/v2_takes/).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pickle_dsp_v3 import *  # noqa: E402,F401,F403
from pickle_dsp_v3 import SR  # noqa: E402

APP = Path(__file__).resolve().parents[1]
OUT = APP / 'static/assets/audio/pickle'
VOICE_TAKES = APP / 'design/source/production_v2/voice_sources/v2_takes'
REPORT = APP / 'design/audio_v3_report.json'

BPM = 400 / 3  # 133.33: one bar = 1.8 s
BEAT = 60 / BPM

# ── output ─────────────────────────────────────────────────────────────────


def write_wav(path: Path, x: np.ndarray):
    x = st(x)
    pcm = np.round(np.clip(x.T, -1, 1) * 32767).astype('<i2')
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def mp4_zero_times(path: Path):
    """afconvert stamps the encode time into mvhd/tkhd/mdhd, so two identical
    encodes differ by six bytes. Zero those fields: same audio, same bytes."""
    b = bytearray(path.read_bytes())
    for tag in (b'mvhd', b'tkhd', b'mdhd'):
        i = b.find(tag)
        while i != -1:
            v = b[i + 4]
            if v == 0:
                b[i + 8:i + 16] = bytes(8)
            elif v == 1:
                b[i + 8:i + 24] = bytes(16)
            i = b.find(tag, i + 4)
    path.write_bytes(bytes(b))


def write_m4a(path: Path, x: np.ndarray, bitrate: int = 192000):
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d) / 'x.wav'
        write_wav(tmp, x)
        subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', str(bitrate), '-q', '127', str(tmp), str(path)],
                       check=True)
    mp4_zero_times(path)


ROWS: dict = {}
CUES: dict = {}


def cue(name: str, target: float, fmt: str = 'wav', ceiling: float = -1.2, tail: float = 0.04, loop: bool = False,
        blend: bool = False):
    def deco(fn):
        CUES[name] = (fn, target, fmt, ceiling, tail, loop, blend)
        return fn
    return deco


def render(name: str):
    fn, target, fmt, ceiling, tail, loop, blend = CUES[name]
    r = rng_for(name)
    x = st(fn(r))
    if loop:
        # loops: level by short-term loudness over the whole loop, no trimming,
        # no fades (it is circular), peak-limited with a circular look-ahead
        cur = loudness(x)['M']
        x = x * db(target - cur)
        if true_peak(x) > ceiling:
            x = limit(np.concatenate([x[:, -2400:], x, x[:, :2400]], axis=1), ceiling - 0.1)[:, 2400:-2400]
    else:
        x = finish(x, target, ceiling, tail=tail, blend=blend)
    path = OUT / f'{name}.{fmt}'
    (write_m4a if fmt == 'm4a' else write_wav)(path, x)
    L = loudness(x)
    ROWS[path.name] = {'seconds': round(x.shape[1] / SR, 3), 'I': round(L['I'], 1), 'M': round(L['M'], 1),
                       'S': round(L['S'], 1), 'TP': round(true_peak(x), 2), 'target_M': target}
    print(f'  {name:18s} {x.shape[1] / SR:6.2f}s  M {L["M"]:6.1f}  TP {true_peak(x):6.2f}')
    return x


def B(seconds: float = 3.0) -> Bus:
    return Bus(seconds)


# ═══════════════════════════════════════════════════════════════════════════
#  INTERFACE
# ═══════════════════════════════════════════════════════════════════════════

def _hover(r, k):
    b = B(0.3)
    b.add(click(r, [4300, 3900, 4700][k], 5, 0.01) * 0.45, 0, p=-0.1)
    b.add(glass(hz(['E6', 'G6', 'A6'][k]), 0.16, r, decay=0.05, hit=0.25) * 0.22, 0.003, p=0.2)
    return verb(b.out(), 'booth', 0.12)


for _k, _n in enumerate(('hover', 'hover_b', 'hover_c')):
    cue(_n, -30.0)(lambda r, k=_k: _hover(r, k))


def _btn(r, k):
    """Chrome jukebox push-button: contact + latch, a knock in the cabinet, the
    return spring, and the release a beat later."""
    b = B(0.5)
    b.add(click(r, [3400, 3100, 3700][k], 7, 0.012) * 0.9, 0)
    b.add(click(r, [2200, 2000, 2450][k], 5, 0.012) * 0.6, 0.007)
    b.add(wood_knock(r, [330, 300, 360][k], 0.09) * 0.3, 0.002)
    b.add(modal([2210, 3730, 5190], [0.25, 0.15, 0.08], [0.05, 0.03, 0.02], 0.12, r) * 0.4, 0.004, p=0.2)
    b.add(click(r, 2700, 6, 0.01) * 0.35, 0.07 + 0.01 * k, p=-0.15)
    return verb(b.out(), 'booth', 0.15)


for _k, _n in enumerate(('btn', 'btn_b', 'btn_c')):
    cue(_n, -23.0)(lambda r, k=_k: _btn(r, k))


def _spin(r, k):
    """The order wheel spun: the ratchet runs up into a pneumatic whoosh, a
    thunk as the ticket clamps, and the saucer's little whirr."""
    b = B(1.0)
    b.add(thump(r, 72 + 6 * k, 0.18, 0.05) * 0.7, 0)
    b.add(click(r, 2600, 6, 0.012) * 0.8, 0)
    n = 9
    for i in range(n):
        tpos = 0.2 * (1 - (1 - i / n) ** 1.7)
        b.add(click(r, r.uniform(2300, 3300), 9, 0.012) * (0.55 + 0.25 * r.random()), 0.01 + tpos, p=-0.3 + 0.6 * i / n)
    b.add(whoosh(r, 0.42, 500, 4200 + 300 * k, 1.4, peak=0.7) * 0.9, 0.05, p=0.1)
    b.add(ufo(r, 0.32, hz(['E4', 'G4', 'A4'][k]), 0.05, 13, 2.0) * np.hanning(n_of(0.32)) * 0.12, 0.08, p=0.25)
    b.add(steam(r, 0.25, 0.01, 0.06, 5000) * 0.2, 0.3, p=0.3)
    return verb(b.out(), 'room', 0.14)


for _k, _n in enumerate(('spin', 'spin_b', 'spin_c')):
    cue(_n, -19.0)(lambda r, k=_k: _spin(r, k))


@cue('safe_open', -17.0)
def safe_open(r):
    """Buy Bonus pressed - the pantry hatch: two latches, the seal hisses, a
    servo chirps up and the counter bell answers."""
    b = B(2.0)
    for i, at in enumerate((0.0, 0.085)):
        b.add(thump(r, 95 + 10 * i, 0.12, 0.035) * 0.8, at)
        b.add(click(r, 1500 + 300 * i, 4, 0.02) * 0.8, at, p=-0.2 + 0.4 * i)
        b.add(tray(620 + 80 * i, 0.25, r, 0.12) * 0.12, at + 0.002, p=-0.2 + 0.4 * i)
    b.add(steam(r, 0.55, 0.02, 0.18, 3800) * 0.35, 0.11, p=0.25)
    f = glide_curve([(0, 300), (0.35, 1400)], 0.36)
    b.add(theremin(f, r) * np.hanning(len(f)) * 0.25, 0.14, p=-0.2)
    b.add(service_bell(hz('A6'), 1.4, r) * 0.32, 0.36, p=0.1)
    return verb(b.out(), 'room', 0.2)


@cue('buy_pick', -21.0)
def buy_pick(r):
    """A ticket pulled off the order rail: paper slide, the clip snaps."""
    b = B(0.8)
    b.add(whoosh(r, 0.13, 2500, 6000, 1.5, peak=0.4) * 0.6, 0, p=-0.2)
    b.add(click(r, 2900, 5, 0.012) * 0.9, 0.11)
    b.add(wood_knock(r, 520, 0.08) * 0.4, 0.112)
    b.add(glass(hz('E7'), 0.3, r, decay=0.12, hit=0.2) * 0.18, 0.12, p=0.25)
    return verb(b.out(), 'booth', 0.15)


@cue('buy_confirm', -15.5)
def buy_confirm(r):
    """Confirming a purchase - ORDER UP: two slaps on the counter bell, the
    register drawer, and the kitchen's pressure building into the feature."""
    b = B(2.4)
    b.add(service_bell(hz('A5'), 1.6, r) * 0.6, 0.0, p=-0.15)
    b.add(service_bell(hz('E6'), 1.6, r) * 0.55, 0.11, p=0.15)
    b.add(thump(r, 85, 0.2, 0.06) * 0.8, 0.2)
    b.add(tray(380, 0.5, r, 0.25) * 0.15, 0.2, p=0.2)
    b.add(whoosh(r, 0.75, 250, 3200, 1.0, peak=0.92) * 0.6, 0.35)
    b.add(kick(r, 120, 45, 0.6, 0.6) * 0.7, 1.08)
    b.add(crash(r, 1.4) * 0.2, 1.08, p=0.2)
    return verb(b.out(), 'room', 0.22)


# ═══════════════════════════════════════════════════════════════════════════
#  REELS
# ═══════════════════════════════════════════════════════════════════════════

REEL_BODY = ['E3', 'G3', 'A3', 'B3', 'D4']
REEL_RING = ['E4', 'G4', 'A4', 'B4', 'D5']


def _reel_stop(r, k):
    """A steel tray set down on the counter, reel by reel: wood-and-steel
    clack on top, a tuned thud under it, the tray's short ring, the counter's
    room. Pitch climbs E-G-A-B-D, weight grows to reel 5, and each reel sits a
    little further right, where it is on screen."""
    b = B(0.8)
    p = -0.28 + 0.14 * k
    w = 0.75 + 0.07 * k
    b.add(strike(r, 0.004, 1800, 9000) * 0.9, 0, p=p)
    b.add(click(r, 2600 + 120 * k, 4, 0.015) * 0.9, 0.001, p=p)
    b.add(wood_knock(r, 640 + 40 * k, 0.1) * 1.0, 0.0, p=p)
    f = hz(REEL_BODY[k])
    b.add(tom(r, f, 0.45) * 0.45 * w, 0.0, p=p * 0.5)
    b.add(thump(r, f / 2, 0.3, 0.05 + 0.01 * k, 1.0) * (0.15 + 0.08 * k) * w, 0.0)
    fr = hz(REEL_RING[k])
    ring = modal(fr * np.array([1, 2.0, 2.76, 4.07, 5.4]), [1, 0.35, 0.3, 0.15, 0.08],
                 [0.18, 0.12, 0.09, 0.06, 0.04], 0.5, r, beat=2.5)
    b.add(hp(ring, 300) * 0.8, 0.003, p=p)
    return verb(b.out(), 'booth', 0.18)


for _k, _n in enumerate(('reel_stop', 'reel_stop_b', 'reel_stop_c', 'reel_stop_d', 'reel_stop_e')):
    cue(_n, [-18.2, -17.9, -17.6, -17.3, -16.8][_k])(lambda r, k=_k: _reel_stop(r, k))


@cue('reel_tension', -20.0, loop=True)
def reel_tension(r):
    """Anticipation loop, 2 bars (3.6 s) circular: a tremolo-picked surf
    guitar on low E through the spring tank, a heartbeat kick, the tanks
    boiling, the saucer hovering on E. Every modulation completes whole cycles
    in the loop, so the seam is invisible."""
    L = 2 * 4 * BEAT
    b = Bus(L, circular=True)
    n = n_of(L)
    t = t_of(n)
    step = BEAT / 4
    for i in range(int(round(L / step))):
        for name, g in (('E2', 0.5), ('B2', 0.35), ('E3', 0.25)):
            note = surf_gtr(hzm(name), step * 1.4, np.random.default_rng([7, i, nm(name)]), 0.8, 0.7, 2.6, mute=step * 1.05)
            b.add(note * g * (1.0 if i % 4 == 0 else 0.75), i * step, p=-0.25)
    for beat in range(8):
        b.add(kick(r, 90, 42, 0.4, 0.4, 0.15) * 0.55, beat * BEAT)
        b.add(kick(r, 80, 40, 0.35, 0.3, 0.12) * 0.3, beat * BEAT + 0.16)
    hover_ = ufo(r, L, hz('E4'), 0.03, 4 / L * 6, 1.0) * (0.6 + 0.4 * np.sin(2 * np.pi * 2 / L * t))
    b.add(hover_ * 0.08, 0, p=0.3)
    boil = bubbles(r, L + 0.2, 22, 300, 900)[:n] * (0.6 + 0.4 * np.sin(2 * np.pi * 1 / L * t + 1))
    b.add(boil * 0.12, 0, p=0.35)
    return verb(b.out(), 'spring', 0.3, circular=True)


# ═══════════════════════════════════════════════════════════════════════════
#  SYMBOL LANDINGS
# ═══════════════════════════════════════════════════════════════════════════

@cue('bandit_land', -16.5, blend=True)
def bandit_land(r):
    """A Cook (wild) lands: cleaver into the block, a cartoon spring BOING that
    settles on E, the griddle spits."""
    b = B(1.6)
    b.add(strike(r, 0.006, 600, 7000) * 1.2, 0)
    b.add(wood_knock(r, 280, 0.12) * 0.9, 0)
    b.add(thump(r, 62, 0.35, 0.09, 1.2) * 0.6, 0)
    b.add(modal([1870, 3290, 4610], [0.6, 0.35, 0.2], [0.35, 0.22, 0.15], 0.6, r, beat=3) * 0.3, 0.004, p=0.2)
    n = n_of(0.75)
    tb = t_of(n)
    f = hz('E4') * (1 + 0.55 * np.exp(-tb / 0.06)) * (1 + 0.06 * np.sin(2 * np.pi * 15 * tb) * np.exp(-tb / 0.22))
    ph = phase_of(f)
    boing = (np.sin(2 * np.pi * ph) + 0.35 * np.sin(4 * np.pi * ph) + 0.12 * np.sin(6 * np.pi * ph)) * np.exp(-tb / 0.24)
    b.add(boing * 0.5, 0.015, p=-0.15)
    b.add(sizzle(r, 0.9, 1400, 0.3) * 0.3, 0.03, p=0.3)
    return verb(b.out(), 'room', 0.2)


def _jar_land(r, k):
    """A full pickle jar set down: hollow tok, the glass rings, brine sloshes."""
    b = B(1.4)
    b.add(jar_body(170 + 15 * k, 0.4, r) * 0.9, 0)
    b.add(glass(hz(['B5', 'A5', 'E6'][k]), 0.9, r, decay=0.4) * 0.45, 0.002, p=[-0.2, 0.0, 0.2][k])
    b.add(thump(r, 90, 0.15, 0.04) * 0.5, 0)
    b.add(slosh(r, 0.55, 6 + k) * 0.25, 0.03, p=0.25)
    return verb(b.out(), 'room', 0.16)


for _k, _n in enumerate(('sack_land', 'sack_land_b', 'sack_land_c')):
    cue(_n, -20.0, blend=True)(lambda r, k=_k: _jar_land(r, k))


SCATTER_NOTES = [['E5'], ['G5', 'D6'], ['A5', 'E6'], ['B5', 'E6', 'B6'], ['E6', 'B6', 'E7']]


def _scatter(r, k):
    """The Order Bell lands. Each one rings higher (E G A B E) and fuller: a
    second bell from the second, a low hit and the saucer's beam from the
    third, the octave, a cymbal swell from the fourth, a glass shower and a
    gong on the fifth."""
    b = B(4.0)
    notes = SCATTER_NOTES[k]
    f = hz(notes[0])
    b.add(service_bell(f, 2.6, r, hit=1.2) * 0.9, 0.0, p=-0.1)
    b.add(strike(r, 0.005, 2000, 12000) * 0.5, 0)
    b.add(thump(r, 110, 0.12, 0.04) * 0.4, 0)
    for i, nn in enumerate(notes[1:]):
        b.add(service_bell(hz(nn), 2.2, r) * (0.45 if i == 0 else 0.3), 0.07 + 0.07 * i, p=0.3 if i == 0 else -0.35)
    if k >= 2:
        b.add(kick(r, 110, 42, 0.6, 0.6) * (0.45 + 0.1 * k), 0)
        beam = ufo(r, 0.9 + 0.2 * k, f / 2, 0.035, 9, 1.5)
        b.add(beam * np.hanning(len(beam)) ** 0.7 * 0.12, 0.05, p=-0.3)
    if k >= 3:
        sw = whoosh(r, 0.9, 2000, 9000, 0.9, peak=0.15)
        b.add(sw * 0.18, 0.0, p=0.35)
        b.add(crash(r, 1.8) * 0.15, 0, p=0.2)
    if k == 4:
        for i, nn in enumerate(('E6', 'G6', 'B6', 'E7')):
            b.add(glass(hz(nn), 1.0, r, decay=0.5) * 0.15, 0.18 + 0.05 * i, p=-0.4 + 0.27 * i)
        b.add(gong(r, hz('E2'), 2.6) * 0.25, 0)
    return verb(b.out(), 'hall' if k >= 3 else 'room', 0.18 + 0.03 * k)


for _k in range(5):
    cue(f'scatter_{_k + 1}', [-17.5, -16.5, -15.2, -14.2, -13.2][_k])(lambda r, k=_k: _scatter(r, k))


# ═══════════════════════════════════════════════════════════════════════════
#  THE BAND (fanfares, jingles)
# ═══════════════════════════════════════════════════════════════════════════

CH = {  # chords used by the fanfares - every tone in G A B C D E
    'C': ['C', 'E', 'G'], 'Am': ['A', 'C', 'E'], 'G': ['G', 'B', 'D'], 'Em': ['E', 'G', 'B'],
    'C6': ['C', 'E', 'G', 'A'], 'Am7': ['A', 'C', 'E', 'G'], 'Gsus4': ['G', 'C', 'D'], 'Cmaj7': ['C', 'E', 'G', 'B'],
    'Esus4': ['E', 'A', 'B'], 'G6': ['G', 'B', 'D', 'E'],
}


def voicing(chord: str, octave: int) -> list[str]:
    tones = CH[chord]
    out = []
    base = nm(f'{tones[0]}{octave}')
    for tn in tones:
        m = nm(f'{tn}{octave}')
        while m < base:
            m += 12
        out.append(note_name(m))
    return out


def horn_chord(chord, dur, gate, r, octave=4, bright=1.0, root_below=True):
    notes = voicing(chord, octave)
    if root_below:
        notes = [note_name(nm(notes[0]) - 12)] + notes
    y = sum(horn(hz(n_), dur, gate, np.random.default_rng(r.integers(1 << 30)), bright) for n_ in notes)
    return y / np.sqrt(len(notes))


def organ_chord(chord, dur, gate, r, octave=4):
    notes = voicing(chord, octave)
    return sum(organ_note(hz(n_), dur, gate, np.random.default_rng(r.integers(1 << 30))) for n_ in notes) / np.sqrt(len(notes))


def drum_bar(b: Bus, r, t0: float, density: int = 1, fill: bool = False, crash_on: bool = False, g: float = 1.0):
    for q in range(4):
        b.add(kick(r) * (0.9 if q % 2 == 0 else 0.6) * g, t0 + q * BEAT)
        if q % 2 == 1:
            b.add(snare(r) * 0.75 * g, t0 + q * BEAT, p=0.05)
    hats = 8 * density
    for i in range(hats):
        b.add(hat(r, open_=(i == hats - 1 and not fill)) * (0.3 if i % 2 else 0.42) * g, t0 + i * 4 * BEAT / hats, p=0.25)
    if fill:
        for i in range(4):
            b.add(tom(r, [196, 165, 131, 98][i] * 1.0) * 0.6 * g, t0 + 3 * BEAT + i * BEAT / 4, p=-0.3 + 0.2 * i)
    if crash_on:
        b.add(crash(r) * 0.45 * g, t0, p=0.3)


def bass_bar(b: Bus, r, t0: float, chord: str, g: float = 1.0):
    root = CH[chord][0]
    m = nm(f'{root}2')
    if m < nm('E2'):
        m += 12
    for i, (off, dm) in enumerate(((0, 0), (1, 0), (1.5, 7), (2, 12), (3, 7), (3.5, 0))):
        nn = note_name(m + dm)
        if nm(nn) % 12 not in SHARED_PCS:
            nn = note_name(m)
        b.add(bass_pluck(hz(nn), 0.5, r, 1.0, mute=BEAT * 0.45) * 0.55 * g, t0 + off * BEAT)


def gtr_line(b: Bus, r, t0: float, notes, g: float = 0.4, p: float = -0.3):
    for start, beats, nn in notes:
        b.add(surf_gtr(hz(nn), beats * BEAT + 0.4, r, 1.2, 0.8, 2.4, mute=beats * BEAT * 0.95) * g, t0 + start * BEAT, p=p)


def trem(b: Bus, r, t0: float, notes, dur: float, g: float = 0.25, p: float = -0.35, rate: float = 16.0):
    step = 1 / rate
    i = 0
    while i * step < dur:
        for nn in notes:
            b.add(surf_gtr(hz(nn), step * 1.6, r, 0.8, 0.7, 2.6, mute=step * 1.1) * g / len(notes) ** 0.5 * (1 - 0.5 * i * step / dur), t0 + i * step, p=p)
        i += 1


def horn_line(b: Bus, r, t0: float, notes, g: float = 0.5, p: float = 0.0, octave_double: bool = False):
    for start, beats, nn in notes:
        y = horn(hz(nn), beats * BEAT + 0.25, beats * BEAT * 0.92, np.random.default_rng(r.integers(1 << 30)), 1.1)
        if octave_double:
            y = y + 0.6 * horn(hz(note_name(nm(nn) - 12)), beats * BEAT + 0.25, beats * BEAT * 0.92, np.random.default_rng(r.integers(1 << 30)), 0.9)
        b.add(y * g, t0 + start * BEAT, p=p)


def bells(b: Bus, r, t0: float, notes, gap: float = 0.06, g: float = 0.25):
    for i, nn in enumerate(notes):
        b.add(service_bell(hz(nn), 1.8, r, damp=0.8) * g, t0 + i * gap, p=-0.5 + i / max(1, len(notes) - 1))


def coin_shower(b: Bus, r, t0: float, dur: float, rate: float, g: float = 0.15):
    tpos = 0.0
    pool = ['E6', 'G6', 'A6', 'B6', 'D7', 'E7']
    while True:
        tpos += r.exponential(1 / rate)
        if tpos > dur:
            break
        u = tpos / dur
        b.add(coin(r, hz(pool[r.integers(len(pool))]), 0.3) * g * r.uniform(0.4, 1.0) * (1 - 0.6 * u), t0 + tpos, p=r.uniform(-0.8, 0.8))


def impact(b: Bus, r, stage: int):
    """The banner landing under every tier fanfare, harder each tier."""
    b.add(kick(r, 140, 40, 0.8, 1.0, 0.3) * (0.7 + 0.08 * stage), 0)
    b.add(snare(r, 200, 0.4, 1.2) * (0.35 + 0.05 * stage), 0, p=0.05)
    b.add(crash(r, 2.6) * (0.3 + 0.06 * stage), 0, p=0.3)
    if stage >= 2:
        b.add(crash(r, 2.6) * 0.2 * stage / 4, 0.0, p=-0.3)


def finish_band(b: Bus, room: str = 'hall', wet: float = 0.2, glue: float = -16) -> np.ndarray:
    y = b.out()
    y = compress(y, glue, 2.0, 0.008, 0.18)
    return verb(y, room, wet)


# ═══════════════════════════════════════════════════════════════════════════
#  WINS
# ═══════════════════════════════════════════════════════════════════════════

@cue('win_tick', -23.0)
def win_tick(r):
    """The ways reveal's tick (E6; Sound.svelte pitches it E G A B D): a jar
    lid tapped with a spoon."""
    b = B(0.5)
    b.add(glass(hz('E6'), 0.35, r, decay=0.14, hit=0.6) * 0.7, 0)
    b.add(click(r, 3800, 6, 0.01) * 0.4, 0)
    b.add(wood_knock(r, 900, 0.05) * 0.25, 0)
    return verb(b.out(), 'booth', 0.15)


@cue('win_small', -16.5, fmt='m4a', tail=0.15)
def win_small(r):
    """Every paying spin: a quick surf lick up the E minor chord and a jar
    clink on top - the wake ticks run underneath it."""
    b = B(2.0)
    gtr_line(b, r, 0, [(0, 0.5, 'E5'), (0.5, 0.5, 'G5'), (1.0, 1.5, 'B5')], g=0.55)
    b.add(glass(hz('E6'), 0.9, r, decay=0.35) * 0.3, 0.45, p=0.3)
    b.add(glass(hz('B6'), 0.9, r, decay=0.3) * 0.18, 0.47, p=0.45)
    b.add(tamb(r) * 0.3, 0.45, p=0.4)
    y = b.out()
    return verb(verb(y, 'spring', 0.25), 'room', 0.1)


@cue('win_mid', -16.0, fmt='m4a', tail=0.2)
def win_mid(r):
    """A medium win rung up: register key, drawer, its bell, a short organ
    and guitar flourish on C, coins tumbling into the tray."""
    b = B(3.0)
    b.add(click(r, 1800, 4, 0.02) * 0.8, 0)
    b.add(thump(r, 100, 0.18, 0.05) * 0.7, 0.04)
    b.add(tray(300, 0.6, r, 0.3) * 0.12, 0.05, p=0.2)
    b.add(service_bell(hz('C7'), 1.6, r) * 0.45, 0.06, p=0.15)
    b.add(organ_chord('C', 0.9, 0.7, r, 4) * 0.35, 0.12, p=-0.2)
    gtr_line(b, r, 0.12, [(0, 0.25, 'C5'), (0.25, 0.25, 'E5'), (0.5, 0.25, 'G5'), (0.75, 1.5, 'C6')], g=0.4)
    coin_shower(b, r, 0.2, 1.1, 14, 0.18)
    return verb(b.out(), 'room', 0.2)


@cue('bigwin_slam', -18.0)
def bigwin_slam(r):
    """The plaque slams down (every tier, same frame as its fanfare): sub
    drop, the steel counter shutter, the hall."""
    b = B(3.0)
    n = n_of(1.4)
    t = t_of(n)
    drop = np.sin(2 * np.pi * phase_of(70 * (30 / 70) ** (t / 1.4))) * np.exp(-t / 0.5)
    b.add(drop * 0.8, 0)
    b.add(tray(105, 1.6, r, 0.7) * 0.45, 0.002, p=-0.2)
    b.add(tray(233, 1.0, r, 0.5) * 0.2, 0.002, p=0.25)
    b.add(strike(r, 0.008, 300, 6000) * 1.5, 0)
    b.add(crash(r, 1.6) * 0.2, 0.0, p=0.3)
    b.add(steam(r, 1.0, 0.01, 0.35, 2500) * 0.15, 0.03, p=0.3)
    return verb(b.out(), 'hall', 0.25)


def fanfare_big(r):
    """BIG (1.8 s count): two horn hits on C with a snare flam between, the
    guitar dripping down, bells. Top note G5."""
    b = B(4.0)
    impact(b, r, 0)
    b.add(horn_chord('C', 0.55, 0.4, r, 4, 1.0) * 0.6, 0)
    b.add(organ_chord('C', 0.6, 0.45, r, 4) * 0.3, 0, p=-0.2)
    for i in range(6):
        b.add(snare(r, 200, 0.2, 0.8) * (0.2 + 0.05 * i), 2 * BEAT + i * BEAT / 6, p=0.05)
    b.add(horn_chord('G', 0.4, 0.3, r, 4, 1.0) * 0.5, 2.5 * BEAT)
    b.add(horn_chord('C', 1.3, 1.0, r, 4, 1.2) * 0.7, 3 * BEAT)
    b.add(organ_chord('C', 1.3, 1.0, r, 4) * 0.3, 3 * BEAT, p=-0.2)
    b.add(kick(r) * 0.9, 3 * BEAT)
    b.add(crash(r) * 0.35, 3 * BEAT, p=0.3)
    b.add(bass_pluck(hz('C2'), 1.2, r, 1.2) * 0.5, 3 * BEAT)
    for i, nn in enumerate(['G5', 'E5', 'C5', 'G4', 'E4', 'C4']):
        b.add(surf_gtr(hz(nn), 0.3, r, 0.8, 0.8, 2.4) * 0.3, 0.05 + i * 0.045, p=-0.35)
    trem(b, r, 3 * BEAT, ['C4', 'G4', 'C5'], 1.0, 0.25)
    bells(b, r, 3 * BEAT, ['C6', 'E6', 'G6'], 0.05, 0.18)
    return finish_band(b, 'hall', 0.2)


def _two_bar(r, mega: bool):
    """SUPER / MEGA (3.6 s count = 2 bars): Am - G under a horn line, the C
    landing on the third downbeat. MEGA is the same length played bigger:
    horns doubled an octave down, double-time hats, a tom run, the theremin
    swooping to G6 over it, coins raining. Top note D6 / E6 -> C7 bells."""
    b = B(6.0)
    impact(b, r, 2 if mega else 1)
    for bar, ch in enumerate(('Am', 'G')):
        t0 = bar * 4 * BEAT
        drum_bar(b, r, t0, density=2 if mega else 1, fill=(bar == 1))
        b.add(organ_chord(ch, 4 * BEAT, 3.9 * BEAT, r, 4) * 0.25, t0, p=-0.25)
        bass_bar(b, r, t0, ch)
    if not mega:
        mel = [(0, 1, 'E5'), (1, 1, 'A5'), (2, 1, 'G5'), (3, 1, 'E5'), (4, 1, 'D5'), (5, 1, 'G5'), (6, 0.5, 'B5'), (6.5, 0.5, 'D6')]
        horn_line(b, r, 0, mel, 0.42)
        land_top = ['C6', 'E6', 'G6']
    else:
        mel = [(0, 0.5, 'E5'), (0.5, 0.5, 'A5'), (1, 1, 'C6'), (2, 0.5, 'B5'), (2.5, 0.5, 'A5'), (3, 1, 'G5'),
               (4, 0.5, 'D5'), (4.5, 0.5, 'G5'), (5, 1, 'B5'), (6, 0.5, 'D6'), (6.5, 0.5, 'E6')]
        horn_line(b, r, 0, mel, 0.42, octave_double=True)
        land_top = ['C6', 'E6', 'G6', 'C7']
        f = glide_curve([(0, hz('E4')), (1.6, hz('E6')), (3.0, hz('E6')), (3.6, hz('G6'))], 3.6)
        env = adsr(len(f), 0.2, 0.3, 0.85, 0.4, 3.2)
        b.add(theremin(f, r, env) * 0.22, 0.0, p=0.3)
        for i, tn in enumerate((220, 196, 165, 147, 131, 110)):
            b.add(tom(r, tn) * 0.45, 6 * BEAT + i * BEAT / 3, p=-0.4 + 0.15 * i)
        coin_shower(b, r, 0.2, 3.4, 10, 0.12)
    tl = 8 * BEAT
    b.add(horn_chord('C', 1.5, 1.2, r, 4, 1.25) * 0.75, tl)
    if mega:
        b.add(horn_chord('C', 1.5, 1.2, r, 5, 1.1) * 0.3, tl)
    b.add(organ_chord('C', 1.5, 1.2, r, 4) * 0.35, tl, p=-0.25)
    b.add(kick(r) * 1.0, tl)
    b.add(crash(r) * 0.45, tl, p=0.3)
    b.add(bass_pluck(hz('C2'), 1.4, r, 1.5) * 0.6, tl)
    trem(b, r, tl, ['C4', 'G4', 'C5'], 1.3, 0.25)
    bells(b, r, tl, land_top, 0.05, 0.2)
    return finish_band(b, 'hall', 0.22)


def fanfare_epic(r):
    """EPIC (7 s = 4 bars): Em - C - G - (Gsus4 -> G) climbing horn line with a
    theremin answer, double-time hats from bar 3, the saucer's beam rising
    into the C major landing, gong. Top note E6."""
    b = B(10.0)
    impact(b, r, 3)
    prog = ['Em', 'C', 'G', 'Gsus4']
    for bar, ch in enumerate(prog):
        t0 = bar * 4 * BEAT
        drum_bar(b, r, t0, density=2 if bar >= 2 else 1, fill=(bar == 3), crash_on=(bar in (0, 2)))
        b.add(organ_chord(ch, 4 * BEAT, 3.9 * BEAT, r, 4) * 0.25, t0, p=-0.25)
        bass_bar(b, r, t0, ch if ch != 'Gsus4' else 'G')
    mel = [(0, 1, 'B4'), (1, 1, 'E5'), (2, 2, 'G5'), (4, 1, 'G5'), (5, 1, 'E5'), (6, 2, 'C5'),
           (8, 1, 'D5'), (9, 1, 'G5'), (10, 2, 'B5'), (12, 1, 'C6'), (13, 1, 'B5'), (14, 1, 'D6'), (15, 1, 'E6')]
    horn_line(b, r, 0, mel, 0.4, octave_double=True)
    ther = [(2, 2, 'E5'), (6, 2, 'G5'), (10, 2, 'D6'), (14, 2, 'G6')]
    pts = []
    for s, d, nn in ther:
        pts += [(s * BEAT, hz(nn) * 0.95), ((s + 0.2) * BEAT, hz(nn)), ((s + d) * BEAT, hz(nn))]
    f = glide_curve(pts, 16 * BEAT)
    env = np.zeros(len(f))
    for s, d, nn in ther:
        i0, i1 = n_of(s * BEAT), n_of((s + d) * BEAT)
        env[i0:i1] = np.maximum(env[i0:i1], adsr(i1 - i0, 0.08, 0.2, 0.8, 0.12, (i1 - i0) / SR * 0.85))
    b.add(theremin(f, r, env) * 0.2, 0, p=0.3)
    beam = ufo(r, 2.6, hz('E4'), 0.04, 10, 4.0)
    b.add(beam * np.linspace(0, 1, len(beam)) ** 2 * 0.12, 12 * BEAT - 1.0, p=-0.3)
    b.add(whoosh(r, 1.6, 400, 9000, 0.8, peak=0.97) * 0.35, 16 * BEAT - 1.6)
    tl = 16 * BEAT
    b.add(horn_chord('C', 2.2, 1.8, r, 4, 1.3) * 0.8, tl)
    b.add(horn_chord('C', 2.2, 1.8, r, 5, 1.1) * 0.35, tl)
    b.add(organ_chord('C6', 2.2, 1.8, r, 4) * 0.35, tl, p=-0.25)
    b.add(kick(r) * 1.0, tl)
    b.add(crash(r) * 0.5, tl, p=0.3)
    b.add(crash(r) * 0.35, tl, p=-0.3)
    b.add(gong(r, hz('C2'), 3.5) * 0.35, tl)
    b.add(bass_pluck(hz('C2'), 2.0, r, 2.0) * 0.6, tl)
    trem(b, r, tl, ['C4', 'G4', 'C5', 'E5'], 1.8, 0.28)
    bells(b, r, tl, ['C6', 'E6', 'G6', 'C7'], 0.06, 0.22)
    coin_shower(b, r, tl, 1.8, 14, 0.12)
    return finish_band(b, 'hall', 0.24)


def fanfare_max(r):
    """MAX (9 s = 5 bars): Em - C - Am - G, then the C landing held - the
    whole band, horns in octaves, the theremin on top, a snare roll into the
    last bar, gong and bells. Top note G6."""
    b = B(12.0)
    impact(b, r, 4)
    b.add(gong(r, hz('E2'), 4.0) * 0.3, 0)
    prog = ['Em', 'C', 'Am', 'G']
    for bar, ch in enumerate(prog):
        t0 = bar * 4 * BEAT
        drum_bar(b, r, t0, density=2, fill=False, crash_on=True)
        b.add(organ_chord(ch, 4 * BEAT, 3.9 * BEAT, r, 4) * 0.28, t0, p=-0.25)
        b.add(organ_chord(ch, 4 * BEAT, 3.9 * BEAT, r, 5) * 0.12, t0, p=0.25)
        bass_bar(b, r, t0, ch)
        trem(b, r, t0, voicing(ch, 4)[:2], 4 * BEAT, 0.12, -0.4)
    for i in range(16):
        b.add(snare(r, 200, 0.2, 0.9) * (0.2 + 0.035 * i), 15 * BEAT + i * BEAT / 16, p=0.05)
    mel = [(0, 1, 'B4'), (1, 1, 'E5'), (2, 2, 'G5'), (4, 1, 'G5'), (5, 1, 'E5'), (6, 2, 'C6'),
           (8, 1, 'A5'), (9, 1, 'C6'), (10, 2, 'E6'), (12, 1, 'D6'), (13, 1, 'E6'), (14, 1, 'G6'), (15, 1, 'A6')]
    horn_line(b, r, 0, mel, 0.38, octave_double=True)
    pts = [(0, hz('E4')), (2.0, hz('E5')), (4 * BEAT * 2, hz('G5')), (4 * BEAT * 3, hz('C6')),
           (4 * BEAT * 4 - 0.3, hz('E6')), (4 * BEAT * 4, hz('G6')), (4 * BEAT * 5 + 1.0, hz('G6'))]
    f = glide_curve(pts, 5 * 4 * BEAT + 1.0)
    env = adsr(len(f), 0.6, 0.5, 0.85, 0.8, len(f) / SR - 0.9)
    b.add(theremin(f, r, env) * 0.18, 0, p=0.3)
    beam = ufo(r, 3.0, hz('E4'), 0.04, 11, 4.0)
    b.add(beam * np.linspace(0, 1, len(beam)) ** 2 * 0.13, 16 * BEAT - 3.0, p=-0.3)
    b.add(whoosh(r, 1.8, 300, 10000, 0.8, peak=0.97) * 0.4, 16 * BEAT - 1.8)
    tl = 16 * BEAT
    b.add(horn_chord('C', 3.2, 2.7, r, 4, 1.35) * 0.85, tl)
    b.add(horn_chord('C', 3.2, 2.7, r, 5, 1.2) * 0.45, tl)
    b.add(organ_chord('C6', 3.2, 2.7, r, 4) * 0.35, tl, p=-0.25)
    b.add(organ_chord('C6', 3.2, 2.7, r, 5) * 0.18, tl, p=0.25)
    b.add(kick(r) * 1.0, tl)
    b.add(crash(r, 3.0) * 0.55, tl, p=0.3)
    b.add(crash(r, 3.0) * 0.45, tl, p=-0.3)
    b.add(gong(r, hz('C2'), 5.0) * 0.45, tl)
    b.add(bass_pluck(hz('C2'), 3.0, r, 3.0) * 0.65, tl)
    trem(b, r, tl, ['C4', 'G4', 'C5', 'E5'], 2.8, 0.3)
    bells(b, r, tl, ['C6', 'E6', 'G6', 'C7', 'E7'], 0.07, 0.22)
    coin_shower(b, r, 0.3, 8.5, 9, 0.11)
    return finish_band(b, 'hall', 0.25)


cue('win_big', -15.4, fmt='m4a', ceiling=-2.2, tail=0.3)(fanfare_big)
cue('win_super', -14.4, fmt='m4a', ceiling=-2.2, tail=0.3)(lambda r: _two_bar(r, False))
cue('win_mega', -13.5, fmt='m4a', ceiling=-2.2, tail=0.3)(lambda r: _two_bar(r, True))
cue('win_epic', -12.6, fmt='m4a', ceiling=-2.2, tail=0.4)(fanfare_epic)
cue('win_max', -11.6, fmt='m4a', ceiling=-2.2, tail=0.5)(fanfare_max)


@cue('win_cap', -12.5, fmt='m4a', tail=0.4)
def win_cap(r):
    """10,000x reached: the till is full - G to C cadence, gong, every bell."""
    b = B(5.0)
    b.add(horn_chord('G', 0.5, 0.42, r, 4, 1.1) * 0.65, 0)
    b.add(organ_chord('G', 0.5, 0.42, r, 4) * 0.3, 0, p=-0.25)
    for i in range(6):
        b.add(snare(r, 200, 0.2, 0.9) * (0.25 + 0.06 * i), 0.3 + i * 0.04, p=0.05)
    tl = 0.56
    b.add(horn_chord('C', 2.0, 1.6, r, 4, 1.4) * 0.85, tl)
    b.add(horn_chord('C', 2.0, 1.6, r, 5, 1.2) * 0.4, tl)
    b.add(organ_chord('C6', 2.0, 1.6, r, 4) * 0.35, tl, p=-0.25)
    b.add(kick(r) * 1.0, tl)
    b.add(crash(r, 3.0) * 0.55, tl, p=0.3)
    b.add(gong(r, hz('C2'), 4.0) * 0.5, tl)
    b.add(bass_pluck(hz('C2'), 2.0, r, 2.0) * 0.6, tl)
    bells(b, r, tl, ['C6', 'G6', 'C7', 'E7'], 0.06, 0.24)
    b.add(service_bell(hz('C7'), 2.0, r) * 0.35, tl + 0.35, p=0.2)
    return finish_band(b, 'hall', 0.26)


@cue('bill_counter', -24.0, loop=True)
def bill_counter(r):
    """The count-up bed, 7 bars (12.6 s) circular: the till's counter wheel
    ticking 16ths on the fanfare tempo with drifting accents, jar-and-coin
    clinks scattered over G A B C D E, a shaker, brine bubbling under. No
    attack and nothing on a cycle shorter than the loop, so inside any
    count-up (9 s at most) nothing audibly repeats."""
    L = 28 * BEAT
    b = Bus(L, circular=True)
    n = n_of(L)
    steps = int(round(L / (BEAT / 4)))
    for i in range(steps):
        acc = 0.55 + 0.35 * (i % 4 == 0) + 0.25 * r.random()
        jit = r.normal(0, 0.003)
        b.add(click(r, r.uniform(2400, 3400), 8, 0.012) * acc * 0.5, i * BEAT / 4 + jit, p=r.uniform(-0.25, 0.25))
        if i % 2 == 0:
            b.add(shaker(r, 0.09) * 0.18 * (0.7 + 0.3 * r.random()), i * BEAT / 4 + 0.01, p=0.35)
    pool = ['G6', 'A6', 'B6', 'C7', 'D7', 'E7', 'G7']
    tpos = 0.0
    while True:
        tpos += r.exponential(1 / 4.5)
        if tpos >= L:
            break
        nn = pool[r.integers(len(pool))]
        b.add(coin(r, hz(nn), 0.3) * r.uniform(0.15, 0.4), tpos, p=r.uniform(-0.85, 0.85))
    t = t_of(n)
    boil = bubbles(r, L, 18, 280, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * t / L))
    b.add(boil * 0.25, 0, p=-0.3)
    return verb(b.out(), 'room', 0.18, circular=True)


@cue('cash_register', -15.5, tail=0.2)
def cash_register(r):
    """The free-game total panel: KA-CHING - lever, the register bell, the
    drawer running out and slamming, coins jumping in the tray."""
    b = B(3.0)
    b.add(click(r, 1500, 3, 0.03) * 0.9, 0)
    b.add(thump(r, 110, 0.12, 0.04) * 0.6, 0)
    b.add(service_bell(hz('C7'), 2.0, r, hit=1.3) * 0.7, 0.05, p=0.1)
    b.add(service_bell(hz('G6'), 1.6, r) * 0.25, 0.06, p=-0.2)
    rumble = lp(r.standard_normal(n_of(0.22)), 400) * np.hanning(n_of(0.22)) * 0.6
    b.add(rumble, 0.1, p=0.15)
    b.add(thump(r, 75, 0.25, 0.07) * 0.9, 0.3)
    b.add(tray(260, 0.8, r, 0.3) * 0.2, 0.3, p=0.2)
    coin_shower(b, r, 0.3, 1.2, 18, 0.22)
    return verb(b.out(), 'room', 0.2)


@cue('fs_outro', -16.0, tail=0.3)
def fs_outro(r):
    """The free-game total counting (when it made no tier): a surf run down,
    the theremin waving goodbye, the band lands on C."""
    b = B(4.0)
    gtr_line(b, r, 0, [(0, 0.25, 'E6'), (0.25, 0.25, 'D6'), (0.5, 0.25, 'B5'), (0.75, 0.25, 'A5'),
                       (1.0, 0.25, 'G5'), (1.25, 0.25, 'E5'), (1.5, 0.25, 'D5'), (1.75, 0.25, 'C5')], 0.45)
    for i in range(4):
        b.add(tom(r, [196, 165, 131, 110][i]) * 0.5, BEAT + i * BEAT / 4, p=-0.3 + 0.2 * i)
    f = glide_curve([(0, hz('G5')), (0.6, hz('E5')), (1.4, hz('C5'))], 1.8)
    b.add(theremin(f, r, adsr(len(f), 0.15, 0.3, 0.8, 0.4, 1.4)) * 0.25, 0.1, p=0.3)
    tl = 2 * BEAT
    b.add(horn_chord('C', 1.6, 1.2, r, 4, 1.1) * 0.6, tl)
    b.add(organ_chord('C6', 1.6, 1.2, r, 4) * 0.3, tl, p=-0.25)
    b.add(kick(r) * 0.9, tl)
    b.add(crash(r) * 0.35, tl, p=0.3)
    b.add(bass_pluck(hz('C2'), 1.4, r, 1.4) * 0.55, tl)
    trem(b, r, tl, ['C4', 'G4', 'C5'], 1.2, 0.22)
    return finish_band(b, 'room', 0.22)


# ═══════════════════════════════════════════════════════════════════════════
#  COLLECT (the Cooks take the jars)
# ═══════════════════════════════════════════════════════════════════════════

def _grab(r, k):
    """A jar lid twisted off under pressure: two ratchet clicks, the suction
    POP, the brine fizzing."""
    b = B(0.9)
    for i in range(2):
        b.add(click(r, 2200 + 200 * i + 100 * k, 6, 0.012) * 0.6, 0.02 * i)
    n = n_of(0.16)
    t = t_of(n)
    pop = np.sin(2 * np.pi * phase_of(520 * (170 / 520) ** (t / t[-1]))) * np.exp(-t / 0.045)
    b.add(pop * 0.9, 0.05)
    b.add(steam(r, 0.35, 0.005, 0.1, 5500, 0.1) * 0.25, 0.06, p=0.25)
    b.add(glass(hz(['A5', 'B5', 'G5'][k]), 0.4, r, 0.15, 0.4) * 0.15, 0.05, p=-0.2)
    b.add(whoosh(r, 0.2, 800, 3000, 1.3, peak=0.6) * 0.3, 0.0, p=-0.3)
    return verb(b.out(), 'room', 0.15)


for _k, _n in enumerate(('collect_grab', 'collect_grab_b', 'collect_grab_c')):
    cue(_n, -19.0)(lambda r, k=_k: _grab(r, k))


def _coin_in(r, k):
    """A jar's value rung into the till, tuned to A5 (Sound.svelte climbs it
    up the scale): a token on glass, its octave, the till key."""
    b = B(0.8)
    b.add(coin(r, hz('A5'), 0.4) * 0.6, 0, p=[-0.15, 0.0, 0.15][k])
    b.add(glass(hz('A6'), 0.45, r, 0.18, 0.4) * 0.3, 0.008, p=0.2)
    b.add(click(r, 2000 + 150 * k, 5, 0.012) * 0.35, 0.0)
    return verb(b.out(), 'room', 0.16)


for _k, _n in enumerate(('coin_in', 'coin_in_b', 'coin_in_c')):
    cue(_n, -20.5)(lambda r, k=_k: _coin_in(r, k))


def _stamp(r, k):
    """The collected total stamped on the order slip, and the till's small bell."""
    b = B(1.2)
    b.add(thump(r, 85 + 5 * k, 0.16, 0.035) * 0.9, 0)
    b.add(bp(r.standard_normal(n_of(0.08)), 700, 5000) * np.exp(-tt(0.08) / 0.012) * 0.7, 0.002)
    b.add(wood_knock(r, 410 + 20 * k, 0.1) * 0.5, 0)
    b.add(service_bell(hz(['E6', 'G6', 'D6'][k]), 1.0, r, damp=0.6) * 0.25, 0.05, p=0.2)
    return verb(b.out(), 'room', 0.16)


for _k, _n in enumerate(('collect_stamp', 'collect_stamp_b', 'collect_stamp_c')):
    cue(_n, -17.5)(lambda r, k=_k: _stamp(r, k))


# ═══════════════════════════════════════════════════════════════════════════
#  COOK METER (free spins)
# ═══════════════════════════════════════════════════════════════════════════

@cue('tumbler_up', -15.5, tail=0.2)
def tumbler_up(r):
    """A Cook-meter rung (tuned to A; Sound.svelte rings A, D, E): the tank
    gauge swings up, the brew boils over, a horn stab on the open fifth."""
    b = B(2.5)
    f = glide_curve([(0, hz('A4')), (0.32, hz('A5')), (1.0, hz('A5'))], 1.0)
    b.add(theremin(f, r, adsr(len(f), 0.04, 0.2, 0.8, 0.3, 0.7)) * 0.35, 0, p=0.2)
    b.add(bubbles(r, 0.8, 40, 400, 1300, lambda u: 1 - u) * 0.3, 0.05, p=-0.3)
    b.add(steam(r, 0.5, 0.01, 0.15, 4200) * 0.2, 0.3, p=0.35)
    stab = sum(horn(hz(nn), 0.6, 0.35, np.random.default_rng(r.integers(1 << 30)), 1.2) for nn in ('A3', 'E4', 'A4'))
    b.add(stab * 0.45, 0.33)
    b.add(kick(r, 120, 45, 0.5, 0.8) * 0.6, 0.33)
    b.add(service_bell(hz('A6'), 1.3, r) * 0.25, 0.36, p=-0.2)
    return verb(b.out(), 'room', 0.22)


def _dial(r, k):
    b = B(0.2)
    b.add(click(r, [3300, 3000, 3600][k], 12, 0.02) * 0.8, 0)
    b.add(modal([1870 + 100 * k], [0.25], [0.03], 0.06, r), 0)
    return b.out()


for _k, _n in enumerate(('dial_tick', 'dial_tick_b', 'dial_tick_c')):
    cue(_n, -27.0)(lambda r, k=_k: _dial(r, k))


@cue('sack_throw', -18.0)
def sack_throw(r):
    """The Cook raises the cleaver (250 ms before the chop): the blade
    shinging off the steel, air rising."""
    b = B(0.8)
    n = n_of(0.3)
    t = t_of(n) / 0.3
    scrape = svf(r.standard_normal(n), 3000 * (8000 / 3000) ** t, 3.0, 'bp') * np.sin(np.pi * t) ** 1.5
    b.add(scrape * 0.5, 0, p=0.2)
    b.add(modal([hz('E7'), hz('E7') * 2.71], [0.4, 0.15], [0.3, 0.15], 0.6, r, beat=4) * 0.25, 0.04, p=0.3)
    b.add(whoosh(r, 0.3, 300, 2500, 1.2, peak=0.9) * 0.9, 0.0, p=-0.2)
    return verb(b.out(), 'room', 0.15)


@cue('cook_chop', -13.0, ceiling=-2.0, tail=0.2)
def cook_chop(r):
    """THE COOK SMASH (meter cut-in): the cleaver through a pickle into the
    butcher block - wood crack, the squish, the blade ringing, a sub boom and
    the hall answering."""
    b = B(3.0)
    b.add(strike(r, 0.008, 400, 7000) * 1.8, 0)
    b.add(wood_knock(r, 260, 0.15) * 1.1, 0)
    b.add(wood_knock(r, 880, 0.1) * 0.6, 0)
    b.add(kick(r, 160, 38, 1.0, 1.2, 0.35) * 1.0, 0)
    n = n_of(0.25)
    squish = svf(r.standard_normal(n), 1800 * (600 / 1800) ** (t_of(n) / 0.25), 2.0, 'bp') * np.exp(-t_of(n) / 0.06)
    b.add(squish * 0.7, 0.005, p=-0.2)
    b.add(bubbles(r, 0.35, 70, 500, 1500, lambda u: 1 - u) * 0.2, 0.01, p=0.25)
    b.add(modal([1420, 3110, 4870, 6700], [0.6, 0.4, 0.25, 0.15], [0.7, 0.45, 0.3, 0.2], 1.2, r, beat=3) * 0.16, 0.003, p=0.3)
    b.add(crash(r, 2.0) * 0.45, 0.0, p=0.3)
    b.add(gong(r, hz('A1'), 2.5) * 0.3, 0.0)
    return verb(b.out(), 'hall', 0.24)


@cue('shutter_slam', -15.0, tail=0.15)
def shutter_slam(r):
    """The free-spin count stamped onto the order: a big rubber stamp on the
    pass, the handle knocking, the counter booming."""
    b = B(2.0)
    b.add(thump(r, 62, 0.4, 0.1, 1.5) * 1.1, 0)
    b.add(bp(r.standard_normal(n_of(0.1)), 600, 5000) * np.exp(-tt(0.1) / 0.015) * 0.9, 0.003)
    b.add(wood_knock(r, 330, 0.12) * 0.7, 0.0)
    b.add(snare(r, 180, 0.3, 0.8) * 0.35, 0.002, p=0.1)
    b.add(tray(140, 0.6, r, 0.3) * 0.12, 0.004, p=-0.2)
    return verb(b.out(), 'room', 0.25)


@cue('shutter_down', -19.0)
def shutter_down(r):
    """(Mapped, never raised today.) The pass-through shutter rolled down."""
    b = B(2.0)
    n = n_of(0.9)
    t = t_of(n)
    b.add(lp(r.standard_normal(n), 220) * np.sin(np.pi * t / 0.9) * 1.2, 0)
    rattle = np.zeros(n)
    for i in range(int(0.9 * 26)):
        c = click(r, r.uniform(900, 1800), 4, 0.015) * r.uniform(0.2, 0.5)
        k = n_of(i / 26)
        rattle[k:k + len(c)] += c[:len(rattle[k:k + len(c)])]
    b.add(rattle * np.sin(np.pi * t / 0.9), 0, p=0.2)
    b.add(thump(r, 50, 0.3, 0.1) * 0.9, 0.85)
    return verb(b.out(), 'room', 0.2)


# ═══════════════════════════════════════════════════════════════════════════
#  FREE-GAME TRIGGER AND TRANSITION
# ═══════════════════════════════════════════════════════════════════════════

@cue('alarm_bell', -14.0, tail=0.3)
def alarm_bell(r):
    """Three Order Bells - the whole kitchen goes off (3 s hold): the bell
    strikers hammering on A and E, the fermentation siren rising, steam
    blowing off, the floor rumbling."""
    b = B(4.0)
    rate = 16
    for i in range(int(1.7 * rate)):
        g = 0.75 + 0.25 * r.random()
        fade_ = 1 - 0.45 * i / (1.7 * rate)
        bell = service_bell(hz('A5') if i % 2 == 0 else hz('E6'), 0.6, r, damp=0.5, hit=1.2)
        b.add(bell * g * fade_ * 0.5, i / rate, p=-0.35 if i % 2 == 0 else 0.35)
    f = glide_curve([(0, hz('E4')), (1.4, hz('A4')), (2.4, hz('A4')), (2.8, hz('E4'))], 2.8)
    siren = theremin(f, r, adsr(len(f), 0.2, 0.3, 0.9, 0.3, 2.4))
    b.add(siren * 0.22, 0.1, p=0.15)
    b.add(steam(r, 1.2, 0.05, 0.5, 3000) * 0.25, 0.4, p=-0.4)
    b.add(steam(r, 1.0, 0.05, 0.4, 4200) * 0.2, 1.3, p=0.4)
    rumble = lp(r.standard_normal(n_of(2.8)), 120) * np.sin(np.pi * tt(2.8) / 2.8) * 0.7
    b.add(rumble, 0, p=0)
    b.add(kick(r, 120, 40, 0.8, 0.8) * 0.8, 0)
    b.add(gong(r, hz('A1'), 3.0) * 0.3, 0)
    return verb(b.out(), 'hall', 0.24)


@cue('alarm_trip', -15.0, tail=0.25)
def alarm_trip(r):
    """The feature confirmed - the saucer's klaxon: AWOO-GA on E rising to A."""
    b = B(2.5)
    n = n_of(1.2)
    t = t_of(n)
    f = np.where(t < 0.62, hz('E3') * (hz('A3') / hz('E3')) ** (t / 0.62) ** 0.6,
                 hz('A3') * (hz('E3') / hz('A3')) ** ((t - 0.62) / 0.58))
    x = wt_osc('saw', f) + 0.5 * wt_osc('square', f * 1.005)
    horn_ = svf(x, 900 + 900 * np.sin(np.pi * np.clip(t / 0.62, 0, 1)), 2.0, 'bp') + 0.5 * svf(x, np.full(n, 2300.0), 3.0, 'bp')
    horn_ *= adsr(n, 0.02, 0.1, 0.9, 0.12, 1.05)
    b.add(sat(horn_ * 1.5, 2.0) * 0.6, 0, p=-0.1)
    b.add(kick(r, 120, 45, 0.5, 0.8) * 0.6, 0)
    b.add(zap(r, 0.5, 1800, 400) * 0.18, 0.62, p=0.3)
    return verb(b.out(), 'hall', 0.22)


@cue('door_slide', -19.0)
def door_slide(r):
    """The blast doors run on their rails (0.48 s to the slam)."""
    b = B(1.2)
    d = 0.52
    n = n_of(d)
    t = t_of(n)
    for p_ in (-0.5, 0.5):
        b.add(lp(r.standard_normal(n), 240) * (t / d) ** 0.5 * 1.1, 0, p=p_)
    clatter = bp(r.standard_normal(n), 900, 3200) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 23 * t))) * 0.3
    b.add(clatter, 0, p=0.1)
    b.add(servo(r, d, 170, 330) * 0.3, 0, p=-0.1)
    b.add(whoosh(r, d, 300, 1800, 1.0, peak=0.9) * 0.5, 0)
    return verb(b.out(), 'room', 0.15)


@cue('door_clack', -13.0, tail=0.3)
def door_clack(r):
    """SLAM: sub, a huge steel clang, debris rattling down, the hall."""
    b = B(3.5)
    b.add(kick(r, 120, 36, 1.2, 1.4, 0.4) * 1.1, 0)
    b.add(tray(84, 2.2, r, 1.0) * 0.6, 0.002)
    b.add(tray(196, 1.4, r, 0.6) * 0.25, 0.003, p=0.3)
    b.add(strike(r, 0.008, 300, 7000) * 1.4, 0)
    for _ in range(14):
        c = click(r, r.uniform(1500, 5000), 5, 0.02) * r.uniform(0.15, 0.35)
        b.add(c, 0.04 + r.exponential(0.12), p=r.uniform(-0.6, 0.6))
    b.add(crash(r, 2.0) * 0.25, 0.0, p=0.3)
    return verb(b.out(), 'hall', 0.3)


@cue('door_lock', -17.0)
def door_lock(r):
    """The hatch wheel spun shut and the bolts thrown."""
    b = B(1.4)
    for i in range(10):
        tpos = 0.3 * (1 - (1 - i / 10) ** 1.6)
        b.add(click(r, r.uniform(1400, 2200), 6, 0.015) * (0.5 + 0.3 * r.random()), tpos, p=-0.3 + 0.06 * i)
    b.add(servo(r, 0.32, 260, 180) * 0.15, 0.0, p=0.2)
    for i, at in enumerate((0.36, 0.46)):
        b.add(thump(r, 80 + 15 * i, 0.15, 0.04) * 0.8, at)
        b.add(tray(520 + 90 * i, 0.3, r, 0.15) * 0.12, at, p=-0.2 + 0.4 * i)
        b.add(click(r, 1300, 4, 0.02) * 0.7, at)
    return verb(b.out(), 'room', 0.2)


@cue('door_steam', -21.0)
def door_steam(r):
    """The seal vents: a hiss with a whistle in it (A6)."""
    b = B(1.2)
    b.add(steam(r, 0.55, 0.012, 0.18, 4300) * 0.8, 0, p=-0.3)
    b.add(steam(r, 0.5, 0.03, 0.16, 2900) * 0.6, 0.04, p=0.3)
    n = n_of(0.45)
    wh = svf(r.standard_normal(n), np.full(n, hz('A6')), 30.0, 'bp') * np.sin(np.pi * t_of(n) / 0.45) * 0.6
    b.add(wh, 0.03, p=0.1)
    b.add(click(r, 1700, 8, 0.014) * 0.3, 0)
    return verb(b.out(), 'room', 0.12)


@cue('door_open', -18.0, tail=0.2)
def door_open(r):
    """The doors part on the free game: the seal lets go, the doors grind
    apart, the servo winds down."""
    b = B(2.4)
    b.add(thump(r, 85, 0.12, 0.04) * 0.8, 0)
    b.add(click(r, 1200, 4, 0.03) * 0.6, 0)
    b.add(steam(r, 0.9, 0.04, 0.35, 2400) * 0.5, 0.04, p=-0.25)
    b.add(steam(r, 0.9, 0.06, 0.35, 3300) * 0.45, 0.06, p=0.25)
    n = n_of(0.9)
    b.add(lp(r.standard_normal(n), 230) * np.sin(np.pi * t_of(n) / 0.9) * 0.9, 0.12)
    b.add(servo(r, 0.9, 330, 160) * 0.22, 0.12, p=0.1)
    return verb(b.out(), 'room', 0.18)


@cue('fs_intro', -14.5, fmt='m4a', tail=0.3)
def fs_intro(r):
    """Free spins open (the free-spin score's key, A minor, at 160 bpm): the
    guitar drips down, the theremin rises, a tom run, the horns hit A minor
    and hold under tremolo guitar."""
    beat = 60 / 160
    b = B(5.0)
    for i, nn in enumerate(['A5', 'G5', 'E5', 'C5', 'A4', 'E4', 'C4', 'A3']):
        b.add(surf_gtr(hz(nn), 0.3, r, 0.8, 0.8, 2.4) * 0.4, i * 0.055, p=-0.3)
    f = glide_curve([(0, hz('A3')), (1.3, hz('A5'))], 1.4)
    b.add(theremin(f, r, adsr(len(f), 0.2, 0.2, 0.9, 0.3, 1.1)) * 0.3, 0.3, p=0.25)
    for i in range(6):
        b.add(tom(r, [220, 196, 165, 147, 131, 110][i]) * 0.55, 4 * beat * 0.5 + i * beat / 2, p=-0.3 + 0.12 * i)
    tl = 4 * beat
    b.add(horn_chord('Am', 1.4, 1.1, r, 4, 1.3) * 0.8, tl)
    b.add(organ_chord('Am', 1.4, 1.1, r, 4) * 0.35, tl, p=-0.25)
    b.add(kick(r) * 1.0, tl)
    b.add(crash(r) * 0.5, tl, p=0.3)
    b.add(bass_pluck(hz('A1'), 1.4, r, 1.4) * 0.6, tl)
    trem(b, r, tl, ['A3', 'E4', 'A4'], 1.2, 0.28, rate=160 / 60 * 4)
    return finish_band(b, 'hall', 0.24)


# ═══════════════════════════════════════════════════════════════════════════
#  VOICES (CC0 human recordings - design/source/production_v2/voice_sources)
# ═══════════════════════════════════════════════════════════════════════════

def read_wav(p: Path) -> np.ndarray:
    with wave.open(str(p)) as w:
        ch = w.getnchannels()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64) / 32768
    return a.reshape(-1, ch).T if ch > 1 else np.vstack([a, a])


VOICES = {  # name -> target momentary max
    'voice_laugh': -16.5, 'voice_laugh_b': -16.5, 'voice_laugh_c': -16.5,
    'voice_laugh_fg': -17.0, 'voice_laugh_fg_b': -17.0, 'voice_laugh_fg_c': -17.0,
    'voice_hup': -19.0, 'voice_hup_b': -19.0, 'voice_hup_c': -19.0,
    'voice_hup_fg': -19.0, 'voice_hup_fg_b': -19.0, 'voice_hup_fg_c': -19.0,
}


def remaster_voice(name: str, target: float):
    """The same performance, re-mastered. Source: the processed takes
    ingest_human_voices.py made from the CC0 recordings (v2, 2026-10-14),
    kept in design/source/production_v2/voice_sources/v2_takes/: the old takes were levelled by
    integrated loudness, which left the laughs 3 LU apart at their peaks.
    Mono-sum the old Haas pair (it was a 1.5 ms delay), de-mud, a little
    presence, a small booth, levelled by momentary max."""
    x = read_wav(VOICE_TAKES / f'{name}.wav')
    m = x[0]  # the left channel is the undelayed take
    m = hp(m, 95)
    m = peq(m, 300, -2.0, 1.0)
    m = peq(m, 3200, 2.0, 1.0)
    y = verb(pan(m, 0.0), 'booth', 0.1)
    y = finish(y, target, -1.5, tail=0.05)
    p = OUT / f'{name}.wav'
    write_wav(p, y)
    L = loudness(y)
    ROWS[p.name] = {'seconds': round(y.shape[1] / SR, 3), 'I': round(L['I'], 1), 'M': round(L['M'], 1),
                    'S': round(L['S'], 1), 'TP': round(true_peak(y), 2), 'target_M': target,
                    'source': 'CC0 human recording (see source/production_v2/voice_sources/LICENSES.md), re-mastered'}
    print(f'  {name:18s} {y.shape[1] / SR:6.2f}s  M {L["M"]:6.1f}  TP {true_peak(y):6.2f}')


# ═══════════════════════════════════════════════════════════════════════════

def main():
    args = sys.argv[1:]
    only = set(args[args.index('--only') + 1].split(',')) if '--only' in args else None
    OUT.mkdir(parents=True, exist_ok=True)
    # fail before anything is overwritten, not halfway through the set
    missing = [n for n in VOICES if (only is None or n in only) and not (VOICE_TAKES / f'{n}.wav').exists()]
    if missing:
        raise SystemExit(f'voice takes missing from {VOICE_TAKES}: {missing}')
    if REPORT.exists():
        ROWS.update(json.loads(REPORT.read_text()).get('files', {}))
    print('SFX')
    for name in CUES:
        if only is None or name in only:
            render(name)
    for name, target in VOICES.items():
        if only is None or name in only:
            remaster_voice(name, target)
    if '--no-music' not in args and (only is None or any(n.startswith('bgm') for n in only)):
        from generate_pickle_music_v3 import music_all
        music_all(only, ROWS)
    shas = {}
    for p in sorted(OUT.iterdir()):
        if p.suffix in ('.wav', '.m4a'):
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            shas.setdefault(h, []).append(p.name)
            if p.name in ROWS:
                ROWS[p.name]['sha256'] = h
    dupes = [v for v in shas.values() if len(v) > 1]
    REPORT.write_text(json.dumps({'files': ROWS, 'duplicates': dupes}, indent=1, ensure_ascii=False) + '\n')
    print('duplicates:', dupes or 'none')


if __name__ == '__main__':
    main()
