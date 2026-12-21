"""Check the Bloom package and render three licensed gameplay auditions."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

import numpy as np
from scipy import signal
import soundfile as sf

from build_bloom_audio import (
    APP, IMPORTANT, LIB, LOOPS, OUTPUT, SOURCE, SR, STAKE, WORK, digest, ffmpeg, json_save,
)

REQUIRED_MUSIC = {"bgm_main", "bgm_fs_vesper", "bgm_fs_isolde"}
REQUIRED_SFX = set("""
btn ui_chip ui_buy spin reel_tension line_draw line_moths win_small win_medium win_rollup_loop
win_rollup_end coin_shimmer bigwin_hit win_big win_super win_mega win_epic win_max win_panel win_cap
fg_trigger fg_intro transition moon_lock moon_respin vine_grow vine_wild vine_spread sticky_lock
potion_fall potion_splash_2 potion_splash_3 potion_splash_5 potion_stack potion_win pick_vesper pick_isolde
act_vesper act_isolde hostess_win_vesper hostess_win_isolde act_h1 act_h2 act_h3 act_h4 act_w_vesper
act_w_isolde act_s act_low amb_bed amb_moth amb_drip amb_glass amb_bubble amb_leaves amb_chime
""".split()) | {f"{group}_{i}" for group in ("reel_stop", "scatter") for i in range(1, 6)}
DIALOGUE = {f"voice_{use}_{role}" for use in ("pick", "cast", "moon", "fg", "opening", "fgexit") for role in ("vesper", "isolde")}
DIALOGUE |= {f"voice_{group}{i}_{role}" for role in ("vesper", "isolde")
             for group, count in (("idle", 3), ("spin", 3), ("inside", 4)) for i in range(1, count + 1)}
LIMIT = 6_000_000


def db(value):
    return float(20 * np.log10(max(float(value), 1e-10)))


def stats(x, loop):
    peak = db(np.abs(signal.resample_poly(x, 4, 1, axis=0)).max())
    frequencies, power = signal.welch(x, fs=SR, axis=0, nperseg=min(4096, len(x)))
    hi_share = 100 * power[frequencies >= 1000].sum() / max(float(power.sum()), 1e-12)
    hi = signal.sosfilt(signal.butter(4, 1000, fs=SR, btype="highpass", output="sos"), x, axis=0)
    window = min(round(.30 * SR), len(x))
    cumulative = np.concatenate(([0.0], np.cumsum(np.mean(hi ** 2, axis=1))))
    phone = db(np.sqrt(((cumulative[window:] - cumulative[:-window]) / window).max()))
    seam = float(np.abs(x[-1] - x[0]).max())
    adjacent = float(np.quantile(np.abs(np.diff(x[:min(len(x), SR)], axis=0)), .99))
    tail = db(np.max(np.abs(x[-min(round(.004 * SR), len(x)):])))
    return {"truePeakDbfs": round(peak, 3), "rmsDbfs": round(db(np.sqrt(np.mean(x*x))), 3),
            "above1kHzPercent": round(float(hi_share), 3), "phoneDbfs": round(phone, 3),
            "seam": round(seam, 6) if loop else None, "typicalDelta": round(adjacent, 6),
            "tailDbfs": round(tail, 3)}


def verify_assets(work):
    manifest = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))
    license_rows = json.loads((SOURCE / "LICENSES.json").read_text(encoding="utf-8"))
    sources = {s["id"]: s for s in json.loads((SOURCE / "SOURCES.json").read_text(encoding="utf-8"))}
    errors = []
    if set(manifest["music"]) != REQUIRED_MUSIC or set(manifest["sfx"]) != REQUIRED_SFX:
        errors.append("manifest differs from the approved cue list")
    if manifest["pitched"] != {"line_draw": "A4", "vine_grow": "E5"}:
        errors.append("pitch annotations differ from the brief")
    expected = {f"{name}.ogg" for name in REQUIRED_SFX | REQUIRED_MUSIC}
    dialogue_dir = SOURCE / "dialogue"
    dialogue = json.loads((dialogue_dir / "manifest.json").read_text(encoding="utf-8"))
    if set(dialogue) != DIALOGUE:
        errors.append("dialogue manifest differs from the runtime cues")
    for cue in DIALOGUE & dialogue.keys():
        info = dialogue[cue]
        voice = OUTPUT / f"{cue}.ogg"
        master = dialogue_dir / info["source"]
        if not voice.is_file() or not master.is_file() or digest(voice) != info["sha256"] or digest(master) != info["sourceSha256"]:
            errors.append(f"{cue}: missing or changed dialogue audio")
            continue
        data, sr = sf.read(voice, dtype="float32", always_2d=True)
        measure = stats(data, False)
        if sr != SR or not 1 <= len(data) / sr <= 4 or measure["truePeakDbfs"] > -1 or measure["rmsDbfs"] < -28:
            errors.append(f"{cue}: unexpected dialogue duration or level")
    actual = {path.name for path in OUTPUT.iterdir() if path.is_file()} - {f"{cue}.ogg" for cue in DIALOGUE}
    if expected != actual:
        errors.append(f"unexpected runtime files {actual-expected}; missing {expected-actual}")
    licenses = Counter((row["output_filename"], row["source_id"]) for row in license_rows)
    if any(count != 1 for count in licenses.values()):
        errors.append("duplicate output-source credit")
    approved = {"CC0-1.0", "LuminaOGAL-1.0"}
    all_sources = set()
    for key, source in sources.items():
        ref = (LIB / source["reference"]).resolve()
        if not ref.is_relative_to(LIB.resolve()) or not ref.is_file() or digest(ref) != source["sha256"]:
            errors.append(f"{key}: invalid library source hash")
        if not source["source_url"] or not source["author"] or source["license"] not in approved:
            errors.append(f"{key}: missing or unsupported source credit")
        render = (work / "lumina" / source["render"]) if "render" in source else None
        if render and render.exists() and digest(render) != source["render_sha256"]:
            errors.append(f"{key}: source render hash mismatch")
    rows = {}
    decoded = {}
    expected_licenses = set()
    for cue, item in (manifest["music"] | manifest["sfx"]).items():
        p = OUTPUT / f"{cue}.ogg"
        if not p.is_file():
            continue
        if item["file"] != f"bloom/{p.name}" or digest(p) != item["sha256"]:
            errors.append(f"{cue}: unexpected path or OGG SHA-256")
        for source_id in item["sources"]:
            expected_licenses.add((item["file"], source_id))
            source = sources.get(source_id)
            if source is None:
                errors.append(f"{cue}: missing source {source_id}")
                continue
            all_sources.add(source_id)
        x, sr = sf.read(p, dtype="float32", always_2d=True)
        if sr != SR or len(x) != item["frames"] or not np.isfinite(x).all() or len(x) < 32:
            errors.append(f"{cue}: sample rate, length or format mismatch")
            continue
        decoded[cue] = x
        loop = cue in REQUIRED_MUSIC | LOOPS
        if item["loop"] != loop or item["important"] != (cue in IMPORTANT):
            errors.append(f"{cue}: incorrect loop / important flags")
        m = stats(x, loop)
        rows[cue] = {"seconds": round(len(x) / sr, 5), **m}
        if m["truePeakDbfs"] > -1 or m["rmsDbfs"] < -55:
            errors.append(f"{cue}: clipping or almost silent")
        if cue in IMPORTANT and (m["above1kHzPercent"] < 7 or m["phoneDbfs"] < -34):
            errors.append(f"{cue}: insufficient 1 kHz presence")
        if loop and m["seam"] > max(.012, m["typicalDelta"] * 3):
            errors.append(f"{cue}: loop discontinuity {m['seam']}")
        if not loop and m["tailDbfs"] > -31:
            errors.append(f"{cue}: untapered one-shot ending")
        if cue in REQUIRED_MUSIC:
            if item["loopBeats"] != 128 or item["frames"] != round(SR * item["loopBeats"] * 60 / item["bpm"]):
                errors.append(f"{cue}: loop duration falls off beat grid")
        if cue == "amb_bed" and len(x) / sr < 20:
            errors.append("ambient bed shorter than twenty seconds")
    if set(licenses) != expected_licenses or all_sources != set(sources):
        errors.append("license or source inventory differs from cues")
    for row in license_rows:
        source = sources.get(row["source_id"])
        if source is None or any(row[k] != source[k] for k in ("source_url", "author", "license", "sha256", "reference")):
            errors.append(f"{row['output_filename']}: license details differ from source")
    if all(name in rows for name in ("potion_splash_2", "potion_splash_3", "potion_splash_5")):
        levels = [rows[f"potion_splash_{i}"]["phoneDbfs"] for i in (2, 3, 5)]
        if levels != sorted(levels) or levels[0] == levels[-1]:
            errors.append(f"potion 2/3/5 do not brighten in order: {levels}")
    bytes_total = sum(path.stat().st_size for path in OUTPUT.iterdir() if path.is_file())
    if bytes_total > LIMIT:
        errors.append(f"package exceeds {LIMIT:,} bytes")
    links = re.findall(r'<audio[^>]+src="([^"]+)"', (SOURCE / "listen.html").read_text(encoding="utf-8"))
    if len(links) != len(expected) or any(not (SOURCE / ref).resolve().is_file() for ref in links):
        errors.append("audition page missing audio")
    return manifest, sources, license_rows, decoded, {"errors": errors, "totalRuntimeBytes": bytes_total, "cues": rows}


def event(name, start, level, *, duration=None, rate=1.0):
    return {"name": name, "start": start, "end": None if duration is None else start + duration,
            "loop": name in LOOPS, "rate": rate, "gain": [{"t": 0, "v": level, "k": "set"}]}


def scenario(duration, sources, bed=.18):
    return {"duration": duration, "sources": sources, "music": [{"t": 0, "v": bed, "k": "set"}],
            "skip_at": None}


def render_scenarios(manifest, credits, decoded, work):
    stops = lambda start, space=.13: [event(f"reel_stop_{i+1}", start+i*space, .25) for i in range(5)]
    plans = {
        "bloom_moon_vesper": scenario(5.75, [
            event("spin",.26,.31), *stops(.71), event("scatter_1",.79,.21), event("scatter_2",1.11,.28),
            event("moon_lock",1.49,.35), event("moon_respin",2.16,.28), *stops(2.57,.077)[2:],
            event("act_vesper",3.09,.31), *[event("vine_grow",3.43+i*.155,.30,rate=2**(note/12))
                                         for i,note in enumerate((0,2,5))],
            event("vine_wild",3.90,.35),event("line_draw",4.19,.22),event("line_moths",4.22,.19),
            event("win_medium",4.43,.38),event("hostess_win_vesper",4.75,.19)]),
        "bloom_potions_isolde": scenario(5.25, [
            event("spin",.23,.29), *stops(.72),event("act_isolde",1.58,.29),
            event("potion_fall",1.91,.25),event("potion_splash_2",2.22,.31),
            event("potion_fall",2.38,.23),event("potion_splash_3",2.63,.35),
            event("potion_fall",2.80,.23),event("potion_splash_5",3.05,.35),
            event("line_draw",3.55,.22),event("potion_win",3.74,.21),event("win_medium",3.75,.36),
            event("hostess_win_isolde",4.15,.19)]),
        "bloom_first_free_spin": scenario(8.25, [
            event("spin",.15,.26),*stops(.67),event("scatter_1",.77,.25),event("scatter_2",.97,.29),
            event("scatter_3",1.19,.30),event("fg_trigger",1.57,.34),event("transition",3.66,.30),
            event("fg_intro",4.64,.31),event("spin",6.38,.26),*stops(6.90,.125),
            event("sticky_lock",7.54,.31),event("win_small",7.76,.31)]),
    }
    result_dir = work / "scenarios"
    result_dir.mkdir(parents=True, exist_ok=True)
    combined = {}
    # The workspace renderer reads a legacy fixed layout; populate it entirely in D:.
    for key_set, names in (("base", tuple(plans)[:2]), ("feature", (tuple(plans)[2],))):
        stage = work / f"scenario-input-{key_set}"
        source = stage / "design/source/bloom_audio"
        assets = stage / "static/assets/audio/wild_alchemy"
        (assets / "sfx").mkdir(parents=True, exist_ok=True)
        archive = source / "archive/v1_20261116/wild_alchemy"
        archive.mkdir(parents=True, exist_ok=True)
        selected = {key: plans[key] for key in names}
        event_names = {entry["name"] for plan in selected.values() for entry in plan["sources"]}
        for name in event_names:
            sf.write(assets / "sfx" / f"{name}.wav", decoded[name], SR, subtype="PCM_16")
        music = decoded["bgm_main"][:round(10*SR)].copy()
        if key_set == "feature":
            start, length = round(4.25*SR), round(.75*SR)
            part = decoded["bgm_fs_vesper"][:len(music)-start].copy()
            ramp = np.linspace(0, 1, length)[:, None]
            part[:length] = part[:length] * ramp + music[start:start+length] * (1-ramp)
            music[start:] = part
        temp_music = stage / "scenario-bed.wav"
        sf.write(temp_music, music, SR, subtype="PCM_16")
        ffmpeg("-y", "-i", temp_music, "-c:a", "alac", assets / "bgm_base.m4a")
        shutil.copyfile(assets / "bgm_base.m4a", archive / "bgm_base.m4a")
        for p in (assets / "bgm_feature.m4a", archive / "bgm_feature.m4a"):
            shutil.copyfile(assets / "bgm_base.m4a", p)
        json_save(assets / "loop_windows.json", {"bgm_base": {"frames": len(music)}} |
                  {name: {"frames": manifest["sfx"][name]["frames"]} for name in LOOPS & event_names})
        json_save(source / "MIX_SCENARIOS.json", selected)
        credits_for_stage = []
        for row in credits:
            name = Path(row["output_filename"]).stem
            if name in event_names or name == "bgm_main" or key_set == "feature" and name == "bgm_fs_vesper":
                credits_for_stage.append(row | {"source_file":row["reference"],
                    "output_filename": f"sfx/{name}.wav" if name in event_names else "bgm_base.m4a"})
        json_save(source / "LICENSES.json", credits_for_stage)
        subprocess.run([sys.executable, "-B", str(STAKE / "tools/render_audio_polish_scenarios.py"),
                        str(stage), "bloom"], check=True)
        checks = json.loads((source / "MIX_VALIDATION.json").read_text(encoding="utf-8"))
        for name in names:
            shutil.copyfile(source / f"{name}.mp3", result_dir / f"{name}.mp3")
            combined[name] = checks[name] | {"file": (result_dir / f"{name}.mp3").as_posix()}
    return combined


def write_credits_and_report(manifest, sources, result):
    recipe_sources = [(key, row) for key, row in sources.items() if row.get("recipe")]
    credits = ["## Lumina SFX in Midnight Bloom", "",
               "Midnight Bloom uses two edited Lumina SFX recipes from the local 1.5.0 studio "
               "(commit `9ee6301`) under the Lumina Open Game Audio License 1.0. "
               "All other Lumina contributions are individual CC0 source-recording excerpts from the local catalogue. "
               "Source hashes and credits appear in SOURCES.json and LICENSES.json.", "",
               "| Source | Recipe | Edit |", "|---|---|---|"]
    for key, item in recipe_sources:
        credits.append(f"| {key} | `{item['recipe']}` | Dry render, trimmed, filtered and mixed with recordings |")
    credit_path = APP / "design/CREDITS_LUMINA.md"
    # Preserve the credits for the existing sound pack until frontend integration switches it.
    begin, end = "<!-- BEGIN BLOOM AUDIO -->", "<!-- END BLOOM AUDIO -->"
    current = credit_path.read_text(encoding="utf-8") if credit_path.exists() else ""
    previous = re.sub(re.escape(begin) + r".*?" + re.escape(end), "", current, flags=re.S).rstrip()
    block = "\n".join([begin, *credits, "", end])
    credit_path.write_text((previous + "\n\n" if previous else "") + block + "\n", encoding="utf-8")
    report = STAKE / "proposals" / APP.name / "MIDNIGHT_音效報告.md"
    lines = ["# Midnight Bloom 午夜花開｜音效報告", "",
             "- 採用升 F 小調、4/4。三首皆 32 小節。主遊戲 92 BPM（12-20 重編：分段堆疊、不重複的伴奏與旋律），兩位的免費遊戲均為 96 BPM。",
             "- 主遊戲由 Clavisynth、FM 鋼琴、豎琴與低音提琴撥弦組成。薇絲珀變奏加直笛與豎琴琶音，伊索德變奏加單簧管與馬林巴。",
             "- 三首使用同一組旋律和聲，後 16 小節換音域與和聲走向。節奏採低聲量小鼓、沙鈴與鈴鼓，沒有重拍大鼓。",
             "- 正式角色 cue 使用衣料、花葉、玻璃與錄音樂器。兩段成年女性聲線以本機台灣華語 TTS 做成獨立試聽。",
             f"- 正式包共 {len(result['cues'])} 檔，{result['totalRuntimeBytes']:,} bytes。所有檔案均重新解碼驗峰，循環另驗接縫與拍數。",
             "- 已有原始取樣足夠完成本批。", "", "## 情境試聽", "",
             "| 場景 | 試聽 | 真峰值 | 等效全音量真峰值 |", "|---|---|---:|---:|"]
    labels = {"bloom_moon_vesper":"停輪 → 月光重轉 → 三格藤蔓 → 中獎",
              "bloom_potions_isolde":"三瓶 2×／3×／5× → 倍率中獎",
              "bloom_first_free_spin":"免費遊戲觸發 → 過場 → 第一轉"}
    for key, row in result["scenarios"].items():
        lines.append(f"| {labels[key]} | [MP3](/{row['file']}) | {row['true_peak_db']:.2f} dBTP | {row['full_volume_true_peak_db']:.2f} dBTP |")
    voices = work_voice_links()
    lines += ["", *voices, "## 逐支素材與量測", "",
              "| cue | 錄音來源組成 | 秒 | dBTP | 1 kHz 以上能量 | 手機頻段峰段 dBFS | 循環接縫差值 |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for cue, item in (manifest["music"] | manifest["sfx"]).items():
        row = result["cues"][cue]
        origin = "、".join(f"{key}（{Path(sources[key]['reference']).stem}）" for key in item["sources"])
        seam = f"{row['seam']:.4f}" if row["seam"] is not None else "—"
        lines.append(f"| `{cue}` | {origin} | {row['seconds']:.3f} | {row['truePeakDbfs']:.2f} | "
                     f"{row['above1kHzPercent']:.2f}% | {row['phoneDbfs']:.1f} | {seam} |")
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")


def work_voice_links():
    voice = WORK / "voice-preview"
    paths = [(label, voice / f"MidnightBloom_{role}_voice_zh-TW.wav")
             for label, role in (("薇絲珀華語試音", "vesper"), ("伊索德華語試音", "isolde"))]
    links = [f"[{label}](/{path.as_posix()})" for label, path in paths if path.is_file()]
    return ["## 角色聲線試聽", "", " · ".join(links), ""] if links else []


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--assets-only", action="store_true", help="Check OGG and provenance without rendering scenario previews")
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    manifest, sources, credits, decoded, result = verify_assets(args.work)
    if not result["errors"] and not args.assets_only:
        result["scenarios"] = render_scenarios(manifest, credits, decoded, args.work)
        write_credits_and_report(manifest, sources, result)
    json_save(SOURCE / "verification.json", result)
    print(json.dumps({"files":len(result["cues"]), "bytes":result["totalRuntimeBytes"], "errors":result["errors"]}, indent=2))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())

