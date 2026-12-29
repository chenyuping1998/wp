import { easeIn, easeInOut, easeOut, linear, overshoot, rock, rockLong, type Ease } from './animate';
import { CABINET, STOOL, STOOL_SIDE } from './cabinet';
import { wallY, type PageLayout } from './pageLayout';
import { isQuiet, REELS, type RoundView } from './roundView';
import { partsOf, runsOf, segmentsOf, type LakePart } from './segments';
import { seconds } from './showClock';
import { BIGGER, GAP, JOIN, RISE, standsAt } from './showTiming';
import { nowTime, progress, showTime } from './showTime.svelte';
import { BREAKS } from './tallWall';
import type { LakeSegment } from './typesBookEvent';

/**
 * What the wall over the board shows: one seat for every reel, six of them, always. What stands on a seat follows from the
 * numbers of all six (game/segments.ts partsOf): `log` is a stool, `tail`, `back` and `head` are the left end, a middle
 * section and the right end of one cabinet. The components only draw this; game/handlers/lake.ts writes it, and the times
 * are in game/timing/lake.ts. Every number comes from the book (`lake`), none is added up here.
 */
export type Seat = {
	/** the number on it; 0 = nothing is up */
	value: number;
	/** LEAVE IT UP: up, without a part in this spin; and since when it is so, or is not so any more (null = always was) */
	quiet: boolean;
	quietAt: number | null;
	/** what stands there; what has just gone under is still that on its way down */
	part: LakePart;
	/** when it came up / went under (show time); null = it always was like that */
	upAt: number | null;
	downAt: number | null;
	/** what it stood at before it went under */
	was: number;
	/** it was a stool until then, and is a part of a cabinet now: seconds it straightens, seconds it is pushed up after that */
	turned: { at: number; open: number; reach: number } | null;
	/** the top boards of its cabinet come level: a hair past it and back. `bumped`: something shot up right beside it */
	levelAt: number | null;
	bumpedAt: number | null;
	/** when its number changed last, and from what */
	pulse: { at: number; from: number } | null;
	/** its empty outline is lit since: everybody is looking whether something comes. `missed`: nothing has come */
	lit: number | null;
	missed: number | null;
	/** it leans over to a gap: 1 all the way to the right, -1 to the left, 0 not at all. `at`: on its way since, `over` seconds;
	 *  `trembles`: it cannot keep still, since when. `foot`, `footTo`: which of its two short legs a stool stands on, 1 = it hangs to
	 *  the right */
	lean: { from: number; to: number; at: number; over: number; how: 'out' | 'even' | 'rock'; trembles: number | null; foot: number; footTo: number };
};
/**
 * A segment while it is paid. `strikes`: when each of its numbers is struck (show time; Infinity: not yet), `lifts`: since when the dowel
 * before it is loose, `soft`: it is struck with all the others that have no part in this spin. A stool sets out for WIN at `flies`, `over` seconds. `paidAt`: all of it is paid
 */
export type SegmentTag = LakeSegment & { strikes: number[]; lifts: number[]; soft: boolean[]; flies: number | null; over: number; paidAt: number | null };

/** the short lines on the wall. One at a time: `reel`, the place it is about */
export type WallLine = { key: 'row.stool' | 'row.again' | 'row.joined'; reel: number; at: number };

const upright = (reel: number): Seat['lean'] => ({ from: 0, to: 0, at: -Infinity, over: 0, how: 'out', trembles: null, foot: STOOL_SIDE[reel], footTo: STOOL_SIDE[reel] });
const seat = (reel: number): Seat => ({ value: 0, quiet: false, quietAt: null, part: 'none', upAt: null, downAt: null, was: 0, turned: null, levelAt: null, bumpedAt: null, pulse: null, lit: null, missed: null, lean: upright(reel) });

export const lakeShow = $state({
	seats: Array.from({ length: REELS }, (_, reel) => seat(reel)),
	tags: [] as SegmentTag[],
	/** TALLER THAN THE DOOR: what the six numbers make so far, what it was, and since when */
	product: { value: 0, from: 0, at: -Infinity },
	/** TALLER THAN THE DOOR at its end: since when the six numbers are counted, one after the other; when the last word falls; and the
	 *  dowels flash once in every spin that has made it taller */
	final: null as number | null,
	slamAt: null as number | null,
	flashAt: null as number | null,
	/** all six are up for the first time: since when a light runs along their top boards. `sixSeen`: it has */
	sixAt: null as number | null,
	sixSeen: false,
	line: null as WallLine | null,
	/** what they make is more than the round can pay: it says MAX WIN beside it, as long as the numbers stand there */
	over: false,
});

