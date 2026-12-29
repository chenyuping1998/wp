import { GAVEL, SEAT_DOWN, SEAT_FIRST, SEAT_FOURTH_HOLD, SEAT_PLUS, SEAT_SECOND, SEAT_THIRD, SEAT_VOID, SWAN, type Beat } from './showTiming';
import { millis, seconds } from './showClock';
import { createBeat, easeIn, easeInOut, easeOut, keyframes, overshoot, type BeatClock } from './animate';
import { eventEmitter } from './eventEmitter';
import { readBid } from './roundView';
import { BOARD_DIMENSIONS } from './constants';
import { faceCue, lightCue, type SfxName } from './sounds';
import { idleClock } from './idleClock.svelte';
import { AWAKE, doze, PADDLE_UP } from './swanWake';
import type { RaisedPaddle } from './typesBookEvent';

/**
 * The five bidders above the reels: what their paddles do, and the gavel that multiplies.
 *
 * This file moves plain numbers; components/Seats.svelte, MultiplierPlate.svelte and SaleGavel.svelte draw them. The
 * handlers call `raisePaddles`, `swanBeat` and `strikeGavel` and wait for them.
 *
 * Two rules live here. No function that picks how long a beat lasts is given the digit (openBeat, voidBeat, plusBeat take
 * a seat and the LENGTH of the row): the wait never tells. And the digit is written into the seat only when the paddle is
 * edge-on, so no frame before that has it on the stage. The sounds keep the same rule: everything up to the turned face is
 * chosen by the seat and the length of the row; `faceSound` picks low, middle or high and is only called when the face is
 * fully round (design/check_show_timing.mjs holds both).
 */
export type SeatPose = 'rest' | 'look' | 'raise' | 'cheer' | 'droop' | 'gasp';
export type Seat = {
	/** on the front of the paddle; 0 = nothing to show, the paddle lies face down */
	digit: number;
	/** 0 lying on the rail, 1 up */
	up: number;
	/** 0 the back, 0.5 edge-on, 1 the front */
	turn: number;
	/** its number is part of the multiplier */
	counts: boolean;
	/** the row has been read since the number went up: only then is a paddle gold (counts) or grey (does not) */
	read: boolean;
	/** 0..1 light on the box while it is being read */
	lit: number;
	/** 0..1 light running up the reel from the paddle's cell to the seat */
	stamp: number;
	stampRow: number;
	/** extra size of the paddle while it lands: 0 = none */
	pop: number;
	/** trembles while it is held face down */
	nerves: number;
	pose: SeatPose;
};

const closedSeat = (): Seat => ({
	digit: 0, up: 0, turn: 0, counts: false, read: false, lit: 0, stamp: 0, stampRow: 0, pop: 0, nerves: 0, pose: 'rest',
});

export const seatShow = $state({
	seats: Array.from({ length: BOARD_DIMENSIONS.x }, closedSeat),
	/** the multiplier as read so far. length 0 = there is none and nothing is drawn */
	value: 0,
	length: 0,
	/** bumped every time the number changes: the plate pops */
	reads: 0,
	/** 0..1: everything but the seats steps back (the swan's beat) */
	quiet: 0,
	/** 0..1: her box has left the row and hangs over the board, close up (SwanCloseUp.svelte) */
	close: 0,
	/** 0..1: the camera creeps in while nobody knows */
	push: 0,
	/** how awake she is in the close-up (swanWake.ts) */
	wake: 0,
	/** 1 -> 0: the light behind her box as she wakes, and as her number turns up */
	flash: 0,
	/** 0..1: the paddles that count come forward to be multiplied */
	forward: 0,
	/** a number is being shown or multiplied: the room holds its breath */
	reading: false,
	/** a line under the seats: a key of the ui copy */
	caption: null as null | 'swanAsleep' | 'swanWakes' | 'swanSleepsOn',
	gavel: null as null | {
		lineWin: number;
		value: number;
		length: number;
		/** what the hit pays, as the book settles it */
		amount: number;
		/** what the card says right now */
		shown: number;
		/** 0 at rest, 1 raised, 2 down on the block */
		swing: number;
		struck: boolean;
		alpha: number;
		/** the stamp comes down: 0..1 */
		stamp: number;
		/** the gavel comes in: 0..1 */
		arrive: number;
		/** 0..1 while everything jumps and settles after the blow */
		after: number;
	},
});

