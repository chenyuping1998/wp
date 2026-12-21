"""Build the Midnight Bloom music and non-vocal cues from recorded samples."""

import argparse
import base64
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
import subprocess
import wave

import imageio_ffmpeg
import numpy as np
from scipy import signal
import soundfile as sf

APP = Path(__file__).resolve().parents[1]
STAKE = APP.parents[2]
LIB = APP.parents[1] / "library/sounds"
LUMINA = LIB / "lumina-sfx"
SOURCE = APP / "design/source/bloom_audio"
OUTPUT = APP / "static/assets/audio/bloom"
WORK = Path("D:/stake-tmp/mb/audio")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SR = 44100
SEED = 261220
PITCHED = {"line_draw": "A4", "vine_grow": "E5"}
MUSIC = {"bgm_main": (92, "main"), "bgm_fs_vesper": (96, "vesper"), "bgm_fs_isolde": (96, "isolde")}
IMPORTANT = {"ui_buy", "win_small", "win_medium", "bigwin_hit", "fg_trigger", "moon_lock", "vine_wild",
             *(f"reel_stop_{i}" for i in range(1, 6)), *(f"potion_splash_{i}" for i in (2, 3, 5))}
LOOPS = {"reel_tension", "win_rollup_loop", "amb_bed"}

SAMPLES = {
    "keys": ("cc0-raw/VCSL/Clavisynth_C4_vl2.wav", 60),
    "fm": ("cc0-raw/VCSL/FMPiano_C4_vl3.wav", 60),
    "fm_warm": ("cc0-raw/VCSL/FMPiano_C3_vl2.wav", 48),
    "marimba": ("cc0-raw/VCSL/Marimba_hit_Outrigger_C4_med_01.wav", 60),
    "harp": ("cc0-raw/VCSL/KSHarp_D4_mf1.wav", 62),
    "recorder": ("cc0-raw/VCSL/AltRecorder_Sus_D4_rr1_Main.wav", 62),
    "clarinet": ("cc0-raw/VSCO-2-CE/DCClar_stac_D4_v1_rr1_sum.wav", 62),
    "bass": ("cc0-raw/VSCO-2-CE/BKCtbss_Pizz_A1_v1_rr1.wav", 33),
    "shaker": ("cc0-raw/VCSL/LShaker_Hit_rr1_Mid.wav", None),
    "snare": ("cc0-raw/VCSL/snare_f1.wav", None),
    "tamb": ("cc0-raw/VCSL/Tamb1_Hit_v2_rr1_Mid.wav", None),
    "cymbal": ("cc0-raw/VCSL/Fing_Cymb.wav", None),
    "chime": ("cc0-raw/VCSL/sus_C4_r01_main.wav", 60),
    "timp": ("cc0-raw/VCSL/Timpani1_Hit_v3_rr3_Sum.wav", 45),
    "glass": ("cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_glass_hit_01.ogg", None),
    "glass2": ("cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_glass_hit_02.ogg", None),
    "wood": ("kenney/impact-sounds/Audio/impactWood_light_001.ogg", None),
    "chip": ("kenney/casino-audio/Audio/chip-lay-2.ogg", None),
}
RECORDINGS = {
    "leaf": "dry-vine-brush", "wings": "field-wings", "bubble": "atlas-bubbles",
    "splash": "milestone-snapwater", "drip": "water-drops-from-spout",
    "glass_lid": "field-glass-lid", "wind": "demo-sheltered-wind", "brook": "field-brook-bed",
    "crickets": "field-night-crickets",
}
RECIPES = {"silk": "silk-swipe-right", "cork": "bottle-cork-pull"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def ffmpeg(*args):
    return subprocess.check_output([FFMPEG, "-hide_banner", "-v", "error", *map(str, args)])


def fetch_sources(work):
    raw = work / "lumina"
    raw.mkdir(parents=True, exist_ok=True)
    catalog = {}
    for pack in json.loads((LIB / "cc0-raw/catalog.json").read_text(encoding="utf-8")):
        for row in pack["files"]:
            catalog[row["path"]] = {**row, "source_url": row.get("download_url") or pack["source_url"],
                                    "license": pack["license"]}
    sources = {}
    for key, (ref, midi) in SAMPLES.items():
        path = LIB / ref
        meta = catalog.get(ref)
        if meta is None:
            meta = {"source_url": "https://kenney.nl/assets/" + ref.split("/")[1],
                    "author": "Kenney", "license": "CC0-1.0"}
        sources[key] = dict(id=key, reference=ref, midi=midi, sha256=digest(path),
                            source_url=meta["source_url"], author=meta["author"], license=meta["license"])
    node = STAKE / "tools/node-v22.23.1-win-x64/node.exe"
    node = str(node) if node.is_file() else shutil.which("node")
    if node is None:
        raise RuntimeError("Node 22.12+ is required for the local Lumina recipes.")
    for key, slug in RECORDINGS.items():
        ref = f"lumina-sfx/recipes/_recordings/{slug}.ts"
        module = LIB / ref
        js = """
import { pathToFileURL } from 'node:url';
const { default: clip } = await import(pathToFileURL(process.argv[1]).href);
process.stdout.write(JSON.stringify({ credit: clip.credit, rate: clip.sampleRate, pcm: clip.takes[0] }));
"""
        data = json.loads(subprocess.check_output([node, "--experimental-strip-types", "--input-type=module",
                                                   "-e", js, str(module)], cwd=LUMINA))
        p = raw / f"{key}.wav"
        with wave.open(str(p), "wb") as stream:
            stream.setparams((1, 2, data["rate"], 0, "NONE", "not compressed"))
            stream.writeframes(base64.b64decode(data["pcm"], validate=True))
        credits = data["credit"]
        sources[key] = dict(id=key, reference=ref, midi=None, sha256=digest(module), render=p.name,
                            render_sha256=digest(p), source_url=credits["url"], author=credits["author"],
                            license=credits["license"], title=credits["title"])
    for key, recipe in RECIPES.items():
        ref = f"lumina-sfx/recipes/{recipe}.ts"
        command = [node, "--experimental-strip-types", "scripts/remix.mjs", recipe, "--id", f"bloom-{key}",
                   "--space", "dry", "--wetness", ".17", "--format", "wav", "--dest", str(raw)]
        data = json.loads(subprocess.check_output(command, cwd=LUMINA))
        p = Path(data["file"])
        credits = data.get("credits", [])
        sources[key] = dict(id=key, reference=ref, midi=None, sha256=digest(LIB / ref), render=p.name,
                            render_sha256=digest(p), source_url="https://github.com/luminabench/lumina-sfx",
                            author=f"Lumina SFX ({recipe})", license="LuminaOGAL-1.0",
                            recipe=recipe, recording_credits=credits)
    return sources


def filter_audio(audio, hz, kind, order=2):
    return signal.sosfilt(signal.butter(order, hz, btype=kind, fs=SR, output="sos"), audio, axis=0)


def gain(db):
    return 10 ** (db / 20)


def edge_fade(audio, start=.004, end=.03):
    n = len(audio)
    for sec, side in ((start, 0), (end, 1)):
        length = min(round(SR * sec), n // 3)
        if length:
            env = np.sin(np.linspace(0, np.pi / 2, length)) ** 2
            if side:
                audio[-length:] *= env[::-1, None]
            else:
                audio[:length] *= env[:, None]
    return audio


class Studio:
    def __init__(self, work):
        self.sources = fetch_sources(work)
        self.work = work
        self.cache = {}
        self.resampled = {}
        self.manifest = {"music": {}, "sfx": {}, "pitched": PITCHED,
                         "direction": "F-sharp minor, swung 4/4, original CC0 sample arrangements.",
                         "meter": "4/4", "sampleRate": SR}
        self.licenses = []

    def raw(self, key):
        if key not in self.cache:
            source = self.sources[key]
            path = self.work / "lumina" / source["render"] if "render" in source else LIB / source["reference"]
            data = ffmpeg("-i", path, "-ar", SR, "-ac", 2, "-f", "f32le", "-")
            x = np.frombuffer(data, dtype="<f4").reshape(-1, 2).copy()
            amplitude = max(float(np.abs(x).max()), 1e-6)
            if key not in ("wind", "brook", "crickets", "bubble"):
                starts = np.flatnonzero(np.max(np.abs(x), axis=1) > amplitude * .035)
                if len(starts):
                    x = x[max(0, starts[0] - 50):]
            self.cache[key] = x / amplitude
        return self.cache[key]

    def sample(self, key, seconds, note=None, rate=1.0, offset=0, hp=0, lp=0,
               reverse=False, attack=.003, release=.045):
        n = round(seconds * SR)
        root = self.sources[key]["midi"]
        rate *= 2 ** ((note - root) / 12) if note is not None and root is not None else 1
        source = self.raw(key)
        # Use linear fractional sampling after anti-aliasing; never stretch a recording by wrapping it.
        if rate > 1.1:
            bucket = round(rate, 3)
            tag = key, bucket
            if tag not in self.resampled:
                self.resampled[tag] = filter_audio(source, min(17500, 18000 / rate), "lowpass", 4)
            source = self.resampled[tag]
        at = offset * SR + np.arange(n) * rate
        x = np.column_stack([np.interp(at, np.arange(len(source)), source[:, c], right=0) for c in range(2)])
        if hp:
            x = filter_audio(x, hp, "highpass")
        if lp:
            x = filter_audio(x, lp, "lowpass")
        if reverse:
            x = x[::-1].copy()
        return edge_fade(x, attack, release)

    def write(self, cue, mixer, *, peak=-4, loop=False, music=None, note="", gain_value=.8):
        x = mixer.audio
        # Circular delays carry the room tail over the loop point.
        amount = .15 if music else .09
        mixed = x.copy()
        for sec, reflection in ((.033, .55), (.079, .29), (.143, .14), (.233, .06)):
            delay = round(sec * SR)
            if loop:
                mixed += reflection * amount * np.roll(x[:, ::-1], delay, axis=0)
            elif delay < len(x):
                mixed[delay:] += x[:-delay, ::-1] * reflection * amount
        if loop:
            pad = round(.25 * SR)
            mixed = filter_audio(np.concatenate((mixed[-pad:], mixed, mixed[:pad])), 47, "highpass")[pad:-pad]
        else:
            mixed = filter_audio(mixed, 62, "highpass")
        if cue in IMPORTANT:
            high = filter_audio(mixed, 1000, "highpass")
            mixed += .55 * high
        if music:
            mixed *= gain(-18.5) / max(float(np.sqrt(np.mean(mixed ** 2))), 1e-8)
        else:
            mixed *= gain(peak) / max(float(np.abs(mixed).max()), 1e-8)
        if not loop:
            edge_fade(mixed, .0015, .016)
        if loop:
            # Carry the same local mean over the boundary without fading the bar to silence.
            k = min(round(.015 * SR), len(mixed) // 6)
            common = (mixed[0] + mixed[-1]) / 2
            env = (np.cos(np.linspace(0, np.pi, k)) + 1) * .5
            mixed[:k] += (common - mixed[0]) * env[:, None]
            mixed[-k:] += (common - mixed[-1]) * env[::-1, None]
        limit = gain(-1.65)
        true_peak = float(np.abs(signal.resample_poly(mixed, 4, 1, axis=0)).max())
        mixed *= min(1.0, limit / max(true_peak, 1e-8))
        wav = self.work / f"{cue}.wav"
        sf.write(wav, mixed, SR, subtype="PCM_24")
        master = OUTPUT / f"{cue}.ogg"
        quality = 4 if music else 3
        ffmpeg("-y", "-i", wav, "-map_metadata", "-1", "-fflags", "+bitexact",
               "-c:a", "libvorbis", "-q:a", quality, master)
        entry = {"file": f"bloom/{cue}.ogg", "seconds": round(len(mixed) / SR, 7),
                 "frames": len(mixed), "gain": gain_value, "loop": loop, "important": cue in IMPORTANT,
                 "usage": note, "sources": sorted(mixer.used), "sha256": digest(master)}
        if music:
            entry.update(bpm=music, beatSeconds=60 / music, loopBeats=128)
        self.manifest["music" if music else "sfx"][cue] = entry
        for key in entry["sources"]:
            source = self.sources[key]
            self.licenses.append({k: source[k] for k in ("source_url", "author", "license", "sha256", "reference")}
                                 | {"output_filename": entry["file"], "source_id": key})


class Mix:
    def __init__(self, studio, seconds):
        self.studio = studio
        self.audio = np.zeros((round(seconds * SR), 2), dtype=np.float32)
        self.used = set()

    def put(self, key, at, seconds, level, note=None, pan=0, wrap=False, **options):
        x = self.studio.sample(key, seconds, note=note, **options)
        x *= level * np.array([1 - max(pan, 0), 1 + min(pan, 0)])
        frame = round(at * SR)
        n = len(self.audio)
        if wrap:
            np.add.at(self.audio, (frame + np.arange(len(x))) % n, x)
        elif frame < n:
            length = min(len(x), n - frame)
            self.audio[frame:frame + length] += x[:length]
        self.used.add(key)
        return self


# F-sharp minor with restrained voicings: i9, VImaj7, IIImaj7, VIIadd9,
# iv9, iiø7 and a C-sharp dominant at each 16-bar boundary.
HARMONY = {
    "i": (42, (57, 61, 64, 68)), "VI": (38, (54, 57, 61, 64)),
    "III": (45, (56, 61, 64, 71)), "VII": (40, (56, 59, 64, 66)),
    "iv": (47, (57, 61, 62, 66)), "ii": (44, (59, 62, 66, 69)),
    "V": (49, (53, 59, 61, 68)),
}
CHANGES = ("i VI III VII i VI iv V i VI III VII iv ii V i "
           "VI III iv i VII VI ii V VI III iv i VII ii V i").split()
LEADS = (
    (73, 76, 78), (76, 73, 69), (71, 73, 76), (71, 68),
    (69, 73, 80), (78, 76, 73), (71, 74, 78), (77, 73, 68),
    (73, 76, 81), (78, 73, 69), (76, 71, 73), (74, 71, 68),
    (74, 78, 81), (83, 81, 78), (77, 73, 80), (78, 76, 73),
    (81, 85, 83), (80, 76, 81), (78, 74, 81), (80, 76, 78),
    (83, 80, 76), (78, 81, 85), (86, 83, 81), (80, 77, 73),
    (81, 78, 76), (80, 83, 85), (86, 81, 78), (76, 81, 85),
    (83, 80, 76), (81, 78, 74), (77, 80, 73), (78, 73, 69),
)


# 2026-12-20 (user: the main BGM should be softer, smoother and lighter; the four quick notes every bar were too
# repetitive). The main game gets its own arrangement: no figure repeats bar after bar. Overlapping rolled piano chords and held lower-register notes
# join a softer upper melody; the harp plays broken chords whose shape changes every two
# bars; the melody is built from five rhythms, moves by step and rests at the end of every phrase; the texture
# builds over four 8-bar sections (sparse, harp joins, lift, settle) and the last bar leads back to the first.
SCALE = (6, 8, 9, 11, 1, 2, 4)                      # F-sharp natural minor, pitch classes
RHYTHMS = {                                          # (beat, length) within a 4/4 bar
    "long": ((0, 1.5), (1.5, .5), (2, 2)),
    "walk": ((0, .5), (.5, .5), (1, 1), (2.5, 1.5)),
    "lift": ((.5, 1), (1.5, .5), (2, 1), (3, 1)),
    "skip": ((0, 1), (1, 1), (2, .5), (2.5, .5), (3, 1)),
    "rest": ((0, 3),),
}
FORM = ("long walk long rest lift walk skip rest "
        "walk skip lift rest long lift walk rest "
        "lift skip walk rest skip lift long rest "
        "long walk lift rest walk skip long rest").split()
HARP_SHAPES = ((0, 1, 2, 3, 2, 1), (3, 2, 1, 0, 1, 2), (0, 2, 1, 3, 2, 0), (1, 0, 2, 1, 3, 2))


def compose_main(studio, bpm):
    beat = 60 / bpm
    mix = Mix(studio, 128 * beat)
    rng = np.random.default_rng(SEED + 7)
    swing = lambda b: b + (.08 if abs(b * 2 - round(b * 2)) < 1e-6 and round(b * 2) % 2 else 0)   # off-beats a little late
    pitch = 73
    for bar, chord_name in enumerate(CHANGES):
        root, chord = HARMONY[chord_name]
        section, phrase = bar // 8, bar % 4
        start = 4 * bar * beat

        def put(key, when, duration, level, note=None, pan=0, **options):
            mix.put(key, start + swing(when) * beat, duration * beat, level, note, pan=pan, wrap=True, **options)

        # bass: root on one, a soft fifth on three, and a walk-up into the next chord at each phrase end
        put("bass", 0, 1.8, .13, root, hp=60, lp=700, release=.2)
        put("bass", 2, 1.2, .085, root + 7, hp=64, lp=820, release=.16)
        if phrase == 3:
            nxt = HARMONY[CHANGES[(bar + 1) % 32]][0]
            put("bass", 3.5, .45, .07, nxt - 2, lp=800, release=.08)
        # rolled chord on one (lowest to highest, a few hundredths apart), quieter in the settle section
        roll = .55 if section != 3 else .45
        for j, note in enumerate(chord):
            put("fm_warm", .02 + j * .048, 4.2, .13 * roll * (1.1 - .1 * j), note - 12, (-1) ** j * .22, lp=3900, attack=.012, release=.60)
        # A low piano answer fills the seam between rolled chords, with a
        # soft pedal-like tail over the next bar.
        if phrase != 3:
            put("fm_warm", 2.23 + .17 * (bar % 2), 2.15, .039, chord[1], .19,
                hp=115, lp=3750, attack=.025, release=.37)
        # harp broken chords in swung eighths, the shape changing every two bars; resting on phrase ends
        if section in (1, 2) and phrase != 3:
            shape = HARP_SHAPES[(bar // 2 + section) % 4]
            for k, idx in enumerate(shape):
                put("harp", 1 + k * .5, .9, .024 + .006 * (k == 0), chord[idx] + 12, .24, lp=5600, release=.2)
        # melody: strong beats land on chord tones, the rest step through the scale towards a contour target
        lift = 3 if section == 2 else 0
        target = (73, 76, 78, 71)[phrase] + lift
        for when, length in RHYTHMS[FORM[bar]]:
            strong = when in (0, 2)
            pool = [n for n in range(64, 86) if (n % 12) in ({c % 12 for c in chord} if strong else SCALE)]
            goal = pitch + max(-2, min(2, target - pitch)) if not strong else target
            pitch = min(pool, key=lambda n: (abs(n - goal), abs(n - pitch)))
            level = (.12 if strong else .09) * (1 + rng.uniform(-.08, .08)) * (.85 if section == 3 else 1)
            put("fm", when, length + .58, level * 1.14, pitch, -.06, hp=125, lp=4800, release=.38)
            # the lift section doubles the melody an octave up, very quietly, on the music-box keys
            if section == 2 and strong:
                put("keys", when, length * .8, .03, pitch + 12, .18, hp=400, lp=6500, release=.2)
        # an answering marimba figure in the bar where the melody rests
        if FORM[bar] == "rest" and section in (1, 2, 3):
            for k, note in enumerate(sorted(chord)[1:][: 2 + (section == 2)]):
                put("marimba", 3 + k * .33, .5, .04, note + 12, .22, lp=5000)
        # light brushes: shaker on swung eighths (softer on the beat), from the second section; snare taps only in
        # the lift; a finger cymbal at each section's end
        if section >= 1:
            for k in range(8):
                put("shaker", k * .5 + rng.uniform(-.01, .01), .2, .012 if k % 2 == 0 else .02, pan=.27,
                    rate=1 + rng.uniform(-.05, .05), hp=900, lp=6200)
        if section == 2:
            for when in (1, 3):
                put("snare", when, .25, .02, pan=-.2, hp=500, lp=3800)
        if bar % 8 == 7:
            put("cymbal", 3.3, .9, .032, pan=.3, hp=900, lp=8000, release=.22)
    return mix


def compose_music(studio, bpm, flavor):
    if flavor == "main":
        return compose_main(studio, bpm)
    beat = 60 / bpm
    mix = Mix(studio, 128 * beat)
    rng = np.random.default_rng(SEED + {"main": 0, "vesper": 1, "isolde": 2}[flavor])
    for bar, (chord_name, melody) in enumerate(zip(CHANGES, LEADS, strict=True)):
        root, chord = HARMONY[chord_name]
        start = 4 * bar * beat
        def put(key, when, duration, level, note=None, pan=0, **options):
            mix.put(key, start + when * beat, duration * beat, level, note, pan=pan, wrap=True, **options)

        put("bass", .03, 1.24, .155, root, hp=63, lp=780, release=.13)
        put("bass", 2.06, .77, .105, root + (7 if bar % 4 != 3 else 12), hp=68, lp=1050)
        if bar % 4 == 3:
            put("bass", 3.57, .46, .083, HARMONY[CHANGES[(bar + 1) % 32]][0] - 1, lp=900, release=.075)
        for j, note in enumerate(chord):
            put("fm_warm", .06 + .09 * j, 4.18, .074, note - 12, (-1) ** j * .22, lp=4000,
                attack=.017, release=.57)
            put("harp", (1.84 if flavor == "vesper" else 2.16) + .32 * j, 1.26,
                .039 if flavor == "vesper" else .022, note + 12, .23, lp=6100, release=.27)
        for j, (when, note) in enumerate(zip((.05, 1.55, 2.78), melody)):
            if flavor == "isolde":
                when = (.13, 1.25, 2.63)[j]
                note -= 12
            elif flavor == "vesper":
                note -= 12
            strength = (.16, .12, .14)[j] * (1 + rng.uniform(-.10, .10))
            put("fm" if flavor == "vesper" else "fm_warm", when, 1.88, strength, note, -.08,
                hp=110, lp=5300 if flavor == "vesper" else 4500, release=.42)
            if j == 1 and bar % 4 != 3:
                put("fm", when + .35, 1.47, .027, note + 12, .21, hp=260, lp=5500, release=.41)
            if (j == 2 and bar % 2 == 0) or flavor == "isolde":
                put("marimba", when + (.13 if flavor == "isolde" else .06), .65, .055, note + (12 if flavor == "isolde" else 0),
                    .21, lp=5200)
        for j, when in enumerate((.11, .60, 1.11, 1.62, 2.12, 2.62, 3.10, 3.61)):
            if flavor != "vesper" or j % 2:
                put("shaker", when + rng.uniform(-.014, .014), .20, (.027 if j % 2 else .016), pan=.27,
                    rate=1 + rng.uniform(-.055, .055), hp=850, lp=6500)
        for when in (1.03, 3.04):
            put("snare", when, .27, .023 if flavor == "vesper" else .047, pan=-.22, hp=420, lp=4100)
        if bar % 4 == 2:
            put("tamb", 3.58, .4, .024, pan=.16, hp=950, lp=6700)
        if bar in (7, 15, 23, 31):
            put("cymbal", 3.37, .82, .044, pan=.3, hp=900, lp=8500, release=.19)
        if flavor == "isolde" and bar % 4 in (1, 3):
            put("bubble", 2.27, .38, .048, pan=.36, rate=1.28, hp=490, lp=5100, offset=.1)
        if flavor == "vesper" and bar % 4 == 0:
            put("chime", 2.16, 1.9, .033, chord[2] + 24, pan=.34, hp=860, release=.37)
    return mix


def effect_cues(studio, only=None):
    # Each layer is source, entrance, length, gain, optional MIDI and sample treatment.
    def cue(name, duration, usage, layers, peak=-4, gain_value=.8, loop=False):
        if only and name not in only:
            return
        m = Mix(studio, duration)
        for key, at, length, level, note, options in layers:
            m.put(key, at, length, level, note, wrap=loop, **options)
        studio.write(name, m, peak=peak, loop=loop, note=usage, gain_value=gain_value)

    def sound(key, at, duration, level, note=None, **options):
        return key, at, duration, level, note, options

    def cascade(key, notes, *, at=0, spacing=.07, duration=.3, level=.30, **options):
        return [sound(key, at + i * spacing, duration, level * (1 - .06 * i), note,
                      pan=(-1) ** i * .17, **options) for i, note in enumerate(notes)]

    def chord(key, notes, at=0, duration=.35, level=.22):
        return [sound(key, at + i * .013, duration, level, note, pan=(i - 1) * .18, hp=500)
                for i, note in enumerate(notes)]

    glass = lambda at=0, level=.2, rate=1.: sound("glass", at, .14, level, rate=rate, hp=380, lp=8500)
    silk = lambda at=0, duration=.24, level=.3, rate=1., **opts: sound("silk", at, duration, level, rate=rate, hp=320, lp=6600, **opts)
    leaf = lambda at=0, duration=.22, level=.3, rate=1., **opts: sound("leaf", at, duration, level, rate=rate, hp=510, lp=7900, **opts)
    bubbles = lambda at=0, duration=.27, level=.3, rate=1., **opts: sound("bubble", at, duration, level, rate=rate, hp=730, lp=6900, **opts)
    cork = lambda at=0, level=.28: sound("cork", at, .24, level, rate=1.16, hp=240, lp=6500)
    wings = lambda at=0, duration=.24, level=.3, rate=1.: sound("wings", at, duration, level, rate=rate, hp=620, lp=7800, release=.07)

    cue("btn", .106, "一般按鈕", [sound("wood", 0, .074, .54, rate=1.14, hp=630), glass(.011, .18, 1.35)], -8)
    cue("ui_chip", .132, "押注加減", [sound("chip", 0, .085, .58, rate=1.04, hp=510),
        sound("glass2", .016, .09, .18, rate=1.19, hp=1000)], -7)
    cue("ui_buy", .50, "Buy 確認", [cork(0, .32), glass(.038, .19, 1.18),
        *chord("keys", (73, 76, 80), .065, .38, .24)], -4.2)
    cue("spin", .30, "開轉", [silk(0,.25,.47,1.36), *cascade("harp",(64,68,73),at=.025,spacing=.045,duration=.145,level=.40)], -5)
    for i, note in enumerate((64, 65, 66, 67, 68), 1):
        cue(f"reel_stop_{i}", .15, f"第 {i} 軸停輪", [
            sound("wood", .003, .105, .26, rate=.92 + i * .05, hp=490),
            sound("marimba", .0, .135, .62, note, hp=480, release=.04),
            sound("marimba", .008, .121, .41, note + 24, hp=960, lp=5100, release=.04),
            glass(.012, .12, .96 + i * .04)], -5 + i * .22)
    for i, note in enumerate((73, 76, 78, 81, 85), 1):
        layers = [sound("chime", .01, .46, .58, note, hp=720, release=.12), glass(0,.32,1+i*.08)]
        if i >= 3:
            layers += cascade("keys", (note+7,note+12), at=.04, spacing=.11, duration=.32, level=.23+i*.04)
        cue(f"scatter_{i}", .50, f"第 {i} 個 Scatter 落地", layers, -6 + i * .65)
    cue("reel_tension", 2.4, "轉輪期待循環", [
        sound("fm_warm", 0, 2.40, .25, 54, hp=150, release=.66, attack=.42),
        sound("fm_warm", .91, 1.47, .17, 61, hp=170, release=.46, attack=.36),
        *cascade("fm",(69,73,76,81),at=.09,spacing=.55,duration=.89,level=.18,hp=330,release=.28),
        sound("cymbal",1.25,1.15,.085,hp=1100,reverse=True,attack=.35,release=.28)
    ], -8, .5, True)
    cue("line_draw", .20, "得分線單格，A4", [sound("marimba",0,.195,.75,69, hp=360, release=.05)], -6)
    cue("line_moths", .60, "一群夜蛾掠過得分線", [
        wings(.015,.25,.33,1.53), wings(.144,.24,.45,1.67), wings(.288,.24,.29,1.84)], -9, .57)
    cue("win_small", .60, "小獎", cascade("keys",(73,76,78),at=.005,spacing=.095,duration=.36,level=.5,hp=560), -4.1)
    cue("win_medium", 1.0, "中獎", [*cascade("keys",(69,73,76,81),at=.018,spacing=.115,duration=.45,level=.64,hp=500),
        *chord("harp",(66,73,78),.29,.59,.21)], -3.4)
    cue("win_rollup_loop", 1.6, "跑分循環", [*cascade("fm",(73,76,78,81,80,76,73,69),
        at=.03,spacing=.20,duration=.28,level=.40,hp=620), glass(1.474,.11,1.4)], -8, .56, True)
    cue("win_rollup_end", .50, "跑分收尾", [*chord("keys",(73,78,81,85),.018,.44,.25),glass(.016,.16,1.17)], -5)
    cue("coin_shimmer", 1.0, "跑分起始亮片", [leaf(.03,.24,.20,1.20), *cascade("chime",(76,81,85),at=.055,
        spacing=.135,duration=.54,level=.31,hp=850),sound("cymbal",.18,.7,.16,hp=1600,release=.23)], -6, .63)
    cue("bigwin_hit", 1.0, "大獎牌落下", [sound("timp",0,.65,.75,42,hp=80,release=.22),
        sound("glass2",.014,.25,.42,rate=1.22,hp=1000),sound("cymbal",.02,.8,.37,hp=1850,release=.19),
        *chord("keys",(66,73,76,81),.045,.67,.28)], -2.8)
    for idx, name in enumerate(("win_big","win_super","win_mega","win_epic","win_max")):
        seconds = 1.55 + idx * .31
        steps = (66,69,73,76,78)
        notes = tuple(n + (0, 2, 5, 7, 12)[idx] for n in steps)
        layers = [*cascade("keys",notes,at=.06,spacing=.125+idx*.021,duration=.82,level=.46,hp=470),
                  *chord("fm",notes[-3:],.55+idx*.07,.7+idx*.13,.24),
                  sound("timp",.02,.58,.23+idx*.055,42+idx,hp=86),
                  sound("cymbal",.24,.75+idx*.18,.22+idx*.04,hp=1600,release=.24)]
        if idx >= 2:
            layers += cascade("harp",notes[1:],at=.35,spacing=.16,duration=.66,level=.25,hp=490)
        if idx >= 3:
            layers += [sound("chime",1.04,1.06,.34,notes[-1],hp=800,release=.28)]
        cue(name, seconds, ("大獎","超級大獎","巨額大獎","史詩大獎","最大獎")[idx], layers, -4.1 + idx*.42)
    cue("win_panel", 1.0, "結算牌出現", [silk(0,.29,.28,1.2), *chord("fm",(66,73,76,81),.12,.74,.31)], -4.5)
    cue("win_cap", 2.0, "觸頂 10,000×", [sound("timp",0,1.1,.62,42,hp=80), glass(.04,.38,1.22),
        *cascade("keys",(66,73,76,81,85,90),at=.06,spacing=.13,duration=.68,level=.66,hp=470),
        *chord("chime",(78,85,90),.83,1.12,.28),sound("cymbal",.16,1.65,.33,hp=1300,release=.42)], -1.9)
    cue("fg_trigger", 2.5, "第三個 Scatter 觸發", [sound("chime",.02,1.65,.61,54,hp=180,release=.42),
        sound("chime",.49,1.58,.42,66,hp=400,release=.35),leaf(.34,.29,.25,1.12),
        *cascade("harp",(69,73,76,78,81,85),at=.35,spacing=.18,duration=.68,level=.48,hp=470),
        *cascade("keys",(85,88,90),at=.48,spacing=.19,duration=.49,level=.24,hp=1000),
        *chord("keys",(73,76,81,85),1.23,1.10,.27)], -3.0)
    cue("fg_intro", 2.0, "免費遊戲開場牌", [silk(.02,.38,.28,.82),*cascade("fm",(69,73,76,78,85),
        at=.21,spacing=.14,duration=.84,level=.51,hp=410), *chord("harp",(69,73,78),1.0,.85,.27)], -4.1)
    cue("transition", 1.2, "進出免費遊戲過場", [silk(.06,.54,.52,.72,reverse=True,attack=.20),
        wings(.38,.45,.26,1.39),leaf(.46,.42,.20,.92),sound("chime",.52,.63,.42,82,hp=860,release=.21)], -5.3)
    cue("moon_lock", .90, "有 Scatter 的軸亮起月光", [sound("fm",.025,.82,.32,54,hp=150,release=.21),
        *cascade("chime",(73,78,85),at=.012,spacing=.105,duration=.51,level=.47,hp=760),glass(0,.25,1.10)], -3.8)
    cue("moon_respin", .40, "未鎖軸重轉", [silk(0,.32,.55,.95,reverse=True,attack=.055),
        wings(.102,.22,.36,1.48),sound("chime",.14,.22,.25,83,hp=730)], -5.4)
    cue("vine_grow", .17, "藤蔓每格生長，E5", [leaf(.0,.12,.20,1.24),sound("harp",.012,.153,.73,76,hp=570,release=.048)], -5.5)
    cue("vine_wild", .35, "藤蔓變 Wild／花開", [leaf(0,.16,.35,1.2),cork(.048,.22),
        sound("chime",.064,.274,.58,81,hp=900,release=.073)], -3.7)
    cue("vine_spread", .42, "黏住 Wild 長到鄰格", [leaf(0,.28,.44,.78,reverse=True,attack=.048),
        sound("wood",.08,.12,.15,rate=.62,hp=250),*cascade("harp",(68,73,76),at=.02,spacing=.075,duration=.23,level=.43)], -5)
    cue("sticky_lock", .30, "藤蔓花環扣合", [leaf(0,.11,.30,1.14),glass(.058,.37,1.12),sound("marimba",.047,.24,.50,78,hp=520)], -4.8)
    cue("potion_fall", .36, "藥瓶下落", [silk(0,.29,.40,1.19,reverse=True,attack=.057),
        *cascade("fm",(80,76,73),at=.01,spacing=.062,duration=.17,level=.21,hp=490),glass(.155,.24,1.25)], -5.0)
    for idx, mult in enumerate((2,3,5)):
        layers = [sound("splash",0,.39,.49+idx*.08,rate=1.24+idx*.18,hp=420+idx*120,lp=6500,release=.09),
                  glass(.034,.29+idx*.06,1.15+idx*.16),
                  bubbles(.13,.28,.18+idx*.07,1.02+idx*.10,offset=.32),
                  *cascade("marimba",(73+idx*3,78+idx*3),at=.025,spacing=.085,duration=.32,
                           level=.23+idx*.07,hp=540+idx*200)]
        cue(f"potion_splash_{mult}", .50, f"{mult}× 藥瓶落格潑濺", layers, -6.2+idx*1.65)
    cue("potion_stack", .50, "同一格藥瓶倍率疊加", [bubbles(.01,.34,.43,1.28,offset=.32),
        *cascade("keys",(73,76,80,85),at=.024,spacing=.068,duration=.24,level=.31,hp=650)], -4.5)
    cue("potion_win", .60, "藥瓶倍率中獎輔音", [bubbles(0,.40,.37,1.36,offset=.30),
        *chord("fm",(76,81,85),.105,.44,.32)], -6.8, .49)

    cue("pick_vesper", .80, "選角｜薇絲珀", [silk(0,.39,.39,1.02),leaf(.11,.26,.23,1.31),
        *cascade("harp",(66,69,73,76,81),at=.10,spacing=.073,duration=.38,level=.53)], -5)
    cue("pick_isolde", .80, "選角｜伊索德", [glass(.007,.41,1.24),cork(.10,.37),bubbles(.18,.47,.49,1.09,offset=.25),
        *cascade("marimba",(73,80),at=.16,spacing=.105,duration=.38,level=.35)], -4.8)
    cue("act_vesper", .50, "薇絲珀出手前", [silk(0,.29,.41,1.22),*cascade("harp",(64,69,73,78),at=.04,spacing=.055,duration=.27,level=.49)], -5.2)
    cue("act_isolde", .50, "伊索德出手前", [glass(0,.17,.96),glass(.085,.19,1.35),cork(.16,.45),
        bubbles(.23,.22,.31,1.28,offset=.33)], -4.9)
    cue("hostess_win_vesper", .60, "薇絲珀中獎反應", [silk(.022,.27,.35,1.14),leaf(.055,.2,.18,1.34),
        *chord("harp",(73,76,81),.12,.43,.37)], -6.2)
    cue("hostess_win_isolde", .60, "伊索德中獎反應", [glass(.006,.32,1.32),bubbles(.088,.33,.44,1.13,offset=.48),
        *chord("fm",(69,76,83),.089,.44,.22)], -6.1)

    cue("act_h1",.65,"月下夜花", [leaf(0,.22,.35,.96),*cascade("chime",(76,81,85),at=.055,spacing=.097,duration=.31,level=.49,hp=780)], -4.7)
    cue("act_h2",.53,"水晶香水瓶", [glass(0,.47,1.24),silk(.075,.23,.42,1.57),sound("keys",.12,.34,.42,81,hp=600)], -4.5)
    cue("act_h3",.56,"毒藥瓶", [cork(.027,.41),glass(.014,.29,.91),bubbles(.124,.35,.61,1.19,offset=.24)], -4.7)
    cue("act_h4",.58,"黑玫瑰", [leaf(.00,.31,.50,.76),sound("harp",.065,.36,.53,66,hp=530),sound("wood",.17,.12,.17,rate=1.14,hp=470)], -5.2)
    cue("act_w_vesper",.60,"薇絲珀 Wild", [leaf(.019,.29,.28,.80,reverse=True),*cascade("harp",(69,73,81,85),at=.04,spacing=.061,duration=.32,level=.42)], -5)
    cue("act_w_isolde",.60,"伊索德 Wild", [glass(.011,.39,1.31),bubbles(.10,.39,.46,1.37,offset=.27),
        *chord("marimba",(73,76,83),.13,.38,.22)], -5)
    cue("act_s",.60,"月光燈籠 Scatter", [glass(0,.19,.88),sound("chime",.038,.51,.65,76,hp=870,release=.13)], -4.5)
    cue("act_low",.42,"低獎字牌", [sound("wood",0,.10,.27,rate=1.08,hp=500),sound("marimba",.038,.30,.6,71,hp=515)], -6.5)

    cue("amb_moth", .81, "遠處蛾翅", [wings(.03,.42,.28,1.23),wings(.30,.33,.20,1.43)], -14, .4)
    cue("amb_drip", 1.03, "溫室水滴", [sound("drip",.0,.64,.47,rate=1.13,hp=390,lp=6100,release=.16),
        sound("drip",.39,.44,.24,rate=.96,offset=.18,hp=500,release=.16)], -15, .4)
    cue("amb_glass", 1.12, "玻璃微響", [sound("glass_lid",0,.75,.44,rate=.69,hp=300,lp=4900,release=.23),
        sound("glass2",.29,.60,.17,rate=.69,hp=570,lp=5200,release=.24)], -16, .37)
    cue("amb_bubble", 1.21, "伊索德旁的燒瓶", [bubbles(.02,.71,.39,.96,offset=.19),bubbles(.41,.66,.21,1.09,offset=.44)], -15, .4)
    cue("amb_leaves", 1.12, "遠處葉片", [leaf(.012,.62,.33,.78,release=.16),leaf(.28,.66,.32,.91,offset=.03,release=.18)], -15, .38)
    cue("amb_chime", 1.62, "遠處風鈴", [sound("chime",.08,1.30,.36,81,hp=850,lp=6300,release=.41),
        sound("chime",.43,1.03,.22,85,hp=810,lp=5800,release=.43)], -15.7, .40)
    if only:
        return
    ambient = Mix(studio, 24)
    rng = np.random.default_rng(SEED)
    # Overlapping crossfaded takes keep the same room tone across the 24-second boundary.
    for name, spacing, duration, level, hp, lp in (
        ("wind", 2.5, 3.6, .30, 240, 4600), ("brook", 1.73, 2.5, .14, 310, 5100),
        ("crickets", 2.4, 3.5, .055, 1200, 7900)):
        source_length = len(studio.raw(name))/SR
        duration = min(duration, source_length * .96)
        window_step = min(spacing, duration * .72)
        for at in np.arange(0, 24, window_step):
            offset = rng.uniform(0, max(0,source_length-duration-.01))
            ambient.put(name, at, duration, level*rng.uniform(.87,1.12), wrap=True,
                        offset=offset, hp=hp, lp=lp, attack=duration*.21, release=duration*.24,
                        pan=float(rng.uniform(-.22,.22)))
    for at, pan in ((2.8,-.35),(6.84,.43),(13.12,-.26),(18.23,.18),(21.53,-.48)):
        ambient.put("drip",at,.55,.114,wrap=True,pan=pan,hp=595,lp=4900,release=.15)
    studio.write("amb_bed", ambient, peak=-20, loop=True, note="24 秒溫室底噪：微風、遠水滴與夜蟲", gain_value=.48)


def write_listen(studio):
    rows = []
    for group, title in (("music", "音樂"), ("sfx", "音效")):
        rows.append(f"<h2>{title}</h2>")
        for cue, item in studio.manifest[group].items():
            label = html.escape(item["usage"])
            filename = html.escape(item["file"], quote=True)
            flag = " · 循環" if item["loop"] else ""
            rows.append(f'<section><strong>{cue}</strong><span>{label} · {item["seconds"]:.2f} 秒{flag}</span>'
                        f'<audio controls preload="none" src="../../../static/assets/audio/{filename}"></audio></section>')
    page = """<!doctype html>
<html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Midnight Bloom 音效試聽</title>
<style>
:root{color-scheme:dark}body{font:16px system-ui;margin:32px auto;padding:0 16px;max-width:960px;background:#16101d}
h1,h2,strong{color:#f0d199}section{display:grid;grid-template-columns:190px 1fr auto;align-items:center;gap:14px;padding:8px 0;border-bottom:1px solid #382944}
audio{height:34px;width:230px}@media(max-width:700px){section{grid-template-columns:1fr}audio{width:100%}}
</style><h1>Midnight Bloom 音效試聽</h1>
"""
    (SOURCE / "listen.html").write_text(page + "\n".join(rows) + "</html>\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--background-only", action="store_true")
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    SOURCE.mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    studio = Studio(work)
    changed = set(MUSIC) | {"reel_tension"}
    for name, (bpm, flavor) in MUSIC.items():
        studio.write(name, compose_music(studio, bpm, flavor), loop=True, music=bpm,
                     note={"main": "主遊戲溫室夜曲：連奏鋼琴與延音",
                           "vesper": "薇絲珀免費遊戲：鋼琴與豎琴",
                           "isolde": "伊索德免費遊戲：低音鋼琴與馬林巴"}[flavor])
        print(f"{name}: {bpm} BPM", flush=True)
    effect_cues(studio, {"reel_tension"} if args.background_only else None)
    if args.background_only:
        previous = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))
        studio.manifest["sfx"] = previous["sfx"] | studio.manifest["sfx"]
        unchanged = [row for row in json.loads((SOURCE / "LICENSES.json").read_text(encoding="utf-8"))
                     if Path(row["output_filename"]).stem not in changed]
        studio.licenses = unchanged + studio.licenses
    used = {row["source_id"] for row in studio.licenses}
    json_save(SOURCE / "SOURCES.json", [s for k,s in studio.sources.items() if k in used])
    json_save(SOURCE / "LICENSES.json", studio.licenses)
    json_save(SOURCE / "manifest.json", studio.manifest)
    write_listen(studio)
    print(f"Built {len(studio.manifest['music'])} music loops and {len(studio.manifest['sfx'])} effects.")


if __name__ == "__main__":
    main()