/** the numbers on the screen, left to right */
export const shownLake = () => lakeShow.seats.map(({ value }) => value);

/** how much further than it should each of the six shoots up, from the left: 6 % past its height to 10 % */
const SPRING = [1.3, 1.4, 1.5, 1.6, 1.7, 1.7].map((amount) => overshoot(amount));
/** it is pressed down a little before it goes: a share of the time, and of its height */
const PRESS = { time: 0.17, by: 0.04 };
const springUp = (u: number, reel: number) => (u >= 1 ? 1 : u < PRESS.time ? -PRESS.by * Math.sin((Math.PI * u) / PRESS.time) : SPRING[reel]((u - PRESS.time) / (1 - PRESS.time)));
const bell = (u: number) => (u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u));
/** the seat of a stool, a share of a cabinet's height: until there its section only fills the room between the legs */
const SEAT = STOOL.height / CABINET.height;
/** the whole cabinet goes this much past its height when its top boards come level, one that stands beside a new one gives by this much */
const LEVEL = 0.03;
const BUMP = { by: 0.012, seconds: 0.08 };
/**
 * How far what is on a seat is out from behind the frame's edge, 0 to 1 and a little past it on the way: `up`, whatever it is; `section`,
 * what of it is a part of a cabinet. A stool that becomes one gets up `straight` first, then it is `lifted`, faster and faster.
 */
export const riseOf = ({ value, part, upAt, downAt, turned, levelAt, bumpedAt }: Seat, reel: number) => {
	const up = value > 0 ? (upAt === null ? 1 : springUp(progress(upAt, seconds(RISE.up)), reel)) : downAt === null ? 0 : 1 - easeOut(progress(downAt, seconds(RISE.down)));
	const straight = turned === null ? 1 : easeOut(progress(turned.at, turned.open));
	const push = turned === null ? 1 : progress(turned.at + turned.open, turned.reach);
	const lifted = turned === null ? 1 : push <= 0 ? SEAT * easeIn(progress(turned.at, turned.open)) : SEAT + (1 - SEAT) * push * push;
	const gives = (1 + LEVEL * bell(progress(levelAt, seconds(JOIN.flip)))) * (1 - BUMP.by * bell(progress(bumpedAt, BUMP.seconds)));
	return { up, straight, lifted, section: part === 'none' || part === 'log' ? 0 : (turned === null ? up : lifted) * gives };
};
/** when what stands on a seat has its last shape (show time) */
export const readyAt = (place: Seat) => (place.value <= 0 ? -Infinity : standsAt(place, seconds(RISE.up)));
/** ... and all six of them */
export const allReadyAt = () => Math.max(...lakeShow.seats.map(readyAt));
/** 1: it is pressed back, a section without a part in this spin */
export const shadeOf = ({ quiet, quietAt }: Seat) => (quietAt === null ? (quiet ? 1 : 0) : quiet ? easeOut(progress(quietAt, seconds(RISE.down))) : 1 - easeOut(progress(quietAt, seconds(RISE.pulse))));

