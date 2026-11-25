/**
 * When the idle win-line replay (utils.ts runWinLineReplay) will next light last round's lines: a performance.now()
 * time, Infinity while no replay is looping, a past time while a pass is on screen.
 *
 * A drawn signature act on a settled board (symbolFrameAct.ts, Symbol.svelte) only starts when it can finish before
 * that: the replay re-wins and dims the cells every REPLAY_GAP_MS after a winning round, and on Bounty Blade's packaged
 * build it cut 6 of 24 settled-board acts in 30 s after 0.1-0.4 s (2026-11-20). Copied from Bounty Blade
 * (wp-bounty/apps/BountyBlade/src/game/winReplayClock.ts). Kept in its own file so the symbol components do not import
 * utils.ts.
 */
export const winReplay = { nextShowAt: Infinity };
