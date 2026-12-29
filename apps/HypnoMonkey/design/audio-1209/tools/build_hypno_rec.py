#!/usr/bin/env python3
"""Hypno Monkey: the whole sound set rebuilt from RECORDINGS (2026-12-09), one file per cue the game plays.

Why: the game loads 71 files. 57 in static/assets/audio/medusa/ are byte-identical to a collaborator's game (Medusa
Gaze, itself rejected at review): a "Reused assets" risk. The other 14 (static/assets/audio/hypno/) come from
design/demedusa_1028/audio/build.py, which draws sine waves and noise; Stake has tagged script-synthesised sets
"Bad sound design / AI generated sound effects" twice (Pickle Panic, Plumed Altar). Pickle Panic and Static Shift
were rebuilt from recordings on 2026-12-06; this is the same method (rec_common.py is a copy of theirs). It writes
to a staging folder only (design/audio-1209/out/); nothing in static/ or src/ is touched.

THEME: a vintage travelling circus. MG = the hypnotist monkey ringmaster (top hat, red tailcoat); FG = his adult
assistant with a pocket watch. Signature beat: he throws pocket watches that land on cells as multipliers (x2 ..
x500); winning symbols are torn up like poster paper; the free game opens through a violet hypnotic-spiral portal.

PALETTE - recorded, nothing synthesised:
  the band        VSCO 2 / VSCO 2 CE (sgossner, CC0): open trumpet staccato and harmon-muted trumpet (C4), the old
                  trombone (sounds G3) standing an octave over the contrabass pizzicato as the band's low brass
                  ("tuba-ish": there is no tuba recording on the libraries), cello-section pizzicato for the
                  oom-pah chords, a quiet pipe-organ stop (the carousel organ's "pah"), a long flute (the waltz's
                  lead, the piccolo descant an octave up), glockenspiel, tubular bells, upright piano (the waltz's middle section),
                  concert bass drum, snare hits and a snare roll, tenor drums, timpani (a roll is played from
                  repeated recorded hits), crash and ride cymbals; a brush snare and a brush hi-hat
  the hypnotist   folkman's music box notes (16 recorded single notes, D major, re-pitched by a semitone where the
                  key needs it), Sailor55's music-box comb scraped (the spiral: sped up by variable-rate playback),
                  loganzsound's mark-tree chime sweep (the beam), nistuggner's pocket watch (every tick, the crown
                  being wound, the spring running down: variable-rate playback) and canoeCG's German clock
  the tent        Kenney CC0 foley: card fans, shoves and a card pack torn open (the poster/ticket tears and the
                  confetti), a book set down (the ticket stamp), cloth swishes (the tailcoat), metal latch and click (the watch lid), coins
                  (the watch chain), wood / glass / soft impacts; rebeat's breaking dishes (the watch glass
                  cracking); zembacraftworks' canvas drop-cloth snap (the confetti popper); WebbFilmsUK's hand bell
                  (the ringmaster's bell); richiemcmullen's flag flapping (the bunting); mountain wind and felix.blume's
                  night crickets (the ambience); Nox_Sound's wooden floor creaks (the ring's boards)
  the crowd       big wins only: an adult crowd cheer (FoolBoyMedia) on tiers 4 and 5 and under loop 5, a small
                  audience's applause (nervousneal) on tier 5 and under loops 4 and 5. Nowhere else (not in the
                  ambience, not on the free game's end plaque, which also shows small totals)
  voices          the characters have no voice. The three voice moments the code raises (gasp / laugh / annoyed,
                  all silent today: Sound.svelte playMedusa `break`s) are made as INSTRUMENT CALLS (muted trumpet,
                  trombone, flute), clearly not a human voice, and kept in out/optional/.

Nothing is synthesised as a sound layer: no oscillator, no noise. Processing only: cuts, re-pitching by resampling
(also variable-rate, for slides, the comb spiral and the winding watch), layering, filters, envelopes,
constant-power panning and a short Haas delay (stereo files only), a soft peak limiter, and a room reverb whose
impulse response is generated decaying noise (an effect send, never a layer; listed in 授權.md).

MUSIC (original by construction: no existing tune quoted, no sample of any game / film / song, no sung or spoken
vocals; written below as note lists. Not checked against a melody database).
  bgm_base     "The Ringmaster's Waltz"   D minor, 3/4, 150 bpm, 24 bars = 28.8 s. A: a pendulum figure (the flute
               swings back to A4 while the upper note slides F-E-Eb-D over a falling bass, the watch swinging);
               B (F major): the muted trumpet answers; A': the flute again with music-box sprinkles. Oom = contrabass
               + trombone, pah-pah = cello pizzicato + the organ stop (+ the upright piano in B), a pocket watch
               ticking the beat in A.
  bgm_feature  "The Assistant's Galop"    F major, 2/4, 128 bpm, 32 bars = 30.0 s. A / A' trumpet tune (A' with the
               flute and glockenspiel), B a Bb trio for muted trumpet with trombone smears, C a brass shout and a
               drum break into the wrap.
  Both are ONE file looped whole by a Web Audio buffer source (Sound.svelte playCue loop): the file is circular
  (reverb tail and every note crossing the end wrap onto the start), its length a whole number of 10 ms.

KEYS: every tonal effect lives in D minor / F major (one pitch set) so it sits on both beds. Cues the game re-pitches
in turbo (gaze x1.5, watch hits x1.25, cracks x1.5) carry only tones that stay in that set after the shift (hits
on F / Bb / C, gaze and cracks on D / F / G / A / C). The Scatter is ONE file on A played at the code's rates
1 / 1.06 / 1.12 / 1.19 / 1.26 (Web Audio: real transposition), so the five landings climb A Bb B C C# and the
trigger resolves on D. The five big-win tiers are all F major and climb by their top note (A4 C5 F5 A5 C6), so a
tier, the outro stinger and the coin loop never clash when they overlap.

CONTRACTS with src/components/Sound.svelte (read, not changed): every file is decoded into a Web Audio buffer;
`rate` is playbackRate on the buffer source (pitch AND length change). File names are the playCue keys, so
mixPolicy.ts's prefixes and CUE_CAP still apply; the frontend changes are listed in 對照表_1209.md.

LEVELS: each cue's played momentary max (BS.1770 M, 400 ms) is the same role's target in Pickle Panic / Static
Shift; the file is set to played - 20 log10(volume at the primary call site) (CUES below). Groups that play as one
gesture are levelled as groups with a deliberate ramp: the Scatter's five rates, the optional five Scatter files,
paper 1..5, watch hits s/m/l, big-win tiers 1..5 and their loops. Music -20 LUFS integrated; ambience -37 LUFS played
(the ambience bus is 0.32 x music volume). Every written file <= -2.1 dBTP (4x oversampled, measured on the written
32 kHz samples and on the file decoded again).

Run (single process; nothing else heavy should be running on this 8 GB Mac):
  /Applications/anaconda3/bin/python3 -I wp-hypno/apps/HypnoMonkey/design/audio-1209/tools/build_hypno_rec.py
  ... --dev <dir> [names...]   only the named cues (or bgm_base / bgm_feature) as 44.1 kHz WAV into a scratch folder
"""

from __future__ import annotations

import json
import sys
from collections import OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rec_common  # noqa: E402
from rec_common import *  # noqa: E402,F401,F403
from rec_common import (CUR, SELECT_LOG, SOURCES, SR, USED, VSCO_URL, WORKSPACE, _CACHE, _reg, N, T, gdb)  # noqa: E402
from scipy.ndimage import uniform_filter1d  # noqa: E402
from scipy.signal import resample as fft_resample  # noqa: E402

rec_common.SEED = 20261209   # Hypno's own seed (Pickle 20261206, Static 20261216): fixed, so a rebuild is identical

APP = WORKSPACE / "wp-hypno/apps/HypnoMonkey"
GAME = APP / "design/audio-1209"
OUT = GAME / "out"
OPT = OUT / "optional"
OLD = APP / "static/assets/audio"
PREVIEW = GAME / "preview_1209.m4a"
OTHER_SOURCES = {"static-shift": WORKSPACE / "new-games/static-shift/audio/rec-1206/sources.json",
                 "pickle-panic": WORKSPACE / "new-games/pickle-panic/audio/rec-1206/sources.json"}
OUT_SR = 32000
CEIL = -3.5          # dBFS sample peak before writing
TP_MAX = -2.1        # written true peak each file is trimmed under (the requirement is -2.0)

# ── extra recordings (same libraries, same manifests) ────────────────────────────────────────────────
for _f in ("C1", "E1", "G1", "B1", "D2", "F2", "A2", "C3", "E3", "G3", "B3", "D4", "F4"):
    _reg(f"v:pizzT_{_f}_v2_RR1", "delft_1126", f"vsco/pizzT_{_f}_v2_RR1.wav", "VSCO 2 CE", f"pizzT_{_f}_v2_RR1.wav",
         "Versilian Studios / sgossner", VSCO_URL)
_reg("v:Timpani1_Hit_v3_rr1_Sum", "delft_1126", "vsco/Timpani1_Hit_v3_rr1_Sum.wav", "VSCO 2 CE",
     "Timpani1_Hit_v3_rr1_Sum.wav", "Versilian Studios / sgossner", VSCO_URL)
# folkman, "Music Box In the Key of D" (pack 4540): (file id, name, nominal sounding midi from pitches_1126.json)
MB_FILES = (("70181", "d-1", 74), ("70184", "e-1", 76), ("70173", "f-1", 78), ("70174", "g-1", 79),
            ("70175", "a-1", 81), ("70177", "b-1", 83), ("70179", "c-1", 85), ("70182", "d-2", 86),
            ("70186", "e-3", 88), ("70187", "f-2", 90), ("70178", "b-2", 95), ("70180", "c-2", 97))
for _fid, _nm, _m in MB_FILES:
    _reg(f"mb:{_nm}", "delft_1126", f"freesound/4540__folkman__music-box-in-the-key-of-d/{_fid}__folkman__music-box-{_nm}.wav",
         _fid, f"MUSIC BOX {_nm.upper()}.wav (pack Music Box In the Key of D)", "folkman")
_reg("crickets", "delft_fs", "165526__felixblume__wind-singing-in-the-mountain-some-night-cricket-in-background.wav",
     "165526", "Wind singing in the mountain, some night cricket in background", "felix.blume")
_reg("dainty_break", "delft_1126", "freesound/8012__rebeat__breaking-dishes/128256__rebeat__dainty-break.aiff", "128256",
     "dainty-break.aiff (pack Breaking Dishes)", "rebeat")
for _f in ("Snare2-HitSN_v3_rr1_Sum", "tenor_ff_1", "tenorH_ff_1", "TB_hit_C4_v4_rr1", "glock_medium_G4",
           "LDFlute_susNV_A4_v1_1", "NT5_Man3Quiet_146_rr1"):
    assert "v:" + _f in SOURCES, _f

# ═══════════════════════════════════════════════════════════════════════════
#  the cues the game plays (Sound.svelte, read 2026-12-09) and the levels they should play at
# ═══════════════════════════════════════════════════════════════════════════
# name: (volume at the primary call site, primary call site, other call sites, rates the code plays it at,
#        loop?, stereo?, mixPolicy class)
CUES: "OrderedDict[str, tuple]" = OrderedDict([
    ("bgm_base", (1.0, "playMusic('bgm_main'): soundBetMode, soundMusic bgm_main (bookEventHandlerMap.ts:88, :458), onMount",
                  "music bus = volumeMusic(); 0.45 s fade-in, crossfade on change", (1,), True, True, "music")),
    ("bgm_feature", (1.0, "playMusic('bgm_freespin'): soundMusic bgm_freespin (bookEventHandlerMap.ts:86, :350 portal onreveal, :406)",
                     "", (1,), True, True, "music")),
    ("amb_plaza", (0.32, "with bgm_base (playMusic), on the ambience bus (volumeMusic() x 0.32)", "", (1,), True, False, "ambience")),
    ("amb_night", (0.32, "with bgm_feature (playMusic), on the ambience bus (volumeMusic() x 0.32)", "", (1,), True, False, "ambience")),
    ("sfx_button", (0.7, "soundPressGeneral (MummyBar, bet menu, buy modal, settings, turbo, autoplay...)",
                    "sfx_btn_general x0.7 (ReplayIntro.svelte:105)", (1,), False, False, "tick")),
    ("sfx_spin", (1.0, "soundPressBet (ButtonBetProvider)", "", (1,), False, False, "tick")),
    ("sfx_reel_stop", (1.0, "sfx_reel_stop_1..5 (stateGame.svelte.ts:57 onReelStopping, columns 1..6)", "",
                       (0.96, 0.98, 1.0, 1.025, 1.05, 1.05), False, False, "tick")),
    ("sfx_drop", (1.0, "sfx_symbols_landing (TumbleLayer.svelte:180, each refill column)", "", (1,), False, False, "tick")),
    ("sfx_scatter_land", (1.0, "sfx_scatter_stop_1..5 (stateGame.svelte.ts:32 onSymbolLand, Scatter count on the board)", "",
                          (1.0, 1.06, 1.12, 1.19, 1.26), False, False, "hero")),
    ("sfx_scatter_trigger", (1.0, "soundFreeGameBell (freeSpinTrigger :304, freeSpinRetrigger :398)",
                             "sfx_scatter_win_v2 x1 (scatterWin :288)", (1,), False, False, "hero")),
    ("sfx_scatter_tease", (0.5, "sfx_anticipation soundLoop x0.5 + soundReelTensionStart x0.5 (Anticipations.svelte:48, :57)",
                           "the soundFade 0->1 that follows finds no voice yet (playCue is async), so it stays 0.5",
                           (1,), True, False, "none")),
    ("sfx_gaze_charge", (0.8, "soundMedusa 'gaze' (MedusaThrow.svelte:396, :568; bookEventHandlerMap.ts:183, :336)",
                         "soundEntryReveal x0.7 (EntryReveal.svelte:23)", (1.0, 1.5), False, False, "hero")),
    ("sfx_gaze_beam", (0.75, "soundMedusa 'gazeBeam' (MedusaThrow.svelte:374, every watch revealed)", "", (1.0, 1.5),
                       False, False, "hero")),
    ("sfx_glasses_on", (0.8, "soundMedusa 'glassesOn' (bookEventHandlerMap.ts:440, freeSpinEnd)", "", (1,), False, False, "hero")),
    ("sfx_orb_fly", (0.8, "soundMedusa 'orbFly' (MedusaThrow.svelte:291 flyBetween; rate 450/flight ms, panned)", "",
                     (0.75, 1.0, 1.5), False, False, "tick")),
    ("sfx_orb_hit_s", (1.0, "soundMedusa 'orbHit' value < 15 (MedusaThrow.svelte:383 reveal, :492 arrival)", "",
                       (1.0, 1.25), False, False, "hero")),
    ("sfx_orb_hit_m", (1.0, "soundMedusa 'orbHit' 15 <= value < 100 (MedusaThrow.svelte:383, :492)", "", (1.0, 1.25),
                       False, False, "hero")),
    ("sfx_orb_hit_l", (1.0, "soundMedusa 'orbHit' value >= 100 (MedusaThrow.svelte:383, :492)", "", (1.0, 1.25),
                       False, False, "hero")),
    ("sfx_orb_crack", (0.85, "soundMedusa 'orbCrack' odd (MedusaThrow.svelte:700, a wasted watch)", "", (1.0, 1.5),
                       False, False, "hero")),
    ("sfx_orb_crack_2", (0.85, "soundMedusa 'orbCrack' even (MedusaThrow.svelte:700)", "", (1.0, 1.5), False, False, "hero")),
    ("sfx_total_mult_up", (1.0, "soundMedusa 'totalUp' (MedusaThrow.svelte:514, FG billboard total)", "", (1,), False, False, "hero")),
    ("sfx_mult_count", (0.6, "sfx_multiplier_update soundLoop x0.6 (MedusaThrow.svelte:506; stopped :521, :79)", "", (1,),
                        True, False, "none")),
    ("sfx_crumble", (0.7, "sfx_wild_explode x0.7 (TumbleLayer.svelte:124 the winners burst)",
                     "MedusaThrow.svelte:318 x100+ strike, :351 mass shock; Symbol.svelte:181 spine event", (1,), False, False, "hero")),
    ("sfx_paper_1", (0.7, "soundTumbleHit chain 1 (ScatterWins.svelte:76)", "", (1,), False, False, "hero")),
    ("sfx_paper_2", (0.7, "soundTumbleHit chain 2", "", (1,), False, False, "hero")),
    ("sfx_paper_3", (0.7, "soundTumbleHit chain 3", "", (1,), False, False, "hero")),
    ("sfx_paper_4", (0.7, "soundTumbleHit chain 4", "", (1,), False, False, "hero")),
    ("sfx_paper_5", (0.7, "soundTumbleHit chain 5+", "", (1,), False, False, "hero")),
    ("sfx_win_mark", (1.0, "sfx_winlevel_standard (bookEventHandlerMap.ts:223, every tumble win)",
                      "sfx_winlevel_end x0.5 (wincap :503)", (1,), False, False, "hero")),
    ("sfx_fg_plus5", (1.0, "sfx_superfreespin (bookEventHandlerMap.ts:322 trigger, :410 retrigger with extra spins)", "",
                      (1,), False, False, "hero")),
    ("stinger_fg_intro", (1.0, "jng_intro_fs (bookEventHandlerMap.ts:330, the FS plaque)",
                          "soundTransitionBlast x1 (TransitionAnimation.svelte:62: violet portal in, gold portal out, loading curtain)",
                          (1,), False, True, "hero")),
    ("stinger_fg_outro", (1.0, "sfx_youwon_panel (bookEventHandlerMap.ts:445, FG end plaque)", "", (1,), False, True, "hero")),
    ("sfx_buybonus_confirm", (0.7, "sfx_buybonus_confirm (Game.svelte:60, a buy picked in the buy modal)", "", (1,), False, False, "hero")),
] + [(f"sfx_bigwin_{k}", (1.0, f"soundBigWinBlast tier {k} (bookEventHandlerMap.ts:70, Win.svelte:197 each tier reached)",
                          "", (1,), False, True, "hero")) for k in range(1, 6)]
  + [(f"sfx_bigwin_{k}_loop", (0.45, f"soundLoop sfx_bigwin_coinloop x0.45 while tier {k} is the active tier at the loop's start "
                                     "(bookEventHandlerMap.ts:78; stopped :83, FreeSpinOutro.svelte:52)",
                               "setWin always starts tier 1's loop; loops 2..5 only from freeSpinEnd", (1,), True, False, "none"))
     for k in range(1, 6)])

# optional: not heard until the frontend wires them (out/optional/)
OPTIONAL: "OrderedDict[str, tuple]" = OrderedDict([
    ("vo_gasp", (0.8, "suggested: playMedusa 'gasp' (bookEventHandlerMap.ts:305, freeSpinTrigger) - a `break` today", "",
                 (1,), False, False, "voice")),
    ("vo_laugh", (0.8, "suggested: playMedusa 'laugh' (bookEventHandlerMap.ts:73, every big-win plaque) - a `break` today", "",
                  (1,), False, False, "voice")),
    ("vo_annoyed", (0.8, "suggested: playMedusa 'annoyed' (MedusaThrow.svelte:693, a wasted throw) - a `break` today", "",
                    (1,), False, False, "voice")),
] + [(f"sfx_scatter_land_{k}", (1.0, f"suggested: sfx_scatter_stop_{k} -> this file at rate 1 (instead of sfx_scatter_land "
                                     f"at rate {(1.0, 1.06, 1.12, 1.19, 1.26)[k - 1]})", "", (1,), False, False, "hero"))
     for k in range(1, 6)])

ALL = OrderedDict(list(CUES.items()) + list(OPTIONAL.items()))
LOOPS = {n for n, v in ALL.items() if v[4]}
STEREO = {n for n, v in ALL.items() if v[5]}
MUSIC_NAMES = ("bgm_base", "bgm_feature")
AMB_NAMES = ("amb_plaza", "amb_night")