/** in turbo two reels land at once: a stool nobody has seen has not been one */
const SEEN = 0.06;
/** a stool that gets a neighbour is an end of a cabinet from now on. `joined`: they were one all along, and everybody watches */
const settleParts = (joined = false) => {
	const at = nowTime();
	const [open, reach] = joined ? [seconds(JOIN.open), seconds(JOIN.reach)] : [seconds(RISE.up) * 0.4, seconds(RISE.up) * 0.6];
	partsOf(shownLake()).forEach((part, reel) => {
		const place = lakeShow.seats[reel];
		if (part === 'none' || part === place.part) return;
		if (place.part === 'log' && (place.upAt === null || at - place.upAt > SEEN)) place.turned = { at, open, reach };
		place.part = part;
	});
};
/** the last section that went up */
let lastUp = -Infinity;
const put = (reel: number, value: number, quiet: boolean, brought = false) => {
	const place = lakeShow.seats[reel];
	const at = nowTime();
	if (value > 0 && place.value <= 0) {
		// a board that lands at once: from the left, one after the other
		lastUp = at - lastUp > seconds(RISE.gap) ? at : lastUp + seconds(RISE.gap);
		Object.assign(place, { part: 'none', upAt: lastUp, downAt: null, turned: null, pulse: null, levelAt: null });
		for (const beside of [lakeShow.seats[reel - 1], lakeShow.seats[reel + 1]]) if (beside?.value > 0) beside.bumpedAt = lastUp;
	} else if (value <= 0 && place.value > 0) Object.assign(place, { downAt: at, upAt: null, turned: null, was: place.value });
	else if (value > 0 && (value !== place.value || brought)) place.pulse = { at, from: place.value };
	if (value <= 0 || place.value <= 0) place.quietAt = null;
	else if (place.quiet !== quiet) place.quietAt = at;
	place.value = value;
	place.quiet = quiet;
};
/** a seat shows `value` from now on: something goes up on it, comes down, or its number changes. `brought`: a part has come for it, even
 *  if the number is the same. Gives back in how many seconds it goes up */
export const setSeat = (reel: number, value: number, { quiet = false, brought = false } = {}) => {
	put(reel, value, quiet, brought);
	settleParts();
	return Math.max(0, (lakeShow.seats[reel].upAt ?? 0) - nowTime());
};
/** ... and what stands at either side of it was never a stool: their top boards are level in JOIN.open and JOIN.reach from now */
export const joinSeat = (reel: number, value: number, quiet = false) => {
	put(reel, value, quiet);
	settleParts(true);
	const level = nowTime() + seconds(JOIN.open) + seconds(JOIN.reach);
	for (const { from, to } of runsOf(shownLake())) if (from <= reel && reel <= to) for (let r = from; r <= to; r++) lakeShow.seats[r].levelAt = level;
};
export const setSeats = (view: RoundView) => {
	view.lake.forEach((value, reel) => put(reel, value, isQuiet(view, reel)));
	settleParts();
	if (!view.over) lakeShow.over = false;
};

/** the outline of a gap is lit / goes out again, `missed`: with nothing in it */
export const lightGap = (reel: number) => Object.assign(lakeShow.seats[reel], { lit: nowTime(), missed: null });
export const dimGap = (reel: number, missed = false) => Object.assign(lakeShow.seats[reel], { lit: null, missed: missed ? nowTime() : null });

const WAYS: Record<Seat['lean']['how'], Ease> = { out: easeOut, even: linear, rock: rockLong };
/** degrees more than by itself that a stool hangs over when it leans all the way */
const STOOL_LEANS = 8;
/** half a degree of that, six times a second */
const TREMBLE = { by: 0.5 / STOOL_LEANS, hz: 6 };
/** how far a seat leans right now, -1 to 1 */
export const leanOf = ({ lean: { from, to, at, over, how, trembles } }: Seat) => {
	const u = progress(at, over);
	const shaking = trembles === null ? 0 : Math.max(0, showTime.t - trembles);
	return (u >= 1 ? to : from + (to - from) * WAYS[how](u)) + TREMBLE.by * Math.min(1, shaking * 12) * Math.sin(Math.PI * 2 * TREMBLE.hz * shaking);
};
const footNow = ({ lean: { foot, footTo, at, over } }: Seat) => foot + (footTo - foot) * easeInOut(progress(at, over));
/** degrees a stool stands crooked: over the leg it stands on, and further when it leans */
const tiltOf = (place: Seat) => footNow(place) * STOOL.lean + leanOf(place) * STOOL_LEANS;
/**
 * A stool over its reel: the middle of its foot, px, and how far it hangs over, radians. What is stuck on it turns with it. It stands on
 * the frame until the top of the section under it (`top`, px) reaches its seat, and rides up on that. `sway`: degrees more, while nothing is
 * asked of it. Its picture hangs over to the right already: `side` turns it over, and `rotation` is what it has to be turned by itself; `tilt`:
 * how far its seat hangs over in all, and `swing`: how much of that is more than it does by itself
 */
