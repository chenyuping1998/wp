#!/usr/bin/env python3
"""The game's sounds: new-games/early-bid/audio/output -> static/assets/audio/swan, and their table -> src/game/soundCues.ts.

    python3 design/sync_audio.py            copy what changed, drop what is no longer in the list, write the table
    python3 design/sync_audio.py --check    exit 1 if the app is behind the delivered set

The table carries what the player needs (file, loop points, how many may sound at once, where the hit is); the notes for
people stay in audio/AUDIO_SLOTS.md.
"""
import filecmp
import json
import shutil
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SOURCE = APP.parents[2] / "new-games/early-bid/audio"
TARGET = APP / "static/assets/audio/swan"
TABLE = APP / "src/game/soundCues.ts"

cues = json.loads((SOURCE / "audio_slots.json").read_text(encoding="utf-8"))["cues"]
rows = []
for name, cue in cues.items():
    row = {"file": cue["file"], "copies": cue["maxCopies"], "seconds": round(cue["seconds"], 3)}
    if cue["loop"]:
        row["loop"] = [cue["loopStart"], cue["loopEnd"]]
    if cue.get("hitMs") is not None:
        row["hit"] = cue["hitMs"] / 1000
    rows.append(f"\t{name}: {{ " + ", ".join(f"{key}: {json.dumps(value)}" for key, value in row.items()).replace('"', "'") + " },")
table = (
    "/** Written by design/sync_audio.py from new-games/early-bid/audio/audio_slots.json. Do not edit.\n"
    " * loop = [loopStart, loopEnd] in seconds of the file; hit = seconds from the start of the file to the stroke. */\n"
    "export const CUES = {\n" + "\n".join(rows) + "\n} as const;\n"
)
wanted = {cue["file"] for cue in cues.values()}
stale = [f for f in wanted if not (TARGET / f).exists() or not filecmp.cmp(SOURCE / "output" / f, TARGET / f, shallow=False)]
extra = [p for p in TARGET.rglob("*") if p.is_file() and str(p.relative_to(TARGET)) not in wanted] if TARGET.exists() else []
table_old = not TABLE.exists() or TABLE.read_text(encoding="utf-8") != table
if "--check" in sys.argv:
    if stale or extra or table_old:
        sys.exit(f"FAIL: sounds are behind the delivered set: {len(stale)} file(s) differ, {len(extra)} not in the list, table {'old' if table_old else 'ok'}")
    print(f"OK: {len(wanted)} sounds are the delivered ones")
    sys.exit(0)
for f in stale:
    (TARGET / f).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE / "output" / f, TARGET / f)
for p in extra:
    p.unlink()
TABLE.write_text(table, encoding="utf-8")
print(f"{len(wanted)} sounds ({len(stale)} copied, {len(extra)} removed) -> {TARGET}")
