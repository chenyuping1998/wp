#!/usr/bin/env python3
"""Acceptance gate for Hairpin Heat's own sound set (static/assets/audio/hairpin_heat/).

Built from recordings by new-games/hairpin-heat/audio/tools/build_hairpin_audio.py. Ported from
check_bounty_blade_audio.py (the set this app was forked with), with this game's lengths, groups and
originality sweep.

Measures every file on ONE channel (left) for RMS / centroid / pitch: the effects use Haas-delay stereo
widening, and averaging L and R comb-filters them. Loudness (the win ladder, the scatter row) is BS.1770,
which sums channel POWERS, so it is not affected.

Checks:
  * wiring: every hairpin_heat/ path Sound.svelte references exists; it references no other set's
    folder; nothing in the set is unreferenced; static/assets/audio/ holds hairpin_heat/, sounds.json
    and sounds.wav and nothing else
  * every WAV: 16-bit / 44.1 kHz / stereo; no clipping; peak <= -1.0 dBFS; RMS in -32..-8 dB; not shrill
    (energy above 6 kHz under 10 %); sound within the first 5 ms; starts and ends on silence; loops join
    without a jump (sample step at the wrap within the file's own 99.9th-percentile step, and the level
    change from the last 100 ms to the first no bigger than between neighbouring 100 ms inside the loop:
    its 90th percentile + 1 dB, at least 3 dB, so a rhythmic bed is held to its own rhythm)
  * lengths fit the beats they play on (LENGTHS); timing marks the emitters rely on: sword_cut's gear
    change at +0.10 s, slash_cut loud from its start, duel_flash / poster_tear crack in the first 60 ms
  * every one-shot still reads through a phone speaker: momentary loudness after a 350 Hz high-pass at
    most 10 dB under the full-band figure (engines and thumps live under 350 Hz)
  * groups: scatter_1..5 rise (one-channel RMS, integrated and momentary loudness); clapper_1..5 rise in
    pitch at an even level; score_preview_big at least 2 dB over score_preview
  * the win ladder as played (file loudness + the volume Sound.svelte routes it with): line win under BIG;
    BIG < SUPER < MEGA < MAX on integrated, momentary and phone-speaker loudness; the count-up bed 3 LU under
    BIG. EPIC / the win cap are not broadcast in this game: they must route to an existing file only
  * music: decodes (afconvert) to its bar-exact length, RMS -26..-19 dB, peak <= -1 dBFS, seamless loop
  * originality: no file md5-identical to any audio file under upload/*, wp*/apps/*/static/assets/audio/
    or wp*/apps/*/build/ (node_modules skipped; this game's own copies excluded and printed), none
    identical to another file of the set, none near-identical to a same-named file of another game
  * the folder fits the 12 MB budget

Usage: /Applications/anaconda3/bin/python3 design/check_hairpin_audio.py [--report]
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, lfilter, sosfilt

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "static/assets/audio"
SET_NAME = "hairpin_heat"
SET = AUDIO / SET_NAME
SFX = SET / "sfx"
WORKSPACE = ROOT.parents[2]  # /Users/stone/stake-engine
OWN_COPIES = [ROOT.relative_to(WORKSPACE).as_posix() + "/"]
# Loot Knight (2026-12-04): the set is still Hairpin Heat's, byte for byte, until the chiptune set
# (proposals/LootKnight像素地城/LOOTKNIGHT_音效需求單.md) replaces it. Those copies are skipped but printed
# as a TODO on every run; empty this list when the new set lands so the reuse check bites again.
INHERITED_SOURCES = ["wp-bounty-blade/apps/HairpinHeat/", "upload/HairpinHeat/"]
SKIP = OWN_COPIES + INHERITED_SOURCES
ALLOWED_IN_AUDIO = {SET_NAME, "sounds.json", "sounds.wav"}
AUDIO_EXT = {".wav", ".m4a", ".mp3", ".ogg", ".webm", ".aac", ".flac", ".aif", ".aiff", ".opus"}
LOOPS = {"coin_shimmer", "reel_tension"}
SCATTERS = [f"scatter_{i}" for i in range(1, 6)]
CLAPPERS = [f"clapper_{i}" for i in range(1, 6)]
TIER_CUES = ["sfx_winlevel_big", "sfx_winlevel_superwin", "sfx_winlevel_mega", "sfx_winlevel_max"]
NOT_BROADCAST = ["sfx_winlevel_epic"]  # routed, never broadcast here (Win.svelte: big, super, mega, max)
# seconds (min, max), from the code timelines (CarRun / carTimeline, DuelReel, SlashReel, SlashMeter,
# REF_TIMING); new-games/hairpin-heat/audio/preview_1125.txt lays them out in the game's order
LENGTHS = {
    "btn": (0.05, 0.2), "spin": (0.25, 0.8), **{c: (0.1, 0.3) for c in CLAPPERS}, "reel_stop_block": (0.3, 0.7),
    "multiplier_stamp": (0.3, 0.8), **{s: (0.6, 1.3) for s in SCATTERS},
    "wild_charge": (0.6, 1.0),        # omen 0.6 s before the launch
    "volley_expand": (1.0, 1.8),      # launch + the drive (the car moves 0.6 s in, 5 cells x 0.14 s)
    "wild_pop": (0.15, 0.4),          # every 0.14 s (turbo 0.08 s)
    "volley_multiplier": (0.4, 0.9),
    "duel_expand": (0.9, 1.3),        # t=0 .. the flash at 1.20
    "duel_multiplier": (0.4, 0.8), "duel_flash": (0.4, 0.9),
    "sword_draw": (0.4, 0.7),         # GO 1.25 .. the decision cue at 1.85
    "sword_cut": (0.7, 1.2), "duel_fall": (0.6, 1.2), "duel_winner": (1.0, 1.6),
    "door_slide": (0.5, 0.8),         # 0.45 .. the pops at 1.15
    "slash_startle": (0.3, 0.6), "slash_cut": (0.8, 1.3), "slash_multiplier": (0.4, 0.8),
    "meter_fill": (0.15, 0.45),       # every 0.14 s as the sparks land
    "slash_unlock": (1.0, 1.7),
    "score_preview": (1.65, 1.75), "score_preview_big": (1.65, 1.75),  # REF_TIMING.scorePreview 1.7 s
    "poster_tear": (0.3, 0.8), "plus_spins": (0.8, 1.3), "line_win": (0.5, 1.0), "board_number": (0.7, 1.2),
    "feature_bell": (0.8, 1.8), "fs_intro": (1.4, 2.2), "fs_outro": (1.4, 2.2), "wild_release": (0.9, 1.5),
    "win_tier_big": (1.0, 1.8), "win_tier_super": (1.2, 2.0), "win_tier_mega": (1.4, 2.3), "win_tier_max": (1.8, 3.0),
    "coin_shimmer": (1.4, 2.4), "reel_tension": (1.2, 2.0), "cast_nod": (0.12, 0.4), "cast_pump": (0.25, 0.6), "cast_land": (0.15, 0.45),
}
MUSIC = {"bgm_base": 32 * 4 * 60 / 112, "bgm_feature": 32 * 4 * 60 / 140, "bgm_slash": 16 * 4 * 60 / 168}
BUDGET = 12e6
REPORT = "--report" in sys.argv

problems: list[str] = []
notes: list[str] = []


def fail(msg: str) -> None:
    problems.append(msg)


def read_wav(path: Path):
    with wave.open(str(path)) as w:
        fmt = (w.getframerate(), w.getsampwidth(), w.getnchannels())
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float)
    return fmt, x.reshape(-1, fmt[2]) / 32768


def ffmpeg_exe() -> str:
    """ffmpeg for machines without afconvert: $FFMPEG, PATH, imageio_ffmpeg, or the math-sdk venv's copy."""
    exe = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    sdk = Path(__file__).resolve().parents[4] / "math-sdk/env/Lib/site-packages/imageio_ffmpeg/binaries"
    hits = sorted(sdk.glob("ffmpeg-*.exe"))
    if not hits:
        sys.exit("check_hairpin_audio: no afconvert and no ffmpeg (set FFMPEG=path/to/ffmpeg)")
    return str(hits[0])


