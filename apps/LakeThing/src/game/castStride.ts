/**
 * How the neighbour walks in on a page: from outside of it to where she stands, her board before her, one foot after the other. All in units of
 * her rig, x to the right, y down.
 *
 * The board hides her down to the ankles, so a leg is a foot and the cloth right over it: it is carried forward, and it stands. A foot that
 * stands stays where it is on the floor while she goes on over it; the player (castSpine43.ts `stride`) puts each half of her trousers there.
 */
export type Foot = { x: number; lift: number };
/** `turn`, `up`: of all of her, to be drawn with; the feet are given for the floor and take that back */
export type Stride = { turn: number; up: number; left: Foot; right: Foot };

export const WALK = {
	/** about how long a step is, and how high a foot goes */
	step: 270,
	lift: 46,
	/** how much she leans over the foot she stands on, radians, and how much higher she is there */
	turn: 0.03,
	up: 21,
	/** a foot is set down this much nearer to the middle than she stands on it in the end: further out the leg would show beside the board */
	narrow: 95,
	/** seconds: she is there, and the foot behind comes up beside the other one */
	close: 0.08,
	/** 1: as fast in the last step as in the first */
	slows: 1.25,
} as const;

/** `seconds` since she began, `span` of them till she is there, `way`: from outside the page to her place. null: she stands */
export const walkIn = (seconds: number, span: number, way: number): (Stride & { away: number }) | null => {
	if (seconds >= span + WALK.close) return null;
	const steps = Math.max(2, Math.round(way / WALK.step));
	const length = way / steps;
	const gone = Math.max(0, Math.min(1, seconds / span));
	/** the steps she has done, and when each of them begins */
	const done = steps * (1 - (1 - gone) ** WALK.slows);
	const begins = (step: number) => 1 - (1 - step / steps) ** (1 / WALK.slows);
	const step = Math.min(steps - 1, Math.floor(done + 1e-9));
	const part = Math.max(0, Math.min(1, (gone - begins(step)) / (begins(step + 1) - begins(step))));
	const swing = part * part * (3 - 2 * part);
	const over = Math.sin(Math.PI * part);
	const last = step === steps - 1;
	/** after the last step: the foot behind */
	const closes = Math.max(0, Math.min(1, (seconds - span) / WALK.close));
	const from = (at: number, narrow: number, lift: number, side: number) => ({ x: (at - done) * length - side * WALK.narrow * narrow, lift });
	const goes = (side: number) => from(step - 0.5 + ((last ? 0.5 : 1) + 1) * swing, last ? 1 - swing : 1, over * WALK.lift, side);
	const stands = (side: number) => from(step + 0.5 + 0.5 * closes, 1 - closes, Math.sin(Math.PI * closes) * WALK.lift * 0.4, side);
	/** the last foot to be set down is the one in front, on the right */
	const right = (steps - 1 - step) % 2 === 0;
	return {
		away: way - done * length,
		turn: over * WALK.turn * (right ? -1 : 1),
		up: over * WALK.up,
		left: right ? stands(-1) : goes(-1),
		right: right ? goes(1) : stands(1),
	};
};
