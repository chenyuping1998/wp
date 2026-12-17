# Bounty Blade frontend conversion — brief (2026-11-14)

This app folder is a copy of the sibling game Wild Alchemy (6x6 board, wide reels, block merging,
character-to-WILD conversion, ladder HUD). Only the package name and the dev port (3064) were changed.
The job is to turn it into Bounty Blade's presentation. Stone is asleep: nobody answers questions, so
decide, write the decision down in `HANDOFF.md`, and keep going.

Read first: `/Users/stone/stake-engine/new-games/bounty-blade/SPEC.md` (sections 1, 2, 6), this app's
`design/INHERITED.md` and `HANDOFF.md`, and `src/game/duelTimeline.ts`.

## Rules of the house

- `wp-bounty` is a checkout of a PUBLIC repo. Comments and names say "the reference game" at most:
  no reference-game title, no protocol or reverse-engineering detail.
- No git commit, no push, no upload. Do not touch other apps. Shared `packages/` only if unavoidable,
  and list every such change in `HANDOFF.md`.
- 8 GB Mac. One heavy thing at a time. Before starting the dev server or any headless browser run
  `pgrep -f "bounty_blade/run.py"`; if it prints a pid the math simulation is still running: keep
  editing code and try again later. Stop the dev server when you finish. Never run a build and a
  browser at the same time.
- Nothing from the reference game's assets goes in. Art that has not arrived yet is a grey
  placeholder and is listed in `design/INTERIM.md`.
- No emoji in the UI, numbers never sit on illustration, hover lights a button's own plate (never a
  white box).

## The game (what the events mean)

Board: 5 reels x 5 rows, 19 fixed paylines, books carry one padding row above and below (so
`reveal.board[reel]` has 7 symbols and every row index in every event is 1-based for the first
visible row). Cells are 3:2 (wider than tall). Symbols: `H1`-`H5`, `L1`-`L4`, `W` (WILD), `FIRE`
(VOLLEY), `VS` (DUEL), `KILL` (SLASH), `S` (bounty scatter).

Events of one board, in order:

```
reveal        {board, paddingPositions, gameType: basegame|freegame, anticipation: number[5]}
fireReel*     {reel, multiplier, wilds: [{reel,row}...]}      // VOLLEY: reel expands, shows xN, throws at wilds one by one in this order, each becomes W
duelReel*     {reel, symbol: "VS"|"KILL", multiplier, expanded} // expanded=false: nothing is played, symbol stays small
winInfo?      {totalWin, wins: [{symbol, kind, win, positions, meta:{lineIndex, multiplier, winWithoutMult, lineMultiplier, reelMultipliers:[{reel,multiplier}]}}]}
setWin?       {amount, winLevel: 1|2|3|4}   // 1 regular, 2 BIG >=25x, 3 SUPER >=50x, 4 MEGA >=100x. No fifth level.
setTotalWin   {amount}
```

Round: base board, then `freeSpinTrigger {totalFs:10, positions, bonusType:"FG"|"SFG"}` if any;
each free spin `updateFreeSpin {amount, total}` then a board; free game: `freeSpinRetrigger
{totalFs, positions}` (+2 / +4); super free game: `duelProgress {added, points, positions}` (meter
shows points % 6), `freeSpinRetrigger {totalFs, positions: []}` (+3) once per unlock, then per
unlock `duelSpin {count, level, kills}` followed by one extra board (no `updateFreeSpin`, only KILL
symbols, `anticipation` [1,2,3,4,5]); `freeSpinEnd {amount, winLevel}`; `finalWin {amount}`.
`wincap {amount}` can appear after a `winInfo` when 20,000x is reached: everything after it is
skipped by the math, show the cap banner and stop.

An expanded FIRE / VS / KILL reel is five WILD cells that all carry its multiplier; a line's
multiplier is the sum of the multipliers of the expanded reels inside its winning run.

Amounts are bet multiples x100.

