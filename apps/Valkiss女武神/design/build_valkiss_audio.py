"""Render VALKISS from the approved picks and local CC0 instrument recordings."""

import argparse
import hashlib
import html
import json
import math
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from scipy import signal


DESIGN = Path(__file__).resolve().parent
LIBRARY = DESIGN.parents[2] / "library" / "sounds"
SOURCE = DESIGN / "source" / "valkiss_audio"
TEMP = Path("D:/AI-work/temp/valkiss/audio")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
RATE = 44100
MUSIC = {"bgm_main": ("main", 76), "bgm_fs_sigrun": ("sigrun", 88), "bgm_fs_freya": ("freya", 88)}
PITCHED = {"line_draw": "D4", "spear_pierce": "D4", "spear_wild": "D4", "shield_stack": "D4"}
NOTES = (
    (62, 65, 69), (67, 65, 64), (62, 60, 57), (60, 64, 62),
    (62, 65, 69), (71, 69, 67), (65, 64, 60), (64, 60, 62),
    (69, 72, 71), (67, 69, 65), (64, 67, 71), (69, 65, 62),
    (65, 69, 74), (72, 71, 67), (69, 65, 64), (60, 64, 62),
)
CHORDS = ((50, 53, 57), (55, 59, 62), (48, 52, 55), (50, 53, 57),
          (50, 53, 57), (43, 47, 50), (53, 57, 60), (48, 52, 55),
          (53, 57, 60), (55, 59, 62), (48, 52, 55), (50, 53, 57),
          (53, 57, 60), (55, 59, 62), (43, 47, 50), (48, 52, 55))

RAW = {
    "harp": "VCSL/KSHarp_D4_mf1.wav",
    "lyre": "VCSL/BowedPsaltery_C4_Main_Pluck_rr1.wav",
    "bow": "VCSL/BowedPsaltery_C4_Main_LongBow_rr1.wav",
    "strings": "VSCO-2-CE/LLVln_ArcoVib_C4_p.wav",
    "horn": "VSCO-2-CE/MOHorn_sus_C3_v1_1.wav",
    "trumpet": "VSCO-2-CE/Sum_SHTrumpet_stac_C3_v1_rr1.wav",
    "frame": "VCSL/Tamb1_Hit_v2_rr1_Mid.wav",
    "skin": "VCSL/Darbuka_1_hit_vl2_rr1.wav",
    "rim": "VCSL/Darbuka_4_hit_vl2_rr1.wav",
    "timp": "VCSL/Timpani1_Hit_v3_rr3_Sum.wav",
    "cymbal": "VCSL/Fing_Cymb.wav",
    "shaker": "VCSL/LShaker_Hit_rr1_Mid.wav",
    "stone": "oga-75-cc0-breaking-falling-hit-sfx/bfh1_rock_falling_03.ogg",
    "tile": "oga-75-cc0-breaking-falling-hit-sfx/bfh1_rock_breaking_02.ogg",
    "metal": "oga-75-cc0-breaking-falling-hit-sfx/bfh1_metal_hit_04.ogg",
}
MIDI = {"harp": 62, "lyre": 60, "bow": 60, "strings": 60, "horn": 48, "trumpet": 48}


@dataclass(frozen=True)
class Layer:
    sample: str
    start: float
    length: float
    gain: float = 1
    shift: float = 0
    high: float = 75
    low: float = 8500
    pan: float | tuple = 0
    offset: float = 0
    reverse: bool = False
    attack: float = .002
    release: float = .045


@dataclass(frozen=True)
class Cue:
    seconds: float
    layers: tuple
    important: bool = False
    gain: float = .8
    target: float = -18.5
    loop: bool = False


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def decode(path):
    data = subprocess.check_output([FFMPEG, "-v", "error", "-i", str(path), "-f", "f32le",
                                    "-ar", str(RATE), "-ac", "2", "pipe:1"])
    return np.frombuffer(data, "<f4").reshape(-1, 2).copy()


def empty(seconds):
    return np.zeros((round(seconds * RATE), 2), dtype=np.float32)


def level(amplitude):
    return 20 * math.log10(max(float(amplitude), 1e-12))


def band(audio, high, low):
    return signal.sosfilt(signal.butter(2, (high, low), btype="bandpass", fs=RATE, output="sos"),
                          audio, axis=0).astype(np.float32)


