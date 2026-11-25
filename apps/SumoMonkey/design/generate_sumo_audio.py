"""Sumo Monkey - the sound set (2026-11-19). Replaces the Sushi Monkey files
the game had shipped since it was forked (preflight B10: 39/39 byte-identical
to SushiMonkey; Stake 5.3/9 rejection, sibling games tagged "Bad sound design").

PALETTE - a sumo tournament (instruments in design/sumo_audio_dsp.py)
  the drum tower   odaiko, chu-daiko, shime-daiko 16ths, the rim "ka",
                   hyoshigi clappers, atarigane hand gong, hachi cymbals, dora
  the ring         clay underfoot, salt thrown, palms and mawashi slaps, the
                   gyoji's gunbai fan, bronze prize medallions, the hanko seal
  the shrine       suzu bell cluster and rin bowl bells (the torii Scatter),
                   bonsho temple bell for the very top
  the band         shamisen (sawari buzz + bachi on the skin), koto, bass koto,
                   shakuhachi (breath resonator), sho reed cluster
  the arena        a synthesised crowd - formant voices, roar, applause, whistles
  Nothing is sampled; nothing is taken from another game.

HARMONY - one key family, the yo/minyo pentatonic D E G A B (sumo_audio_dsp.hz
refuses any other note). Main score E minyo 120 bpm, free spins A yo 150 bpm,
wins resolve on G. Fanfares are at 133.33 bpm so a bar is exactly 1.8 s - the
BIG count-up - and SUPER/MEGA are 2 bars, EPIC 4, MAX 5.

LEVELS - file levels ARE the mix (Sound.svelte plays nearly everything at
volume 1). Targets are BS.1770 momentary max (channel powers summed; clips
under 400 ms zero-padded). Drum-heavy board cues (reel stops, landings,
stomps) are levelled on the mean of full-band and phone-band (350 Hz
high-pass) momentary max, so they hold on a phone speaker. True peak <= -1.6
dBTP for WAV, <= -2.2 for AAC (the encoder adds a little); measured again on
the decoded files by design/measure_sumo_audio.py, which also FAILS the run
unless the scatter ladder and the win ladder climb in both length and level.

REPRODUCIBLE - one RNG per file, seeded from sumo_audio_dsp.SEED and the file
name; the same command writes byte-identical files (m4a encode times zeroed).

    /Applications/anaconda3/bin/python3 design/generate_sumo_audio.py [--only a,b] [--no-music] [--no-measure]

Writes static/assets/audio/sumo/<name>.wav|.m4a, the silent sprite stub
static/assets/audio/sounds.json + sounds.wav (assets.ts still preloads it; no
cue plays from it), then design/audio_sumo_report.json via measure_sumo_audio.
The Sushi files it replaced are kept in design/_audio_backup_1119/.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sumo_audio_dsp import *  # noqa: E402,F401,F403
from sumo_audio_dsp import SR  # noqa: E402

APP = Path(__file__).resolve().parents[1]
AUDIO = APP / 'static/assets/audio'
OUT = AUDIO / 'sumo'
SOUND_TS = APP / 'src/game/sound.ts'

BPM = 400 / 3  # fanfares: one bar = 1.8 s
# fanfares play over the count bed and a crowd cheer: their own ceiling sits
# lower so the runtime stack stays under -1.5 dBTP (measured stacks)
FANFARE_TP = -2.8
# reel stops and the symbol landings fire on the same frame (a W/P/S lands as
# its reel stops): each sits lower so the pair stays under -1.5 dBTP
BOARD_TP = -4.5
# drum-run pitches, low to high: a 'doko-doko' fill climbs the key
FILL = ['A2', 'B2', 'D3', 'D3', 'E3', 'E3', 'G3', 'G3']
BEAT = 60 / BPM
BAR = 4 * BEAT

# ── output ─────────────────────────────────────────────────────────────────


def write_wav(path: Path, x: np.ndarray, channels: int = 2):
    x = st(x) if channels == 2 else x
    data = x.T if channels == 2 else x
    pcm = np.round(np.clip(data, -1, 1) * 32767).astype('<i2')
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def mp4_zero_times(path: Path):
    """afconvert stamps the encode time into mvhd/tkhd/mdhd; zero those fields
    so the same audio always gives the same bytes."""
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


CUES: dict = {}


HP: dict = {}  # per-cue mastering high-pass (Hz), default 30


def cue(name: str, target: float, fmt: str = 'wav', ceiling: float | None = None, tail: float = 0.04,
        loop: bool = False, blend: bool = False, hp_f: float = 30):
    if ceiling is None:
        ceiling = -2.2 if fmt == 'm4a' else -1.6
    HP[name] = hp_f

    def deco(fn):
        CUES[name] = (fn, target, fmt, ceiling, tail, loop, blend)
        return fn
    return deco


def render(name: str):
    fn, target, fmt, ceiling, tail, loop, blend = CUES[name]
    r = rng_for(name)
    x = st(fn(r))
    if loop:
        # loops: level the whole circular buffer, no trim, no fades; peak-limit
        # with a circular look-ahead so the seam stays continuous
        cur = loudness(x)['M']
        x = x * db(target - cur)
        if true_peak(x) > ceiling:
            x = limit(np.concatenate([x[:, -2400:], x, x[:, :2400]], axis=1), ceiling - 0.1)[:, 2400:-2400]
    else:
        x = finish(x, target, ceiling, hp_f=HP.get(name, 30), tail=tail, blend=blend)
    path = OUT / f'{name}.{fmt}'
    (write_m4a if fmt == 'm4a' else write_wav)(path, x)
    L = loudness(x)
    print(f'  {name:18s} {x.shape[1] / SR:6.2f}s  M {L["M"]:6.1f}  TP {true_peak(x):6.2f}', flush=True)


def B(seconds: float = 3.0) -> Bus:
    return Bus(seconds)


def sub(r) -> np.random.Generator:
    return np.random.default_rng(int(r.integers(1 << 31)))


# ── shared figures ─────────────────────────────────────────────────────────

def strum(b: Bus, r, t0: float, notes, g: float = 0.5, p: float = -0.25, gap: float = 0.014, dur: float = 1.2,
          sawari: float = 0.45):
    """Three shamisen strings struck in one bachi stroke."""
    for i, nn in enumerate(notes):
        b.add(shamisen(hz(nn), dur, sub(r), 1.0, sawari, 0.5 if i == 0 else 0.15) * g / np.sqrt(len(notes)),
              t0 + i * gap, p=p)


def sham_line(b: Bus, r, t0: float, notes, g: float = 0.45, p: float = -0.3, beat: float = BEAT):
    for s, d, nn in notes:
        b.add(shamisen(hz(nn), d * beat + 0.5, sub(r), 0.9, 0.4, 0.6, mute=d * beat * 0.95) * g, t0 + s * beat, p=p)


def koto_gliss(b: Bus, r, t0: float, lo: str, hi: str, gap: float = 0.032, g: float = 0.3, p: float = 0.3,
               down: bool = False):
    """Sararin: a nail run across the pentatonic strings."""
    notes = []
    nn = lo
    while nm(nn) <= nm(hi):
        notes.append(nn)
        nn = step(nn, 1)
    if down:
        notes = notes[::-1]
    for i, nn in enumerate(notes):
        b.add(koto(hz(nn), 1.6, sub(r), 1.8, 0.55, 0.8) * g * (0.75 + 0.25 * i / max(1, len(notes) - 1)),
              t0 + i * gap, p=p - 0.4 + 0.8 * i / max(1, len(notes) - 1))


def kane_pattern(b: Bus, r, t0: float, beats: int, g: float = 0.15, beat: float = BEAT):
    """Chan-chiki: open on the beat, damped on the offbeat."""
    for i in range(beats * 2):
        b.add(kane(sub(r), KANE_F, open_=(i % 2 == 0), hit=0.85 if i % 2 == 0 else 0.55) * g, t0 + i * beat / 2, p=0.35)


def drum_groove(b: Bus, r, t0: float, bars: int, density: int = 1, fill_last: bool = False, g: float = 1.0,
                odaiko_g: float = 1.0, beat: float = BEAT):
    bar = 4 * beat
    for k in range(bars):
        tb = t0 + k * bar
        b.add(odaiko(sub(r), 0.9) * 0.9 * odaiko_g * g, tb)
        b.add(odaiko(sub(r), 0.55) * 0.5 * odaiko_g * g, tb + 1.5 * beat)
        b.add(odaiko(sub(r), 0.85) * 0.8 * odaiko_g * g, tb + 2 * beat)
        b.add(chu(sub(r), 0.9) * 0.62 * g, tb + beat, p=-0.15)
        b.add(chu(sub(r), 1.0) * 0.68 * g, tb + 3 * beat, p=-0.15)
        b.add(ka(sub(r)) * 0.3 * g, tb + 3.5 * beat, p=-0.25)
        steps = 16 if density >= 2 else 8
        for i in range(steps):
            acc = 1.0 if i % (steps // 4) == 0 else 0.55
            b.add(shime(sub(r), acc) * 0.3 * g, tb + i * bar / steps, p=0.25)
        if fill_last and k == bars - 1:
            for j, at in enumerate((2.5, 2.75, 3.0, 3.25, 3.5, 3.75)):
                b.add(chu(sub(r), 0.8 + 0.04 * j, hz(FILL[j])) * 0.6 * g, tb + at * beat, p=-0.3 + 0.12 * j)


def cheer(b: Bus, r, t0: float, dur: float, level: float, voices: int, claps: float = 0.0, whistles: int = 0,
          rise: float = 0.15):
    pts = [(0, 0.15), (rise, 1.0), (dur * 0.55, 0.85), (dur, 0.0)]
    b.add(crowd(sub(r), dur, pts, voices=voices, claps=claps, whistles=whistles, roar=0.5) * level, t0)


def impact(b: Bus, r, stage: int):
    """The banner board slamming down at the top of every tier fanfare, harder
    each tier: the big drum, the heavy wooden board, cymbals, the hand gong,
    grit off the clay. This IS the plaque's slam - it used to be a separate
    file played on the same frame, and two impacts on one frame summed past
    0 dBTP (measured 2026-11-19), so soundBigWinBlast is now silent."""
    b.add(odaiko(sub(r), 1.2, hz('A1')) * (0.85 + 0.05 * stage), 0)
    b.add(wood_block(sub(r), 175, 0.35) * (0.4 + 0.07 * stage), 0.0)
    b.add(palm_slap(sub(r), 1.2) * (0.18 + 0.04 * stage), 0.001, p=-0.1)
    b.add(kane(sub(r), KANE_F, True, 1.0) * (0.22 + 0.03 * stage), 0.002, p=0.3)
    b.add(hachi(sub(r), 2.4) * (0.22 + 0.06 * stage), 0, p=-0.25)
    b.add(hp(clay_stomp(sub(r), 1.3), 300) * (0.12 + 0.03 * stage), 0.002)
    if stage >= 2:
        b.add(odaiko(sub(r), 1.0, hz('G1')) * 0.5, 0.004, p=0.15)


def finish_band(b: Bus, room: str = 'arena', wet: float = 0.2, glue: float = -16) -> np.ndarray:
    y = compress(b.out(), glue, 2.0, 0.008, 0.18)
    return verb(y, room, wet)


# ═══════════════════════════════════════════════════════════════════════════
#  INTERFACE
# ═══════════════════════════════════════════════════════════════════════════

def _btn(r, k):
    """A hinoki block tapped with a wooden pin, and the paper it sits on."""
    b = B(0.4)
    b.add(wood_block(r, [640, 590, 700][k], 0.12) * 0.9, 0)
    b.add(click(r, [3400, 3100, 3700][k], 7, 0.01) * 0.4, 0.0, p=0.1)
    b.add(paper(r, 0.06) * 0.15, 0.004, p=-0.2)
    return verb(b.out(), 'booth', 0.14)


for _k, _n in enumerate(('btn', 'btn_b', 'btn_c')):
    cue(_n, -23.0)(lambda r, k=_k: _btn(r, k))


def _spin(r, k):
    """The gyoji's fan sweeps down - HAKKEYOI: the swish, the shime-daiko's
    'tsu-ku' and a soft drum under it."""
    b = B(1.0)
    b.add(fan_swish(r, 0.26, 800, 4300 + 200 * k) * 0.9, 0, p=-0.2)
    b.add(shime(r, 0.7) * 0.55, 0.16, p=0.2)
    b.add(shime(r, 1.0) * 0.75, 0.24, p=0.2)
    b.add(taiko(r, hz(['A2', 'B2', 'D3'][k]), 0.55, 0.6, 0.15, 0.4, 0.2) * 0.55, 0.24)
    b.add(kane(r, KANE_F, False, 0.6) * 0.18, 0.245, p=0.35)
    return verb(b.out(), 'room', 0.14)


for _k, _n in enumerate(('spin', 'spin_b', 'spin_c')):
    cue(_n, -19.0)(lambda r, k=_k: _spin(r, k))


@cue('buy_open', -17.0)
def buy_open(r):
    """Buy Bonus pressed: the shoji to the stable slides open, the latch
    knocks, the shrine bell answers."""
    b = B(2.2)
    n = n_of(0.34)
    b.add(door_rumble(r, 0.34, 220) * np.sin(np.pi * t_of(n) / 0.34) * 0.5, 0, p=-0.2)
    b.add(wood_block(r, 430, 0.12) * 0.7, 0.33)
    b.add(click(r, 1800, 4, 0.02) * 0.5, 0.33, p=0.1)
    b.add(rin(hz('E6'), 1.6, r) * 0.32, 0.36, p=0.15)
    b.add(suzu(r, 0.6, 50, shape=lambda u: 1 - u) * 0.06, 0.36, p=-0.2)
    return verb(b.out(), 'room', 0.18)


@cue('buy_pick', -21.0)
def buy_pick(r):
    """A bout card picked from the board: the fan flicks, a wooden tag clicks."""
    b = B(0.8)
    b.add(fan_swish(r, 0.14, 1800, 5200) * 0.6, 0, p=-0.2)
    b.add(wood_block(r, 760, 0.1) * 0.7, 0.11)
    b.add(paper(r, 0.08) * 0.25, 0.11, p=0.2)
    b.add(rin(hz('B6'), 0.6, r) * 0.1, 0.12, p=0.25)
    return verb(b.out(), 'booth', 0.15)


@cue('buy_confirm', -15.5, tail=0.2)
def buy_confirm(r):
    """Confirming a purchase: the yobidashi's clappers - CHON, CHON - and the
    big drum calls the bout; the hall answers."""
    b = B(2.6)
    b.add(hyoshigi(r, 2350, 1.0) * 0.8, 0.0, p=-0.1)
    b.add(hyoshigi(r, 2350, 1.0) * 0.85, 0.24, p=0.1)
    b.add(fan_swish(r, 0.5, 300, 2600) * 0.4, 0.3)
    b.add(odaiko(r, 1.1, hz('A1')) * 0.9, 0.62)
    b.add(kane(r, KANE_F, True, 1.0) * 0.25, 0.622, p=0.3)
    b.add(hachi(r, 1.6) * 0.18, 0.62, p=-0.3)
    cheer(b, r, 0.6, 1.6, 0.35, 10, 0, 0, 0.12)
    return verb(b.out(), 'arena', 0.2)


# ═══════════════════════════════════════════════════════════════════════════
#  REELS
# ═══════════════════════════════════════════════════════════════════════════

REEL_BODY = ['E2', 'G2', 'A2', 'B2', 'D3']
REEL_TONE = ['E4', 'G4', 'A4', 'B4', 'D5']


def _reel_stop(r, k):
    """A reel lands like a drum stroke: the bachi on the rim, a chu-daiko
    tuned to the reel (E G A B D, climbing), a short koto note that names the
    pitch, and from reel 4 the big drum underneath. Each reel sits where it
    is on screen, left to right."""
    # A tight stroke, not a ringing drum: reels stop ~100 ms apart, and a body
    # still at half strength when the next reel hits summed two stops past
    # 0 dBTP (measured 2026-11-19). The drum is damped (tau 70-90 ms) and the
    # weight toward reel 5 comes from a second, damped low stroke.
    b = B(0.6)
    p = -0.28 + 0.14 * k
    w = 0.78 + 0.07 * k
    b.add(ka(r, 1050 + 60 * k) * 0.8, 0.0, p=p)
    b.add(taiko(r, hz(REEL_BODY[k]), 0.4, 1.0, 0.07 + 0.005 * k, 0.6, 0.1) * 0.6 * w, 0.0, p=p * 0.5)
    b.add(koto(hz(REEL_TONE[k]), 0.4, r, 0.7, 0.55, 0.9, mute=0.16) * 0.45, 0.002, p=p)
    if k >= 3:
        b.add(taiko(r, hz('A1'), 0.45, 0.7 + 0.2 * (k - 3), 0.09, 0.3, 0.2) * (0.22 + 0.13 * (k - 3)), 0.0)
    return verb(b.out(), 'booth', 0.14)


for _k, _n in enumerate(('reel_stop', 'reel_stop_b', 'reel_stop_c', 'reel_stop_d', 'reel_stop_e')):
    # high-passed at 70 Hz: below that a reel stop only adds peak (it sums with
    # the landing that follows ~76 ms later), not anything a speaker plays
    cue(_n, [-19.7, -19.4, -19.1, -18.8, -18.3][_k], ceiling=BOARD_TP, blend=True, hp_f=70)(lambda r, k=_k: _reel_stop(r, k))


@cue('reel_tension', -20.0, loop=True)
def reel_tension(r):
    """Anticipation loop, 2 bars (3.6 s) circular: the shime-daiko rolls in
    32nds with a swell every half bar, the big drum beats like a heart, the
    shakuhachi holds E then D with a breath that never quite settles."""
    L = 2 * BAR
    b = Bus(L, circular=True)
    stp = BEAT / 8
    for i in range(int(round(L / stp))):
        u = (i % 16) / 16
        b.add(shime(sub(r), 0.45 + 0.4 * u) * (0.18 + 0.2 * u), i * stp, p=0.25 if i % 2 else 0.1)
    for beat in range(8):
        b.add(odaiko(sub(r), 0.55, hz('G1')) * 0.55, beat * BEAT)
        b.add(odaiko(sub(r), 0.35, hz('G1')) * 0.3, beat * BEAT + 0.17)
    for i in range(8):
        b.add(kane(sub(r), KANE_F, False, 0.5) * 0.06, i * BEAT + BEAT / 2, p=0.4)
    sh = shakuhachi([(0, 4, 'E5'), (4, 4, 'D5')], BEAT, sub(r), breath=0.7, extra=0.4)
    b.add(sh * 0.28, 0.0, p=-0.25)
    return verb(b.out(), 'room', 0.2, circular=True)


# ═══════════════════════════════════════════════════════════════════════════
#  SYMBOL LANDINGS
# ═══════════════════════════════════════════════════════════════════════════

@cue('rikishi_land', -20.0, ceiling=BOARD_TP, blend=True, tail=0.1, hp_f=40)
def rikishi_land(r):
    """A Rikishi (Wild) lands: a foot slammed into the clay, the slap of the
    mawashi, the big drum and the hand gong, the hall catching it."""
    b = B(1.8)
    # The reel's own stop is a drum stroke on the same frame, so the
    # Rikishi's weight arrives 30 ms behind it - a flam, not two downbeats
    # summed into one peak.
    b.add(palm_slap(r, 1.0) * 0.9, 0.012, p=0.1)
    b.add(clay_stomp(r, 1.0) * 0.9, 0.03)
    b.add(taiko(r, hz('A1'), 1.1, 1.0, 0.35, 0.35, 0.4) * 0.5, 0.03)
    b.add(kane(r, KANE_F, True, 0.9) * 0.3, 0.02, p=0.3)
    return verb(b.out(), 'room', 0.16)


def _medal_land(r, k):
    """A Prize Medallion set down on the ring: a soft thud in the clay, the
    bronze rings, a few grains jump."""
    b = B(1.2)
    # (the reel's own stop is the thud; this is the bronze and the grit)
    b.add(medallion(hz(['B5', 'A5', 'E6'][k]), 0.9, r) * 0.42, 0.012, p=[-0.2, 0.0, 0.2][k])
    b.add(lp(r.standard_normal(n_of(0.05)), 900) * np.exp(-tt(0.05) / 0.008) * 0.15, 0.012)
    b.add(bp(r.standard_normal(n_of(0.12)), 3000, 9000) * np.exp(-tt(0.12) / 0.03) * 0.08, 0.01, p=0.3)
    return verb(b.out(), 'room', 0.15)


for _k, _n in enumerate(('medal_land', 'medal_land_b', 'medal_land_c')):
    cue(_n, -20.0, ceiling=BOARD_TP, blend=True)(lambda r, k=_k: _medal_land(r, k))


SCATTER_NOTES = [['E5'], ['G5', 'D6'], ['A5', 'E6'], ['B5', 'E6', 'B6'], ['E6', 'B6', 'E7']]


def _scatter(r, k):
    """A torii (Scatter) lands - the shrine answers. Each one rings higher
    (E G A B E) and fuller: the rin bowl and the suzu rope from the first, a
    second bell and the clappers from the second, the drums from the third,
    the crowd starting to murmur from the fourth, the gong and a full cheer
    on the fifth. Longer every time."""
    b = B(4.5)
    notes = SCATTER_NOTES[k]
    f = hz(notes[0])
    b.add(rin(f, 1.8 + 0.4 * k, r, 1.2) * 0.8, 0.0, p=-0.1)
    b.add(strike(r, 0.004, 2500, 12000) * 0.4, 0)
    b.add(wood_block(r, 880, 0.1) * 0.3, 0.008, p=0.15)
    b.add(suzu(r, 0.5 + 0.25 * k, 40 + 25 * k, shape=lambda u: (1 - u) ** 1.5) * (0.06 + 0.015 * k), 0.0, p=0.3)
    for i, nn in enumerate(notes[1:]):
        b.add(rin(hz(nn), 1.6 + 0.3 * k, r) * (0.4 if i == 0 else 0.28), 0.07 + 0.07 * i, p=0.3 if i == 0 else -0.35)
    if k >= 1:
        b.add(hyoshigi(r, 2350, 0.8) * (0.25 + 0.05 * k), 0.015, p=-0.2)
    if k >= 2:
        b.add(chu(r, 0.9, hz('B2')) * (0.35 + 0.08 * k), 0.035)
        b.add(odaiko(r, 0.7 + 0.1 * k, hz('A1')) * (0.25 + 0.1 * k), 0.035)
    if k >= 3:
        b.add(hyoshigi(r, 2350, 1.0) * 0.3, 0.2, p=0.2)
        cheer(b, r, 0.12, 1.4 + 0.5 * (k - 3), 0.12 + 0.12 * (k - 3), 10 + 10 * (k - 3), 10 * (k - 3), 0, 0.3)
    if k == 4:
        b.add(dora(r, hz('E2'), 3.0) * 0.28, 0.035)
        b.add(hachi(r, 2.0) * 0.15, 0.02, p=0.3)
        for i, nn in enumerate(('E6', 'G6', 'B6', 'E7')):
            b.add(rin(hz(nn), 1.2, r) * 0.1, 0.2 + 0.06 * i, p=-0.4 + 0.27 * i)
    return verb(b.out(), 'arena' if k >= 3 else 'room', 0.16 + 0.03 * k)


for _k in range(5):
    cue(f'scatter_{_k + 1}', [-17.5, -16.5, -15.2, -14.2, -13.2][_k], ceiling=BOARD_TP, tail=0.15)(lambda r, k=_k: _scatter(r, k))


# ═══════════════════════════════════════════════════════════════════════════
#  WINS (the ladder: small < mid < big < super < mega < epic < max, in length
#  AND level - measure_sumo_audio.py fails the run otherwise)
# ═══════════════════════════════════════════════════════════════════════════

@cue('win_small', -17.5, tail=0.15)
def win_small(r):
    """Every paying spin: a quick shamisen lick up E-G-B, the hand gong and a
    high koto note on top."""
    b = B(2.0)
    sham_line(b, r, 0, [(0, 0.5, 'E5'), (0.5, 0.5, 'G5'), (1.0, 1.5, 'B5')], g=0.55)
    b.add(kane(r, KANE_F, True, 0.8) * 0.2, 0.45, p=0.3)
    b.add(koto(hz('E6'), 1.2, r, 1.4, 0.6) * 0.25, 0.47, p=0.4)
    b.add(suzu(r, 0.4, 40, shape=lambda u: 1 - u) * 0.04, 0.45, p=-0.3)
    return verb(b.out(), 'room', 0.18)


@cue('win_mid', -16.5, fmt='m4a', tail=0.2)
def win_mid(r):
    """A medium win: the koto runs up, the shamisen strikes G, the drums
    answer 'doko-DON', the clappers, medallions tumbling."""
    b = B(3.2)
    koto_gliss(b, r, 0, 'E4', 'E6', 0.028, 0.28)
    b.add(chu(r, 0.8) * 0.5, 0.25, p=-0.2)
    b.add(chu(r, 0.85) * 0.5, 0.36, p=-0.1)
    tl = 0.47
    b.add(odaiko(r, 1.0, hz('A1')) * 0.75, tl)
    strum(b, r, tl, ['G3', 'D4', 'G4'], 0.6)
    b.add(hyoshigi(r, 2350, 0.9) * 0.35, tl, p=0.2)
    b.add(kane(r, KANE_F, True, 1.0) * 0.2, tl + 0.002, p=0.3)
    sham_line(b, r, tl + BEAT, [(0, 0.5, 'B4'), (0.5, 0.5, 'D5'), (1, 1.5, 'G5')], g=0.4)
    for i in range(10):
        b.add(medallion(hz(['G6', 'A6', 'B6', 'D7', 'E7'][i % 5]), 0.4, r, 0.7) * 0.08 * (1 - i / 14),
              tl + 0.1 + i * 0.07 + r.uniform(0, 0.03), p=r.uniform(-0.7, 0.7))
    return verb(b.out(), 'room', 0.2)


def fanfare_big(r):
    """BIG (1.8 s count): DON - doko - DON, the shamisen climbing E-G-B into a
    G chord on beat 4, a koto run, a small cheer. Top G5."""
    b = B(4.0)
    impact(b, r, 0)
    strum(b, r, 0, ['E3', 'B3', 'E4'], 0.55)
    b.add(chu(r, 0.8) * 0.55, 1.5 * BEAT, p=-0.2)
    b.add(chu(r, 0.85) * 0.55, 1.75 * BEAT, p=-0.1)
    b.add(odaiko(r, 0.9) * 0.75, 2 * BEAT)
    sham_line(b, r, 0, [(0.5, 0.5, 'E4'), (1, 0.5, 'G4'), (1.5, 0.5, 'B4'), (2, 0.5, 'D5'), (2.5, 0.5, 'E5')], 0.42)
    tl = 3 * BEAT
    b.add(odaiko(r, 1.1, hz('A1')) * 0.95, tl)
    b.add(kane(r, KANE_F, True) * 0.22, tl, p=0.3)
    b.add(hachi(r) * 0.25, tl, p=-0.3)
    strum(b, r, tl, ['G3', 'D4', 'G4'], 0.75, dur=1.6)
    b.add(bass_koto(hz('G1'), 1.5, r) * 0.45, tl)
    koto_gliss(b, r, tl - 0.2, 'G4', 'G5', 0.03, 0.26)
    cheer(b, r, 0.2, 2.6, 0.22, 12, 15, 0, 0.3)
    return finish_band(b, 'arena', 0.2)


def _two_bar(r, mega: bool):
    """SUPER / MEGA (3.6 s count = 2 bars): the festival band, E then D, the
    shamisen riff, the G landing on the third downbeat. MEGA is the same
    length played bigger and rings longer: the riff doubled an octave down,
    16ths on the shime, the shakuhachi soaring over it, a second big drum, the
    gong, the crowd on its feet. Top D6 / G6."""
    b = B(7.0)
    impact(b, r, 2 if mega else 1)
    drum_groove(b, r, 0, 2, 2 if mega else 1, fill_last=True, odaiko_g=1.15 if mega else 1.0)
    kane_pattern(b, r, 0, 8, 0.13 if mega else 0.11)
    mel = [(0, .5, 'E5'), (.5, .5, 'D5'), (1, .5, 'B4'), (1.5, .5, 'A4'), (2, .5, 'B4'), (2.5, .5, 'D5'), (3, 1, 'E5'),
           (4, .5, 'G5'), (4.5, .5, 'E5'), (5, .5, 'D5'), (5.5, .5, 'E5'), (6, .5, 'G5'), (6.5, .5, 'A5'), (7, 1, 'B5')]
    sham_line(b, r, 0, mel, 0.4)
    if mega:
        sham_line(b, r, 0, [(s, d, step(nn, -5)) for s, d, nn in mel], 0.28, p=0.3)
        b.add(shakuhachi([(0, 2, 'B5'), (2, 2, 'A5'), (4, 2, 'D6'), (6, 2, 'E6')], BEAT, sub(r), 0.45) * 0.5, 0, p=0.2)
    b.add(bass_koto(hz('E1'), 2 * BEAT * 2, r, 2.0) * 0.4, 0)
    b.add(bass_koto(hz('D2'), 2 * BEAT * 2, r, 2.0) * 0.4, BAR)
    tl = 2 * BAR
    b.add(odaiko(r, 1.2, hz('A1')) * 1.0, tl)
    if mega:
        b.add(odaiko(r, 1.1, hz('G1')) * 0.7, tl + 0.006)
        b.add(dora(r, hz('G2'), 4.0) * 0.32, tl)
    b.add(kane(r, KANE_F, True) * 0.24, tl, p=0.3)
    b.add(hachi(r) * 0.3, tl, p=-0.3)
    strum(b, r, tl, ['G3', 'D4', 'G4'], 0.8, dur=1.8)
    b.add(bass_koto(hz('G1'), 2.0, r) * 0.5, tl)
    koto_gliss(b, r, tl - 0.25, 'G4', 'G6' if mega else 'D6', 0.026, 0.28)
    for i, nn in enumerate(['G5', 'B5', 'D6'] + (['G6'] if mega else [])):
        b.add(rin(hz(nn), 2.0 + (1.2 if mega else 0), r) * 0.12, tl + 0.05 + 0.05 * i, p=-0.4 + 0.25 * i)
    if mega:
        cheer(b, r, 0.3, 5.6, 0.42, 30, 40, 1, 0.5)
    else:
        cheer(b, r, 0.3, 4.4, 0.3, 20, 20, 0, 0.5)
    return finish_band(b, 'arena', 0.22)


def fanfare_epic(r):
    """EPIC (7 s = 4 bars): E - G - A - D, the shakuhachi climbing over the
    shamisen, the shime doubling into 16ths from bar 3, a drum roll into the G
    landing, gong, bells, the hall roaring. Top E6 -> G6."""
    b = B(12.0)
    impact(b, r, 3)
    centres = ['E', 'G', 'A', 'D']
    for k, c in enumerate(centres):
        t0 = k * BAR
        drum_groove(b, r, t0, 1, 2 if k >= 2 else 1, fill_last=(k == 3))
        b.add(bass_koto(hz(f'{c}1' if c in ('E', 'G', 'A') else 'D2'), BAR, r, 2.0) * 0.42, t0)
        b.add(koto(hz(f'{c}4'), 1.2, r) * 0.2, t0 + 0.02, p=0.35)
    kane_pattern(b, r, 0, 16, 0.12)
    sham = [(0, .5, 'E4'), (.5, .5, 'B4'), (1, .5, 'E5'), (1.5, .5, 'D5'), (2, .5, 'B4'), (2.5, .5, 'A4'), (3, 1, 'B4'),
            (4, .5, 'G4'), (4.5, .5, 'D5'), (5, .5, 'G5'), (5.5, .5, 'E5'), (6, .5, 'D5'), (6.5, .5, 'B4'), (7, 1, 'D5'),
            (8, .5, 'A4'), (8.5, .5, 'E5'), (9, .5, 'A5'), (9.5, .5, 'G5'), (10, .5, 'E5'), (10.5, .5, 'D5'), (11, 1, 'E5'),
            (12, .5, 'D5'), (12.5, .5, 'A5'), (13, .5, 'D6'), (13.5, .5, 'B5'), (14, .5, 'A5'), (14.5, .5, 'B5'), (15, 1, 'D6')]
    sham_line(b, r, 0, sham, 0.36)
    sh = [(0, 3, 'E5'), (3, 1, 'G5'), (4, 4, 'A5'), (8, 3, 'B5'), (11, 1, 'A5'), (12, 2, 'D6'), (14, 2, 'E6')]
    b.add(shakuhachi(sh, BEAT, sub(r), 0.45) * 0.55, 0, p=0.2)
    for k in (1, 2):
        koto_gliss(b, r, k * BAR - 0.2, step('E4', k), step('E5', k), 0.03, 0.18)
    tl = 4 * BAR
    b.add(odaiko(r, 1.3, hz('G1')) * 1.0, tl)
    b.add(odaiko(r, 1.1, hz('G1')) * 0.75, tl + 0.006)
    b.add(dora(r, hz('G2'), 5.0) * 0.4, tl)
    b.add(hachi(r, 3.0) * 0.32, tl, p=0.3)
    b.add(hachi(r, 3.0) * 0.25, tl, p=-0.3)
    b.add(kane(r, KANE_F, True) * 0.25, tl, p=0.3)
    strum(b, r, tl, ['G3', 'D4', 'G4'], 0.85, dur=2.2)
    b.add(bass_koto(hz('G1'), 2.6, r, 2.6) * 0.55, tl)
    b.add(shakuhachi([(0, 4, 'G5')], BEAT, sub(r), 0.4) * 0.45, tl, p=0.2)
    koto_gliss(b, r, tl - 0.3, 'G4', 'G6', 0.024, 0.3)
    for i, nn in enumerate(['G5', 'B5', 'D6', 'G6']):
        b.add(rin(hz(nn), 3.0, r) * 0.13, tl + 0.05 + 0.06 * i, p=-0.4 + 0.27 * i)
    b.add(sho([hz('G4'), hz('B4'), hz('D5'), hz('E5')], 3.4, sub(r), 0.4, 1.4) * 0.3, tl, p=-0.2)
    cheer(b, r, 0.4, 9.6, 0.45, 45, 60, 3, 0.55)
    return finish_band(b, 'arena', 0.24)


def fanfare_max(r):
    """MAX (9 s = 5 bars): the whole festival - drums in 16ths throughout, the
    shakuhachi climbing to the top of its range, a drum roll through bar 4,
    then the G landing held: two big drums, gong, the temple bell, every
    rin, the koto running the full instrument, the arena on its feet. Top B6."""
    b = B(14.0)
    impact(b, r, 4)
    b.add(dora(r, hz('E2'), 4.0) * 0.3, 0)
    centres = ['E', 'G', 'A', 'B']
    for k, c in enumerate(centres):
        t0 = k * BAR
        drum_groove(b, r, t0, 1, 2, fill_last=False, odaiko_g=1.1)
        b.add(bass_koto(hz(f'{c}1'), BAR, r, 2.0) * 0.45, t0)
        koto_gliss(b, r, t0 - 0.15, step('E4', k), step('E5', k + 1), 0.026, 0.16)
    for i in range(16):  # the roll into the landing
        b.add(chu(sub(r), 0.6 + 0.03 * i, hz('B2')) * (0.25 + 0.03 * i), 3 * BAR + 2 * BEAT + i * BEAT / 8, p=-0.3 + 0.04 * i)
    kane_pattern(b, r, 0, 16, 0.13)
    sham = [(0, .5, 'E5'), (.5, .5, 'B4'), (1, .5, 'E5'), (1.5, .5, 'G5'), (2, .5, 'E5'), (2.5, .5, 'D5'), (3, 1, 'B4'),
            (4, .5, 'G5'), (4.5, .5, 'D5'), (5, .5, 'G5'), (5.5, .5, 'A5'), (6, .5, 'G5'), (6.5, .5, 'E5'), (7, 1, 'D5'),
            (8, .5, 'A5'), (8.5, .5, 'E5'), (9, .5, 'A5'), (9.5, .5, 'B5'), (10, .5, 'A5'), (10.5, .5, 'G5'), (11, 1, 'E5'),
            (12, .5, 'B5'), (12.5, .5, 'E5'), (13, .5, 'B5'), (13.5, .5, 'D6'), (14, .5, 'B5'), (14.5, .5, 'A5'), (15, 1, 'B5')]
    sham_line(b, r, 0, sham, 0.34)
    sham_line(b, r, 0, [(s, d, step(nn, -5)) for s, d, nn in sham], 0.24, p=0.3)
    sh = [(0, 2, 'E5'), (2, 2, 'G5'), (4, 2, 'A5'), (6, 2, 'B5'), (8, 3, 'D6'), (11, 1, 'B5'), (12, 2, 'D6'), (14, 2, 'E6')]
    b.add(shakuhachi(sh, BEAT, sub(r), 0.45) * 0.58, 0, p=0.2)
    tl = 4 * BAR
    b.add(odaiko(r, 1.3, hz('G1')) * 1.0, tl)
    b.add(odaiko(r, 1.2, hz('G1')) * 0.8, tl + 0.006)
    b.add(dora(r, hz('G2'), 6.0) * 0.45, tl)
    b.add(bonsho(hz('G2'), 6.0, r) * 0.35, tl + 0.01)
    b.add(hachi(r, 3.2) * 0.34, tl, p=0.3)
    b.add(hachi(r, 3.2) * 0.3, tl, p=-0.3)
    b.add(kane(r, KANE_F, True) * 0.26, tl, p=0.3)
    strum(b, r, tl, ['G3', 'D4', 'G4'], 0.85, dur=2.6)
    strum(b, r, tl + 0.9, ['G4', 'D5', 'G5'], 0.6, dur=2.0, p=0.3)
    b.add(bass_koto(hz('G1'), 3.2, r, 3.0) * 0.6, tl)
    b.add(shakuhachi([(0, 5, 'G6')], BEAT, sub(r), 0.4) * 0.42, tl, p=0.2)
    koto_gliss(b, r, tl - 0.35, 'G3', 'B6', 0.022, 0.3)
    for i, nn in enumerate(['G5', 'B5', 'D6', 'G6', 'B6']):
        b.add(rin(hz(nn), 3.6, r) * 0.13, tl + 0.05 + 0.07 * i, p=-0.4 + 0.2 * i)
    b.add(sho([hz('G4'), hz('B4'), hz('D5'), hz('E5'), hz('A5')], 4.2, sub(r), 0.4, 1.6) * 0.32, tl, p=-0.2)
    cheer(b, r, 0.2, 12.0, 0.5, 60, 90, 5, 0.6)
    return finish_band(b, 'arena', 0.25)


cue('win_big', -15.4, fmt='m4a', ceiling=FANFARE_TP, tail=0.3)(fanfare_big)
cue('win_super', -14.4, fmt='m4a', ceiling=FANFARE_TP, tail=0.3)(lambda r: _two_bar(r, False))
cue('win_mega', -13.5, fmt='m4a', ceiling=FANFARE_TP, tail=0.4)(lambda r: _two_bar(r, True))
cue('win_epic', -12.6, fmt='m4a', ceiling=FANFARE_TP, tail=0.4)(fanfare_epic)
cue('win_max', -11.6, fmt='m4a', ceiling=FANFARE_TP, tail=0.5)(fanfare_max)


@cue('win_cap', -12.5, fmt='m4a', ceiling=FANFARE_TP, tail=0.4)
def win_cap(r):
    """10,000x reached: the yokozuna's ring-entering - clappers, a D to G
    cadence, the temple bell, gong, the arena."""
    b = B(6.0)
    b.add(hyoshigi(r, 2350, 1.0) * 0.6, 0.0, p=-0.1)
    b.add(hyoshigi(r, 2350, 1.0) * 0.6, 0.2, p=0.1)
    strum(b, r, 0.2, ['D3', 'A3', 'D4'], 0.6)
    for i in range(6):
        b.add(chu(sub(r), 0.6 + 0.08 * i, hz(FILL[i])) * (0.3 + 0.06 * i), 0.3 + i * 0.045, p=-0.2 + 0.08 * i)
    tl = 0.6
    b.add(odaiko(r, 1.3, hz('G1')) * 1.0, tl)
    b.add(odaiko(r, 1.2, hz('G1')) * 0.8, tl + 0.006)
    b.add(dora(r, hz('G2'), 5.0) * 0.45, tl)
    b.add(bonsho(hz('G2'), 5.0, r) * 0.4, tl + 0.01)
    b.add(hachi(r, 3.0) * 0.32, tl, p=0.3)
    strum(b, r, tl, ['G3', 'D4', 'G4'], 0.85, dur=2.4)
    b.add(bass_koto(hz('G1'), 2.6, r, 2.6) * 0.55, tl)
    koto_gliss(b, r, tl - 0.25, 'G4', 'G6', 0.024, 0.3)
    for i, nn in enumerate(['G5', 'D6', 'G6', 'B6']):
        b.add(rin(hz(nn), 3.0, r) * 0.14, tl + 0.05 + 0.06 * i, p=-0.4 + 0.27 * i)
    cheer(b, r, 0.5, 5.0, 0.45, 40, 70, 3, 0.4)
    return finish_band(b, 'arena', 0.26)


@cue('count_bed', -24.0, loop=True)
def count_bed(r):
    """The count-up bed, 7 bars (12.6 s) circular: the shime-daiko ticking
    16ths with drifting accents, damped hand-gong offbeats, medallion clinks
    scattered over D E G A B, the hall murmuring under it. No attack and
    nothing on a cycle shorter than the loop, so inside the longest count
    (MAX, 9 s) nothing audibly repeats."""
    L = 28 * BEAT
    b = Bus(L, circular=True)
    steps = int(round(L / (BEAT / 4)))
    for i in range(steps):
        acc = 0.45 + 0.3 * (i % 4 == 0) + 0.2 * r.random()
        b.add(shime(sub(r), acc) * 0.22 * acc, i * BEAT / 4 + r.normal(0, 0.003), p=r.uniform(-0.2, 0.3))
        if i % 4 == 2:
            b.add(kane(sub(r), KANE_F, False, 0.5) * 0.05, i * BEAT / 4, p=0.4)
    pool = ['G6', 'A6', 'B6', 'D7', 'E7']
    tpos = 0.0
    while True:
        tpos += r.exponential(1 / 4.0)
        if tpos >= L:
            break
        b.add(medallion(hz(pool[r.integers(len(pool))]), 0.4, sub(r), 0.6) * r.uniform(0.05, 0.13), tpos,
              p=r.uniform(-0.85, 0.85))
    murmur = crowd(sub(r), L + 1.5, [(0, 0.5), (L + 1.5, 0.5)], voices=34, claps=0, whistles=0, roar=0.9)
    b.add(circularize(murmur, n_of(L), n_of(1.5)) * 0.18, 0)
    return verb(b.out(), 'room', 0.16, circular=True)


def circularize(x: np.ndarray, n: int, k: int) -> np.ndarray:
    """Make a continuous texture (noise, a murmur) loop: x is n + k long; the
    k samples past the loop point are cross-faded (equal power) over the first
    k, so out[n-1] -> out[0] is the same step as x[n-1] -> x[n]."""
    out = x[:, :n].copy()
    w = np.linspace(0, 1, k)
    out[:, :k] = x[:, :k] * np.sqrt(w) + x[:, n:n + k] * np.sqrt(1 - w)
    return out


@cue('kensho_panel', -15.5, tail=0.25)
def kensho_panel(r):
    """The free-game total: the prize banners paraded - clappers, the hand
    gong, the envelopes of prize money handed over on the gunbai, medallions
    showering, the arena cheering."""
    b = B(3.2)
    b.add(hyoshigi(r, 2350, 1.0) * 0.6, 0.0)
    b.add(hyoshigi(r, 2350, 1.0) * 0.6, 0.18)
    b.add(odaiko(r, 1.0, hz('A1')) * 0.7, 0.36)
    b.add(kane(r, KANE_F, True) * 0.25, 0.362, p=0.3)
    b.add(fan_swish(r, 0.3, 700, 3800) * 0.4, 0.3, p=-0.2)
    b.add(paper(r, 0.2) * 0.3, 0.45, p=0.2)
    for i in range(14):
        b.add(medallion(hz(['G6', 'A6', 'B6', 'D7', 'E7'][r.integers(5)]), 0.4, sub(r), 0.7) * 0.09 * (1 - i / 18),
              0.42 + i * 0.06 + r.uniform(0, 0.03), p=r.uniform(-0.8, 0.8))
    cheer(b, r, 0.36, 2.6, 0.35, 22, 35, 1, 0.3)
    return verb(b.out(), 'arena', 0.2)


@cue('win_pop', -21.0)
def win_pop(r):
    """A winning card pops: a tsuzumi 'pon' tuned to E6 (Sound.svelte climbs
    it up the scale when cards pop in a run), a paper snap, a tiny bell."""
    b = B(0.5)
    n = n_of(0.3)
    t = t_of(n)
    f = hz('E6')
    pon = np.sin(2 * np.pi * phase_of(f * (1 + 0.35 * np.exp(-t / 0.008)))) * np.exp(-t / 0.07)
    pon += 0.3 * np.sin(2 * np.pi * phase_of(2 * f * (1 + 0.3 * np.exp(-t / 0.008)))) * np.exp(-t / 0.035)
    b.add(tailfade(pon, 0.4) * 0.8, 0)
    b.add(paper(r, 0.04) * 0.3, 0.0, p=0.2)
    b.add(click(r, 4200, 6, 0.008) * 0.35, 0)
    b.add(rin(hz('E7'), 0.4, r) * 0.08, 0.004, p=-0.2)
    return verb(b.out(), 'booth', 0.14)


# ═══════════════════════════════════════════════════════════════════════════
#  COLLECT (the Rikishi take the medallions)
# ═══════════════════════════════════════════════════════════════════════════

def _grab(r, k):
    """A Rikishi grips the mawashi: the cotton snaps taut, a palm slaps,
    the arm cuts the air."""
    b = B(0.9)
    n = n_of(0.12)
    t = t_of(n)
    tug = bp(r.standard_normal(n), 250, 2200) * np.exp(-t / 0.03) * (1 + 0.5 * np.sin(2 * np.pi * 45 * t))
    b.add(fan_swish(r, 0.18, 600, 2600 + 200 * k) * 0.45, 0.0, p=-0.3)
    b.add(tailfade(tug, 0.4) * 0.7, 0.07)
    b.add(palm_slap(r, 0.7) * 0.55, 0.09, p=0.1)
    return verb(b.out(), 'room', 0.15)


for _k, _n in enumerate(('grab', 'grab_b', 'grab_c')):
    cue(_n, -19.0)(lambda r, k=_k: _grab(r, k))


def _medal_in(r, k):
    """A medallion's value counted in, tuned to E6 (Sound.svelte climbs it up
    the scale): bronze on bronze, a little bell, a wooden tick."""
    b = B(0.8)
    b.add(medallion(hz('E6'), 0.5, r) * 0.65, 0, p=[-0.15, 0.0, 0.15][k])
    b.add(rin(hz('E7'), 0.5, r) * 0.18, 0.006, p=0.2)
    b.add(wood_block(r, 900 + 60 * k, 0.06) * 0.25, 0.0)
    return verb(b.out(), 'room', 0.15)


for _k, _n in enumerate(('medal_in', 'medal_in_b', 'medal_in_c')):
    cue(_n, -20.5)(lambda r, k=_k: _medal_in(r, k))


def _hanko(r, k):
    """The collected total sealed with a hanko on washi, and a small bell."""
    b = B(1.2)
    b.add(thump(r, 90 + 6 * k, 0.16, 0.035) * 0.9, 0)
    b.add(bp(r.standard_normal(n_of(0.08)), 700, 5000) * np.exp(-tt(0.08) / 0.012) * 0.6, 0.002)
    b.add(wood_block(r, 420 + 25 * k, 0.1) * 0.5, 0)
    b.add(paper(r, 0.1) * 0.3, 0.003, p=0.15)
    b.add(rin(hz(['E6', 'G6', 'D6'][k]), 1.0, r) * 0.22, 0.05, p=0.2)
    return verb(b.out(), 'room', 0.15)


for _k, _n in enumerate(('hanko', 'hanko_b', 'hanko_c')):
    cue(_n, -17.5)(lambda r, k=_k: _hanko(r, k))


# ═══════════════════════════════════════════════════════════════════════════
#  RIKISHI METER (free spins) AND THE DOSUKOI CUT-IN
# ═══════════════════════════════════════════════════════════════════════════

@cue('ladder_up', -15.5, tail=0.2)
def ladder_up(r):
    """The dohyo rises a row (tuned to E; Sound.svelte rings E, A, B for
    rungs 1-3): the timber groans upward, the koto runs up, the big drum and
    the gong-hand land it, the crowd goes 'ooh'."""
    b = B(2.8)
    n = n_of(0.5)
    t = t_of(n)
    groan = svf(r.standard_normal(n), 140 * (2.2 ** (t / 0.5)), 6.0, 'bp') * np.sin(np.pi * t / 0.5) ** 0.7
    b.add(groan * 0.9, 0.0, p=-0.2)
    koto_gliss(b, r, 0.05, 'E4', 'E6', 0.03, 0.26)
    tl = 0.38
    b.add(odaiko(r, 1.1, hz('A1')) * 0.85, tl)
    strum(b, r, tl, ['E3', 'B3', 'E4'], 0.7, dur=1.5)
    b.add(kane(r, KANE_F, True) * 0.22, tl, p=0.3)
    b.add(hyoshigi(r, 2350, 0.8) * 0.3, tl, p=-0.2)
    b.add(rin(hz('E6'), 1.8, r) * 0.2, tl + 0.04, p=0.2)
    cheer(b, r, tl, 1.8, 0.2, 14, 8, 0, 0.25)
    return verb(b.out(), 'arena', 0.2)


@cue('meter_rung', -17.0, tail=0.15)
def meter_rung(r):
    """A Rikishi-meter rung, just before the DOSUKOI cut-in (tuned to E;
    Sound.svelte rings E, A, B for rungs 1-3). Lighter than ladder_up, which
    is the dohyo itself rising: the clappers - CHON - a rin, one drum."""
    b = B(1.6)
    b.add(hyoshigi(r, 2350, 1.0) * 0.6, 0.0, p=-0.15)
    b.add(rin(hz('E6'), 1.4, r) * 0.45, 0.004, p=0.15)
    b.add(rin(hz('B6'), 1.0, r) * 0.18, 0.05, p=-0.25)
    b.add(chu(r, 0.9, hz('E3')) * 0.4, 0.0)
    b.add(kane(r, KANE_F, True, 0.8) * 0.12, 0.003, p=0.3)
    return verb(b.out(), 'room', 0.18)


@cue('rikishi_windup', -18.0)
def rikishi_windup(r):
    """250 ms before the DOSUKOI strike: the breath drawn in, the shime-daiko
    rushing, the arm drawing back through the air."""
    b = B(0.8)
    n = n_of(0.3)
    t = t_of(n)
    # everything is drawn in and STOPS ~20 ms before the strike: a breath of
    # silence makes the hit land bigger, and nothing of this sums into it
    gate = np.clip((0.23 - t) / 0.03, 0, 1)
    breath = svf(r.standard_normal(n), 900 + 1800 * t / 0.3, 1.4, 'bp') * (t / 0.3) ** 1.5 * gate
    b.add(fade(breath, 0.002, 0.03) * 0.45, 0, p=-0.15)
    for i in range(6):
        at = 0.2 * (1 - (1 - i / 6) ** 1.6)
        b.add(tailfade(shime(sub(r), 0.5 + 0.1 * i)[:n_of(0.23 - at)], 0.35) * (0.3 + 0.08 * i), at, p=0.25)
    b.add(whoosh(r, 0.23, 300, 2400, 1.1, peak=0.7) * 0.7, 0.0, p=0.1)
    return verb(b.out(), 'room', 0.15)


@cue('dosukoi_hit', -13.0, ceiling=-2.0, tail=0.25)
def dosukoi_hit(r):
    """DOSUKOI - the meter cut-in's palm strike: a huge open-hand slap, two
    big drums, the clay jumping, cymbals and the hand gong, the arena
    shouting back."""
    b = B(3.2)
    b.add(palm_slap(r, 1.6) * 1.0, 0)
    b.add(palm_slap(r, 1.2) * 0.5, 0.012, p=0.2)
    b.add(odaiko(r, 1.3, hz('G1')) * 0.95, 0)
    b.add(odaiko(r, 1.1, hz('B1')) * 0.6, 0.008)
    b.add(clay_stomp(r, 1.2) * 0.45, 0.0)
    b.add(hachi(r, 2.2) * 0.3, 0.0, p=0.3)
    b.add(kane(r, KANE_F, True) * 0.25, 0.004, p=-0.3)
    cheer(b, r, 0.02, 2.4, 0.4, 26, 20, 1, 0.1)
    return verb(b.out(), 'arena', 0.24)


@cue('fs_stamp', -15.0, tail=0.15)
def fs_stamp(r):
    """The free-spin count stamped onto the banzuke: a big seal on paper, the
    drum under it."""
    b = B(1.8)
    b.add(thump(r, 64, 0.4, 0.1, 1.5) * 1.0, 0)
    b.add(bp(r.standard_normal(n_of(0.1)), 600, 5000) * np.exp(-tt(0.1) / 0.015) * 0.8, 0.003)
    b.add(wood_block(r, 330, 0.12) * 0.6, 0.0)
    b.add(chu(r, 1.0, hz('A2')) * 0.6, 0.0)
    b.add(paper(r, 0.14) * 0.35, 0.004, p=0.2)
    b.add(kane(r, KANE_F, True, 0.8) * 0.15, 0.006, p=0.3)
    return verb(b.out(), 'room', 0.22)


def _tick(r, k):
    b = B(0.2)
    b.add(click(r, [3300, 3000, 3600][k], 12, 0.02) * 0.8, 0)
    b.add(wood_block(r, 1900 + 100 * k, 0.05) * 0.3, 0)
    return b.out()


for _k, _n in enumerate(('tick', 'tick_b', 'tick_c')):
    cue(_n, -27.0)(lambda r, k=_k: _tick(r, k))


# ═══════════════════════════════════════════════════════════════════════════
#  FREE-GAME TRIGGER AND TRANSITION
# ═══════════════════════════════════════════════════════════════════════════

@cue('drum_call', -14.0, fmt='m4a', tail=0.3)
def drum_call(r):
    """Three torii - the drum tower calls the tournament (the 3 s hold): the
    yobidashi's clappers speeding up, the drums rolling louder and denser,
    the shrine bells shaking, the arena rising with it; it crests just before
    the 3 s mark, where drum_call_hit lands."""
    b = B(4.0)
    tpos = 0.0
    i = 0
    while tpos < 2.75:
        b.add(hyoshigi(sub(r), 2350, 0.8 + 0.2 * tpos / 2.75) * (0.45 + 0.2 * tpos / 2.75), tpos, p=-0.1 if i % 2 else 0.1)
        tpos += 0.34 * (1 - tpos / 2.75) ** 1.4 + 0.045
        i += 1
    tpos = 0.0
    j = 0
    while tpos < 2.9:
        u = tpos / 2.9
        if j % 2 == 0:
            b.add(odaiko(sub(r), 0.6 + 0.5 * u, hz('A1')) * (0.35 + 0.5 * u), tpos)
        else:
            b.add(chu(sub(r), 0.6 + 0.4 * u, hz('B2')) * (0.25 + 0.4 * u), tpos, p=-0.2)
        tpos += 0.22 * (1 - u) ** 1.2 + 0.05
        j += 1
    b.add(suzu(r, 2.8, 60, shape=lambda u: 0.3 + 0.7 * u) * 0.06, 0.0, p=0.3)
    b.add(crowd(sub(r), 3.7, [(0, 0.15), (2.8, 1.0), (3.7, 0.0)], voices=34, claps=40, whistles=1, roar=0.6) * 0.35, 0)
    return verb(b.out(), 'arena', 0.24)


@cue('drum_call_hit', -15.0, tail=0.25)
def drum_call_hit(r):
    """The feature confirmed: DON - cymbals, hand gong, the arena's shout."""
    b = B(2.6)
    b.add(odaiko(r, 1.3, hz('G1')) * 1.0, 0)
    b.add(odaiko(r, 1.1, hz('B1')) * 0.55, 0.006)
    b.add(hachi(r, 2.2) * 0.3, 0.0, p=0.3)
    b.add(kane(r, KANE_F, True) * 0.25, 0.003, p=-0.3)
    strum(b, r, 0.0, ['A3', 'E4', 'A4'], 0.6, dur=1.4)
    cheer(b, r, 0.02, 2.2, 0.42, 28, 30, 1, 0.12)
    return verb(b.out(), 'arena', 0.22)