Bet modes: `base` (1x), `buy_fire` (60x, one spin with one VOLLEY of at least two throws), `buy_vs`
(60x, one spin with two DUELs), `bonus` (100x, free game), `super_bonus` (200x, super free game).
Player-facing names: VOLLEY, DUEL, SLASH, SLASH SPIN, BOUNTY HUNT (free game), SUPER BOUNTY HUNT.

Dev books: `src/dev/devBooks.json` was regenerated from this game's math
(`math-sdk/games/bounty_blade/design/make_dev_books.py`); categories: baseNoWin, baseWin,
baseScatter2, baseVolley, baseVolleyTwo, baseDuelShown, baseDuelIdle, baseDuelTwo, midWin, bigWin,
superWin, megaWin, buyVolley, buyDuel, bonus, bonusRetrigger, superNoSlash, superSlash1,
superSlash2, superSlash3, naturalFg, naturalSfg, wincap. `src/dev/mockRgs.ts` still names the old
categories and has to follow.

## Timing (normal speed; turbo values in SPEC 2.1 and the table below)

- Spin: all five reels start together, the first stops about 1.0 s in, then one every 0.3 s,
  left to right; landing bounce as the app has it. No win: next spin possible at about 2.3 s.
  Turbo: all five stop together about 0.4 s in.
- Line wins: board dims, winning lines grow left to right, amount on the line, WIN field jumps to
  the total. All lines of one symbol together; a second symbol 0.3 s later. A plain line win ends
  about 3.4 s after the spin started (turbo 1.6 s).
- Scatter tease: when two scatters are down, every later reel (anticipation 1, 2, 3) is framed by
  a flame frame ONE AT A TIME and spins 1.5 s longer. SLASH SPIN: all five framed from the start,
  each frame removed as its reel stops. Turbo: no extra spin time.
- VOLLEY (`fireReel`), from the moment all reels have stopped: +0.2 s the cell grows into the whole
  reel; +0.6 s a flame frame around the reel; multiplier slams in 1.37 s after the reel expanded
  (turbo 0.52 s); throws start 1.0 s after the multiplier, one every 0.4 s (turbo 0.2 s), each thrown
  cell bursts and becomes W; 0.4 s after the last throw the lines are drawn. Two VOLLEYs: left one
  completely, then the right one, lines once at the end. The reel stays expanded until the next spin.
- DUEL (`duelReel`, symbol VS, expanded): exactly `src/game/duelTimeline.ts`; a swirl on the cell
  for 0.2 s first. The book gives the winner's multiplier only: the loser's is drawn by the client
  from the weights 2:29 4:27 5:25 6:23 7:21 8:19 9:17 10:15 15:13 20:11 25:9 50:7 75:5 100:3 200:1
  with a generator seeded from the book id and the board index (replays must be identical); it may
  be larger than the winner's. Which side wins is not in the book either: seed it the same way
  (top = ronin wins, bottom = rival wins). Two DUELs: left to right, lines once at the end.
  Turbo: the whole duel plays at 2.65x speed.
- SLASH (`duelReel`, symbol KILL, expanded): reel grows 0.4 s after the reels stop, multiplier
  flips up from below 2.42 s after that (turbo 1.21 s), next KILL starts 0.56 s later (turbo 0.28),
  each takes about 3.2 s. Art is on order: grey interim panel.
- Score preview: when `setWin.amount` of the board is >= 100x, the board's outer frame burns for
  1.7 s after the reels stop and before any reel presentation; >= 500x a second, bigger grade with
  a short screen shake. Turbo: 0.7 s.
- Win presentation: < 10x lines only; 10x-25x a large number counts up in the middle of the board
  for at most 1.5 s then holds 0.7 s; >= 25x the number counts to 25x on the board, then the
  big-win screen: each level takes 3.0 s, the number stops exactly on the level boundary (25x, 50x,
  100x) before the next level, holds 1.0 s at the end, closes in 0.25 s.