def decode(src: Path, tmp: str) -> np.ndarray:
    wav = Path(tmp) / (hashlib.sha1(str(src).encode()).hexdigest() + ".wav")
    if shutil.which("afconvert"):
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16", str(src), str(wav)], check=True)
    else:
        # Windows (Loot Knight 2026-12-04): no afconvert; ffmpeg keeps the rate and channels the same way
        subprocess.run([ffmpeg_exe(), "-v", "error", "-y", "-i", str(src), "-acodec", "pcm_s16le", str(wav)], check=True)
    x = read_wav(wav)[1]
    wav.unlink()
    return x


def measure(x: np.ndarray, sr: int = 44100) -> dict:
    left = x[:, 0]
    spectrum = np.abs(np.fft.rfft(left * np.hanning(len(left)))) ** 2
    hz = np.fft.rfftfreq(len(left), 1 / sr)
    total = max(spectrum.sum(), 1e-20)
    peak = float(np.abs(x).max())
    step = np.abs(np.diff(x, axis=0))
    typical = float(np.percentile(step, 99.9)) or 1e-9
    first5 = float(np.abs(x[: int(0.005 * sr)]).max())
    last5 = float(np.abs(x[-int(0.005 * sr):]).max())
    return {
        "seconds": len(left) / sr,
        "peak_db": 20 * np.log10(max(peak, 1e-12)),
        "rms_db": 20 * np.log10(max(float(np.sqrt(np.mean(left ** 2))), 1e-12)),
        "centroid": float((spectrum * hz).sum() / total),
        "above6k": float(spectrum[hz > 6000].sum() / total),
        "clipped": int((np.abs(x) >= 32767 / 32768).sum()),
        "edge": float(max(np.abs(x[0]).max(), np.abs(x[-1]).max())),
        "first5_db": 20 * np.log10(max(first5, 1e-12)),
        "last5": last5,
        "seam": float(np.abs(x[0] - x[-1]).max() / typical),
    }