@cue('door_slide', -19.0)
def door_slide(r):
    """The stable's heavy wooden doors run on their tracks (0.48 s to the meeting)."""
    b = B(1.2)
    d = 0.52
    n = n_of(d)
    t = t_of(n)
    # rises as the doors gather speed, and backs off over the last 60 ms so
    # the clack (0.482 s in) lands on its own instead of on top of the rumble
    env = (t / d) ** 0.5 * np.clip((d - 0.02 - t) / 0.06, 0, 1)
    for p_ in (-0.5, 0.5):
        b.add(door_rumble(r, d, 200) * env * 0.9, 0, p=p_)
    b.add(whoosh(r, d, 300, 1800, 1.0, peak=0.75) * 0.45, 0)
    return verb(b.out(), 'room', 0.15)


@cue('door_clack', -13.0, ceiling=BOARD_TP, tail=0.3)
def door_clack(r):
    """The doors meet: the oak stiles slam, the lattice rattles, the noren
    swings, the hall booms."""
    b = B(3.0)
    b.add(wood_block(r, 190, 0.3) * 1.0, 0)
    b.add(wood_block(r, 520, 0.2) * 0.6, 0.002, p=0.2)
    b.add(taiko(r, hz('D2'), 1.2, 1.0, 0.3, 0.2, 0.3) * 0.7, 0)
    b.add(strike(r, 0.008, 300, 7000) * 1.2, 0)
    for _ in range(12):
        c = click(r, r.uniform(900, 3200), 5, 0.02) * r.uniform(0.12, 0.3)
        b.add(c, 0.03 + r.exponential(0.1), p=r.uniform(-0.6, 0.6))
    n = n_of(0.5)
    flap = lp(r.standard_normal(n), 900) * np.exp(-t_of(n) / 0.12) * (1 + 0.6 * np.sin(2 * np.pi * 11 * t_of(n)))
    b.add(tailfade(flap, 0.4) * 0.3, 0.06, p=0.2)
    return verb(b.out(), 'arena', 0.22)


