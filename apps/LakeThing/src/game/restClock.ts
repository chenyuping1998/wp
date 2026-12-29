import { noteHit } from './sceneSignals';
import { seconds, waitSeconds } from './showClock';
import { nowTime } from './showTime.svelte';
import { ROUND, SPIN } from './showTiming';

/**
 * Beats of one piece of the show, one after the other on ONE clock: every beat begins where the one before it should have ended (`at`),
 * so a late frame is made up for and never adds up. How long a beat is gets asked when it begins: a pressed stop speeds up the rest.
 */
export const oneClock = () => {
	let at = nowTime();
	return {
		at: () => at,
		/** something else has just ended, and the clock goes on from there */
		from: () => (at = nowTime()),
		wait: (time: number) => {
			at += Math.max(0, time);
			return waitSeconds(at - nowTime());
		},
	};
};

/**
 * A finished board is left alone for SPIN.settle before anything reacts to it, and stays for ROUND.rest after that. Both are counted
 * from the moment its last cell came to rest, so what is shown meanwhile is not waited for twice, and an event that has nothing to
 * wait for (a gap everybody can see) simply does not ask.
 */
let dealtAt = -Infinity;
let landedAt = -Infinity;
/** a finished WIN stands until then. The round is closed with the server meanwhile, not after it (game/actor.ts onRoundEndHold); a
 *  feature that was won in the same spin waits for it before it takes the table away (handlers/features.ts) */
let heldTill = -Infinity;
export const holdFor = (time: number) => (heldTill = nowTime() + time);
export const held = () => waitSeconds(heldTill - nowTime());
export const boardDealt = () => {
	dealtAt = landedAt = nowTime();
	// the lamp over the lead feels it
	noteHit(dealtAt, 0.35);
};
/** ... after a clearing, or a reel that was filled again */
export const boardLanded = () => (landedAt = nowTime());
export const settled = () => waitSeconds(dealtAt + seconds(SPIN.settle) - nowTime());
export const rested = () => waitSeconds(Math.max(landedAt + seconds(SPIN.settle) + seconds(ROUND.rest), heldTill) - nowTime());
