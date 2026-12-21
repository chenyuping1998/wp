"""Render or encode the adult hostesses' English dialogue cues."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from scipy import signal
import soundfile as sf
from imageio_ffmpeg import get_ffmpeg_exe

APP = Path(__file__).resolve().parents[1]
SOURCE = APP / "design/source/bloom_audio/dialogue"
OUT = APP / "static/assets/audio/bloom"
LINES = {
    "vesper": {
        "pick": "Come a little closer.",
        "cast": "Closer, darling.",
        "moon": "Look up, darling.",
        "opening": "The moon looks lovely on you.",
        "fg": "Vines, awaken!",
        "fgexit": "Vines, return!",
        "idle1": "Don't be shy, darling.",
        "idle2": "Stay a little longer.",
        "idle3": "The flowers missed you.",
        "spin1": "Eyes on me.",
        "spin2": "Closer now.",
        "spin3": "Let me tease you.",
        "inside1": "Feel them grow.",
        "inside2": "The vines like you.",
        "inside3": "Let me draw you in.",
        "inside4": "Such a lovely tangle.",
    },
    "isolde": {
        "pick": "You've caught my eye.",
        "cast": "Just a drop.",
        "moon": "Watch the moon.",
        "opening": "Step into the moonlight.",
        "fg": "Rise, my elixir!",
        "fgexit": "Mist, disperse!",
        "idle1": "I was hoping you'd stay.",
        "idle2": "You look curious, my dear.",
        "idle3": "Come tempt me.",
        "spin1": "Watch my hands.",
        "spin2": "Curious for more?",
        "spin3": "Let's stir things up.",
        "inside1": "Sweet on the tongue.",
        "inside2": "A little more, my dear.",
        "inside3": "Let that linger.",
        "inside4": "Are you under my spell?",
    },
}
STYLES = {"vesper": ("af_nicole", "af_heart", .83, .91), "isolde": ("af_bella", "af_sarah", .73, .93)}
MODEL_SOURCE = "https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1"

parser = argparse.ArgumentParser()
parser.add_argument("--kokoro", type=Path, help="Directory containing Kokoro's model and voice files to render new masters")
parser.add_argument("--only", choices=("pick", "cast", "moon", "fg", "opening", "fgexit", "chatter", "transitions"),
                    help="Render the selected cue or group for both hostesses")
args = parser.parse_args()
if args.kokoro:
    from kokoro_onnx import Kokoro

    kokoro = Kokoro(str(args.kokoro / "kokoro-v1.0.int8.onnx"), str(args.kokoro / "voices-v1.0.bin"))
else:
    kokoro = None

manifest_path = SOURCE / "manifest.json"
metadata = json.loads(manifest_path.read_text(encoding="utf8")) if args.only else {}
with tempfile.TemporaryDirectory(dir="D:/AI-work/temp") as temporary:
    for role, lines in LINES.items():
        lead, support, ratio, speed = STYLES[role]
        style = None
        if kokoro:
            style = kokoro.get_voice_style(lead) * ratio + kokoro.get_voice_style(support) * (1 - ratio)
        for use, text in lines.items():
            chatter = use[-1:].isdigit()
            projected = use in {"fg", "fgexit"}
            group_matches = args.only == "transitions" and (projected or use == "opening")
            if args.only and not group_matches and args.only != ("chatter" if chatter else use):
                continue
            cue = f"voice_{use}_{role}"
            wav = SOURCE / f"{cue}_en-US.wav"
            if kokoro:
                voice = (style * .64 + kokoro.get_voice_style(support) * .36) if projected else style
                take, sample_rate = kokoro.create(text, voice=voice, speed=speed + (.025 if projected else 0), lang="en-us")
                sf.write(wav, take, sample_rate, subtype="PCM_16")
            data, sr = sf.read(wav, always_2d=True)
            line = signal.sosfilt(signal.butter(2, [84, 7700 if role == "vesper" else 8900],
                                               fs=sr, btype="bandpass", output="sos"), data.mean(axis=1))
            window = round(.014 * sr)
            rms = np.sqrt(np.convolve(line * line, np.full(window, 1 / window), mode="same"))
            nonquiet = np.flatnonzero(rms > rms.max() * .022)
            line = line[max(0, nonquiet[0] - round(.04 * sr)):nonquiet[-1] + round(.11 * sr) + 1]
            edge = round(.031 * sr)
            line[:edge] *= np.linspace(0, 1, edge)
            line[-edge:] *= np.linspace(1, 0, edge)
            if len(line) < sr:
                line = np.pad(line, (0, sr - len(line)))
            if projected:
                normalized = line / max(np.max(np.abs(line)), .01)
                line = np.tanh(normalized * 1.45)
            line *= (.80 if projected else .66) / max(np.max(np.abs(line)), .01)
            raw = Path(temporary) / f"{cue}.wav"
            sf.write(raw, line, sr)
            out = OUT / f"{cue}.ogg"
            subprocess.run([get_ffmpeg_exe(), "-y", "-v", "error", "-i", str(raw),
                            "-ar", "44100", "-c:a", "libvorbis", "-q:a", "5", str(out)], check=True)
            metadata[cue] = {
                "file": out.name, "source": wav.name, "sourceType": "Kokoro 82M v1.0 synthetic English dialogue",
                "sourceUrl": MODEL_SOURCE, "script": text,
                "voiceMix": {lead: round(ratio * (.64 if projected else 1), 3),
                             support: round(1 - ratio * (.64 if projected else 1), 3)},
                "sourceSha256": hashlib.sha256(wav.read_bytes()).hexdigest(),
                "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
            }
            print(cue, f"{len(line)/sr:.2f}s")
manifest_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf8")
