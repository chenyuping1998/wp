"""Verify the staged VALKISS pack and render the three animation-timed reviews."""

import argparse
import hashlib
from pathlib import Path

import numpy as np
import soundfile
from scipy import signal

from build_valkiss_audio import (
    DESIGN, MUSIC, PITCHED, RATE, SOURCE, TEMP, empty, encode, level, mix_into, read_json, write_json,
)


EXPECTED = {
    "btn", "ui_chip", "ui_buy", "spin", "reel_tension", "line_draw", "line_gold", "win_small", "win_medium",
    "win_rollup_loop", "win_rollup_end", "coin_shimmer", "bigwin_hit", "win_big", "win_super", "win_mega",
    "win_epic", "win_max", "win_panel", "win_cap", "fg_trigger", "gate_shut", "fg_intro", "transition",
    "gate_lock", "gate_respin", "spear_throw", "spear_pierce", "spear_wild", "sticky_lock", "shield_fall",
    "shield_land_2", "shield_land_3", "shield_land_5", "shield_stack", "wall_lock", "shield_win",
    "act_h1", "act_h2", "act_h3", "act_h4", "act_w_sigrun", "act_w_freya", "act_s", "act_low",
    "amb_bed", "amb_banner", "amb_ember", "amb_bell", "amb_wing", "amb_stone", "amb_horn_far",
    "pick_sigrun", "pick_freya", "act_sigrun", "act_freya", "valkyrie_win_sigrun", "valkyrie_win_freya",
} | {f"{stem}_{i}" for stem in ("reel_stop", "scatter") for i in range(1, 6)}
LOOPS = set(MUSIC) | {"reel_tension", "win_rollup_loop", "amb_bed"}
SYNC_PEAKS = {"gate_shut": .53, "transition": .61, "fg_intro": .70}


def rms(audio):
    return float(np.sqrt(np.mean(audio * audio)))


def read_delivery(path):
    audio, rate = soundfile.read(path, dtype="float32", always_2d=True)
    assert rate == RATE and audio.shape[1] == 2, (path, rate, audio.shape)
    return audio