@cue('door_open', -18.0, tail=0.2)
def door_open(r):
    """The doors part on the feature: the latch lifts, they roll apart, the
    noren sweeps aside."""
    b = B(2.2)
    b.add(wood_block(r, 380, 0.1) * 0.6, 0)
    b.add(click(r, 1300, 4, 0.03) * 0.5, 0)
    n = n_of(0.8)
    t = t_of(n)
    for p_ in (-0.6, 0.6):
        b.add(door_rumble(r, 0.8, 190) * np.sin(np.pi * t / 0.8) * 0.7, 0.08, p=p_)
    n2 = n_of(0.6)
    b.add(lp(r.standard_normal(n2), 1200) * np.sin(np.pi * t_of(n2) / 0.6) * 0.25, 0.15, p=0.2)
    b.add(kane(r, KANE_F, True, 0.6) * 0.1, 0.1, p=0.3)
    return verb(b.out(), 'room', 0.18)


@cue('throw_whoosh', -18.0)
def throw_whoosh(r):
    """A medallion sent spinning across the ring: air whirring at the spin
    rate, the bronze glinting as it turns."""
    b = B(1.0)
    n = n_of(0.62)
    t = t_of(n)
    w = whoosh(r, 0.62, 400, 3200, 1.2, peak=0.45) * (0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 9 * t)))
    b.add(w * 0.9, 0, p=-0.3)
    b.add(medallion(hz('B6'), 0.5, r, 0.4) * np.exp(-t_of(n_of(0.5)) / 0.3)[:n_of(0.5)] * 0.08, 0.15, p=0.3)
    return verb(b.out(), 'room', 0.14)


