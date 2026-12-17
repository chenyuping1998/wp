# Tunnel Teller — grey interim front end (2026-11-27)

The whole event flow, timing and UI are real; every picture is a grey
placeholder with its name on it, so the delivered art only has to replace files.
Nothing of Pickle Panic is drawn, played or shipped: its art, audio, spines and
display font moved out of `static/` to `design/_inherited_pickle_static/`
(kept for reference, not shipped; delete once the art lands).

## How a placeholder becomes art

`design/make_placeholders.py` writes `static/assets/tunnel/<key>.png`; the asset
registry (`src/game/assets.ts`) points every key at those files. Drop the final
art in under the same file name (or change the registry line) — no component
change. Numbers are never on the art: ore multipliers, coin values, sack
`WILD ×n`, vault and teller values, amounts and the big-win count are printed by
the client. `node design/check_sprite_keys.mjs` fails the build when a drawn key
is not in the registry (it reads dynamic keys too).

| Key(s) | Size | Stands for | Notes for the art |
|---|---|---|---|
| `ttH1`–`ttH4` | 256² | gold lamp, pickaxe, mine cart, gold scales | high symbols; frame acts (house rule C1b) to come |
| `ttL1`–`ttL3` | 256² | gems, gear, rope | low symbols |
| `ttC` | 256² | unflipped ore | flips over 0.5 s (scaleX) after the stop |
| `ttW` | 256² | gold-nugget WILD (a flipped ore) | |
| `ttOrePrize` | 256² | a prize ore (flipped) | the client prints `×n` in its centre — keep the centre clean |
| `ttPOT` | 256² | sack WILD (reels 2–4) | the client prints `WILD ×n` on a plate at the bottom 30% |
| `ttS` | 256² | dynamite scatter | starburst outline so it reads special (house rule C6) |
| `ttBoardWells`, `ttBoardFrame` | 800×480, 880×528 | base board wells, housing (FRAME_SCALE 1.1) | housing is hollow; stageLayout reads its size from FRAME_SCALE |
| `ttBonusBack` | 960×1080 (640×720 units ×1.5) | BONUS board back plate | layout in `constants.ts` `BONUS` |
| `ttUpCOINS` `ttUpGOLDS` `ttUpBULLION` `ttUpPOT` `ttUpKEY` `ttUpTELLER` | 200² | BONUS upper row: copper pile, silver pile, bullion, sack, dynamite (key), teller | multiplier printed on a plate at the bottom 30% |
| `ttLoBRONZE` `ttLoSILVER` `ttLoGOLD` `ttLoPOT` `ttLoTELLER` `ttLoEMPTY` `ttLoLOCKED` | 200² | BONUS lower grid: coins, sack, teller cell icon, empty slot, locked rock | value printed in the centre; silver/gold show copper then flip (1.0 s; reference: 61-frame sequence) |
| `ttVaultClosed`, `ttVaultOpen` | 200×160 | one vault per column | value printed at its centre |
| `ttBgBase`, `ttBgBasePortrait`, `ttBgBonus`, `ttBgBonusPortrait` | 1920×1080 / 1080×1920 | mine, bank vault | placeholders drift + motes move; the real ones come as object layers (house rule) |
| `ttTransitionIn`, `ttTransitionOut` | 1920×1080 | dynamite blast into the vault (6.5 s, swap 3.25 s); vault door closes (3.77 s, swap 1.5 s) | a cover image here; the art is a sequence / video of those lengths |
| `ttPanel`, `ttPanelButton`, `ttPanelButtonHover` | 1000×640, 360×120 | the CONGRATULATIONS panel (entry and settlement share it) and its START / BACK button | words are client text (i18n) |
| `ttWinTier2`–`ttWinTier5` | 1000×360 | BIG / SUPER / MEGA / EPIC WIN plates | the count is client text |
| ~~`ttCastMiner`, `ttCastTeller`~~ | — | **replaced 2026-11-28 by the final cast**: two Spine 4.3 rigs run live (not baked), `static/assets/castSpine43/{miner,teller}/` (`design/build_game_cast.py` packs them from the accepted rigs, `design/measure_cast.mjs` writes `src/game/castMeasure.ts`, `design/check_cast_spine.mjs` gates both in the build) | `Cast.svelte` / `CastFigure.svelte` / `game/castSpine43.ts`; beats → clips in `stateFx.ts` (`CastAct`) |
| `ttSpark`, `ttBurst` | 128², 256² | the spark comet's head, a landing burst | |
| `ttLogo` | 640×240 | logo | |
| `ttUiSpin*`, `ttUiButton*`, `ttIcon*` | 512² / 256² | bar v3 spin disc, ring buttons, icons | MummyBar layout unchanged (house rule D2); its vector palette is grey in `MummyBar.svelte` and `game/uiTheme.ts` |

