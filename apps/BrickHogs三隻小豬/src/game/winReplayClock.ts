/**
 * When the idle win-line replay (utils.ts runWinLineReplay) will next light last round's lines: a performance.now()
 * time, Infinity while no replay is looping, a past time while a pass is on screen.
 *
 * A drawn signature act on a settled board only starts when it can finish before that (2026-11-20): the replay dims
 * or re-wins the cells every 2.7 s after a winning round, and that cut any drawn act running there after 0.1-0.4 s
 * (logged on the packaged build: 6 of 24 settled-board acts in 30 s). Kept in its own file so the symbol components
 * do not import utils.ts.
 */
export const winReplay = { nextShowAt: Infinity };
