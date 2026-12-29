"""Shared machinery for the recorded rebuilds — Hypno Monkey's copy (2026-12-09).

Copied from new-games/static-shift/audio/rec-1206/tools/rec_common.py (itself Pickle Panic's, 2026-12-06) so this
game's build does not import across projects. Unchanged except this docstring: the registry of the recordings on
this Mac (only the libraries already on disk with SHA-256 manifests: new-games/delft-tulips/audio/sources,
new-games/hairpin-heat/audio/sources, and the Delft Tulips 11-26 downloads), SHA-256 verification against each
library's download manifest, decoding, the DSP helpers, BS.1770 loudness, 4x oversampled true peak, the room
reverb (the ONLY generated signal: an exponentially decaying noise impulse response used as an effect), a
multi-sample instrument and a loop sequencer with stems, encoding and measuring. The game's builder
(build_hypno_rec.py) sets its own SEED and registers the extra recordings it uses.

Nothing here synthesises a sound: no oscillator, no noise layer. Processing only: cut, re-pitch by resampling,
layer, filter, envelope, pan, a short Haas delay, a soft peak limiter, and the reverb send.
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import hashlib
import json
import subprocess
import tempfile
import zipfile
import zlib
from collections import OrderedDict
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import butter, lfilter, oaconvolve, resample_poly, sosfilt

# ── paths ────────────────────────────────────────────────────────────────────
WORKSPACE = Path("/Users/stone/stake-engine")
FF = "/Users/stone/.local/bin/ffmpeg"
HAIRPIN_FS = WORKSPACE / "new-games/hairpin-heat/audio/sources"
DELFT_FS = WORKSPACE / "new-games/delft-tulips/audio/sources"            # was obsidian-sun/audio/sources
DELFT_1126 = WORKSPACE / "new-games/delft-tulips/audio/delft-1126/sources"  # was obsidian-sun/audio/delft-1126
KENNEY = DELFT_FS / "kenney"

SR = 44100
SEED = 20261206


def N(seconds: float) -> int:
    return int(round(seconds * SR))


def T(n: int) -> np.ndarray:
    return np.arange(n) / SR


def gdb(d: float) -> float:
    return float(10 ** (d / 20))


def rng_for(name: str) -> np.random.Generator:
    return np.random.default_rng([SEED, zlib.crc32(name.encode())])


# ── the recordings ───────────────────────────────────────────────────────────
# key: (collection, file under the collection's folder, id, title, author, url)
_FS = "https://freesound.org/people/{}/sounds/{}/"
SOURCES: dict[str, tuple[str, str, str, str, str, str]] = {}


def _reg(key, coll, rel, fid, title, author, url=None):
    SOURCES[key] = (coll, rel, fid, title, author, url or _FS.format(author, fid))


# Freesound, downloaded for Hairpin Heat 2026-11-25 (hairpin-heat/audio/sources/freesound_manifest_1125.txt)
_reg("piano", "hairpin", "374311__sgossner__upright-piano-a4-player_dyn2_rr1_024.wav", "374311", "Upright Piano - A4 (Player_dyn2_rr1_024.wav)", "sgossner")
_reg("bass_e", "hairpin", "373055__sgossner__solo-contrabass-pizzicato-e2-bkctbss_pizz_e1_v3_rr2.wav", "373055", "Solo Contrabass - pizzicato - E2", "sgossner")
_reg("bass_a", "hairpin", "373052__sgossner__solo-contrabass-pizzicato-a1-bkctbss_pizz_a0_v3_rr2.wav", "373052", "Solo Contrabass - pizzicato - A#1", "sgossner")
_reg("tp_mute", "hairpin", "374056__sgossner__trumpet-harmon-mute-sustain-c4-sum_shtrumpet_harmonm-sus_c3_v3_rr1.wav", "374056", "Trumpet - harmon mute sustain - C4", "sgossner")
_reg("tp_stac", "hairpin", "374108__sgossner__trumpet-staccato-c4-sum_shtrumpet_stac_c3_v2_rr2.wav", "374108", "Trumpet - staccato - C4", "sgossner")
_reg("tbn", "hairpin", "374942__sgossner__oldtrombone-g2-trombone_short_g2_v3_2.wav", "374942", "OldTrombone - G2 (Trombone_Short_G2_v3_2.wav)", "sgossner")
_reg("glock", "hairpin", "373364__sgossner__glockenspiel-c5-glock_medium_c5.wav", "373364", "Glockenspiel - C5 (glock_medium_C5.wav)", "sgossner")
_reg("roll", "hairpin", "373487__sgossner__percussion-d2-snare2-rollsn_v5_rr1_sum.wav", "373487", "Percussion - D#2 (Snare2-rollSN_v5_rr1_Sum.wav)", "sgossner")
_reg("crash", "hairpin", "375494__sgossner__cymbals-crash_hit_ff_tight.wav", "375494", "Cymbals (crash_hit_ff_tight.wav)", "sgossner")
_reg("bassdrum", "hairpin", "375262__sgossner__bass-drum-bdrum_mp_1.wav", "375262", "Bass drum (bdrum_mp_1.wav)", "sgossner")
_reg("timp_f2", "hairpin", "373909__sgossner__timpani-f2-timpani1_hit_v1_rr1_sum.wav", "373909", "Timpani - F2 (Timpani1_Hit_v1_rr1_Sum.wav)", "sgossner")
_reg("brush_sn", "hairpin", "614387__jannevse__snare_brushes1.wav", "614387", "SNARE_brushes1.wav", "jannevse")
_reg("brush_hat", "hairpin", "44859__stomachache__hihatbrushtight2.wav", "44859", "hihatbrushtight2.wav", "stomachache")
_reg("kick", "hairpin", "77303__bigjoedrummer__tamburo-xd-18-kick-low-jazz.wav", "77303", "Tamburo XD 18 kick - low jazz.wav", "bigjoedrummer")
_reg("ride", "hairpin", "93905__pjcohen__kzildjianistanbul20ride2220gramsskibamodifiedbow.wav", "93905", "KZildjianIstanbul20Ride2220GramsSkibaModifiedBow", "pjcohen")
_reg("handbell", "hairpin", "200318__webbfilmsuk__hand-bell.wav", "200318", "Hand Bell.wav", "WebbFilmsUK")
_reg("spoon", "hairpin", "628848__greatsoundstube__tapping-spoon-on-metal-cup.wav", "628848", "Tapping spoon on metal cup.wav", "greatsoundstube")
_reg("sign", "hairpin", "581596__samsterbirdies__metal-drop-streetsign-1.flac", "581596", "Metal drop Streetsign 1", "SamsterBirdies")
_reg("canvas", "hairpin", "428337__zembacraftworks__canvas-dropcloth-snap-1.wav", "428337", "Canvas Dropcloth Snap 1", "zembacraftworks")
_reg("cheer", "hairpin", "397434__foolboymedia__crowd-cheer.wav", "397434", "Crowd Cheer", "FoolBoyMedia")
_reg("cheering", "hairpin", "365132__soundsexciting__crowd-cheering.wav", "365132", "Crowd Cheering", "soundsexciting")
_reg("applause", "hairpin", "500977__nervousneal__applause-small-audience.wav", "500977", "Applause, small audience", "nervousneal")
_reg("pocketwatch", "hairpin", "706551__nistuggner__pocket-watch.wav", "706551", "Pocket Watch", "nistuggner")
_reg("toggle", "hairpin", "795663__thetechtinkerer__toggle-switch-1.wav", "795663", "Toggle Switch 1", "thetechtinkerer")
_reg("flag", "hairpin", "386796__richiemcmullen__flag_flap_3.wav", "386796", "Flag_Flap_3.wav", "richiemcmullen")
# Freesound, downloaded for Obsidian Sun (now Delft Tulips) 2026-11-20 / 11-22 (freesound_manifest_1120.txt / _1122.txt)
_reg("fire", "delft_fs", "422742__kierankeegan__fire_crackle_1.wav", "422742", "Fire_Crackle_1.wav", "KieranKeegan")
_reg("fire_near", "delft_fs", "657358__antonxy__fire_near.wav", "657358", "fire_near.wav", "antonXY")
_reg("rainstick", "delft_fs", "204657__juancamiloorjuela__rainstick-fast.aiff", "204657", "Rainstick Fast", "juancamiloorjuela")
_reg("rainstick_slow", "delft_fs", "204661__juancamiloorjuela__rainstick-slow.aiff", "204661", "Rainstick Slow", "juancamiloorjuela")
_reg("shakers", "delft_fs", "434881__ta-at__small-gourd-shakers.wav", "434881", "small gourd shakers", "ta-at")
_reg("chajchas", "delft_fs", "89606__marleneayni__chajchas.wav", "89606", "chajchas.wav", "marleneayni")
_reg("stonedoor", "delft_fs", "578490__postproddog__heavy-stone-door-opens.mp3", "578490", "Heavy stone door opens", "PostProdDog")
_reg("scrape", "delft_fs", "669449__ericssoundschmiede__sfx_stone_scrap_massive_01.wav", "669449", "SFX_stone_scrap_massive_01.wav", "EricsSoundschmiede")
_reg("rockslide", "delft_fs", "799521__throndronis__rock-sliding.wav", "799521", "Rock sliding", "Throndronis")
_reg("wind", "delft_fs", "725630__nicotep__larrun_mountains_medwind.aiff", "725630", "Larrun_Mountains_MedWind", "nicotep")
_reg("chimes_a", "delft_fs", "874685__loganzsound__36-bar-chimes-sweep-ascend-01.wav", "874685", "36 Bar Chimes Sweep Ascend 01", "loganzsound")
_reg("chimes_b", "delft_fs", "874686__loganzsound__36-bar-chimes-sweep-ascend-02.wav", "874686", "36 Bar Chimes Sweep Ascend 02", "loganzsound")
_reg("log_lo", "delft_fs", "375659__sgossner__log-drum-slitdrum0_mp_1.wav", "375659", "Log Drum (slitdrum0_mp_1.wav)", "sgossner")
_reg("log_hi", "delft_fs", "375682__sgossner__log-drum-slitdrum2_mp_1.wav", "375682", "Log Drum (slitdrum2_mp_1.wav)", "sgossner")
# Delft Tulips 2026-11-26 downloads (delft-1126/sources/freesound_manifest_1126.txt; VSCO 2 CE also vsco_manifest_1126.txt)
_reg("coins", "delft_1126", "freesound/770103__vrymaa__gold-coins-pirate-salary-wooden-table.wav", "770103", "Gold coins - Pirate salary, wooden table", "Vrymaa")
_reg("teacup", "delft_1126", "freesound/391497__megashroom__teacup-on-saucer-170504_1507.wav", "391497", "Teacup on Saucer 170504_1507.wav", "megashroom")
_reg("spoon_bowl", "delft_1126", "freesound/506270__f-r-a-g-i-l-e__spoon-on-a-bowl.mp3", "506270", "Spoon on a Bowl", "f-r-a-g-i-l-e")
_reg("ship_bell", "delft_1126", "freesound/353233__sojan__ship-bell-single-ring.wav", "353233", "Ship Bell Single Ring", "Sojan")
_reg("church_clock", "delft_1126", "freesound/219044__jarredgibb__church-clock-strikes-12.wav", "219044", "Church Clock Strikes 12.wav", "JarredGibb")
_reg("lapping", "delft_1126", "freesound/843246__nicotep__venise_small_boat_lapping_water.aiff", "843246", "Venise_small_Boat_Lapping_water", "nicotep")
_reg("floor_creak", "delft_1126", "freesound/822745__nox_sound__foley_creak_wood_floor_sequence_stereo.wav", "822745", "Foley_Creak_Wood_Floor_Sequence_Stereo", "Nox_Sound")
_reg("clock", "delft_1126", "freesound/453159__canoecg__german-clock-tic-toc.wav", "453159", "German Clock Tic-Toc.wav", "canoeCG")
_reg("musicbox_comb", "delft_1126", "freesound/817354__sailor55__music-box-comb.wav", "817354", "Music Box Comb", "Sailor55")
_reg("windmill_in", "delft_1126", "freesound/345846__pcwvdmark__inside-a-traditional-dutch-windmill-2.wav", "345846", "Inside a traditional Dutch windmill, 2", "pcwvdmark")
for _n, _fid, _t in (("plate_stack_hit", "128286", "plate-stack-hit"), ("plate_on_plate", "128285", "plate-on-plate"),
                     ("plate_blip", "128284", "plate-blip"), ("dish_thump", "128261", "dish-thump"),
                     ("sharp_hit", "128270", "sharp-hit"), ("sharp_hit2", "128275", "sharp-hit_2"),
                     ("dish_resonance", "128271", "resonance"), ("dish_harmonics", "128280", "harmonics"),
                     ("drop_plate", "128266", "drop-plate"), ("dish_rustle", "128263", "dish-rustling_1"),
                     ("plate_rub_pulse", "128283", "plate-rubbing-pulse"), ("lite_tap", "128279", "lite-tap-loop")):
    _reg(_n, "delft_1126", f"freesound/8012__rebeat__breaking-dishes/{_fid}__rebeat__{_t}.aiff", _fid,
         f"{_t}.aiff (pack Breaking Dishes)", "rebeat")
VSCO_URL = "https://github.com/sgossner/VSCO-2-CE"
for _f in ("Timpani1_Hit_v3_rr2_Sum", "Snare2-HitSN_v3_rr1_Sum", "Snare2-HitSN_v5_rr1_Sum", "Snare2-HitSN_v7_rr1_Sum",
           "Snare2-HitSN_v9_rr1_Sum", "tenor_mf_1", "tenor_ff_1", "tenorH_ff_1",
           "NT5_Man3Quiet_146_rr1", "NT5_Man3Quiet_152_rr1", "NT5_Man3Quiet_158_rr1", "NT5_Man3Quiet_164_rr1",
           "NT5_Man3Quiet_170_rr1", "Rode_Man3Open_13", "Rode_Man3Open_19", "Rode_Man3Open_37", "Rode_Man3Open_49",
           "LDFlute_susNV_C3_v1_1", "LDFlute_susNV_E3_v1_1", "LDFlute_susNV_A3_v1_1", "LDFlute_susNV_C4_v1_1",
           "LDFlute_susNV_E4_v1_1", "LDFlute_susNV_A4_v1_1", "LDFlute_susNV_C5_v1_1",
           "glock_medium_G4", "glock_medium_C6", "glock_medium_G5", "glock_medium_G6", "glock_medium_C7",
           "TB_hit_G4_v4_rr1", "TB_hit_C5_v4_rr1", "TB_hit_F5_v3_rr1", "TB_hit_C4_v4_rr1"):
    _reg("v:" + _f, "delft_1126", f"vsco/{_f}.wav", "VSCO 2 CE", f"{_f}.wav", "Versilian Studios / sgossner", VSCO_URL)

FOLDERS = {"hairpin": HAIRPIN_FS / "freesound/files", "delft_fs": DELFT_FS / "freesound/files",
           "delft_1126": DELFT_1126 / "downloads"}
KENNEY_PACKS = {  # the pack zips' SHA-256 as recorded when they were downloaded (Tunnel Teller 授權.md, Obsidian 11-19/20)
    "casino-audio": ("kenney_casino-audio.zip", "f36250766ac5bc378c13708ddf12a23a8e54a3251f8d482c7536e51b5dbafa18",
                     "Casino Audio 1.1", "https://kenney.nl/assets/casino-audio", "2026-11-19"),
    "impact-sounds": ("kenney_impact-sounds.zip", "029d734af1582474edf3a694d1b0cebc97c1c152f2f39fa34d4c2bafc5de77f8",
                      "Impact Sounds 1.0", "https://kenney.nl/assets/impact-sounds", "2026-11-20"),
    "rpg-audio": ("kenney_rpg-audio.zip", "6dbeaf8544da958d8f2adcb4a4a4b76c1ade34a05f8ab9edccd327da7375f38b",
                  "RPG Audio", "https://kenney.nl/assets/rpg-audio", "2026-11-20"),
}  # interface-sounds is deliberately absent: its spectra look like electronic beeps (Obsidian 盤點 11-20)
COLLECTION_NOTE = {
    "hairpin": "Freesound，Hairpin Heat 2026-11-25 下載；SHA-256 對 `new-games/hairpin-heat/audio/sources/freesound_manifest_1125.txt`；授權逐頁確認 CC0（`hairpin-heat/audio/授權.md`）",
    "delft_fs": "Freesound，Obsidian Sun（現 Delft Tulips）2026-11-20／11-22 下載；SHA-256 對 `new-games/delft-tulips/audio/sources/freesound_manifest_1120.txt`／`_1122.txt`；授權逐頁確認 CC0（`delft-tulips/audio/授權.md`）",
    "delft_1126": "Delft Tulips 2026-11-26 下載（Freesound＋VSCO 2 CE）；SHA-256 對 `new-games/delft-tulips/audio/delft-1126/sources/freesound_manifest_1126.txt`；授權 CC0（`delft-1126/來源與授權.md`：Freesound 頁面確認 CC0；VSCO 2 CE repo LICENSE 為 CC0 1.0）。這個資料夾不在 `delft-tulips/audio/sources/` 底下，但有自己的 SHA-256 清單與授權文件，Tunnel Teller 已用過",
}


def _manifest_hashes() -> dict[str, str]:
    """absolute path -> SHA-256 the download manifest recorded. The manifests differ in format."""
    out: dict[str, str] = {}
    for line in (HAIRPIN_FS / "freesound_manifest_1125.txt").read_text().splitlines():  # id file bytes sha
        if line.startswith("#") or not line.strip():
            continue
        _fid, name, _size, digest = line.split("\t")
        out[str(FOLDERS["hairpin"] / name)] = digest
    for m in ("freesound_manifest_1120.txt", "freesound_manifest_1122.txt"):  # sha bytes ... | file
        for line in (DELFT_FS / m).read_text().splitlines():
            if "|" not in line:
                continue
            left, name = line.rsplit("|", 1)
            out[str(FOLDERS["delft_fs"] / name.strip())] = left.split()[0]
    for line in (DELFT_1126 / "freesound_manifest_1126.txt").read_text().splitlines():  # rel bytes sha desc
        parts = line.split("\t")
        if len(parts) >= 3:
            out[str(FOLDERS["delft_1126"] / parts[0])] = parts[2]
    return out


_MANIFEST: dict[str, str] = {}
_VERIFIED: dict[str, str] = {}


def verify(path: Path) -> str:
    """SHA-256 of a recording, recomputed now and asserted equal to its download manifest (Freesound / VSCO)
    or, for Kenney, to its member of the pack zip (whose own SHA-256 is asserted against the recorded one)."""
    key = str(path)
    if key in _VERIFIED:
        return _VERIFIED[key]
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if str(path).startswith(str(KENNEY)):
        pack = path.relative_to(KENNEY).parts[0]
        zname, zsha, *_ = KENNEY_PACKS[pack]
        zpath = KENNEY / "zips" / zname
        assert hashlib.sha256(zpath.read_bytes()).hexdigest() == zsha, f"{zname}: pack SHA-256 differs"
        member = "/".join(path.relative_to(KENNEY / pack).parts)
        with zipfile.ZipFile(zpath) as zf:
            assert zf.read(member) == data, f"{path.name}: differs from its member in {zname}"
    else:
        if not _MANIFEST:
            _MANIFEST.update(_manifest_hashes())
        assert _MANIFEST.get(key) == digest, f"{path.name}: SHA-256 {digest} differs from its manifest ({_MANIFEST.get(key)})"
    _VERIFIED[key] = digest
    return digest


def src_path(key: str) -> Path:
    if key.startswith("k:"):
        rel = key[2:]
        hits = sorted(p for p in KENNEY.glob(f"*/Audio/{rel}") if p.parts[-3] in KENNEY_PACKS)
        assert len(hits) == 1, (rel, hits)
        return hits[0]
    coll, rel, *_ = SOURCES[key]
    return FOLDERS[coll] / rel


def src_label(key: str) -> str:
    p = src_path(key)
    if key.startswith("k:"):
        return "kenney/" + str(p.relative_to(KENNEY))
    coll, rel, *_ = SOURCES[key]
    return f"{coll}/{rel}"


# ── bookkeeping: which recordings each output uses ──────────────────────────
USED: dict[str, list[dict]] = OrderedDict()
SELECT_LOG: dict[str, list[str]] = OrderedDict()
CUR = ["-"]


def note_use(key: str, lo: float | None, hi: float | None, role: str) -> None:
    rows = USED.setdefault(CUR[0], [])
    row = {"source": src_label(key), "from_s": None if lo is None else round(lo, 3),
           "to_s": None if hi is None else round(hi, 3), "role": role}
    if row not in rows:
        rows.append(row)


def log_pick(text: str) -> None:
    SELECT_LOG.setdefault(CUR[0], []).append(text)


# ── decoding ─────────────────────────────────────────────────────────────────
_CACHE: OrderedDict[tuple, np.ndarray] = OrderedDict()
_CACHE_BYTES = 60e6


def _decode(path: Path, lo: float | None, hi: float | None) -> np.ndarray:
    """(n, 2) float64 at 44.1 kHz; mono recordings come out on both channels."""
    cmd = [FF, "-v", "error"]
    if lo:
        cmd += ["-ss", f"{lo:.6f}"]
    if hi is not None:
        cmd += ["-t", f"{hi - (lo or 0.0):.6f}"]
    cmd += ["-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    out = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def raw(key: str, lo: float | None = None, hi: float | None = None) -> np.ndarray:
    path = src_path(key)
    verify(path)
    ck = (key, lo, hi)
    if ck in _CACHE:
        _CACHE.move_to_end(ck)
        return _CACHE[ck]
    x = _decode(path, lo, hi)
    _CACHE[ck] = x
    while sum(v.nbytes for v in _CACHE.values()) > _CACHE_BYTES and len(_CACHE) > 1:
        _CACHE.popitem(last=False)
    return x


REF_DB = -18.0


def lvl(x: np.ndarray, db: float = REF_DB) -> np.ndarray:
    """Every recorded layer enters a cue at the same RMS, so a cue's mix gains are relative levels."""
    r = np.sqrt(np.mean(x ** 2)) + 1e-12
    return x * (gdb(db) / r)


