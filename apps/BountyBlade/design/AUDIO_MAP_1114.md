# Bounty Blade audio map (2026-11-14)

The game's own sound set, built by `design/generate_bounty_blade_audio.py` (numpy synthesis,
seeded, no samples) into `static/assets/audio/bounty_blade/`, checked by
`design/check_bounty_blade_audio.py`. The palette is in the generator's docstring: shamisen, koto,
bamboo flute, taiko (odaiko / chu / shime), a shoulder drum, hyoshigi clappers, temple bell, rin and
small bells, steel (draw, ring, cut), paper doors, paper and wood. There are no voices and no words.

```
/Applications/anaconda3/bin/python3 design/generate_bounty_blade_audio.py   # ~10 s, ~650 MB peak
/Applications/anaconda3/bin/python3 design/check_bounty_blade_audio.py --report
```

The set has 58 files (55 WAV, 3 M4A) and takes 10.3 MB. The WAVs are 16-bit / 44.1 kHz / stereo,
and the music is AAC 96 kbps `.m4a`. The format and file names match `static/assets/audio/wild_alchemy/`,
so the first wiring step is only a folder change. Nothing under `src/` has been edited: this
document lists the changes for whoever wires the set.

Line numbers below are as read on 2026-11-14. Another agent was editing `src/` while this was
written, so search for the quoted text rather than trusting the numbers.

## 1. Files

### Sibling-named files (wired today through `SPRITE_TO_CN`, so a folder swap is enough)