@cue('fs_intro', -14.5, fmt='m4a', tail=0.3)
def fs_intro(r):
    """Free spins open (the free-spin score's key, A yo, 150 bpm): the koto
    pours down from A6, a drum run, the shakuhachi rising, then the whole
    ensemble lands on A - drums, cymbals, shamisen, the arena."""
    beat = 60 / 150
    b = B(5.0)
    koto_gliss(b, r, 0, 'A4', 'A6', 0.04, 0.32, down=True)
    sh = shakuhachi([(0, 1.5, 'A4'), (1.5, 1.5, 'B4'), (3, 2.5, 'E5')], beat / 2, sub(r), 0.5)
    b.add(sh * 0.4, 0.2, p=0.25)
    for i in range(8):
        b.add(chu(sub(r), 0.6 + 0.06 * i, hz(FILL[i])) * (0.35 + 0.05 * i), 2 * beat + i * beat / 4, p=-0.3 + 0.08 * i)
    tl = 4 * beat
    b.add(odaiko(r, 1.3, hz('A1')) * 1.0, tl)
    b.add(hachi(r, 2.4) * 0.3, tl, p=0.3)
    b.add(kane(r, KANE_F, True) * 0.25, tl, p=-0.3)
    strum(b, r, tl, ['A3', 'E4', 'A4'], 0.85, dur=1.8)
    b.add(bass_koto(hz('A1'), 2.0, r, 2.0) * 0.55, tl)
    b.add(shakuhachi([(0, 3, 'E5')], beat, sub(r), 0.45) * 0.45, tl, p=0.2)
    for i in range(4):
        b.add(shime(sub(r), 0.9) * 0.3, tl + (i + 1) * beat / 2, p=0.25)
    cheer(b, r, tl, 2.4, 0.3, 22, 30, 1, 0.15)
    return finish_band(b, 'arena', 0.24)