# ── loudness (BS.1770) ───────────────────────────────────────────────────────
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
    """(integrated, momentary max) LUFS."""
    if phone:
        x = sosfilt(_PHONE, x, axis=0)
    y = lfilter(*_K2, lfilter(*_K1, x, axis=0), axis=0)
    blk, hop = 17640, 4410
    if len(y) <= blk:
        v = -0.691 + 10 * np.log10(max(np.mean(y ** 2, axis=0).sum(), 1e-20))
        return v, v
    zs = np.array([np.mean(y[i: i + blk] ** 2, axis=0).sum() for i in range(0, len(y) - blk + 1, hop)])
    lj = -0.691 + 10 * np.log10(np.maximum(zs, 1e-20))
    gated = zs[lj > -70]
    rel = -0.691 + 10 * np.log10(gated.mean()) - 10
    return float(-0.691 + 10 * np.log10(zs[(lj > -70) & (lj > rel)].mean())), float(lj.max())


# ── what the wiring references ───────────────────────────────────────────────
source = (ROOT / "src/components/Sound.svelte").read_text(encoding="utf-8")
referenced = set(re.findall(rf"'({SET_NAME}/[^']+)'", source))
foreign = {r for r in re.findall(r"'([A-Za-z0-9_\-]+/[^']+\.(?:wav|m4a|mp3|ogg))'", source)
           if not r.startswith(SET_NAME + "/")}
