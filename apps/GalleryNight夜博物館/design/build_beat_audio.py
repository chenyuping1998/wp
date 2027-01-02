"""Gallery Night: the cues that carry the beat (2026-12-25).

Since 12-25 the last reel, the merged blocks, the win lines, the conversion's outcomes and the big-win tiers all land
ON a beat of the music (game/stopPlan.ts, musicClock.ts). That is where the music itself is 10-15 dB louder than
between the beats, so the old cues (made to be heard anywhere) disappeared under it, and three of them had their real
hit 60-230 ms into the file. This script layers new ones from the same licensed recordings:

  * the hit is at the very start of the file (every layer is trimmed to its own attack), so a cue scheduled on a beat
    is heard on it;
  * weight from the drums and plates, and the 1-4 kHz a phone can play from a crisp layer on top;
  * everything pitched is tuned to the music (D, A, F of D minor), whatever the raw recording's own pitch;
  * the win-line hits are all the same note (user, 11-27).

Additive: build_engine_v3.py is not re-run. Cues derived from an existing one start from design/source/.../masters.
    python design/build_beat_audio.py            (writes the wavs, LICENSES / ARRANGEMENT and the loop windows)
    python design/build_beat_audio.py <folder>   (writes the wavs there only, to compare)
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, r'E:/stake/tools/pyshim')
import imageio_ffmpeg  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'design/source/gallery_audio'
RAW = SRC / 'raw'
OUT = ROOT / 'static/assets/audio/wild_alchemy'
FF = imageio_ffmpeg.get_ffmpeg_exe()
SR = 44100
A4 = 440.0


def midi(note: float) -> float:
    return A4 * 2 ** ((note - 69) / 12)


# --- recordings -----------------------------------------------------------------------------------------------------
# id -> (file under raw/, the pitch it really sounds at in Hz or None, where its hit starts in seconds or None = found)
RECORDINGS: dict[str, tuple[str, float | None, float | None]] = {
    'thump': ('thump.ogg', None, None),
    'tek': ('tek.wav', None, None),
    'dum': ('dum.wav', 144.0, None),
    'frame': ('frame.wav', 225.0, None),
    'timp': ('timp.wav', 90.5, None),
    'bassdrum': ('bassdrum.wav', 87.0, None),
    'riq': ('riq.wav', None, None),
    'zill': ('zill.wav', 3171.0, None),
    'wood3': ('wood3.ogg', 207.0, None),
    'harpsi': ('harpsi.wav', 523.25, None),
    'pluck': ('pluck.wav', 523.25, None),
    'harp': ('harp.wav', 291.7, None),
    'piano': ('piano.wav', 261.6, None),
    'chime': ('chime.wav', 524.0, None),
    'cloth': ('cloth.mp3', None, .86),
    # door latches: the clack itself, past the hinge
    'latch': ('kenney/doorClose_1.ogg', None, .198),
    'latch_heavy': ('kenney/doorClose_3.ogg', None, .286),
    'plate': ('kenney/impactPlate_medium_001.ogg', None, None),
    'plate_b': ('kenney/impactPlate_medium_000.ogg', None, None),
    'plate_light': ('kenney/impactPlate_light_001.ogg', None, None),
    'bell': ('kenney/impactBell_heavy_000.ogg', 379.0, None),
    'glass_a': ('kenney/impactGlass_light_000.ogg', 1080.0, None),
    'glass_b': ('kenney/impactGlass_light_001.ogg', 1134.0, None),
    'glass_c': ('kenney/impactGlass_light_004.ogg', 918.0, None),
    'glass_m': ('kenney/impactGlass_medium_001.ogg', 1032.0, None),
    'click3': ('kenney/click3.ogg', None, None),
    'click5': ('kenney/click5.ogg', None, None),
    'coins': ('kenney/handleCoins2.ogg', None, None),
    'chips': ('kenney/chips-handle-3.ogg', None, None),
    'pile': ('kenney/lum_coin-pile-drop.wav', None, None),
}

def decode(path: Path) -> np.ndarray:
    raw = subprocess.check_output([FF, '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'])
    return np.frombuffer(raw, '<f4').astype(np.float64)


@lru_cache(maxsize=None)
def recording(key: str) -> np.ndarray:
    """The recording from its own attack on, peak at 1."""
    file, _, start = RECORDINGS[key]
    x = decode(RAW / file)
    if start is None:
        first = int(np.argmax(np.abs(x) > 0.12 * np.abs(x).max()))
        x = x[max(0, first - int(.0006 * SR)):]
    else:
        x = x[int(start * SR):]
    n = int(.0006 * SR)
    x = x[: 5 * SR].copy()
    x[:n] *= np.linspace(0, 1, n)
    return x / np.abs(x[: int(1.5 * SR)]).max()


def resample(x: np.ndarray, semis: float) -> np.ndarray:
    """Tape-style transposition; the ratio is a fraction good to a fifth of a cent."""
    if abs(semis) < 1e-3:
        return x
    r = Fraction(2 ** (-semis / 12)).limit_denominator(120)
    return signal.resample_poly(x, r.numerator, r.denominator)


def band(x: np.ndarray, lo: float | None, hi: float | None, order: int = 2) -> np.ndarray:
    if lo:
        x = signal.sosfilt(signal.butter(order, lo, 'hp', fs=SR, output='sos'), x, axis=0)
    if hi:
        x = signal.sosfilt(signal.butter(order, hi, 'lp', fs=SR, output='sos'), x, axis=0)
    return x


def peaking(x: np.ndarray, f0: float, gain_db: float, q: float = .8) -> np.ndarray:
    a_ = 10 ** (gain_db / 40)
    w = 2 * np.pi * f0 / SR
    alpha = np.sin(w) / (2 * q)
    b = [1 + alpha * a_, -2 * np.cos(w), 1 - alpha * a_]
    a = [1 + alpha / a_, -2 * np.cos(w), 1 - alpha / a_]
    return signal.lfilter(b, a, x, axis=0)


class Cue:
    def __init__(self, seconds: float):
        self.x = np.zeros((round(seconds * SR), 2))
        self.used: set[str] = set()

    def add(self, key: str, t: float = 0., db: float = 0., note: float | None = None, semi: float = 0.,
            tau: float | None = None, lo: float | None = None, hi: float | None = None, pan: float = 0.,
            offset: float = 0., wrap: bool = False):
        """One recording: `note` tunes it to that MIDI note, `tau` lets it ring out over that many seconds."""
        self.used.add(key)
        x = recording(key)[int(offset * SR):]
        if note is not None:
            semi += 12 * np.log2(midi(note) / RECORDINGS[key][1])
        # only as much of the recording as will be heard
        need = (.012 + 7 * tau if tau else 3.) * 2 ** (semi / 12) + .05
        x = resample(x[: int(need * SR)], semi)
        if offset:
            x = x.copy()
            n = min(len(x), int(.002 * SR))
            x[:n] *= np.linspace(0, 1, n)
        if tau:
            t_ = np.arange(len(x)) / SR
            x = x * np.exp(-np.maximum(0, t_ - .012) / tau)
            x = x[: int((.012 + 7 * tau) * SR)]
        x = band(x, lo, hi)
        # filters and resampling change the peak: the level asked for is the level placed
        x = x / max(1e-9, np.abs(x).max()) * 10 ** (db / 20)
        st = np.stack([x * min(1, 1 - pan), x * min(1, 1 + pan)], 1)
        p = round(t * SR)
        if wrap:
            i = 0
            while i < len(st):
                q = (p + i) % len(self.x)
                n = min(len(st) - i, len(self.x) - q)
                self.x[q:q + n] += st[i:i + n]
                i += n
        else:
            n = min(len(st), len(self.x) - p)
            if n > 0:
                self.x[p:p + n] += st[:n]
        return self

    def under(self, x: np.ndarray, db: float = 0., t: float = 0.):
        """An existing master as a layer."""
        p = round(t * SR)
        n = min(len(x), len(self.x) - p)
        self.x[p:p + n] += x[:n] * 10 ** (db / 20)
        return self


def room(x: np.ndarray, amount: float, circular: bool = False) -> np.ndarray:
    """The package's own hall (build_engine.py room): four early reflections, crossing sides."""
    y = x.copy()
    for sec, g in [(.031, .43), (.073, .28), (.127, .16), (.211, .09)]:
        d = round(sec * SR)
        if circular:
            y += np.roll(x[:, ::-1], d, axis=0) * amount * g
        elif d < len(x):
            y[d:] += x[:-d, ::-1] * amount * g
    return y


