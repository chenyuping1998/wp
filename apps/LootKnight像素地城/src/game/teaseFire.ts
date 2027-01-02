/**
 * The fire behind a teased reel (design/build_reel_smear.py: two heights, three drawings each; ReelMotion.svelte).
 *
 * `magnitude` is stateGame.anticipation[reel]: 1, two scatters are down and this reel could still trigger; 2 and more, the
 * free games are won and it spins for a bigger prize. The fire is higher then, and it flickers faster the further right the
 * reel stands, so that the tension rises towards the end. No imports: design/check_anticipation.mjs holds it to that.
 */
export const FIRE_DRAWINGS = 3;

export const fireHeight = (magnitude: number | undefined): 1 | 2 => ((magnitude ?? 1) >= 2 ? 2 : 1);

/** ms a drawing stays */
export const fireMs = (reelIndex: number, magnitude: number | undefined) => (fireHeight(magnitude) === 2 ? 118 : 142) - reelIndex * 11;

export const fireDrawing = (reelIndex: number, magnitude: number | undefined, now: number) =>
	`fire${fireHeight(magnitude)}_${Math.floor(now / fireMs(reelIndex, magnitude) + reelIndex) % FIRE_DRAWINGS}`;
