#!/usr/bin/env python3
"""Phone previews for the v2 win sounds (generate_wild_alchemy_win_v2.py).

Writes to new-games/wild-alchemy/audio-win-v2/preview/ (outside the app, never
shipped), AAC .m4a so an iPhone or Android phone plays them as they are:

  01_line_win.m4a .. 09_win_cap.m4a   each NEW sound once, at the volume
                                      Sound.svelte plays it (coin loop x3)
  10_line_win_variants.m4a            the optional per-line-count idea (a/b/c)
  before_after_reel.m4a               every cue: spoken label, OLD, NEW; then
                                      both five-tier ladders back to back
  in_game_before.m4a / in_game_after.m4a
                                      the base music with three paying spins, a
                                      BIG and an EPIC banner (sting + count-up
                                      bed for 3.73 s, hard-stopped like
                                      Sound.svelte does), then the free-game
                                      result over the feature music
  cue_list.txt                        what is where, in both languages

Every cue is scaled by its SPRITE_TO_CN volume (read from Sound.svelte), the
music by 1.0 (music and effects share the same default setting, 75 %), and a
whole file by ONE gain only, so the balance heard is the game's.

Spoken labels: macOS `say -v Meijia` (local system voice, Taiwanese Mandarin).
Old files: new-games/wild-alchemy/audio-win-v2/old/ (the v1 set, backed up
before v2 was written).

Run: /Applications/anaconda3/bin/python3 design/build_win_v2_preview.py
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_wild_alchemy_win_v2 as v2  # noqa: E402

SR = v2.SR
APP = v2.ROOT
WORK = APP.parents[2] / "new-games/wild-alchemy/audio-win-v2"
OLD = WORK / "old"
OUT = WORK / "preview"
NEW = v2.SFX
MUSIC = APP / "static/assets/audio/wild_alchemy"

ORDER = [
    ("line_win", "sfx_winlevel_small", "一般連線獎", "line win (every paying spin)"),
    ("win_tier_big", "sfx_winlevel_big", "大獎第一級", "BIG WIN (25x)"),
    ("win_tier_super", "sfx_winlevel_superwin", "大獎第二級", "SUPER WIN (50x)"),
    ("win_tier_mega", "sfx_winlevel_mega", "大獎第三級", "MEGA WIN (100x)"),
    ("win_tier_epic", "sfx_winlevel_epic", "大獎第四級", "EPIC WIN (200x)"),
    ("win_tier_max", "sfx_winlevel_max", "最高獎", "MAX WIN (20,000x)"),
    ("coin_shimmer", None, "大獎計分循環音", "count-up bed (loop, played 2x)"),
    ("fs_outro", "sfx_youwon_panel", "免費遊戲結算", "free-game result panel"),
    ("win_cap", "sfx_winlevel_end", "封頂", "max-win stop"),
]
BANNER_S = 0.09 + 2.34 + 1.3  # Win.svelte: impact hold + count-up + hold, then winLevelSoundsStop


# ── io ───────────────────────────────────────────────────────────────────────

def read(path: Path) -> np.ndarray:
    with warnings.catch_warnings():  # afconvert/say add a chunk scipy does not parse
        warnings.simplefilter("ignore")
        sr, x = wavfile.read(path)
    assert sr == SR, (path, sr)
    x = x.astype(float) / 32768 if x.dtype == np.int16 else x.astype(float)
    return np.column_stack((x, x)) if x.ndim == 1 else x


def decode(m4a: Path, tmp: Path) -> np.ndarray:
    wav = tmp / (m4a.stem + "_dec.wav")
    subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@44100", str(m4a), str(wav)], check=True)
    return read(wav)


def encode(x: np.ndarray, name: str, tmp: Path) -> Path:
    wav = tmp / f"{name}.wav"
    wavfile.write(wav, SR, v2.to_int16(x))
    dest = OUT / f"{name}.m4a"
    subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "192000", str(wav), str(dest)], check=True)
    back = decode(dest, tmp)
    print(f"  {dest.relative_to(WORK.parent)}  {len(x) / SR:5.1f}s  decoded peak {20 * np.log10(np.abs(back).max()):5.1f} dBFS")
    return dest


def routing() -> tuple[dict[str, float], float]:
    source = (APP / "src/components/Sound.svelte").read_text()
    vols = {
        m.group(1): float(m.group(3) or 1.0)
        for m in re.finditer(r"^\s*(\w+):\s*\{\s*name:\s*'(\w+)'(?:,\s*volume:\s*([\d.]+))?", source, re.M)
    }
    loop = float(re.search(r"playCnLoop\('coin_shimmer',\s*([\d.]+)\)", source).group(1))
    return vols, loop


def silence(seconds: float) -> np.ndarray:
    return np.zeros((v2.n_of(seconds), 2))


def fade_tail(x: np.ndarray, seconds: float) -> np.ndarray:
    x = x.copy()
    f = v2.n_of(seconds)
    x[-f:] *= np.linspace(1, 0, f)[:, None]
    return x


def label(text: str, tmp: Path) -> np.ndarray:
    """A spoken label, trimmed, at about -20 LUFS momentary."""
    wav = tmp / "label.wav"
    subprocess.run(["say", "-v", "Meijia", "-r", "185", "-o", str(wav), "--file-format=WAVE",
                    "--data-format=LEI16@44100", text], check=True)
    x = read(wav)
    lvl = np.abs(x[:, 0])
    on = np.nonzero(lvl > 0.01)[0]
    x = x[max(0, on[0] - 400) : on[-1] + 2000]
    x = x * v2.db(-20.0 - v2.loudness(x)[1])
    return v2.ramp_env(len(x), 0.005, 0.02)[:, None] * x


# ── pieces ───────────────────────────────────────────────────────────────────

def cue_audio(name: str, folder: Path, vols, loop_vol) -> np.ndarray:
    x = read(folder / f"{name}.wav")
    if name == "coin_shimmer":
        return fade_tail(np.tile(x, (2, 1)), 0.03) * loop_vol
    sprite = next(s for n, s, *_ in ORDER if n == name)
    return x * vols[sprite]


class Reel:
    def __init__(self):
        self.parts: list[np.ndarray] = []
        self.t = 0.0
        self.log: list[str] = []

    def add(self, x: np.ndarray, note: str | None = None) -> None:
        if note:
            m, s = divmod(self.t, 60)
            self.log.append(f"{int(m)}:{s:04.1f}  {note}")
        self.parts.append(x)
        self.t += len(x) / SR

    def gap(self, seconds: float) -> None:
        self.add(silence(seconds))

    def mix(self) -> np.ndarray:
        return np.concatenate(self.parts)


def before_after(vols, loop_vol, tmp: Path) -> tuple[np.ndarray, list[str]]:
    reel = Reel()
    reel.add(label("贏分音效，舊版與新版對照", tmp), "intro label")
    reel.gap(0.8)
    for name, _, zh, en in ORDER:
        reel.add(label(f"{zh}，舊版", tmp), f"{zh} / {en}")
        reel.gap(0.35)
        reel.add(cue_audio(name, OLD, vols, loop_vol), f"    OLD {name}")
        reel.gap(0.7)
        reel.add(label("新版", tmp))
        reel.gap(0.35)
        reel.add(cue_audio(name, NEW, vols, loop_vol), f"    NEW {name}")
        reel.gap(1.4)
    tiers = [n for n, *_ in ORDER if n.startswith("win_tier_")]
    for tag, folder in (("舊版", OLD), ("新版", NEW)):
        reel.add(label(f"{tag}，五級大獎連播", tmp), f"{'OLD' if folder == OLD else 'NEW'} five tiers back to back (BIG..MAX)")
        reel.gap(0.5)
        for name in tiers:
            reel.add(cue_audio(name, folder, vols, loop_vol))
            reel.gap(0.6)
        reel.gap(0.8)
    return reel.mix(), reel.log


def in_game(folder: Path, vols, loop_vol, tmp: Path, title: str) -> tuple[np.ndarray, list[str]]:
    """Base music + paying spins + BIG and EPIC banners; then the FG result."""
    base = decode(MUSIC / "bgm_base.m4a", tmp)
    feat = decode(MUSIC / "bgm_feature.m4a", tmp)
    cue = {n: read(folder / f"{n}.wav") for n, *_ in ORDER}
    sprite = {n: s for n, s, *_ in ORDER}
    loop = cue["coin_shimmer"]
    log = []

    def bed(seconds: float) -> np.ndarray:
        reps = int(np.ceil(v2.n_of(seconds) / len(loop)))
        return np.tile(loop, (reps, 1))[: v2.n_of(seconds)] * loop_vol  # hard stop, as Sound.svelte

    def put(buf, x, at, note=None):
        v2.place(buf, x, at)
        if note:
            log.append(f"  {at:5.1f}s  {note}")

    part1 = base[: v2.n_of(24.0)].copy()
    part1 = fade_tail(part1, 1.5)
    for at in (1.5, 4.5):
        put(part1, cue["line_win"] * vols[sprite["line_win"]], at, "paying spin: line win")
    put(part1, cue["line_win"] * vols[sprite["line_win"]], 7.5, "paying spin: line win")
    put(part1, cue["win_tier_big"] * vols[sprite["win_tier_big"]], 8.4, "BIG WIN banner: sting + count-up bed (3.73 s, hard stop)")
    put(part1, bed(BANNER_S), 8.4)
    put(part1, cue["line_win"] * vols[sprite["line_win"]], 13.8, "paying spin: line win")
    put(part1, cue["win_tier_epic"] * vols[sprite["win_tier_epic"]], 14.7, "EPIC WIN banner: sting + count-up bed (3.73 s, hard stop)")
    put(part1, bed(BANNER_S), 14.7)

    part2 = feat[: v2.n_of(12.0)].copy()
    part2 = fade_tail(part2, 1.5)
    log2 = []
    for at, x, note in ((2.0, cue["fs_outro"] * vols[sprite["fs_outro"]], "free-game result panel (fs_outro)"),
                        (2.0, cue["win_tier_mega"] * vols[sprite["win_tier_mega"]], "+ MEGA WIN sting for the total"),
                        (2.0, bed(BANNER_S), "+ count-up bed (3.73 s, hard stop)")):
        v2.place(part2, x, at)
        log2.append(f"  {at:5.1f}s  {note}")

    lab1, lab2 = label(f"{title}，主遊戲", tmp), label("免費遊戲結算", tmp)
    t1 = len(lab1) / SR + 0.4
    t2 = t1 + 24.0 + 1.0 + len(lab2) / SR + 0.4
    full = np.concatenate([lab1, silence(0.4), part1, silence(1.0), lab2, silence(0.4), part2])
    lines = [f"base game (music bgm_base) starts at {t1:.1f}s; times below are from there:"] + log
    lines += [f"free-game result (music bgm_feature) starts at {t2:.1f}s; times below are from there:"] + log2
    return full, lines


def one_gain(x: np.ndarray, ceiling: float = -1.5) -> np.ndarray:
    pk = np.abs(x).max()
    return x * (v2.db(ceiling) / pk) if pk > v2.db(ceiling) else x


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    vols, loop_vol = routing()
    missing = [n for n, *_ in ORDER if not (OLD / f"{n}.wav").exists()]
    assert not missing, f"old backups missing: {missing}"
    print(f"previews -> {OUT}")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for k, (name, *_rest) in enumerate(ORDER, start=1):
            x = cue_audio(name, NEW, vols, loop_vol)
            if name == "coin_shimmer":
                x = fade_tail(np.tile(read(NEW / "coin_shimmer.wav"), (3, 1)), 0.4) * loop_vol
            encode(np.concatenate([silence(0.3), x, silence(0.3)]), f"{k:02d}_{name}", tmp)
        # the optional line-count idea: a (1-2 lines), b (3-5, ships), c (6+)
        var = Reel()
        for key, zh in (("a", "一到兩條線"), ("b", "三到五條線，這個是目前版本"), ("c", "六條線以上")):
            x = v2.level(v2.s_line_win(v2.LINE_VARIANTS[key], name="line_win" if key == "b" else f"line_win_{key}"),
                         v2.MOMENTARY_TARGETS["line_win"] + (0.6 if key == "c" else 0.0))[0]
            var.add(label(zh, tmp))
            var.gap(0.3)
            for _ in range(2):
                var.add(x * vols["sfx_winlevel_small"])
                var.gap(0.9)
            var.gap(0.6)
        encode(one_gain(var.mix()), "10_line_win_variants", tmp)

        reel, reel_log = before_after(vols, loop_vol, tmp)
        encode(one_gain(reel), "before_after_reel", tmp)
        logs = {}
        for tag, folder, title in (("before", OLD, "舊版"), ("after", NEW, "新版")):
            mix, lines = in_game(folder, vols, loop_vol, tmp, title)
            encode(one_gain(mix), f"in_game_{tag}", tmp)
            logs[tag] = lines

    text = [
        "Wild Alchemy - win sounds v2 preview (2026-11-12)",
        "贏分音效第二版試聽（2026-11-12）。全部是手機可直接播的 .m4a。",
        "",
        "Every cue is at the volume the game plays it (Sound.svelte SPRITE_TO_CN), so loudness between files is",
        "comparable. 每個音效都已乘上遊戲裡的音量，所以檔案之間的大小聲可以直接比。",
        "",
        "Start here 先聽這個:  before_after_reel.m4a   (spoken label, OLD, then NEW, for each cue)",
        "",
    ] + [f"  {line}" for line in reel_log] + [
        "",
        "In the game 遊戲裡實際聽起來: in_game_before.m4a, then in_game_after.m4a (same timeline, music included)",
        "  The count-up bed is cut off hard at the end of each banner, exactly like Sound.svelte does today.",
        "  大獎計分循環音在橫幅結束時是硬切（與現在遊戲程式一致）。",
    ] + [f"  {line}" for line in logs["after"]] + [
        "",
        "Single files 單一音效 (new only): 01_line_win .. 09_win_cap (07_coin_shimmer: the loop played 3x, to hear the seam)",
        "10_line_win_variants.m4a: OPTIONAL idea, not wired - one sound per number of paying lines",
        "  (a: 1-2 lines, b: 3-5 = the one that ships, c: 6+). Wiring it needs two small code changes:",
        "  bookEventHandlerMap.ts winInfo picks the cue name by bookEvent.wins.length, and Sound.svelte",
        "  routes two new files (line_win_a / line_win_c) to sfx_winlevel_standard / _substantial.",
        "  選配：依連線數換音（目前只用 b）。要接的話需改兩處程式：bookEventHandlerMap.ts 與 Sound.svelte。",
        "",
        "What to listen for 請注意聽:",
        "  1. line win: pleasant and short enough for every other spin? 一般連線：好聽、夠短、不會聽膩？",
        "  2. each tier clearly bigger AND longer than the one below? 五級：每級更大、更長？",
        "  3. any tier too dense / busy? 有沒有哪一級太滿太吵？",
        "  4. does anything clash with the music in in_game_after? 遊戲版：和背景音樂有沒有不和諧？",
    ]
    (OUT / "cue_list.txt").write_text("\n".join(text) + "\n")
    print(f"  {(OUT / 'cue_list.txt').relative_to(WORK.parent)}")


if __name__ == "__main__":
    main()
