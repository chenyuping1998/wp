# Bounty Blade frontend, round D — side characters as Spine 4.3 rigs (2026-11-14)

The two side characters are pictures with a breathing scale today (`src/components/Cast.svelte`).
They become spine-motion-kit rigs run on the vendored spine-core 4.3.13. Stone decided: rigs now
(idle + small reactions); bigger reactions will be drawn frame by frame later.

Read first: `HANDOFF.md` (rounds B and C), `src/components/Cast.svelte` (current placement rules:
they stay), and the sibling's working implementation of exactly this:
`/Users/stone/stake-engine/wp-alchemy/apps/WildAlchemy/src/components/CastAlchemy.svelte` and
`Cast.svelte` there.

## What is already in this app (ported by the coordinator, compiled, never run)
- `src/game/castSpine43.ts` (the 4.3 player: region attachments, one mesh per attachment),
  `src/game/castRig43.ts` (`loadCast('ronin' | 'kunoichi')`, measures every clip),
  `src/vendor/spine-core-4.3.13/`.
- `design/build_game_cast.py`: crops and packs the kit output into
  `static/assets/cast43/<who>/{cast.json, cast_atlas.json, cast_atlas.png}` (texture prefixes
  `bb43mg_` ronin, `bb43fg_` kunoichi; skips a figure whose rig does not exist). Run it with
  `/Applications/anaconda3/bin/python3 design/build_game_cast.py`.
- Rig sources (two agents are still polishing them; the files are complete and usable now, and
  re-running `build_game_cast.py` later picks up the final versions without code changes):
  `/Users/stone/stake-engine/new-games/bounty-blade/art/2026-11-14-side-cast/ronin/ronin_spine/ronin.json`
  and `.../kunoichi/kunoichi_spine/kunoichi.json`. Clips in both: `idle` (4 s loop), `win_small`,
  `win_big`, `watch`, `watch_loop`, `watch_end`, `enter`. Read the clip list from the rig; play the
  nearest one a rig has if a name is missing.

## Facing: BOTH rigs are drawn looking toward the viewer's RIGHT and both are MIRRORED in the game
The characters stand in the band RIGHT of the board and must face it. In rig space the board is on
the viewer's right for both (the kunoichi's art was mirrored for the template; the ronin's face
looks right in his drawing). So the game draws both with `scale.x` negative. Measure the clip
extents accordingly (what was the rig's right reach is the reach TOWARD the board after
mirroring). Verify on a screenshot at native size that nose and eyes point at the board.

## Build
1. Atlases registered in `src/game/assetsBounty.ts` (spriteSheet, like the sibling's
   `waCast43*` entries), one per figure.
2. `Cast.svelte` → the rig player (keep the file name or split out `CastSpine.svelte`): the ronin
   in the base game, the kunoichi in both free games, swapped when the scene changes. Placement
   rules stay exactly as today: in the band right of the frame's ink edge and of the bet bar's
   right end with the same gaps, feet on the same floor line, never taller than today's limit,
   under the free-game counter / SLASH SPIN meter when they sit in that band, not drawn in
   portrait and when the band is under 130 canvas px. The figure must fit the band over ALL its
   clips (use the measured extents), never over the board, the bar or the corner logo. A soft
   contact shadow under the feet (ink #1b1a1f at low alpha), hidden when the figure is hidden.
   The whole figure fades as one picture when it appears or goes (flatten first: the rig is many
   overlapping layers; see the sibling's AlphaFilter note).
3. Cues (a small cue state in `stateGame.svelte.ts`, fired from `bookEventHandlerMap.ts` /
   existing presentation code; no timing constants copied into the figure):
   - `idle`: always, looping.
   - `enter` → `idle`: when the board first appears after the opening card, and each time the
     character changes (free-game entry: kunoichi enters; back to the base game: ronin enters).
   - `watch` → `watch_loop` (held) → `watch_end` → `idle`: during a scatter tease (from the second
     scatter landing until the reels have stopped) and for as long as a VOLLEY, DUEL or SLASH
     reel presentation runs.
   - `win_small` → `idle`: an ordinary line win (win level 1, below 10x), once per board, when the
     lines are drawn.
   - `win_big` → `idle`: wins of 10x and more, when the big number / first big-win level starts.
   A cue that arrives while another reaction plays replaces it with the default 0.16 s mix;
   `watch_loop` always leaves through `watch_end`. Turbo: reactions keep their own length (they
   are short), but a new spin never waits for the figure.
4. The pictures `people/ronin.png` and `people/kunoichi.png` are no longer used by the side band
   (the ronin picture is the OLD, shorter drawing). Remove their registration if nothing else uses
   them; the big-win screens keep fox / butcher / boss.

## Rules (unchanged)
Public repo: comments say "a sibling app" / "the reference game" at most. No commit, push or upload,
do not run `design/ship.sh`. 8 GB Mac: dev server + ONE headless Chrome at most, never two batches,
no build while a browser is open; `pgrep -fl "headless"` first (pid 2943 is someone else's). Stop
your server and browser at the end. Do not edit anything under
`new-games/bounty-blade/art/2026-11-14-side-cast/` (other agents are working there).

## Verify (evidence in `/Users/stone/stake-engine/new-games/bounty-blade/qa/1114d/`)
Headless CDP as in rounds B/C (`qa/1114c/tools`, `qa/1114b/tools`). At 1920x1080 and 1440x900:
- idle: 6 frames 0.5 s apart in the base game and in a free game (followers visibly moving,
  figure not sliding), native-size crop of the head proving the face points at the board;
- each cue caught in action: `enter` (3 frames), `win_small`, `win_big`, `watch_loop` during a DUEL
  and during a scatter tease, the character change at free-game entry and exit;
- no overlap with board, frame, bar, counter, meter, logo in any of them;
- 1280x960, 1024x768 and 390x844: the figure is absent and nothing else moved.
Then, browsers closed: `node design/run_svelte_check.mjs` (0 errors) and `pnpm run build` gates.
Play dev books `baseWin`, `baseDuelShown`, `baseVolley`, `bonus`, `superSlash1`, `megaWin` once at
1440x900: WIN field equals `finalWin`, zero console errors.

## Report
Append a round-D section to `HANDOFF.md`. Reply with: what is wired, the evidence paths, anything
about the rigs themselves that looks wrong in the game (frame, place: the rig agents need it),
what is not done, files changed outside the app.