# played momentary max (LUFS M, 400 ms) per role: Pickle Panic v3 / Static Shift rec-1206 targets for the same role
PLAYED = {
    "sfx_button": -23.0,          # btn
    "sfx_spin": -19.0,            # spin
    "sfx_drop": -22.0,            # a refill column lands: under the reel stop (Medusa had it 7 dB under)
    "sfx_scatter_trigger": -14.0,  # alarm_bell (the free-game bell)
    "sfx_scatter_tease": -20.0,   # reel_tension
    "sfx_gaze_charge": -18.5,     # sack_throw (the throw's wind-up)
    "sfx_gaze_beam": -20.0,
    "sfx_glasses_on": -21.0,
    "sfx_orb_fly": -21.0,
    "sfx_orb_crack": -20.0, "sfx_orb_crack_2": -20.0,
    "sfx_total_mult_up": -15.5,   # tumbler_up
    "sfx_mult_count": -24.0,      # Pickle's count bed
    "sfx_crumble": -18.0,
    "sfx_win_mark": -16.5,        # win_small
    "sfx_fg_plus5": -16.0,
    "stinger_fg_intro": -14.5,    # fs_intro
    "stinger_fg_outro": -15.5,    # cash_register (the win panel)
    "sfx_buybonus_confirm": -17.0,  # safe_open
    "vo_gasp": -20.0, "vo_laugh": -19.0, "vo_annoyed": -21.0,   # under everything the game says
}
REEL_PLAYED = -17.7                       # mean of full-band and phone-band M (Pickle's middle reel stop)
SCATTER_PLAYED = -16.3                    # the one Scatter file at rate 1 (its five rates are measured, not set)
SCATTER_OPT = (-17.5, -16.5, -15.2, -14.2, -13.2)   # the optional five files (Static's ramp)
HIT_PLAYED = (-19.0, -17.0, -14.5)        # watch hits s / m / l
PAPER_PLAYED = (-19.5, -18.5, -17.5, -16.5, -15.5)  # the tumble chain 1..5
TIER_PLAYED = (-16.0, -15.0, -14.0, -13.0, -12.3)   # Static's tiers
LOOP_PLAYED = (-23.5, -22.5, -21.5, -20.5, -19.5)   # the five coin loops (a bed under the count)
MUSIC_LUFS = -20.0
AMB_PLAYED_I = -37.0                      # integrated, played (17 dB under the music)
TIERS = tuple(f"sfx_bigwin_{k}" for k in range(1, 6))
TIER_LOOPS = tuple(f"sfx_bigwin_{k}_loop" for k in range(1, 6))
PAPERS = tuple(f"sfx_paper_{k}" for k in range(1, 6))
HITS = ("sfx_orb_hit_s", "sfx_orb_hit_m", "sfx_orb_hit_l")
SCAT_OPT = tuple(f"sfx_scatter_land_{k}" for k in range(1, 6))


def vol(name: str) -> float:
    return ALL[name][0]


def vol_db(name: str) -> float:
    return 20 * np.log10(vol(name))


def played_target(name: str) -> float:
    if name in TIERS:
        return TIER_PLAYED[TIERS.index(name)]
    if name in TIER_LOOPS:
        return LOOP_PLAYED[TIER_LOOPS.index(name)]
    if name in PAPERS:
        return PAPER_PLAYED[PAPERS.index(name)]
    if name in HITS:
        return HIT_PLAYED[HITS.index(name)]
    if name in SCAT_OPT:
        return SCATTER_OPT[SCAT_OPT.index(name)]
    if name == "sfx_scatter_land":
        return SCATTER_PLAYED
    return PLAYED[name]


def file_target(name: str) -> float:
    return played_target(name) - vol_db(name)


def rel_path(name: str) -> str:
    return f"optional/{name}.wav" if name in OPTIONAL else f"{name}.wav"


# ═══════════════════════════════════════════════════════════════════════════
#  mono / stereo: short effects are mono (the game pans by itself); Haas and panning only in stereo files
# ═══════════════════════════════════════════════════════════════════════════
MONO = [False]
_rc_shape = rec_common.shape


def W(x: np.ndarray, ms: float = 7.0, lead: float = -1.0) -> np.ndarray:
    """Width: a Haas pair in a stereo file; in a mono file the layer stays centred (no comb on the downmix)."""
    return st(mono(x)) if MONO[0] else haas(x, ms, lead)


def mx(buf: np.ndarray, sig: np.ndarray, at: float, g: float = 1.0, p: float | None = None) -> None:
    mix(buf, sig, at, g, None if MONO[0] else p)


def shape(x: np.ndarray, fi: float = 0.002, fo: float = 0.03, n: int | None = None) -> np.ndarray:
    """rec_common.shape, except that a sound SHORTER than n gets its fade-out at its own end before it is padded."""
    if n is not None and len(x) < n:
        y = _rc_shape(x, fi, fo)
        return np.concatenate([y, np.zeros((n - len(y),) + y.shape[1:])], axis=0)
    return _rc_shape(x, fi, fo, n)


# ═══════════════════════════════════════════════════════════════════════════
#  recorded building blocks
# ═══════════════════════════════════════════════════════════════════════════
_INST: dict[str, Inst] = {}
_PICK: dict = {}


def _peaked(t: Inst, win: float, semis: float = 1.0) -> Inst:
    """Struck bars, tubes and tines are inharmonic: the root is the strongest partial within `semis` of nominal."""
    t.notes = [(float(midi_of(peak_hz(x, 440 * 2 ** ((nom - semis - 69) / 12), 440 * 2 ** ((nom + semis - 69) / 12), win))), k, x)
               for (nom, k, x) in t.notes]
    for root, k, _ in t.notes:
        log_pick(f"{t.name}: {src_label(k).split('/')[-1]} strongest partial at midi {root:.2f}")
    return t


def mech_clicks(x: np.ndarray, until: float) -> list[float]:
    """Onsets of broadband clicks after the attack (a music box's mechanism: the next pin, the damper), found as
    a > 12 dB rise within 8 ms of the 6 kHz+ band, no more than 40 dB under the attack."""
    e = env_db(hp(mono(x), 6000, 4), 5)
    pk = e[: N(0.03)].max()
    ev: list[float] = []
    for i in range(N(0.06), min(len(e) - N(0.01), N(until)), N(0.005)):
        if e[i + N(0.008)] - e[i] > 12 and e[i + N(0.008)] > pk - 40 and (not ev or i / SR - ev[-1] > 0.05):
            ev.append(i / SR)
    return ev


def patch_periodic(x: np.ndarray, t: float, root_midi: float, w: float = 0.045, edge: float = 0.004) -> np.ndarray:
    """Replace [t - 5 ms, t + w] of a ringing note by the same stretch a whole number of its periods earlier
    (crossfaded over `edge`): the click goes, the tone runs on. Processing of the recording, nothing added."""
    period = SR / (440 * 2 ** ((root_midi - 69) / 12))
    a, b = N(t - 0.005), N(t + w)
    k = int(np.ceil((b - a + N(0.005)) / period))
    shift = int(round(k * period))
    if a - shift - N(edge) < N(0.02):
        return x
    y = x.copy()
    src = x[a - shift: b - shift]
    ramp = np.ones(b - a)
    m = N(edge)
    ramp[:m] = np.linspace(0, 1, m)
    ramp[-m:] = np.linspace(1, 0, m)
    y[a:b] = x[a:b] * (1 - ramp) + src * ramp
    return y


def _declick(t: Inst) -> Inst:
    for j, (root, k, x) in enumerate(t.notes):
        ev = mech_clicks(x, t.maxlen + 0.1)
        for at in ev:
            x = patch_periodic(x, at, root)
        t.notes[j] = (root, k, x)
        if ev:
            log_pick(f"{t.name}: {src_label(k).split('/')[-1]} mechanism clicks patched at " + ", ".join(f"{a:.3f}" for a in ev) + " s")
    return t


def inst(name: str) -> Inst:
    if name not in _INST:
        keep = CUR[0]
        CUR[0] = "_inst"
        if name == "pizz":   # cello section pizzicato: the file names sit an octave below what sounds (pizzT_C1 = C2)
            files = (("C1", 36), ("E1", 40), ("G1", 43), ("B1", 47), ("D2", 50), ("F2", 53), ("A2", 57),
                     ("C3", 60), ("E3", 64), ("G3", 67), ("B3", 71), ("D4", 74), ("F4", 77))
            _INST[name] = Inst(name, [(f"v:pizzT_{f}_v2_RR1", m) for f, m in files], "cello section pizzicato (VSCO 2 CE)", 1.4)
        elif name == "bass":
            _INST[name] = Inst(name, [("bass_a", 34), ("bass_e", 40)], "contrabass pizzicato (VSCO 2)", 1.8)
        elif name == "tp":
            _INST[name] = Inst(name, [("tp_stac", 60)], "open trumpet staccato (VSCO 2)", 1.1)
        elif name == "tpm":
            _INST[name] = Inst(name, [("tp_mute", 60)], "harmon-muted trumpet sustain (VSCO 2)", 3.0)
        elif name == "tbn":
            _INST[name] = Inst(name, [("tbn", 55)], "trombone (VSCO 2, sounds G3)", 0.6)
        elif name == "piano":
            _INST[name] = Inst(name, [("piano", 69)], "upright piano (VSCO 2, A4)", 2.4)
        elif name == "flute":
            files = (("C3", 60), ("E3", 64), ("A3", 69), ("C4", 72), ("E4", 76), ("A4", 81), ("C5", 84))
            _INST[name] = Inst(name, [(f"v:LDFlute_susNV_{f}_v1_1", m) for f, m in files], "flute, long notes (VSCO 2 CE)", 3.0)
        elif name == "organ":
            files = ((146, 60), (152, 66), (158, 72), (164, 78), (170, 84))
            _INST[name] = Inst(name, [(f"v:NT5_Man3Quiet_{f}_rr1", m) for f, m in files],
                               "pipe organ, quiet stop (VSCO 2 CE): the carousel organ", 2.0)
        elif name == "glock":
            _INST[name] = _peaked(Inst(name, [("v:glock_medium_G4", 79), ("glock", 84), ("v:glock_medium_G5", 91),
                                              ("v:glock_medium_C6", 96), ("v:glock_medium_G6", 103)],
                                       "glockenspiel (VSCO 2 / 2 CE)", 1.8, measure=False), 0.3)
        elif name == "tbell":
            _INST[name] = _peaked(Inst(name, [("v:TB_hit_C4_v4_rr1", 72), ("v:TB_hit_G4_v4_rr1", 79),
                                              ("v:TB_hit_C5_v4_rr1", 84), ("v:TB_hit_F5_v3_rr1", 89)],
                                       "tubular bells (VSCO 2 CE)", 3.0, measure=False), 0.5)
        elif name == "mbox":
            _INST[name] = _declick(_peaked(Inst(name, [(f"mb:{nm}", m) for _f, nm, m in MB_FILES],
                                                "music box, single notes (folkman)", 2.2, measure=False), 0.3, 0.7))
        else:
            raise KeyError(name)
        CUR[0] = keep
    return _INST[name]


def note(name, midi, dur, rel=0.15, vel=0.8, cents=0.0):
    return inst(name).note(midi, dur, rel, vel, cents)


def k1(rel: str, role: str, thr: float = -30, ch: str = "L") -> np.ndarray:
    return onset_trim(kn(rel, role, ch), thr)


def drum(key: str, role: str, dur: float, lo: float | None = None, hi: float | None = None) -> np.ndarray:
    x = unit(onset_trim(rec(key, lo, hi, role, ch="L"), -40)) * gdb(-6)
    return shape(x, 0.0005, min(0.05, dur * 0.3), N(dur))


BD_F2 = 87.307   # Hz: the concert bass drum is retuned to F2 (it rings at ~96 Hz, between F#2 and G2, and its ring
                 # painted a G over every F-major bar of the galop); F is the waltz's third and the galop's tonic


def bd_ratio(x: np.ndarray, hz: float = BD_F2) -> float:
    if "bd" not in _PICK:
        _PICK["bd"] = peak_hz(x, 80.0, 120.0, 0.4)
        log_pick(f"concert bass drum rings at {_PICK['bd']:.1f} Hz: re-pitched x{BD_F2 / _PICK['bd']:.4f} to F2 "
                 f"(x{92.499 / _PICK['bd']:.4f} to F#2 under the D-major Scatter trigger)")
    return hz / _PICK["bd"]


def bass_drum(dur: float = 1.2, top: float = 900.0, hz: float = BD_F2) -> np.ndarray:
    """The concert bass drum, retuned to F2 (or `hz`: F#2 under a D-major hit)."""
    x = unit(onset_trim(rec("bassdrum", None, None, "concert bass drum (VSCO 2), retuned to F2", ch="L"), -40)) * gdb(-6)
    x = repitch(x, bd_ratio(x, hz))
    return lp(shape(x, 0.0005, min(0.05, dur * 0.3), N(dur)), top)


def snare(v: int = 5, dur: float = 0.35) -> np.ndarray:
    return drum(f"v:Snare2-HitSN_v{v}_rr1_Sum", "snare hit (VSCO 2 CE)", dur)


def tenor(dur: float = 0.8, key: str = "v:tenor_ff_1") -> np.ndarray:
    return lp(drum(key, "tenor drum (VSCO 2 CE)", dur), 5000)


TIMP_ROOT = {}


def _timp(take: int) -> tuple[np.ndarray, float]:
    key = ("v:Timpani1_Hit_v3_rr2_Sum", "v:Timpani1_Hit_v3_rr1_Sum")[take % 2]
    x = unit(onset_trim(rec(key, 0.0, 3.5, "timpani (VSCO 2 CE)", ch="L"), -40)) * gdb(-6)
    if key not in TIMP_ROOT:
        TIMP_ROOT[key] = f0_of(x, 41.6, 0.08, 0.4)
        log_pick(f"timpani {key[2:]}: measured root {TIMP_ROOT[key]:.2f}")
    return x, TIMP_ROOT[key]


def timp_to(midi: float, dur: float = 2.0, take: int = 0) -> np.ndarray:
    """A recorded timpani hit re-pitched to a note (its root measured)."""
    x, root = _timp(take)
    return shape(lp(repitch(x, 2 ** ((midi - root) / 12)), 2500, 2), 0.0005, min(0.3, dur * 0.3), N(dur))


def timp_roll(midi: float, dur: float, v0: float = 0.2, v1: float = 1.0, rate: float = 0.065) -> np.ndarray:
    """A timpani roll played from recorded hits: alternating takes every `rate` s, crescendo v0 -> v1."""
    out = np.zeros(N(dur + 0.8))
    k = 0
    t = 0.0
    while t < dur:
        u = t / max(dur, 1e-6)
        y = timp_to(midi, 0.7, k) * (v0 + (v1 - v0) * u ** 1.3)
        a = N(t)
        out[a: a + len(y)] += y[: len(out) - a]
        t += rate
        k += 1
    return out


def crash(dur: float = 1.6, lo_cut: float = 350.0) -> np.ndarray:
    x = onset_trim(rec("crash", 0.0, dur + 0.2, "crash cymbal (VSCO 2)"), -40)
    return shape(lp(hp(x, lo_cut, 2), 8500, 2), 0.0005, min(0.6, dur * 0.4), N(dur))


def ride(dur: float = 0.8) -> np.ndarray:
    x = onset_trim(rec("ride", 0.0, dur + 0.2, "ride cymbal (pjcohen)"), -40)
    return shape(hp(x, 300, 2), 0.0005, min(0.4, dur * 0.4), N(dur))


ROLL_FREE = 5.9   # the snare roll's stretch 5.9..7.8 s: Static Shift uses 2.0..5.9, Pickle Panic 0.8..5.0, it dies at ~8.0


def snare_roll(dur: float, lo: float = ROLL_FREE) -> np.ndarray:
    return shape(rec("roll", lo, lo + dur, "snare roll (VSCO 2)"), 0.01, 0.03, N(dur))


def watch_ticks() -> list[float]:
    if "watch" not in _PICK:
        full = rec("pocketwatch", track=False, ch="L")
        _PICK["watch"] = onsets(hp(mono(full), 2000, 2), -18, 0.08, 2.0)[:12]
        log_pick("pocket watch ticks at " + ", ".join(f"{t:.3f}" for t in _PICK["watch"]))
    return _PICK["watch"]


def tick(which: int, dur: float = 0.06, ratio: float = 1.0) -> np.ndarray:
    """One recorded pocket-watch tick (ratio re-pitches it: < 1 a lower 'tock')."""
    t = watch_ticks()[which % len(watch_ticks())]
    x = rec("pocketwatch", t - 0.002, t + dur / ratio + 0.01, "pocket watch tick", ch="L")
    return shape(lp(hp(repitch(x, ratio), 600, 2), 9000, 2), 0.0005, 0.02, N(dur))


def wind_up(dur: float, r0: float, r1: float, at_s: float = 1.0) -> np.ndarray:
    """The watch's crown wound / its spring running: a run of the pocket watch's ticking at a changing rate."""
    span = dur * max(r0, r1) * 1.2 + 0.2
    x = rec("pocketwatch", at_s, min(6.3, at_s + span), "pocket watch run at a changing rate (winding / running down)", ch="L")
    y = glide(x, r0, r1, N(dur), 1.4)
    return shape(bp(y, 500, 8000, 2), 0.005, min(0.08, dur * 0.3))


def clock_ticks() -> list[float]:
    if "clock" not in _PICK:
        full = rec("clock", 10.0, 40.0, track=False, ch="L")
        _PICK["clock"] = [10.0 + t for t in onsets(hp(mono(full), 1500, 2), -14, 0.25, 3.0)]
        log_pick("German clock ticks at " + ", ".join(f"{t:.2f}" for t in _PICK["clock"][:10]))
    return _PICK["clock"]


def clock_tick(which: int, dur: float = 0.12) -> np.ndarray:
    t = clock_ticks()[which % len(clock_ticks())]
    x = rec("clock", t - 0.003, t + dur, "German clock tick (canoeCG)", ch="L")
    return shape(hp(x, 400, 2), 0.0005, 0.03, N(dur))


def comb_sweep(dur: float, r0: float, r1: float, src_len: float = 1.2) -> np.ndarray:
    """The music-box comb scraped (Sailor55), its densest stretch played at a rising rate: the hypnotic spiral."""
    key = ("comb", src_len)
    if key not in _PICK:
        full = rec("musicbox_comb", 0.4, 4.6, track=False, ch="L")
        _PICK[key] = 0.4 + pick_window(full, src_len, 0.0, 4.2 - src_len, sc_loud, step=0.05)
        log_pick(f"music-box comb {_PICK[key]:.2f}-{_PICK[key] + src_len:.2f}s")
    a = _PICK[key]
    x = rec("musicbox_comb", a, a + src_len + 0.3, "music-box comb scraped (Sailor55): the spiral", ch="L")
    y = glide(x, r0, r1, N(dur), 1.0)
    return shape(hp(y, 400, 2), 0.01, min(0.08, dur * 0.3))


def chimes_sweep(dur: float, r0: float = 1.0, r1: float = 1.0, which: str = "chimes_a", skip: float = 0.0) -> np.ndarray:
    """A mark-tree chime sweep (loganzsound), from its first onset."""
    key = ("chim", which)
    if key not in _PICK:
        full = rec(which, 0.0, 3.0, track=False, ch="L")
        _PICK[key] = max(0.0, onsets(full, -20, 0.1, 5.0)[0] - 0.01)
        log_pick(f"{which} sweep starts {_PICK[key]:.2f}s")
    a = _PICK[key] + skip
    x = rec(which, a, a + dur * max(r0, r1) * 1.3 + 0.3, "mark-tree chime sweep (loganzsound): the hypnotic beam", ch="L")
    y = glide(x, r0, r1, N(dur), 1.0) if (r0 != 1.0 or r1 != 1.0) else x[: N(dur)]
    return shape(hp(y, 1500, 2), 0.004, min(0.12, dur * 0.35))


def handbell(dur: float = 0.9) -> np.ndarray:
    """The ringmaster's hand bell (WebbFilmsUK): its last stroke (5.69 s; Pickle Panic rings the first)."""
    x = onset_trim(rec("handbell", 5.6, 5.6 + dur + 0.1, "hand bell rung (WebbFilmsUK): the ringmaster's bell", ch="L"), -30)
    return shape(hp(x, 300, 2), 0.0005, min(0.3, dur * 0.4), N(dur))


def swish(which: int = 2, dur: float = 0.35, lo_cut: float = 400.0) -> np.ndarray:
    return shape(hp(k1(f"cloth{which}.ogg", "cloth swish (Kenney): the tailcoat / the throw"), lo_cut, 2), 0.004, min(0.1, dur * 0.3), N(dur))


def tear(which: int, dur: float = 0.3) -> np.ndarray:
    """A poster / ticket torn: a card pack's wrapper torn open and card shoves (Kenney), cut on an onset."""
    src = (("cards-pack-open-1.ogg", 0.2), ("card-shove-2.ogg", 0.0), ("cards-pack-open-2.ogg", 0.0),
           ("card-shove-4.ogg", 0.0), ("card-shove-1.ogg", 0.0), ("card-shove-3.ogg", 0.08))[which % 6]
    x = kn(src[0], "card pack torn open / card shoved (Kenney): the poster tear", "L")[N(src[1]):]
    x = onset_trim(x, -26)
    return shape(hp(x, 700, 2), 0.0008, min(0.08, dur * 0.3), N(dur))


def flutter(which: int = 1, dur: float = 0.5) -> np.ndarray:
    """Confetti in the air: a fan of cards (Kenney)."""
    x = onset_trim(kn(f"card-fan-{which}.ogg", "card fan (Kenney): confetti fluttering", "L"), -30)
    return shape(hp(x, 900, 2), 0.004, min(0.15, dur * 0.35), N(dur))


def pop(dur: float = 0.25) -> np.ndarray:
    """The confetti popper: zembacraftworks' canvas drop-cloth snapped."""
    x = onset_trim(rec("canvas", None, None, "canvas drop-cloth snapped (zembacraftworks): the confetti popper", ch="L"), -30)
    return shape(hp(x, 120, 2), 0.0005, min(0.08, dur * 0.4), N(dur))