| file | length | what it is | plays on (today's broadcast) |
| :--- | ---: | :--- | :--- |
| `sfx/btn.wav` | 0.13 s | small hardwood tap | `soundPressGeneral`, `sfx_btn_general` |
| `sfx/spin.wav` | 0.40 s | guard click, the blade sighs out an inch | `soundPressBet`, `sfx_btn_spin` |
| `sfx/reel_stop.wav` | 0.22 s | muted hollow wood block (the generic landing) | `sfx_reel_stop` (until step 4 below), `sfx_symbols_landing`, `sfx_royals_landing` |
| `sfx/reel_stop_block.wav` | 0.50 s | odaiko + clapper + wood, a heavy landing | `sfx_reel_stop_tease` (teased reel / every SLASH SPIN reel) |
| `sfx/multiplier_stamp.wav` (was `vial_fill.wav`, renamed 2026-11-14 round C) | 0.53 s | multiplier stamp: chu-daiko, guard click, rin | `sfx_multiplier_landing` (FreeSpinIntro count slam; the other sites move to their own cues in step 3) |
| `sfx/scatter_1..5.wav` | 0.78 / 0.83 / 0.88 / 0.96 / 1.03 s | koto note climbing B3 C4 F4 B4 E5 with a rin; drums from the 4th | `sfx_scatter_stop_1..5` |
| `sfx/wild_charge.wav` | 1.00 s | shamisen tremolo and shime roll swelling | `sfx_anticipation` (WILD forecast) |
| `sfx/wild_release.wav` | 1.00 s | blade "shing" + odaiko + clapper | `sfx_scatter_win_v2` (FG trigger frames, trans_out) |
| `sfx/board_number.wav` (was `ladder_step.wav`, renamed 2026-11-14 round C) | 1.00 s | two shamisen notes up, drum, rin | `sfx_winlevel_nice` (not broadcast today; step 3 uses it for the 10-25x board number) |
| `sfx/plus_spins.wav` | 1.00 s | three koto notes up + rin | `sfx_superfreespin` (+3 spins), bet-mode change |
| `sfx/line_win.wav` | 0.78 s | soft koto fourth B4 to E5 with a small bell | `sfx_winlevel_small` (lines paid) |
| `sfx/feature_bell.wav` | 1.22 s | temple bell strike + small bells | `soundFreeGameBell` |
| `sfx/transition.wav` | 1.20 s | blade-swept gust across the stereo field, drum where it crosses | `soundNeonZap` (scene wipe) |
| `sfx/fs_intro.wav` | 1.84 s | double clap, flute plays the motif's head, drum, bell | `jng_intro_fs` |
| `sfx/fs_outro.wav` | 1.80 s | koto walks down to E, bell closes it | `sfx_youwon_panel` |
| `sfx/win_tier_big.wav` | 1.28 s | BIG sting | `sfx_winlevel_big` (Win.svelte, start of each 3 s level) |
| `sfx/win_tier_super.wav` | 1.51 s | SUPER sting (adds koto sweep, drum pair) | `sfx_winlevel_superwin` |
| `sfx/win_tier_mega.wav` | 1.76 s | MEGA sting (adds temple bell, flute) | `sfx_winlevel_mega` |
| `sfx/win_tier_epic.wav` | 2.05 s | spare rung: this game has no EPIC level | `sfx_winlevel_epic` (never broadcast) |
| `sfx/win_tier_max.wav` | 2.30 s | MAX WIN sting | `sfx_winlevel_max` (Win.svelte, cap reached) |
| `sfx/win_cap.wav` | 1.93 s | drum roll into the temple bell, double clap | `sfx_winlevel_end` |
| `sfx/coin_shimmer.wav` | 1.60 s loop | count-up bed: koto tremolo + faint bells | `soundLoop sfx_bigwin_coinloop` (played at 0.8) |
| `sfx/reel_tension.wav` | 1.20 s loop | spare: low E-F shamisen tremolo + shime | `soundReelTensionStart` (Anticipations is not mounted) |
| `bgm_base.m4a` | 51.43 s loop | base game: 84 bpm, 18 bars, E in-scale | `bgm_main` |
| `bgm_feature.m4a` | 45.71 s loop | free game: same motif, 126 bpm, 24 bars, taiko groove | `bgm_freespin` |

### New cues (need the wiring in steps 2 to 6)

Times are seconds on the code timelines. VOLLEY t=0 is the FIRE cell starting to grow
(`volleyTimeline.ts`). DUEL t=0 is the VS cell starting to grow, after the 0.2 s swirl
(`duelTimeline.ts`). SLASH t=0 is the KILL cell starting to grow, 0.4 s after the reels stop
(`slashTimeline.ts`). Each file starts with its main event at its own 0, except where the table
gives an offset. Turbo runs the timelines faster and the sounds stay the same; see section 3.

| file | length | when it plays | suggested volume |
| :--- | ---: | :--- | ---: |
| `sfx/clapper_1..5.wav` | 0.20-0.24 s | reel 1..5 stops; hyoshigi clap, main mode 1304 / 1350 / 1396 / 1441 / 1486 Hz, even level | 0.6 |
| `sfx/volley_expand.wav` | 0.92 s | VOLLEY t=0: cell grows (0.2 s), the flame frame flares at 0.6 s (drum at +0.20) | 0.9 |
| `sfx/volley_multiplier.wav` | 0.80 s | VOLLEY t=1.57 (expand 0.2 + 1.37): multiplier slams, the fans snap open | 0.9 |
| `sfx/kunai_throw.wav` | 0.22 s | each throw leaves the hand: t = 2.57 + 0.4 i (`volleyThrowAt`) | 0.7 |
| `sfx/kunai_hit_1..3.wav` | 0.32-0.36 s | each blade lands, 0.1 s after its throw; cycle the three takes | 0.8 |
| `sfx/wild_pop.wav` | 0.60 s | the cell bursts and shows WILD (same moment as the hit, or +0.03) | 0.7 |
| `sfx/duel_expand.wav` | 1.04 s | DUEL t=0: VS cell grows (drum and string at +0.20 to 0.22) | 0.9 |
| `sfx/duel_multiplier.wav` | 0.66 s | DUEL t=0.40: two slams, 0.08 s apart (built into the file) | 0.9 |
| `sfx/duel_flash.wav` | 0.80 s | DUEL t=1.20: the white flash | 0.85 |
| `sfx/sword_draw.wav` | 0.63 s | DUEL t=1.25: the strike starts; blade clears the scabbard at +0.33 | 0.85 |
| `sfx/sword_cut.wav` | 1.02 s | DUEL cut t=1.60 (1.25 + 21/60): swish 0-0.1, **impact at +0.10**, so start it at **t=1.50**; or start at 1.60 and accept a 0.1 s late bite | 1.0 |
| `sfx/duel_fall.wav` | 1.09 s | loser falls: cloth 0-0.3, **body hits at +0.30**, sword clatters at +0.48; start at **t=2.10** so the body lands about 2.40 (0.8 s after the cut) | 0.9 |
| `sfx/duel_winner.wav` | 1.40 s | winner portrait: code timeline t=3.18 (cut + (75 + 20)/60). The brief says about 2.9 | 0.9 |
| `sfx/door_slide.wav` | 0.73 s | SLASH t=0.45: doors slide (0.45-0.95), knocks at +0.48 / +0.50 | 0.8 |
| `sfx/slash_startle.wav` | 0.56 s | SLASH t=1.15: the seated man startles (sagging drum "pon", bent string) | 0.9 |
| `sfx/slash_cut.wav` | 1.04 s | SLASH t=1.55: swish 0-0.07, **impact at +0.07**, so start it at **t=1.48**, or at 1.55 with a 0.07 s late bite | 1.0 |
| `sfx/slash_multiplier.wav` | 0.54 s | SLASH t=2.42: plate turns up (next reel starts 0.56 s later) | 0.9 |
| `sfx/meter_fill.wav` | 0.51 s | a WILD fills one of the 6 meter slots | 0.7 |
| `sfx/slash_unlock.wav` | 1.55 s | full meter, SLASH SPIN unlocked (+3): double clap 0 / 0.16, drum run, landing at +0.58 | 1.0 |
| `sfx/score_preview.wav` | 1.70 s | frame burns before a 100x+ board (grade 1); ends on a drum + clap at 1.52 | 1.0 |
| `sfx/score_preview_big.wav` | 1.70 s | the same for 500x+ (grade 2): odaiko, bell swell, an octave up, +3.1 dB | 1.0 |
| `sfx/poster_tear.wav` | 0.56 s | a wanted poster ripped off (FG trigger reveal, or the scatter burst) | 0.8 |
| `bgm_slash.m4a` | 15.24 s loop | SLASH SPIN: 126 bpm, 8 bars, odaiko every beat, E-F tremolo, high flute | music |

## 2. `src/components/Sound.svelte`: the folder change (step 1)

1. In `CN_SFX_FILES` (about lines 80-111), change every `'wild_alchemy/sfx/` to
   `'bounty_blade/sfx/'` (27 entries).
2. In `BGM_FILES` (about lines 558-561):
   ```ts
   const BGM_FILES = {
   	base: 'bounty_blade/bgm_base.m4a',
   	freespin: 'bounty_blade/bgm_feature.m4a',
   	slash: 'bounty_blade/bgm_slash.m4a',
   } as const;
   ```
   Change the two `'base' | 'freespin'` unions (`currentBgm` and the `playBgm` parameter) to
   `keyof typeof BGM_FILES`.
3. Update the comment above `type CnSfxName` (about lines 41-46) and above `BGM_FILES` (about
   lines 554-557). They describe the Wild Alchemy set. Suggested text: "Bounty Blade's own set
   (design/generate_bounty_blade_audio.py): shamisen, koto, bamboo flute, taiko, hyoshigi, temple
   bell and steel, synthesized; MG 84 bpm / FG 126 bpm / SLASH SPIN 126 bpm loops in E in-scale.
   design/check_bounty_blade_audio.py checks it."

Steps 1 and 2 are enough for the 27 sibling-named files. Keep `SPRITE_TO_CN` volumes as they are:
the checker's win-ladder test reads them. As played, BIG / SUPER / MEGA / EPIC / MAX measure
-16.0 / -13.2 / -12.3 / -11.3 / -9.8 LUFS. The line win is -20.7 and the count-up bed -21.4.

## 3. New cue names (step 2)

Add these names to the `type CnSfxName` union and to `CN_SFX_FILES`:

```ts
		// Bounty Blade feature cues (design/AUDIO_MAP_1114.md)
		clapper_1: 'bounty_blade/sfx/clapper_1.wav',
		clapper_2: 'bounty_blade/sfx/clapper_2.wav',
		clapper_3: 'bounty_blade/sfx/clapper_3.wav',
		clapper_4: 'bounty_blade/sfx/clapper_4.wav',
		clapper_5: 'bounty_blade/sfx/clapper_5.wav',
		volley_expand: 'bounty_blade/sfx/volley_expand.wav',
		volley_multiplier: 'bounty_blade/sfx/volley_multiplier.wav',
		kunai_throw: 'bounty_blade/sfx/kunai_throw.wav',
		kunai_hit_1: 'bounty_blade/sfx/kunai_hit_1.wav',
		kunai_hit_2: 'bounty_blade/sfx/kunai_hit_2.wav',
		kunai_hit_3: 'bounty_blade/sfx/kunai_hit_3.wav',
		wild_pop: 'bounty_blade/sfx/wild_pop.wav',
		duel_expand: 'bounty_blade/sfx/duel_expand.wav',
		duel_multiplier: 'bounty_blade/sfx/duel_multiplier.wav',
		duel_flash: 'bounty_blade/sfx/duel_flash.wav',
		sword_draw: 'bounty_blade/sfx/sword_draw.wav',
		sword_cut: 'bounty_blade/sfx/sword_cut.wav',
		duel_fall: 'bounty_blade/sfx/duel_fall.wav',
		duel_winner: 'bounty_blade/sfx/duel_winner.wav',
		door_slide: 'bounty_blade/sfx/door_slide.wav',
		slash_startle: 'bounty_blade/sfx/slash_startle.wav',
		slash_cut: 'bounty_blade/sfx/slash_cut.wav',
		slash_multiplier: 'bounty_blade/sfx/slash_multiplier.wav',
		meter_fill: 'bounty_blade/sfx/meter_fill.wav',
		slash_unlock: 'bounty_blade/sfx/slash_unlock.wav',
		score_preview: 'bounty_blade/sfx/score_preview.wav',
		score_preview_big: 'bounty_blade/sfx/score_preview_big.wav',
		poster_tear: 'bounty_blade/sfx/poster_tear.wav',
```

The preload (`Object.keys(CN_SFX_FILES)`, about line 300) then fetches them like the others.

The sprite-name routing (`SoundEffectName`) cannot express these cues, so they need one direct event.
Move `type CnSfxName` from the instance `<script>` into the `<script module>` block and export it,
then add the event to `EmitterEventSound`:

```ts
		// a Bounty Blade cue by file name, on the timeline beat that owns it
		| { type: 'soundCue'; name: CnSfxName; volume?: number; delay?: number }
```

Add the handler in `subscribeOnMount` (about line 609):

```ts
		soundCue: ({ name, volume, delay }) => playCnSfx(name, volume ?? 1, 1, delay ?? 0),
```

## 4. Broadcast sites (step 3)

Each change swaps a shared sprite name for its own cue at the same moment. The checker does not
read these sites; it reads only `Sound.svelte`.

| where (2026-11-14) | today | change to |
| :--- | :--- | :--- |
| `VolleyReel.svelte` ~174, multiplier slam | `soundOnce sfx_multiplier_landing` | `soundCue volley_multiplier` (0.9) |
| `VolleyReel.svelte`, reel starts to grow (t=0) | none | `soundCue volley_expand` (0.9) |
| `VolleyReel.svelte`, throw `i` leaves the hand (`volleyThrowAt(i)`) | none | `soundCue kunai_throw` (0.7) |
| `VolleyReel.svelte` ~198, blade lands (`t >= end`) | `soundOnce sfx_reel_stop_tease` | `soundCue kunai_hit_${(i % 3) + 1}` (0.8) + `soundCue wild_pop` (0.7) |
| `DuelReel.svelte`, cell starts to grow (t=0) | none | `soundCue duel_expand` (0.9) |
| `DuelReel.svelte` ~322, multipliers slam (t=0.40) | `soundOnce sfx_multiplier_landing` | `soundCue duel_multiplier` (0.9), once; the file holds both slams |
| `DuelReel.svelte` ~380, flash (`fl > 0.5`, t=1.20) | `soundOnce sfx_scatter_win_v2` | `soundCue duel_flash` (0.85) |
| `DuelReel.svelte`, strike starts (t=1.25) | none | `soundCue sword_draw` (0.85) |
| `DuelReel.svelte` ~349, cut (`k >= 0`, t=1.60) | `soundOnce sfx_reel_stop_tease` | `soundCue sword_cut` (1.0), preferably fired at t=1.50 (bite at +0.10) |
| `DuelReel.svelte`, after the cut | none | `soundCue duel_fall` at t=2.10 (body lands about 2.40) |
| `DuelReel.svelte`, portrait (`t >= tPort`, 3.18) | none | `soundCue duel_winner` (0.9) |
| `SlashReel.svelte`, doors start (t=0.45) | none | `soundCue door_slide` (0.8) |
| `SlashReel.svelte`, startled drawing (t=1.15) | none | `soundCue slash_startle` (0.9) |
| `SlashReel.svelte` ~118, cut (t=1.55) | `soundOnce sfx_scatter_win_v2` | `soundCue slash_cut` (1.0), preferably at t=1.48 (bite at +0.07) |
| `SlashReel.svelte` ~144, plate turns up (t=2.42) | `soundOnce sfx_multiplier_landing` | `soundCue slash_multiplier` (0.9) |
| `SlashMeter.svelte` ~117, a pip fills | `soundOnce sfx_multiplier_landing` | `soundCue meter_fill` (0.7) |
| `bookEventHandlerMap.ts` ~359, SLASH SPIN unlock | `soundOnce sfx_superfreespin` | `soundCue slash_unlock` (1.0) |
| `bookEventHandlerMap.ts` ~174, score preview | `soundOnce sfx_anticipation` | `soundCue grade === 2 ? 'score_preview_big' : 'score_preview'` (1.0); in turbo (0.7 s) fade it out with the frame or skip it |
| `bookEventHandlerMap.ts` ~258, 10-25x board number | none | `soundOnce sfx_winlevel_nice` (already routed to `board_number`) |
| `bookEventHandlerMap.ts` ~286, FG trigger reveal | `soundOnce sfx_scatter_win_v2` | keep it, and add `soundCue poster_tear` (0.8) as the posters burst |

**Turbo.** The VOLLEY throws come every 0.2 s and `kunai_throw` (0.22 s) overlaps the next throw,
which is fine. SLASH runs at 2x: fire `door_slide`, `slash_startle`, `slash_cut` and
`slash_multiplier` at the halved times. They overlap more but stay distinct. DUEL runs at 2.65x:
consider dropping `sword_draw` and `duel_fall` in turbo and keeping `duel_multiplier`, `duel_flash`,
`sword_cut` and `duel_winner`.

## 5. Reel-stop clappers (step 4)

`stateGame.svelte.ts` ~51 broadcasts `sfx_reel_stop` without a reel index. The smallest change keeps
that broadcast and picks the take by order inside `playReelStop` in `Sound.svelte` (about lines
366-380):

```ts
	let reelStopCount = 0;
	let lastReelStopAt = 0;
	function playReelStop(name: CnSfxName, volume: number, rate: number) {
		const ctx = ensureAudioContext();
		const now = ctx ? ctx.currentTime : performance.now() / 1000;
		// a new spin starts the row again: reels of one spin stop well under 1 s apart
		reelStopCount = now - lastReelStopAt > 1.0 ? 0 : Math.min(4, reelStopCount + 1);
		lastReelStopAt = now;
		if (name === 'reel_stop') name = `clapper_${reelStopCount + 1}` as CnSfxName;
		...the existing body...
	}
```

Change the route to `sfx_reel_stop: { name: 'reel_stop', volume: 0.6, rate: 1 }`. The clappers
average -26 dB RMS against reel_stop's -21.5, so 0.6 is about the old loudness. Another option is
to add `reelIndex` to the `soundOnce` event at `stateGame.svelte.ts` ~51. `reel_stop_block` (the
teased reel) stays as it is.

## 6. SLASH SPIN music (step 5)

Add handlers in the same `subscribeOnMount`:

```ts
		slashSpinStart: () => playBgm('slash'),
```

The free-game loop has to come back when the SLASH SPIN board is done. Where
`bookEventHandlerMap.ts` sets `stateGame.slashSpin = false` inside the free game (~299 / ~324),
broadcast `{ type: 'soundMusic', name: 'bgm_freespin' }`. `playBgm` returns early when that track is
already playing. Leave ~425 alone: that is the end of the feature, which goes to `bgm_main`.

## 7. What the checker checks

The checker reads `Sound.svelte`. Until it points at `bounty_blade/`, the checker takes its
`wild_alchemy/` paths moved to `bounty_blade/` plus the 28 new cues and `bgm_slash`. Once rewired,
a leftover `wild_alchemy/` path fails the check, and new cues that are generated but not wired
are only listed as notes. It also checks:
- format, clipping, peak <= -1 dBFS and RMS per file on one channel;
- loop seams and silent edges;
- lengths on the beats;
- the scatter, tier, clapper and kunai rows and the score-preview pair;
- the win ladder as played;
- music length, level and seam;
- byte identity against 854 sibling audio files;
- near-identity against every same-named sibling file (480 pairs; highest waveform correlation 0.41,
  the gate is 0.5);
- the folder size budget.