def rec(key: str, lo: float | None = None, hi: float | None = None, role: str = "", ch: str = "st",
        track: bool = True, level: bool = True) -> np.ndarray:
    """A stretch of a recording (seconds). ch 'st' stereo (n, 2), 'L' left channel (n,), 'M' mid (n,).
    track=False: an analysis read, not a use."""
    x = raw(key, lo, hi).copy()
    if track:
        note_use(key, lo, hi, role)
    if ch == "L":
        x = x[:, 0].copy()
    elif ch == "M":
        x = 0.5 * (x[:, 0] + x[:, 1])
    return lvl(x) if (track and level) else x


def kn(rel: str, role: str = "", ch: str = "L", lo=None, hi=None) -> np.ndarray:
    """A Kenney file (rel = its name inside Audio/)."""
    return rec("k:" + rel, lo, hi, role, ch)


# ── DSP ──────────────────────────────────────────────────────────────────────
def _sos(kind: str, lo: float, hi: float = 0.0, order: int = 2):
    if kind == "band":
        return butter(order, [lo, hi], btype="bandpass", fs=SR, output="sos")
    return butter(order, lo, btype=kind, fs=SR, output="sos")


def lp(x, f, order=2):
    return sosfilt(_sos("lowpass", min(f, SR * 0.45), order=order), x, axis=0)