if not referenced:
    fail(f"Sound.svelte references no {SET_NAME}/ file")
for r in sorted(foreign):
    fail(f"Sound.svelte references another set's file: {r}")
for rel in sorted(referenced):
    if not (AUDIO / rel).exists():
        fail(f"Sound.svelte references missing {rel}")
files_block = re.search(r"CN_SFX_FILES[^=]*=\s*\{([\s\S]*?)\n\t\};", source)
cn_files = dict(re.findall(r"^\s*(\w+):\s*'([^']+)'", files_block.group(1), re.M)) if files_block else {}
if not cn_files:
    fail("cannot read CN_SFX_FILES in Sound.svelte")
for key, rel in cn_files.items():
    if not rel.startswith(SET_NAME + "/"):
        fail(f"CN_SFX_FILES.{key} -> {rel} is not a {SET_NAME}/ file")
aliases = {k: v for k, v in cn_files.items() if Path(v).stem != k}
on_disk = {p.relative_to(AUDIO).as_posix() for p in SET.rglob("*") if p.is_file() and not p.name.startswith(".")}
for orphan in sorted(on_disk - referenced):
    fail(f"{orphan} is in the set but nothing references it")
for entry in sorted(AUDIO.iterdir()):
    if entry.name.startswith("."):
        continue
    if entry.name not in ALLOWED_IN_AUDIO:
        fail(f"static/assets/audio/{entry.name} is not this game's set (only {sorted(ALLOWED_IN_AUDIO)})")

# ── one-shots and loops ──────────────────────────────────────────────────────
metrics: dict[str, dict] = {}
waves: dict[str, np.ndarray] = {}
for path in sorted(SFX.glob("*.wav")):
    name = path.stem
    fmt, x = read_wav(path)
    if fmt != (44100, 2, 2):
        fail(f"{name}: format {fmt}, want 44.1 kHz / 16-bit / stereo")
    m = measure(x)
    metrics[name] = m
    waves[name] = x
    if m["clipped"]:
        fail(f"{name}: {m['clipped']} clipped samples")
    if m["peak_db"] > -1.0:
        fail(f"{name}: peak {m['peak_db']:.1f} dBFS above -1.0")
    if not -32 <= m["rms_db"] <= -8:
        fail(f"{name}: RMS {m['rms_db']:.1f} dB outside -32..-8")
    if m["above6k"] > 0.10:
        fail(f"{name}: {m['above6k']:.1%} of energy above 6 kHz (shrill)")
    if name in LOOPS:
        if m["seam"] > 1.0:
            fail(f"{name}: loop seam jump is {m['seam']:.2f}x the 99.9th-percentile step")
        k = int(0.1 * 44100)
        lv = [20 * np.log10(np.sqrt(np.mean(x[i: i + k, 0] ** 2)) + 1e-12) for i in range(0, len(x) - k + 1, k)]
        inside = np.abs(np.diff(lv))
        allowed = max(3.0, float(np.percentile(inside, 90)) + 1.0)
        head = lv[0]
        tail = 20 * np.log10(np.sqrt(np.mean(x[-k:, 0] ** 2)) + 1e-12)
        notes.append(f"{name} (loop): seam step {m['seam']:.2f}x; level last -> first 100 ms {tail:.1f} -> {head:.1f} dB "
                     f"({head - tail:+.1f}, allowed {allowed:.1f} from its own neighbouring windows)")
        if abs(head - tail) > allowed:
            fail(f"{name}: loop level jumps {head - tail:+.1f} dB across the seam (allowed {allowed:.1f})")
    else:
        if m["first5_db"] < min(-40.0, m["peak_db"] - 30.0):
            fail(f"{name}: nothing in the first 5 ms ({m['first5_db']:.1f} dBFS)")
        if m["edge"] > 0.002:
            fail(f"{name}: does not start/end on silence (edge {m['edge']:.4f})")
        if m["last5"] > 0.004:
            fail(f"{name}: tail not clean (last 5 ms reach {m['last5']:.4f})")
    if name in LENGTHS:
        lo, hi = LENGTHS[name]
        if not lo <= m["seconds"] <= hi:
            fail(f"{name}: {m['seconds']:.2f}s, want {lo}-{hi}s")
    else:
        fail(f"{name}: no length rule (add it to LENGTHS with the beat it plays on)")
