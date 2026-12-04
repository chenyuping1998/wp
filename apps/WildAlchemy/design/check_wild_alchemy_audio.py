#!/usr/bin/env python3
"""Acceptance gate for Wild Alchemy's own sound set (design/generate_wild_alchemy_audio.py).

Replaces check_hard_time_win_audio.py, which read static/assets/audio/hard_time/.

Measures every file on ONE channel (left). The effects are stereo with
decorrelated reverb and panning; averaging L and R comb-filters them and gives
wrong RMS and centroid figures.

Checks:
  * every file Sound.svelte points at exists, and every file in the folder is
    referenced (no orphan, no missing)
  * 16-bit / 44.1 kHz / stereo WAV; no clipping; peak <= -1.0 dBFS
  * one-shots start and end on silence; loops join without a jump
  * scatter_1..5 and the five big-win tiers escalate (louder, and the tiers
    each longer than the last)
  * the win ladder AS PLAYED (2026-11-12): BS.1770 loudness times the per-cue
    volume Sound.svelte uses - the line win sits under BIG, every tier is
    louder than the one below on full range AND through a phone-speaker
    high-pass, and the count-up bed stays under the BIG sting
  * not shrill: share of energy above 6 kHz stays small
  * no file is byte-identical to any audio in a sibling app, or to another
    file in this set
  * the music decodes, is the length it should be, and loops cleanly

Usage: python design/check_wild_alchemy_audio.py [--report]
"""

from __future__ import annotations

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
SET = AUDIO / "wild_alchemy"
SFX = SET / "sfx"
WORKSPACE = ROOT.parents[2]  # /Users/stone/stake-engine
LOOPS = {"coin_shimmer", "reel_tension"}
SCATTERS = [f"scatter_{i}" for i in range(1, 6)]
TIERS = ["win_tier_big", "win_tier_super", "win_tier_mega", "win_tier_epic", "win_tier_max"]
REPORT = "--report" in sys.argv

problems: list[str] = []


def fail(msg: str) -> None:
    problems.append(msg)


def read_wav(path: Path):
    with wave.open(str(path)) as w:
        fmt = (w.getframerate(), w.getsampwidth(), w.getnchannels())
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float)
    x = x.reshape(-1, fmt[2]) / 32768
    return fmt, x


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
        # loop join: the jump from last sample to first, against the 99.9th
        # percentile of ordinary sample-to-sample steps inside the file
        "seam": float(np.abs(x[0] - x[-1]).max() / typical),
    }


# ── what Sound.svelte references ──────────────────────────────────────────────
source = (ROOT / "src/components/Sound.svelte").read_text()
referenced = set(re.findall(r"'(wild_alchemy/[^']+)'", source))
if "hard_time/" in source:
    fail("Sound.svelte still references hard_time/")
for rel in sorted(referenced):
    if not (AUDIO / rel).exists():
        fail(f"Sound.svelte references missing {rel}")
on_disk = {str(p.relative_to(AUDIO)) for p in SET.rglob("*") if p.is_file()}
for orphan in sorted(on_disk - referenced):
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

for group in (SCATTERS, TIERS):
    missing = [g for g in group if g not in metrics]
    if missing:
        fail(f"missing {missing}")
        continue
    # loudness (one-channel RMS) must rise step by step through the group
    rmss = [metrics[g]["rms_db"] for g in group]
    if not all(b - a >= 0.3 for a, b in zip(rmss, rmss[1:])):
        fail(f"{group[0]}..{group[-1]} RMS does not escalate: {[round(v, 1) for v in rmss]}")
lengths = [metrics[t]["seconds"] for t in TIERS if t in metrics]
if not all(b > a for a, b in zip(lengths, lengths[1:])):
    fail(f"big-win tiers are not each longer than the last: {lengths}")

# ── the win ladder as the player hears it (2026-11-12) ───────────────────────
# v1 passed every check above with a line win LOUDER than the BIG and SUPER
# stings and a count-up bed louder than the stings it sat under: the checks
# above look at each file alone. Here: BS.1770 loudness (channel POWERS summed,
# so the decorrelated stereo does not comb-filter it) plus the per-cue volume
# Sound.svelte actually plays each file at, full range and through a 4th-order
# 350 Hz high-pass (roughly a phone speaker).
def _shelf_hp():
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