# ═══════════════════════════════════════════════════════════════════════════
#  THE CAST'S NEW CUES (fired by name through soundOnce)
# ═══════════════════════════════════════════════════════════════════════════

def _shiko(r, k):
    """SHIKO: a leg raised high and brought down on the clay - the dull boom
    of packed earth, the sole's slap, grit jumping, a low thud in the hall."""
    b = B(1.6)
    b.add(clay_stomp(r, 1.2) * 1.0, 0)
    b.add(palm_slap(r, 0.6) * 0.35, 0.001, p=0.05)
    b.add(tailfade(bp(r.standard_normal(n_of(0.3)), 2000, 8000) * np.exp(-tt(0.3) / 0.07), 0.4) * 0.12, 0.006, p=0.25)
    b.add(taiko(r, hz(['G1', 'A1'][k]), 0.9, 0.6, 0.28, 0.2, 0.4) * 0.35, 0.002)
    b.add(thump(r, [44, 48][k], 0.45, 0.12, 1.0) * 0.4, 0.0)
    return verb(b.out(), 'room', 0.18)


for _k, _n in enumerate(('shiko_stomp', 'shiko_stomp_b')):
    # with the Rikishi landing, not above BIG WIN, and under the board ceiling:
    # the cast stomps on the same beats the board lands and wins (mascotAcknowledge)
    cue(_n, -20.0, ceiling=BOARD_TP, blend=True, tail=0.1)(lambda r, k=_k: _shiko(r, k))


