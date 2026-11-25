import { stateBet, stateBetDerived } from 'state-shared';

import { REF_TIMING, pick } from './refTiming';

/**
 * Turbo in this game speeds up the presentation as well as the reels (SPEC §2:
 * the reel-wide beats run 2.0-2.65x faster). Beats with their own turbo value
 * read it from REF_TIMING through `turboPick`; the rest (symbol win pulses,
 * panels) scale by FEATURE_TURBO_SCALE.
 */
export const FEATURE_TURBO_SCALE = 2;

export const isTurbo = () => stateBet.isTurbo;

export const featureTimeScale = () => (stateBet.isTurbo ? FEATURE_TURBO_SCALE : 1);

/** A presentation duration in milliseconds, shortened in turbo. */
export const featureScaled = (ms: number) => ms / featureTimeScale();

/** Seconds from a normal/turbo pair in REF_TIMING. */
export const turboPick = (pair: { normal: number; turbo: number }) => pick(pair, stateBet.isTurbo);

/** The DUEL's playback speed (duelTimeline.ts runs at 1x, REF_TIMING.duel.turboSpeed in turbo). */
export const duelSpeed = () => (stateBet.isTurbo ? REF_TIMING.duel.turboSpeed : 1);

/** Kept for code that still asks the shared scale (amount count-ups etc.). */
export const sharedTimeScale = () => stateBetDerived.timeScale();
