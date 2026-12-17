# Bounty Blade frontend, round B — put the delivered art on screen (2026-11-14 02:25)

Round A (see `HANDOFF.md`, section "2026-11-14 — frontend-presentation") turned the app into this
game's rules and events with grey interim art. All the real art has been delivered since and is
cut into `static/assets/sprites/bountyBlade/` (`design/ASSETS_1114.md` lists every piece and how
it is meant to be used; `manifest_1114.json` has sizes). Round A left never-compiled drafts in
`design/drafts_1114/`. This round wires the art and proves it on screen. Stone is asleep: nobody
answers questions; decide, write the decision into `HANDOFF.md`, keep going.

Read first: `HANDOFF.md`, `design/ASSETS_1114.md`, `design/INTERIM.md`, `design/drafts_1114/*`,
`src/game/volleyTimeline.ts`, `src/game/slashTimeline.ts`, and `design/FRONTEND_BRIEF_1114.md`
(house rules, events, timing: all still valid).

## Rules (unchanged, repeated because they were broken once)
- Public repo: comments say "the reference game" at most. No commit, no push, no upload. Do not
  touch other apps; shared `packages/` only if unavoidable, listed in `HANDOFF.md`.
- 8 GB Mac: ONE heavy thing at a time (dev server + one headless Chrome is the maximum; never two
  browser batches, never a build while a browser is open). Check `pgrep -fl "headless"` before
  starting a batch and wait for your own previous batch to exit. Stop the dev server and your
  browser when you finish. Do not kill processes you did not start.
- Files that belong to the coordinator this round, do not edit: `src/game/rulesText.ts`,
  `src/game/rulesCommon.ts`, `src/game/symbolIdleMotion.ts`, `src/game/symbolLandMotion.ts`,
  `src/game/symbolWinMotion.ts`, `src/components/ModalPayTable.svelte`,
  `src/components/ModalGameRules.svelte` (and `design/drafts_1114/rulesText.ts` is superseded by
  `design/RULES_DRAFT_EN.md`). If one of them stops the app from compiling, make the smallest fix
  and say so.
- No emoji, numbers never sit on illustration (they go on a plate or clean paper), hover lights a
  button's own plate, the cast never overlaps the board, nothing from the source game stays visible.
- Screenshots are evidence only if taken from the build you are reporting. Keep them; do not
  delete evidence.

## Order of work (each step ends runnable and with screenshots in `new-games/bounty-blade/qa/1114b/`)
1. **Feature reels on real art.** Register the keys of `drafts_1114/newkeys.txt` plus the
   `volley/` sheets, bring in `VolleyReel.svelte`, `SlashReel.svelte`, `flameFrame.ts` from the
   drafts, make them compile and follow `volleyTimeline.ts` / `slashTimeline.ts` exactly
   (`new-games/bounty-blade/art/2026-11-14-full-order/review/slash_stage.jpg` shows five moments
   of the SLASH reel at those numbers). Play `baseVolley`, `baseVolleyTwo`, `buyVolley`,
   `superSlash1`, `superSlash2`, `superSlash3`. Shots: VOLLEY kneel / fans out with multiplier /
   mid-throw with a blade in the air / after the last throw; SLASH doors closed / open calm /
   startled / cut flash / slumped with multiplier.
2. **Scene, frame, logo, side characters.** Three scenes (`scene/mg`, `scene/fg`, `scene/sfg`):
   base plate + object layers placed and animated with the existing SceneLife engine
   (`sceneLayout.json`), at least three self-moving things per scene; scene changes with the game
   type (free game = fg, super free game = sfg). `hud/board_frame_1120x735.png` around the board
   (its opening is the board). `hud/logo.png` on the loading screen, the opening card and the
   corner. Side character stills on the RIGHT of the board, facing it: `people/ronin.png` in the
   base game as drawn, `people/kunoichi.png` mirrored in both free games; slow breathing only.
   Layout follows the approved style frame
   (`new-games/bounty-blade/art/2026-11-13-styleframe-duel/picked/STYLEFRAME.jpg`: at 1920x1080
   the board sits left of centre and the character fills the right band). At 16:10 and 4:3 keep
   the board as large as round A had it and shrink the character into what is left; if less than
   about 130 px of band is left, do not draw the character. Shots: idle board in each of the three
   scenes at 1920x1080 and 1440x900.
3. **HUD dress.** Bet bar v3 plates and icons from `hud/` (no source-game HUD art may stay
   registered), buy menu with FOUR cards (VOLLEY 60x, DUEL 60x, BOUNTY HUNT 100x, SUPER BOUNTY
   HUNT 200x; `drafts_1114/patch_buy.py`, `buyIcon.ts`; cards use `buy_plate` / `buy_plate_lit`,
   icons: the FIRE and VS symbols for the two spin buys, `buy_icon_fg` / `buy_icon_sfg` for the
   features), free-spin counter on `fs_counter.png`, SLASH SPIN meter on `meter_holder` with
   kunai pips and the unlock panel on `scroll_panel.png`, free-game intro / outro and retrigger on
   `panel.png`, transition with the three wanted posters, big-win screens from `drafts_1114/Win.svelte`
   on `win_*_bg.jpg` with `win_title_plate.png` and the three people (BIG fox, SUPER butcher, MEGA
   boss), flame frames from `fx/flame_0..7.png`. Fix the unreadable BUY BONUS tag on the opening
   card. Shots: bar idle and with a hovered button, buy menu, free-game intro panel, free-game
   board with counter, SLASH SPIN meter mid-way and the unlock panel, each big-win level, outro.
4. **Finish the books round A did not run**: `superSlash1:1`, `superSlash2`, `superSlash3`,
   `naturalFg`, `naturalSfg`, `wincap`, then every category once in turbo. WIN field must equal
   `finalWin`, zero console errors.
5. **Portrait 390x844**: idle, a line win, a DUEL, a VOLLEY, the buy menu, a big win. Nothing
   overlaps, nothing is cut, text is readable.
6. With every browser closed: `pnpm --dir <app> run check` (svelte-check) and one production
   build; fix what they report. Then delete from `src` registration (not from disk) every
   source-game asset key that is no longer used, and update `design/INTERIM.md` (it should list
   only audio, symbol motion tables and the side-character rigs when you are done).

## Tools
`new-games/bounty-blade/qa/1114/tools/play_books.mjs` (headless CDP player, `--shots`, `--size`,
`--turbo`) and `cdp_lib.mjs`. Dev server: launch config `bountyblade-dev` (port 3064); playtest
URLs need `?rgs_url=stub.local&sessionID=playtest` when a dist build is opened.

## Report
Update `HANDOFF.md` (append a round-B section: what works, what was verified and where the
evidence is, what is not done, decisions) and `design/INTERIM.md`. Reply with: steps finished,
evidence paths per step, what is still broken or unverified, every file outside the app you
changed. Say plainly if a step was only written and never run.
