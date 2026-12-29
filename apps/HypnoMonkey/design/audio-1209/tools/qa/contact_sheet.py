"""QA for design/audio-1209: a contact sheet of WAVs - per file, a dB envelope and a spectrogram (left channel).

Usage: python3 -I contact_sheet.py <folder of wav> <out.png> [names...]   (write the PNG outside out/)
"""
import sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
names = sys.argv[3:] or sorted(p.stem for p in src.glob("*.wav"))
cols = 2
rows = (len(names) + cols - 1) // cols
fig, axes = plt.subplots(rows * 2, cols, figsize=(14, 2.6 * rows), gridspec_kw={"height_ratios": [1, 1.6] * rows})
axes = np.atleast_2d(axes)
for i, n in enumerate(names):
    r, c = (i // cols) * 2, i % cols
    sr, d = wavfile.read(src / f"{n}.wav")
    x = d.astype(np.float64) / 32768
    x = x[:, 0] if x.ndim == 2 else x
    w = max(1, int(sr * 0.005))
    env = 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(w) / w, mode="same")[::w]) + 1e-6)
    t = np.arange(len(env)) * w / sr
    a = axes[r, c]
    a.plot(t, env, lw=0.7)
    a.set_ylim(-80, 0)
    a.set_xlim(0, len(x) / sr)
    a.set_title(f"{n}  {len(x) / sr:.2f}s  peak {20 * np.log10(np.abs(x).max() + 1e-9):.1f} dBFS", fontsize=8)
    a.tick_params(labelsize=6)
    a.grid(alpha=0.3)
    b = axes[r + 1, c]
    b.specgram(x, NFFT=1024, Fs=sr, noverlap=896, cmap="magma", vmin=-130, vmax=-30)
    b.set_ylim(0, 12000)
    b.tick_params(labelsize=6)
for j in range(len(names), rows * cols):
    axes[(j // cols) * 2, j % cols].axis("off")
    axes[(j // cols) * 2 + 1, j % cols].axis("off")
fig.tight_layout()
fig.savefig(dst, dpi=80)
print(dst)
