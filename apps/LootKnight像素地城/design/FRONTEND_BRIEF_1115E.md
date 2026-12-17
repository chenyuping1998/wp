# Bounty Blade frontend, round E — frame-by-frame big reaction for the side characters (2026-11-15)

The side characters are Spine 4.3 rigs (round D, `HANDOFF.md`). Their `win_big` clip is small. Stone
approved a hand-drawn replacement: 15 drawings per character (ronin: iaido draw → level cut → hold →
flick → sheathe; kunoichi: head snap → wind-up → throw → follow-through → fresh kunai from the
holster → spin it → rest). Review video: `/Users/stone/stake-engine/new-games/bounty-blade/art/2026-11-15-orders/review/big_reactions_15.mp4`.
Method and conventions: `/Users/stone/stake-engine/wp/.claude/skills/game-reskin/references/frame-animation.md`
(read sections 6–9) and the existing players `src/components/DuelReel.svelte`, `VolleyReel.svelte`,
`src/game/duelTimeline.ts`, `volleyTimeline.ts`.

Read first: `HANDOFF.md` round D, `src/components/CastSpine.svelte`, `src/components/Cast.svelte`,
`src/game/castRig43.ts`, `src/game/castSpine43.ts`.

## Assets (already in the app)
`static/assets/cast43/bigwin/{ronin,kunoichi}_win_big.{json,webp}` — pixi spritesheets, 14 frames each
(`<action>_00` … `_13`), every frame has `anchor` = the point between the feet on the ground line.
- Frames are in **rig orientation** (they look toward +x like the rigs). Put the sprite in the SAME
  mirrored container as the rig so it is flipped exactly like the rig. Verify on a native-size head
  crop that the face looks at the board.
- Size: 1 atlas px = **2.572** skeleton units (ronin), **2.525** (kunoichi). The anchor goes on skeleton
  (0, 0) (the point between the feet). These come from fitting the rig's own rest drawing
  (`assembled.png`) to frame 0, so frame 0 should sit on top of the rig's idle frame 0. Check it:
  freeze the rig at idle t = 0, screenshot; show sprite frame 0 instead, screenshot; the two must
  match within ~3 game px (hat/head, hands, feet, sash). If they do not, correct with a measured
  per-character offset/scale constant and write the numbers in HANDOFF.
- Frame 0 and the end are the rest pose: frame 0 is a copy of the rig's rest drawing; after the last
  frame the rig comes back at idle t = 0 (no mix, so the swap is invisible).

## Timing (60 fps holds, one entry per frame; put them in a `castBigTimeline.ts`)
- ronin `[10, 4, 8, 3, 4, 2, 2, 2, 22, 3, 8, 4, 6, 4]` then back to the rig (≈ 1.37 s)
- kunoichi `[8, 4, 6, 4, 8, 2, 3, 2, 8, 4, 6, 4, 14, 5]` then back to the rig (≈ 1.30 s)
Pick the table by the number of frames in the atlas (do not hard-code 14 elsewhere). Turbo: same
speed (reactions keep their own length, nothing waits for them — as round D).

## Behaviour
- The `winBig` cue (wins ≥ 10x, and FG end ≥ 10x — round D wiring stays) plays this sequence
  INSTEAD of the rig's `win_big`. Hide the rig's meshes while it plays (keep the rig ticking idle
  hidden or restart it at t = 0 at the end — whichever gives an invisible swap back), then show the
  rig at idle t = 0. A cue arriving during it: `watch` waits until it ends; another `winBig` restarts
  it. The fade-in/fade-out of the whole figure, the contact shadow and the hidden-in-portrait rules
  apply to the sprite too (it is part of the figure).
- No blink can happen during it (the blink is in the rig's idle at 2.6 s; restarting at t = 0 is fine).
- Code effects (never drawn into the art; all inside the side band — the board, frame, bar, counter,
  meter and logo are never covered, rule `Cast never overlaps board`):
  - ronin: a steel-white crescent slash arc following the blade from the "blade fully out" drawing
    to the "hold" drawing (frames 5–8), fading out over 16 frames; a 2-frame white flash on the
    drawing where the blade first comes out level (frame 6).
  - kunoichi: on the release drawing (frame 6, arm straight out, hand open) a kunai flies from the
    hand toward the board, short and fast (≈ 0.15 s), and vanishes with a small glint at the band's
    inner edge. Use the game's existing kunai art (the VOLLEY kunai sprite) at a size that matches her
    hand. It must not enter the board.
- Extents: the drawings reach further toward the board than the rig does (in frame px from the anchor,
  toward / away / height: ronin rest 229 / 247 / 895 → max 436 (blade at the hold) / 349 / 902;
  kunoichi rest 181 / 203 / 897 → max 367 (arm at release) / 231 / 897). Measure them in skeleton
  units, add them to the figure's measured extents, and see what the band placement does. If fitting
  them shrinks the figure by **8 % or less** at 1920×1080 and 1440×900, do it. If it would shrink more,
  do NOT ship a shrink: keep the size, let the existing band mask clip the reach at the band's inner
  edge, and report the numbers with screenshots (the coordinator will ask Stone).

## Rules (unchanged)
Public repo: comments say "a sibling app" / "the reference game" at most. No commit, push or upload,
do not run `design/ship.sh`. 8 GB Mac: dev server + ONE headless Chrome at most, no build while a
browser is open; `pgrep -fl "headless"` first (pid 2943 is someone else's). Stop your server and
browser at the end. Do not edit anything under `new-games/bounty-blade/art/` (read only).

## Verify (evidence in `/Users/stone/stake-engine/new-games/bounty-blade/qa/1115e/`)
Headless CDP as in round D (`qa/1114d/tools`: `cdp_lib.mjs`, `castq.mjs`, `idle_cues.mjs`, `blink.mjs`).
- The overlay check above (rig idle 0 vs sprite frame 0), both characters, native crops.
- At 1920×1080 and 1440×900, base game (ronin) and a free game (kunoichi): the sequence caught at
  every drawing (time frozen per frame) as one contact sheet each, plus the slash arc / flash / flying
  kunai frames; the overlap check on every shot (zero overlap with board, frame, bar, counter, meter,
  logo); the swap back to the rig (last drawing vs rig idle 0).
- Play dev books `megaWin` and `bonus` once at 1440×900: WIN = finalWin, zero console errors, the
  sequence plays at the big win.
- 1280×960, 1024×768, 390×844: figure absent as before, zero errors.
Then, browsers closed: `node design/run_svelte_check.mjs` (0 errors) and `pnpm run build` gates.

## Report
Append a round-E section to `HANDOFF.md`. Reply with: what is wired, the overlay numbers, the extents
decision (shrink % or clipped), evidence paths, what is not done, files changed outside the app.