def glass_crack(which: int, dur: float = 0.35) -> np.ndarray:
    if which == 0:
        a = rec("sharp_hit", None, None, "dish sharp hit (rebeat): the watch glass cracks", ch="L")
        b = k1("impactGlass_light_001.ogg", "light glass impact (Kenney)")
    else:
        a = rec("dainty_break", None, None, "dainty dish break (rebeat): the watch glass cracks", ch="L")
        b = k1("impactGlass_light_003.ogg", "light glass impact (Kenney)")
    buf = np.zeros(N(dur))
    for x, g in ((onset_trim(a, -30), 0.9), (b, 0.5)):
        x = shape(hp(x, 900, 2), 0.0005, min(0.08, dur * 0.3), N(dur))
        buf += g * unit(x)
    return buf


def applause(dur: float, at_s: float = 1.0) -> np.ndarray:
    return shape(hp(rec("applause", at_s, at_s + dur, "applause, small audience (nervousneal)"), 200, 2), 0.08, min(0.6, dur * 0.4))


def cheer(dur: float, at_s: float = 3.0, key: str = "cheer") -> np.ndarray:
    return shape(hp(rec(key, at_s, at_s + dur, "adult crowd cheering (short)"), 250, 2), 0.08, min(0.6, dur * 0.4))


def chime(midi: float, dur: float, vel: float = 0.8) -> np.ndarray:
    return note("tbell", midi, dur, 0.6, vel)


def brass_hit(buf, at, tones, dur, g=1.0, low=None, vel=0.85, mute_hold=0.0):
    """A band hit: the trombone on `low` (kept 47..60, it sounds G3 as recorded), trumpets on `tones` (kept 53..72),
    and, when mute_hold > 0, the muted trumpets holding the same tones on (the open trumpet notes are short)."""
    if low is not None:
        r = low
        while r > 60:
            r -= 12
        while r < 47:
            r += 12
        mx(buf, lp(note("tbn", r, min(dur, 0.55), 0.25, vel), 3500), at, 0.75 * g, -0.25)
    for k, m in enumerate(tones):
        while m > 72:
            m -= 12
        while m < 53:
            m += 12
        mx(buf, W(note("tp", m, min(dur, 1.0), 0.25, vel), 6 + 2 * k, (-1 if k % 2 else 1)), at + 0.004 * (k + 1), 0.6 * g)
        if mute_hold > 0:
            mx(buf, W(note("tpm", m, mute_hold, 0.35, vel * 0.85), 9 + 2 * k, (1 if k % 2 else -1)), at + 0.05, 0.35 * g)


def pizz_chord(buf, at, notes_, dur, g=0.4, spread=0.014, p0=-0.3, p1=0.3, vel=0.8):
    for k, m in enumerate(notes_):
        p = p0 + (p1 - p0) * k / max(1, len(notes_) - 1)
        mx(buf, note("pizz", m, dur, 0.2, vel), at + spread * k, g, p)


def run(buf, at, name, notes_, step, g=0.25, dur=0.5, p0=-0.4, p1=0.4, vel=0.7):
    for k, m in enumerate(notes_):
        p = p0 + (p1 - p0) * k / max(1, len(notes_) - 1)
        mx(buf, note(name, m, dur, 0.4, vel), at + step * k, g, p)


def wah(x: np.ndarray, open_s: float = 0.04, lo: float = 700.0, hi: float = 5000.0) -> np.ndarray:
    """A plunger 'wah' on a recorded note: low-passed in 10 ms blocks whose cutoff opens then closes."""
    x = mono(x)
    n = len(x)
    out = np.zeros(n)
    blk = N(0.01)
    for a in range(0, n, blk):
        u = a / max(1, n - 1)
        f = lo + (hi - lo) * min(1.0, (a / SR) / open_s) * (1 - 0.7 * u)
        seg = x[max(0, a - N(0.02)): a + blk]
        y = lp(seg, f, 2)[-min(blk, n - a):]
        out[a: a + len(y)] = y
    return out


# ═══════════════════════════════════════════════════════════════════════════
#  the board
# ═══════════════════════════════════════════════════════════════════════════
def c_sfx_button():
    """A watch crown clicked: a pocket-watch tick on the first click of a metal click."""
    buf = np.zeros((N(0.1), 2))
    mx(buf, tick(2, 0.06, 1.05), 0.0, 1.0)
    mx(buf, shape(hp(k1("metalClick.ogg", "metal click (Kenney): the watch crown"), 1500, 2), 0.0005, 0.025, N(0.05)), 0.001, 0.45)
    return finish(buf, 0.2, 0.03, top=9000.0)


def c_sfx_spin():
    """The ringmaster winds his watch and the drum answers: the crown wound (ticks at a rising rate), a snare hit,
    his tailcoat's swish, a soft floor thud."""
    buf = np.zeros((N(0.36), 2))
    mx(buf, wind_up(0.1, 2.0, 3.4, 0.8), 0.0, 0.55)
    mx(buf, snare(5, 0.3), 0.05, 0.55)
    mx(buf, swish(2, 0.3, 600.0), 0.0, 0.4)
    mx(buf, shape(lp(k1("impactSoft_medium_001.ogg", "soft impact (Kenney)"), 900, 2), 0.0005, 0.08, N(0.2)), 0.05, 0.45)
    return finish(buf, 0.4, 0.06)


def c_sfx_reel_stop():
    """A column lands on the ring's boards: a light wood hit, a high tenor drum's head (the body), a short muffled
    bass drum, a brush tap. Unpitched, because the code transposes it 0.96..1.05 (about -70..+85 cents) column by
    column."""
    buf = np.zeros((N(0.26), 2))
    mx(buf, shape(hp(lp(k1("impactWood_light_001.ogg", "light wood hit (Kenney): the boards"), 4500, 2), 250, 2), 0.0005, 0.06, N(0.16)), 0.0, 1.0)
    mx(buf, shape(bp(tenor(0.24, "v:tenorH_ff_1"), 300, 3500, 2), 0.0005, 0.1, N(0.24)), 0.001, 0.8)
    mx(buf, hp(lp(bass_drum(0.18), 380), 60, 2), 0.0, 0.18)
    mx(buf, shape(hp(onset_trim(rec("brush_sn", None, None, "brush snare (jannevse)", ch="L"), -40), 900, 2), 0.0005, 0.05, N(0.12)), 0.002, 0.25)
    return finish(buf, 0.25, 0.03, top=7500.0)


def c_sfx_drop():
    """A refill column lands: a card set down on wood (the symbols are paper posters and tickets)."""
    buf = np.zeros((N(0.17), 2))
    mx(buf, shape(lp(k1("card-place-1.ogg", "card set down (Kenney): a poster lands", -12), 6000, 2), 0.0005, 0.05, N(0.15)), 0.0, 0.9)
    mx(buf, shape(lp(k1("impactWood_light_003.ogg", "light wood hit (Kenney)"), 2200, 2), 0.0005, 0.05, N(0.12)), 0.0, 0.35)
    return finish(buf, 0.2, 0.03, top=8000.0)


def scatter_core(semi: int = 0, layer: int = 0) -> np.ndarray:
    """The hypnotic spiral disc lands on A (+ semi): music box, glockenspiel and a tubular bell on A, a cello pluck,
    the disc's click; layer 2+ a timpani, 3+ a brass hit, 4 a crash (the optional five files)."""
    ln = 0.66 + 0.04 * layer      # nearly one length: a longer tail per rung would lower the integrated level
    buf = np.zeros((N(ln + 0.1), 2))
    mx(buf, tick(4, 0.05, 1.0), 0.0, 0.35)
    mx(buf, note("mbox", 81 + semi, 0.45, 0.35, 0.8), 0.0, 0.75)
    mx(buf, note("glock", 93 + semi, 0.35, 0.3, 0.65), 0.004, 0.4)
    mx(buf, chime(81 + semi, ln * 0.9, 0.8), 0.006, 0.5)
    mx(buf, note("pizz", 57 + semi, 0.25, 0.1, 0.8), 0.0, 0.45)
    if layer >= 1:
        mx(buf, note("mbox", 88 + semi, 0.35, 0.3, 0.7), 0.06, 0.4)          # E6: the fifth above
    if layer >= 2:
        mx(buf, timp_to(45 + semi, ln), 0.0, 0.5 + 0.1 * (layer - 2))
    if layer >= 3:
        brass_hit(buf, 0.02, (69 + semi, 76 + semi), 0.4, 0.4 + 0.15 * (layer - 3), low=57 + semi)
    if layer >= 4:
        mx(buf, crash(0.9), 0.02, 0.5)
        run(buf, 0.05, "glock", (93 + semi, 100 + semi), 0.05, 0.2, 0.35)
    return finish(buf, 0.7 + 0.08 * layer, 0.11)


def c_sfx_scatter_land():
    return scatter_core(0, 0)


def c_sfx_scatter_trigger():
    """The spiral takes hold: a snare drag into the band's hit on D major (the five landings climbed A..C#),
    the ringmaster's hand bell, a crash, the bass drum (on F#) and timpani, a glockenspiel D. The hit is 0.1 s in:
    the code fires it on the trigger itself."""
    buf = np.zeros((N(1.2), 2))
    hit = 0.1
    mx(buf, swell(snare_roll(hit + 0.02), 0.1, 0.9), 0.0, 0.5)
    brass_hit(buf, hit, (62, 66, 69), 0.6, 1.0, low=50, mute_hold=0.5)
    pizz_chord(buf, hit, (38, 50, 57, 62), 0.6, 0.4)
    mx(buf, handbell(1.0), hit + 0.01, 0.45)
    mx(buf, crash(1.0), hit, 0.35)
    mx(buf, bass_drum(0.9, hz=92.499), hit, 0.6)
    mx(buf, timp_to(38, 1.0), hit, 0.55)
    mx(buf, note("glock", 86, 0.6, 0.4, 0.7), hit + 0.01, 0.3)
    return finish(buf, 0.9, 0.12)


TEASE_S = 1.6     # four beats at the waltz's 150 bpm