def _salt(r, k):
    """Salt thrown to purify the ring: a dry granular spray left to right."""
    b = B(1.4)
    b.add(salt_spray(r, 1.2 + 0.1 * k, 2400 + 400 * k) * 1.0, 0)
    return verb(b.out(), 'room', 0.12)


for _k, _n in enumerate(('salt_throw', 'salt_throw_b')):
    cue(_n, -19.5, ceiling=BOARD_TP, tail=0.1)(lambda r, k=_k: _salt(r, k))


def _crowd_cheer(r, k):
    """A short arena swell: an 'OH!' that rises into a cheer and falls back,
    applause, a whistle."""
    b = B(3.2)
    b.add(crowd(r, 2.6 + 0.2 * k, [(0, 0.1), (0.25, 1.0), (1.2, 0.8), (2.6 + 0.2 * k, 0.0)],
                voices=38, claps=55, whistles=1 + k, roar=0.6), 0)
    return verb(b.out(), 'arena', 0.18)


for _k, _n in enumerate(('crowd_cheer', 'crowd_cheer_b')):
    cue(_n, -17.0, tail=0.2)(lambda r, k=_k: _crowd_cheer(r, k))


# ═══════════════════════════════════════════════════════════════════════════
#  the sprite stub assets.ts preloads
# ═══════════════════════════════════════════════════════════════════════════