def hp(x, f, order=2):
    return sosfilt(_sos("highpass", f, order=order), x, axis=0)


def bp(x, lo, hi, order=2):
    return sosfilt(_sos("band", lo, min(hi, SR * 0.45), order), x, axis=0)


def shelf_hi(x, f, gain_db):
    return x + (gdb(gain_db) - 1.0) * hp(x, f, 1)


def presence(x, db: float = 6.0, lo: float = 450.0, hi: float = 3000.0):
    """Parallel band boost, so a low cue still reads through a phone speaker."""
    return x + (gdb(db) - 1.0) * bp(x, lo, hi, 2)


def notch_dip(x, f: float, db: float, q_oct: float = 1.0):
    """A broad parallel dip (db < 0) around f, one octave wide: a band-pass subtracted."""
    lo, hi = f / 2 ** (q_oct / 2), f * 2 ** (q_oct / 2)
    return x + (gdb(db) - 1.0) * bp(x, lo, hi, 1)


def circ(fn, x, warm: float = 1.5):
    """Run a causal filter over a loop so its seam is continuous: warmed on the loop's own tail."""
    k = min(len(x), N(warm))
    y = fn(np.concatenate([x[-k:], x], axis=0))
    return y[k:]


def mono(x: np.ndarray) -> np.ndarray:
    return x if x.ndim == 1 else x[:, 0].copy()


