/**
 * Every beat of the show: one table in three parts, by who plays it (game/timing/board, beasts, features).
 *
 * `[normal, turbo, super turbo]` in seconds. design/check_show_timing.mjs holds these rules on them: a beat that carries
 * suspense keeps 0.6x of its normal length or more in both turbo columns, a faster column is never longer, and nothing
 * that waits is told what is coming.
 */
export type { Beat } from './timing/beat';
export * from './timing/board';
export * from './timing/beasts';
export * from './timing/features';