let beat: BeatClock = createBeat();
/** a press on the stop button: the paddle on its way up shows its number now, and that number is then read at full length */
export const hurrySeats = () => beat.skip();
const startBeat = () => {
	beat = createBeat();
	eventEmitter.broadcast({ type: 'stopButtonEnable' });
	return beat;
};

const play = (name: SfxName, how: { rate?: number; delay?: number; hitIn?: number } = {}) => eventEmitter.broadcast({ type: 'soundOnce', name, ...how });
const duck = (db: number, how: { hz?: number; hold?: number; back?: number } = {}) => eventEmitter.broadcast({ type: 'soundDuck', db, ...how });
const release = (inSeconds: number) => eventEmitter.broadcast({ type: 'soundRelease', seconds: inSeconds });
/** the number is on the screen, all of it: now, and not before, it may sound like what it is */
const faceSound = (seat: Seat) => play(faceCue(seat.digit));
/** the numbers that have just joined the row, each a step higher */
const lightSounds = (from: number, to: number, gap: number) => {
	for (let n = from + 1; n <= to; n++) play(lightCue(n), { delay: (n - from - 1) * gap });
};

const allPose = (pose: SeatPose, except: number[] = []) =>
	seatShow.seats.forEach((seat, index) => {
		if ((index > 0 || seat.digit) && !except.includes(index)) seat.pose = pose;
	});
const restPoses = () =>
	seatShow.seats.forEach((seat) => (seat.pose = seat.digit && !seat.counts ? 'droop' : 'rest'));
/** the four bidders react to the board; the swan sleeps on unless her paddle is up */
export const roomPose = (pose: SeatPose) => (pose === 'rest' ? restPoses() : allPose(pose, seatShow.seats[0].digit ? [] : [0]));

/** the number the seats spell, left to right */
const read = (digits: readonly number[]) => {
	const bid = readBid(digits);
	seatShow.seats.forEach((seat, index) => {
		seat.counts = index < bid.length;
		seat.read = seat.digit > 0;
	});
	if (bid.value !== seatShow.value) seatShow.reads += 1;
	seatShow.value = bid.value;
	seatShow.length = bid.length;
	return bid;
};

const raise = (seat: Seat, ms: number) =>
	beat.animate(ms, (u) => (seat.up = u), overshoot(1.4));
/** the digit goes on at the edge-on frame: nothing before that carries it */
const flip = async (seat: Seat, digit: number, ms: number, atEdge?: () => void, slow = false) => {
	// the snap in the file falls on the edge-on frame
	play(slow ? 'paddle_flip_slow' : 'paddle_flip', { hitIn: ms / 2000 });
	let turned = false;
	await beat.animate(ms, (u) => {
		if (u >= 0.5 && !turned) {
			turned = true;
			seat.digit = digit;
			atEdge?.();
		}
		seat.turn = u;
	});
};
const pop = (seat: Seat, ms: number, size: number) => beat.animate(ms, (u) => (seat.pop = size * (1 - easeOut(u))));
const tremble = (seat: Seat, ms: number) =>
	beat.animate(ms, (u) => (seat.nerves = u >= 1 ? 0 : Math.sin(u * ms * 0.045) * (0.35 + 0.65 * u)));
/** light the digits already up, one after the other from the left, inside `ms` */
const reread = async (count: number, ms: number) => {
	if (count <= 0) return;
	const each = ms / count;
	for (let index = 0; index < count; index++) {
		await beat.animate(each, (u) => (seatShow.seats[index].lit = u < 1 ? Math.max(0.55, Math.sin(Math.PI * u)) : 0.55));
	}
};
const lightRow = (length: number, ms: number) =>
	beat.animate(ms, (u) => {
		for (let index = 0; index < length; index++) seatShow.seats[index].lit = Math.max(0, Math.min(1, u * length - index + 0.35));
	});