for name in LENGTHS:
    if name not in metrics:
        fail(f"missing {name}.wav")


def env_db(x: np.ndarray, ms: float) -> np.ndarray:
    w = int(ms / 1000 * 44100)
    return 10 * np.log10(np.convolve(x[:, 0] ** 2, np.ones(w) / w, mode="same") + 1e-20)


def onset_strength_peak(x: np.ndarray, lo: float, hi: float) -> float:
    """Time (s) of the sharpest broadband rise (5 ms frames) between lo and hi."""
    e = env_db(x, 5)[:: 220]
    d = np.diff(e)
    a, b = int(lo / 0.005), int(hi / 0.005)
    return (a + int(np.argmax(d[a:b])) + 1) * 0.005


# timing marks the emitters rely on (AUDIO: the code fires these files that much early)
if "sword_cut" in waves:
    at = onset_strength_peak(waves["sword_cut"], 0.04, 0.3)
    notes.append(f"sword_cut gear change at +{at:.3f}s (DuelReel fires it 0.10 s before the decision)")
    if abs(at - 0.10) > 0.04:
        fail(f"sword_cut: the gear change lands at +{at:.2f}s, want +0.10 (DuelReel fires it at decide - 0.10)")
if "slash_cut" in waves:
    e = env_db(waves["slash_cut"], 50)
    at = int(np.argmax(e)) / 44100
    notes.append(f"slash_cut loudest at +{at:.3f}s (fired 0.07 s before the car crosses; loud from its start, "
                 f"within {e.max() - e[: 2205].max():.1f} dB at 0-50 ms)")
    if at > 0.3:
        fail(f"slash_cut: the pass-by peaks at +{at:.2f}s, want it in the first 0.3 s (fired at cut - 0.07)")
for name in ("duel_flash", "poster_tear"):
    if name in waves:
        at = int(np.argmax(env_db(waves[name], 10))) / 44100
        notes.append(f"{name} crack at +{at:.3f}s")
        if at > 0.06:
            fail(f"{name}: its crack lands at +{at:.2f}s, want it in the first 60 ms (it marks the flash / the cover)")

# ── phone speaker ────────────────────────────────────────────────────────────
phone_loss = {}
for name, x in waves.items():
    if name in LOOPS:
        continue
    _, full_m = lufs(x)
    _, phone_m = lufs(x, phone=True)
    phone_loss[name] = full_m - phone_m
    if full_m - phone_m > 10.0:
        fail(f"{name}: loses {full_m - phone_m:.1f} dB through a phone speaker (350 Hz high-pass), want <= 10")
if phone_loss:
    worst = sorted(phone_loss.items(), key=lambda kv: -kv[1])[:5]
    notes.append("phone-speaker loss, worst five: " + ", ".join(f"{k} {v:.1f} dB" for k, v in worst)
                 + f"; median {float(np.median(list(phone_loss.values()))):.1f} dB")

# ── groups ───────────────────────────────────────────────────────────────────
if all(s in waves for s in SCATTERS):
    rmss = [metrics[s]["rms_db"] for s in SCATTERS]
    lus = [lufs(waves[s]) for s in SCATTERS]
    for label, vals in (("RMS", rmss), ("integrated LUFS", [v[0] for v in lus]), ("momentary LUFS", [v[1] for v in lus])):
        if not all(b - a >= 0.3 for a, b in zip(vals, vals[1:])):
            fail(f"scatter_1..5 {label} does not rise: {[round(v, 1) for v in vals]}")
    notes.append("scatter_1..5 integrated LUFS " + " ".join(f"{v[0]:.1f}" for v in lus)
                 + " | momentary " + " ".join(f"{v[1]:.1f}" for v in lus)
                 + " | RMS(L) " + " ".join(f"{v:.1f}" for v in rmss))
