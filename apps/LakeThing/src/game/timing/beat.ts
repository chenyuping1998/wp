/** `[normal, turbo, super turbo]`, in SECONDS. The running code picks the column through game/showClock.ts. */
export type Beat = readonly [normal: number, turbo: number, superTurbo: number];
export type Beats = Record<string, Beat>;