const lightsDown = (ms: number) => {
	const from = seatShow.seats.map((seat) => seat.lit);
	return beat.animate(ms, (u) => seatShow.seats.forEach((seat, index) => (seat.lit = from[index] * (1 - u))), easeInOut);
};

type RowBeat = { stamp: Beat; raise: Beat; hold: Beat; flip: Beat; read: Beat; relight: Beat; reread?: Beat; slam?: Beat; join?: Beat };
/** which row of the timing table: by how many digits the row will have, never by which digit */
const rowBeat = (length: number): RowBeat => (length <= 1 ? SEAT_FIRST : length === 2 ? SEAT_SECOND : SEAT_THIRD);

type Step = { seat: number; row: number; first: boolean; last: boolean };

const stamp = async (step: Step, ms: number) => {
	const seat = seatShow.seats[step.seat];
	seat.stampRow = step.row;
	await beat.animate(ms, (u) => (seat.stamp = u), easeOut);
	seat.stamp = 0;
};

const openBeat = async (length: number, step: Step, put: (seat: Seat, ms: number) => Promise<void>, digits: () => readonly number[]) => {
	const seat = seatShow.seats[step.seat];
	const t = rowBeat(length);
	const slow = length >= 3;
	play('paddle_land');
	if (step.first) await stamp(step, millis(t.stamp));
	if (t.reread) await reread(Math.min(length - 1, step.seat), millis(t.reread));
	seat.pose = 'raise';
	play(slow ? 'paddle_rise_slow' : 'paddle_rise');
	if (length === 2) duck(-8);
	if (slow) duck(-10, { hz: 400 });
	await raise(seat, millis(t.raise));
	if (length >= 2) allPose('look', [step.seat]);
	eventEmitter.broadcast({ type: 'soundLoop', name: 'paddle_hold', fade: 0.08 });
	if (slow) {
		play('crowd_hush');
		play('gavel_tap');
		play('gavel_tap', { delay: 0.35 });
	}
	await tremble(seat, millis(t.hold) + (length >= 4 ? millis(SEAT_FOURTH_HOLD) : 0));
	eventEmitter.broadcast({ type: 'soundLoopEnd', name: 'paddle_hold', fade: 0.05 });
	await put(seat, millis(t.flip));
	beat.settle();
	faceSound(seat);
	if (length >= 2) release(0.5);
	if (t.slam) {
		eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.35 });
		await pop(seat, millis(t.slam), 0.42);
	}
	const joined = seatShow.length;
	const bid = read(digits());
	seat.pose = 'cheer';
	if (t.join) {
		lightSounds(joined, bid.length, seconds(t.join) / Math.max(1, bid.length));
		if (length === 2) play('crowd_ooh', { delay: 0.1 });
		allPose('cheer');
		await Promise.all([lightRow(bid.length, millis(t.join)), t.slam ? null : pop(seat, millis(t.join), 0.26)]);
		if (slow) play('crowd_cheer');
	} else {
		lightSounds(joined, bid.length, 0.1);
		seat.lit = 1;
		void pop(seat, millis(t.read) * 0.7, 0.26);
	}
	await beat.hold(millis(t.read));
	if (step.last) await lightsDown(millis(t.relight));
};

const voidBeat = async (step: Step, put: (seat: Seat, ms: number) => Promise<void>, digits: () => readonly number[]) => {
	const seat = seatShow.seats[step.seat];
	seat.pose = 'raise';
	play('paddle_land');
	play('paddle_rise');
	await raise(seat, millis(SEAT_VOID.raise));
	await put(seat, millis(SEAT_VOID.flip));
	beat.settle();
	read(digits());
	seat.pose = 'droop';
	play('paddle_void');
	await beat.hold(millis(SEAT_VOID.read));
};