else:
    fail("missing members of scatter_1..5")


def pitch_of(x: np.ndarray, lo: float = 200.0, hi: float = 2500.0) -> float:
    """Strongest spectral peak of the first 60 ms (left channel), Hz."""
    seg = x[:2646, 0]
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 1 << 15))
    f = np.fft.rfftfreq(1 << 15, 1 / 44100)
    band = (f > lo) & (f < hi)
    return float(f[band][np.argmax(spec[band])])


if all(c in waves for c in CLAPPERS):
    pitches = [pitch_of(waves[c]) for c in CLAPPERS]
    if not all(b > a for a, b in zip(pitches, pitches[1:])):
        fail(f"clapper_1..5 do not rise in pitch: {[round(p) for p in pitches]} Hz")
    lv = [metrics[c]["rms_db"] for c in CLAPPERS]
    if max(lv) - min(lv) > 2.0:
        fail(f"clapper_1..5 levels spread {max(lv) - min(lv):.1f} dB (want an even row)")
    notes.append(f"clapper main peak: {[round(p) for p in pitches]} Hz, RMS spread {max(lv) - min(lv):.1f} dB")
if "score_preview" in waves and "score_preview_big" in waves:
    d_rms = metrics["score_preview_big"]["rms_db"] - metrics["score_preview"]["rms_db"]
    d_lu = lufs(waves["score_preview_big"])[0] - lufs(waves["score_preview"])[0]
    notes.append(f"score_preview_big over score_preview: RMS +{d_rms:.1f} dB, integrated +{d_lu:.1f} LU")
    if d_rms < 2.0 or d_lu < 2.0:
        fail(f"score_preview_big is not 2 dB over score_preview (RMS {d_rms:+.1f}, LUFS {d_lu:+.1f})")

# ── the win ladder as the player hears it ────────────────────────────────────
route = {
    m.group(1): (m.group(2), float(m.group(3) or 1.0))
    for m in re.finditer(r"^\s*(\w+):\s*\{\s*name:\s*'(\w+)'(?:,\s*volume:\s*([\d.]+))?", source, re.M)
}


def wave_of(cue_name: str):
    rel = cn_files.get(cue_name)
    if not rel or not (AUDIO / rel).exists():
        return None, None
    return Path(rel).stem, read_wav(AUDIO / rel)[1]


ladder: dict[str, dict] = {}
for cue in ["sfx_winlevel_small"] + TIER_CUES:
    if cue not in route:
        fail(f"{cue} is not routed in SPRITE_TO_CN")
        continue
    name, vol = route[cue]
    stem, x = wave_of(name)
    if x is None:
        fail(f"{cue} -> {name} has no file")
        continue
    g = 20 * np.log10(vol)
    (fi, fm), (_, pm) = lufs(x), lufs(x, phone=True)
    ladder[cue] = {"file": stem, "vol": vol, "I": fi + g, "M": fm + g, "pM": pm + g}
for cue in NOT_BROADCAST:
    if cue in route:
        name, _ = route[cue]
        stem, x = wave_of(name)
        if x is None:
            fail(f"{cue} -> {name} has no file")
        else:
            notes.append(f"{cue} is routed to {name} ({stem}.wav) but never broadcast: not a rung")