def c_sfx_scatter_tease():
    """Anticipation, looped (1.6 s): a soft snare roll, the pocket watch ticking eighths (tick / tock), a timpani on
    A on beats 1 and 3 like a slow heartbeat. A is in both beds' keys."""
    n = N(TEASE_S)
    xf = N(0.2)
    buf = np.zeros((n, 2))
    roll = loop_of(rec("roll", ROLL_FREE, ROLL_FREE + TEASE_S + 0.25, "snare roll (VSCO 2), soft, looped"), n, xf)
    buf += hp(roll, 300, 2) * 0.35
    for j in range(8):
        mix(buf, tick(j, 0.05, 1.08 if j % 2 == 0 else 0.92), j * TEASE_S / 8, 0.7 if j % 2 == 0 else 0.5)
    tail = np.zeros((n + N(1.0), 2))
    tail[:n] = buf
    for j in (0, 2):
        mix(tail, timp_to(45, 0.8, j // 2), j * TEASE_S / 4, 0.45 if j == 0 else 0.35)
    y = fold(tail, n)
    y = reverb_loop(y, 0.7, 0.1)
    return circ(lambda z: lp(hp(z, 50, 2), 8000, 2), y)


# ═══════════════════════════════════════════════════════════════════════════
#  the hypnotist and his watches
# ═══════════════════════════════════════════════════════════════════════════
def c_sfx_gaze_charge():
    """The wind-up: the music-box comb swept upward faster and faster (the spiral turns), the watch's crown wound,
    a music-box D at the top (x1.5 in turbo: A)."""
    buf = np.zeros((N(0.36), 2))
    mx(buf, comb_sweep(0.3, 0.9, 1.9), 0.0, 0.9)
    mx(buf, wind_up(0.22, 2.0, 3.6, 2.0), 0.02, 0.3)
    mx(buf, note("mbox", 86, 0.12, 0.15, 0.7), 0.21, 0.35)
    return finish(buf, 0.35, 0.08)


def c_sfx_gaze_beam():
    """The hypnotic beam onto a cell: a mark-tree chime sweep run faster, a swish, a glockenspiel A at the end."""
    buf = np.zeros((N(0.38), 2))
    mx(buf, chimes_sweep(0.32, 1.4, 1.9), 0.0, 0.8)
    mx(buf, swish(3, 0.3, 800.0), 0.0, 0.45)
    mx(buf, note("glock", 93, 0.12, 0.15, 0.6), 0.25, 0.25)
    return finish(buf, 0.4, 0.1)


def c_sfx_glasses_on():
    """The free game ends: the assistant snaps her watch's lid shut (a metal latch and a tick)."""
    buf = np.zeros((N(0.22), 2))
    mx(buf, shape(k1("metalLatch.ogg", "metal latch (Kenney): the watch lid shut", -15), 0.0005, 0.05, N(0.18)), 0.0, 1.0)
    mx(buf, tick(6, 0.05, 1.0), 0.025, 0.45)
    return finish(buf, 0.25, 0.04)


ORB_FLY_N = N(0.45)    # the code plays it at 450/flight ms and pans it over 0.45/rate s: it must be 0.45 s


def c_sfx_orb_fly():
    """A watch's value flies to the readout: a swish, the watch chain jingling, three music-box notes going up."""
    buf = np.zeros((ORB_FLY_N + N(0.3), 2))
    mx(buf, swell(swish(2, 0.42, 400.0), 0.35, 1.0), 0.0, 0.8)
    mx(buf, shape(hp(k1("handleCoins.ogg", "coins handled (Kenney): the watch chain"), 2500, 2), 0.005, 0.1, N(0.3)), 0.04, 0.25)
    for j, m in enumerate((77, 81, 84)):
        mx(buf, note("mbox", m, 0.08, 0.1, 0.6), 0.1 + 0.08 * j, 0.25)
    y = finish(buf, 0.3, 0.06)[:ORB_FLY_N]
    return y * fade_out(len(y), 0.04)[:, None]


HIT_LEN = (0.45, 0.6, 0.85)


def orb_hit(level: int) -> np.ndarray:
    """A watch lands on its cell (and again on the readout). Tones on F / Bb / C, so the turbo x1.25 lands on A / D / E.
    s: its click, glockenspiel C, music box F. m: + a tubular bell F, a cello F, a music box C, the ride's bell.
    l: + the band's F-C hit, a timpani F, the bass drum, a crash and a glockenspiel run."""
    ln = HIT_LEN[level]
    buf = np.zeros((N(ln + 0.15), 2))
    mx(buf, tick(7 + level, 0.05, 1.0 - 0.08 * level), 0.0, 0.6)
    mx(buf, note("glock", 96, 0.3, 0.3, 0.7), 0.003, 0.5)
    mx(buf, note("mbox", 89, 0.3, 0.3, 0.75), 0.0, 0.6)
    if level >= 1:
        mx(buf, chime(77, ln * 0.9, 0.8), 0.004, 0.55)
        mx(buf, note("pizz", 53, 0.3, 0.12, 0.85), 0.0, 0.5)
        mx(buf, note("mbox", 84, 0.3, 0.3, 0.7), 0.05, 0.35)
        mx(buf, ride(0.5), 0.0, 0.18)
    if level >= 2:
        brass_hit(buf, 0.0, (60, 65), 0.45, 0.9, low=53)
        mx(buf, timp_to(41, ln), 0.0, 0.6)
        mx(buf, bass_drum(0.7), 0.0, 0.5)
        mx(buf, crash(ln), 0.005, 0.3)
        run(buf, 0.06, "glock", (84, 89, 96), 0.05, 0.2, 0.35)
    return finish(buf, 0.45 + 0.25 * level, 0.1 + 0.02 * level)


def c_sfx_orb_hit_s():
    return orb_hit(0)


def c_sfx_orb_hit_m():
    return orb_hit(1)


def c_sfx_orb_hit_l():
    return orb_hit(2)


def orb_crack(which: int) -> np.ndarray:
    """A wasted watch breaks where it lies: its glass cracks and its spring runs down (the ticking slowing, a
    music-box note sagging from A to F; x1.5 in turbo: E to C)."""
    buf = np.zeros((N(0.6), 2))
    mx(buf, glass_crack(which, 0.35), 0.0, 0.9)
    mx(buf, wind_up(0.42, 2.2, 0.6, 0.4 + 1.5 * which), 0.06, 0.45)
    m0, m1 = (81, 77) if which == 0 else (79, 74)
    mx(buf, inst("mbox").slide(m0, m1, 0.3, 0.15, 0.6, 1.5, 0.05), 0.05, 0.3)
    return finish(buf, 0.35, 0.06)


def c_sfx_orb_crack():
    return orb_crack(0)


def c_sfx_orb_crack_2():
    return orb_crack(1)


def c_sfx_total_mult_up():
    """The billboard total goes up: a glockenspiel run up F A C F, a cello F, the watch ticking, the ride's bell."""
    buf = np.zeros((N(0.55), 2))
    run(buf, 0.0, "glock", (77, 81, 84, 89), 0.045, 0.45, 0.4)
    mx(buf, note("pizz", 53, 0.3, 0.1, 0.8), 0.0, 0.4)
    mx(buf, note("mbox", 89, 0.25, 0.25, 0.7), 0.14, 0.35)
    for j in range(4):
        mx(buf, tick(j, 0.04, 1.1 + 0.05 * j), 0.045 * j, 0.25)
    mx(buf, ride(0.5), 0.135, 0.2)
    return finish(buf, 0.45, 0.08)


MULT_COUNT_S = 0.6


def c_sfx_mult_count():
    """The readout counting, looped (0.6 s): the pocket watch ticking fast, tick / tock."""
    n = N(MULT_COUNT_S)
    buf = np.zeros((n + N(0.3), 2))
    for j in range(6):
        mix(buf, tick(j + 3, 0.05, 1.15 if j % 2 == 0 else 0.98), j * MULT_COUNT_S / 6, 0.8 if j % 2 == 0 else 0.6)
    y = fold(buf, n)
    y = reverb_loop(y, 0.3, 0.05)
    return circ(lambda z: lp(hp(z, 400, 2), 9000, 2), y)


# ═══════════════════════════════════════════════════════════════════════════
#  the wins
# ═══════════════════════════════════════════════════════════════════════════
def c_sfx_crumble():
    """The winners burst (also the x100+ strike): a confetti popper (a canvas snap), confetti fluttering, a soft
    bass-drum thump, a glockenspiel glint."""
    buf = np.zeros((N(0.55), 2))
    mx(buf, pop(0.25), 0.0, 1.0)
    mx(buf, flutter(1, 0.5), 0.02, 0.6)
    mx(buf, lp(bass_drum(0.3), 500), 0.0, 0.45)
    mx(buf, note("glock", 103, 0.15, 0.2, 0.55), 0.03, 0.18)
    return finish(buf, 0.35, 0.06)


PAPER_NOTES = (74, 77, 81, 84, 86)   # D5 F5 A5 C6 D6: the tumble chain climbs D minor 7 (F 6 on the free game's bed)


def paper(k: int) -> np.ndarray:
    """Chain k: the hypnotised posters are torn up. A tear, a music-box note climbing D F A C D, from chain 2 a cello
    pluck and a second tear, from 3 a glockenspiel, from 4 a tubular bell, at 5 the ride, a third tear and the
    music box answering a fifth up (A6)."""
    m = PAPER_NOTES[k]
    ln = 0.42 + 0.05 * min(k, 3)     # chain 5 no longer than 4: a longer tail would only lower its integrated level
    buf = np.zeros((N(ln + 0.1), 2))
    mx(buf, tear(k, 0.3), 0.0, 1.0)
    if k >= 1:
        mx(buf, tear(k + 3, 0.22), 0.07, 0.35 + 0.075 * k)
    mx(buf, note("mbox", m, 0.3, 0.3, 0.75), 0.01, 0.6)
    if k >= 1:
        mx(buf, note("pizz", m - 24, 0.25, 0.1, 0.8), 0.01, 0.4)
    if k >= 2:
        mx(buf, note("glock", m + 12, 0.25, 0.3, 0.6), 0.012, 0.3)
    if k >= 3:
        mx(buf, chime(m, ln * 0.8, 0.8), 0.014, 0.35)
    if k >= 4:
        mx(buf, ride(0.35), 0.01, 0.2)
        mx(buf, tear(k + 1, 0.2), 0.14, 0.6)
        mx(buf, note("mbox", m + 7, 0.25, 0.25, 0.7), 0.14, 0.4)
    return finish(buf, 0.45 + 0.05 * min(k, 3), 0.09)


def c_sfx_win_mark():
    """A win is marked: a cello pluck on D, a music-box D and a glockenspiel A over it (short; it fires every win)."""
    buf = np.zeros((N(0.32), 2))
    mx(buf, note("pizz", 62, 0.18, 0.1, 0.8), 0.0, 0.55)
    mx(buf, note("mbox", 86, 0.2, 0.2, 0.75), 0.03, 0.6)
    mx(buf, note("glock", 93, 0.15, 0.15, 0.6), 0.03, 0.3)
    mx(buf, tick(5, 0.04, 1.1), 0.0, 0.25)
    return finish(buf, 0.3, 0.07)


def c_sfx_fg_plus5():
    """Spins awarded: a ticket stamped (a book set down), the band's "ta-DA" C into F, a crash, glockenspiel."""
    buf = np.zeros((N(1.25), 2))
    mx(buf, shape(k1("bookPlace2.ogg", "book set down (Kenney): the ticket stamp", -30), 0.0005, 0.08, N(0.3)), 0.0, 0.7)
    brass_hit(buf, 0.0, (60,), 0.12, 0.7, low=48)
    brass_hit(buf, 0.17, (65, 69, 72), 0.55, 1.0, low=53, mute_hold=0.55)
    mx(buf, crash(1.0), 0.17, 0.35)
    mx(buf, timp_to(41, 0.9), 0.17, 0.5)
    run(buf, 0.2, "glock", (89, 93, 96), 0.05, 0.25, 0.4)
    return finish(buf, 0.9, 0.12)


def c_stinger_fg_intro():
    """Through the violet portal (also the gold one back, and the loading curtain). It fires as the plaque appears
    and as the portal starts (the portal covers the screen at 1.5 s), so it announces at once - the ringmaster's
    bell, a cymbal and a low C from the band - then the music-box comb spirals up with the chimes, the snare and a
    timpani roll swell, and the band hits F major at 1.2 s (trumpets C-C-F into the chord), the organ and a tubular
    bell hold it, a crash, glockenspiel F A C F."""
    buf = np.zeros((N(3.6), 2))
    hit = 1.2
    mx(buf, handbell(0.9), 0.0, 0.6, 0.25)
    mx(buf, crash(0.9), 0.0, 0.3, -0.2)
    brass_hit(buf, 0.0, (60,), 0.25, 0.6, low=48)
    mx(buf, timp_to(36, 0.8), 0.0, 0.45)
    mx(buf, comb_sweep(1.15, 0.7, 1.6, 2.0), 0.0, 0.6, -0.2)
    mx(buf, chimes_sweep(1.2, 1.0, 1.0, "chimes_b"), 0.05, 0.45, 0.3)
    mx(buf, swell(snare_roll(hit), 0.05, 0.8), 0.0, 0.35, 0.1)
    mx(buf, timp_roll(36, hit - 0.05, 0.15, 0.8), 0.0, 0.45, -0.1)
    for j, at in enumerate((hit - 0.24, hit - 0.12)):
        brass_hit(buf, at, (60,), 0.08, 0.6)
    brass_hit(buf, hit, (65, 69, 72), 1.0, 1.0, low=53, mute_hold=1.6)
    for j, m in enumerate((53, 57, 60, 65)):
        mx(buf, W(note("organ", m + 12, 1.7, 0.6, 0.7), 8 + 3 * j, (-1 if j % 2 else 1)), hit + 0.02, 0.18)
    pizz_chord(buf, hit, (41, 53, 60, 65), 0.8, 0.4)
    mx(buf, chime(77, 2.2, 0.85), hit, 0.45, 0.15)
    mx(buf, timp_to(41, 1.8), hit, 0.6)
    mx(buf, bass_drum(1.4), hit, 0.6)
    mx(buf, crash(2.0), hit, 0.4, 0.2)
    run(buf, hit + 0.05, "glock", (77, 81, 84, 89), 0.06, 0.25, 0.6)
    return finish(buf, 1.4, 0.15)


def c_stinger_fg_outro():
    """The curtain call (the free game's end plaque): the band's cadence (C7 into F) with a snare drag into it, crash,
    bass drum and timpani on F, a glockenspiel run, a tubular bell and the ringmaster's hand bell. No applause: the
    plaque also shows small totals. F major, so it sits under any big-win tier that starts with it."""
    buf = np.zeros((N(3.7), 2))
    brass_hit(buf, 0.0, (64, 67, 70), 0.3, 0.8, low=48)
    pizz_chord(buf, 0.0, (36, 48, 58, 64), 0.4, 0.35)
    hit = 0.36
    brass_hit(buf, hit, (65, 69, 72), 1.0, 1.0, low=53, mute_hold=1.4)
    pizz_chord(buf, hit, (41, 53, 60, 65), 0.9, 0.45)
    mx(buf, timp_to(41, 1.8), hit, 0.6)
    mx(buf, bass_drum(1.4), hit, 0.55)
    mx(buf, crash(2.2), hit, 0.4, 0.2)
    mx(buf, chime(77, 2.4, 0.8), hit, 0.4, -0.15)
    run(buf, hit + 0.04, "glock", (77, 81, 84, 89, 93), 0.07, 0.22, 0.6)
    mx(buf, swell(snare_roll(0.34, 6.8), 0.1, 0.8), 0.02, 0.35, 0.1)
    mx(buf, handbell(1.6), hit + 0.3, 0.3, 0.3)
    return finish(buf, 1.3, 0.14)


def c_sfx_buybonus_confirm():
    """A ticket bought at the booth: torn off the roll, the booth's hand bell, the trumpets' "ta-da" into F, coins."""
    buf = np.zeros((N(0.95), 2))
    mx(buf, tear(1, 0.3), 0.0, 0.8)
    mx(buf, handbell(0.7), 0.12, 0.35)
    brass_hit(buf, 0.14, (60,), 0.1, 0.6)
    brass_hit(buf, 0.27, (65, 69), 0.4, 0.8, low=53)
    mx(buf, shape(hp(k1("handleCoins2.ogg", "coins handled (Kenney): the fare"), 1500, 2), 0.004, 0.1, N(0.4)), 0.05, 0.3)
    mx(buf, note("glock", 89, 0.4, 0.3, 0.6), 0.28, 0.25)
    return finish(buf, 0.6, 0.1)


# THE FIVE TIERS: all F major; the hit's top note climbs a chord tone a tier (A4 C5 F5 A5 C6), so the tiers fired in
# a row by Win.svelte (every 3.0 s, 2.1 s in turbo, none stopped) build one rising arpeggio, and a tier never clashes
# with the outro stinger or the coin loop playing with it.
TIER_TOP = (69, 72, 77, 81, 84)
TIER_LEN = (2.05, 2.15, 2.25, 2.35, 2.45)   # + 0.3 s of room: 2.35..2.75 s, inside Win.svelte's 3.0 s step


def bigwin(k: int) -> np.ndarray:
    top = TIER_TOP[k]
    ln = TIER_LEN[k]
    buf = np.zeros((N(ln + 0.3), 2))
    # the plaque lands: the band's hit on F, the bass drum, a timpani
    tones = sorted({m for m in (65, 69, 72, top) if m <= 72})
    brass_hit(buf, 0.0, tuple(tones), 0.35, 0.7 + 0.05 * k, low=53)
    pizz_chord(buf, 0.0, (41, 53, 60, 65), 0.5, 0.35)
    mx(buf, bass_drum(1.2), 0.0, 0.6)
    mx(buf, timp_to(41, 1.0), 0.0, 0.45)
    # the flourish: trumpets climb the F chord to the tier's top (three quick notes), with a snare drag
    climb = [m for m in (60, 65, 69, 72, 77, 81, 84) if m < top][-3:]
    for j, m in enumerate(climb):
        mm = m if m <= 72 else m - 12
        mx(buf, W(note("tp", mm, 0.1, 0.1, 0.8), 6 + j), 0.42 + 0.12 * j, 0.55, (-0.2, 0.0, 0.2)[j])
        if m > 72:
            mx(buf, note("glock", m + 12, 0.2, 0.25, 0.6), 0.42 + 0.12 * j, 0.25, 0.3)
    mx(buf, swell(snare_roll(0.36, 6.3), 0.1, 0.8), 0.42, 0.3 + 0.04 * k)
    hit = 0.42 + 0.12 * len(climb)
    # the arrival: the full chord with the tier's top held by the muted trumpets and the organ, the top note rung
    brass_hit(buf, hit, tuple(tones), 0.9, 1.0, low=53, mute_hold=ln - hit - 0.6)
    for j, m in enumerate((53, 57, 60, 65)):
        mx(buf, W(note("organ", m + 12, ln - hit - 0.4, 0.6, 0.65), 8 + 3 * j, (-1 if j % 2 else 1)), hit + 0.02, 0.12 + 0.02 * k)
    mx(buf, chime(top if top <= 84 else top - 12, ln - hit, 0.85), hit, 0.45, 0.15)
    mx(buf, note("mbox", top + 12 if top + 12 <= 97 else top, 0.5, 0.4, 0.75), hit + 0.01, 0.3, -0.3)
    mx(buf, timp_to(41, ln - hit), hit, 0.55)
    mx(buf, bass_drum(1.0), hit, 0.5)
    if k >= 1:
        mx(buf, crash(min(2.0, ln - hit + 0.2)), hit, 0.3 + 0.04 * k, 0.2)
    if k >= 2:
        run(buf, hit + 0.04, "glock", (77, 81, 84, 89, 93)[: k + 2], 0.06, 0.2, 0.6)
        mx(buf, timp_roll(36, 0.36, 0.2, 0.7), 0.42, 0.3)
    if k >= 3:
        mx(buf, cheer(ln - hit + 0.1, 3.0 if k == 3 else 15.6, "cheer"), hit + 0.04, 0.25 + 0.1 * (k - 3))
    if k == 4:
        mx(buf, applause(1.55, 4.9), 0.5, 0.25)
        mx(buf, comb_sweep(0.6, 1.0, 1.5), hit + 0.05, 0.3, -0.25)
    return finish(buf, 1.3, 0.14)


LOOP_S = 4.0     # two bars at 120 bpm


def bigwin_loop(k: int) -> np.ndarray:
    """The count's bed, looped (4.0 s): a snare roll (the circus "drum roll, please") with the watch ticking
    eighths and the bass drum on each bar's 1; 2 the bass drum on 1 and 3, 3+ on every beat and a soft ride,
    4+ applause, 5 the crowd cheering and tenor-drum pickups.
    Unpitched, so it sits under any tier and either bed."""
    n = N(LOOP_S)
    xf = N(0.25)
    buf = np.zeros((n + N(1.5), 2))
    # a 2.0 s roll period (two to the loop) from the roll's end, 5.6..7.8 s, where the other games do not cut it
    half = loop_of(rec("roll", 5.6, 5.6 + LOOP_S / 2 + 0.25, "snare roll (VSCO 2), looped"), n // 2, N(0.2))
    roll = np.concatenate([half, half])
    buf[:n] += hp(roll, 250, 2) * (0.5 + 0.1 * k)
    beat = LOOP_S / 8
    for j in range(16):
        mix(buf, tick(j, 0.05, 1.08 if j % 2 == 0 else 0.94), j * beat / 2, 0.35 if j % 2 == 0 else 0.25)
    for j in ((0, 4), (0, 2, 4, 6), range(8), range(8), range(8))[k]:
        mix(buf, bass_drum(0.6), j * beat, 0.5 if j % 4 == 0 else 0.4 if j % 2 == 0 else 0.3)
    if k >= 2:
        for j in range(8):
            mix(buf, ride(0.6), j * beat, 0.12 + 0.02 * k)
    if k >= 3:
        half = loop_of(rec("applause", 0.6, 0.6 + LOOP_S / 2 + 0.25, "applause, small audience (nervousneal), looped"), n // 2, N(0.2))
        clap = np.concatenate([half, half])
        buf[:n] += hp(clap, 250, 2) * (0.3 + 0.15 * (k - 3))
    if k >= 4:
        crowd = loop_of(rec("cheer", 11.0, 11.0 + LOOP_S + 0.3, "adult crowd cheering (FoolBoyMedia), looped"), n, xf)
        buf[:n] += hp(crowd, 300, 2) * 0.3
        for j in (0, 4):
            mix(buf, tenor(0.6), j * beat + 3.5 * beat / 4, 0.25)
    y = fold(buf, n)
    y = reverb_loop(y, 0.8, 0.1)
    return circ(lambda z: lp(hp(z, 40, 2), 9500, 2), y)


# ═══════════════════════════════════════════════════════════════════════════
#  the ambience beds (mono, 12 s loops, at the ambience bus's 0.32)
# ═══════════════════════════════════════════════════════════════════════════
AMB_S = 12.0


def amb_loop_of(key: str, lo: float, role: str, filt) -> np.ndarray:
    n = N(AMB_S)
    x = filt(rec(key, lo, lo + AMB_S + 0.6, role))
    return loop_of(x, n, N(0.5))


def c_amb_plaza():
    """Outside the big top by day: a breeze, the bunting flapping, the ring's boards creaking now and then. No
    crowd: cheering and applause are kept for the big wins."""
    n = N(AMB_S)
    buf = np.zeros((n + N(3.0), 2))
    buf[:n] += amb_loop_of("wind", 30.0, "mountain wind (nicotep), low-passed: the breeze", lambda z: lp(hp(z, 80, 2), 1400, 2)) * 0.8
    for at, a, ln, g in ((0.8, 1.5, 2.0, 0.5), (5.2, 3.6, 2.2, 0.4), (8.9, 4.5, 2.0, 0.45)):   # off Pickle's 0.4..1.4
        x = rec("flag", a, a + ln, "flag flapping (richiemcmullen): the bunting")
        mix(buf, shape(bp(x, 250, 5000, 2), 0.2, 0.5), at, g)
    for at, a, g in ((3.1, 2.19, 0.25), (10.2, 4.59, 0.2)):
        x = rec("floor_creak", a, a + 0.8, "wooden floor creaking (Nox_Sound): the ring's boards")
        mix(buf, shape(lp(x, 2500, 2), 0.02, 0.2), at, g)
    y = fold(buf, n)
    y = reverb_loop(y, 1.2, 0.12)
    return circ(lambda z: lp(hp(z, 60, 2), 7000, 2), y)


def c_amb_night():
    """Inside the tent on the evening show: night crickets through the canvas, a clock ticking somewhere backstage,
    a soft draught, a board creaking."""
    n = N(AMB_S)
    buf = np.zeros((n + N(3.0), 2))
    if "crk" not in _PICK:
        full = rec("crickets", 60.0, 150.0, track=False, ch="L")
        e = 20 * np.log10(np.sqrt(uniform_filter1d(hp(full, 3000, 2) ** 2, N(0.05))[:: N(0.05)]) + 1e-9)
        del full
        w = int(round((AMB_S + 0.6) / 0.05))
        best = min(range(0, len(e) - w, 20), key=lambda i: float(e[i: i + w].std() - 0.2 * e[i: i + w].mean()))
        _PICK["crk"] = 60.0 + best * 0.05
        log_pick(f"crickets {_PICK['crk']:.1f}-{_PICK['crk'] + AMB_S:.1f}s (steadiest 12.6 s, 50 ms level std)")
    buf[:n] += amb_loop_of("crickets", _PICK["crk"], "night crickets and wind (felix.blume)", lambda z: hp(z, 150, 2)) * 0.8
    buf[:n] += amb_loop_of("wind", 70.0, "mountain wind (nicotep), low-passed: a draught", lambda z: lp(hp(z, 70, 2), 900, 2)) * 0.4
    t = 0.0
    j = 0
    while t < AMB_S - 0.01:
        mix(buf, clock_tick(j, 0.14), t, 0.3 if j % 2 == 0 else 0.22)
        t += 0.75
        j += 1
    for at, a, g in ((4.4, 6.13, 0.18), (9.7, 3.41, 0.15)):
        x = rec("floor_creak", a, a + 0.8, "wooden floor creaking (Nox_Sound)")
        mix(buf, shape(lp(x, 2000, 2), 0.02, 0.2), at, g)
    y = fold(buf, n)
    y = reverb_loop(y, 1.0, 0.1)
    return circ(lambda z: lp(hp(z, 60, 2), 9000, 2), y)


# ═══════════════════════════════════════════════════════════════════════════
#  optional: the three voice moments as instrument calls, and the five-file Scatter ladder
# ═══════════════════════════════════════════════════════════════════════════
def c_vo_gasp():
    """'Ooh!' as an instrument: the muted trumpet slides up A3 to E4 with a wah opening, the flute rises with it."""
    buf = np.zeros((N(0.7), 2))
    mx(buf, wah(inst("tpm").slide(57, 64, 0.32, 0.2, 0.8, 0.7, 0.03), 0.12, 600.0, 4000.0), 0.0, 0.9)
    mx(buf, inst("flute").slide(76, 81, 0.3, 0.2, 0.6, 0.8, 0.02), 0.03, 0.35)
    return finish(buf, 0.5, 0.08)


LAUGH = ((65, 0.0), (62, 0.13), (60, 0.26), (57, 0.39))   # F D C A, down the F chord


def c_vo_laugh():
    """'Ha-ha-ha!' as an instrument: the muted trumpet laughing down F D C A, a wah on each note, the last one
    sagging; a cello pluck under the first."""
    buf = np.zeros((N(1.15), 2))
    tp_ = inst("tpm")
    for j, (m, at) in enumerate(LAUGH):
        last = j == len(LAUGH) - 1
        y = tp_.slide(m, m - 4, 0.42, 0.2, 0.8, 2.5, 0.1) if last else tp_.note(m, 0.09, 0.05, 0.85 - 0.04 * j)
        mx(buf, wah(y, 0.03, 700.0, 4500.0), at, 0.9 if j == 0 else 0.75)
    mx(buf, note("pizz", 53, 0.3, 0.2, 0.85), 0.0, 0.45)
    return finish(buf, 0.6, 0.08)


def c_vo_annoyed():
    """'Hmph' as an instrument: the trombone grumbles D then sags from C# to A with a closing wah."""
    buf = np.zeros((N(0.75), 2))
    tb = inst("tbn")
    mx(buf, wah(tb.note(50, 0.1, 0.06, 0.8), 0.03, 500.0, 3000.0), 0.0, 0.8)
    mx(buf, wah(tb.slide(49, 45, 0.4, 0.15, 0.8, 1.6, 0.06), 0.05, 450.0, 2800.0), 0.16, 0.9)
    return finish(buf, 0.45, 0.07)


SINGLES = {n[2:]: f for n, f in globals().items() if n.startswith("c_") and callable(f)}
FIXED_TAIL = set(TIERS) | {"stinger_fg_intro", "stinger_fg_outro", "sfx_orb_fly"}


def render_cue(name: str) -> np.ndarray:
    """The cue's raw mix (stereo array; mono cues are summed to one channel here)."""
    CUR[0] = name
    MONO[0] = name not in STEREO
    if name in SINGLES:
        y = SINGLES[name]()
    elif name in TIERS:
        y = bigwin(TIERS.index(name))
    elif name in TIER_LOOPS:
        y = bigwin_loop(TIER_LOOPS.index(name))
    elif name in PAPERS:
        y = paper(PAPERS.index(name))
    elif name in SCAT_OPT:
        k = SCAT_OPT.index(name)
        y = scatter_core(k, k)
    else:
        raise KeyError(name)
    y = st(y)
    if MONO[0]:
        m = 0.5 * (y[:, 0] + y[:, 1])
        y = np.stack([m, m], axis=1)
    MONO[0] = False
    return y


def to_mom_board(x: np.ndarray, target: float) -> np.ndarray:
    """Reel stops: the MEAN of full-band and phone-band momentary max on target (both matter on a board)."""
    x = st(x)
    for _ in range(3):
        a, b = loudness(x)[1], loudness(x, phone=True)[1]
        x = limit(x * gdb(target - 0.5 * (a + b)), CEIL, 0.004)
    return x


def board_m(x: np.ndarray) -> float:
    return 0.5 * (loudness(x)[1] + loudness(x, phone=True)[1])


def reach(name: str, x: np.ndarray, target: float, fit, metric) -> np.ndarray:
    """Level to target; a click whose peak hits the ceiling first gets its crest tamed (a 2 ms limiter on the
    whole mix), a step at a time, until the target fits under the ceiling. The crest used is logged."""
    y = fit(st(x), target)
    for crest in (20.0, 17.0, 14.0, 12.0):     # no lower: a click limited harder loses its attack
        if metric(y) >= target - 0.25:
            break
        y = fit(tame(st(x), crest), target)
        SELECT_LOG.setdefault(name, []).append(f"crest tamed to {crest:.0f} dB over RMS to reach {target:.1f}")
    return y


def to_amb(x: np.ndarray, target_i: float) -> np.ndarray:
    x = st(x)
    for _ in range(3):
        x = limit_loop(x * gdb(target_i - loudness(np.concatenate([x, x[: N(0.5)]]))[0]), CEIL)
    return x


def at_rate(y: np.ndarray, rate: float) -> np.ndarray:
    """What a Web Audio buffer source plays at playbackRate = rate: the samples resampled (pitch and length)."""
    return repitch(st(y), rate) if abs(rate - 1) > 1e-4 else st(y)


def level_cue(name: str, y: np.ndarray) -> np.ndarray:
    if name == "sfx_reel_stop":
        return reach(name, y, REEL_PLAYED - vol_db(name), to_mom_board, board_m)
    if name in AMB_NAMES:
        return to_amb(y, AMB_PLAYED_I - vol_db(name))
    if name in LOOPS:
        return reach(name, y, file_target(name), lambda z, t: to_mom_loop(z, t, CEIL),
                     lambda z: loudness(np.concatenate([z, z[: N(0.5)]]))[1])
    return reach(name, y, file_target(name), lambda z, t: to_mom(z, t, CEIL), lambda z: loudness(z)[1])


def build_sfx(only: set[str] | None = None) -> dict[str, np.ndarray]:
    sfx: dict[str, np.ndarray] = {}
    for name in ALL:
        if name in MUSIC_NAMES or (only and name not in only):
            continue
        sfx[name] = level_cue(name, render_cue(name))
        print(f"  {name}", flush=True)
    # groups levelled together: their ramps must hold as played
    for group in (TIERS, TIER_LOOPS, PAPERS, HITS, SCAT_OPT):
        if all(g in sfx for g in group):
            for metric in (1, 0):
                vals = [loudness(sfx[g])[metric] + vol_db(g) for g in group]
                if not all(b > a + 0.3 for a, b in zip(vals, vals[1:])):
                    print(f"  !! {group[0]}.. {'IM'[metric]} not rising: {[round(v, 2) for v in vals]}")
    _CACHE.clear()
    for name in list(sfx):
        if name in LOOPS:
            continue
        y = st(sfx[name])
        if name in FIXED_TAIL:
            sfx[name] = end_clean(y, 0.04 if name == "sfx_orb_fly" else 0.3)
            continue
        m0 = loudness(y)[1]
        y = trim_tail(y, -62.0, 0.03)
        y = end_clean(y, min(0.15, len(y) / SR * 0.18))    # a ringing tail fades out, it is not cut
        g = gdb(m0 - loudness(y)[1])
        sfx[name] = y * g if np.abs(y).max() * g <= gdb(CEIL) else limit(y * g, CEIL, 0.004)
    if "sfx_orb_fly" in sfx:
        assert len(sfx["sfx_orb_fly"]) == ORB_FLY_N, len(sfx["sfx_orb_fly"])
    return sfx


# ═══════════════════════════════════════════════════════════════════════════
#  music
# ═══════════════════════════════════════════════════════════════════════════
class Kit:
    def __init__(self):
        keep = CUR[0]
        CUR[0] = "_kit"
        sn = []
        for v in (3, 5, 7):
            sn += variants(unit(onset_trim(rec(f"v:Snare2-HitSN_v{v}_rr1_Sum", None, None, "snare hit (VSCO 2 CE)", ch="L", level=False), -40)), 2, 0.01)
        self.snare = Hits("snare", [shape(x, 0.0005, 0.15, N(0.5)) for x in sn], "snare hits (VSCO 2 CE)",
                          [f"v:Snare2-HitSN_v{v}_rr1_Sum" for v in (3, 5, 7)])
        self.brush = Hits("brush", variants(unit(onset_trim(rec("brush_sn", None, None, "brush snare", ch="L", level=False), -40)), 4, 0.02),
                          "brush snare (jannevse)", ["brush_sn"])
        self.hat = Hits("hat", variants(unit(onset_trim(rec("brush_hat", None, None, "brush hi-hat", ch="L", level=False), -40)), 4, 0.02),
                        "brush hi-hat (stomachache)", ["brush_hat"])
        bd = unit(onset_trim(rec("bassdrum", None, None, "concert bass drum", ch="L", level=False), -40))
        r0 = bd_ratio(bd)
        # muffled (its ring decays in ~0.15 s) so the band's drum reads as a thump, not a held F under C7 / D7
        self.bdrum = Hits("bdrum", [shape(decay(lp(repitch(bd[N(0.0005 * i):], r0 * (1 + 0.006 * (i - 1))), 900, 2), 0.09, 0.03),
                                          0.0005, 0.1, N(0.5)) for i in range(3)], "concert bass drum (VSCO 2), retuned to F2, muffled",
                          ["bassdrum"])
        rd = onset_trim(rec("ride", 0.0, 2.4, "ride cymbal", level=False), -40)
        self.ride = Hits("ride", [shape(unit(repitch(rd[N(0.0004 * i):], 1 + 0.006 * (i - 1.5))), 0.0005, 0.7) for i in range(4)],
                         "K Zildjian ride (pjcohen)", ["ride"])
        self.tenor = Hits("tenor", [shape(unit(onset_trim(rec(k, None, None, "tenor drum", ch="L", level=False), -40)), 0.0005, 0.2, N(0.6))
                                    for k in ("v:tenor_mf_1", "v:tenor_ff_1", "v:tenorH_ff_1")],
                          "tenor drums (VSCO 2 CE)", ["v:tenor_mf_1", "v:tenor_ff_1", "v:tenorH_ff_1"])
        self.crash_x = shape(unit(rec("crash", 0.0, 2.6, "crash cymbal", level=False)), 0.0005, 0.8)
        self.roll_x = unit(rec("roll", ROLL_FREE, 7.8, "snare roll", ch="L", level=False))
        CUR[0] = keep


def crash_at(s: "Score", stem, kit: Kit, bar, beat, v, gain_db, p=0.25):
    note_use("crash", None, None, "crash cymbal (VSCO 2)")
    s.put(stem, kit.crash_x * s.vel(v), s.t(bar, beat), gain_db, p)


def roll_at(s: "Score", stem, kit: Kit, bar, beat, beats, v0, v1, gain_db, p=0.1):
    note_use("roll", None, None, "snare roll (VSCO 2)")
    n = N(beats * s.beat)
    x = kit.roll_x[:n].copy()
    u = np.linspace(0, 1, n)
    x = x * (v0 + (v1 - v0) * u ** 1.5) * fade_in(n, 0.02) * fade_out(n, 0.03)
    s.put(stem, x, s.t(bar, beat), gain_db, p)


def watch_at(s: "Score", stem, bar, beat, which, gain_db, p=0.0, ratio=1.0):
    s.put(stem, tick(which, 0.06, ratio), s.t(bar, beat) + s.jit(), gain_db, p)


class LoopScore(Score):
    """Score whose early-jittered events at the loop's very start land just before its end (they wrap)."""

    def put(self, stem: str, sig, at: float, gain_db: float, p: float = 0.0, width_ms: float = 0.0):
        if at < 0:
            at += self.n / SR
        super().put(stem, sig, at, gain_db, p, width_ms)


def lowbrass(s: "Score", bassi: Inst, tb: Inst, bar, beat, root, beats, v, gain):
    """The band's "tuba": the contrabass on the written note, the trombone an octave over it (kept 47..58)."""
    s.play("bed", bassi, bar, beat, root, beats, v, gain, -0.05, rel=0.12, cents_spread=0.0, legato=0.8)
    r = root + 12
    while r > 58:
        r -= 12
    while r < 47:
        r += 12
    dur = max(0.05, beats * s.beat * 0.6)
    y = lp(tb.note(r, dur, 0.12, s.vel(v * 0.9)), 1400, 2)
    s.put("bed", y, s.t(bar, beat) + s.jit(), gain - 3.0, 0.1)


# ── bgm_base: "The Ringmaster's Waltz", D minor, 3/4, 150 bpm, 24 bars ──
# A: the bass falls D C# C B Bb A under the flute's F E Eb D (parallel tenths), the off-beat chords following it
MG_BARS = ["Dm", "A/C#", "F7/C", "Bo", "Gm/Bb", "A7", "Dm", "A7",
           "F", "Bb", "C7", "F", "Gm", "Bb", "E7", "A7",
           "Dm", "A/C#", "F7/C", "Bo", "Gm/Bb", "A7", "Dm", "A7"]
MG_CH = {"Dm": (38, (53, 57, 62)), "A/C#": (37, (57, 61, 64)), "F7/C": (36, (57, 63, 65)), "Bo": (35, (53, 57, 62)),
         "Gm/Bb": (34, (55, 58, 62)), "A7": (33, (55, 61, 64)), "F": (41, (57, 60, 65)), "Bb": (34, (58, 62, 65)),
         "C7": (36, (58, 64, 67)), "Gm": (43, (55, 58, 62)), "E7": (40, (56, 59, 62))}
# the A melody (flute; the pendulum: A4 swings back under F5 E5 Eb5 D5), (bar, beat, midi, beats)
MG_A = [(0, 0, 69, 1), (0, 1, 77, 1), (0, 2, 69, 1),
        (1, 0, 69, 1), (1, 1, 76, 1), (1, 2, 69, 1),
        (2, 0, 69, 1), (2, 1, 75, 1), (2, 2, 69, 1),
        (3, 0, 74, 3),
        (4, 0, 70, 1), (4, 1, 79, 1), (4, 2, 77, 1),
        (5, 0, 76, 1.5), (5, 1.5, 73, 0.5), (5, 2, 76, 1),
        (6, 0, 77, 1), (6, 1, 74, 1), (6, 2, 81, 1),
        (7, 0, 79, 2), (7, 2, 76, 1)]
# the B answer (muted trumpet, its own register) and the flute's long counter-notes above it
MG_B = [(8, 0, 60, 1), (8, 1, 65, 1), (8, 2, 69, 1),
        (9, 0, 62, 2), (9, 2, 65, 1),
        (10, 0, 64, 1), (10, 1, 67, 1), (10, 2, 64, 1),
        (11, 0, 65, 3),
        (12, 0, 67, 1), (12, 1, 62, 1), (12, 2, 67, 1),
        (13, 0, 65, 2), (13, 2, 62, 1),
        (14, 0, 68, 2), (14, 2, 64, 1),
        (15, 0, 61, 1), (15, 1, 64, 1), (15, 2, 67, 1)]
MG_B_FLUTE = [(8, 81), (9, 77), (10, 79), (11, 77), (12, 82), (13, 77), (14, 80), (15, 79)]
# A' ends turning back to the top: G5 E5 C#5 -> A4
MG_A2_END = [(23, 0, 79, 1), (23, 1, 76, 1), (23, 2, 73, 1)]
# the music box sprinkles in A' (bar, beat, midi)
MG_MBOX = [(19, 1, 86), (19, 1.5, 81), (19, 2, 77), (19, 2.5, 74),
           (21, 1, 85), (21, 1.5, 88), (21, 2, 91),
           (22, 2, 86), (22, 2.5, 89)]


def bgm_base() -> dict[str, np.ndarray]:
    CUR[0] = "bgm_base"
    kit = Kit()
    CUR[0] = "bgm_base"
    bassi, tb, pz, org, fl, tpm, glock_, mb, tbl = (inst("bass"), inst("tbn"), inst("pizz"), inst("organ"), inst("flute"),
                                                  inst("tpm"), inst("glock"), inst("mbox"), inst("tbell"))
    s = LoopScore("bgm_base", 150.0, 24, 0.5, 6.0, ["bed", "drums", "lead"], beats_per_bar=3)
    last = len(MG_BARS) - 1
    for bar, ch in enumerate(MG_BARS):
        root, pah = MG_CH[ch]
        sec_a = bar < 8 or bar >= 16
        # oom: the low brass and the concert bass drum on 1
        lowbrass(s, bassi, tb, bar, 0, root, 0.9, 0.8, -3.0)
        s.hit("drums", kit.bdrum, bar, 0, 0.45, -11.0)
        # pah-pah: cello pizzicato and the organ stop on 2 and 3 (beat 2 a touch early: the waltz's lilt)
        for beat in (1, 2):
            at = s.t(bar, beat) + (-0.012 if beat == 1 else 0.0)
            for k, m in enumerate(pah):
                s.put("bed", note("pizz", m, 0.25, 0.08, s.vel(0.62)), at + 0.01 * k + s.jit(), -11.0, -0.35 + 0.2 * k)
                s.put("bed", lp(org.note(m + 12, 0.2, 0.1, s.vel(0.55)), 3000, 2), at + 0.006 * k + s.jit(), -19.0, 0.3)
                if not sec_a:   # B: the band's upright piano joins the off-beats, an octave up
                    s.put("bed", note("piano", m + 12, 0.2, 0.15, s.vel(0.5)), at + 0.004 * k + s.jit(), -16.0, 0.2)
            s.hit("drums", kit.hat, bar, beat, 0.5 if beat == 1 else 0.42, -18.0, 0.3)
        # the pocket watch keeps the beat in A and A'
        if sec_a:
            for beat in range(3):
                watch_at(s, "drums", bar, beat, bar * 3 + beat, -16.0 if beat == 0 else -19.0, -0.25, 1.0 if beat == 0 else 0.92)
    # drums into B and back: a snare roll swelling, a crash on the downbeat, a tenor drum pickup into the wrap
    roll_at(s, "drums", kit, 7, 1, 2, 0.05, 0.5, -17.0)
    crash_at(s, "drums", kit, 8, 0, 0.5, -20.0)
    roll_at(s, "drums", kit, 15, 1, 2, 0.05, 0.45, -18.0)
    crash_at(s, "drums", kit, 16, 0, 0.45, -21.0)
    s.hit("drums", kit.tenor, last, 2, 0.45, -16.0, -0.2)
    s.hit("drums", kit.tenor, last, 2.5, 0.5, -16.0, -0.2)
    # lead A and A': the flute, a quiet glockenspiel an octave up on the long notes
    for sec_start, mel in ((0, MG_A), (16, [(b + 16, bt, m, d) for b, bt, m, d in MG_A if b < 7] + MG_A2_END)):
        for bar, bt, m, beats in mel:
            s.play("lead", fl, bar, bt, m, beats, 0.72 + (0.06 if beats >= 2 else 0), -4.0, 0.1, rel=0.2, width_ms=6.0,
                   legato=0.9, cents_spread=0.0)
            if beats >= 1 and (sec_start == 16 or beats >= 2):
                s.play("lead", glock_, bar, bt, m + 12, min(beats, 1.5), 0.4, -21.0 if sec_start == 0 else -18.0, -0.35,
                       rel=0.4, cents_spread=0.0)
    # bar 7 into B (the flute's last notes of A as written)
    # B: the muted trumpet answers, the flute holds long notes above
    for bar, bt, m, beats in MG_B:
        s.play("lead", tpm, bar, bt, m, beats, 0.74, -5.0, -0.12, rel=0.18, width_ms=7.0, legato=0.9, cents_spread=0.0)
    for bar, m in MG_B_FLUTE:
        s.play("lead", fl, bar, 0, m, 3, 0.55, -15.0, 0.3, rel=0.3, legato=0.95, cents_spread=0.0)
    # A': the music box sprinkles; a tubular bell on the D at bar 19
    for bar, bt, m in MG_MBOX:
        s.play("lead", mb, bar, bt, m, 0.5, 0.6, -14.0, 0.35, rel=0.5, cents_spread=0.0)
    s.play("lead", tbl, 19, 0, 74, 3, 0.55, -19.0, -0.2, rel=0.8, cents_spread=0.0)
    return s.render(1.2, 0.14, top=10000.0)


# ── bgm_feature: "The Assistant's Galop", F major, 2/4, 128 bpm, 32 bars ──
FG_BARS = (["F", "F", "C7", "C7", "F", "Bb", "C7", "F"] * 2 +
           ["Bb", "Bb", "F7", "F7", "F7", "F7", "Bb", "C7"] +
           ["F", "F", "C7", "C7", "F", "D7", "C7", "F"])
FG_CH = {"F": (41, (57, 60, 65)), "C7": (36, (58, 64, 67)), "Bb": (34, (58, 62, 65)), "F7": (41, (57, 63, 65)),
         "D7": (38, (54, 60, 62))}
FG_FIFTH = {"F": 36, "C7": 43, "Bb": 41, "F7": 36, "D7": 45}
FG_A = [(0, 0, 60, .5), (0, .5, 65, .5), (0, 1, 69, .5), (0, 1.5, 65, .5),
        (1, 0, 72, 1), (1, 1, 69, .5), (1, 1.5, 65, .5),
        (2, 0, 67, .5), (2, .5, 64, .5), (2, 1, 67, .5), (2, 1.5, 70, .5),
        (3, 0, 69, 1), (3, 1, 67, 1),
        (4, 0, 60, .5), (4, .5, 65, .5), (4, 1, 69, .5), (4, 1.5, 65, .5),
        (5, 0, 70, .5), (5, .5, 69, .5), (5, 1, 70, 1),
        (6, 0, 72, .5), (6, .5, 70, .5), (6, 1, 67, .5), (6, 1.5, 64, .5),
        (7, 0, 65, 1.5), (7, 1.5, 60, .5)]
FG_A2_END = [(15, 0, 65, 1), (15, 1, 69, .5), (15, 1.5, 67, .5)]
FG_B = [(16, 0, 62, 1), (16, 1, 65, 1), (17, 0, 70, 2), (18, 0, 69, 1), (18, 1, 67, 1), (19, 0, 63, 2),
        (20, 0, 65, 1), (20, 1, 69, 1), (21, 0, 72, 2), (22, 0, 70, 1), (22, 1, 65, 1), (23, 0, 67, 1), (23, 1, 64, 1)]
FG_C = [(24, 0, 60, .5), (24, .5, 65, .5), (24, 1, 69, .5), (24, 1.5, 72, .5),
        (25, 0, 69, .5), (25, .5, 72, .5), (25, 1, 72, 1),
        (26, 0, 70, .5), (26, .5, 67, .5), (26, 1, 64, .5), (26, 1.5, 67, .5),
        (27, 0, 72, 1), (27, 1, 70, 1),
        (28, 0, 69, .5), (28, .5, 65, .5), (28, 1, 69, .5), (28, 1.5, 72, .5),
        (29, 0, 66, 1), (29, 1, 69, 1),
        (30, 0, 67, 1), (30, 1, 64, 1),
        (31, 0, 65, .5), (31, 1.5, 60, .5)]
F_SCALE = (53, 55, 57, 58, 60, 62, 64, 65, 67, 69, 70, 72, 74, 76, 77)


def third_below(m: int, chord: str) -> int:
    """The harmony trumpet: a diatonic third under the tune, in F major, with F# for F over D7."""
    scale = sorted({x + 1 if (chord == "D7" and x % 12 == 5) else x for x in F_SCALE})
    below = [x for x in scale if x < m]
    return below[-2] if len(below) >= 2 else m - 4


def bgm_feature() -> dict[str, np.ndarray]:
    CUR[0] = "bgm_feature"
    kit = Kit()
    CUR[0] = "bgm_feature"
    bassi, tb, pz, org, fl, tp, tpm, glock_, tbl = (inst("bass"), inst("tbn"), inst("pizz"), inst("organ"), inst("flute"),
                                                  inst("tp"), inst("tpm"), inst("glock"), inst("tbell"))
    s = LoopScore("bgm_feature", 128.0, 32, 0.5, 4.0, ["bed", "drums", "lead"], beats_per_bar=2)
    last = len(FG_BARS) - 1
    for bar, ch in enumerate(FG_BARS):
        root, pah = FG_CH[ch]
        trio = 16 <= bar < 24
        # oom-pah: the low brass on the beats (root, fifth), cello and organ on the off-beats
        lowbrass(s, bassi, tb, bar, 0, root, 0.45, 0.82, -3.0)
        lowbrass(s, bassi, tb, bar, 1, FG_FIFTH[ch], 0.45, 0.74, -4.0)
        for off in (0.5, 1.5):
            if bar == last and off == 1.5:
                continue
            at = s.t(bar, off)
            for k, m in enumerate(pah):
                s.put("bed", note("pizz", m, 0.2, 0.06, s.vel(0.6)), at + 0.008 * k + s.jit(), -11.5, -0.35 + 0.2 * k)
                s.put("bed", lp(org.note(m + 12, 0.16, 0.08, s.vel(0.5)), 3200, 2), at + 0.005 * k + s.jit(), -19.5, 0.3)
            s.hit("drums", kit.snare, bar, off, 0.4 if trio else 0.48, -19.0, 0.05)
        # the march: bass drum on both beats, a crash with it every four bars, snare drags
        for beat in (0, 1):
            if bar == last and beat == 1:
                continue
            s.hit("drums", kit.bdrum, bar, beat, 0.6 if beat == 0 else 0.48, -9.0)
        if bar % 4 == 0:
            crash_at(s, "drums", kit, bar, 0, 0.5 if bar in (0, 8, 24) else 0.35, -19.0)
        if bar % 2 == 1 and not trio and bar != last:
            for b16 in (1.25, 1.75):
                s.hit("drums", kit.snare, bar, b16, 0.3, -22.0, 0.05)
        if bar >= 24 and bar != last:
            for b16 in (0.25, 0.75, 1.25, 1.75):
                s.hit("drums", kit.snare, bar, b16, 0.28, -23.0, 0.05)
        if bar in (0, 8, 16, 24):
            s.put("bed", timp_to(root + 12 if root < 40 else root, 1.2), s.t(bar, 0), -13.0, -0.1)
    for b in (7, 15, 23):
        roll_at(s, "drums", kit, b, 1, 1, 0.05, 0.5, -18.0)
    # the drum break into the wrap: a snare roll through the last bar's second half, the tenor drum on its and
    note_use("roll", None, None, "snare roll (VSCO 2)")
    n_r = s.n - N(s.t(last, 0.5))
    xr = kit.roll_x[:n_r].copy() * (0.1 + 0.6 * np.linspace(0, 1, n_r) ** 1.5) * fade_in(n_r, 0.02) * fade_out(n_r, 0.004)
    s.put("drums", xr, s.t(last, 0.5), -16.0, 0.1)
    s.hit("drums", kit.tenor, last, 1.5, 0.5, -15.0, -0.2)
    # lead A: open trumpet; A': the same with the flute an octave up and the glockenspiel two
    for start, dbl in ((0, False), (8, True)):
        mel = [(b + start, bt, m, d) for b, bt, m, d in FG_A if not (start == 8 and b == 7)]
        if start == 8:
            mel += FG_A2_END
        for bar, bt, m, beats in mel:
            s.play("lead", tp, bar, bt, m, beats, 0.8, -4.0, 0.12, rel=0.1, width_ms=6.0, legato=0.8, cents_spread=0.0)
            if dbl:
                s.play("lead", fl, bar, bt, m + 12, beats, 0.6, -12.0, -0.3, rel=0.12, legato=0.8, cents_spread=0.0)
                s.play("lead", glock_, bar, bt, m + 24, min(beats, 1.0), 0.45, -17.0, 0.35, rel=0.4, cents_spread=0.0)
    # B: the Bb trio on the muted trumpet, the flute above, trombone smears
    for bar, bt, m, beats in FG_B:
        s.play("lead", tpm, bar, bt, m, beats, 0.76, -5.0, -0.1, rel=0.2, width_ms=7.0, legato=0.95, cents_spread=0.0)
    for bar, m in ((16, 77), (17, 74), (18, 75), (19, 77), (20, 81), (21, 79), (22, 77), (23, 76)):
        s.play("lead", fl, bar, 0, m, 2, 0.5, -16.0, 0.3, rel=0.3, legato=0.95, cents_spread=0.0)
    for bar, (m0, m1) in ((17, (48, 53)), (19, (51, 55)), (21, (50, 55))):
        y = lp(tb.slide(m0, m1, 0.42, 0.15, 0.8, 0.8, 0.04), 3000, 2)
        note_use("tbn", None, None, "trombone smear (bent)")
        s.put("lead", y, s.t(bar, 1.0) + s.jit(), -8.0, -0.25)
    # C: the shout, the tune with a harmony trumpet a third under, glockenspiel doubling
    for bar, bt, m, beats in FG_C:
        s.play("lead", tp, bar, bt, m, beats, 0.86, -3.5, 0.15, rel=0.1, width_ms=6.0, legato=0.8, cents_spread=0.0)
        if bar != last:
            s.play("lead", tp, bar, bt, third_below(m, FG_BARS[bar]), beats, 0.74, -9.0, -0.2, rel=0.1, width_ms=8.0,
                   legato=0.8, cents_spread=0.0)
            s.play("lead", glock_, bar, bt, m + 24, min(beats, 1.0), 0.45, -18.0, 0.35, rel=0.4, cents_spread=0.0)
    s.play("lead", tbl, 24, 0, 77, 2, 0.55, -18.0, -0.2, rel=0.8, cents_spread=0.0)
    return s.render(1.0, 0.12, top=12000.0)


MUSIC = {"bgm_base": (bgm_base, 28.8, 150.0, 3), "bgm_feature": (bgm_feature, 30.0, 128.0, 2)}
STEM_TRIM = {("bgm_base", "bed"): 0.0, ("bgm_base", "drums"): 14.0, ("bgm_base", "lead"): -4.0,
             ("bgm_feature", "bed"): 0.0, ("bgm_feature", "drums"): 8.5, ("bgm_feature", "lead"): 1.5}


def render_music(name: str) -> tuple[np.ndarray, dict[str, float]]:
    """The score's stems summed with their trims and one gain to -20 LUFS (a loop: measured across its wrap)."""
    stems = MUSIC[name][0]()
    n = N(MUSIC[name][1])
    assert all(len(v) == n for v in stems.values()), (name, [len(v) for v in stems.values()], n)
    assert n % 441 == 0, n
    bal = {}
    full = np.zeros((n, 2))
    for s_, y in stems.items():
        y = st(y).astype(np.float64) * gdb(STEM_TRIM.get((name, s_), 0.0))
        bal[s_] = loudness(np.concatenate([y, y[: N(0.5)]]))[0]
        full += y
    del stems
    g = gdb(MUSIC_LUFS - loudness(np.concatenate([full, full[: N(0.5)]]))[0])
    full *= g
    bal = {k: round(v + 20 * np.log10(g), 2) for k, v in bal.items()}
    tp = true_peak(np.concatenate([full[-N(0.1):], full, full[: N(0.1)]]))
    if tp > -2.6:
        full = limit_loop(full, -3.2)
        full *= gdb(MUSIC_LUFS - loudness(np.concatenate([full, full[: N(0.5)]]))[0])
        log_pick(f"{name}: limited (true peak was {tp:.2f})")
    return full, bal


def wrap_check(w: np.ndarray, bpm: float, bpb: int) -> dict:
    """The loop's wrap against its own bar lines (left channel, as written): the 20 ms level step across the wrap vs
    the same step at every interior bar line, and the last eighth's level vs the median beat."""
    x = st(w)[:, 0]
    beat = int(round(60 / bpm * OUT_SR))
    k = OUT_SR // 50

    def db(a):
        return 20 * np.log10(np.sqrt(np.mean(a ** 2)) + 1e-9)
    inner = [abs(db(x[b: b + k]) - db(x[b - k: b])) for b in range(bpb * beat, len(x) - k, bpb * beat)]
    beats = [db(x[i * beat: (i + 1) * beat]) for i in range(len(x) // beat)]
    return {"wrap_step_db": round(float(abs(db(x[:k]) - db(x[-k:]))), 2),
            "interior_bar_step_db_median": round(float(np.median(inner)), 2), "interior_bar_step_db_max": round(float(max(inner)), 2),
            "last_eighth_vs_median_beat_db": round(float(db(x[-beat // 2:]) - np.median(beats)), 2)}


# ═══════════════════════════════════════════════════════════════════════════
#  output: 32 kHz 16-bit WAV (mono or stereo), measured as written
# ═══════════════════════════════════════════════════════════════════════════
def to32(y44: np.ndarray, loop: bool) -> np.ndarray:
    y = st(y44)
    if loop:
        assert len(y) % 441 == 0, len(y)
        return fft_resample(y, len(y) * 320 // 441, axis=0)   # periodic: the seam stays a seam
    return resample_poly(y, 320, 441, axis=0)


def q16(y: np.ndarray, stereo: bool) -> np.ndarray:
    y = st(y)
    if not stereo:
        y = y[:, 0]
    return np.int16(np.round(np.clip(y, -1, 1) * 32767))


def read32(p: Path, stereo: bool) -> np.ndarray:
    sr, d = wavfile.read(p)
    assert sr == OUT_SR and d.dtype == np.int16 and d.ndim == (2 if stereo else 1), (p, sr, d.dtype, d.shape)
    return st(d.astype(np.float64) / 32767)


def tp_written(y32: np.ndarray, loop: bool) -> float:
    if loop:
        k = OUT_SR // 10
        return true_peak(np.concatenate([y32[-k:], y32, y32[:k]]))
    return true_peak(y32)


def emit(name: str, y44: np.ndarray) -> tuple[np.ndarray, float]:
    """Resample to 32 kHz, write; if the written true peak (or the decoded one) is over TP_MAX, lower the gain and
    write again. Returns the written samples (as stereo, mono duplicated) and the trim."""
    loop, stereo = name in LOOPS, name in STEREO
    dst = OUT / rel_path(name)
    dst.parent.mkdir(parents=True, exist_ok=True)
    y = to32(y44, loop)
    trim = 0.0
    for _ in range(5):
        wavfile.write(dst, OUT_SR, q16(y, stereo))
        w = read32(dst, stereo)
        tp = max(tp_written(w, loop), true_peak(decode_file(dst)))
        if tp <= TP_MAX:
            return w, trim
        y = y * gdb(TP_MAX - 0.1 - tp)
        trim += TP_MAX - 0.1 - tp
    raise AssertionError(f"{name}: true peak {tp:.2f} dBTP after 5 passes")


def up44(w: np.ndarray, loop: bool) -> np.ndarray:
    if loop:
        return fft_resample(w, len(w) * 441 // 320, axis=0)
    return resample_poly(w, 441, 320, axis=0)


def browser_decode(w: np.ndarray, rate: int) -> np.ndarray:
    """What decodeAudioData hands a 44.1 / 48 kHz context: the 32 kHz file resampled as a whole, NOT circularly
    (zeros beyond both ends) - the seam the buffer source then loops over."""
    up, down = (441, 320) if rate == 44100 else (3, 2)
    return resample_poly(st(w), up, down, axis=0)


def measure_written(w: np.ndarray, name: str) -> dict:
    loop = name in LOOPS
    y = up44(w, loop)
    if loop:
        y = np.concatenate([y, y[: N(0.5)]])
    m = measure(y)
    m["seconds"] = round(len(w) / OUT_SR, 4)
    m["samples_32k"] = len(w)
    m["channels"] = 2 if name in STEREO else 1
    m["true_peak_dbtp"] = round(tp_written(w, loop), 2)
    m["volume_in_game"] = vol(name)
    m["played_lufs_m_max"] = round(m["lufs_m_max"] + vol_db(name), 2)
    m["played_lufs_i"] = round(m["lufs_i"] + vol_db(name), 2)
    m["played_target"] = round(played_target(name), 2) if name not in MUSIC_NAMES + AMB_NAMES + ("sfx_reel_stop",) else None
    if loop:
        m["seam_ratio_written"] = round(seam_ratio(w), 3)
        m["seam_level_jump_db"] = round(seam_level_jump_32(w), 2)
        inner = interior_steps(w, name)
        m["interior_step_grid_s"] = round(LOOP_GRID.get(name, 0.1), 4)
        m["interior_step_db_median"] = round(float(np.median(inner)), 2)
        m["interior_step_db_max"] = round(float(max(inner)), 2)
        for r in (44100, 48000):
            d = browser_decode(w, r)
            m[f"seam_ratio_decoded_{r // 1000}k"] = round(seam_ratio(d), 3)
            m[f"seam_level_jump_decoded_{r // 1000}k_db"] = round(seam_level_jump_at(d, r), 2)
    return m


# the beat grid of each loop (s): the wrap of a rhythmic loop lands on a beat, so its 20 ms level step is compared
# with the same step at every other beat; loops without a beat are compared at every 100 ms
LOOP_GRID = {"sfx_scatter_tease": TEASE_S / 8, "sfx_mult_count": MULT_COUNT_S / 6, "bgm_base": 0.4, "bgm_feature": 60 / 128.0,
             **{f"sfx_bigwin_{k}_loop": LOOP_S / 16 for k in range(1, 6)}}


def interior_steps(x: np.ndarray, name: str, rate: int = OUT_SR, ms: float = 20.0) -> list[float]:
    y = st(x)[:, 0]
    k = int(rate * ms / 1000)
    grid = LOOP_GRID.get(name, 0.1)
    out = []
    t = grid
    while t < len(y) / rate - grid / 2:
        b = int(round(t * rate))
        a_ = np.sqrt(np.mean(y[b - k: b] ** 2)) + 1e-9
        c_ = np.sqrt(np.mean(y[b: b + k] ** 2)) + 1e-9
        out.append(float(abs(20 * np.log10(c_ / a_))))
        t += grid
    return out


def seam_level_jump_32(x: np.ndarray, ms: float = 20.0) -> float:
    return seam_level_jump_at(x, OUT_SR, ms)


def seam_level_jump_at(x: np.ndarray, rate: int, ms: float = 20.0) -> float:
    k = int(rate * ms / 1000)
    a = np.sqrt(np.mean(st(x)[-k:, 0] ** 2)) + 1e-9
    b = np.sqrt(np.mean(st(x)[:k, 0] ** 2)) + 1e-9
    return float(abs(20 * np.log10(b / a)))


OLD_ALIAS = {"bgm_base": "hypno/bgm_circus_base.wav", "bgm_feature": "hypno/bgm_circus_feature.wav",
             "amb_plaza": "hypno/amb_circus_plaza.wav", "amb_night": "hypno/amb_circus_stage.wav",
             "sfx_gaze_charge": "hypno/sfx_hypno_charge.wav", "sfx_gaze_beam": "hypno/sfx_hypno_spiral.wav",
             "sfx_crumble": "hypno/sfx_paper_burst.wav", "vo_gasp": "medusa/vo_medusa_gasp.wav",
             "vo_laugh": "medusa/vo_medusa_laugh.wav", "vo_annoyed": "medusa/vo_medusa_annoyed.wav"}


def old_file(name: str) -> Path | None:
    if name in OLD_ALIAS:
        return OLD / OLD_ALIAS[name]
    if name in PAPERS:
        return OLD / f"hypno/{name}.wav"
    if name in SCAT_OPT:
        return OLD / "medusa/sfx_scatter_land.wav"
    p = OLD / f"medusa/{name}.wav"
    return p if p.exists() else None


def old_measure(name: str) -> dict | None:
    p = old_file(name)
    if p is None or not p.exists():
        return None
    dec = decode_file(p)
    try:
        sr, d = wavfile.read(p) if p.suffix == ".wav" else (None, None)
    except Exception:
        sr, d = None, None
    loop = name in LOOPS
    i_, m_ = loudness(np.concatenate([dec, dec[: N(0.5)]]) if loop else dec)
    o = {"file": str(p.relative_to(OLD)), "seconds": round(len(dec) / SR, 3),
         "format": (f"{sr} Hz {'mono' if d.ndim == 1 else 'stereo'} {d.dtype}" if sr else p.suffix),
         "lufs_i": round(i_, 2), "lufs_m_max": round(m_, 2), "true_peak_dbtp": round(true_peak(dec), 2),
         "bytes": p.stat().st_size, "played_lufs_m_max": round(m_ + vol_db(name), 2),
         "played_lufs_i": round(i_ + vol_db(name), 2)}
    if name.startswith("vo_"):
        o["note"] = "never played (playMedusa breaks)"
    if name in SCAT_OPT:
        o["note"] = "the one old Scatter file"
    return o


# ═══════════════════════════════════════════════════════════════════════════
#  ladders, stacks, preview
# ═══════════════════════════════════════════════════════════════════════════
def ladder_rows(dec: dict[str, np.ndarray]) -> dict:
    """Each ladder as played: file x volume at its primary call site, re-pitched by its rate where the code does."""
    out = {}

    def row(y, label):
        i_, m_ = loudness(y)
        _, pm = loudness(y, phone=True)
        return {"step": label, "lufs_i": round(i_, 2), "lufs_m_max": round(m_, 2), "lufs_m_phone": round(pm, 2),
                "centroid_left_hz": round(centroid_l(y)), "seconds": round(len(y) / SR, 3)}
    rs = CUES["sfx_reel_stop"][3]
    out["reel_stop (columns 1..6, x1.0, rates 0.96..1.05)"] = [row(at_rate(dec["sfx_reel_stop"], r), f"col {j + 1} rate {r}")
                                                             for j, r in enumerate(rs)]
    out["scatter_land (Scatter 1..5, x1.0, rates 1..1.26)"] = [row(at_rate(dec["sfx_scatter_land"], r), f"{j + 1} rate {r}")
                                                             for j, r in enumerate(CUES["sfx_scatter_land"][3])]
    if all(n in dec for n in SCAT_OPT):
        out["optional sfx_scatter_land_1..5 (x1.0, rate 1)"] = [row(dec[n], n) for n in SCAT_OPT]
    out["watch hits s / m / l (x1.0)"] = [row(dec[n], n) for n in HITS]
    out["watch hits s / m / l in turbo (x1.0, rate 1.25)"] = [row(at_rate(dec[n], 1.25), n + " @1.25") for n in HITS]
    out["paper 1..5 (tumble chain, x0.7)"] = [row(dec[n] * 0.7, n) for n in PAPERS]
    out["big-win tiers 1..5 (x1.0)"] = [row(dec[n], n) for n in TIERS]
    out["big-win loops 1..5 (x0.45)"] = [row(np.concatenate([dec[n], dec[n][: N(0.5)]]) * 0.45, n) for n in TIER_LOOPS]
    return out


def music_at(dec, name, start_s, n):
    y = dec[name]
    a = N(start_s) % len(y)
    reps = int(np.ceil((a + n) / len(y))) + 1
    return np.concatenate([y] * reps)[a: a + n]


def put(buf, y, at, g=1.0):
    a = N(at)
    b = min(len(buf), a + len(y))
    if b > a:
        buf[a:b] += g * st(y)[: b - a]


def peak_db(x):
    return float(20 * np.log10(np.abs(x).max() + 1e-12))


def stacks(dec: dict[str, np.ndarray]) -> list[dict]:
    """What plays together, against the master's DynamicsCompressor (threshold -3 dBFS, 16:1) and 0 dBFS. All
    sliders at 100 %, ducking ignored (it only lowers the music), so these are upper bounds."""
    r = np.random.default_rng([rec_common.SEED, 7])
    rows = []
    # 1. spin + six reel stops over either bed, 120 random placements
    for bed in MUSIC_NAMES:
        pk, over3, over0 = [], 0, 0
        for _ in range(120):
            n = N(2.2)
            buf = music_at(dec, bed, float(r.uniform(0, 28.0)), n).copy()
            put(buf, dec["sfx_spin"], 0.0)
            t = float(r.uniform(0.25, 0.45))
            for j, rate in enumerate(CUES["sfx_reel_stop"][3]):
                put(buf, at_rate(dec["sfx_reel_stop"], rate), t)
                t += float(r.uniform(0.06, 0.14))
            p = peak_db(buf)
            pk.append(p)
            over3 += p > -3.0
            over0 += p > 0.0
        rows.append({"stack": f"spin + six reel stops (rates) over {bed}, 120 placements", "peak_dbfs_max": round(max(pk), 2),
                     "peak_dbfs_median": round(float(np.median(pk)), 2), "share_over_-3dBFS": round(over3 / 120, 3),
                     "share_over_0dBFS": round(over0 / 120, 3)})
    # 2. a mass throw: six watches x100+ 90 ms apart (beam x0.75 320 ms before each hit; CUE_CAP 2 on the hit),
    #    the mass shock's paper burst x0.7, a tumble chain-5 paper x0.7, over the free game's bed
    n = N(2.6)
    buf = music_at(dec, "bgm_feature", 3.0, n).copy()
    hits = []
    for j in range(6):
        put(buf, dec["sfx_gaze_beam"] * 0.75, 0.05 + 0.09 * j)
        hits.append(0.37 + 0.09 * j)
    for j, t in enumerate(hits):
        y = st(dec["sfx_orb_hit_l"]).copy()
        if j + 2 < len(hits):   # CUE_CAP 2: this copy fades 40 ms after the copy two later starts
            cut = N(hits[j + 2] - t)
            y[cut: cut + N(0.04)] *= np.linspace(1, 0, len(y[cut: cut + N(0.04)]))[:, None]
            y[cut + N(0.04):] = 0
        put(buf, y, t)
    put(buf, dec["sfx_crumble"] * 0.7, 0.11)
    put(buf, dec["sfx_paper_5"] * 0.7, 0.2)
    rows.append({"stack": "mass throw: 6 x sfx_orb_hit_l (cap 2) + 6 beams x0.75 + crumble x0.7 + paper_5 x0.7 over bgm_feature",
                 "peak_dbfs_max": round(peak_db(buf), 2), "true_peak_dbtp": round(true_peak(buf), 2),
                 "lufs_m_max": round(loudness(buf)[1], 2), "_buf": buf})
    # 3. the free game's end: outro stinger + tier k + its loop x0.45, over the free game's bed
    for k, t in enumerate(TIERS):
        n = N(4.2)
        buf = music_at(dec, "bgm_feature", 10.0, n).copy()
        put(buf, dec["stinger_fg_outro"], 0.0)
        put(buf, dec[t], 0.0)
        lp_ = np.concatenate([dec[TIER_LOOPS[k]]] * 2)
        put(buf, lp_ * 0.45, 0.0)
        rows.append({"stack": f"FG end: stinger_fg_outro + {t} + {TIER_LOOPS[k]} x0.45 over bgm_feature",
                     "peak_dbfs_max": round(peak_db(buf), 2), "true_peak_dbtp": round(true_peak(buf), 2),
                     "lufs_m_max": round(loudness(buf)[1], 2), "_buf": buf})
    return rows


def climb(dec: dict[str, np.ndarray], turbo: bool = False) -> dict:
    """setWin to MAX: tier 1 and loop 1 x0.45 at 0, tier k at 3.0 (k-1) + 0.25 s (2.1 s steps in turbo), none stopped,
    over the base bed; the momentary max in each tier's window, and the overlap of each tier's tail with the next."""
    step = 3.0 * (0.7 if turbo else 1.0)
    swap = 0.25 * (0.7 if turbo else 1.0)
    starts = [0.0] + [step * k + swap for k in range(1, 5)]
    n = N(starts[-1] + 5.0)
    loop1 = np.concatenate([dec["sfx_bigwin_1_loop"]] * int(np.ceil(n / len(dec["sfx_bigwin_1_loop"]) + 1)))[:n] * 0.45
    fx = np.zeros((n, 2))
    fx += loop1
    for k, t in enumerate(TIERS):
        put(fx, dec[t], starts[k])
    full = fx + music_at(dec, "bgm_base", 0.0, n)
    win = []
    for k in range(5):
        a, b = N(starts[k]), N(starts[k] + (step if k < 4 else 5.0))
        win.append({"tier": k + 1, "at_s": round(starts[k], 2), "fx_lufs_m_max": round(loudness(fx[a:b])[1], 2),
                    "with_music_lufs_m_max": round(loudness(full[a:b])[1], 2)})
    overlap = []
    for k in range(4):
        tail_s = len(dec[TIERS[k]]) / SR - (starts[k + 1] - starts[k])
        if tail_s > 0:
            seg = st(dec[TIERS[k]])[N(starts[k + 1] - starts[k]):]
            tail_db = 20 * np.log10(np.sqrt(np.mean(seg[:, 0] ** 2)) + 1e-9)
        else:
            tail_db = None
        overlap.append({"tier": k + 1, "rings_into_next_s": round(max(0.0, tail_s), 2),
                        "tail_rms_left_db": None if tail_db is None else round(float(tail_db), 1)})
    return {"turbo": turbo, "windows": win, "overlap": overlap, "peak_dbfs_max": round(peak_db(full), 2), "_buf": full}


def build_preview(dec: dict[str, np.ndarray], stack_rows: list[dict], climbs: list[dict]) -> None:
    """Every file at the volume the game plays it (0.6 s apart), then the gestures at their real rates, the stacks,
    the climbs, both music loops across their wrap and both ambiences."""
    segs = []
    for name in ALL:
        if name in MUSIC_NAMES:
            continue
        y = st(dec[name]) * vol(name)
        tag = ""
        if name in LOOPS:
            y = np.concatenate([y] * (2 if len(y) > N(3.0) else 4 if len(y) > N(1.0) else 8))
            tag = " (looped)"
        if name in AMB_NAMES:
            y = y[: N(8.0)] * fade_out(N(8.0), 1.0)[:, None]
            tag = " (first 8 s, at the bus's 0.32)"
        segs.append((y, f"{rel_path(name)} x{vol(name)}{tag}" + ("  [OPTIONAL]" if name in OPTIONAL else "")))
    n = N(2.0)
    buf = np.zeros((n, 2))
    put(buf, dec["sfx_spin"], 0.0)
    for j, rate in enumerate(CUES["sfx_reel_stop"][3]):
        put(buf, at_rate(dec["sfx_reel_stop"], rate), 0.35 + 0.1 * j)
    segs.append((buf, "GESTURE spin, then six reel stops 0.1 s apart at the code's rates 0.96..1.05"))
    buf = np.zeros((N(2.5) + len(dec["sfx_scatter_trigger"]), 2))
    for j, rate in enumerate(CUES["sfx_scatter_land"][3]):
        put(buf, at_rate(dec["sfx_scatter_land"], rate), 0.5 * j)
    put(buf, dec["sfx_scatter_trigger"], 2.5)
    segs.append((buf, "GESTURE Scatter 1..5 (rates 1..1.26) 0.5 s apart, the trigger after"))
    if all(k in dec for k in SCAT_OPT):
        buf = np.zeros((N(3.4), 2))
        for j, k in enumerate(SCAT_OPT):
            put(buf, dec[k], 0.5 * j)
        segs.append((buf, "GESTURE optional sfx_scatter_land_1..5 (rate 1) 0.5 s apart  [OPTIONAL]"))
    buf = np.zeros((N(3.0), 2))
    for j, k in enumerate(PAPERS):
        put(buf, dec[k] * 0.7, 0.5 * j)
    segs.append((buf, "GESTURE tumble chain: paper 1..5 x0.7, 0.5 s apart"))
    buf = np.zeros((N(4.6), 2))
    for j, k in enumerate(HITS):
        put(buf, dec["sfx_gaze_beam"] * 0.75, 0.7 * j)
        put(buf, dec[k], 0.7 * j + 0.32)
    for j, k in enumerate(HITS):
        put(buf, at_rate(dec["sfx_gaze_beam"], 1.5) * 0.75, 2.3 + 0.7 * j)
        put(buf, at_rate(dec[k], 1.25), 2.3 + 0.7 * j + 0.19)
    segs.append((buf, "GESTURE beam + watch hit s / m / l, then the same in turbo (beam x1.5, hit x1.25)"))
    buf = np.zeros((N(2.4), 2))
    put(buf, dec["sfx_gaze_charge"] * 0.8, 0.0)
    for j in range(3):
        put(buf, dec["sfx_gaze_beam"] * 0.75, 0.45 + 0.25 * j)
    for j in range(3):
        put(buf, dec["sfx_orb_crack" if j % 2 == 0 else "sfx_orb_crack_2"] * 0.85, 1.3 + 0.3 * j)
    segs.append((buf, "GESTURE a wasted throw: gaze, three beams, the watches crack (crack / crack_2 x0.85)"))
    for r_ in stack_rows:
        if "_buf" in r_:
            segs.append((r_["_buf"], f"STACK {r_['stack']}"))
    for c in climbs:
        segs.append((c["_buf"], f"CLIMB setWin BIG..MAX over bgm_base{' (turbo)' if c['turbo'] else ''}: tier 1 + loop 1 x0.45, then each tier as reached"))
    for name in MUSIC_NAMES:
        y = dec[name]
        span = np.concatenate([y[-N(12.0):], y[: N(12.0)]])
        segs.append((span * (fade_in(len(span), 1.0) * fade_out(len(span), 1.5))[:, None],
                     f"MUSIC {rel_path(name)}: its last 12 s into its first 12 s (the wrap at 12.0 s)"))
    total = sum(len(y) for y, _ in segs) + N(0.6) * (len(segs) + 1)
    out = np.zeros((total, 2))
    t = 0.6
    sheet = []
    for y, label in segs:
        put(out, y, t)
        sheet.append(f"{t:8.2f}  {len(y) / SR:6.2f}s  {label}")
        t += len(y) / SR + 0.6
    out = out[: N(t)]
    tp = true_peak(out)
    if tp > -1.0:
        out *= gdb(-1.0 - tp)
    write_audio(PREVIEW, out, "160k")
    head = ["Hypno Monkey - recorded sound set, audition reel 2026-12-09",
            "Built by wp-hypno/apps/HypnoMonkey/design/audio-1209/tools/build_hypno_rec.py. Every file at the volume Sound.svelte plays",
            "it (its primary call site), 0.6 s apart; then the runtime gestures at the code's playback rates, the stacks, the big-win",
            "climb, and both music loops across their wrap. [OPTIONAL] = not heard until the frontend wires it.",
            f"Whole reel lowered {max(0.0, tp + 1.0):.2f} dB so its true peak is -1 dBTP." if tp > -1.0 else "",
            "Column 1: start (s); column 2: length.", f"Length {t:.1f} s.", ""]
    (GAME / "preview_1209.txt").write_text("\n".join(head + sheet) + "\n")


# ═══════════════════════════════════════════════════════════════════════════
#  provenance, licence, tables
# ═══════════════════════════════════════════════════════════════════════════
def overlap_with(info: dict) -> dict:
    """The recordings this set shares with Static Shift's and Pickle Panic's rec-1206 builds, and the exact cut
    stretches (source, from, to) shared."""
    mine = {s["source"] for d in info.values() for s in d["sources"]}
    mine_cuts = {(s["source"], s["from_s"], s["to_s"]) for d in info.values() for s in d["sources"] if s["from_s"] is not None}
    out = {"recordings_used_here": len(mine)}
    for game, p in OTHER_SOURCES.items():
        if not p.exists():
            out[game] = {"note": "sources.json not found"}
            continue
        other = json.loads(p.read_text())["files"]
        theirs = {s["source"] for v in other.values() for s in v["sources"]}
        cuts = {(s["source"], s["from_s"], s["to_s"]) for v in other.values() for s in v["sources"] if s["from_s"] is not None}
        out[game] = {"recordings_shared": len(mine & theirs), "cut_stretches_shared": len(mine_cuts & cuts),
                     "shared_cuts": sorted(f"{a.split('/')[-1]} {b}-{c}" for a, b, c in mine_cuts & cuts)}
    out["recordings_only_here"] = sorted(x.split("/")[-1] for x in mine - set().union(
        *[{s["source"] for v in json.loads(p.read_text())["files"].values() for s in v["sources"]} for p in OTHER_SOURCES.values() if p.exists()]))
    return out


def write_licence(info: dict, sweep: dict) -> None:
    by_src: dict[str, list[str]] = {}
    for out_, d in info.items():
        for s in d["sources"]:
            by_src.setdefault(s["source"], [])
            if out_ not in by_src[s["source"]]:
                by_src[s["source"]].append(out_)
    n_main = sum(1 for n in info if n not in OPTIONAL)
    lines = ["# Hypno Monkey 音效授權（錄音版，2026-12-09）", "",
             "產生：`wp-hypno/apps/HypnoMonkey/design/audio-1209/tools/build_hypno_rec.py`（共用 `rec_common.py`，是 Static Shift／Pickle Panic 那份的複本；這份檔案每次建置重寫）。",
             f"輸出：`design/audio-1209/out/`（{n_main} 檔，一個播放中的音效一個檔，檔名＝Sound.svelte 的 playCue 名稱）＋ `out/optional/`（{len(info) - n_main} 檔：三個角色聲音改成的樂器呼喊、五檔版的散付階梯；前端接上才會響）。"
             "**還沒放進遊戲**。每個檔用了哪些錄音、哪一段、量測值：`sources.json`；前端要改的：`對照表_1209.md`。", "",
             "## 做法", "",
             "- 每個音效、兩條音樂、兩條環境聲都用下面的錄音做：剪接、移調（重新取樣，含滑音、音樂盒梳片加速、上發條和發條鬆掉用的變速播放）、疊層、等化、音量包絡、聲像、限幅。",
             "- **沒有合成的聲音層**（沒有正弦、方波、噪聲當聲音）。`sources.json` 的 `synthesized_layers` 是空的。",
             "- 唯一程式產生的東西是房間殘響的脈衝響應（指數衰減的雜訊），是效果器不是聲音層。",
             "- 音樂盒單音（folkman）每個錄音在起音後 0.24–0.64 秒有一聲機構的喀噠（下一根針或制音），音還在響：那 50 ms 用同一個音早幾個整數週期的波形蓋過去（交叉淡化），是修錄音，不是加聲音；修了哪幾秒記在 `sources.json` 的 picks。",
             "- 音樂會大鼓的錄音共鳴在約 96 Hz（F#2 和 G2 之間），在 F 大調的小節裡一直唱 G：整個重新取樣調到 F2（約 −1.7 半音），樂隊用的那份再把餘響收短，讓它是「咚」不是一個長音。",
             "- 旋律、和聲全部原創（主遊戲圓舞曲 MG_A／MG_B、免費遊戲加洛普 FG_A／FG_B／FG_C 寫在工具裡），不取樣、不改編任何現有遊戲、影視或歌曲（原創是照寫法保證的，沒有拿去和旋律資料庫比對）。",
             "- 沒有角色人聲或台詞。大獎第 4、5 階和第 5 階循環裡的觀眾歡呼是真的人群聲（成年人），**沒有逐字聽過裡面有沒有聽得出的字**。",
             "- 人聲：角色沒有聲音。程式會發出的三個聲音時刻（gasp／laugh／annoyed，目前 Sound.svelte 都是 `break`、不出聲）做成**樂器呼喊**，放在 `out/optional/`：驚呼＝弱音小號往上滑加長笛；笑＝弱音小號沿 F 和弦往下「哈哈哈」、每音加弱音器「哇」；不耐煩＝長號咕噥往下滑。不是角色人聲。",
             "- 觀眾聲只給大獎：第 4、5 階有成年觀眾歡呼（FoolBoyMedia），第 5 階有小型觀眾掌聲（nervousneal），第 4、5 階的計數循環墊掌聲、第 5 階再加歡呼。其他地方都沒有（環境聲沒有人群；免費遊戲結尾牌子也會出現小額，所以不放掌聲）。",
             "- 每個用到的錄音建置時都重算 SHA-256，和它下載時的清單比對（Kenney：包的 zip SHA-256＋解開的檔和 zip 內原檔逐位元相同）；不一致就停。",
             "- 沒有下載任何新檔。", ""]
    lines += licence_tables(by_src)
    lines += ["## 和本機其他遊戲比對（SHA-256）", "",
              f"- 比對 `upload/*`、`wp*/apps/*/static/`、`wp*/apps/*/build/` 與其他 rec-1206 輸出共 {sweep['compared']} 個音檔：這套 {sweep['own']} 個檔和它們相同的 **{sweep['matches']} 個**；"
              f"這套自己內部相同的 {sweep['internal']} 個。", ""]
    (GAME / "授權.md").write_text("\n".join(lines))


def level_change_lines(info: dict, old: dict) -> list[str]:
    """The new set against the files playing today, as played (M, at the primary call site's volume)."""
    diffs = {n: info[n]["played_lufs_m_max"] - old[n]["played_lufs_m_max"] for n in CUES
             if old.get(n) and not old[n].get("note") and n not in MUSIC_NAMES + AMB_NAMES}
    v = sorted(diffs.values())
    mus = [(n, info[n]["lufs_i"], old[n]["lufs_i"]) for n in MUSIC_NAMES if old.get(n)]
    amb = [(n, info[n]["played_lufs_i"], old[n]["played_lufs_i"], old[n]["true_peak_dbtp"]) for n in AMB_NAMES if old.get(n)]
    out = ["## 和遊戲現在播的比（遊戲裡的音量）", "",
           f"- 音效（{len(v)} 個有舊檔可比）：新的 M 比舊的大 {v[0]:+.1f} 到 {v[-1]:+.1f} dB，中位數 **{float(np.median(v)):+.1f} dB**。"
           "目標照 Pickle Panic／Static Shift 的 12-06 錄音版（同一套角色目標），所以整個遊戲會比現在大聲；音效之間的相對大小重新排過（階梯）。"]
    for n, a, b in mus:
        out.append(f"- {n}：整體響度 {a:.1f} LUFS（舊檔 {b:.1f}），大 {a - b:+.1f} dB。")
    for n, a, b, tp in amb:
        out.append(f"- {n}：遊戲裡整體響度 {a:.1f} LUFS（舊檔 {b:.1f}，舊檔真峰值只有 {tp:.1f} dBTP：舊的環境聲幾乎聽不到）。新的在音樂下面 17 dB。")
    return out + [""]


def write_measure_md(info, old, stack_rows, ladders, climbs, music_bal, overlap) -> None:
    L = ["# Hypno Monkey 響度量測（錄音版 audio-1209 對 遊戲現行 medusa／hypno）", "",
         "工具：`design/audio-1209/tools/build_hypno_rec.py`（每次建置重寫）。量的是**寫出的 32 kHz 檔**（響度：升回 44.1 kHz 後量；循環檔頭尾相接量）。"
         "BS.1770-4（兩聲道功率相加；單聲道檔照 Web Audio 的播法兩邊同時放），真峰值＝4 倍超取樣。RMS 與頻譜重心只量左聲道。",
         "I＝整體響度 LUFS，M＝瞬時最大（400 ms），TP＝真峰值 dBTP。「遊戲裡」＝檔案值＋20 log10（Sound.svelte 在主要呼叫點給的音量）。"
         "舊檔用同一個量表量（ffmpeg 的 ebur128 把單聲道少算約 3 LU，-70 只是太短沒過門檻，不是無聲）。", "",
         "tick 類（停輪、落下、按鈕、飛行、轉動）在 hero 類響的時候會被 mixPolicy 再壓 6 dB；下面的階梯都是**沒被壓**的值。", ""]
    L += level_change_lines(info, old)
    L += ["## 階梯（遊戲音量、遊戲的播放速率）", "",
          "- 停輪：一個檔、程式給 0.96–1.05 的速率（約 −70／+85 音分）。檔本身沒有音高（木頭、鼓），六輪位準差 0.3 dB 以內，照龍潮／Stone 要的「輕輕的」不加大。"
          f"停輪的目標是全頻段 M 和手機頻段 M 的平均 {REEL_PLAYED}，實得 {0.5 * (info['sfx_reel_stop']['lufs_m_max'] + info['sfx_reel_stop']['lufs_m_max_phone']):.2f}"
          "（差的部分是峰值先頂到 -3.5 dBFS；不再壓得更扁，以免敲擊聲沒有起音）。",
          "- 散付落地：程式用**一個檔**加速率 1／1.06／1.12／1.19／1.26。檔做在 A 上，所以五個落地的音高是 A、Bb、B、C、C#（半音一階往上，第五個是 D 的導音，觸發音落在 D 大和弦）；"
          "位準大致持平（速率越高檔越短，M 每階少 0.1–0.15 dB），往上爬的是音高和亮度（重心 1727→2173 Hz）。要連位準一起往上爬，用 `out/optional/sfx_scatter_land_1..5`（要改前端，見對照表）。", ""]
    for title, rows in ladders.items():
        L += [f"### {title}", "", "| 階 | I | M | M 手機頻段 | 重心 Hz（左） | 秒 |", "|---|---:|---:|---:|---:|---:|"]
        for r in rows:
            L.append(f"| {r['step']} | {r['lufs_i']} | {r['lufs_m_max']} | {r['lufs_m_phone']} | {r['centroid_left_hz']} | {r['seconds']} |")
        L.append("")
    L += ["### setWin 一路升到 MAX（第 1 階＋第 1 階循環 ×0.45 從 0 秒，第 k 階在 3.0(k-1)+0.25 秒；turbo 每階 2.1 秒；都不會被停掉）", ""]
    for c in climbs:
        L += [f"- {'turbo' if c['turbo'] else '一般'}：各階視窗的 M（只有音效／加 bgm_base）："
              + "；".join(f"第{w['tier']}階 {w['fx_lufs_m_max']}／{w['with_music_lufs_m_max']}" for w in c["windows"])
              + f"；整段樣本峰值 {c['peak_dbfs_max']} dBFS。",
              "  - 前一階延續到下一階的時間與尾音（左聲道 RMS）：" + "；".join(
                  f"第{o['tier']}階 {o['rings_into_next_s']} 秒" + (f"（{o['tail_rms_left_db']} dB）" if o['tail_rms_left_db'] is not None else "")
                  for o in c["overlap"])]
    L += ["", "## 一起播的（全部滑桿 100%，不算閃避；主輸出有 -3 dBFS、16:1 的壓縮器）", "",
          "| 組合 | 樣本峰值 dBFS（最大） | 其他 |", "|---|---:|---|"]
    for r in stack_rows:
        extra = {k: v for k, v in r.items() if k not in ("stack", "peak_dbfs_max", "_buf")}
        L.append(f"| {r['stack']} | {r['peak_dbfs_max']} | " + "，".join(f"{k} {v}" for k, v in extra.items()) + " |")
    L += ["", "- 停輪和 Static Shift 的停輪同位準、同峰值（M 約 -16.5、峰值約 -3 dBFS），所以轉動那一下疊上音樂時樣本峰值常超過 -3 dBFS："
              "主輸出的壓縮器（起 2 ms、放 90 ms）會壓一下。這是上限估計（滑桿全開、音樂不閃避）。",
          "- 一次丟一把百倍以上懷錶（MASS＝6 個起）是最壞情況：每一個都是 x100+、聲音照程式最少隔 90 ms、同一個 cue 最多兩份。實際大多數會混小錶。",
          "", "## 音樂各聲部（混音前，同一個增益）", ""]
    for k, v in music_bal.items():
        L.append(f"- {k}：" + "，".join(f"{s} {x} LUFS" for s, x in v.items()))
    L += ["", "## 每個檔", "",
          "| 檔 | 聲道 | 遊戲音量 | 舊檔 | 舊 秒 | 舊 M 遊戲裡 | 舊 TP | 新 秒 | 新 I | 新 M | 新 M 遊戲裡 | 目標 | 新 TP | 新 KB |",
          "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name in info:
        d, o = info[name], old.get(name) or {}
        L.append(f"| {d['file']} | {d['channels']} | {d['volume_in_game']} | {o.get('file', '')} | {o.get('seconds', '')} | "
                 f"{o.get('played_lufs_m_max', '')} | {o.get('true_peak_dbtp', '')} | {d['seconds']} | {d['lufs_i']} | {d['lufs_m_max']} | "
                 f"{d['played_lufs_m_max']} | {d.get('played_target') if d.get('played_target') is not None else ''} | {d['true_peak_dbtp']} | {d['bytes'] // 1024} |")
    loops = [n for n in info if n in LOOPS]
    L += ["", "## 循環接縫（寫出的 32 kHz 檔，和模擬瀏覽器解碼成 44.1／48 kHz 後）", "",
          "接縫比＝最後一個樣本跳到第一個樣本的差，除以檔內 99.9 百分位的樣本差（≤1 表示不比一般樣本變化大）。位準跳＝接縫前後各 20 ms 的 RMS 差；"
          "有節拍的循環，接縫就落在一拍上（例如計數的第一聲滴答），所以拿同一個量法在檔內**每一拍**量到的值比（「拍上位準跳」中位／最大）；沒有節拍的環境聲每 100 ms 量一次。"
          "接縫比都很小＝接縫沒有斷點；接縫位準跳不比檔內拍上的最大值大＝接縫聽起來就是一般的一拍（例外列在表下）。", "",
          "| 檔 | 秒 | 接縫比 32k | 接縫位準跳 32k | 拍格 s | 拍上位準跳 中位／最大 | 接縫比 44.1k | 位準跳 44.1k | 接縫比 48k | 位準跳 48k |",
          "|---|---:|---:|---:|---:|---|---:|---:|---:|---:|"]
    for nme in loops:
        d = info[nme]
        L.append(f"| {d['file']} | {d['seconds']} | {d['seam_ratio_written']} | {d['seam_level_jump_db']} | {d['interior_step_grid_s']} | "
                 f"{d['interior_step_db_median']}／{d['interior_step_db_max']} | {d['seam_ratio_decoded_44k']} | "
                 f"{d['seam_level_jump_decoded_44k_db']} | {d['seam_ratio_decoded_48k']} | {d['seam_level_jump_decoded_48k_db']} |")
    why = {"sfx_scatter_tease": "接縫是這個循環的第一拍：定音鼓 A 加重的滴答，其他拍只有滴答（第三拍的定音鼓輕一點）",
           **{f"sfx_bigwin_{k}_loop": "接縫是第一小節的重拍：大鼓最重的一下和那一聲滴答，掌聲／歡呼層的起伏也剛好在這裡" for k in range(1, 6)}}
    over = [nme for nme in loops if info[nme]["seam_level_jump_db"] > info[nme]["interior_step_db_max"] + 0.3]
    if over:
        L += [""] + [f"- 例外 {info[nme]['file']}：接縫位準跳 {info[nme]['seam_level_jump_db']} dB，比檔內其他拍最大的 {info[nme]['interior_step_db_max']} dB 高 "
                     f"{info[nme]['seam_level_jump_db'] - info[nme]['interior_step_db_max']:.1f} dB。{why.get(nme, '接縫是第一拍')}；接縫比 {info[nme]['seam_ratio_written']}（沒有斷點）。"
                     for nme in over]
    tot_new = sum(d["bytes"] for n, d in info.items() if n not in OPTIONAL)
    tot_opt = sum(d["bytes"] for n, d in info.items() if n in OPTIONAL)
    old_files = sorted({o["file"] for o in old.values() if o and not o.get("note")})
    tot_old_played = sum((OLD / f).stat().st_size for f in old_files)
    tot_old_all = sum(p.stat().st_size for p in OLD.rglob("*") if p.is_file())
    L += ["", f"總大小：新 {tot_new / 1e6:.2f} MB（{len(info) - len(OPTIONAL)} 檔）＋optional {tot_opt / 1e6:.2f} MB（{len(OPTIONAL)} 檔）；"
              f"舊的播放中檔案 {tot_old_played / 1e6:.2f} MB（{len(old_files)} 檔），舊 static/assets/audio 全部 {tot_old_all / 1e6:.2f} MB（71 檔，全部會打包；`onMount` 預載的是 medusa 裡 bgm_／amb_ 以外的 53 個，音樂和環境聲播到才讀）。", "",
          "## 和 Static Shift／Pickle Panic 錄音版的重疊", ""]
    for g in OTHER_SOURCES:
        v = overlap.get(g, {})
        L.append(f"- {g}：共用錄音 {v.get('recordings_shared')} 個（這套用 {overlap.get('recordings_used_here')} 個），剪到**同一段**的 {v.get('cut_stretches_shared')} 段。")
    L.append(f"- 只有這套用的錄音：{len(overlap.get('recordings_only_here', []))} 個（{', '.join(overlap.get('recordings_only_here', [])[:40])}）。")
    (GAME / "響度量測_1209.md").write_text("\n".join(L) + "\n")


FRONTEND = {
    # cue: (what the code does today, what to change)
    "bgm_base": ("hypno/bgm_circus_base.wav（別名 bgm_base → bgm_circus_base）", "改讀新資料夾；拿掉別名"),
    "bgm_feature": ("hypno/bgm_circus_feature.wav（別名）", "改讀新資料夾；拿掉別名"),
    "amb_plaza": ("hypno/amb_circus_plaza.wav（別名）", "改讀新資料夾；拿掉別名"),
    "amb_night": ("hypno/amb_circus_stage.wav（別名）", "改讀新資料夾；拿掉別名"),
    "sfx_gaze_charge": ("hypno/sfx_hypno_charge.wav（別名）", "改讀新資料夾；拿掉別名"),
    "sfx_gaze_beam": ("hypno/sfx_hypno_spiral.wav（別名）", "改讀新資料夾；拿掉別名"),
    "sfx_crumble": ("hypno/sfx_paper_burst.wav（別名）", "改讀新資料夾；拿掉別名"),
}


def write_mapping_md(info: dict, old: dict) -> None:
    L = ["# Hypno Monkey 音效對照表（audio-1209 → 前端要改什麼）", "",
         "每個 Sound.svelte 會播的 cue 一個檔，檔名就是 `playCue()` 用的名字，所以 `mixPolicy.ts` 的分類（`TICKS`、`NO_DUCK`、`vo_`、`_loop`）和 `CUE_CAP` 不用改。"
         "Sound.svelte 是 fetch → decodeAudioData → AudioBufferSourceNode：`rate` 是 playbackRate，**音高和長度一起變**（不是 `<audio>` 的保持音高）。", "",
         "## 前端一次要做的事（安裝時）", "",
         "1. 把 `design/audio-1209/out/*.wav` 複製到新的資料夾，例如 `static/assets/audio/circus/`（名字裡不要 medusa）。`out/optional/` 只有決定接上時才複製。",
         "2. `load()`：只從新資料夾讀；拿掉 `circusAliases`、`HYPNO_AUDIO`、`MEDUSA_AUDIO` 兩份清單，換成一份新清單（或改 `design/sync_audio_manifest.mjs` 讀新資料夾）。",
         "3. `onMount` 的預載迴圈（Sound.svelte:572）目前預載 `MEDUSA_AUDIO` 裡 bgm_／amb_ 以外的 53 個（包含從來不播的），改成預載新清單（一樣不含 bgm_／amb_）。",
         "4. 舊的 `static/assets/audio/medusa/`、`static/assets/audio/hypno/` 整個移出 static（不然 71 個舊檔照樣打包上傳）。",
         "5. 網址加版本參數或換資料夾名稱，避免瀏覽器／CDN 拿舊檔。",
         "6. 會擋建置的閘門要一起改（見文末）。", "",
         "**音量會變大**：每個檔都照 Pickle Panic／Static Shift 錄音版的位準做，前端的音量、速率都不用改，但整個遊戲會比現在大聲（細節在 `響度量測_1209.md` 開頭）：", ""]
    L += [x for x in level_change_lines(info, old)[2:] if x]
    L += ["",
         "## 每個 cue", "",
         "| cue（新檔） | 聲道 | 秒 | 呼叫點與音量 | 速率 | 循環 | 現在播的檔 | 前端要改 |", "|---|---:|---:|---|---|---|---|---|"]
    for name in CUES:
        d = info[name]
        v = CUES[name]
        rates = "/".join(str(r) for r in v[3])
        now = FRONTEND.get(name, (f"medusa/{name}.wav" if name not in PAPERS else f"hypno/{name}.wav", ""))[0]
        change = FRONTEND.get(name, ("", "改讀新資料夾；音量、速率不變"))[1]
        if name == "sfx_scatter_land":
            change += "（五個落地仍用這一個檔＋程式的速率 1–1.26；要改成五個檔見 optional）"
        if name == "sfx_reel_stop":
            change += "（速率 0.96–1.05 是約 −70／+85 音分的真移調；檔案本身無音高）"
        if name == "sfx_orb_fly":
            change += "（檔長正好 0.45 s：程式用 450／飛行毫秒當速率）"
        if name in TIER_LOOPS[1:]:
            change += "（只有 freeSpinEnd 會用到：setWin 開始時 activeTier 一定是 1，升階時不換循環）"
        L.append(f"| `{name}.wav` | {d['channels']} | {d['seconds']} | {v[1]} ×{v[0]}" + (f"；另 {v[2]}" if v[2] else "") +
                 f" | {rates} | {'是' if v[4] else ''} | {now} | {change} |")
    L += ["", "## optional（要接才會響）", "", "| 檔 | 秒 | 建議接法 | 建議音量 | 走哪條 bus |", "|---|---:|---|---|---|"]
    for name in OPTIONAL:
        d = info[name]
        if name.startswith("vo_"):
            case = name[3:]
            how = (f"`playMedusa` 的 `case \"{case}\"` 改成 `void playCue(\"{name}\", {OPTIONAL[name][0]});`（現在是 `break`）")
            bus = "voices（`mixClass` 看到 `vo_` 開頭自動歸 voice：音樂壓 4–5 dB，最多 9 s，實際是檔長）"
        else:
            k = SCAT_OPT.index(name) + 1
            how = f"`SPRITE_TO_CUE.sfx_scatter_stop_{k}` 改成 `{{ cue: \"{name}\", rate: 1 }}`；`CUE_CAP` 加 `{name}: 2`"
            bus = "effects（hero）"
        L.append(f"| `optional/{name}.wav` | {d['seconds']} | {how} | ×{OPTIONAL[name][0]} | {bus} |")
    L += ["", "## 沒做的（程式不會播）", "",
          "| 舊 cue | 為什麼不做 |", "|---|---|"]
    for cue, why in NOT_PLAYED:
        L.append(f"| `{cue}` | {why} |")
    L += ["", "## 安裝時會擋建置的閘門（我沒改，前端要改）", "",
          "- `design/check_audio.mjs`：寫死 `static/assets/audio/medusa`、44.1 kHz、單聲道 WAV、`audio_metadata.json`＋48 kHz/24-bit masters、bgm 是 64 s 的 ogg、`static/assets/audio` 底下只能有 `[\"hypno\",\"medusa\"]`、12 MB 上限、各 cue 的長度上限（Medusa 規格）。新檔是 32 kHz、部分立體聲、沒有 masters，一定過不了。",
          "- `design/sync_audio_manifest.mjs`：每次 `pnpm build` 都從 medusa 資料夾重寫 `src/game/audioManifest.ts`。",
          "- `src/game/hypnoAudioManifest.ts` 由 `design/demedusa_1028/audio/build.py` 產生，那支合成腳本不要再跑（會把合成檔寫回 static/）。", ""]
    (GAME / "對照表_1209.md").write_text("\n".join(L) + "\n")


NOT_PLAYED = [
    ("sfx_glasses_slide (soundMedusa 'peek')", "`peek` 沒有任何地方 broadcast"),
    ("sfx_total_to_win (soundMedusa 'plateBeam')", "`plateBeam` 只是 MedusaThrow 的變數名，沒有 broadcast 這個音效"),
    ("sfx_buybonus_hover", "只有 MedusaBuyBonusButton.svelte 會發，這個元件沒有被掛上"),
    ("sfx_watch_tick (sfx_snake_yawn)", "只有 MedusaRigView.svelte 會發，這個元件沒有被掛上"),
    ("sfx_balloon_squeak (sfx_statues_crack)", "`sfx_statues_crack` 沒有任何地方 broadcast（也沒有真的氣球錄音）"),
    ("sfx_petrify_1..5、sfx_snakes_hiss、sfx_snakes_laugh、sfx_snake_yawn、sfx_statues_crack", "梅杜莎專用，SPRITE_TO_CUE 沒對到或沒人 broadcast"),
    ("vo_medusa_hmm、vo_medusa_peek、vo_medusa_laugh_2、vo_medusa_cry_happy", "`hmm`／`peek` 沒人 broadcast；另外兩個沒有對應的 case"),
    ("sfx_scatter_win、sfx_fs_respins、sfx_royals_landing、sfx_scatter_reveal、sfx_multiplier_combine_a/b、sfx_multiplier_landing、"
     "sfx_multiplier_explosion_a/b/c、sfx_multiplier_reset、sfx_multiplier_up、sfx_multiplier_win、sfx_winlevel_nice/small/substantial、tumble_win_1..4",
     "SPRITE_TO_CUE 有對照，但沒有任何地方 broadcast（tumble_win_* 本來就是 SILENT）"),
    ("winLevelMap 的 sound.sfx", "全部是 undefined，winLevelSoundsPlay 不會發 soundOnce"),
]


# ═══════════════════════════════════════════════════════════════════════════
#  main
# ═══════════════════════════════════════════════════════════════════════════
def main(argv: list[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for p in list(OUT.rglob("*.wav")):
        p.unlink()
    print("sfx:", flush=True)
    sfx = build_sfx()
    info: dict[str, dict] = OrderedDict()
    dec: dict[str, np.ndarray] = {}
    trims: dict[str, float] = {}
    for name in ALL:
        if name in MUSIC_NAMES:
            continue
        w, trim = emit(name, sfx[name])
        if trim:
            trims[name] = round(trim, 2)
        m = measure_written(w, name)
        dec[name] = up44(w, name in LOOPS)
        info[name] = {"file": rel_path(name), **m, "bytes": (OUT / rel_path(name)).stat().st_size,
                      "call_site": ALL[name][1], "other_call_sites": ALL[name][2], "rates": list(ALL[name][3]),
                      "optional": name in OPTIONAL, "sources": USED.get(name, []), "picks": SELECT_LOG.get(name, [])}
    del sfx
    print(f"  {len(info)} effect files; trimmed after writing: {trims}", flush=True)
    assert len(dec["sfx_orb_fly"]) == ORB_FLY_N, len(dec["sfx_orb_fly"])
    rs = 0.5 * (info["sfx_reel_stop"]["lufs_m_max"] + info["sfx_reel_stop"]["lufs_m_max_phone"])
    print(f"  reel_stop board level (mean of M and phone M) {rs:.2f}; seconds {info['sfx_reel_stop']['seconds']}")
    for group in (TIERS, TIER_LOOPS, PAPERS, HITS, SCAT_OPT):
        for metric in ("played_lufs_i", "played_lufs_m_max"):
            vals = [info[k][metric] for k in group]
            ok = all(b > a + 0.3 for a, b in zip(vals, vals[1:]))
            print(f"  ladder {group[0]:20s} {metric:18s} " + " < ".join(f"{v:.2f}" for v in vals) + ("" if ok else "  NOT RISING"))
            assert ok, (group, metric, vals)
    # music
    print("music:", flush=True)
    music_bal = {}
    for name in MUSIC_NAMES:
        full, bal = render_music(name)
        music_bal[name] = bal
        w, trim = emit(name, full)
        assert not trim, (name, trim)
        m = measure_written(w, name)
        assert m["samples_32k"] == N(MUSIC[name][1]) * 320 // 441
        m["wrap"] = wrap_check(w, MUSIC[name][2], MUSIC[name][3])
        assert m["wrap"]["wrap_step_db"] <= m["wrap"]["interior_bar_step_db_max"] + 1.0, m["wrap"]
        dec[name] = up44(w, True)
        info[name] = {"file": rel_path(name), **m, "bytes": (OUT / rel_path(name)).stat().st_size,
                      "call_site": ALL[name][1], "other_call_sites": ALL[name][2], "rates": [1], "optional": False,
                      "stems_lufs_i": bal, "sources": USED.get(name, []), "picks": SELECT_LOG.get(name, [])}
        print(f"  {name}: {m['samples_32k']} samples ({m['seconds']} s) I {m['lufs_i']} M {m['lufs_m_max']} TP {m['true_peak_dbtp']} "
              f"seam {m['seam_ratio_written']} / {m['seam_level_jump_db']} dB wrap {m['wrap']} stems {bal}", flush=True)
        del full, w
        _CACHE.clear()
        for i_ in _INST.values():
            i_.cache.clear()
    cm, cf = info["bgm_base"]["centroid_left_hz"], info["bgm_feature"]["centroid_left_hz"]
    print(f"  centroid (left): bgm_base {cm} Hz, bgm_feature {cf} Hz")
    worst = max(d["true_peak_dbtp"] for d in info.values())
    assert worst <= -2.0, worst
    # names: exactly one file per cue, nothing else
    expected = sorted(rel_path(n) for n in ALL)
    written = sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*.wav"))
    assert written == expected, set(written) ^ set(expected)
    assert not [p for p in written if "medusa" in p.lower()], written
    # ladders, stacks, climbs
    ladders = ladder_rows(dec)
    for title, rows in ladders.items():
        print(f"  {title}: " + " | ".join(f"M {r['lufs_m_max']} I {r['lufs_i']} c {r['centroid_left_hz']}" for r in rows))
    stack_rows = stacks(dec)
    for r in stack_rows:
        print(f"  STACK {r['stack']}: " + ", ".join(f"{k} {v}" for k, v in r.items() if k not in ("stack", "_buf")))
    climbs = [climb(dec, False), climb(dec, True)]
    for c in climbs:
        print(f"  CLIMB turbo={c['turbo']}: " + "; ".join(f"t{w['tier']} {w['fx_lufs_m_max']}/{w['with_music_lufs_m_max']}" for w in c["windows"])
              + f"; peak {c['peak_dbfs_max']}; overlap " + ", ".join(f"{o['rings_into_next_s']}s" for o in c["overlap"]))
    # old set
    print("old set:", flush=True)
    old = {name: old_measure(name) for name in info}
    # originality
    own = {sha_of(OUT / rel_path(n)): n for n in info}
    sib = [p for p in sibling_audio() if p.stat().st_size > 0]
    sib += [p for p in sorted((WORKSPACE / "new-games").glob("*/audio/rec-1206/out/**/*"))
            if p.suffix.lower() in AUDIO_EXT and p.stat().st_size > 0]
    matches = [str(p) for p in sib if sha_of(p) in own]
    sweep = {"compared": len(sib), "own": len(info), "matches": len(matches), "internal": len(info) - len(own)}
    print(f"originality: {sweep}", flush=True)
    assert not matches and sweep["internal"] == 0, matches
    overlap = overlap_with(info)
    print(f"overlap: " + ", ".join(f"{g} {overlap[g].get('recordings_shared')} recordings / {overlap[g].get('cut_stretches_shared')} cuts"
                                   for g in OTHER_SOURCES), flush=True)
    tot_main = sum(d["bytes"] for n, d in info.items() if n not in OPTIONAL)
    tot_opt = sum(d["bytes"] for n, d in info.items() if n in OPTIONAL)
    (GAME / "sources.json").write_text(json.dumps({
        "generated_by": "wp-hypno/apps/HypnoMonkey/design/audio-1209/tools/build_hypno_rec.py",
        "seed": rec_common.SEED, "render_rate": SR, "written": "WAV PCM 16-bit, 32000 Hz; mono unless listed stereo",
        "stereo_files": sorted(STEREO),
        "folder": "wp-hypno/apps/HypnoMonkey/design/audio-1209/out (+ optional/)",
        "total_bytes": tot_main, "optional_bytes": tot_opt,
        "synthesized_layers": [],
        "processing_not_recorded": "a room reverb whose impulse response is generated decaying noise (an effect, never a layer)",
        "voices": "vo_gasp / vo_laugh / vo_annoyed are instrument calls (muted trumpet, flute, trombone), not a character voice; "
                  "optional: Sound.svelte playMedusa breaks on gasp / laugh / annoyed today",
        "levels": {"played_targets": PLAYED, "reel_played_board": REEL_PLAYED, "scatter_rate1": SCATTER_PLAYED,
                   "scatter_optional": SCATTER_OPT, "watch_hits": HIT_PLAYED, "paper": PAPER_PLAYED, "tiers_played": TIER_PLAYED,
                   "tier_loops_played": LOOP_PLAYED, "music_lufs_i": MUSIC_LUFS, "ambience_played_lufs_i": AMB_PLAYED_I,
                   "rule": "file = played - 20 log10(volume at the primary call site)"},
        "ladders": ladders, "stacks": [{k: v for k, v in r.items() if k != "_buf"} for r in stack_rows],
        "climbs": [{k: v for k, v in c.items() if k != "_buf"} for c in climbs],
        "music_stems_lufs_i": music_bal, "sibling_sweep": sweep, "overlap_with_rec_1206": overlap,
        "trimmed_after_writing_db": trims, "not_played": NOT_PLAYED,
        "files": {d["file"]: {**{k: v for k, v in d.items() if k != "file"}, "old": old[n],
                              "sha256": sha_of(OUT / d["file"])} for n, d in info.items()},
    }, indent=1, ensure_ascii=False))
    write_licence(info, sweep)
    write_measure_md(info, old, stack_rows, ladders, climbs, music_bal, overlap)
    write_mapping_md(info, old)
    print("preview:", flush=True)
    build_preview(dec, stack_rows, climbs)
    print(f"done: {len(info) - len(OPTIONAL)} files {tot_main / 1e6:.2f} MB + optional {len(OPTIONAL)} files {tot_opt / 1e6:.2f} MB", flush=True)


def _dev(argv: list[str]) -> None:
    out = Path(argv[0])
    out.mkdir(parents=True, exist_ok=True)
    only = set(argv[1:]) or None
    if not only or only - set(MUSIC):
        sfx = build_sfx(only)
        for name, y in sfx.items():
            wavfile.write(out / f"{name}.wav", SR, to_int16(y if name in STEREO else st(y)[:, 0]))
            yy = np.concatenate([y, y[: N(0.5)]]) if name in LOOPS else y
            m = measure(st(yy))
            print(f"  {name:22s} {len(y) / SR:6.2f}s tp {m['true_peak_dbtp']:6.1f} I {m['lufs_i']:6.1f} M {m['lufs_m_max']:6.1f} "
                  f"played {m['lufs_m_max'] + vol_db(name):6.1f} (target {played_target(name) if name not in AMB_NAMES + ('sfx_reel_stop',) else '-'}) "
                  f"Mph {m['lufs_m_max_phone']:6.1f} cen {m['centroid_left_hz']}" + (f" seam {seam_ratio(y):.2f}" if name in LOOPS else ""))
    for name in sorted((only or set()) & set(MUSIC)):
        full, bal = render_music(name)
        wavfile.write(out / f"{name}.wav", SR, to_int16(full))
        m = measure(np.concatenate([full, full[: N(0.5)]]))
        print(f"  {name} {len(full) / SR:.2f}s I {m['lufs_i']} M {m['lufs_m_max']} tp {m['true_peak_dbtp']} "
              f"seam {seam_ratio(full):.2f} cen {m['centroid_left_hz']} stems {bal}")
    for k, v in SELECT_LOG.items():
        print("  pick", k, "|", "; ".join(v[:8]))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--dev":
        _dev(sys.argv[2:])
    else:
        main(sys.argv[1:])