const plusBeat = async (step: Step, put: (seat: Seat, ms: number) => Promise<void>, digits: () => readonly number[]) => {
	const seat = seatShow.seats[step.seat];
	const top = seat.digit === 9; // it is up already and everybody can read it; it cannot go any higher
	seat.pose = 'raise';
	play('paddle_land');
	play('paddle_rise');
	await beat.animate(millis(SEAT_PLUS.lift), (u) => (seat.up = 1 + 0.12 * Math.sin(Math.PI * Math.min(1, u) * 0.5)), easeOut);
	seat.turn = 0;
	await put(seat, millis(SEAT_PLUS.flip));
	beat.settle();
	read(digits());
	play(top ? 'digit_max' : 'digit_raise');
	seat.lit = seat.counts ? 1 : 0;
	seat.pose = seat.counts ? 'cheer' : 'droop';
	void beat.animate(millis(SEAT_PLUS.read) * 0.8, (u) => (seat.up = 1.12 - 0.12 * u), easeInOut);
	void pop(seat, millis(SEAT_PLUS.read) * 0.8, 0.24);
	await beat.hold(millis(SEAT_PLUS.read));
	if (step.last) await lightsDown(120);
};

/**
 * One paddleRaise event. `before` = the digits before it. Left to right, one paddle at a time; the light that runs up the
 * reel opens the first and the lights go down after the last.
 */
export const raisePaddles = async (
	paddles: readonly RaisedPaddle[],
	before: readonly number[],
	turnWild: (paddle: RaisedPaddle) => void,
	onPaddle: (length: number) => void = () => {},
	/** the sale opens with two paddles nobody has landed: no light comes up from the board */
	{ fromBoard = true }: { fromBoard?: boolean } = {},
) => {
	startBeat();
	seatShow.reading = true;
	const digits = [...before];
	for (let index = 0; index < paddles.length; index++) {
		const paddle = paddles[index];
		digits[paddle.reel] = paddle.digit;
		const length = readBid(digits).length;
		const counts = paddle.reel < length;
		const step: Step = {
			seat: paddle.reel,
			row: paddle.row,
			first: index === 0 && fromBoard,
			last: index === paddles.length - 1,
		};
		const put = (seat: Seat, ms: number) => flip(seat, paddle.digit, ms, () => turnWild(paddle));
		const now = () => digits;
		onPaddle(counts ? length : 0);
		if (paddle.kind === 'raise') await plusBeat(step, put, now);
		else if (counts) await openBeat(length, step, put, now);
		else await voidBeat(step, put, now);
	}
	// a last paddle that does not count ends on its own beat, which leaves the one before it at full light
	if (seatShow.seats.some((seat) => seat.lit > 0)) await lightsDown(120);
	restPoses();
	seatShow.seats.forEach((seat) => (seat.up = seat.digit ? 1 : 0));
	seatShow.reading = false;
};

/** the wait, as she sees it: a deeper breath, one eye, a nod back, her head comes up, and there it hangs */
const WAKING = [[0, 0], [0.16, 0.1], [0.34, 1], [0.5, 2.1], [0.63, 1.75], [0.84, 3.1], [1, 2.9]] as const;
const closeUpHome = (ms: number) => beat.animate(ms, (u) => ((seatShow.close = 1 - u), (seatShow.push = 1 - u)), easeInOut);

