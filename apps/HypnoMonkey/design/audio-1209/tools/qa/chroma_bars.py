"""QA for design/audio-1209: per-bar chroma of a written music loop against its written chord symbols.

Reads the 32 kHz file in out/, cuts it into bars (bpm / meter from the builder), and prints for each bar the share of
the chroma (left channel, lo..2000 Hz) that falls on the bar's chord tones and the four strongest pitch classes.
Harmonics count too (E's 3rd harmonic shows as B), so judge a low share against the written notes.

Usage: python3 -I chroma_bars.py bgm_base|bgm_feature [lo_hz=80]
"""
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build_hypno_rec as b  # noqa: E402

PC = "C C# D Eb E F F# G Ab A Bb B".split()
name = sys.argv[1]
lo = float(sys.argv[2]) if len(sys.argv) > 2 else 80.0
sr, d = wavfile.read(b.OUT / f"{name}.wav")
x = d[:, 0].astype(np.float64) / 32768
bars, bpb, bpm, ch = (b.MG_BARS, 3, 150.0, b.MG_CH) if name == "bgm_base" else (b.FG_BARS, 2, 128.0, b.FG_CH)
blen = int(round(sr * 60 / bpm * bpb))
f = np.fft.rfftfreq(1 << 15, 1 / sr)
good = (f > lo) & (f < 2000)
pcs = np.round(12 * np.log2(f[good] / 440.0) + 69).astype(int) % 12
for i, c in enumerate(bars):
    seg = x[i * blen: (i + 1) * blen]
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 1 << 15))[good] ** 2
    chroma = np.bincount(pcs, weights=sp, minlength=12)
    chroma /= chroma.sum()
    root, pah = ch[c]
    tones = {root % 12} | {m % 12 for m in pah}
    top = np.argsort(chroma)[::-1][:4]
    print(f"bar {i:2d} {c:6s} chord-tone share {sum(chroma[t] for t in tones):.2f}  top: " + " ".join(f"{PC[t]}{chroma[t]:.2f}" for t in top))
