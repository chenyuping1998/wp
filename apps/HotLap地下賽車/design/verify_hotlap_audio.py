"""Checks design/source/hotlap_audio/out against manifest.json: length, peak, level, 1 kHz share, loop seam, beat grid. Exit 1 on failure."""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
sys.path.insert(0, str(Path(__file__).parent)); import build_hotlap_audio as h
bad = []; M = json.loads((h.SRC / "manifest.json").read_text("utf-8"))
def need(ok, msg):
    if not ok: bad.append(msg)
for n, m in M.items():
    x, sr = sf.read(h.OUT / f"{n}.ogg", always_2d=True); pk = 20 * np.log10(np.abs(x).max()); lv = h.lufsish(x); hi = h.above1k(x)
    need(sr == 44100, f"{n} rate"); need(pk <= -.5, f"{n} peak {pk:.1f}")
    if n.startswith("voice_"): need(0 < len(x) <= 2 * sr, f"{n} dialogue duration")
    if m.get("important"): need(hi >= 25, f"{n} only {hi}% above 1 kHz")
    print(f"{n:14s} {len(x)/sr:6.2f}s peak {pk:5.1f} level {lv:5.1f} >1k {hi:3d}%")
    if m.get("loop"):
        need(len(x) == m["samples"], f"{n} length {len(x)} != {m['samples']}")
        d = np.abs(np.diff(np.r_[x[-2205:], x[:2205]], axis=0)).max(1); need(d[2204] <= np.percentile(d, 99.9) * 1.05, f"{n} seam click"); print("   seam step", round(d[2204], 4), "nearby max", round(d.max(), 4))
        if "beat" not in m: continue
        y = x.mean(1); e = np.add.reduceat(y ** 2, np.arange(0, len(y), 441)); f = np.maximum(0, np.diff(np.log(e + 1e-6))); g = m["beat"] * 100
        print("   onset strength on beat / off grid", round(np.mean([f[int(round(k * g)) - 1:int(round(k * g)) + 2].max() for k in range(1, m["beats"])]), 2), round(np.mean([f[int(round((k + .37) * g)) - 1:int(round((k + .37) * g)) + 2].max() for k in range(1, m["beats"] - 1)]), 2))
        print("   level per 4 bars", [round(h.lufsish(p), 1) for p in np.array_split(x, 8)]); s = np.abs(np.fft.rfft(y)) ** 2; q = np.fft.rfftfreq(len(y), 1 / sr); print("   bands % <120 <400 <1k <4k >4k", [round(100 * s[(q >= a) & (q < b)].sum() / s.sum()) for a, b in ((0, 120), (120, 400), (400, 1000), (1000, 4000), (4000, 22050))]); print("   L/R correlation", round(np.corrcoef(x.T)[0, 1], 2))
need(sum(p.stat().st_size for p in h.OUT.glob("*.ogg")) <= 6_000_000, "over 6 MB"); need({p.stem for p in h.OUT.glob("*.ogg")} == set(M), "out/ and manifest differ")
L = {l["output_filename"] for l in json.loads((h.SRC / "LICENSES.json").read_text("utf-8"))}; need(all(s in L for m in M.values() for s in m["sources"]), "source without a licence line")
print("FAIL" if bad else "OK", bad); sys.exit(bool(bad))
