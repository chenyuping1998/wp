// What the player (castActor.ts) has to know about each of the two figures.
// The clips themselves are baked by design/cast_v3; design/cast_v3/check_actor.mjs
// reads this file too, so what is measured is what is played.
import type { Figure } from './castActor';

/** the man with the putter (sushiMaster, base game) */
export const GOLFER: Figure = {
	bpm: 120,
	face: [-20, 15, -25, 11],
	gaze: [-8.5, 6.5, -6.5, 5.5],
	// where in a move its hit is (s): the ball struck, the landing, the nod
	accents: { cheer: 2.0, tapIn: 1.25, puttMiss: 1.75, glance: 1.0, alert: 0.34, nod: 0.34, yes: 0.32, hopHop: 0.67, wiggle: 0.25, taDa: 0.52, headBob: 0.5, whistle: 0.75, tapShoe: 0.86 },
	hang: [
		{ bone: 'towel1', w: 8, z: 0.4, plumb: 0.5, carry: 0.6, drag: 0.03, cap: 9 },
		{ bone: 'towel2', w: 7, z: 0.35, plumb: 0, carry: 0.5, drag: 0.02, cap: 8 },
		{ bone: 'towel3', w: 6.5, z: 0.35, plumb: 0, carry: 0.5, drag: 0.02, cap: 9 },
		{ bone: 'tail2', w: 6, z: 0.5, plumb: 0, carry: 0.45, drag: 0.015, cap: 8, air: 1.6, every: 5.3 },
		{ bone: 'tail3', w: 5.5, z: 0.45, plumb: 0, carry: 0.5, drag: 0.015, cap: 9, air: 2.2, every: 5.3, late: 0.9 },
		{ bone: 'tail4', w: 5, z: 0.45, plumb: 0, carry: 0.5, drag: 0.015, cap: 10, air: 2.6, every: 5.3, late: 1.8 },
	],
};

/** the caddie with the flag and the bag (sushiApprentice, free games) */
export const CADDIE: Figure = {
	bpm: 140,
	face: [-7, 12, -16, 9],
	gaze: [-1.5, 8, -6, 6],
	accents: { cheer: 0.46, signal: 0.42, throwit: 0.42, glance: 1.0, alert: 0.34, nod: 0.34, yes: 0.34, hopHop: 0.67, wiggle: 0.21, taDa: 0.52, headBob: 0.43, heft: 0.84, twirl: 0.62, whistle: 0.86, tapShoe: 0.86 },
	hang: [
		// the bag stays plumb when he leans
		{ bone: 'bag', w: 7.5, z: 0.5, plumb: 0.7, carry: 0.35, drag: 0.012, cap: 10 },
		{ bone: 'clubs', w: 15, z: 0.22, plumb: 0, carry: 0.5, drag: 0.012, cap: 3.5 },
		{ bone: 'towel1', w: 7.5, z: 0.38, plumb: 0.3, carry: 0.5, drag: 0.02, cap: 8 },
		{ bone: 'towel2', w: 6.8, z: 0.35, plumb: 0, carry: 0.5, drag: 0.02, cap: 8 },
		{ bone: 'towel3', w: 6.2, z: 0.35, plumb: 0, carry: 0.5, drag: 0.02, cap: 9 },
		// the flag's cloth: behind the pole, and never quite still
		{ bone: 'flag1', w: 11, z: 0.35, plumb: 0, carry: 0.55, drag: 0, lift: 0.035, cap: 15, air: 2.5, every: 2.4 },
		{ bone: 'flag2', w: 9, z: 0.32, plumb: 0, carry: 0.6, drag: 0, lift: 0.05, cap: 20, air: 5, every: 2.4, late: 0.5 },
		{ bone: 'tail2', w: 6, z: 0.5, plumb: 0, carry: 0.45, drag: 0.015, cap: 8, air: 1.6, every: 5.3 },
		{ bone: 'tail3', w: 5.5, z: 0.45, plumb: 0, carry: 0.5, drag: 0.015, cap: 9, air: 2.2, every: 5.3, late: 0.9 },
		{ bone: 'tail4', w: 5, z: 0.45, plumb: 0, carry: 0.5, drag: 0.015, cap: 10, air: 2.6, every: 5.3, late: 1.8 },
	],
};
