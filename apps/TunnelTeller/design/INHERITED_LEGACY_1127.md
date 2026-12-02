# Tunnel Teller — inherited from Pickle Panic (2026-11-27 scaffold)

Every line is resolved (換 replace / 留 keep / 刪 delete) before submission (game-reskin step 6).
Spec: `new-games/tunnel-teller/SPEC.md` (outside this repo). Grey interim state: `design/INTERIM.md`.

Status as of the grey interim (2026-11-27, frontend-presentation): **done** = replaced in code;
**interim** = replaced by a grey placeholder, final art / audio / copy still to come;
**open** = not yet touched.

## Board and mechanic

| Item | Pickle Panic | Tunnel Teller | Status |
|---|---|---|---|
| Board | 5×4, 1,024 ways | 5×3, 50 fixed lines | done |
| Win display | `WinWays.svelte`, `SymbolMeshWin`, `meshWin/*` | `WinLines.svelte` (line drawing after the Hairpin Heat / Bounty Blade pattern), ore prize and win plates | done (deleted the ways pieces) |
| Prize symbol | Sacks/Jars (`SackBadge`, `BanditCollect`, `chefMeter`) | ore flip (`coinReveal`) to a nugget WILD or a 2–30× prize ore, ore prize paid at once | done (deleted) |
| Wild | Bandit/Cook collector | sack WILD on reels 2–4, `WILD ×n` (`potMultiplier`) | done |
| Feature | Free Spins + meter | hold-and-win BONUS: `BonusBoard.svelte` (upper row, 6×4 grid, vault row, RESPINS / TOTAL), `BonusPanel.svelte` (START / BACK) | done |
| Scatter | `ScatterBurst`, `ScatterDing` | dynamite, glow, tease, the spark top-up (`cloverKey`) | done (deleted) |
| Bet modes | `betModeMeta.ts` (base, bonus, superbonus) | base, buy_coin (Assay Spin), bonus (Vault Bonus), bonus_plus (Grand Vault) | done |
| Win levels | `winLevelMap.ts` (10 levels) | 5 levels, 25/50/100/200×, count from zero | done |
| Book events | `typesBookEvent.ts`, `bookEventHandlerMap.ts` | every event of `game_events.py`, gated by `design/check_book_events.mjs` | done |
| Math config | `config.ts` (synced from PicklePanic) | `design/sync_math_config.mjs` reads config_fe + game_config.py | done |
| Resume (`createBonusSnapshot`) | meter + free-spin counter | BONUS board from the last reveal, vault and counter events | done, **unverified** (no resume test run) |

## Presentation

| Item | Status |
|---|---|
| Symbol art, layered symbols (`symbolLayers.ts`, `LayeredSymbol`) | interim (deleted; grey `ttH1`… placeholders) |
| Symbol motion tables (`symbolFrameAct.ts`, `symbolAccessoryMotion.ts`, `idleLife`) | open — deleted; frame acts / idles come with the new symbols (house rule C1b) |
| Cast rig (`picklePepper`, `castRig.ts`, `Mascot.svelte`) | replaced (deleted; 2026-11-28 the final miner / teller Spine 4.3 rigs, run live through the same vendored 4.3 runtime as Static Shift: `src/vendor/spine-core-4.3.13/`, `game/castSpine43.ts`, `components/CastFigure.svelte`, `components/Cast.svelte`) |
| Backgrounds and moving objects (`bg_*`, `bgobj_*`, `BackgroundFx.svelte`) | interim (grey mine / vault plates that drift, moving motes) |
| Transition (`Transition*.svelte`) | interim (grey cover with the reference lengths) |
| Big-win art (`WinTierArt`, `BigWinFx`, `MaxPlaque`) | interim (`BigWin.svelte`, grey tier plates) |
| Logo (`PickleLogo.svelte`, `logoLetters.ts`) | interim (`ttLogo`) |
| Sounds (`static/assets/audio/pickle`, `sounds.json`, `Sound.svelte`, `sound.ts`) | interim — muted; cue list in INTERIM.md; Pickle audio not shipped |
| Fonts (`static/fonts/*`, `fonts.ts`, `app.html`) | interim — Archivo / Anton (OFL) in `static/fonts/interim`; Bungee not shipped |
| Palette / theme (`uiTheme.ts`, `gradientFill.ts`) | interim — grey (`uiTheme.ts` rewritten; gradientFill deleted) |
| Per-symbol display scale and layout constants (`constants.ts`, `stageLayout.ts`) | done for 5×3 + BONUS (`FRAME_SCALE` 1.1 for the placeholder housing; re-measure with the real frame) |
| Bet bar v3 (`MummyBar`, `mummyBarGeometry`, `pickleUi/*`) | kept (D2), greyed; folder renamed `gameUi/`, vite plugin `game-private-ui`, `PickleUI` → `GameUI` |
| Studio loader (`WildPartyLoader.svelte`) | kept |
| Social terms (`socialTerms.ts`) | done (mechanism kept, strings rewritten for a lines game) |
| Static Pickle art / audio / spines / Bungee | moved to `design/_inherited_pickle_static/` (not shipped; delete when the art lands) |

## Copy

| Item | Status |
|---|---|
| `i18nText.ts`, rules (`ModalGameRules`), paytable (`ModalPayTable`), buy menu (`ModalBuyBonus*`), feature cards, replay intro | done in English; **15 other languages open** (INTERIM.md) |
| Game description (`design/GAME_DESCRIPTION.md`) | open (not copied) |

## Tooling

| Item | Status |
|---|---|
| `design/ship.sh` | open — still Pickle's: win cap (1e4 → 15,000), contamination word list, steps that read Pickle art |
| `design/sync_math_config.mjs` | done |
| `design/check_assets.mjs` | done (re-pointed to `static/assets/tunnel`) |
| `design/check_audio.mjs`, `check_symbol_frames.mjs`, `check_symbol_idle.mjs`, `check_mesh_wins.mjs`, `slim_assets.py` | retired to `design/_inherited_pickle_static/retired_checks/` (they model Pickle art) |
| `design/check_reel_motion.mjs`, `check_social_words.mjs`, `check_undefined_refs.mjs`, `check_types.mjs`, `check_math_bundle.py` | kept (`check_math_bundle.py` not re-run) |
| `design/check_sprite_keys.mjs`, `check_book_events.mjs` | new |
| `design/build_playtest_stub_data.py`, `playtest_stub.js` | stub data done (reads publish_files, catalogue); `playtest_stub.js` comment still says Hot Miami (harmless) |
| `design/make_replay_harness.mjs` | open — reads `src/stories/data` (does not exist); the dev mock (`?mock=1`) covers replay for now |
| `design/build_cover_art.py`, `design/build_tunnel.mjs` | kept (generic) |
| `vite.config.js` | plugin renamed; `server.fs.allow: ['static']` kept |
| `design/WORK_IN_PROGRESS` | kept: keeps `ship.sh` from packaging |
