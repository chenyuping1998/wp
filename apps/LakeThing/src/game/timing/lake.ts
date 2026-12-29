import type { Beat, Beats } from './beat';

/** Everything that happens on the wall over the board. No runtime imports: plain node loads this file. */

/** a section goes up over a reel whose part has just landed (not waited for), or comes down again */
export const RISE = {
	up: [0.3, 0.22, 0.2],
	down: [0.2, 0.16, 0.14],
	/** a number on it changes */
	pulse: [0.28, 0.22, 0.19],
	/** the whole board lands at once in turbo: the sections still go up one after the other, from the left */
	gap: [0.04, 0.04, 0.03],
} as const satisfies Beats;

/**
 * LOOK AGAIN: the gap is lit and what stands beside it leans over, the reel is tipped out, it stands empty, new symbols come down
 * one by one and the last of them last. All of it is the same length and looks the same whether a part is coming or not: the code
 * that plays it is not told.
 */
export const GAP = {
	hold: [0.3, 0.24, 0.2],
	/** what stands beside the gap leans over to it, and rocks to a rest when nothing came. Nobody waits for either */
	lean: [0.3, 0.24, 0.2],
	rock: [1, 0.78, 0.66],
	/** the second gap of the same round: it has been standing empty and lit all the time */
	holdAgain: [0.22, 0.18, 0.18],
	sink: [0.26, 0.2, 0.17],
	/** four empty cells: this is what it is about */
	empty: [0.22, 0.17, 0.14],
	/** a new cell, and from one to the next */
	fall: [0.24, 0.18, 0.16],
	row: [0.08, 0.06, 0.05],
	/** the uppermost one: this much later than its turn, and slower. Its landing says whether something came */
	last: [0.18, 0.14, 0.12],
	lastFall: [0.3, 0.22, 0.19],
	/** nobody waits for it */
	bounce: [0.12, 0.08, 0.07],
	/** nothing came: the light in the gap goes out. The show waits only for a part of it (GAP_MISS_WAIT) */
	miss: [0.22, 0.16, 0.14],
} as const satisfies Beats;
export const GAP_MISS_WAIT = 0.36;

type Tier = 0 | 1 | 2;
/**
 * When each new cell of a refilled reel begins to fall and how long it falls, seconds, the lowest one first. By how many there are and
 * nothing else: whoever asks does not say what they are. `often`: see askedOften.
 */
export const refillBeats = (holes: number, tier: Tier, often = 1) =>
	Array.from({ length: holes }, (_, n) => (n < holes - 1 ? { at: n * GAP.row[tier], fall: GAP.fall[tier] } : { at: n * GAP.row[tier] + GAP.last[tier] * often, fall: GAP.lastFall[tier] }));

/** the modes in which every spin has a gap that is looked into again */
export const OFTEN_MODES: readonly string[] = ['TWOLOGS'];
/** ... there the holding, the empty reel and the wait for the last cell are this much shorter from the second hand on, when it plays by
 *  itself. Super turbo stays as it is: it would drop under 0.6 of a first normal one */
export const OFTEN = 0.8;
/** `hand`: how many in a row have been played by themselves in this mode, this one with them */
export const askedOften = (hand: number, tier: Tier) => (hand >= 2 && tier < 2 ? OFTEN : 1);

/**
 * A part came: two stools were one cabinet all along. Its section goes up and the stools beside it straighten; then they are pushed up
 * from below, faster and faster, until the top boards are level, and that is the blow; it settles; it can be read.
 */
export const JOIN = {
	open: [0.3, 0.22, 0.19],
	reach: [0.18, 0.13, 0.11],
	flip: [0.12, 0.09, 0.08],
	read: [0.24, 0.18, 0.16],
} as const satisfies Beats;

/**
 * Whatever makes a stool a part of a cabinet, a part in the gap (JOIN) or simply one beside it (RISE.up), it goes in this order, and no
 * frame shows two of them: its small tag comes off its seat while it straightens; it is pushed up and is a door with a number; and only
 * when the two doors on either side of a joint stand does the dowel with its × come out of it. A × never stands next to 0.2×.
 */
export const CROSS = {
	/** the two doors have stood for so long */
	after: [0.06, 0.05, 0.04],
} as const satisfies Beats;
/** the tag is gone after this much of the time the stool takes to straighten */
const TAG_OFF = 0.6;
/** what the wall knows of a section: since when it goes up, and since when it is no stool any more */
type Stands = { upAt: number | null; turned: { at: number; open: number; reach: number } | null };
/** when it stands, and its number with it; `up`: how long one takes that has never been a stool */
export const standsAt = ({ upAt, turned }: Stands, up: number) => (turned !== null ? turned.at + turned.open + turned.reach : upAt !== null ? upAt + up : -Infinity);
/** how much of its tag is left on a stool that is one no more, 1 to 0 */
export const tagLeft = ({ turned }: Stands, now: number) => (turned === null ? 0 : 1 - Math.min(1, Math.max(0, now - turned.at) / (turned.open * TAG_OFF)));
/** when the dowel between two of them comes out, with its × */
export const crossAt = (left: Stands, right: Stands, tier: Tier) => Math.max(standsAt(left, RISE.up[tier]), standsAt(right, RISE.up[tier])) + CROSS.after[tier];