_K1, _K2 = _shelf_hp()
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
    _, x = read_wav(SFX / f"{name}.wav")
    gain = 20 * np.log10(vol)
    (fi, fm), (pi, pm) = lufs(x), lufs(x, phone=True)
    ladder[cue] = {"file": name, "vol": vol, "I": fi + gain, "M": fm + gain, "pM": pm + gain}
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

# ── music ─────────────────────────────────────────────────────────────────────
EXPECTED = {"bgm_base": 16 * 4 * 60 / 80, "bgm_feature": 16 * 4 * 60 / 104}
with tempfile.TemporaryDirectory() as tmp:
    for name, seconds in EXPECTED.items():
        src = SET / f"{name}.m4a"
        if not src.exists():
            fail(f"missing {src.name}")
            continue
        wav = Path(tmp) / f"{name}.wav"
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16", str(src), str(wav)], check=True)
        fmt, x = read_wav(wav)
        m = measure(x)
        metrics[name] = m
        if abs(m["seconds"] - seconds) > 0.03:
            fail(f"{name}: decodes to {m['seconds']:.3f}s, want {seconds:.3f}s")
        if m["clipped"] or m["peak_db"] > -1.0:
            fail(f"{name}: peak {m['peak_db']:.1f} dBFS / {m['clipped']} clipped")
        if not -26 <= m["rms_db"] <= -19:
            fail(f"{name}: RMS {m['rms_db']:.1f} dB outside the outgoing set's range")
        if m["seam"] > 1.0:
            fail(f"{name}: loop seam jump is {m['seam']:.2f}x the 99.9th-percentile step")

# ── originality ───────────────────────────────────────────────────────────────
own = {}
for p in list(SFX.glob("*.wav")) + list(SET.glob("*.m4a")) + [AUDIO / "sounds.wav"]:
    own[p] = hashlib.sha256(p.read_bytes()).hexdigest()
if len(set(own.values())) != len(own):
    fail("two files in the set are byte-identical")
sibling_hashes: dict[str, str] = {}
for tree in sorted(WORKSPACE.glob("wp*/apps/*/static/assets/audio")):
    if tree.resolve() == AUDIO.resolve():
        continue
    for p in tree.rglob("*"):
        # A later game started from this one (Bounty Blade, 2026-11-14) carries
        # copies of THIS set in its own audio/wild_alchemy/ folder and our silent
        # sounds.wav stand-in. Those are copies of us, not a borrowed sound: the
        # originality question belongs to that game's gate, not to this one.
        if "wild_alchemy" in p.relative_to(tree).parts or p.name == "sounds.wav":
            continue
        if p.suffix.lower() in {".wav", ".m4a", ".mp3", ".ogg", ".webm"} and p.is_file():
            sibling_hashes.setdefault(hashlib.sha256(p.read_bytes()).hexdigest(), str(p.relative_to(WORKSPACE)))
for p, digest in own.items():
    if digest in sibling_hashes:
        fail(f"{p.relative_to(AUDIO)} is byte-identical to {sibling_hashes[digest]}")

# ── report ────────────────────────────────────────────────────────────────────
if REPORT or problems:
    print(f"{'file':18} {'sec':>6} {'peak':>7} {'rmsL':>7} {'centL':>6} {'>6k':>6} {'clip':>4} {'edge':>7} {'seam':>6}")
    for name, m in metrics.items():
        print(
            f"{name:18} {m['seconds']:6.2f} {m['peak_db']:7.1f} {m['rms_db']:7.1f} {m['centroid']:6.0f} "
            f"{m['above6k']:6.1%} {m['clipped']:4d} {m['edge']:7.4f} {m['seam']:6.2f}"
        )
    print(f"compared against {len(sibling_hashes)} distinct audio files in sibling apps")
    print("win ladder as played (file LUFS + Sound.svelte volume):")
    print(f"  {'cue':22} {'file':15} {'vol':>5} {'integr':>7} {'mom.max':>7} {'phone':>7}")
    for cue, v in ladder.items():
        print(f"  {cue:22} {v['file']:15} {v['vol']:5.2f} {v['I']:7.1f} {v['M']:7.1f} {v['pM']:7.1f}")

if problems:
    print("FAIL: Wild Alchemy audio")
    for p in problems:
        print(f"  - {p}")
    sys.exit(1)
print(f"OK: {len(metrics)} Wild Alchemy audio files — levels, loops, escalation, win ladder as played, originality")