def st(x: np.ndarray) -> np.ndarray:
    return x if x.ndim == 2 else np.stack([x, x], axis=1)


def pan(x: np.ndarray, p: float) -> np.ndarray:
    """Constant-power pan of a mono signal, p in -1..1 (centre = each side at 1/sqrt2 * sqrt2 * 0.7071).
    A stereo signal is balanced instead."""
    a = (p + 1) * np.pi / 4
    if x.ndim == 2:
        return x * np.array([np.cos(a), np.sin(a)]) * np.sqrt(2)
    return np.stack([x * np.cos(a), x * np.sin(a)], axis=1) * np.sqrt(2) * 0.7071


def pan_moving(x: np.ndarray, p0: float, p1: float) -> np.ndarray:
    x = mono(x)
    a = (np.linspace(p0, p1, len(x)) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], axis=1)


def narrow(x: np.ndarray, side: float) -> np.ndarray:
    m = 0.5 * (x[:, 0] + x[:, 1])
    s = 0.5 * (x[:, 0] - x[:, 1]) * side
    return np.stack([m + s, m - s], axis=1)


def haas(x: np.ndarray, ms: float = 9.0, lead: float = -1.0, side_db: float = -2.5) -> np.ndarray:
    x = mono(x)
    d = N(ms / 1000)
    late = np.concatenate([np.zeros(d), x[:-d]]) * gdb(side_db) if d else x
    return np.stack([x, late], axis=1) if lead < 0 else np.stack([late, x], axis=1)


def fade_in(n: int, s: float) -> np.ndarray:
    k = min(n, max(1, N(s)))
    e = np.ones(n)
    e[:k] = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, k))
    return e


def fade_out(n: int, s: float) -> np.ndarray:
    k = min(n, max(1, N(s)))
    e = np.ones(n)
    e[n - k:] = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, k))
    return e


def env_apply(x: np.ndarray, e: np.ndarray) -> np.ndarray:
    return x * (e[:, None] if x.ndim == 2 else e)


def shape(x: np.ndarray, fi: float = 0.002, fo: float = 0.03, n: int | None = None) -> np.ndarray:
    """Cut/pad to n, fade in and out."""
    if n is not None:
        if len(x) >= n:
            x = x[:n]
        else:
            x = np.concatenate([x, np.zeros((n - len(x),) + x.shape[1:])], axis=0)
    return env_apply(x, fade_in(len(x), fi) * fade_out(len(x), fo))


def decay(x: np.ndarray, tau: float, hold: float = 0.0) -> np.ndarray:
    t = T(len(x))
    return env_apply(x, np.where(t < hold, 1.0, np.exp(-np.maximum(t - hold, 0) / tau)))


def swell(x: np.ndarray, g0: float, g1: float, power: float = 1.5) -> np.ndarray:
    u = np.linspace(0, 1, len(x))
    return env_apply(x, g0 + (g1 - g0) * u ** power)


def repitch(x: np.ndarray, ratio: float) -> np.ndarray:
    """Resample so the sound plays `ratio` times higher (and 1/ratio as long)."""
    if abs(ratio - 1) < 1e-4:
        return x.copy()
    fr = Fraction(1 / ratio).limit_denominator(240)
    return resample_poly(x, fr.numerator, fr.denominator, axis=0)