if len(ladder) == 1 + len(TIER_CUES):
    line, tiers = ladder["sfx_winlevel_small"], [ladder[c] for c in TIER_CUES]
    if line["M"] > tiers[0]["M"] - 2.0 or line["pM"] > tiers[0]["pM"] - 1.5:
        fail(f"line win is not clearly under BIG as played: line {line['M']:.1f} / phone {line['pM']:.1f}, "
             f"BIG {tiers[0]['M']:.1f} / phone {tiers[0]['pM']:.1f} LUFS momentary")
    for key, label in (("M", "momentary max"), ("pM", "phone momentary max"), ("I", "integrated")):
        values = [t[key] for t in tiers]
        if not all(b - a >= 0.5 for a, b in zip(values, values[1:])):
            fail(f"tiers do not escalate as played ({label}): {[round(float(v), 1) for v in values]}")
    lengths = [metrics[t["file"]]["seconds"] for t in tiers if t["file"] in metrics]
    if not all(b > a for a, b in zip(lengths, lengths[1:])):
        fail(f"big-win tiers are not each longer than the last: {lengths}")
    loop_vol = re.search(r"playCnLoop\('coin_shimmer',\s*([\d.]+)\)", source)
    if not loop_vol:
        fail("cannot find playCnLoop('coin_shimmer', <volume>) in Sound.svelte")
    elif "coin_shimmer" in waves:
        bed = lufs(np.tile(waves["coin_shimmer"], (3, 1)))[0] + 20 * np.log10(float(loop_vol.group(1)))
        ladder["coin_shimmer (loop)"] = {"file": "coin_shimmer", "vol": float(loop_vol.group(1)), "I": bed,
                                         "M": float("nan"), "pM": float("nan")}
        if bed > tiers[0]["I"] - 3.0:
            fail(f"count-up bed ({bed:.1f} LUFS as played) is not 3 LU under the BIG sting ({tiers[0]['I']:.1f})")