LOOPED_SPRITES = {'bgm_main', 'bgm_freespin', 'bgm_winlevel_big', 'bgm_winlevel_epic', 'bgm_winlevel_max',
                  'bgm_winlevel_mega', 'bgm_winlevel_superwin', 'sfx_anticipation', 'sfx_bigwin_coinloop'}


def write_sprite_stub():
    """src/game/assets.ts (not this lane's file) still preloads sounds.json;
    the shared sound player's stop()/fade() look names up in it. Every name
    in sound.ts gets an entry pointing at 80 ms of silence, so nothing in the
    sprite can ever sound - every cue is played by Sound.svelte from sumo/."""
    src = SOUND_TS.read_text()
    names = sorted(set(re.findall(r"\|\s*'([a-z0-9_]+)'", src)))
    assert len(names) > 40, f'parsed only {len(names)} names out of sound.ts'
    sprite = {k: ([0, 50, True] if k in LOOPED_SPRITES else [0, 50]) for k in names}
    (AUDIO / 'sounds.json').write_text(json.dumps({'src': ['./assets/audio/sounds.wav'], 'sprite': sprite}, indent=1) + '\n')
    write_wav(AUDIO / 'sounds.wav', np.zeros(n_of(0.08)), channels=1)
    print(f'  sprite stub: {len(names)} names -> 80 ms of silence')


# ═══════════════════════════════════════════════════════════════════════════

def main():
    args = sys.argv[1:]
    only = set(args[args.index('--only') + 1].split(',')) if '--only' in args else None
    OUT.mkdir(parents=True, exist_ok=True)
    print('SFX', flush=True)
    for name in CUES:
        if only is None or name in only:
            render(name)
    if only is None:
        write_sprite_stub()
    if '--no-music' not in args and (only is None or any(n.startswith('bgm') for n in only)):
        from generate_sumo_music import music_all
        music_all(only)
    known = {f'{n}.{CUES[n][2]}' for n in CUES}
    from generate_sumo_music import STEM_FILES
    known |= set(STEM_FILES)
    stray = sorted(p.name for p in OUT.iterdir() if p.suffix in ('.wav', '.m4a') and p.name not in known)
    if stray:
        raise SystemExit(f'files in {OUT} that no cue writes: {stray}')
    if '--no-measure' not in args:
        from measure_sumo_audio import main as measure
        sys.exit(measure())


if __name__ == '__main__':
    main()