export const stoolOf = (page: Pick<PageLayout, 'lake' | 'cell'>, place: Seat, reel: number, top: number, sway: number) => {
	const { up, straight, lifted } = riseOf(place, reel);
	const alone = place.part === 'log';
	const floor = wallY(page, 0);
	const high = STOOL.height * page.cell;
	const settled = place.upAt === null ? 1 : rock(progress(place.upAt, 0.55));
	const stands = alone ? 1 : 1 - straight;
	const tilt = (settled * tiltOf(place) + sway) * stands;
	const side = Math.sign(tilt || footNow(place)) || 1;
	const RAD = Math.PI / 180;
	return {
		shown: alone ? up > 0 : place.turned !== null && lifted < 1,
		x: page.lake.x + (reel + 0.5) * page.cell,
		y: alone ? floor + (1 - up) * high : Math.min(floor, top + high),
		side,
		rotation: (tilt - side * STOOL.lean) * RAD,
		tilt: tilt * RAD,
		swing: (tilt - settled * footNow(place) * STOOL.lean * stands) * RAD,
	};
};
/** how far over: as the gap is lit, as the reel is tipped out and stands empty, as the last cell comes down */
export const LEAN = { hold: 5 / 8, empty: 7 / 8, last: 1 } as const;
type Lean = { by?: number; over: number; after?: number; how?: Seat['lean']['how']; trembles?: boolean };
/**
 * What stands right beside the gap over `reel` leans over to it in `over` seconds, `after` so many from now, a stool or a whole cabinet;
 * null: everything stands as it did. It goes by what is up already and by where the gap is, never by what is about to land in it.
 */
export const leanTo = (reel: number | null, { by = 1, over, after = 0, how = 'out', trembles = false }: Lean) => {
	const now = nowTime();
	const wanted = lakeShow.seats.map(() => 0);
	if (reel !== null) for (const { from, to } of runsOf(shownLake())) if (to === reel - 1 || from === reel + 1) for (let r = from; r <= to; r++) wanted[r] = to < reel ? by : -by;
	lakeShow.seats.forEach((place, r) => {
		const shakes = trembles && wanted[r] !== 0;
		if (place.lean.to === wanted[r] && (place.lean.trembles !== null) === shakes) return;
		place.lean = { from: leanOf(place), to: wanted[r], at: now + after, over, how, trembles: shakes ? (place.lean.trembles ?? now) : null, foot: footNow(place), footTo: wanted[r] ? Math.sign(wanted[r]) : STOOL_SIDE[r] };
	});
};
/** nothing came: they rock to a rest, and nobody waits for it */
export const rockBack = () => leanTo(null, { over: seconds(GAP.rock), how: 'rock' });

/** the wall as the book has it, at once and without a show */
export const placeLake = (view: RoundView) => {
	const parts = partsOf(view.lake);
	view.lake.forEach((value, reel) => Object.assign(lakeShow.seats[reel], seat(reel), { value, part: parts[reel], quiet: isQuiet(view, reel) }));
	lakeShow.tags = [];
	Object.assign(lakeShow, { final: null, slamAt: null, flashAt: null, sixAt: null });
	// a feature that begins with all six up, or is come back to with them
	lakeShow.sixSeen = view.feature !== 'none' && view.lake.every((value) => value > 0);
	lakeShow.over = view.over;
	lakeShow.product = { value: view.product, from: view.product, at: -Infinity };
	lakeShow.line = null;
};
/** a line on the wall, in place of the one before it; null: none. It stays until the next spin, whatever is cleared meanwhile */
export const writeLine = (key: WallLine['key'] | null, reel = 0) => {
	lakeShow.line = key && { key, reel, at: nowTime() };
};
/** nothing of the last count stays. A light goes out and what leans rocks to a rest in its own time */
export const clearLakeMarks = () => {
	lakeShow.tags = [];
	Object.assign(lakeShow, { final: null, slamAt: null, flashAt: null, sixAt: null });
	lakeShow.seats.forEach((place) => place.lit !== null && Object.assign(place, { lit: null, missed: nowTime() }));
	rockBack();
};
export const moveProduct = (value: number) => {
	const { value: from, from: before, at } = lakeShow.product;
	const now = nowTime();
	// it is still going through the roof (game/wallNow.svelte.ts): it goes on, to where the wall has to be now
	const breaking = before < BREAKS && from >= BREAKS && now - at < seconds(BIGGER.roof);
	lakeShow.product = breaking ? { value, from: before, at } : { value, from, at: now };
};
/** the segments as the numbers on the screen have them (nothing is paid by this) */
export const shownSegments = () => segmentsOf(shownLake());