def glide(x: np.ndarray, r0: float, r1: float, n_out: int, curve: float = 1.0) -> np.ndarray:
    """Variable-rate playback from rate r0 to r1 over n_out output samples (a slide / portamento)."""
    up = resample_poly(x, 2, 1, axis=0)
    u = np.linspace(0, 1, n_out) ** curve
    rate = (r0 * (r1 / r0) ** u) * 2
    pos = np.concatenate([[0.0], np.cumsum(rate[:-1])])
    pos = np.minimum(pos, len(up) - 2)
    i = pos.astype(int)
    f = pos - i
    if up.ndim == 2:
        f = f[:, None]
    return up[i] * (1 - f) + up[i + 1] * f


def mix(buf: np.ndarray, sig: np.ndarray, at: float, g: float = 1.0, p: float | None = None) -> None:
    """Add sig into the stereo buffer at `at` seconds (mono is panned to p, centre by default)."""
    if sig.ndim == 1:
        sig = pan(sig, p or 0.0)
    elif p is not None:
        sig = pan(sig, p)
    a = N(at)
    if a < 0:
        sig = sig[-a:]
        a = 0
    b = min(len(buf), a + len(sig))
    if b > a:
        buf[a:b] += g * sig[: b - a]


def onset_trim(x: np.ndarray, thr_db: float = -40.0, pre: float = 0.0008) -> np.ndarray:
    m = np.abs(st(x)).max(axis=1)
    pk = m.max() + 1e-12
    on = np.nonzero(m > pk * gdb(thr_db))[0]
    a = max(0, on[0] - N(pre)) if len(on) else 0
    return x[a:]


def unit(x: np.ndarray) -> np.ndarray:
    return x / (np.abs(x).max() + 1e-12)


def limit(x: np.ndarray, ceiling_db: float, window: float = 0.01) -> np.ndarray:
    """Peak limiter: the gain is the moving minimum of the needed reduction, smoothed over the window."""
    x = st(x)
    ceil = gdb(ceiling_db)
    need = np.minimum(1.0, ceil / np.maximum(np.abs(x).max(axis=1), 1e-12))
    w = N(window) | 1
    g = uniform_filter1d(minimum_filter1d(need, w), w)
    return x * g[:, None]


def limit_loop(y: np.ndarray, ceiling_db: float) -> np.ndarray:
    k = N(0.1)
    z = limit(np.concatenate([y[-k:], y, y[:k]], axis=0), ceiling_db)
    return z[k: k + len(y)].copy()


def tame(x: np.ndarray, crest_db: float) -> np.ndarray:
    """Hold a clicky layer's peaks to `crest_db` over its RMS (a 2 ms limiter)."""
    r = np.sqrt(np.mean(st(x) ** 2)) + 1e-12
    y = limit(st(x) / (r * gdb(crest_db)), 0.0, 0.002) * (r * gdb(crest_db))
    return y if x.ndim == 2 else y[:, 0]


# ── room reverb (processing: a generated exponentially decaying noise IR, never a layer) ──────────────
_IR: dict = {}


def room_ir(rt: float, seed: int = 11) -> np.ndarray:
    key = (round(rt, 3), seed)
    if key not in _IR:
        r = np.random.default_rng([SEED, seed, int(rt * 1000)])
        n = N(rt * 1.1)
        t = T(n)
        ir = np.zeros((n, 2))
        for c in range(2):
            w = r.standard_normal(n)
            ir[:, c] = lp(w, 1800, 2) * np.exp(-6.9 * t / rt) + 0.6 * hp(w, 1800, 2) * np.exp(-6.9 * t / (rt * 0.45))
        ir[: N(0.008)] *= np.linspace(0, 1, N(0.008))[:, None]
        ir /= np.sqrt((ir ** 2).sum(axis=0, keepdims=True))
        _IR[key] = ir
    return _IR[key]


def reverb(x: np.ndarray, rt: float = 0.9, wet: float = 0.15, tail: float | None = None) -> np.ndarray:
    x = st(x)
    ir = room_ir(rt)
    n = len(x) + (N(tail) if tail else 0)
    m = 1 << int(np.ceil(np.log2(len(x) + len(ir))))
    out = np.zeros((n, 2))
    for c in range(2):
        w = np.fft.irfft(np.fft.rfft(x[:, c], m) * np.fft.rfft(ir[:, c], m), m)[:n]
        dry = np.zeros(n)
        dry[: len(x)] = x[:, c]
        out[:, c] = dry + wet * w
    return out


def reverb_loop(x: np.ndarray, rt: float, wet: float) -> np.ndarray:
    """Circular convolution: the room's tail wraps onto the loop's start."""
    n = len(x)
    ir = room_ir(rt)
    for c in range(2):
        w = oaconvolve(x[:, c], ir[:, c])
        x[:, c] += wet * w[:n]
        tail = w[n:]
        while len(tail):
            k = min(n, len(tail))
            x[:k, c] += wet * tail[:k]
            tail = tail[k:]
        del w
    return x


# ── loudness / level ────────────────────────────────────────────────────────
def _k_weighting():
    a_ = 10 ** (4.0 / 40)
    w0 = 2 * np.pi * 1500 / SR
    q = 1 / np.sqrt(2)
    al, c = np.sin(w0) / (2 * q), np.cos(w0)
    b1 = [a_ * ((a_ + 1) + (a_ - 1) * c + 2 * np.sqrt(a_) * al), -2 * a_ * ((a_ - 1) + (a_ + 1) * c),
          a_ * ((a_ + 1) + (a_ - 1) * c - 2 * np.sqrt(a_) * al)]
    a1 = [(a_ + 1) - (a_ - 1) * c + 2 * np.sqrt(a_) * al, 2 * ((a_ - 1) - (a_ + 1) * c),
          (a_ + 1) - (a_ - 1) * c - 2 * np.sqrt(a_) * al]
    w0 = 2 * np.pi * 38 / SR
    al, c = np.sin(w0) / (2 * 0.5), np.cos(w0)
    b2, a2 = [(1 + c) / 2, -(1 + c), (1 + c) / 2], [1 + al, -2 * c, 1 - al]
    return (np.array(b1) / a1[0], np.array(a1) / a1[0]), (np.array(b2) / a2[0], np.array(a2) / a2[0])


_KW = _k_weighting()
_PHONE = butter(4, 350, btype="highpass", fs=SR, output="sos")


def loudness(x: np.ndarray, phone: bool = False) -> tuple[float, float]:
    """(integrated, momentary max) LUFS, BS.1770-4 (channel powers summed, so Haas width is harmless).
    A clip shorter than one 400 ms block is zero-padded to 400 ms."""
    x = st(x)
    if phone:
        x = sosfilt(_PHONE, x, axis=0)
    y = lfilter(*_KW[1], lfilter(*_KW[0], x, axis=0), axis=0)
    blk, hop = N(0.4), N(0.1)
    if len(y) < blk:
        y = np.concatenate([y, np.zeros((blk - len(y), 2))], axis=0)
    c = np.concatenate([np.zeros((1, 2)), np.cumsum(y ** 2, axis=0)], axis=0)
    starts = np.arange(0, len(y) - blk + 1, hop)
    z = ((c[starts + blk] - c[starts]) / blk).sum(axis=1)
    lj = -0.691 + 10 * np.log10(np.maximum(z, 1e-20))
    gate = z[lj > -70]
    if not len(gate):
        return -70.0, float(lj.max())
    rel = -0.691 + 10 * np.log10(gate.mean()) - 10
    sel = z[(lj > -70) & (lj > rel)]
    return float(-0.691 + 10 * np.log10(sel.mean())), float(lj.max())