def active_level(audio):
    size = min(len(audio), round(.08 * RATE))
    windows = audio[:len(audio) // size * size].reshape(-1, size, 2)
    return level(np.quantile(np.sqrt(np.mean(windows * windows, axis=(1, 2))), .85))


def true_peak(audio):
    return level(np.max(np.abs(signal.resample_poly(audio, 4, 1, axis=0))))


def spectrum(audio):
    power = (np.abs(np.fft.rfft(audio, axis=0)) ** 2).sum(axis=1)
    hz = np.fft.rfftfreq(len(audio), 1 / RATE)
    return float(100 * power[hz >= 1000].sum() / max(1e-12, power[hz >= 60].sum()))


def onset_ms(audio):
    amplitude = np.max(np.abs(audio), axis=1)
    first = int(np.argmax(amplitude > max(1e-7, amplitude.max() * .008)))
    return first * 1000 / RATE


def loop_seam(audio):
    edge = round(.015 * RATE)
    around = np.concatenate((np.diff(audio[-edge:], axis=0), np.diff(audio[:edge], axis=0)))
    difference = np.max(np.abs(audio[0] - audio[-1]))
    allowed = max(.001, np.quantile(np.abs(around), .995) * 3)
    return float(difference), float(allowed)


def peak_window_seconds(audio):
    width = round(.01 * RATE)
    windows = audio[:len(audio) // width * width].reshape(-1, width, 2)
    return np.argmax(np.mean(windows * windows, axis=(1, 2))) * width / RATE


def check_sources(names, licenses):
    root = DESIGN.parents[3]
    digests = {}
    used = set()
    for entry in licenses:
        source = entry["source_file"]
        if source not in digests:
            digests[source] = hashlib.sha256((root / source).read_bytes()).hexdigest()
        assert digests[source] == entry["sha256"], source
        assert all(entry.get(k) for k in ("author", "license", "source_url")), entry
        used.add(Path(entry["output_filename"]).stem)
    assert names == used, (names - used, used - names)


def pitched(audio, shift):
    if not shift:
        return audio
    rate = 2 ** (shift / 12)
    axis = np.arange(len(audio))
    index = np.arange(0, len(audio) - 1, rate)
    return np.stack([np.interp(index, axis, channel) for channel in audio.T], axis=1)


def render_reviews(audio, manifest, temp):
    beat = manifest["music"]["bgm_main"]["beatSeconds"]
    eighth = beat / 3
    stop_times = [(f"reel_stop_{i+1}", round((4 + i) * eighth, 6), 0) for i in range(5)]
    sigrun = [("spin", .16, 0), *stop_times, ("gate_lock", 1.91, 0), ("gate_respin", 2.53, 0)]
    for i, time in enumerate((2.92, 3.18, 3.45), 3):
        sigrun.append((f"reel_stop_{i}", time, 0))
    cast = 4.15 + .46
    sigrun.append(("spear_throw", cast, 0))
    for i, shift in enumerate((0, 3, 5, 7, 10)):
        contact = cast + .39 + .19 + i * .074
        sigrun.append(("spear_pierce", contact, shift))
        sigrun.append(("spear_wild", contact + .028, shift))
    sigrun.extend((("line_draw", 5.81, 0), ("line_gold", 5.83, 0), ("win_medium", 6.02, 0)))

    freya = [("spin", .16, 0), *stop_times]
    cast = 2.05 + .46
    for i, value in enumerate((2, 3, 5)):
        freya.append(("shield_fall", cast + .19 * i, 0))
        freya.append((f"shield_land_{value}", cast + .42 + .19 * i, 0))
    wall = cast + .42 + .19 * 2 + .46
    for i in range(3):
        freya.append(("wall_lock", wall + i * .06, 0))
    freya.extend((("shield_win", 4.43, 0), ("line_draw", 4.46, 3), ("win_medium", 4.65, 0)))

    fg = [("spin", .16, 0), *stop_times, ("scatter_1", 1.04, 0), ("scatter_2", 1.30, 0),
          ("scatter_3", 2.07, 0), ("fg_trigger", 2.35, 0), ("gate_shut", 4.85, 0),
          ("fg_intro", 6.65, 0), ("spin", 9.05, 0)]
    fg.extend((f"reel_stop_{i+1}", 9.85 + i * (60 / 88 / 3), 0) for i in range(5))

    scenarios = {
        "01_gate_respin_spear": (7.75, sigrun),
        "02_shield_wall": (6.20, freya),
        "03_free_spins_entry": (11.60, fg),
    }
    result = {}
    for name, (duration, cues) in scenarios.items():
        music, effects = empty(duration), empty(duration)
        music_entry = manifest["music"]["bgm_main"]
        music[:] = audio["bgm_main"][:len(music)] * music_entry["gain"]
        if name.startswith("03"):
            fade = round(.35 * RATE)
            end = round(6.65 * RATE)
            music[end - fade:end] *= np.linspace(1, 0, fade)[:, None]
            feature = audio["bgm_fs_sigrun"][:len(music) - end]
            music[end:] = feature * manifest["music"]["bgm_fs_sigrun"]["gain"]
        for cue, at, shift in cues:
            clip = pitched(audio[cue], shift)
            mix_into(effects, clip * manifest["sfx"][cue]["gain"], at)
        combined = music + effects
        pre_peak = true_peak(combined)
        monitor_trim = min(0, -1.7 - pre_peak)
        combined *= 10 ** (monitor_trim / 20)
        path = temp / (name + ".ogg")
        encode(path, combined, 5)
        peak = true_peak(read_delivery(path))
        assert peak <= -1, (name, peak)
        result[name] = {
            "file": str(path), "peakDbtp": round(peak, 2), "untrimmedPeakDbtp": round(pre_peak, 2),
            "auditionGainDb": round(monitor_trim, 2), "effectVsMusicDb": round(active_level(effects) - active_level(music), 2),
            "timeline": [{"cue": cue, "seconds": round(at, 6), "semitones": shift} for cue, at, shift in cues],
        }
    return result


def report(path, metrics, manifest, licenses, reviews, total):
    important = [name for name, entry in manifest["sfx"].items() if entry["important"]]
    sources = {}
    for row in licenses:
        sources.setdefault(Path(row["output_filename"]).stem, []).append(row["source_id"])
    lines = [
        "# VALKISS 女武神音效報告", "",
        f"交件共 {len(MUSIC)} 首 BGM、{len(EXPECTED)} 支音效，{total:,} bytes。32 句角色語音列為 pending。",
        "由 Claude 接入遊戲。原料來源及實際輸入檔的 SHA-256 逐筆列於 LICENSES.json。",
        "PICKS.json 的登錄雜湊留在 picks_catalog_sha256。它與目前 OGG 候選檔的實際位元雜湊不同，驗收使用後者。",
        "", "## 音樂與時間", "",
        "- 原創 D 多利安，共用四段樂句。主遊戲和兩首免費遊戲均為 6/8、32 小節、64 個附點拍。",
        "- 主遊戲 76 BPM，免費遊戲 88 BPM。法國號、撥弦 psaltery、豎琴、弓弦與手鼓均使用 CC0 單音。",
        "- Sigrun 免費遊戲增加皮鼓側擊與上行銅管。Freya 免費遊戲用較寬的弓弦與高音豎琴取樣做鐘琴般的點奏。里拉琴由撥弦 psaltery 代奏。",
        "- 兩段過場分開。門在 0.53 秒撞合，0.77 秒重開。金雲在 0.61 秒到頂，0.71 秒散開；免費遊戲牌在 0.70 秒落定。",
        "- 音色避開需求單標出的 HOT LAP 重複候選。短號角以真銅管取樣，長矛與盾牌用不同方向、重量及瞬態。",
        "- 沙盒以桌機看過 355 雙矛與大獎、2035 三盾扣牆、天門重轉與 379 進免費遊戲的滿版大門和次數牌。",
        "", "## 測量", "",
        f"- 最大輸出真峰值 {max(x['truePeakDbtp'] for x in metrics.values()):.2f} dBTP。六支循環接縫均在各自相鄰波形的差分範圍內。",
        "- 三段過場以 10 ms RMS 窗量測重拍，" + "、".join(
            f"`{name}` {metrics[name]['accentSeconds']:.2f} 秒" for name in SYNC_PEAKS) + "。",
        "- 1 kHz 以上能量以雙聲道功率合計、60 Hz 以上能量為分母。情境的音量相對值以 80 ms RMS 第 85 百分位比較。",
        "", "| 重要 cue | 1 kHz 以上 | 真峰值 dBTP |",
        "|---|---:|---:|",
    ]
    lines.extend(f"| {name} | {metrics[name]['above1kPct']:.1f}% | {metrics[name]['truePeakDbtp']:.2f} |"
                 for name in important)
    lines.extend(("", "## 三段情境試聽", ""))
    for name, info in reviews.items():
        file = Path(info["file"]).as_posix()
        lines.append(f"- [{name}](<{file}>)。音效相對 BGM {info['effectVsMusicDb']:+.1f} dB，"
                     f"真峰值 {info['peakDbtp']:.2f} dBTP，試聽總線修整 {info['auditionGainDb']:+.1f} dB。")
    lines.extend(("", "## 交接", "",
                  "- 有升調的四支以 D4 為音高基礎。依 manifest 的 pitched 欄位處理 0、3、5、7、10、12 半音。",
                  "- 音檔的播放增益以 manifest 為準。試聽頁提供原檔，遊戲中的聲音生命週期與實機混音留待接入驗收。",
                  "", "## 每支音檔的來源", "", "| 音檔 | 原錄音或配方 |", "|---|---|"))
    for name in manifest["music"] | manifest["sfx"]:
        lines.append(f"| `{name}` | " + "、".join(str(x).replace("|", "/") for x in sources[name]) + " |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--temp", type=Path, default=TEMP)
    temp = parser.parse_args().temp
    temp.mkdir(parents=True, exist_ok=True)
    manifest = read_json(SOURCE / "manifest.json")
    licenses = read_json(SOURCE / "LICENSES.json")
    assert set(manifest["music"]) == set(MUSIC)
    assert set(manifest["sfx"]) == EXPECTED
    assert manifest["pitched"] == PITCHED
    assert len(manifest["voice"]) == 32
    assert all(row["status"] == "pending" and "file" not in row for row in manifest["voice"].values())
    spec = manifest["music"] | manifest["sfx"]
    assert {p.name for p in (SOURCE / "out").glob("*.ogg")} == {name + ".ogg" for name in spec}
    check_sources(set(spec), licenses)
    audio, measurements = {}, {}
    total = 0
    for name, entry in spec.items():
        path = SOURCE / "out" / Path(entry["file"]).name
        total += path.stat().st_size
        clip = read_delivery(path)
        audio[name] = clip
        duration = len(clip) / RATE
        expected = entry.get("seconds") or entry["loopFrames"] / RATE
        assert len(clip) == round(expected * RATE), (name, duration, expected)
        peak = true_peak(clip)
        assert peak <= -1, (name, peak)
        measured = {
            "seconds": round(duration, 6), "frames": len(clip), "truePeakDbtp": round(peak, 2),
            "rmsDbfs": round(level(rms(clip)), 2), "activeDbfs": round(active_level(clip), 2),
            "above1kPct": round(spectrum(clip), 2), "onsetMs": round(onset_ms(clip), 3),
        }
        if name not in LOOPS:
            assert measured["onsetMs"] <= 10, (name, measured["onsetMs"])
        if name in MUSIC:
            assert measured["onsetMs"] <= 10, (name, measured["onsetMs"])
            assert len(clip) == round(64 * 60 / MUSIC[name][1] * RATE), name
        if name in SYNC_PEAKS:
            accent = peak_window_seconds(clip)
            assert abs(accent - SYNC_PEAKS[name]) <= .021, (name, accent, SYNC_PEAKS[name])
            measured["accentSeconds"] = round(accent, 3)
        if name in LOOPS:
            difference, allowed = loop_seam(clip)
            assert difference <= allowed, (name, difference, allowed)
            measured.update(loopEdgeJumpDb=round(level(difference), 2), loopEdgeLimitDb=round(level(allowed), 2))
        measurements[name] = measured
    assert total <= 6_000_000, total
    reviews = render_reviews(audio, manifest, temp)
    write_json(temp / "metrics.json", {"bytes": total, "files": measurements, "scenarios": reviews})
    report(DESIGN.parents[3] / "proposals/Valkiss女武神/VALKISS_音效報告.md",
           measurements, manifest, licenses, reviews, total)
    print(f"Verified {len(spec)} OGGs ({total:,} bytes), {len(licenses)} provenance rows, 6 loops, 3 reviews")
    for name, data in reviews.items():
        print(name, data["effectVsMusicDb"], "dB vs music,", data["peakDbtp"], "dBTP")


if __name__ == "__main__":
    main()