- Free game entry: scatters flash about 1 s, one flies to the centre, full-screen transition about
  1.2 s, panel "10 FREE SPINS" waits for START (autoplay presses it), scene changes. Retrigger:
  scatters fly to the spin counter, total +2 / +4. SLASH SPIN unlock: reward panel grows in, holds
  2 s, shrinks into the meter, counter +3, flame line along the bottom of the board, the five framed
  reels spin. Outro: full-screen panel with the total and BACK.

## What exists

- `static/assets/sprites/bountyBlade/symbols/*.png` (384 px): H1, H4, W, FIRE, VS, S are picked
  art with code-drawn lettering; L1-L4 are code-drawn tags (final on purpose: low symbols recede);
  H2, H3, H5, KILL are grey INTERIM plates.
- `static/assets/sprites/bountyBlade/duel/`: four pixi spritesheets (`ronin_strike`,
  `rival_strike`, `ronin_falls`, `rival_falls`, 15 frames each named `<action>_00`..`_14`, every
  frame with `anchor`; art is 2x) and four stills (`standoff_ronin`, `standoff_rival`,
  `victory_ronin`, `victory_rival`). How they are staged: the offline render
  `/Users/stone/stake-engine/new-games/bounty-blade/art/2026-11-13-duel-frames/review/build_duel.py`
  (approved by Stone as video; reproduce its staging, including the camera follow `DUEL_TRACK`
  and that only the winner may stick out of the reel sideways, never into the other half).
- `static/assets/sprites/bountyBlade/bg_mg_interim.png`: a 1672x941 style-frame background, INTERIM.
- Side characters, final backgrounds, frame, logo, bar dress, big-win art: on order. Keep the
  existing scene engine and bar; put neutral grey interim art where the old game's art would show
  (Stone's rule: new art not here yet = greyscale interim, never the source game's art).

## Order of work (each step ends runnable)

1. Board: 5x5, 3:2 cells, standard padded reels (the sibling app `wp-alchemy/apps/HardTime` still
   has the ordinary padded reel this app was forked from, if that is quicker to bring back than to
   bend the wide-reel code), the 14 symbols, reveal with the stop timing above, line wins,
   WIN / total counters, `finalWin`. Remove what only the old game used (wide reels, blocks, merge
   paths, wild transfer, ladder HUD) once nothing imports it.
2. Features flow: free game and super free game entry / counter / retrigger / end with interim
   panels, SLASH SPIN meter (6 pips) and unlock, `wincap`.
3. DUEL reel component from the duel assets and `duelTimeline.ts`; `expanded:false` plays nothing.
4. VOLLEY reel (interim figure panel) with the real throw / WILD timing; SLASH reel interim.
5. Win presentation tiers (10x number, three big-win levels), score preview.
6. Five bet modes in the buy menu and `betModeMeta`; rules / paytable text can stay for a later pass
   but must not show the old game's rules: put a short correct English text.

## Verify (when the simulation is no longer running)

Dev server: launch config `bountyblade-dev` (`pnpm --dir wp-bounty/apps/BountyBlade run dev`, port
3064). Play every dev-book category to the end at 1440x900; no console errors, no hang, the WIN
field equals `finalWin`. Save screenshots of: idle board, a line win, a VOLLEY mid-throw, a DUEL at
stand-off / after the flash / winner portrait, a free-game board, a SLASH SPIN, a big win, under
`/Users/stone/stake-engine/new-games/bounty-blade/qa/1114/`. A hidden browser pane throttles
timers: measure timing only in a visible or headless-CDP page, and say which you used.

## Report

Update `HANDOFF.md` (what works, what is interim, what is not done, decisions taken) and
`design/INHERITED.md` (mark the rows you resolved), then reply with: steps finished, how each was
verified and where the evidence is, what is still broken or unverified, every file outside this app
folder you changed.
