# Bounty Blade frontend, round C — fix the self-check findings (2026-11-14 05:50)

The packaged build went through the official Engine self-check (48 PASS, 2 FAIL, 10 AT RISK).
Full report with evidence paths and reproduction steps:
`/Users/stone/stake-engine/new-games/bounty-blade/qa/SELF-CHECK-20261114.md` (evidence under
`new-games/bounty-blade/qa/selfcheck-1114/`). Read it first, then `HANDOFF.md` (round B section).
This round fixes the list below in source and proves each fix with a screenshot or a log. Stone is
asleep: decide, record the decision in `HANDOFF.md`, keep going.

Since round B the coordinator changed, in source only (not in the build the self-check tested):
`src/game/rulesText.ts` (strings changed, `limits` added, `tiers[0]` is one sentence longer),
`rulesCommon.ts`, `betModeMeta.ts` (summaries and the buy-confirm paragraph now come from
rulesText, 16 languages), `ui/IntroFeatures.svelte` (panel bodies come from rulesText: finding
H17 is already fixed, just verify it in German and Arabic), `duelPick.ts`, `LoadingScreen.svelte`
(tips in 16 languages), `i18nText.ts` (16 dead keys removed, tip keys added), `src/app.html`
title. You may edit any file in the app this round.

## Rules (unchanged)
Public repo: comments say "the reference game" at most. No commit, push or upload. Other apps and
shared `packages/` untouched unless unavoidable (list it). 8 GB Mac: one heavy thing at a time
(dev server + ONE headless Chrome; never two batches; no build while a browser is open; check
`pgrep -fl "headless"` first; pid 2943 is someone else's, leave it). Stop your server and browser
at the end. Keep every screenshot; evidence goes to `new-games/bounty-blade/qa/1114c/`.
No emoji; numbers never sit on illustration; hover lights a control's own plate or rim, never a
filled pale box; the cast never overlaps board or bar.

## Fix list (in this order)
1. **FAIL H14, stale wins after a feature.** After a free game ends and the base board is back,
   the idle win-line carousel replays the LAST FREE SPIN's lines and highlights on the base board
   (with the max-win round, 19 stacked amount plates). Clear every piece of win presentation state
   (lines, highlights, amount plates, idle carousel source) when the feature ends and when the
   board is swapped back, and make the idle carousel show only wins of the board that is on
   screen. Verify: bought BOUNTY HUNT to the end, BACK, wait 15 s, screenshots at 0 / 5 / 10 / 15 s;
   same for the max-win round (dev book `wincap`).
2. **FAIL H13, free-game HUD off screen at 4:3.** At 1280x960 the free-spin counter, the feature
   name tag and the SLASH SPIN meter are drawn left of the screen (x < 0) with 7-12 px text. Rule
   for every size: counter, tag and meter are fully inside the screen, never over the board, bar or
   cast, and their text is at least 14 CSS px tall at 1280x960 and 1440x900. When the side band is
   too narrow for them, use the portrait arrangement (a strip above the board) or shrink the board
   slightly to make room: your choice, state it. Verify at 1920x1080, 1440x900, 1280x960, 1024x768,
   390x844: one BOUNTY HUNT board and one SUPER BOUNTY HUNT board with the meter half full.
3. **AT RISK [195] pop-out sizes 400x225 and 800x450.** Free-game counter text 5-8 px: apply the
   rule of item 2 with a floor that is still readable at pop-out S (scale the HUD, not the text
   alone). The clock overlaps the first reel: move or hide the clock at these sizes. Buy menu shows
   2 of 4 cards: acceptable if it scrolls, but show a visible cue that there is more (the next card
   peeking in, or all four at a smaller size if they stay readable).
4. **AT RISK [243] replay at 400x225 / 800x450.** The Start Replay button is below the fold
   (y 306-345 on a 225 px screen) and cut by 5 px at 800x450. The replay card must fit the screen
   at every size with its button visible without scrolling.
5. **AT RISK H15 / H16, max-win round.** (a) The outro card says "IN 10 FREE SPINS" when the cap
   was reached on the first spin: when a round ends by `wincap`, the outro shows the capped amount
   and does not quote a spin count that was not played (omit that line or show the spins actually
   played). (b) On the capping board 19 line plates of $3,000 add up to $57,000 while $20,000 is
   paid: on a board whose `winInfo` is followed by `wincap`, do not show per-line amounts; show the
   lines and one total equal to the capped amount with the max-win banner. Verify with dev book
   `wincap` and with the packaged base max-win book later (coordinator).
6. **AT RISK [194] touch.** A touch tap on the BET amount box does not open the bet menu (a mouse
   click does). Make it open on touch (pointer events, not mouse-only). Verify with touch
   emulation at 390x844 (`qa/selfcheck-1114/tools/touchcheck.mjs` shows how the QA agent tapped).
7. **AT RISK H3 hover.** Hovering the BET box turns it into a solid cream box. It must light its
   own rim (or brighten its own plate slightly) like the other controls. Screenshot rest vs hover.
8. **AT RISK H4 numbers on illustration.** Loading screen: "MAX WIN 20,000x" and the lines text
   are written straight on the street scene: put that line on a plate (`hud/tag_plate.png` or the
   paper of `hud/panel.png`). The DUEL stand-off multipliers stay where they are (approved design),
   but give each a small paper or ink plate behind the digits so no digit touches the figure art;
   keep the 46 % width limit and the corner position.
9. **Duplicate multiplier.** In a VOLLEY line win (see `qa/selfcheck-1114/sheet_1280.png`, lower
   left) the reel multiplier shows twice: on the plate and again as a small dark tag under it.
   One of them only: the plate.
10. **AT RISK H12 centring.** Bet-menu amounts sit 1.3 px low for long amounts and the bar's
    balance digits sit 7 % low against their caps height: centre them (the audit script is
    `wp/.claude/skills/stake-engine-slot/scripts/ui_center_audit.js`).
11. **AT RISK [274] invalid rgs_url.** With an unreachable RGS the game shows the opening card and
    only after a tap "Sorry, something went wrong / TypeError: Failed to fetch". Check how the
    sibling `wp-alchemy/apps/WildAlchemy` (approved by Stake with this behaviour or not: read its
    HANDOFF and `docs/handoff/wild_alchemy.md`) handles it. If the sibling has a connection-error
    notice, port it; the raw "TypeError: Failed to fetch" text must not be shown to a player in
    any case: show the game's own connection-error sentence instead.
12. **Longer buy-card text.** `tiers[0]` (BOUNTY HUNT card) got one more sentence. Check the buy
    menu at 1920x1080, 1440x900, 1280x960, 390x844 and in German: no overlap, no clipped text.
13. **Sound file names.** `ladder_step.wav` and `vial_fill.wav` are this game's own sounds under
    the source game's file names. Rename them to names that describe what they are here (update
    `design/generate_bounty_blade_audio.py`, the checker, `Sound.svelte`, `AUDIO_MAP_1114.md`),
    regenerate nothing else; `check_bounty_blade_audio.py` must still pass.

## After the fixes
With every browser closed: `node design/run_svelte_check.mjs` (0 errors) and the build gates
(`pnpm run build` now works in this tree). Do NOT run `design/ship.sh` (the coordinator packages).
Then play dev books `baseWin`, `baseVolley`, `baseDuelShown`, `bonus`, `superSlash2`, `megaWin`,
`wincap` once at 1440x900 and once at 390x844: WIN field equals `finalWin`, zero console errors.

## Report
Append a round-C section to `HANDOFF.md`. Reply with, per item: fixed / not fixed / decided
otherwise, the evidence path, and anything you saw on the way that is wrong but not on the list.