/** Reel 1 has no number, the spin won, somebody is waiting. The first 1.1 s are the same whichever way it goes. */
export const swanBeat = async ({ woke, digit, digits, seated, onAnswer }: { woke: boolean; digit: number; digits: readonly number[]; /** false in free spins: she is on the stage and always bids, nothing says she is asleep */ seated: boolean; onAnswer: (woke: boolean) => void }) => {
	startBeat();
	const swan = seatShow.seats[0];
	seatShow.caption = seated ? 'swanAsleep' : null;
	seatShow.reading = true;
	play('crowd_hush');
	duck(-14);
	allPose('look');
	const breath = doze(idleClock.t);
	seatShow.wake = breath;
	const grow = overshoot(0.9);
	await beat.animate(millis(SWAN.hush), (u) => {
		seatShow.quiet = easeOut(u);
		if (!seated) return;
		seatShow.close = Math.max(0.001, grow(u));
		seatShow.wake = breath * (1 - easeInOut(u));
	});
	play('swan_stir');
	await beat.animate(millis(SWAN.wait), (u) => {
		if (!seated) return;
		seatShow.push = u;
		seatShow.wake = keyframes(u, WAKING, easeInOut) + 0.05 * Math.sin(u * 34) * Math.min(1, u * 3);
	});
	onAnswer(woke);
	if (!woke) {
		beat.settle();
		seatShow.caption = 'swanSleepsOn';
		allPose('droop');
		play('swan_sleep');
		const from = seatShow.wake;
		await beat.animate(millis(SWAN.sleepOn), (u) => (seatShow.wake = keyframes(u, [[0, from], [0.2, from + 0.15], [0.75, 0.1], [1, 0.45]], easeInOut)));
		if (seated) void closeUpHome(millis(SWAN.home));
	} else {
		seatShow.caption = seated ? 'swanWakes' : null;
		// her call falls on the moment the paddle starts to rise
		play('swan_wake', { hitIn: seconds(SWAN.startle) });
		duck(-8, { hold: 1.2 });
		const from = seatShow.wake;
		await beat.animate(millis(SWAN.startle), (u) => {
			seatShow.wake = keyframes(u, [[0, from], [0.4, AWAKE + 0.12], [0.7, AWAKE - 0.12], [1, AWAKE]], easeInOut);
			if (seated) seatShow.flash = 1 - u;
		});
		await beat.animate(millis(SWAN.raise), (u) => {
			seatShow.wake = AWAKE + (PADDLE_UP - AWAKE) * easeOut(Math.min(1, u * 1.8));
			swan.up = overshoot(1.4)(u);
		});
		await flip(swan, digit, millis(SWAN.flip));
		beat.settle();
		faceSound(swan);
		const { length } = readBid(digits);
		if (seated) {
			eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.3 });
			await beat.animate(millis(SWAN.show), (u) => {
				seatShow.flash = 1 - u;
				swan.pop = 0.16 * (1 - easeOut(u));
			});
		}
		for (let count = 1; count <= length; count++) {
			// her box is back in the row before her number is read as part of it
			if (count === 1 && seated) await closeUpHome(millis(SWAN.home));
			if (count === 1) seatShow.close = 0;
			read([...digits.slice(0, count), ...digits.slice(count).map(() => 0)]);
			const seat = seatShow.seats[count - 1];
			seat.lit = 1;
			seat.pose = 'cheer';
			play(lightCue(count));
			if (count === 3) play('crowd_cheer');
			await pop(seat, millis(SWAN.light), 0.3);
		}
		read(digits);
		await beat.hold(millis(SWAN.read));
	}
	seatShow.caption = null;
	if (!woke) release(0.6);
	seatShow.reading = false;
	await Promise.all([
		beat.animate(seated && !woke ? millis(SWAN.home) : 160, (u) => (seatShow.quiet = 1 - u)),
		lightsDown(160),
	]);
	Object.assign(seatShow, { quiet: 0, close: 0, push: 0, wake: 0, flash: 0 });
	if (woke) restPoses();
};

