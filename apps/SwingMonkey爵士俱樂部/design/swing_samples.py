"""Real recordings for the hits of the Swing Monkey sound set (2026-12-26).

The band's accents were synthesised throughout and read as thin next to the music. The hits now carry a real drum kit,
a real double bass and a real trumpet (all CC0, Versilian Studios, via wp/library/sounds/cc0-raw), layered with the
tuned parts of swing_dsp.py. Nothing is used raw: each is trimmed to its attack, pitched into F and equalised.
Sources and licence: design/CREDITS_SOUND_SAMPLES.md.
"""
import subprocess
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg
import numpy as np

import swing_dsp as D

LIB = Path(__file__).resolve().parents[3] / 'library/sounds/cc0-raw'
SRC = {
    # name: (file, the MIDI note it sounds, or None)
    'kick': ('VCSL/BDrumNew_hit_v5_rr1_Sum.wav', None),
    'snare': ('VCSL/snare_f1.wav', None),
    'hat': ('VCSL/HiHat_HitC_v3_rr1_Mid.wav', None),
    'clap': ('VCSL/Clap_rr2.wav', None),
    'tamb': ('VCSL/Tamb1_Hit_v2_rr1_Mid.wav', None),
    'bass': ('VSCO-2-CE/BKCtbss_Pizz_A1_v1_rr1.wav', 45),
    'trumpet': ('VSCO-2-CE/Sum_SHTrumpet_stac_C3_v1_rr1.wav', 60),
}


@lru_cache(None)
def raw(name):
    out = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-i', str(LIB / SRC[name][0]), '-ac', '1',
                          '-ar', str(D.SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(out, '<f4').astype(float)
    m = np.abs(a)
    start = max(0, int(np.argmax(m > m.max() * 0.12)) - 48)  # 1 ms before the attack
    return a[start:] / m.max()


def hit(name, d, midi=None, semis=0.0, lo=None, hi=None, decay=0.0):
    """One hit, d seconds long, peak 1. midi: the note wanted (pitched samples); decay: extra damping per second."""
    a = raw(name)
    if midi is not None:
        semis = midi - SRC[name][1]
    r = 2 ** (semis / 12)
    n = min(int(d * D.SR), int((len(a) - 2) / r))
    a = np.interp(np.arange(n) * r, np.arange(len(a)), a)
    if lo or hi:
        a = D.band(a, lo, hi)
    if decay:
        a = a * np.exp(-D.secs(n / D.SR)[:n] * decay)
    a = D.fade(a, 0.0005, min(0.06, d / 3))
    return a / (np.abs(a).max() + 1e-9)
