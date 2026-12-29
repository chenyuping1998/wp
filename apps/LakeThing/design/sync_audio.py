#!/usr/bin/env python3
"""The game's sounds: the delivered set -> static/assets/audio/lake, and their table -> src/game/soundCues.ts.

    python3 design/sync_audio.py            copy what changed, drop what is no longer in the list, write the table
    python3 design/sync_audio.py --check    exit 1 if the app is behind the delivered set
    ... --check --release                    the silent stand-ins are not good enough either
    python3 design/sync_audio.py --greybox  no delivery yet: silent files of the right names and lengths, same table

The table carries what the player needs (file, loop points, how many may sound at once, where the hit is). A greybox set is
marked by static/assets/audio/lake/GREYBOX, so --check and the packaging can say so.
"""
import filecmp
import json
import runpy
import shutil
import sys
import wave
from pathlib import Path
from types import SimpleNamespace

from game_settings import APP, SOURCES

SOURCE = SOURCES / "audio"
TARGET = APP / "static/assets/audio/lake"
MARK = TARGET / "GREYBOX"
TABLE = APP / "src/game/soundCues.ts"


def delivered():
    return json.loads((SOURCE / "audio_slots.json").read_text(encoding="utf-8"))["cues"]


def cue_table():
    """(cues, music pad, loop pad): the sound people's own table, or the show's list of what it asks for until there is one"""
    if (SOURCE / "cues.py").exists():
        cues = runpy.run_path(str(SOURCE / "cues.py"))
        return cues["CUES"], cues["MUSIC_PAD"], cues["LOOP_PAD"]
    asked = json.loads((APP / "design/greybox_cues.json").read_text(encoding="utf-8"))
    return {name: SimpleNamespace(**cue) for name, cue in asked["cues"].items()}, asked["pads"]["music"], asked["pads"]["loop"]


def planned():
    """the same rows from the cue table, before anything has been built"""
    cues, music_pad, loop_pad = cue_table()
    out = {}
    for name, cue in cues.items():
        music = name.startswith("bgm_")
        pad = (music_pad if music else loop_pad) if cue.loop else 0
        out[name] = {
            "file": ("" if music else "sfx/") + name + (".wav" if cue.fmt == "wav1" else ".m4a"), "maxCopies": cue.voices, "seconds": cue.sec,
            "loop": cue.loop, "loopStart": pad, "loopEnd": pad + cue.sec, "hitMs": cue.hit, "length": cue.sec + pad * 2,
        }
    return out


def table_of(cues):
    rows = []
    for name, cue in cues.items():
        row = {"file": cue["file"], "copies": cue["maxCopies"], "seconds": round(cue["seconds"], 3)}
        if cue["loop"]:
            row["loop"] = [cue["loopStart"], cue["loopEnd"]]
        if cue.get("hitMs") is not None:
            row["hit"] = cue["hitMs"] / 1000
        if cue.get("impactGroup"):
            row["loud"] = cue["lufsMomentary"]
        rows.append(f"\t{name}: {{ " + ", ".join(f"{key}: {json.dumps(value)}" for key, value in row.items()).replace('"', "'") + " },")
    return (
        "/** Written by design/sync_audio.py from the sound delivery. Do not edit.\n"
        " * loop = [loopStart, loopEnd] in seconds of the file; hit = seconds from the start of the file to the stroke;\n"
        " * loud = LUFS of a heavy blow: of several that fall together the loudest leads (game/audioEngine.ts). */\n"
        "export const CUES = {\n" + "\n".join(rows) + "\n} as const;\n"
    )


def drop_extra(wanted):
    extra = [path for path in TARGET.rglob("*") if path.is_file() and str(path.relative_to(TARGET)) not in wanted]
    for path in extra:
        path.unlink()
    return extra


def greybox():
    cues = planned()
    for cue in cues.values():
        path = TARGET / cue["file"]
        path.parent.mkdir(parents=True, exist_ok=True)
        # browsers read the header, not the name: PCM under an .m4a name decodes
        with wave.open(str(path), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(1)
            out.setframerate(8000)
            out.writeframes(b"\x80" * int(cue["length"] * 8000))
    MARK.write_text("silent stand-ins\n")
    drop_extra({cue["file"] for cue in cues.values()} | {MARK.name})
    TABLE.write_text(table_of(cues), encoding="utf-8")
    print(f"{len(cues)} silent stand-ins -> {TARGET.relative_to(APP)}")


def main():
    if "--greybox" in sys.argv:
        return greybox()
    if not (SOURCE / "audio_slots.json").exists():
        if "--check" in sys.argv and "--release" not in sys.argv and MARK.exists():
            return print("OK: the sounds are still the greybox set (nothing has been delivered)")
        sys.exit("FAIL: no sound delivery yet; use --greybox")
    cues = delivered()
    wanted = {cue["file"] for cue in cues.values()}
    stale = [name for name in wanted if not (TARGET / name).exists() or not filecmp.cmp(SOURCE / "output" / name, TARGET / name, shallow=False)]
    extra = [path for path in TARGET.rglob("*") if path.is_file() and str(path.relative_to(TARGET)) not in wanted] if TARGET.exists() else []
    table = table_of(cues)
    old = not TABLE.exists() or TABLE.read_text(encoding="utf-8") != table
    if "--check" in sys.argv:
        if stale or extra or old:
            sys.exit(f"FAIL: sounds are behind the delivered set: {len(stale)} file(s) differ, {len(extra)} not in the list, table {'old' if old else 'ok'}")
        return print(f"OK: {len(wanted)} sounds are the delivered ones")
    for name in stale:
        (TARGET / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SOURCE / "output" / name, TARGET / name)
    drop_extra(wanted)
    TABLE.write_text(table, encoding="utf-8")
    print(f"{len(wanted)} sounds ({len(stale)} copied, {len(extra)} removed) -> {TARGET.relative_to(APP)}")


if __name__ == "__main__":
    main()