/**
 * A door that hangs wrongly is put in right: it stands there shut like all the others while the cabinet goes up, and only when that stands does it
 * drop out of its hinges, with a jolt back. Nobody waits for it: it goes on while the × comes out and the numbers are read.
 */
export const DROP = {
	fall: [0.12, 0.09, 0.08],
	jolt: [0.1, 0.08, 0.07],
} as const satisfies Beats;
/**
 * When it does: when its section stands. One that goes up between two stools stands before they do: when the three are level (`levelAt`). A cabinet
 * that has long been there and only gets longer has its doors hanging already.
 */
export const dropsAt = (place: Stands & { levelAt: number | null }, tier: Tier) => {
	const stands = standsAt(place, RISE.up[tier]);
	const joins = place.upAt !== null && place.levelAt !== null && place.levelAt - place.upAt <= JOIN.open[tier] + JOIN.reach[tier] + 0.05;
	return joins ? Math.max(stands, place.levelAt!) : stands;
};
/** how far off it is, 0 shut to 1 where it hangs, so many seconds after its section stands; `back`: how much of that the jolt takes back */
export const offAt = (since: number, tier: Tier, back: number) => {
	const fallen = Math.max(0, since) / DROP.fall[tier];
	if (fallen < 1) return fallen * fallen;
	const jolted = (since - DROP.fall[tier]) / DROP.jolt[tier];
	return jolted < 1 ? 1 - back * Math.sin(Math.PI * jolted) : 1;
};

/** the bags of screws, all together */
export const JAM = {
	swell: [0.42, 0.32, 0.28],
	show: [0.3, 0.22, 0.2],
	spray: [0.32, 0.24, 0.22],
	grow: [0.28, 0.22, 0.19],
} as const satisfies Beats;

/** all six are up for the first time: a light runs along the top boards before anything is paid */
export const SIX = {
	show: [0.45, 0.34, 0.28],
} as const satisfies Beats;

/** the wall pays: the stools all together, then the cabinets number by number from the left */
export const PAY = {
	next: [0.46, 0.34, 0.29],
	/** the finished total stands */
	hold: [0.5, 0.38, 0.32],
	/** a stool goes straight to WIN; the next one sets out this much after it */
	direct: [0.36, 0.26, 0.22],
	each: [0.1, 0.08, 0.06],
	/** LEAVE IT UP: the sections without a part in this spin, all of them together */
	ripple: [0.18, 0.14, 0.11],
} as const satisfies Beats;
/** the longer a cabinet, the slower it is counted: a factor for the 1st, 2nd, 3rd ... step. By its length alone, never by the numbers.
 *  The first one has no dowel to drive home */
export const STEP_FACTOR = [0.6, 1, 1.1, 1.25, 1.45, 1.7] as const;
/** where in a step the blow falls, a share of `next`: it stays there when the step is longer */
export const STRIKE = 0.37;
/** two cabinets: the second one begins before the first is done, a share of `next` */
export const PAY_OVERLAP = 0.22;

/** TALLER THAN THE DOOR: a spin's parts have made the cabinet taller; and the six numbers at its end */
export const BIGGER = {
	/** the dowels flash */
	roll: [0.12, 0.09, 0.08],
	/** the wall behind it scrolls down. Nobody waits for it */
	tally: [0.36, 0.27, 0.22],
	/** ... or, once in a feature, goes through the roof: ROOF says what happens when. Nobody waits for that either */
	roof: [1.3, 0.94, 0.8],
	hush: [0.35, 0.27, 0.22],
	next: [0.32, 0.24, 0.2],
	slam: [0.3, 0.22, 0.18],
	hold: [0.5, 0.38, 0.32],
} as const satisfies Beats;

/** shares of BIGGER.roof: the ceiling comes down on the cabinet with a thud; it stands there and the cracks run through it; it breaks, and the sky is behind it */
export const ROOF = { thud: 0.17, breaks: 0.46 } as const;

export const LAKE_SUSPENSE = {
	'the lake holds its breath': GAP.hold,
	'... for the second gap': GAP.holdAgain,
	'... the symbols are tipped out': GAP.sink,
	'... the reel is empty': GAP.empty,
	'... a new one comes down': GAP.fall,
	'... and the next': GAP.row,
	'... the wait for the last': GAP.last,
	'... the last one comes down': GAP.lastFall,
	'it comes up': JOIN.open,
	'... it is pushed up': JOIN.reach,
	'... it settles': JOIN.flip,
	'... it can be read': JOIN.read,
	'... the × comes out': CROSS.after,
	'the jars swell': JAM.swell,
	'... they are seen': JAM.show,
	'... they spray': JAM.spray,
	'... the numbers grow': JAM.grow,
	'all six are up': SIX.show,
	'the next number': PAY.next,
	'... the ones that are not in it': PAY.ripple,
	'the total stands': PAY.hold,
	'a stool pays': PAY.direct,
	'... and the next stool': PAY.each,
	'TALLER THAN THE DOOR, the dowels flash': BIGGER.roll,
	'... the wall scrolls': BIGGER.tally,
	'... the roof breaks': BIGGER.roof,
	'... quiet before the count': BIGGER.hush,
	'... the next number': BIGGER.next,
	'... the last word': BIGGER.slam,
	'... it stands': BIGGER.hold,
} satisfies Record<string, Beat>;