def true_peak(x: np.ndarray) -> float:
    """dBTP: the largest sample after 4x oversampling (BS.1770-4 Annex 2 style), each channel on its own."""
    x = st(x)
    best = 0.0
    step = N(5.0)
    for c in range(2):
        for a in range(0, len(x), step):
            seg = x[max(0, a - 64): a + step + 64, c]
            best = max(best, float(np.abs(resample_poly(seg, 4, 1)).max()))
    return float(20 * np.log10(best + 1e-12))


def rms_l_db(x: np.ndarray) -> float:
    return float(20 * np.log10(np.sqrt(np.mean(st(x)[:, 0] ** 2)) + 1e-12))


def centroid_l(x: np.ndarray) -> float:
    """Spectral centroid of the LEFT channel (Hz), magnitude-weighted over the whole file."""
    y = st(x)[:, 0]
    n = 1 << int(np.ceil(np.log2(max(len(y), 1024))))
    sp = np.abs(np.fft.rfft(y * np.hanning(len(y)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    return float((sp * f).sum() / (sp.sum() + 1e-20))


def to_mom(x: np.ndarray, target: float, ceiling_db: float = -3.0) -> np.ndarray:
    """Momentary-max loudness to `target` LUFS, peaks limited under the ceiling (three passes)."""
    x = st(x)
    for _ in range(3):
        x = limit(x * gdb(target - loudness(x)[1]), ceiling_db, 0.006)
    return x


def to_mom_loop(x: np.ndarray, target: float, ceiling_db: float = -3.0) -> np.ndarray:
    x = st(x)
    for _ in range(3):
        x = limit_loop(x * gdb(target - loudness(np.concatenate([x, x[: N(0.5)]]))[1]), ceiling_db)
    return x


def finish(x: np.ndarray, rt: float = 0.6, wet: float = 0.10, top: float = 9500.0, tail: float | None = None) -> np.ndarray:
    """One-shot finishing: room, rumble cut, gentle top roll-off."""
    y = reverb(st(x), rt, wet, tail) if wet > 0 else st(x)
    y = hp(y, 28, 2)
    return lp(y, top, 2)


def end_clean(x: np.ndarray, fo: float = 0.03, fi: float = 0.0015) -> np.ndarray:
    y = shape(st(x), fi, fo)
    y[0] = 0.0
    y[-1] = 0.0
    return y


def trim_tail(x: np.ndarray, floor_db: float = -60.0, keep: float = 0.03, min_len: float = 0.0) -> np.ndarray:
    m = np.abs(x).max(axis=1)
    loud = np.nonzero(m > gdb(floor_db))[0]
    end = max(N(min_len), min(len(x), (loud[-1] if len(loud) else 0) + N(keep)))
    y = x[:end].copy()
    y *= fade_out(len(y), keep)[:, None]
    y[-1] = 0
    return y


# ── analysis: choosing the usable stretch of a long recording ──────────────
def env_db(x: np.ndarray, ms: float = 20.0) -> np.ndarray:
    x = mono(x)
    w = max(1, N(ms / 1000))
    return 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(w) / w, mode="same")) + 1e-9)


def onsets(x: np.ndarray, thr_db: float = -25.0, gap: float = 0.12, ms: float = 5.0) -> list[float]:
    e = env_db(x, ms)
    pk = e.max()
    out, above = [], False
    for i in range(0, len(e), 44):
        a = e[i] > pk + thr_db
        if a and not above and (not out or i - out[-1] > N(gap)):
            out.append(i)
        above = a
    return [o / SR for o in out]


def pick_window(x: np.ndarray, dur: float, lo: float, hi: float, score, step: float = 0.02) -> float:
    best, at = -1e18, lo
    t = lo
    while t + dur <= hi + 1e-9:
        s = score(x[N(t): N(t + dur)])
        if s > best:
            best, at = s, t
        t += step
    return at


def sc_loud(seg):
    return float(np.sqrt(np.mean(mono(seg) ** 2)))


def sc_steady(seg):
    lv = env_db(seg, 50)[N(0.05): -N(0.05)]
    return float(lv.mean() - 2.0 * lv.std())