# ── originality ──────────────────────────────────────────────────────────────
def xcorr_peak(a: np.ndarray, b: np.ndarray) -> float:
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    c = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)
    return float(np.abs(c).max() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


def band_profile(a: np.ndarray) -> np.ndarray:
    spec = np.abs(np.fft.rfft(a * np.hanning(len(a)))) ** 2
    hz = np.fft.rfftfreq(len(a), 1 / 44100)
    edges = 50 * 2 ** (np.arange(0, 28) / 3)
    return np.array([10 * np.log10(spec[(hz >= lo) & (hz < hi)].sum() + 1e-12) for lo, hi in zip(edges, edges[1:])])


def similarity(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    a, b = a[:, 0], b[:, 0]
    return xcorr_peak(a, b), float(np.corrcoef(band_profile(a), band_profile(b))[0, 1])


def md5_of(p: Path) -> str:
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


roots = sorted(WORKSPACE.glob("upload/*")) + sorted(WORKSPACE.glob("wp*/apps/*/static/assets/audio")) + \
    sorted(WORKSPACE.glob("wp*/apps/*/build"))
others: list[Path] = []
for r in roots:
    rel = r.relative_to(WORKSPACE).as_posix() + "/"  # posix: Windows paths would never match the prefixes
    if any(rel.startswith(e) for e in SKIP):
        continue
    for dirpath, dirnames, filenames in os.walk(r):
        dirnames[:] = [d for d in dirnames if d != "node_modules"]
        others += [Path(dirpath) / f for f in filenames if Path(f).suffix.lower() in AUDIO_EXT]
own = {p: md5_of(p) for p in sorted(SET.rglob("*")) if p.is_file() and p.suffix.lower() in AUDIO_EXT}
if len(set(own.values())) != len(own):
    fail("two files in the set are byte-identical")
other_md5: dict[str, str] = {}
for p in others:
    other_md5.setdefault(md5_of(p), str(p.relative_to(WORKSPACE)))
md5_hits = [(p, other_md5[d]) for p, d in own.items() if d in other_md5]
for p, o in md5_hits:
    fail(f"{p.relative_to(AUDIO)} is md5-identical to {o}")
notes.append(f"md5: {len(own)} files of the set vs {len(others)} audio files of other games "
             f"({len(other_md5)} distinct): {len(md5_hits)} identical; excluded own copies: {', '.join(SKIP)}")

near: list[tuple[str, str, float, float]] = []
other_trees = [t for t in sorted(WORKSPACE.glob("wp*/apps/*/static/assets/audio"))
               if not any((t.relative_to(WORKSPACE).as_posix() + "/").startswith(e) for e in SKIP)]
for path in sorted(SFX.glob("*.wav")):
    x = waves[path.stem]
    for tree in other_trees:
        for other in tree.glob(f"*/sfx/{path.name}"):
            try:
                fmt, y = read_wav(other)
            except Exception:
                continue
            if fmt[0] != 44100 or y.shape[1] != 2:
                continue
            xc, bc = similarity(x, y)
            near.append((path.stem, str(other.relative_to(WORKSPACE)), xc, bc))

# ── music ────────────────────────────────────────────────────────────────────
with tempfile.TemporaryDirectory() as tmp:
    for name, seconds in MUSIC.items():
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
        k = min(len(x), 44100 * 20)
        for tree in other_trees:
            for other in tree.glob(f"*/{name}.m4a"):
                y = decode(other, tmp)
                kk = min(k, len(y))
                xc, bc = similarity(x[:kk], y[:kk])
                near.append((name, str(other.relative_to(WORKSPACE)), xc, bc))
                del y
        del x

for name, other, xc, bc in near:
    if xc > 0.5 or (bc > 0.995 and xc > 0.3):
        fail(f"{name} is near-identical to {other} (xcorr {xc:.2f}, band corr {bc:.3f})")

# ── report ───────────────────────────────────────────────────────────────────
total = sum(p.stat().st_size for p in SET.rglob("*") if p.is_file())
if total > BUDGET:
    fail(f"set is {total / 1e6:.2f} MB, budget {BUDGET / 1e6:.0f} MB")
if REPORT or problems:
    print(f"{'file':20} {'sec':>6} {'peak':>7} {'rmsL':>7} {'centL':>6} {'>6k':>6} {'clip':>4} {'5ms':>6} {'edge':>7} {'seam':>6}")
    for name, m in metrics.items():
        print(f"{name:20} {m['seconds']:6.2f} {m['peak_db']:7.1f} {m['rms_db']:7.1f} {m['centroid']:6.0f} "
              f"{m['above6k']:6.1%} {m['clipped']:4d} {m['first5_db']:6.1f} {m['edge']:7.4f} {m['seam']:6.2f}")
    if near:
        worst = sorted(near, key=lambda r: -r[2])[:8]
        print(f"near-identity: {len(near)} same-name pairs compared; highest waveform correlations:")
        for name, other, xc, bc in worst:
            print(f"  {name:18} xcorr {xc:4.2f}  band corr {bc:5.3f}  vs {other}")
    print("win ladder as played (file LUFS + Sound.svelte volume):")
    print(f"  {'cue':22} {'file':15} {'vol':>5} {'integr':>7} {'mom.max':>7} {'phone':>7}")
    for cue, v in ladder.items():
        print(f"  {cue:22} {v['file']:15} {v['vol']:5.2f} {v['I']:7.1f} {v['M']:7.1f} {v['pM']:7.1f}")
    for k, v in sorted(aliases.items()):
        print(f"alias: {k} -> {v} (no file of its own; never played as itself)")
    for n_ in notes:
        print(f"note: {n_}")
if INHERITED_SOURCES:
    print(f"!! TODO (Loot Knight): audio is still Hairpin Heat's; reuse check skips {', '.join(INHERITED_SOURCES)}")
if problems:
    print("FAIL: Hairpin Heat audio")
    for p in problems:
        print(f"  - {p}")
    sys.exit(1)
print(f"OK: {len(metrics)} Hairpin Heat audio files, {total / 1e6:.2f} MB - levels, loops, lengths, escalation, "
      f"win ladder as played, md5 vs {len(others)} other-game files, near-identity, wiring")
