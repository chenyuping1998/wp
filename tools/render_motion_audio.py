"""Rebuild the Putt and Saucer motion cues from the local CC0 library."""

import hashlib
import json
from pathlib import Path
import subprocess
import wave

import imageio_ffmpeg
import numpy as np

LIBRARY = Path(__file__).resolve().parents[1] / "library/sounds"
RATE = 44100
IMPACT = "kenney/impact-sounds/Audio/"
SCIFI = "kenney/sci-fi-sounds/Audio/"
UI = "kenney/interface-sounds/Audio/"
VCSL = "cc0-raw/VCSL/"
WOOD = "cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/"
MARIMBA = VCSL + "Marimba_hit_Outrigger_C4_med_01.wav"
PLATE = IMPACT + "impactPlate_light_003.ogg"

# Library source, semitones, duration, offset, gain. Times are in seconds.
RECIPES = {
    "putt": {
        "reel_stop": [(WOOD + "bfh1_wood_hit_02.ogg", 2, .095, 0, .86), (MARIMBA, 0, .13, .004, .23), (UI + "click_003.ogg", -1, .045, 0, .36)],
        "golf_cup": [(PLATE, 2, .13, 0, .74), (IMPACT + "impactMetal_light_004.ogg", -2, .075, 0, .38), (MARIMBA, 12, .24, .024, .57), (VCSL + "KSHarp_D4_mf1.wav", 7, .22, .055, .34)],
        "motion_h1": [(IMPACT + "footstep_wood_003.ogg", 3, .07, 0, .43), (MARIMBA, 12, .18, .018, .42), (IMPACT + "impactMetal_light_004.ogg", 4, .082, .011, .46)],
        "motion_h2": [(WOOD + "bfh1_wood_hit_03.ogg", -2, .14, 0, .80), (IMPACT + "footstep_wood_001.ogg", 1, .08, .077, .38)],
        "motion_h3": [(IMPACT + "impactMetal_light_004.ogg", 1, .15, 0, .70), (IMPACT + "impactMetal_light_001.ogg", 3, .11, .085, .35)],
        "motion_h4": [(UI + "pluck_002.ogg", 2, .14, 0, .63), (VCSL + "KSHarp_D4_mf1.wav", 3, .23, .034, .53)],
    },
    "saucer": {
        "score_lock": [(SCIFI + "impactMetal_004.ogg", -2, .12, 0, .83),
                       (VCSL + "Clavisynth_C4_vl2.wav", 12, .19, .008, .50),
                       (SCIFI + "computerNoise_002.ogg", 2, .13, .052, .36)],
        "score_tick": [(SCIFI + "computerNoise_002.ogg", 1, .075, 0, .56),
                       (SCIFI + "impactMetal_004.ogg", 3, .070, 0, .75)],
        "reel_stop": [(SCIFI + "impactMetal_001.ogg", -2, .095, 0, .73), (VCSL + "Darbuka_3_hit_vl2_rr1.wav", 1, .13, .003, .48), (SCIFI + "impactMetal_004.ogg", 2, .050, 0, .43)],
        "sym_h1": [(SCIFI + "laserRetro_001.ogg", -3, .23, 0, .85), (SCIFI + "impactMetal_004.ogg", 2, .10, 0, .37)],
        "sym_h2": [(SCIFI + "computerNoise_002.ogg", 2, .18, 0, .70), (VCSL + "Fing_Cymb.wav", 2, .18, .038, .33)],
        "sym_h3": [(SCIFI + "forceField_001.ogg", 2, .23, 0, .38), (UI + "pluck_001.ogg", -2, .13, .048, .31), (SCIFI + "computerNoise_002.ogg", -2, .14, .037, .43)],
        "sym_h4": [(SCIFI + "computerNoise_000.ogg", 3, .19, 0, .48), (VCSL + "Tamb1_Hit_v2_rr1_Mid.wav", 2, .20, .025, .70)],
    },
}


def layer(source, semitones, seconds, highpass):
    pitched = round(RATE * 2 ** (semitones / 12))
    filters = (
        f"aresample={RATE},asetrate={pitched},aresample={RATE},"
        f"highpass=f={highpass},equalizer=f=2400:t=q:w=0.9:g=4"
    )
    pcm = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(LIBRARY / source),
         "-af", filters, "-t", str(seconds), "-ac", "1", "-f", "f32le", "-"],
        check=True, stdout=subprocess.PIPE,
    ).stdout
    samples = np.frombuffer(pcm, dtype="<f4").copy()
    samples /= np.max(np.abs(samples))
    tail = min(round(RATE * .035), len(samples) // 3)
    samples[-tail:] *= np.linspace(1, 0, tail)
    return samples


def main():
    app = Path.cwd()
    theme = app.name.split("Monkey", 1)[0].lower()
    if theme not in RECIPES:
        raise SystemExit("Run from the PuttMonkey or SaucerMonkey app directory.")
    catalog = json.loads((LIBRARY / "cc0-raw/catalog.json").read_text(encoding="utf-8"))
    raw = {entry["path"]: (pack, entry) for pack in catalog for entry in pack["files"]}
    manifest = []
    for cue, inputs in RECIPES[theme].items():
        mix = np.zeros(max(round((seconds + delay) * RATE) + 1 for _, _, seconds, delay, _ in inputs), dtype=np.float32)
        sources = []
        for source, semitones, seconds, delay, gain in inputs:
            samples = layer(source, semitones, seconds, 1450 if cue == "score_tick" else 570)
            start = round(delay * RATE)
            mix[start:start + len(samples)] += samples * gain
            if source in raw:
                pack, entry = raw[source]
                url = entry.get("download_url") or pack["source_url"]
                author = entry["author"]
            else:
                url = "https://kenney.nl/assets/" + source.split("/")[1]
                author = "Kenney"
            sources.append({"file": source, "source_url": url, "author": author, "license": "CC0-1.0"})
        peak_db = {"reel_stop": -7, "golf_cup": -4.5, "score_lock": -4.5, "score_tick": -9}.get(cue, -8)
        mix *= (10 ** (peak_db / 20)) / np.max(np.abs(mix))
        output = app / "static/assets/audio" / theme / f"{cue}.wav"
        with wave.open(str(output), "wb") as stream:
            stream.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            stream.writeframes(np.rint(mix * 32767).astype("<i2").tobytes())
        manifest.append({
            "output_filename": output.name,
            "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
            "sources": sources,
        })
    credits = app / "design/source/audio/LICENSES_motion.json"
    credits.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
