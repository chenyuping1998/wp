#!/usr/bin/env python3
"""Acceptance gate for Bounty Blade's own sound set (design/generate_bounty_blade_audio.py).

Adapted from check_wild_alchemy_audio.py (the set this app was forked with).

Measures every file on ONE channel (left). The effects use Haas-delay stereo
widening and decorrelated reverb; averaging L and R comb-filters them and gives
wrong RMS and centroid figures. (Loudness for the win ladder is BS.1770, which
sums channel POWERS, so it is not affected.)

Checks:
  * every file the wiring needs exists, and nothing in the folder is an orphan.
    Until Sound.svelte is rewired (design/AUDIO_MAP_1114.md) the wiring is
    taken as Sound.svelte's wild_alchemy/ paths moved to bounty_blade/, plus
    the new cues listed in NEW_CUES; once it points at bounty_blade/ its own
    paths are used and a leftover wild_alchemy/ path is a failure
  * 16-bit / 44.1 kHz / stereo WAV; no clipping; peak <= -1.0 dBFS; RMS in a
    sane range per role; not shrill (energy above 6 kHz under 8 %)
  * one-shots start and end on silence; loops join without a jump
  * lengths match the beats they play on (LENGTHS)
  * groups escalate: scatter_1..5 and the five tiers get louder (tiers also
    longer), clapper_1..5 rise in pitch at an even level, kunai_hit takes sit
    within 1.5 dB of each other, score_preview_big is louder than score_preview
  * the win ladder as played (file LUFS + the per-cue volume in SPRITE_TO_CN):
    line win under BIG, every tier above the one below, full range and through
    a phone-speaker high-pass; count-up bed 3 LU under the BIG sting
  * the music decodes to its bar-exact length, sits in the sibling set's RMS
    range and loops without a jump
  * originality: no file byte-identical to any audio in any sibling app or to
    another file in this set, and no file NEAR-identical to a same-named file
    in a sibling set (normalised cross-correlation of the waveforms; band
    spectrum correlation is reported alongside)

Usage: python design/check_bounty_blade_audio.py [--report]
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import hashlib
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, lfilter, sosfilt

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "static/assets/audio"
SET = AUDIO / "bounty_blade"
SFX = SET / "sfx"
WORKSPACE = ROOT.parents[2]  # /Users/stone/stake-engine
OLD = "wild_alchemy"
LOOPS = {"coin_shimmer", "reel_tension"}
SCATTERS = [f"scatter_{i}" for i in range(1, 6)]
TIERS = ["win_tier_big", "win_tier_super", "win_tier_mega", "win_tier_epic", "win_tier_max"]
CLAPPERS = [f"clapper_{i}" for i in range(1, 6)]
KUNAI = [f"kunai_hit_{i}" for i in range(1, 4)]
NEW_CUES = [
    "volley_expand", "volley_multiplier", "kunai_throw", *KUNAI, "wild_pop",
    "duel_expand", "duel_multiplier", "duel_flash", "sword_draw", "sword_cut", "duel_fall", "duel_winner",
    "door_slide", "slash_startle", "slash_cut", "slash_multiplier", "meter_fill", "slash_unlock",
    "score_preview", "score_preview_big", "poster_tear", *CLAPPERS,
]
NEW_MUSIC = ["bgm_slash"]
# seconds (min, max) for cues tied to a beat; see design/AUDIO_MAP_1114.md
LENGTHS = {
    "score_preview": (1.68, 1.72), "score_preview_big": (1.68, 1.72),
    "kunai_throw": (0.1, 0.3), **{k: (0.15, 0.45) for k in KUNAI}, **{c: (0.1, 0.3) for c in CLAPPERS},
    "volley_expand": (0.6, 1.0), "volley_multiplier": (0.4, 0.9), "wild_pop": (0.25, 0.7),
    "duel_expand": (0.5, 1.1), "duel_multiplier": (0.4, 0.8), "duel_flash": (0.4, 0.9),
    "sword_draw": (0.35, 0.7), "sword_cut": (0.6, 1.1), "duel_fall": (0.7, 1.2), "duel_winner": (1.0, 1.6),
    "door_slide": (0.5, 0.8), "slash_startle": (0.3, 0.6), "slash_cut": (0.7, 1.2),
    "slash_multiplier": (0.4, 0.8), "meter_fill": (0.3, 0.6), "slash_unlock": (1.0, 1.7),
    "btn": (0.05, 0.2), "reel_stop": (0.1, 0.3),
}
REPORT = "--report" in sys.argv

problems: list[str] = []
notes: list[str] = []


def fail(msg: str) -> None:
    problems.append(msg)


def read_wav(path: Path):
    with wave.open(str(path)) as w:
        fmt = (w.getframerate(), w.getsampwidth(), w.getnchannels())
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float)
    x = x.reshape(-1, fmt[2]) / 32768
    return fmt, x


def decode(src: Path, tmp: str) -> np.ndarray:
    wav = Path(tmp) / (hashlib.sha1(str(src).encode()).hexdigest() + ".wav")
    subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16", str(src), str(wav)], check=True)
    x = read_wav(wav)[1]
    wav.unlink()
    return x


def measure(x: np.ndarray, sr: int = 44100) -> dict:
    left = x[:, 0]
    spectrum = np.abs(np.fft.rfft(left * np.hanning(len(left)))) ** 2
    hz = np.fft.rfftfreq(len(left), 1 / sr)
    total = max(spectrum.sum(), 1e-20)
    peak = float(np.abs(x).max())
    rms = float(np.sqrt(np.mean(left ** 2)))
    step = np.abs(np.diff(x, axis=0))
    typical = float(np.percentile(step, 99.9)) or 1e-9
    return {
        "seconds": len(left) / sr,
        "peak_db": 20 * np.log10(max(peak, 1e-12)),
        "rms_db": 20 * np.log10(max(rms, 1e-12)),
        "centroid": float((spectrum * hz).sum() / total),
        "above6k": float(spectrum[hz > 6000].sum() / total),
        "clipped": int((np.abs(x) >= 32767 / 32768).sum()),
        "edge": float(max(np.abs(x[0]).max(), np.abs(x[-1]).max())),
        "seam": float(np.abs(x[0] - x[-1]).max() / typical),
    }


# ── what the wiring references ───────────────────────────────────────────────
source = (ROOT / "src/components/Sound.svelte").read_text()
own_refs = set(re.findall(r"'(bounty_blade/[^']+)'", source))
old_refs = set(re.findall(rf"'({OLD}/[^']+)'", source))
if own_refs:
    referenced = own_refs
    if old_refs:
        fail(f"Sound.svelte still references {len(old_refs)} {OLD}/ files")
    wired = True
else:
    referenced = {r.replace(f"{OLD}/", "bounty_blade/", 1) for r in old_refs}
    referenced |= {f"bounty_blade/sfx/{c}.wav" for c in NEW_CUES}
    referenced |= {f"bounty_blade/{m}.m4a" for m in NEW_MUSIC}
    wired = False
    notes.append(f"Sound.svelte not rewired yet: checked against its {OLD}/ paths moved to bounty_blade/ "
                 f"+ {len(NEW_CUES)} new cues + {NEW_MUSIC} (design/AUDIO_MAP_1114.md)")
for rel in sorted(referenced):
    if not (AUDIO / rel).exists():
        fail(f"wiring references missing {rel}")
on_disk = {str(p.relative_to(AUDIO)) for p in SET.rglob("*") if p.is_file() and not p.name.startswith(".")}
for orphan in sorted(on_disk - referenced):
    if wired and orphan.removeprefix("bounty_blade/sfx/").removesuffix(".wav") in NEW_CUES + ["win_tier_epic"]:
        notes.append(f"{orphan} is generated but not wired yet")
        continue
    fail(f"{orphan} is generated but nothing references it")

# ── one-shots and loops ───────────────────────────────────────────────────────
metrics: dict[str, dict] = {}
for path in sorted(SFX.glob("*.wav")):
    name = path.stem
    fmt, x = read_wav(path)
    if fmt != (44100, 2, 2):
        fail(f"{name}: format {fmt}, want 44.1 kHz / 16-bit / stereo")
    m = measure(x)
    metrics[name] = m
    if m["clipped"]:
        fail(f"{name}: {m['clipped']} clipped samples")
    if m["peak_db"] > -1.0:
        fail(f"{name}: peak {m['peak_db']:.1f} dBFS above -1.0")
    if not -30 <= m["rms_db"] <= -8:
        fail(f"{name}: RMS {m['rms_db']:.1f} dB outside -30..-8")
    if m["above6k"] > 0.08:
        fail(f"{name}: {m['above6k']:.1%} of energy above 6 kHz (shrill)")
    if name in LOOPS:
        if m["seam"] > 1.0:
            fail(f"{name}: loop seam jump is {m['seam']:.2f}x the 99.9th-percentile step")
    elif m["edge"] > 0.002:
        fail(f"{name}: does not start/end on silence (edge {m['edge']:.4f})")
    if name in LENGTHS:
        lo, hi = LENGTHS[name]
        if not lo <= m["seconds"] <= hi:
            fail(f"{name}: {m['seconds']:.2f}s, want {lo}-{hi}s")

for c in NEW_CUES:
    if c not in metrics:
        fail(f"missing new cue {c}")

for group in (SCATTERS, TIERS):
    if any(g not in metrics for g in group):
        fail(f"missing members of {group}")
        continue
    rmss = [metrics[g]["rms_db"] for g in group]
    if not all(b - a >= 0.3 for a, b in zip(rmss, rmss[1:])):
        fail(f"{group[0]}..{group[-1]} RMS does not escalate: {[round(v, 1) for v in rmss]}")
lengths = [metrics[t]["seconds"] for t in TIERS if t in metrics]
if not all(b > a for a, b in zip(lengths, lengths[1:])):
    fail(f"big-win tiers are not each longer than the last: {lengths}")


def pitch_of(name: str) -> float:
    """Strongest spectral peak of the first 60 ms (left channel), Hz."""
    x = read_wav(SFX / f"{name}.wav")[1][:2646, 0]
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x)), 1 << 15))
    hz = np.fft.rfftfreq(1 << 15, 1 / 44100)
    band = (hz > 800) & (hz < 2000)
    return float(hz[band][np.argmax(spec[band])])


if all(c in metrics for c in CLAPPERS):
    pitches = [pitch_of(c) for c in CLAPPERS]
    if not all(b > a for a, b in zip(pitches, pitches[1:])):
        fail(f"clapper_1..5 do not rise in pitch: {[round(p) for p in pitches]} Hz")
    lv = [metrics[c]["rms_db"] for c in CLAPPERS]
    if max(lv) - min(lv) > 2.0:
        fail(f"clapper_1..5 levels spread {max(lv) - min(lv):.1f} dB (want an even row)")
    notes.append(f"clapper main mode: {[round(p) for p in pitches]} Hz")
if all(k in metrics for k in KUNAI):
    lv = [metrics[k]["rms_db"] for k in KUNAI]
    if max(lv) - min(lv) > 1.5:
        fail(f"kunai_hit takes spread {max(lv) - min(lv):.1f} dB")
if "score_preview" in metrics and "score_preview_big" in metrics:
    if metrics["score_preview_big"]["rms_db"] < metrics["score_preview"]["rms_db"] + 1.0:
        fail("score_preview_big is not at least 1 dB louder than score_preview")


# ── the win ladder as the player hears it ────────────────────────────────────
def _k_filters():
    def biquad(kind, gain_db, q, fc, sr=44100):
        a_ = 10 ** (gain_db / 40.0)
        w0 = 2 * np.pi * fc / sr
        alpha, c = np.sin(w0) / (2 * q), np.cos(w0)
        if kind == "shelf":
            b = [a_ * ((a_ + 1) + (a_ - 1) * c + 2 * np.sqrt(a_) * alpha), -2 * a_ * ((a_ - 1) + (a_ + 1) * c),
                 a_ * ((a_ + 1) + (a_ - 1) * c - 2 * np.sqrt(a_) * alpha)]
            a = [(a_ + 1) - (a_ - 1) * c + 2 * np.sqrt(a_) * alpha, 2 * ((a_ - 1) - (a_ + 1) * c),
                 (a_ + 1) - (a_ - 1) * c - 2 * np.sqrt(a_) * alpha]
        else:
            b, a = [(1 + c) / 2, -(1 + c), (1 + c) / 2], [1 + alpha, -2 * c, 1 - alpha]
        return np.array(b) / a[0], np.array(a) / a[0]
    return biquad("shelf", 4.0, 1 / np.sqrt(2), 1500.0), biquad("hp", 0.0, 0.5, 38.0)


_K1, _K2 = _k_filters()
_PHONE = butter(4, 350, btype="highpass", fs=44100, output="sos")


def lufs(x: np.ndarray, phone: bool = False) -> tuple[float, float]:
    """(integrated, momentary max) in LUFS."""
    if phone:
        x = sosfilt(_PHONE, x, axis=0)
    y = lfilter(*_K2, lfilter(*_K1, x, axis=0), axis=0)
    blk, hop = 17640, 4410
    if len(y) <= blk:
        v = -0.691 + 10 * np.log10(max(np.mean(y ** 2, axis=0).sum(), 1e-20))
        return v, v
    zs = np.array([np.mean(y[i : i + blk] ** 2, axis=0).sum() for i in range(0, len(y) - blk + 1, hop)])
    lj = -0.691 + 10 * np.log10(np.maximum(zs, 1e-20))
    gated = zs[lj > -70]
    rel = -0.691 + 10 * np.log10(gated.mean()) - 10
    return float(-0.691 + 10 * np.log10(zs[(lj > -70) & (lj > rel)].mean())), float(lj.max())


route = {
    m.group(1): (m.group(2), float(m.group(3) or 1.0))
    for m in re.finditer(r"^\s*(\w+):\s*\{\s*name:\s*'(\w+)'(?:,\s*volume:\s*([\d.]+))?", source, re.M)
}
loop_vol = re.search(r"playCnLoop\('coin_shimmer',\s*([\d.]+)\)", source)
LADDER = ["sfx_winlevel_small", "sfx_winlevel_big", "sfx_winlevel_superwin", "sfx_winlevel_mega",
          "sfx_winlevel_epic", "sfx_winlevel_max"]
ladder: dict[str, dict] = {}
for cue in LADDER:
    if cue not in route:
        fail(f"{cue} is not routed in SPRITE_TO_CN")
        continue
    name, vol = route[cue]
    if not (SFX / f"{name}.wav").exists():
        continue
    _, x = read_wav(SFX / f"{name}.wav")
    g = 20 * np.log10(vol)
    (fi, fm), (_, pm) = lufs(x), lufs(x, phone=True)
    ladder[cue] = {"file": name, "vol": vol, "I": fi + g, "M": fm + g, "pM": pm + g}
if len(ladder) == len(LADDER):
    line, tiers = ladder[LADDER[0]], [ladder[c] for c in LADDER[1:]]
    if line["M"] > tiers[0]["M"] - 2.0 or line["pM"] > tiers[0]["pM"] - 1.5:
        fail(f"line win is not clearly under BIG as played: line {line['M']:.1f} / phone {line['pM']:.1f}, "
             f"BIG {tiers[0]['M']:.1f} / phone {tiers[0]['pM']:.1f} LUFS momentary")
    for key, label in (("M", "momentary max"), ("pM", "phone momentary max"), ("I", "integrated")):
        values = [t[key] for t in tiers]
        if not all(b - a >= 0.5 for a, b in zip(values, values[1:])):
            fail(f"tiers do not escalate as played ({label}): {[round(float(v), 1) for v in values]}")
    if not loop_vol:
        fail("cannot find playCnLoop('coin_shimmer', <volume>) in Sound.svelte")
    else:
        _, x = read_wav(SFX / "coin_shimmer.wav")
        bed = lufs(np.tile(x, (3, 1)))[0] + 20 * np.log10(float(loop_vol.group(1)))
        ladder["coin_shimmer (loop)"] = {"file": "coin_shimmer", "vol": float(loop_vol.group(1)), "I": bed,
                                         "M": float("nan"), "pM": float("nan")}
        if bed > tiers[0]["I"] - 3.0:
            fail(f"count-up bed ({bed:.1f} LUFS as played) is not 3 LU under the BIG sting ({tiers[0]['I']:.1f})")


# ── originality helpers ──────────────────────────────────────────────────────
def xcorr_peak(a: np.ndarray, b: np.ndarray) -> float:
    """Max normalised cross-correlation of two mono signals over every lag."""
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    c = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)
    return float(np.abs(c).max() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


def band_profile(a: np.ndarray) -> np.ndarray:
    spec = np.abs(np.fft.rfft(a * np.hanning(len(a)))) ** 2
    hz = np.fft.rfftfreq(len(a), 1 / 44100)
    edges = 50 * 2 ** (np.arange(0, 28) / 3)  # third octaves 50 Hz .. 16 kHz
    return np.array([10 * np.log10(spec[(hz >= lo) & (hz < hi)].sum() + 1e-12) for lo, hi in zip(edges, edges[1:])])


def similarity(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    a, b = a[:, 0], b[:, 0]
    pa, pb = band_profile(a), band_profile(b)
    return xcorr_peak(a, b), float(np.corrcoef(pa, pb)[0, 1])


sibling_trees = [t for t in sorted(WORKSPACE.glob("wp*/apps/*/static/assets/audio")) if t.resolve() != AUDIO.resolve()]
near: list[tuple[str, str, float, float]] = []

# ── music ─────────────────────────────────────────────────────────────────────
EXPECTED = {"bgm_base": 18 * 4 * 60 / 84, "bgm_feature": 24 * 4 * 60 / 126, "bgm_slash": 8 * 4 * 60 / 126}
with tempfile.TemporaryDirectory() as tmp:
    for name, seconds in EXPECTED.items():
        src = SET / f"{name}.m4a"
        if not src.exists():
            fail(f"missing {src.name}")
            continue
        x = decode(src, tmp)
        m = measure(x)
        metrics[name] = m
        if abs(m["seconds"] - seconds) > 0.03:
            fail(f"{name}: decodes to {m['seconds']:.3f}s, want {seconds:.3f}s")
        if m["clipped"] or m["peak_db"] > -1.0:
            fail(f"{name}: peak {m['peak_db']:.1f} dBFS / {m['clipped']} clipped")
        if not -26 <= m["rms_db"] <= -19:
            fail(f"{name}: RMS {m['rms_db']:.1f} dB outside -26..-19")
        if m["seam"] > 1.0:
            fail(f"{name}: loop seam jump is {m['seam']:.2f}x the 99.9th-percentile step")
        # near-identity against the outgoing set's loop of the same name (this app and its source app)
        for other in [AUDIO / OLD / f"{name}.m4a"] + [t / OLD / f"{name}.m4a" for t in sibling_trees]:
            if other.exists() and other.resolve() != src.resolve():
                y = decode(other, tmp)
                k = min(len(x), len(y), 44100 * 20)  # first 20 s of each: enough to catch a re-render
                xc, bc = similarity(x[:k], y[:k])
                near.append((name, str(other.relative_to(WORKSPACE)), xc, bc))
                del y
                break
        del x

    # ── one-shots against every same-named sibling file ──────────────────────
    for path in sorted(SFX.glob("*.wav")):
        _, x = read_wav(path)
        for tree in sibling_trees + [AUDIO]:
            for other in tree.glob(f"*/sfx/{path.name}"):
                if other.resolve() == path.resolve():
                    continue
                try:
                    fmt, y = read_wav(other)
                except Exception:
                    continue
                if fmt[0] != 44100 or y.shape[1] != 2:
                    continue
                xc, bc = similarity(x, y)
                near.append((path.stem, str(other.relative_to(WORKSPACE)), xc, bc))

for name, other, xc, bc in near:
    if xc > 0.5 or (bc > 0.995 and xc > 0.3):
        fail(f"{name} is near-identical to {other} (xcorr {xc:.2f}, band corr {bc:.3f})")

# ── byte identity ────────────────────────────────────────────────────────────
own = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in list(SFX.glob("*.wav")) + list(SET.glob("*.m4a"))}
if len(set(own.values())) != len(own):
    fail("two files in the set are byte-identical")
sibling_hashes: dict[str, str] = {}
for tree in sibling_trees + [AUDIO / OLD]:
    for p in tree.rglob("*"):
        if p.suffix.lower() in {".wav", ".m4a", ".mp3", ".ogg", ".webm"} and p.is_file():
            sibling_hashes.setdefault(hashlib.sha256(p.read_bytes()).hexdigest(), str(p.relative_to(WORKSPACE)))
for p, digest in own.items():
    if digest in sibling_hashes:
        fail(f"{p.relative_to(AUDIO)} is byte-identical to {sibling_hashes[digest]}")

# ── report ────────────────────────────────────────────────────────────────────
if REPORT or problems:
    print(f"{'file':20} {'sec':>6} {'peak':>7} {'rmsL':>7} {'centL':>6} {'>6k':>6} {'clip':>4} {'edge':>7} {'seam':>6}")
    for name, m in metrics.items():
        print(
            f"{name:20} {m['seconds']:6.2f} {m['peak_db']:7.1f} {m['rms_db']:7.1f} {m['centroid']:6.0f} "
            f"{m['above6k']:6.1%} {m['clipped']:4d} {m['edge']:7.4f} {m['seam']:6.2f}"
        )
    print(f"byte-compared against {len(sibling_hashes)} distinct audio files in sibling apps")
    if near:
        worst = sorted(near, key=lambda r: -r[2])[:8]
        print(f"near-identity: {len(near)} same-name pairs compared; highest waveform correlations:")
        for name, other, xc, bc in worst:
            print(f"  {name:18} xcorr {xc:4.2f}  band corr {bc:5.3f}  vs {other}")
    print("win ladder as played (file LUFS + Sound.svelte volume):")
    print(f"  {'cue':22} {'file':15} {'vol':>5} {'integr':>7} {'mom.max':>7} {'phone':>7}")
    for cue, v in ladder.items():
        print(f"  {cue:22} {v['file']:15} {v['vol']:5.2f} {v['I']:7.1f} {v['M']:7.1f} {v['pM']:7.1f}")
    for n_ in notes:
        print(f"note: {n_}")

total = sum(p.stat().st_size for p in SET.rglob("*") if p.is_file())
if total > 10.5e6:
    fail(f"folder is {total / 1e6:.2f} MB, budget about 10 MB")

if problems:
    print("FAIL: Bounty Blade audio")
    for p in problems:
        print(f"  - {p}")
    sys.exit(1)
print(f"OK: {len(metrics)} Bounty Blade audio files, {total / 1e6:.2f} MB - levels, loops, lengths, escalation, "
      "win ladder as played, originality")