def peak_hz(x: np.ndarray, lo: float, hi: float, win: float = 0.4) -> float:
    """The strongest spectral peak between lo and hi (Hz), first `win` s after the onset."""
    y = mono(onset_trim(x, -30))[: N(win)]
    n = 1 << 16
    sp = np.abs(np.fft.rfft(y * np.hanning(len(y)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    m = (f >= lo) & (f <= hi)
    return float(f[m][np.argmax(sp[m])])


def midi_of(f: float) -> float:
    return 69 + 12 * np.log2(f / 440.0)


def tune_to(x: np.ndarray, target_midi: float, lo: float, hi: float, tag: str, win: float = 0.4) -> np.ndarray:
    """Re-pitch a struck object so its strongest partial in [lo, hi] lands on target_midi."""
    f = peak_hz(x, lo, hi, win)
    ratio = 2 ** ((target_midi - midi_of(f)) / 12)
    log_pick(f"{tag}: strongest partial {f:.1f} Hz -> midi {target_midi} (x{ratio:.3f})")
    return repitch(x, ratio)


def f0_of(x: np.ndarray, expect_midi: float, skip: float = 0.12, win: float = 0.3) -> float:
    """The fundamental (midi, fractional) of a sustained or decaying recorded note: autocorrelation of a
    window `skip` s after the onset, the lag searched within +-7 semitones of `expect_midi` (so an octave
    error cannot be picked), refined by parabolic interpolation."""
    y = mono(onset_trim(x, -30))
    y = y[N(skip): N(skip + win)]
    y = y - y.mean()
    n = 1 << int(np.ceil(np.log2(2 * len(y))))
    sp = np.fft.rfft(y * np.hanning(len(y)), n)
    ac = np.fft.irfft(np.abs(sp) ** 2, n)[: len(y)]
    f_hi, f_lo = 440 * 2 ** ((expect_midi + 7 - 69) / 12), 440 * 2 ** ((expect_midi - 7 - 69) / 12)
    a, b = int(SR / f_hi), int(SR / f_lo) + 1
    k = a + int(np.argmax(ac[a:b]))
    if 1 <= k < len(ac) - 1:
        y0, y1, y2 = ac[k - 1], ac[k], ac[k + 1]
        den = y0 - 2 * y1 + y2
        k = k + (0.5 * (y0 - y2) / den if den else 0.0)
    return float(midi_of(SR / k))


def loop_of(x: np.ndarray, n: int, xf: int) -> np.ndarray:
    """n samples of a continuous recording made seamless: its next xf samples are crossfaded (equal power)
    onto its start, so sample n-1 runs straight into sample 0."""
    seg = st(x)[: n + xf]
    assert len(seg) == n + xf, (len(seg), n + xf)
    u = np.linspace(0, 1, xf)[:, None]
    y = seg[:n].copy()
    y[:xf] = y[:xf] * np.sqrt(u) + seg[n: n + xf] * np.sqrt(1 - u)
    return y


def fold(buf: np.ndarray, n: int) -> np.ndarray:
    """A loop rendered into a longer buffer: everything ringing past the loop point lands on its start."""
    y = buf[:n].copy()
    tail = buf[n:]
    while len(tail):
        k = min(n, len(tail))
        y[:k] += tail[:k]
        tail = tail[k:]
    return y


# ── instruments: recorded notes, each pitch played from the nearest measured root ─────────────────────
class Inst:
    """A sampled instrument. samples: [(source key, nominal midi)]; each root is MEASURED (f0_of) at load,
    the nominal only bounds the search. maxlen: seconds of each sample kept."""

    def __init__(self, name: str, samples: list[tuple[str, float]], role: str, maxlen: float = 2.0,
                 measure: bool = True, ch: str = "L", lo: float | None = None):
        self.name, self.role, self.maxlen = name, role, maxlen
        self.notes: list[tuple[float, str, np.ndarray]] = []
        for key, nominal in samples:
            x = unit(onset_trim(rec(key, lo, None, role=role, ch=ch, level=False), -40))
            x = x[: N(maxlen + 0.2)]
            root = f0_of(x, nominal) if measure else nominal
            log_pick(f"{name}: {src_label(key).split('/')[-1]} measured root {root:.2f} (nominal {nominal})")
            self.notes.append((root, key, x))
        self.cache: dict = {}

    def note(self, midi: float, dur: float, rel: float = 0.12, vel: float = 0.8, cents: float = 0.0,
             bright: bool = True) -> np.ndarray:
        root, key, x = min(self.notes, key=lambda r: abs(r[0] - midi))
        note_use(key, None, None, self.role)
        ck = (round(midi * 100 + cents), key)
        if ck not in self.cache:
            ratio = 2 ** ((midi - root) / 12 + cents / 1200)
            self.cache[ck] = repitch(x[: int((self.maxlen + 0.1) * SR * ratio) + 64], ratio)
        y = self.cache[ck]
        n = N(min(dur + rel, self.maxlen))
        y = np.pad(y[:n], (0, max(0, n - len(y))))
        t = T(n)
        y = y * np.where(t < dur, 1.0, np.exp(-(t - dur) / max(0.01, rel / 3))) * fade_out(n, 0.01)
        if bright:
            y = lp(y, 1200 + 15000 * vel ** 1.6, 1)  # softer is darker
        return y * (0.2 + 0.8 * vel) ** 1.5

    def slide(self, m0: float, m1: float, dur: float, rel: float = 0.15, vel: float = 0.8, curve: float = 2.0,
              hold: float = 0.0) -> np.ndarray:
        """One recorded note bent from m0 to m1 (a portamento: variable-rate playback of the sample), the
        bend after `hold` s."""
        root, key, x = min(self.notes, key=lambda r: abs(r[0] - (m0 + m1) / 2))
        note_use(key, None, None, self.role + " (bent)")
        n = N(dur + rel)
        r0, r1 = 2 ** ((m0 - root) / 12), 2 ** ((m1 - root) / 12)
        nh = N(hold)
        a = glide(x, r0, r0, nh) if nh else np.zeros(0)
        used = int(np.ceil(nh * r0))
        b = glide(x[used:], r0, r1, max(1, n - nh), curve)
        y = np.concatenate([a, b])[:n]
        t = T(len(y))
        y = y * np.where(t < dur, 1.0, np.exp(-(t - dur) / max(0.01, rel / 3))) * fade_out(len(y), 0.01)
        return lp(y, 1200 + 15000 * vel ** 1.6, 1) * (0.2 + 0.8 * vel) ** 1.5


class Hits:
    """Round-robin drum/percussion hits from recorded one-shots (each a key, or a key + onset time)."""

    def __init__(self, name: str, takes: list[np.ndarray], role: str, keys: list[str]):
        self.name, self.takes, self.role, self.keys = name, takes, role, keys

    def used(self):
        for k in self.keys:
            note_use(k, None, None, self.role)


def variants(x: np.ndarray, k: int = 4, spread: float = 0.015) -> list[np.ndarray]:
    out = []
    for i in range(k):
        y = x[N(0.0006 * i):]
        y = repitch(y, 1 + spread * (i - (k - 1) / 2) / max(1, (k - 1) / 2))
        if i % 2:
            y = lp(y, 9000, 1)
        out.append(unit(y))
    return out


def takes_of(key: str, role: str, thr: float = -20, gap: float = 0.12, length: float = 0.35, lo=None, hi=None,
             fo: float = 0.12, ch: str = "L") -> list[np.ndarray]:
    """Every separate hit in a recording of several hits, each cut from 2 ms before its onset."""
    full = rec(key, lo, hi, role=role, ch=ch, level=False)
    out = []
    for t in onsets(full, thr, gap):
        seg = full[N(max(0, t - 0.002)): N(t + length)]
        if len(seg) > N(0.05):
            out.append(shape(unit(seg), 0.0005, fo))
    return out


class Score:
    """A loop on a (lightly) swung grid, written into several stems that stay sample-locked. Every event gets
    a few ms of timing and its own velocity."""

    def __init__(self, name: str, bpm: float, bars: int, swing: float, sd_ms: float, stems: list[str],
                 beats_per_bar: int = 4):
        self.name, self.bpm, self.bars, self.swing, self.bpb = name, bpm, bars, swing, beats_per_bar
        self.r = rng_for(name)
        self.beat = 60.0 / bpm
        self.n = N(bars * beats_per_bar * self.beat)
        self.bufs = {s: np.zeros((self.n + N(3.0), 2), dtype=np.float32) for s in stems}
        self.sd = sd_ms / 1000
        self.rr: dict[str, int] = {}

    def t(self, bar: int, beat: float) -> float:
        whole = np.floor(beat + 1e-9)
        frac = beat - whole
        if abs(frac - 0.5) < 1e-6:
            frac = self.swing
        return (bar * self.bpb + whole + frac) * self.beat

    def jit(self) -> float:
        return float(np.clip(self.r.normal(0, self.sd), -2.5 * self.sd, 2.5 * self.sd))

    def vel(self, v: float, spread: float = 0.06) -> float:
        return float(np.clip(v + self.r.uniform(-spread, spread), 0.05, 1.0))

    def put(self, stem: str, sig, at: float, gain_db: float, p: float = 0.0, width_ms: float = 0.0):
        if width_ms and sig.ndim == 1:
            sig = haas(sig, width_ms, lead=-1 if p <= 0 else 1)
        mix(self.bufs[stem], sig, max(0.0, at), gdb(gain_db), p)

    def play(self, stem, inst: Inst, bar, beat, midi, beats, v, gain_db, p=0.0, rel=0.12, width_ms=0.0,
             legato=0.92, cents_spread=5.0):
        dur = max(0.04, beats * self.beat * legato)
        c = float(self.r.choice((-cents_spread, 0.0, cents_spread))) if cents_spread else 0.0
        y = inst.note(midi, dur, rel, self.vel(v), cents=c)
        self.put(stem, y, self.t(bar, beat) + self.jit(), gain_db, p, width_ms)

    def hit(self, stem, hits: Hits, bar, beat, v, gain_db, p=0.0, dur: float | None = None):
        pool = hits.takes
        hits.used()
        i = self.rr.get(hits.name, -1)
        nxt = int(self.r.integers(0, len(pool) - 1)) if len(pool) > 1 else 0
        if len(pool) > 1 and nxt >= i:
            nxt += 1
        nxt %= len(pool)
        self.rr[hits.name] = nxt
        vv = self.vel(v, 0.08)
        y = pool[nxt] * (0.15 + 0.85 * vv) ** 1.5
        if dur is not None:
            y = shape(y, 0.0005, min(0.05, dur * 0.4), N(dur))
        if y.ndim == 1:
            y = lp(y, 2500 + 15000 * vv ** 1.5, 1)
        self.put(stem, y, self.t(bar, beat) + self.jit(), gain_db, p)

    def render(self, rt: float, wet: float, top: float = 12500.0) -> dict[str, np.ndarray]:
        """Each stem folded onto the loop, the same room and the same filters (all linear, so the stems
        still sum to the full mix). No gain or limiting here: one shared gain is applied by the caller."""
        out = {}
        for s in list(self.bufs):
            y = fold(self.bufs.pop(s), self.n)
            y = reverb_loop(y, rt, wet)
            y = circ(lambda z: lp(hp(z, 32, 2), top, 2), y)
            out[s] = y.astype(np.float32)
        return out


# ── output ──────────────────────────────────────────────────────────────────
def to_int16(y: np.ndarray) -> np.ndarray:
    return np.int16(np.round(np.clip(st(y), -1, 1) * 32767))


def decode_file(path: Path) -> np.ndarray:
    out = subprocess.run([FF, "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def write_audio(dst: Path, y: np.ndarray, bitrate: str) -> np.ndarray:
    """WAV 16-bit, or AAC in .m4a (ffmpeg's native encoder, no metadata, bitexact: a rebuild is
    byte-identical). Returns the decoded file."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.suffix == ".wav":
        wavfile.write(dst, SR, to_int16(y))
        return decode_file(dst)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "in.wav"
        wavfile.write(wav, SR, to_int16(y))
        subprocess.run([FF, "-y", "-v", "error", "-i", str(wav), "-c:a", "aac", "-b:a", bitrate, "-map_metadata", "-1",
                        "-fflags", "+bitexact", "-flags:a", "+bitexact", "-movflags", "+faststart", str(dst)], check=True)
    return decode_file(dst)


def measure(dec: np.ndarray) -> dict:
    i_, m_ = loudness(dec)
    _, pm = loudness(dec, phone=True)
    return {"seconds": round(len(dec) / SR, 3), "peak_dbfs": round(float(20 * np.log10(np.abs(dec).max() + 1e-12)), 2),
            "true_peak_dbtp": round(true_peak(dec), 2),
            "lufs_i": round(i_, 2), "lufs_m_max": round(m_, 2), "lufs_m_max_phone": round(pm, 2),
            "rms_left_db": round(rms_l_db(dec), 2), "centroid_left_hz": round(centroid_l(dec))}


def seam_ratio(x: np.ndarray) -> float:
    """Step across a loop's seam (last sample -> first) relative to the 99.9th percentile step inside it,
    per channel, worst channel (<= 1: no bigger than the loop's own ordinary sample steps)."""
    x = st(x)
    worst = 0.0
    for c in range(2):
        step = np.abs(np.diff(x[:, c]))
        typical = float(np.percentile(step, 99.9)) or 1e-9
        worst = max(worst, float(abs(x[0, c] - x[-1, c]) / typical))
    return worst


def seam_level_jump(x: np.ndarray, ms: float = 20.0) -> float:
    """dB difference between the RMS of the last and the first `ms` of a loop, left channel (a level step
    at the wrap)."""
    k = N(ms / 1000)
    a = np.sqrt(np.mean(st(x)[-k:, 0] ** 2)) + 1e-9
    b = np.sqrt(np.mean(st(x)[:k, 0] ** 2)) + 1e-9
    return float(abs(20 * np.log10(b / a)))


# ── originality sweep (SHA-256 against every game's shipped audio on this Mac) ────────────────────────
AUDIO_EXT = {".wav", ".m4a", ".mp3", ".ogg", ".webm", ".aac", ".flac", ".aif", ".aiff", ".opus"}


def sha_of(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sibling_audio() -> list[Path]:
    """Every audio file under upload/*, wp*/apps/*/static and wp*/apps/*/build (no node_modules)."""
    roots = sorted(WORKSPACE.glob("upload/*")) + sorted(WORKSPACE.glob("wp*/apps/*/static")) + \
        sorted(WORKSPACE.glob("wp*/apps/*/build"))
    files = []
    for r in roots:
        for dirpath, dirnames, filenames in os.walk(r):
            dirnames[:] = [d for d in dirnames if d != "node_modules"]
            for fn in filenames:
                if Path(fn).suffix.lower() in AUDIO_EXT:
                    files.append(Path(dirpath) / fn)
    return files


def licence_tables(by_src: dict[str, list[str]]) -> list[str]:
    """The Freesound / VSCO table and the Kenney table for 授權.md, from {source label: [outputs]}."""
    lines = ["## Freesound／VSCO 2 CE（全部 CC0 1.0）", "",
             "| 鍵 | id | 標題 | 作者 | 網址 | SHA-256（建置時重算，與下載清單相同） | 來源 | 用在 |",
             "|---|---|---|---|---|---|---|---|"]
    used_colls = set()
    for key, (coll, rel, fid, title, author, url) in SOURCES.items():
        label = f"{coll}/{rel}"
        outs = by_src.get(label, [])
        if not outs:
            continue
        used_colls.add(coll)
        digest = verify(FOLDERS[coll] / rel)
        lines.append(f"| {key} | {fid} | {title} | {author} | {url} | `{digest}` | {coll} | {', '.join(outs)} |")
    lines += ["", "來源說明："]
    for coll, note in COLLECTION_NOTE.items():
        if coll in used_colls:
            lines.append(f"- **{coll}**：{note}")
    lines += ["", "## Kenney（CC0 1.0；包在 `new-games/delft-tulips/audio/sources/kenney/`，沒有重新下載）", "",
              "| 包 | 網址 | 下載日 | 授權 | 壓縮檔 SHA-256 |", "|---|---|---|---|---|"]
    packs = sorted({s.split("/")[1] for s in by_src if s.startswith("kenney/")})
    for pk in packs:
        zname, zsha, title, url, day = KENNEY_PACKS[pk]
        lines.append(f"| {title} | {url} | {day} | CC0 1.0（包內 License.txt：可商用，署名非必要） | `{zsha}` |")
    lines += ["", "用到的 Kenney 檔（每個建置時和包 zip 裡的原檔逐位元比對）：", ""]
    for src in sorted(s for s in by_src if s.startswith("kenney/")):
        lines.append(f"- `{src[7:]}` → {', '.join(by_src[src])}")
    lines += ["", "Kenney Interface Sounds 包一個都沒用（頻譜像電子嗶聲，Obsidian 盤點 11-20 已排除）；"
              "craigsmith「G43-11-Earth Quake」（438690）也不用（Freesound 分類 Processed／Synthetic，錄製方式不明）。", ""]
    return lines