/** x1 takes no gavel: multiplying by one is not a moment (the caller goes straight on) */
export const strikeGavel = async ({
	lineWin,
	value,
	length,
	amount,
	onRaise,
	onHit,
	onShown,
}: {
	lineWin: number;
	value: number;
	length: number;
	amount: number;
	/** the gavel starts up; it lands so many seconds from now */
	onRaise: (hitIn: number) => void;
	onHit: () => void;
	onShown: (amount: number) => void;
}) => {
	startBeat();
	seatShow.reading = true;
	seatShow.gavel = { lineWin, value, length, amount, shown: lineWin, swing: 0, struck: false, alpha: 0, stamp: 0, arrive: 0, after: 0 };
	const gavel = seatShow.gavel;
	for (let index = 0; index < length; index++) seatShow.seats[index].lit = 1;
	if (value >= 10) allPose('gasp');
	onRaise(seconds(GAVEL.show) + seconds(GAVEL.raise) + seconds(GAVEL.strike));
	await beat.animate(millis(GAVEL.show), (u) => {
		gavel.alpha = Math.min(1, u * 2.2);
		gavel.arrive = easeOut(u);
		seatShow.forward = easeOut(u);
	});
	play('gavel_lift');
	duck(-10);
	await beat.animate(millis(GAVEL.raise), (u) => (gavel.swing = u), easeOut);
	await beat.animate(millis(GAVEL.strike), (u) => (gavel.swing = 1 + u), easeIn);
	beat.settle();
	gavel.struck = true;
	onHit();
	const heavy = length >= 3;
	play(heavy ? 'gavel_strike_heavy' : 'gavel_strike');
	duck(heavy ? -14 : -10, heavy ? { hold: 0.8, back: 0.8 } : { hold: 0.4, back: 0.5 });
	eventEmitter.broadcast({ type: 'soundLoop', name: 'mult_roll', fade: 0.05 });
	eventEmitter.broadcast({ type: 'soundLoop', name: 'mult_roll', rate: 1.25 });
	eventEmitter.broadcast({ type: 'boardFrameImpact', strength: length >= 3 ? 1.7 : 1.1 });
	allPose('cheer');
	const ms = millis(length >= 3 ? GAVEL.readBig : GAVEL.read);
	const settling = beat.animate(ms, (u) => (gavel.after = u));
	await Promise.all([
		beat.animate(Math.min(180, ms * 0.35), (u) => (gavel.stamp = u), easeOut),
		beat.animate(ms * 0.62, (u) => (gavel.shown = Math.round(lineWin + (amount - lineWin) * u)), easeOut),
	]);
	gavel.shown = amount;
	eventEmitter.broadcast({ type: 'soundLoopEnd', name: 'mult_roll', fade: 0.05 });
	play('mult_end');
	onShown(amount);
	await Promise.all([settling, beat.hold(ms * 0.38)]);
	await beat.animate(millis(GAVEL.out), (u) => {
		gavel.alpha = 1 - u;
		seatShow.forward = 1 - easeInOut(u);
	});
	seatShow.forward = 0;
	seatShow.gavel = null;
	await lightsDown(80);
	restPoses();
	seatShow.reading = false;
};

/** the paddles go down before a new spin */
export const paddlesDown = async () => {
	const seats = seatShow.seats.filter((seat) => seat.digit > 0 || seat.up > 0);
	if (!seats.length) return;
	const clock = createBeat();
	seatShow.value = 0;
	seatShow.length = 0;
	const from = seats.map((seat) => seat.up);
	await clock.animate(millis(SEAT_DOWN), (u) => seats.forEach((seat, index) => (seat.up = from[index] * (1 - u))), easeIn);
	placeSeats([0, 0, 0, 0, 0]);
};

/** the table as it stands, without a show: a new round, a resumed one, a feature's opening */
export const placeSeats = (digits: readonly number[]) => {
	const { length, value } = readBid(digits);
	seatShow.seats.forEach((seat, index) => {
		const digit = digits[index] ?? 0;
		Object.assign(seat, closedSeat(), digit ? { digit, up: 1, turn: 1, counts: index < length, read: true } : {});
		if (digit && index >= length) seat.pose = 'droop';
	});
	seatShow.value = value;
	seatShow.length = length;
	Object.assign(seatShow, { quiet: 0, close: 0, push: 0, wake: 0, flash: 0, forward: 0 });
	seatShow.reading = false;
	seatShow.caption = null;
	seatShow.gavel = null;
};
/** nothing of an old round's show may be left when a new one starts */
export const clearSeatShow = () => {
	beat.skip();
	seatShow.gavel = null;
	seatShow.caption = null;
	Object.assign(seatShow, { quiet: 0, close: 0, push: 0, wake: 0, flash: 0, forward: 0 });
	seatShow.reading = false;
	eventEmitter.broadcast({ type: 'soundLoopEnd', name: 'paddle_hold' });
	eventEmitter.broadcast({ type: 'soundLoopEnd', name: 'mult_roll' });
	seatShow.seats.forEach((seat) => ((seat.lit = 0), (seat.stamp = 0), (seat.nerves = 0), (seat.pop = 0)));
};
