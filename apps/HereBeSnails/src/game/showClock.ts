import { stateBet, stateBetDerived } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';

import { chainPace, type Beat } from './showTiming';

/** the player pressed stop: the rest of this spin runs one column faster. A new board starts at the set speed again. */
let hurried = false;
export const hurry = (on: boolean) => (hurried = on);

/** the column the player chose. A press of stop lends the bar's turbo for the spin as well: that is the press, not the choice */
export const setTier = (): 0 | 1 | 2 => (stateBet.isTurbo && stateBetDerived.isTurboLocked() ? stateBet.turboLevel : 0);
/** 0 normal, 1 turbo, 2 super turbo: the column of game/showTiming.ts in force right now */
export const showTier = (): 0 | 1 | 2 => Math.min(2, setTier() + (hurried ? 1 : 0)) as 0 | 1 | 2;
export const seconds = (beat: Beat) => beat[showTier()];
export const millis = (beat: Beat) => beat[showTier()] * 1000;
export const wait = (beat: Beat) => waitForTimeout(millis(beat));
export const waitSeconds = (time: number) => (time > 0 ? waitForTimeout(time * 1000) : Promise.resolve());

/**
 * How long a beat of the n-th clearing of a spin takes: a chain gets faster (game/showTiming.ts chainPace).
 * `fresh`: a beast's reward has just changed the board, and the player is looking whether it helped. The first light after
 * that never drops under 0.8 of the set speed.
 */
export const chainBeat = (clearing: number, fresh = false) => {
	const tier = showTier();
	const [column, factor] = chainPace(clearing, tier);
	return (beat: Beat) => (fresh ? Math.max(beat[column] * factor, beat[tier] * 0.8) : beat[column] * factor);
};
export type BeatLength = ReturnType<typeof chainBeat>;

/** how much faster than its own pace a fixed-length act runs (the symbol wins, the landing squash) */
const PACE = [1, 1.2, 1.5] as const;
export const showPace = () => PACE[showTier()];
export const isTurbo = () => stateBet.isTurbo;