def true_peak(x: np.ndarray) -> float:
    return float(np.max(np.abs(signal.resample_poly(x, 4, 1, axis=0))))


def master(x: np.ndarray, peak_db: float, lo: float = 75, drive: float = 1.6, presence: float = 3., hall: float = .1,
           loop: bool = False) -> np.ndarray:
    """Low cut, presence for phones, a soft clip that turns the spikes of the layers into body, the hall, the level."""
    x = band(x, lo, 13000)
    x = peaking(x, 2600, presence, .7)
    x = x / max(1e-9, np.abs(x).max())
    if drive > 1:
        x = np.tanh(x * drive) / np.tanh(drive)
    x = room(x, hall, loop)
    x = x * 10 ** (peak_db / 20) / true_peak(x)
    if not loop:
        # out quietly: the last 52 ms are silent (check_wild_alchemy_audio.py)
        n = min(round(.09 * SR), len(x) // 3)
        end = len(x) - round(.052 * SR)
        x[end - n:end] *= np.cos(np.linspace(0, np.pi / 2, n))[:, None] ** 2
        x[end:] = 0
    return x


# --- the notes of the music ---------------------------------------------------------------------------------------
D3, A3, D4, F4, A4_, D5, F5, A5, D6, F6, A6, D7 = 50, 57, 62, 65, 69, 74, 77, 81, 86, 89, 93, 98

BASE_BPM, FEATURE_BPM = 84, 104
BEAT = 60 / BASE_BPM
#: how long theme_windup swells before the moment it leads to; keep in step with refTiming.ts WINDUP_S
WINDUP_S = .42


def theme_stop_last() -> tuple[np.ndarray, Cue]:
    """The sixth reel: a framed picture set home on its hook. The end of the run of stops, on the beat."""
    c = Cue(.42)
    c.add('latch', 0, -1, semi=-1, tau=.05, lo=500)
    c.add('thump', 0, -3, semi=-1, tau=.05, lo=250)
    c.add('frame', 0, -3, note=D4, tau=.09)
    c.add('timp', 0, -5, note=D3, tau=.08)
    c.add('plate', 0, -5, semi=3, tau=.06, lo=90)
    c.add('harpsi', .002, -13, note=D5, tau=.09, lo=500)
    c.add('glass_m', .001, -16, note=D6, tau=.05)
    return master(c.x, -1.6, lo=80, drive=2.0, presence=3), c


def theme_stop_slam() -> tuple[np.ndarray, Cue]:
    """Under a merged block: the drum of something heavy put down. Pitched down with the block's size at play time."""
    c = Cue(.62)
    c.add('timp', 0, -2, note=D3, tau=.15)
    c.add('bassdrum', 0, -5, semi=5, tau=.08)
    c.add('frame', 0, -4, note=D4, tau=.11)
    c.add('thump', 0, 0, semi=-2, tau=.06, lo=450)
    c.add('latch_heavy', .003, -2, semi=-1, tau=.06, lo=600)
    c.add('riq', .004, -16, tau=.12, lo=3000, hi=9000)
    return master(c.x, -1.6, lo=62, drive=2.2, presence=4, hall=.14), c


def theme_merge_beat() -> tuple[np.ndarray, Cue]:
    """A block still running: the works tick over on the beat, wound a little tighter each time (gain at play time)."""
    c = Cue(.28)
    c.add('tek', 0, 0, semi=-2, tau=.045, lo=300)
    c.add('frame', 0, -4, note=A3, tau=.07)
    c.add('wood3', 0, -5, semi=5, tau=.05)
    c.add('click3', .001, -9, semi=-3, tau=.03, lo=900)
    c.add('harpsi', .002, -15, note=A4_, tau=.06, lo=600)
    return master(c.x, -2.2, lo=110, drive=1.7, presence=3), c


def reel_stop() -> tuple[np.ndarray, Cue]:
    """A light stop, between the beats: its old click and plate, with the hook and a little wood so that it carries over the tune."""
    c = Cue(.23)
    c.add('click5', 0, -5, semi=-1, tau=.03, lo=500)
    c.add('plate_light', 0, -4, semi=2, tau=.045, lo=120)
    c.add('latch', 0, -2, semi=3, tau=.04, lo=600)
    c.add('tek', 0, -3, semi=1, tau=.035, lo=300)
    c.add('frame', 0, -6, note=A3, tau=.05)
    return master(c.x, -2.0, lo=130, drive=2.0, presence=3.5), c


def theme_pay_stop() -> tuple[np.ndarray, Cue]:
    """A stop that falls on a beat: the same frame set down with more weight, a step below the last reel's."""
    c = Cue(.3)
    c.add('latch', 0, -1, semi=0, tau=.045, lo=500)
    c.add('thump', 0, -3, semi=1, tau=.045, lo=300)
    c.add('frame', 0, -3, note=D4, tau=.075)
    c.add('plate', 0, -7, semi=4, tau=.05, lo=100)
    c.add('harpsi', .002, -15, note=A4_, tau=.07, lo=500)
    return master(c.x, -1.8, lo=95, drive=2.0, presence=3), c


def reel_stop_block() -> tuple[np.ndarray, Cue]:
    """A merged block landing: its hit used to come 230 ms after the picture (the door's latch); now it leads."""
    c = Cue(.5)
    c.add('latch_heavy', 0, 0, semi=1, tau=.075, lo=380)
    c.add('plate', 0, -3, semi=2, tau=.08, lo=90)
    c.add('latch', .001, -5, semi=2, tau=.05, lo=700)
    c.add('frame', 0, -7, note=A3, tau=.09)
    # it settles in its frame, a sixteenth later
    c.add('latch', .13, -15, semi=5, tau=.03, lo=900)
    return master(c.x, -2.0, lo=95, drive=1.9, presence=3), c


def pay_hit(voice: str) -> tuple[np.ndarray, Cue]:
    """A line strikes its first card. Two takes of one note, D5, so a volley does not machine-gun."""
    c = Cue(.4)
    first = voice == 'a'
    c.add('harpsi', 0, 0, note=D5, tau=.13, lo=300)
    c.add('harp', 0, -3 if first else -4, note=D5, tau=.12)
    c.add('pluck', 0, -5 if first else -3, note=D5, tau=.1)
    c.add('glass_a' if first else 'glass_b', 0, -5, note=D6, tau=.05)
    c.add('tek', 0, -6, semi=0 if first else 1, tau=.035, lo=350)
    c.add('frame', 0, -5 if first else -6, note=D4, tau=.07)
    c.add('harpsi', .001, -9 if first else -11, note=A5, tau=.09, lo=500)
    return master(c.x, -1.6, lo=140, drive=2.0, presence=3.5), c


def theme_pay_multiplier() -> tuple[np.ndarray, Cue]:
    """The line's multiplier, on the half beat: an open fifth struck up, no third (it sits on any chord of the tune)."""
    c = Cue(.5)
    for i, (n, db) in enumerate([(A4_, -3), (D5, -1), (A5, 0), (D6, -2)]):
        c.add('harpsi', i * .011, db, note=n, tau=.15, lo=350)
    c.add('pluck', .03, -5, note=D6, tau=.12)
    c.add('glass_m', .001, -5, note=D6, tau=.07)
    c.add('thump', 0, -6, semi=1, tau=.045, lo=400)
    c.add('frame', 0, -7, note=D4, tau=.08)
    return master(c.x, -1.8, lo=150, drive=1.9, presence=3), c


def theme_pay_collect() -> tuple[np.ndarray, Cue]:
    """The amount drops into the win meter: coin on glass, two notes close together (ka-ching)."""
    c = Cue(.46)
    c.add('pile', 0, -4, semi=2, tau=.05, lo=1000)
    c.add('glass_c', 0, -5, note=D6, tau=.05)
    c.add('harpsi', 0, -2, note=A5 - 12, tau=.08, lo=250)
    c.add('frame', 0, -5, note=D4, tau=.06)
    c.add('glass_c', .058, -4, note=A6, tau=.08)
    c.add('harpsi', .058, -1, note=D5, tau=.13, lo=250)
    c.add('pluck', .058, -5, note=D6, tau=.12)
    c.add('coins', .062, -9, semi=2, tau=.09, lo=2000)
    return master(c.x, -2.0, lo=170, drive=1.7, presence=2), c


def cast_impact() -> tuple[np.ndarray, Cue]:
    """The figure's light strikes the middle of the board, on the beat. It was glass only; now it has a floor."""
    c = Cue(.66)
    c.add('timp', 0, -2, note=D3, tau=.14)
    c.add('frame', 0, -1, note=D4, tau=.1)
    c.add('plate_b', 0, -5, semi=1, tau=.08, lo=80)
    c.add('thump', 0, -4, semi=0, tau=.055, lo=300)
    c.add('glass_m', .001, 0, note=D6, tau=.1)
    for i, n in enumerate([D5, A5, D6, A6]):
        c.add('chime', .02 + i * .034, -15 + i * .5, note=n, tau=.17)
    c.add('riq', .004, -17, tau=.14, lo=3500, hi=9500)
    return master(c.x, -1.6, lo=70, drive=1.9, presence=2, hall=.16), c


def theme_windup() -> tuple[np.ndarray, Cue]:
    """
    Something is about to be let go: a swell that ends where the next hit begins (WINDUP_S in bookEventHandlerMap /
    LadderHud). Rings played backwards, a cloth drawn in, and the strings running up into the accent.
    """
    c = Cue(WINDUP_S + .06)
    end = WINDUP_S
    for key, note, db, tau in [('riq', None, -9, .15), ('chime', D5, -5, .17), ('chime', A5, -6, .14), ('zill', None, -14, .12)]:
        d = Cue(end)
        d.add(key, 0, 0, note=note, tau=tau, lo=2600 if key == 'riq' else 300)
        c.used.add(key)
        rev = d.x[::-1] * 10 ** (db / 20)
        c.x[: len(rev)] += rev
    run = [A4_, D5, F5, A5, D6]
    for i, n in enumerate(run):
        # closer together toward the end
        t = end * (1 - (1 - i / len(run)) ** 1.5) * .97
        c.add('pluck', t, -15 + 2.4 * i, note=n, tau=.07, pan=(-.2, .2)[i % 2])
    c.add('cloth', .02, -15, tau=.3, lo=700, hi=7000)
    x = band(c.x, 200, 12000)
    x = peaking(x, 2600, 2)
    ramp = np.linspace(0, 1, round(end * SR)) ** 1.1
    x[: len(ramp)] *= ramp[:, None] * .97 + .03
    x[len(ramp):] = 0
    fade = round(.006 * SR)
    x[len(ramp) - fade:len(ramp)] *= np.linspace(1, 0, fade)[:, None]
    return x * 10 ** (-4.5 / 20) / true_peak(x), c


def convert_gold() -> tuple[np.ndarray, Cue]:
    """
    A card turns to gold. The outcome is the beat: a strike, and a thread of gold running up out of it under the next one.
    (The first version's run was louder than its strike: measured on the game's own mix, a reveal's golds melted together.)
    """
    c = Cue(.7)
    c.add('glass_m', 0, -1, note=D6, tau=.07)
    c.add('harpsi', 0, -2, note=D5, tau=.1, lo=300)
    c.add('harpsi', .004, -6, note=A5, tau=.08, lo=400)
    c.add('frame', 0, -1, note=D4, tau=.08)
    c.add('thump', 0, -3, semi=1, tau=.05, lo=350)
    c.add('timp', 0, -7, note=D3, tau=.09)
    c.add('pile', .004, -8, semi=4, tau=.05, lo=1500)
    for i, n in enumerate([A5, D6, F6, A6, D7]):
        t = .07 + i * BEAT / 9
        c.add('chime', t, -19 - i * .5, note=n, tau=.09, pan=(-.2, .2)[i % 2])
        c.add('pluck', t, -17 - i * .5, note=n - 12, tau=.07, pan=(.2, -.2)[i % 2])
    return master(c.x, -1.6, lo=110, drive=2.4, presence=2.5, hall=.12), c


def convert_seal() -> tuple[np.ndarray, Cue]:
    """A person holds: the seal is stamped. Dry and low beside the gold, and its stamp is at the start."""
    c = Cue(.42)
    c.add('latch_heavy', 0, 0, semi=-2, tau=.06, lo=250)
    c.add('wood3', 0, -3, semi=2, tau=.07)
    c.add('frame', 0, -4, note=A3, tau=.07)
    c.add('plate_light', 0, -7, semi=2, tau=.05, lo=100)
    c.add('cloth', .05, -17, tau=.08, lo=900, hi=6000)
    return master(c.x, -2.6, lo=110, drive=1.8, presence=2), c


def theme_ladder_hit() -> tuple[np.ndarray, Cue]:
    """The free games' multiplier goes up: the new number struck like the hall's bell, on the beat."""
    c = Cue(1.05)
    c.add('timp', 0, -1, note=D3, tau=.22)
    c.add('thump', 0, -4, semi=-1, tau=.06, lo=300)
    c.add('bell', 0, -2, note=D5, tau=.3)
    c.add('bell', .002, -9, note=A5, tau=.22)
    for i, (n, db) in enumerate([(D4, -5), (A4_, -5), (D5, -3), (A5, -3), (D6, -4)]):
        c.add('harpsi', i * .009, db, note=n, tau=.28, lo=200)
    c.add('glass_m', .001, -5, note=D6, tau=.12)
    c.add('riq', .004, -15, tau=.2, lo=3500, hi=9500)
    return master(c.x, -1.6, lo=70, drive=2.0, presence=2.5, hall=.18), c


def theme_plus3() -> tuple[np.ndarray, Cue]:
    """
    "+3 FREE SPINS": one, two, three, each a step up, and the light lands on the rung half a beat after the first
    (at the free games' tempo; LadderHud starts it that much before the beat).
    """
    half = 60 / FEATURE_BPM / 2
    c = Cue(1.1)
    for i, n in enumerate([D5, F5, A5]):
        t = i * half / 3
        c.add('harpsi', t, -7 + i, note=n, tau=.1, lo=300)
        c.add('glass_a', t, -9 + i, note=n + 12, tau=.05, pan=(-.25, 0, .25)[i])
        c.add('tek', t, -15 + i, semi=i, tau=.03, lo=500)
    c.add('timp', half, -4, note=D3, tau=.18)
    c.add('frame', half, -3, note=D4, tau=.09)
    c.add('thump', half, -4, semi=1, tau=.05, lo=400)
    for i, (n, db) in enumerate([(D5, -2), (A5, -3), (D6, -2)]):
        c.add('harpsi', half + i * .009, db, note=n, tau=.26, lo=250)
        c.add('chime', half + i * .009, db - 7, note=n + 12, tau=.28, pan=(-.25, .25)[i % 2])
    c.add('glass_m', half, -3, note=D6, tau=.12)
    c.add('pile', half + .01, -8, semi=2, tau=.16, lo=1200)
    return master(c.x, -1.7, lo=80, drive=1.9, presence=2.5, hall=.16), c


def theme_tier_hit() -> tuple[np.ndarray, Cue]:
    """
    Under each step of the big-win banner and the free games' trigger: the whole hall answers.
    (On the game's own mix the first version stood no higher than the two notes leading into it where a phone can play,
    350-7000 Hz: more wood, latch and skin in the first tenth of a second, driven harder.)
    """
    c = Cue(1.3)
    c.add('timp', 0, -4, note=D3, tau=.3)
    c.add('bassdrum', 0, -5, semi=5, tau=.13)
    c.add('frame', 0, -3, note=D4, tau=.16)
    c.add('frame', .001, -5, note=A4_, tau=.13)
    c.add('thump', 0, 2, semi=0, tau=.1, lo=450)
    c.add('latch_heavy', .002, 1, semi=-1, tau=.11, lo=500)
    c.add('tek', 0, 0, semi=-3, tau=.09, lo=350)
    c.add('plate_b', 0, -5, semi=2, tau=.12, lo=150)
    c.add('bell', .001, -8, note=D5, tau=.32)
    for i, n in enumerate([D6, A6, D7]):
        c.add('glass_m', .003 + i * .012, -10, note=n, tau=.2, pan=(-.3, 0, .3)[i])
    c.add('riq', .004, -7, tau=.3, lo=2800, hi=10000)
    c.add('pile', .02, -12, semi=1, tau=.3, lo=1500)
    return master(c.x, -1.4, lo=62, drive=3.4, presence=3, hall=.2), c


def theme_count_end() -> tuple[np.ndarray, Cue]:
    """The total stands: the last coin, on a beat, with the chord the tune comes home to."""
    c = Cue(1.15)
    c.add('timp', 0, -3, note=D3, tau=.2)
    c.add('thump', 0, -6, semi=1, tau=.05, lo=400)
    c.add('pile', 0, -4, semi=1, tau=.22, lo=900)
    c.add('coins', .03, -8, semi=1, tau=.2, lo=1500)
    for i, (n, db) in enumerate([(D5, -3), (A5, -3), (D6, -1), (F6, -5), (A6, -5)]):
        c.add('harpsi', i * .013, db, note=n - 12 if n > D6 else n, tau=.3, lo=300)
        c.add('chime', i * .013, db - 5, note=n, tau=.32, pan=(-.25, .25)[i % 2])
    c.add('glass_c', .013, -2, note=A6, tau=.1)
    c.add('glass_m', .001, -4, note=D6, tau=.12)
    return master(c.x, -1.6, lo=80, drive=1.8, presence=2, hall=.18), c


def feature_bell() -> tuple[np.ndarray, Cue]:
    """
    The free games are won: the tune stops dead on a beat and the hall's bell is struck. (The old one rang its real note
    a quarter of a second late.) It hangs under the Scatters answering, three beats to the burst.
    """
    c = Cue(2.3)
    c.add('bell', 0, 0, note=D4, tau=.95)
    c.add('bell', .001, -5, note=A4_, tau=.8)
    c.add('bell', .002, -6, note=D5, tau=.6)
    c.add('timp', 0, -4, note=D3, tau=.34)
    c.add('thump', 0, -7, semi=-1, tau=.06, lo=300)
    c.add('harpsi', .001, -9, note=D4, tau=.4, lo=200)
    for i, n in enumerate([D5, A5, D6]):
        c.add('chime', .004 + i * .01, -9, note=n, tau=.7, pan=(-.3, 0, .3)[i])
    c.add('glass_m', .001, -8, note=D6, tau=.16)
    return master(c.x, -1.7, lo=75, drive=1.7, presence=2, hall=.24), c


def coin_shimmer() -> tuple[np.ndarray, Cue]:
    """
    The count: exactly one bar of the base tune (3/4 at 84), so the running total plays in time with the music. In the
    free games it runs at their tempo (Sound.svelte sets the rate and starts it on the bar). Coins on the triplets, the
    beats carry them, the last triplet leans into the next bar.
    """
    c = Cue(3 * BEAT)
    step = BEAT / 3
    #            1            &            a
    pattern = [(-1., 0.), (-9., 2.), (-7., 4.),
               (-3., 2.), (-9., 0.), (-7., 5.),
               (-2., 4.), (-7., 2.), (-5., 7.)]
    for i, (db, semi) in enumerate(pattern):
        t = i * step
        on = i % 3 == 0
        side = (-.3, .3)[i % 2]
        c.add('pile', t, db - 3, semi=semi / 2, tau=.055 if on else .035, lo=1200, pan=side, wrap=True)
        c.add('coins' if i % 2 else 'chips', t + .004, db - 6, semi=semi / 2 + 1, tau=.05, lo=1800, pan=-side, wrap=True)
        c.add('glass_c', t, db - 7, note=[D6, A5, D6, F6, D6, A6, A6, F6, D7][i], tau=.045, pan=side / 2, wrap=True)
        if on:
            c.add('frame', t, -9, note=D4 if i == 0 else A3, tau=.06, wrap=True)
            c.add('tek', t, -13, semi=0, tau=.03, lo=500, wrap=True)
    x = master(c.x, -7.5, lo=200, drive=1.5, presence=1.5, hall=.1, loop=True)
    return x, c


def spin() -> tuple[np.ndarray, Cue]:
    """The press: its page turn came 42 ms after the finger. A catch let go at once, then the same page and strings."""
    c = Cue(.5)
    old = wavfile.read(SRC / 'masters/spin.wav')[1].astype(np.float64) / 32768
    c.add('click5', 0, -8, semi=-3, tau=.03)
    c.add('tek', 0, -10, semi=2, tau=.03, lo=500)
    c.add('frame', 0, -13, note=A3, tau=.05)
    c.under(old[round(.036 * SR):], 4)
    return master(c.x, -3.2, lo=150, drive=1.5, presence=2), c


def btn() -> tuple[np.ndarray, Cue]:
    """The button's click, without the 15 ms of nothing in front of it."""
    c = Cue(.13)
    c.add('click3', 0, 0, semi=2, tau=.03, lo=300, hi=9000)
    return master(c.x, -6, lo=300, drive=1, presence=2, hall=0), c


CUES = {
    'reel_stop': reel_stop, 'theme_pay_stop': theme_pay_stop,
    'theme_stop_last': theme_stop_last, 'theme_stop_slam': theme_stop_slam, 'theme_merge_beat': theme_merge_beat,
    'reel_stop_block': reel_stop_block, 'theme_pay_hit_a': lambda: pay_hit('a'), 'theme_pay_hit_b': lambda: pay_hit('b'),
    'theme_pay_multiplier': theme_pay_multiplier, 'theme_pay_collect': theme_pay_collect, 'cast_impact': cast_impact,
    'convert_gold': convert_gold, 'convert_seal': convert_seal, 'theme_ladder_hit': theme_ladder_hit,
    'theme_windup': theme_windup, 'theme_plus3': theme_plus3,
    'theme_tier_hit': theme_tier_hit, 'theme_count_end': theme_count_end, 'feature_bell': feature_bell,
    'coin_shimmer': coin_shimmer, 'spin': spin, 'btn': btn,
}
LOOPS = {'coin_shimmer'}
#: cues that keep an older master as a layer keep its recordings' credits too
KEEPS = {'spin'}


def sources() -> dict[str, dict]:
    """raw file -> its provenance row."""
    rows: dict[str, dict] = {}
    for r in json.loads((SRC / 'SOURCES.json').read_text(encoding='utf-8')):
        rows['raw/' + (r.get('file') or r['source_file'])] = r
    for r in json.loads((SRC / 'KENNEY_SOURCES.json').read_text(encoding='utf-8')):
        rows['raw/' + (r.get('file') or r['source_file'])] = r
    for r in json.loads((SRC / 'LICENSES.json').read_text(encoding='utf-8')):
        rows.setdefault(r['source_file'], r)
    return rows


def write_wav(target: Path, pcm: np.ndarray) -> None:
    """The dev server holds a file for a moment while a page loads it."""
    for left in range(40, -1, -1):
        try:
            return wavfile.write(target, SR, pcm)
        except OSError:
            if not left:
                raise
            time.sleep(.25)


def main() -> None:
    preview = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
    info = sources()
    licences = json.loads((SRC / 'LICENSES.json').read_text(encoding='utf-8'))
    arrangement = json.loads((SRC / 'ARRANGEMENT.json').read_text(encoding='utf-8'))
    windows = json.loads((OUT / 'loop_windows.json').read_text(encoding='utf-8'))
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(recording, RECORDINGS))
        made = dict(zip(CUES, pool.map(lambda make: make(), CUES.values())))
    for name, (x, cue) in made.items():
        if name in LOOPS:
            core = len(x)
            # a short run past the loop point: the loop jumps back before it, a stray play fades out over it
            tail = x[: round(.12 * SR)].copy() * np.linspace(1, 0, round(.12 * SR))[:, None] ** 2
            tail[-round(.055 * SR):] = 0
            x = np.concatenate([x, tail])
            windows[name] = {'start': 0, 'end': core / SR, 'frames': core, 'sample_rate': SR, 'postroll': .12}
        pcm = (np.clip(x, -1, 1) * 32767).round().astype('<i2')
        target = (preview or OUT / 'sfx') / f'{name}.wav'
        write_wav(target, pcm)
        print(f'{name:22s} {len(pcm) / SR:.3f} s')
        if preview:
            continue
        rel = f'sfx/{name}.wav'
        kept = [r for r in licences if r['output_filename'] == rel] if name in KEEPS else []
        # a cue that used to be an m4a: AAC moves the attack, a hit on the beat has to be a wav
        old = OUT / 'sfx' / f'{name}.m4a'
        if old.exists():
            old.unlink()
        licences = [r for r in licences if r['output_filename'] not in (rel, f'sfx/{name}.m4a')]
        rows = {r['source_file']: r for r in kept}
        for key in sorted(cue.used):
            file = 'raw/' + RECORDINGS[key][0]
            src = info[file]
            sha = hashlib.sha256((SRC / file).read_bytes()).hexdigest()
            if src['sha256'] != sha:
                raise SystemExit(f'{file}: not the licensed recording any more')
            rows[file] = dict(output_filename=rel, source_url=src['source_url'], author=src['author'], license=src['license'],
                              original_filename=src['original_filename'], source_file=file, sha256=sha)
        licences += [rows[k] for k in sorted(rows)]
        arrangement['files'][name] = {'duration': len(pcm) / SR, 'recordings': sorted(cue.used),
                                      'arrangement': '2026-12-25 on the beat: design/build_beat_audio.py'}
    if preview:
        return
    (SRC / 'LICENSES.json').write_text(json.dumps(licences, ensure_ascii=False, indent=1), encoding='utf-8')
    (SRC / 'ARRANGEMENT.json').write_text(json.dumps(arrangement, ensure_ascii=False, indent=1), encoding='utf-8')
    text = json.dumps(windows, indent=2)
    (OUT / 'loop_windows.json').write_text(text, encoding='utf-8')
    (ROOT / 'src/game/audioLoopWindows.json').write_text(text, encoding='utf-8')


if __name__ == '__main__':
    main()