Fonts: Archivo (display/body) and Anton (figures), OFL, `static/fonts/interim/`.
Bungee (Pickle's display face) is not shipped.

## Sound

The inherited set (Pickle's recordings) is still not shipped. Tunnel Teller has
its own set in `static/assets/audio/tunnel/` (61 effects + 2 music loops,
3.3 MB): AAC 128 kbps `.m4a` (music 112 kbps), the three interface ticks as
16-bit WAV. Every file is an edit of CC0 recordings (Kenney, Freesound, VSCO 2
CE) - no synthesized sound layers; the blasts are layered drums, timpani,
cymbals, rumble and rock debris, the fuses a fire's crackle and a rainstick.
Built reproducibly by the game's audio build outside this repo
(`new-games/tunnel-teller/audio/tools/build_tunnel_audio.py`, with its
licence table, per-file source log and an audition preview).

`src/components/Sound.svelte` plays it on Web Audio (one decode per file, an
effects bus and a music bus, a safety limiter, gesture unlock, `<audio>`
fallback). Its `CUES` map takes every cue name the presentation raises to a
file; nothing in the handlers changed. What a cue does not carry is read from
state there:

| cue / state | what plays |
|---|---|
| `big_win_N` (the final level) | `win_start_2..N` at each tier's threshold (`winTiers` run 2 / 2 / 3 / 3 s), the tier's `win_loop_N` under the count, `win_end` where it lands; music ducked to the screen's end |
| `panel_bonus_in` / `panel_settle_in` | the entrance (3.86 / 3.53 s), then `panel_loop` while `fx.panel.outAt` is null, `panel_out` when it is set (START / BACK) |
| `sack_land` in the BONUS | `sack_land_bonus` (the 1.6 s sack beat) instead of the reel landing |
| `upper_stop` | plus `upper_good_sack` / `_key` / `_teller` when the upper row holds a sack / dynamite / the teller (the largest) - the BONUS expectation beat |
| `dynamite_land_2`/`_3` with `stateGame.teaseReels` set | `tease_loop` until the teased reels stop (or `spark_hit`) |
| `coin_drop`, `sack_collect`, `teller_collect`, `vault_collect` | one `coin_land_*` / `coin_in_*` per coin at the moment its fly lands (`fx.flies`), climbing the G pentatonic; `sack_cinch` when the sack shows its value |
| `stateGame.scene`, `fx.transition` | `bgm_base` (mine) / `bgm_bonus` (vault); out as a transition starts, in at its scene swap |
| turbo | reel stops landing on one frame play once; dynamite landing together play the highest |

Dev: `window.__TT_CUES__` still records every cue; an unknown cue name warns in
the console. `node design/check_audio.mjs` (in the build) fails when a raised
cue - including the templated families `reel_stop_${n}`, `dynamite_land_${n}`,
`big_win_${level}` - has no `CUES` entry, when a contract cue of this list is
not raised, when a mapped file is missing, or when `static/assets/audio/` holds a
file no map names.

Contract cues: `reel_stop_1..5`, `dynamite_land_1..3`, `sack_land`, `ore_land`,
`ore_flip`, `sack_forecast`, `fuse_light`, `spark_fly` (0.84 s), `spark_hit`,
`line_win`, `ore_prize`, `bonus_trigger`, `panel_bonus_in`, `panel_settle_in`,
`transition_in`, `transition_out`, `upper_out`, `upper_stop`, `key_fly`,
`rock_blast`, `coin_drop`, `coin_upgrade`, `sack_collect`, `teller_land`,
`teller_collect`, `vault_open`, `vault_collect`, `bonus_end_flash`, `max_win`,
`big_win_2..5`, UI `ui_press`, `ui_press_spin`, `ui_hover`; music `bgm_base`,
`bgm_bonus` (by scene; `soundMusic` with those names also works).

## Copy

English only for the Tunnel Teller strings (`game/i18nText.ts` new keys,
rules, pay table, buy menu, feature cards). **Pending, all 15 other languages**:
ar, de, es, fi, fr, hi, id, ja, ko, pl, pt, ru, tr, vi, zh. Generic strings
(press to continue, the replay card) keep their 16 inherited translations.
Social words: `node design/check_social_words.mjs` passes (lines are "lines" in
both builds; pay/buy/bet go through `socialTerms.ts` `pick()`).

Player-facing names: Assay Spin (`buy_coin`), Vault Bonus (`bonus`), Grand
Vault (`bonus_plus`) — `socialTerms.ts MODE_NAMES`.

## Build gates

`pnpm --dir wp-banandit/apps/TunnelTeller run build` runs: sync_math_config,
check_assets, check_audio (this game's cue map, 2026-11-28), check_sprite_keys (new), check_reel_motion, check_book_events
(new: every event type in the maths' event_config_*.json has a handler),
check_undefined_refs, check_social_words, check_types, vite build.

Retired with the Pickle art (moved to `design/_inherited_pickle_static/retired_checks/`):
check_audio (Pickle's cue map; replaced by this game's own `design/check_audio.mjs`), check_mesh_wins, check_symbol_frames,
check_symbol_idle (Pickle's symbol rigs and frame acts), slim_assets.py (globbed
`assets/pickle`). Frame acts and symbol idles come back with the new symbols
(house rule C1b) and need their own gates then.

## Timing

`src/game/refTiming.ts` holds every beat (reference timing, SPEC §2). The book
handlers own the clock; components draw state. Measured against the reference in
`new-games/tunnel-teller/qa-1127/` (outside this repo).

## Dev and QA

- `?mock=1&sessionID=dev&rgs_url=mock.local&currency=USD&lang=en[&book=<name>][&skipLoading=1]`
  plays the dev catalogue (`src/dev/devBooks.json`, from
  `design/build_playtest_stub_data.py`): deadSpin, lineWin, orePrize, sackLines,
  twoDynamite, spark, scatter3, baseBigWin, collector, vault, wincap, assaySpin,
  vaultBonus, grandVault, longBonus. Dev only; the production build drops it.
- `design/build_playtest_stub_data.py` also writes the offline play shell's
  `dist/tunnelteller-playtest/stub-data.js` (weighted pools + catalogue).
- Timing / QA harness (kept outside this public repo because it reads the
  reference books): `new-games/tunnel-teller/qa-1127/replay_cdp.mjs` (one book,
  isolated headless Chrome over CDP, event table), `session_cdp.mjs` (rounds back
  to back on one page, the modals, a buy through its menu), `timeline_report.py`.