def mix_into(track, sample, seconds, wrap=False):
    start = round(seconds * RATE)
    if wrap:
        start %= len(track)
    count = min(len(sample), len(track) - start)
    if count > 0:
        track[start:start + count] += sample[:count]
    if wrap and count < len(sample):
        track[:len(sample) - count] += sample[count:]


class Studio:
    def __init__(self):
        self.bank = {}
        self.paths = {}
        self.used = set()
        self.audio = {}
        self.layers = {}
        self.licenses = []
        for entry in read_json(SOURCE / "PICKS.json"):
            filename = entry["output_filename"]
            self.register(filename.removesuffix(".ogg"), SOURCE / "picks" / filename, entry)
        catalog = {item["path"]: (pack, item) for pack in read_json(LIBRARY / "cc0-raw/catalog.json")
                   for item in pack["files"]}
        for name, filename in RAW.items():
            relative = "cc0-raw/" + filename
            pack, item = catalog[relative]
            self.register(name, LIBRARY / relative, {
                "author": item["author"], "license": pack["license"], "sha256": item["sha256"],
                "source_url": item.get("download_url") or pack["source_url"],
                "source_id": item.get("original_filename", filename),
            })

    def register(self, key, path, meta):
        self.paths[key] = path
        self.bank[key] = meta

    def recording(self, key):
        self.used.add(key)
        if key not in self.audio:
            waveform = decode(self.paths[key])
            peak = np.max(np.abs(waveform))
            first = int(np.argmax(np.max(np.abs(waveform), axis=1) >= .015 * peak))
            self.audio[key] = waveform[max(0, first - 32):] / max(.00001, peak)
        return self.audio[key]

    def render_layer(self, item):
        key = (item.sample, item.length, item.gain, item.shift, item.high, item.low, item.pan,
               item.offset, item.reverse, item.attack, item.release)
        self.used.add(item.sample)
        if key in self.layers:
            return self.layers[key]
        raw = self.recording(item.sample)
        rate = 2 ** (item.shift / 12)
        frames = round(item.length * RATE)
        index = np.arange(frames) * rate + item.offset * RATE
        axis = np.arange(len(raw))
        audio = np.stack([np.interp(index, axis, c, right=0) for c in raw.T], axis=1)
        if item.reverse:
            audio = audio[::-1].copy()
        audio = band(audio, item.high, item.low)
        attack = min(frames // 2, round(item.attack * RATE))
        release = min(frames // 2, round(item.release * RATE))
        if attack:
            audio[:attack] *= np.linspace(0, 1, attack)[:, None]
        if release:
            audio[-release:] *= np.linspace(1, 0, release)[:, None] ** 2
        pan = np.linspace(*item.pan, frames) if isinstance(item.pan, tuple) else np.full(frames, item.pan)
        audio *= np.stack((np.minimum(1, 1 - pan), np.minimum(1, 1 + pan)), axis=1) * item.gain
        self.layers[key] = audio
        return audio

    def note(self, sample, start, length, gain, midi, **kw):
        return Layer(sample, start, length, gain, midi - MIDI[sample], **kw)

    def arrange(self, track, layers, wrap=False):
        for item in layers:
            mix_into(track, self.render_layer(item), item.start, wrap)
        return track

    def music(self, role, bpm):
        beat = 60 / bpm
        items = []
        for bar in range(32):
            start = 2 * bar * beat
            motif = NOTES[bar % 16]
            chord = CHORDS[bar % 16]
            section_b = 8 <= bar % 16
            items.append(Layer("skin", start, .46, .27 if role == "sigrun" else .19,
                               shift=-2, high=48, low=2300))
            items.append(Layer("frame", start + beat, .3, .19, shift=-2, low=3600, pan=.14))
            divisions = (2, 4, 5) if role == "sigrun" else (2, 5)
            for division in divisions:
                items.append(Layer("rim", start + division * beat / 3, .13, .11,
                                   shift=-1, high=360, low=4800, pan=-.2))
            for step, midi in enumerate((chord[0] + 12, chord[2] + 12, chord[1] + 12, motif[0] + 12)):
                items.append(self.note("lyre", start + (step * 1.33) * beat / 3, beat * .82,
                                       .24 if role == "main" else .19, midi, pan=.24, low=4200))
            for degree, pan in ((chord[0] - 5, -.27), (chord[2], .26)):
                sound = "strings" if role == "freya" else "bow"
                items.append(self.note(sound, start, beat * 2.22, .095 if role == "freya" else .08,
                                       degree, attack=.11, release=.31, pan=pan, low=2400))
            offsets = (0, 2 / 3, 4 / 3) if section_b else (0, 1, 5 / 3)
            if role != "freya" or bar % 2 == 0:
                for n, (offset, midi) in enumerate(zip(offsets, motif)):
                    items.append(self.note("horn", start + offset * beat, beat * (.77 if n != 2 else .46),
                                           .24 if role == "sigrun" else .17, midi - 12,
                                           offset=.055, high=95, low=3600, attack=.035, release=.12, pan=-.14))
            if role == "sigrun" and bar % 4 in (2, 3):
                for n, midi in enumerate((motif[0] - 12, motif[1] - 12, motif[2])):
                    items.append(self.note("trumpet", start + (1 + n / 3) * beat, .23, .085, midi,
                                           low=4400, pan=.20))
            if role == "freya" or section_b:
                for n, midi in enumerate(motif[1:]):
                    items.append(self.note("harp", start + (.66 + n) * beat, .68, .13,
                                           midi + 12, high=1200, low=5700, pan=.36 if n % 2 else -.31))
            if bar % 4 == 0:
                items.append(Layer("cymbal", start + .012, .80, .032, shift=-3, high=2100, low=6500))
        return self.arrange(empty(64 * beat), items, wrap=True)

    def texture(self, key, seconds, grain, seed, high, low):
        """Periodic overlap-add of a recording. All tails wrap around sample zero."""
        g = np.random.default_rng(seed)
        source = self.recording(key)
        length = min(round(grain * RATE), len(source))
        track = empty(seconds)
        density = max(2, math.ceil(len(track) / (length / 2.6)))
        window = np.sin(np.linspace(0, np.pi, length)) ** 2
        for i in range(density):
            start = int(g.integers(0, max(1, len(source) - length)))
            clip = band(source[start:start + length], high, low) * window[:, None]
            balance = g.uniform(-.27, .27)
            clip *= (1 - max(0, balance), 1 + min(0, balance))
            mix_into(track, clip, seconds * i / density, wrap=True)
        return track / max(.00001, np.max(np.abs(track)))

    def provenance(self, filename):
        for key in sorted(self.used):
            entry = self.bank[key]
            path = self.paths[key]
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            is_pick = path.parent == SOURCE / "picks"
            if not is_pick and not sha.startswith(entry["sha256"]):
                raise ValueError(f"Source hash changed: {path}")
            record = {
                "output_filename": filename, "source_file": path.relative_to(DESIGN.parents[3]).as_posix(),
                "source_id": entry.get("source_id"),
                "source_url": entry["source_url"] or "https://github.com/LuminaBench/lumina-sfx",
                "author": entry["author"], "license": entry["license"], "sha256": sha,
            }
            if is_pick:
                record["picks_catalog_sha256"] = entry["sha256"]
            self.licenses.append(record)


def recipes(studio):
    L = Layer
    N = studio.note
    sounds = {}

    def add(name, seconds, *layers, important=False, gain=.8, target=-18.5, loop=False):
        sounds[name] = Cue(seconds, layers, important, gain, target, loop)

    add("btn", .112, L("metal", 0, .075, .7, 2, 1200, 5600), L("rim", .018, .065, .24, 2, 700, 6100),
        important=True, gain=.77)
    add("ui_chip", .125, L("ui_chip__1", 0, .095, .8, -2, 800, 6000), N("lyre", .028, .085, .20, 74))
    add("ui_buy", .5, L("ui_buy__1", 0, .21, .7, -2, 260, 6800), L("metal", .038, .13, .28, 1, 1100),
        *(N("harp", .055 + i * .035, .38, .26, n) for i, n in enumerate((62, 69, 77))), important=True)
    add("spin", .30, L("spin__1", 0, .29, .84, 1, 210, 5900, (-.36, .26)),
        N("lyre", .032, .25, .46, 62, low=4200))
    for i in range(5):
        add(f"reel_stop_{i+1}", .15, L("reel_stop__1", 0, .13, .73, -2 + i * .45, 330, 6500),
            L("stone", .004, .10, .52, -1.8 + i * .4, 190, 4400),
            L("rim", .010, .09, .22, -.5 + i * .3, 1000, 5400), important=True)
        add(f"scatter_{i+1}", .5, L("scatter__1", 0, .24, .62, -.8 + i * .55, 350, 6600),
            L("scatter__2", .045, .42, .36, -2 + i, 950, 5800),
            N("harp", .044, .45, .39, (62, 65, 67, 69, 74)[i], low=5200), important=True)
    add("reel_tension", 2.4, gain=.53, target=-25, loop=True)
    add("line_draw", .20, N("harp", 0, .18, .9, 62), N("lyre", .012, .16, .26, 62, low=3700))
    add("line_gold", .60, L("line_gold__1", 0, .52, .46, 2, 850, 6900, (-.55, .55)),
        L("line_gold__2", .038, .43, .25, 2, 1200, 4900),
        *(N("harp", .03 + i * .095, .3, .30, n, low=5300) for i, n in enumerate((62, 69, 74))))
    add("win_small", .60, N("trumpet", 0, .23, .63, 62, low=4100),
        N("horn", .13, .40, .56, 69, offset=.06, low=3000), N("lyre", .03, .48, .39, 74), important=True)
    add("win_medium", 1, N("horn", 0, .42, .74, 62, offset=.06, low=3500),
        N("trumpet", .19, .34, .42, 65, low=4500), N("horn", .38, .56, .63, 69, offset=.06),
        N("harp", .38, .52, .28, 74), L("cymbal", .39, .53, .24, -2, 1700), important=True)
    add("win_rollup_loop", 1.2, *(L("win_rollup__1", i * .15, .17, .31, 1.2 + (i % 3) * .25,
                                 900, 6000, -.28 if i % 2 else .2) for i in range(8)),
        *(L("win_rollup__2", i * .30, .16, .30, -2, 630, 4600) for i in range(4)),
        gain=.60, target=-24, loop=True)
    add("win_rollup_end", .50, N("harp", 0, .46, .5, 62), N("lyre", .055, .40, .38, 69),
        N("harp", .11, .35, .40, 77), L("win_rollup__2", 0, .23, .22, -1, 950))
    add("coin_shimmer", 1., L("coin_shimmer__1", 0, .55, .63, 2, 650, 6900, (-.45, .36)),
        L("ui_buy__2", .31, .35, .30, 2, 1200, 5500, (.32, -.3)), N("harp", .34, .54, .24, 81),
        L("cymbal", .17, .66, .18, 2, 2200, 6500), gain=.57, target=-22)
    add("bigwin_hit", 1., L("bigwin_hit__1", 0, .58, .69, -1, 170, 6700),
        L("shield_land__3", .012, .45, .73, -1, 1400, 6100), L("timp", 0, .66, .48, -2, 75, 2000),
        L("cymbal", .024, .64, .41, -2, 1450, 5900),
        N("horn", .08, .77, .40, 50, offset=.075), N("trumpet", .095, .37, .27, 62, high=950),
        important=True, gain=.87, target=-17)
    for i, tier in enumerate(("big", "super", "mega", "epic", "max")):
        d = (1.55, 1.88, 2.22, 2.56, 2.92)[i]
        fanfare = [
            L(("win_big_to_max__1", "win_big_to_max__2", "win_big_to_max__3")[i % 3],
              0, d * .67, .59, -2 + .6 * i, 46, 2950),
            L("cymbal", .018, d * .62, .24 + .045 * i, -3, 1470, 7600),
            L("shield_land__3", .025, .30, .25, -2 + i * .55, 1400, 6700),
        ]
        for step, midi in enumerate((62, 65, 69, 74)):
            start = .09 + step * d * .19
            fanfare.append(N("horn", start, min(d - start - .05, .40 + .14 * i), .52, midi - 12,
                             offset=.055, low=3900))
            fanfare.append(N("harp", start + .018, .45, .20 + .04 * i, midi + 12, high=860, pan=.24))
            if i > 0:
                fanfare.append(N("trumpet", start + .065, .26, .10 + i * .055, midi,
                                 high=560, low=4850, pan=-.28))
        if i >= 2:
            fanfare.append(N("strings", .53 * d, .42 * d, .29, 57, attack=.045, release=.18, pan=.22))
            fanfare.append(L("timp", .69 * d, .60, .33, i - 2, 55, 3600))
        add(f"win_{tier}", d, *fanfare, important=True, gain=.82 + i * .025, target=-19 + .45 * i)
    add("win_panel", 1, L("amb_stone__1", 0, .31, .57, -2, 260, 4100), L("metal", .02, .17, .29, 1, 1000),
        N("harp", .05, .8, .38, 74), N("horn", .23, .67, .31, 50, offset=.05))
    add("win_cap", 2, L("bigwin_hit__1", 0, .74, .76, -3, 130, 8000),
        L("shield_land__3", .013, .46, .67, 2, 1350, 8000),
        L("timp", .006, 1.2, .84, -3, 40, 3000), L("cymbal", .035, 1.6, .52, -1, 1150),
        *(N("horn", .14 + i * .18, 1.1, .47, n, offset=.06) for i, n in enumerate((50, 57, 62, 69))),
        N("trumpet", .66, .49, .56, 74, low=5700), N("harp", .69, .86, .42, 86),
        important=True, gain=1., target=-15.5)
    add("fg_trigger", 2.5,
        L("fg_trigger__2", 0, .73, .67, -2, 180, 6400), L("spin__2", .13, .51, .39, -2, 550, 5100),
        L("fg_trigger__1", .44, .65, .60, -1.4, 510, 7000), L("cymbal", .45, .70, .38, -2, 1650),
        L("fg_trigger__2", 1.35, .62, .64, -4, 130, 5700),
        *(N("horn", 1.37 + i * .14, .64, .53, n, offset=.055, low=4200)
          for i, n in enumerate((50, 57, 62))), N("harp", 1.69, .75, .34, 74),
        important=True, gain=.87, target=-17.6)
    add("gate_shut", 1.8, L("fg_trigger__2", 0, .53, .65, -3, 130, 4600, (-.45, .05)),
        L("gate_respin__1", 0, .52, .28, -7, 450, 3200, (.43, -.01)),
        L("gate_lock__1", .40, .26, .31, 2, 320, 4400), L("line_gold__1", .40, .27, .42, 3, 1400),
        L("timp", .53, .60, .92, -3, 40, 2500, offset=.025),
        L("bigwin_hit__1", .53, .48, .78, -2, 275, 6700),
        L("shield_land__2", .53, .13, .64, -2, 530, 5800),
        L("shield_land__3", .53, .30, .43, -1, 1500, 6800, offset=.021),
        L("fg_trigger__2", .77, .66, .46, -4, 155, 3800, (.18, -.25)),
        L("spin__2", .78, .59, .41, -2, 450, 4300, (-.15, .38)),
        L("cymbal", 1.37, .36, .18, -4, 1600, 5500), important=True, gain=.88)
    add("fg_intro", 2, L("shield_fall__2", 0, .66, .56, -.8, 235, 4300, (-.12, .13)),
        L("amb_stone__1", .70, .45, .57, -2, 160, 4800), L("shield_land__3", .705, .45, .25, -2, 1350),
        L("shield_land__2", .70, .11, .80, -2, 560, 6400), L("skin", .70, .32, .61, -3, 75, 3400),
        N("horn", .7, 1.03, .30, 50, offset=.065), N("harp", .82, .9, .23, 74))
    add("transition", 1.65, L("gate_respin__1", 0, .67, .50, -7, 330, 4800, (-.5, 0), attack=.006),
        L("spin__2", .01, .65, .43, -2, 460, 4800, (.38, 0), reverse=True),
        L("timp", .61, .48, .48, -4, 52, 2200, offset=.031), N("harp", .61, .69, .29, 69, low=4900),
        L("spin__1", .71, .42, .48, -2, 420, 5600, (0, .55)),
        L("gate_respin__1", .71, .90, .43, -6, 330, 3500, (.06, -.44), release=.38), target=-20)
    add("gate_lock", .9, L("gate_lock__2", 0, .37, .79, -2, 430, 6750),
        L("gate_lock__1", .014, .69, .35, 2, 200, 3900), L("metal", .11, .29, .37, -1, 1300),
        N("lyre", .13, .60, .28, 50), important=True)
    add("gate_respin", .40, L("gate_respin__1", 0, .39, .7, 2, 760, 6500, (.47, -.37)),
        L("gate_lock__2", .013, .13, .34, 2, 1400, 5400))
    add("spear_throw", .36, L("spear_throw__1", 0, .34, .89, -1, 420, 7200, (-.82, .82)),
        L("spear_throw__2", .039, .26, .27, 2, 1900, 6200, (-.66, .8)))
    add("spear_pierce", .17, L("spear_pierce__1", 0, .15, .42, -2, 500, 5600),
        N("lyre", .013, .152, .80, 62, low=3200), L("tile", .006, .105, .23, 1, 900, 4600))
    add("spear_wild", .35, L("spear_wild__1", 0, .23, .40, -2, 285, 6100),
        N("harp", .024, .31, .73, 62, high=150, low=4300),
        N("lyre", .027, .28, .29, 74, high=610, low=4500),
        L("shield_land__3", .034, .23, .63, 2, 1300, 5450), important=True)
    add("sticky_lock", .30, L("sticky_lock__1", 0, .22, .76, -1, 720, 6700),
        L("sticky_lock__2", .055, .22, .32, 1, 1350, 6100))
    add("shield_fall", .36, L("shield_fall__2", 0, .34, .78, -4, 165, 2800, (.30, -.10)),
        L("shield_fall__1", .045, .24, .25, -2, 650, 4500, (.22, -.16)))
    for i, value in enumerate((2, 3, 5)):
        add(f"shield_land_{value}", .50,
            L("shield_land__1", 0, .35, .65, (-3, -.5, 1)[i], (125, 250, 290)[i], 4200),
            L("shield_land__2", .006, .14, .39 + .09 * i, -.7 + i * 1.2, 750, 6800),
            L("shield_land__3", .019, .37, .28 + .11 * i, -3 + i * 2, 1450, 7500),
            N("harp", .04, .41, .26 + .09 * i, (62, 69, 74)[i]),
            important=True, gain=.78 + .045 * i)
    add("shield_stack", .5, L("shield_stack__1", 0, .40, .52, -1, 310, 4300),
        N("harp", .015, .44, .79, 62, low=4000), L("shield_land__3", .051, .24, .23, 1, 1600, 5200))
    add("wall_lock", .60, L("wall_lock__1", 0, .52, .62, -2, 180, 6000),
        L("wall_lock__2", .012, .18, .48, -1, 720, 6400),
        L("shield_land__3", .115, .41, .45, -1, 1450, 6900),
        L("skin", 0, .28, .39, -4, 65, 2300), important=True)
    add("shield_win", .6, L("shield_win__1", 0, .50, .37, -2, 900, 6800), N("harp", 0, .48, .53, 69),
        N("lyre", .09, .43, .24, 74), gain=.56, target=-21)
    add("act_h1", .57, L("act_h1__1", 0, .28, .64, 2, 250, 4700, (-.25, .25)),
        L("spin__1", .12, .32, .56, -1, 540, 5450, (.3, -.3)), L("metal", .07, .18, .15, -2, 1400))
    add("act_h2", .50, L("act_h2__1", 0, .37, .64, -3, 330, 6500),
        L("act_h2__2", .09, .27, .38, -1, 980, 5500), L("stone", .082, .23, .29, -2, 170, 3400))
    add("act_h3", .60, N("horn", 0, .49, .78, 55, offset=.067, low=4200),
        N("trumpet", .083, .36, .24, 67, high=900, low=4000))
    add("act_h4", .65, L("act_h4__1", 0, .61, .61, 2, 490, 5750),
        L("line_gold__2", .02, .50, .42, 1, 630, 6500), N("harp", .18, .36, .25, 74))
    add("act_w_sigrun", .52, L("spear_throw__2", 0, .34, .62, 1, 650, 7100, (-.35, .31)),
        N("lyre", .11, .39, .47, 69), L("spear_pierce__1", .20, .27, .34, 2, 1050))
    add("act_w_freya", .62, L("wall_lock__2", 0, .21, .5, 2, 650, 6100),
        L("shield_land__3", .09, .48, .56, -2, 1100), N("harp", .18, .40, .34, 77))
    add("act_s", .66, L("fg_trigger__2", 0, .55, .69, -1, 350, 6500),
        L("gate_lock__1", .10, .51, .36, 3, 740, 5300), N("lyre", .055, .44, .31, 62))
    add("act_low", .44, L("amb_stone__1", 0, .20, .51, 1, 525, 4600), N("lyre", .035, .38, .54, 74),
        gain=.60)
    add("amb_bed", 24, gain=.45, target=-31, loop=True)
    add("amb_banner", 1.45, L("act_valkyrie__2", 0, 1.28, .83, -4, 240, 4700, (-.3, .4)),
        L("spin__2", .23, .83, .28, -4, 430, 3700), gain=.42, target=-29)
    add("amb_ember", 1.45, L("amb_ember__1", 0, 1.32, .75, 2, 300, 5500, .36),
        L("gate_lock__1", .067, 1.02, .18, 1, 1100, 5100), gain=.4, target=-31)
    add("amb_bell", 1.15, L("amb_bell__1", 0, 1.05, .69, -3, 500, 4350, -.32),
        N("harp", .10, .87, .23, 69, high=430, low=3950), gain=.38, target=-29)
    add("amb_wing", 1.22, L("amb_wing__1", 0, 1.09, .61, -2, 310, 4350, (-.5, .45)),
        L("spin__1", .36, .46, .24, -4, 700, 3800), gain=.39, target=-30)
    add("amb_stone", .87, L("amb_stone__1", 0, .78, .67, -3, 330, 4700, .27),
        L("stone", .075, .36, .27, -4, 460, 4200), gain=.37, target=-28)
    add("amb_horn_far", 1.85, N("horn", 0, 1.65, .68, 50, high=215, low=1400,
                                 offset=.08, attack=.007, release=.5, pan=-.43),
        N("horn", .22, 1.50, .19, 57, high=380, low=1250, offset=.08, release=.46, pan=.44),
        gain=.40, target=-29)
    add("pick_sigrun", .55, L("act_valkyrie__1", 0, .48, .66, 1, 380, 6300),
        L("spear_throw__1", .08, .31, .37, -2, 460), N("lyre", .14, .34, .25, 62))
    add("pick_freya", .60, L("act_valkyrie__2", 0, .53, .55, 2, 420, 6300),
        L("shield_land__2", .12, .17, .40, -1, 1050), N("harp", .16, .39, .31, 69))
    add("act_sigrun", .51, L("act_valkyrie__1", 0, .44, .63, -2, 460, 5600),
        L("sticky_lock__1", .11, .26, .32, -2, 1000))
    add("act_freya", .55, L("act_valkyrie__2", 0, .5, .63, -1, 350, 5200),
        L("wall_lock__1", .145, .34, .35, 1, 770, 4900))
    add("valkyrie_win_sigrun", .72, L("act_valkyrie__1", 0, .64, .65, 2, 460, 5900),
        L("spear_throw__1", .10, .43, .40, -2, 560), L("metal", .19, .36, .31, 2, 1350))
    add("valkyrie_win_freya", .76, L("act_valkyrie__2", 0, .66, .61, 1, 400, 6400),
        L("shield_land__3", .19, .45, .39, -2, 1500), L("wall_lock__1", .075, .42, .31, 1, 650))
    return sounds


def render_cue(studio, name, cue):
    if name == "amb_bed":
        return (.61 * studio.texture("amb_bed__2", cue.seconds, 3., 12, 170, 4300)
                + .38 * studio.texture("shield_fall__2", cue.seconds, .78, 8, 160, 1600)
                + .19 * studio.texture("act_valkyrie__2", cue.seconds, .57, 31, 250, 2200))
    if name == "reel_tension":
        t = np.arange(round(cue.seconds * RATE)) / RATE
        swell = (.65 + .25 * np.cos(2 * np.pi * (t / cue.seconds + .35)))[:, None]
        tremolo = (.79 + .21 * np.cos(2 * np.pi * 5 * t))[:, None]
        fire = studio.texture("reel_tension__1", cue.seconds, .95, 28, 220, 4200)
        strings = studio.texture("reel_tension__2", cue.seconds, 1.7, 19, 210, 3200)
        return (.35 * fire + .61 * strings * tremolo) * swell
    track = studio.arrange(empty(cue.seconds), cue.layers, wrap=cue.loop)
    if cue.important:
        # Parallel presence EQ keeps the themed strike/body while adding information above a phone's low end.
        presence = {
            "bigwin_hit": 2.8, "spear_wild": 1.6, "gate_shut": 1.35,
            "shield_land_2": 1.35, "fg_trigger": 1.35, "scatter_1": 1.35,
        }.get(name, .75)
        high = band(track, 1250, 5700)
        track += presence * high
    return track


def master(audio, target, loop):
    if not loop:
        tail = min(len(audio) // 4, round(.022 * RATE))
        audio[-tail:] *= np.linspace(1, 0, tail)[:, None]
    window = min(len(audio), round(.08 * RATE))
    grid = audio[:len(audio) // window * window].reshape(-1, window, 2)
    block_rms = np.sqrt(np.mean(grid * grid, axis=(1, 2)))
    reference = np.sqrt(np.mean(audio * audio)) if loop else np.quantile(block_rms, .85)
    audio *= 10 ** (target / 20) / max(1e-7, reference)
    true_peak = float(np.max(np.abs(signal.resample_poly(audio, 4, 1, axis=0))))
    audio *= min(1, 10 ** (-2.5 / 20) / max(1e-7, true_peak))
    return audio


def encode(path, audio, quality):
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "2",
                    "-i", "pipe:0", "-fflags", "+bitexact", "-c:a", "libvorbis", "-q:a", str(quality),
                    str(path)], input=audio.astype("<f4").tobytes(), check=True)


def listen_page(manifest):
    rows = []
    for group in ("music", "sfx"):
        rows.append(f"<h2>{group.upper()}</h2>")
        for name, entry in manifest[group].items():
            loop = " loop" if entry.get("loop", group == "music") else ""
            rows.append(f'<label>{html.escape(name)} <audio controls preload="none"{loop} '
                        f'src="out/{html.escape(Path(entry["file"]).name)}"></audio></label>')
    return """<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>VALKISS 音效試聽</title><style>
body{margin:2rem auto;max-width:46rem;padding:0 1rem;background:#211819;color:#f8e5b6;font:1rem system-ui}
label{display:flex;align-items:center;justify-content:space-between;gap:1rem;margin:.5rem 0}
audio{width:min(55vw,20rem)}</style><h1>VALKISS 音效試聽</h1>
<p>依原檔電平試聽。遊戲音量請依 manifest。</p>""" + "\n".join(rows) + """
<script>document.addEventListener('play',e=>{for(const a of document.querySelectorAll('audio'))
if(a!==e.target)a.pause()},true)</script></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--temp", type=Path, default=TEMP)
    staging = parser.parse_args().temp / "render"
    staging.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    manifest = {"music": {}, "sfx": {}, "pitched": PITCHED, "voice": {}}
    for name, (role, bpm) in MUSIC.items():
        studio.used.clear()
        audio = master(studio.music(role, bpm), -24, loop=True)
        filename = name + ".ogg"
        encode(staging / filename, audio, 4)
        studio.provenance(filename)
        manifest["music"][name] = {
            "file": "valkiss/" + filename, "bpm": bpm, "beatSeconds": 60 / bpm, "loopBeats": 64,
            "loopFrames": len(audio), "sampleRate": RATE, "meter": "6/8", "gain": .55,
        }
    for name, cue in recipes(studio).items():
        studio.used.clear()
        audio = master(render_cue(studio, name, cue), cue.target, cue.loop)
        filename = name + ".ogg"
        encode(staging / filename, audio, 4)
        studio.provenance(filename)
        manifest["sfx"][name] = {"file": "valkiss/" + filename, "seconds": len(audio) / RATE,
                                 "gain": cue.gain, "loop": cue.loop, "important": cue.important}
    voices = {
        "pick": ("My spear is yours.", "Stand behind me."),
        "opening": ("The sky is burning beautifully.", "A fine dawn for it."),
        "cast": ("Fly true!", "Shields down!"),
        "moon": ("One more gate.", "Wait. It is opening."),
        "fg": ("Let the storm begin!", "To the hall!"),
        "fgexit": ("Every spear found its mark.", "The wall held."),
        "idle1": ("The wind is with us.", "No hurry."),
        "idle2": ("Sharpened and ready.", "I can hold this all day."),
        "idle3": ("Look at that light.", "Quiet up here."),
        "spin1": ("Again!", "Steady."),
        "spin2": ("Straight ahead.", "Good footing."),
        "spin3": ("Watch closely.", "Here we go."),
        "inside1": ("Hold the line!", "Closer together."),
        "inside2": ("Deeper!", "Lock them in."),
        "inside3": ("The row is ours.", "Feel that weight?"),
        "inside4": ("Keep throwing.", "Nothing gets through."),
    }
    for cue, lines in voices.items():
        for role, line in zip(("sigrun", "freya"), lines):
            manifest["voice"][f"voice_{cue}_{role}"] = {"status": "pending", "line": line, "maxSeconds": 2}
    destination = SOURCE / "out"
    destination.mkdir(exist_ok=True)
    for name in manifest["music"] | manifest["sfx"]:
        filename = name + ".ogg"
        shutil.copyfile(staging / filename, destination / filename)
    write_json(SOURCE / "manifest.json", manifest)
    write_json(SOURCE / "LICENSES.json", studio.licenses)
    (SOURCE / "listen.html").write_text(listen_page(manifest), encoding="utf-8")
    print(f"{len(manifest['music'])} music, {len(manifest['sfx'])} sound effects, "
          f"{len(manifest['voice'])} voices pending")


if __name__ == "__main__":
    main()
