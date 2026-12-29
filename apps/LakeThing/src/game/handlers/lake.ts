import { allReadyAt, dimGap, joinSeat, lakeShow, LEAN, leanTo, lightGap, moveProduct, rockBack, setSeats, writeLine, type SegmentTag } from '../lakeShow.svelte';
import { jamShow } from '../jamShow.svelte';
import { callParts } from '../partCall.svelte';
import { boardLanded, oneClock } from '../restClock';
import { CAP_AMOUNT, isQuiet, underCap } from '../roundView';
import { PRODUCT_UNIT } from '../segments';
import { seconds, showTier, wait, waitSeconds } from '../showClock';
import { nowTime } from '../showTime.svelte';
import { askedOften, BIGGER, GAP, GAP_MISS_WAIT, JAM, JOIN, PAY, PAY_OVERLAP, refillBeats, ROOF, SIX, STEP_FACTOR, STRIKE } from '../showTiming';
import { stepCue } from '../sounds';
import { BREAKS } from '../tallWall';
import { board, cast, stateGame } from '../stateGame.svelte';
import { noteShown } from '../tableCheck.svelte';
import type { HandlersOf } from '../typesBookEvent';
import { banner, clearMarks, duck, endLoop, loop, shake, showWin, sound } from './common';

/**
 * The wall over the board: the gap that is looked into again (`lakeStir`), the bags of screws (`jamBurst`), the numbers that are
 * multiplied (`lakePay`). The events have the names the maths gave them.
 *
 * What a cabinet makes is on its label from the moment it stands (components/LakeRow.svelte): nothing here writes it. While it is paid,
 * the dowels are driven home and WIN steps up to it number by number.
 *
 * Everything up to the moment a new board can be seen is the same whether something comes or not: the same beats, the same
 * picture, the same sound. A wait is worked out from what is on the screen, never from the event's new symbols.
 */
type LakeEvent = 'lakeStir' | 'jamBurst' | 'backsGrow' | 'lakePay';

/** the numbers count slower the longer the cabinet is; `step` from 0 */
const stepFactor = (step: number) => STEP_FACTOR[Math.min(step, STEP_FACTOR.length - 1)];

export const lakeHandlers: HandlersOf<LakeEvent> = {
	lakeStir: async (bookEvent) => {
		const { view } = stateGame;
		const { reels } = bookEvent;
		// a little shorter from the second hand on, in a mode where every hand has this: by the number of hands and nothing else
		const often = askedOften(stateGame.hand, showTier());
		const line = oneClock();
		clearMarks();
		// the gap is lit, on the board and on the wall, and what stands beside it leans over; the rest steps back, the lead looks up
		stateGame.winningCells = reels.flatMap((reel) => board.reels[reel].reelState.symbols.map((_, row) => ({ reel, row })));
		reels.forEach((reel) => lightGap(reel));
		leanTo(reels[0], { by: LEAN.hold, over: seconds(GAP.lean) });
		writeLine('row.again', reels[0]);
		cast('lean');
		duck(-8, seconds(GAP.hold) + seconds(GAP.sink) + seconds(GAP.empty));
		loop('lake_hold_loop', 0.05);
		await line.wait(seconds(GAP.hold) * often);

		sound('lake_sink');
		leanTo(reels[0], { by: LEAN.empty, over: seconds(GAP.sink), how: 'even', trembles: true });
		await board.sink(bookEvent.explodingSymbols, seconds(GAP.sink));
		line.from();

		for (const [n, reel] of reels.entries()) {
			if (n) {
				// the other gap has been standing there empty and lit all the time: it flares up once more
				line.from();
				lightGap(reel);
				leanTo(reel, { by: LEAN.empty, over: seconds(GAP.lean), trembles: true });
				writeLine('row.again', reel);
				cast('lean');
				duck(-8, seconds(GAP.holdAgain));
				await line.wait(seconds(GAP.holdAgain));
			} else await line.wait(seconds(GAP.empty) * often);
			// one after the other, and the last one slowly: what it is can be seen when it lies there, and nobody looks at it before
			await board.refill(reel, bookEvent.newSymbols[reel], { beats: (holes) => fillWith(reel, refillBeats(holes, showTier(), often)), bounce: seconds(GAP.bounce) });
			const came = view.lake[reel] > 0;
			boardLanded();
			line.from();
			dimGap(reel, !came);
			writeLine(null);
			if (n === reels.length - 1) endLoop('lake_hold_loop', 0.05);
			if (!came) {
				sound('lake_miss');
				cast('miss');
				// the light goes out and the stools rock to a rest over whatever comes next
				rockBack();
				await line.wait(seconds(GAP.miss) * GAP_MISS_WAIT);
				continue;
			}
			// up it goes, and what stood at either side of it was never a stool: the top boards come level with one blow
			const level = seconds(JOIN.open) + seconds(JOIN.reach);
			sound('lake_join', { hitIn: level });
			cast('join');
			leanTo(null, { over: seconds(JOIN.open) });
			joinSeat(reel, view.lake[reel], isQuiet(view, reel));
			await line.wait(level);
			shake(0.5);
			callParts(reel);
			writeLine('row.joined', reel);
			await line.wait(seconds(JOIN.flip) + seconds(JOIN.read));
		}
		stateGame.winningCells = [];
		// the next light tells whether the new symbols win: it is not hurried
		stateGame.fresh = true;
	},

	/** all bags at once, and they stay empty until the board leaves. One that reaches no part stays shut and nothing waits for it */
	jamBurst: async (bookEvent) => {
		const jars = bookEvent.jars.filter(({ hits }) => hits.length);
		if (!jars.length) return;
		clearMarks();
		const line = oneClock();
		const phase = async (name: 'swell' | 'show' | 'spray' | 'grow', beat: readonly [number, number, number]) => {
			Object.assign(jamShow, { phase: name, at: line.at(), seconds: seconds(beat) });
			await line.wait(seconds(beat));
		};
		jamShow.jars = jars;
		stateGame.winningCells = jars.flatMap(({ reel, row, hits }) => [{ reel, row }, ...hits.map((hit) => ({ reel: hit.reel, row: hit.row }))]);
		cast('jam');
		sound('jam_swell');
		await phase('swell', JAM.swell);
		jars.forEach(board.spend);
		await phase('show', JAM.show);
		sound('jam_burst');
		shake(0.6);
		await phase('spray', JAM.spray);
		sound('jam_land');
		// between two bags a part is hit twice: the book's last word on it is what it says
		const after = new Map(jars.flatMap(({ hits }) => hits.map((hit) => [`${hit.reel},${hit.row}`, hit] as const)));
		after.forEach((hit) => board.raise(hit, hit.value));
		setSeats(stateGame.view);
		await phase('grow', JAM.grow);
		jamShow.phase = 'off';
		jamShow.jars = [];
		stateGame.winningCells = [];
	},

	/** TALLER THAN THE DOOR: the cabinet has grown as the parts came down, and its label with it. Now the book says it too, the dowels
	 *  flash, and the wall behind it scrolls down as far as it has come (components/Background.svelte). Nobody waits for the wall */
	backsGrow: async (bookEvent) => {
		const { before, view } = stateGame;
		setSeats(view);
		moveProduct(bookEvent.product);
		lakeShow.over = view.over;
		if (bookEvent.product === before.product) return;
		lakeShow.flashAt = nowTime();
		cast('measure');
		sound('big_tally');
		if (before.product < BREAKS && bookEvent.product >= BREAKS) throughTheRoof();
		noteShown('product', bookEvent.product);
		await wait(BIGGER.roll);
	},

	/** the stools all together; then the cabinets from the left, the numbers of each one after the other, and WIN goes up to what they make
	 *  so far. TALLER THAN THE DOOR does it once, at its end */
	lakePay: async (bookEvent) => {
		const { before, view } = stateGame;
		const final = view.feature === 'big';
		clearMarks();
		// nothing is counted while it is still on its way up
		await waitSeconds(allReadyAt() - nowTime());
		const line = oneClock();
		/** WIN, with `more` on top of what has been paid here; never over the cap */
		let paid = 0;
		const winAt = (more: number) => {
			const already = before.total + before.tumble;
			showWin(already + underCap([paid + more], CAP_AMOUNT - already)[0]);
		};
		// a segment that has no part in this spin pays nothing and is not counted
		lakeShow.tags = bookEvent.segments
			.filter(({ amount }) => amount > 0)
			.map((segment): SegmentTag => ({ ...segment, strikes: segment.values.map(() => Infinity), lifts: segment.values.map(() => Infinity), soft: segment.values.map((_, n) => isQuiet(view, segment.from + n)), flies: null, over: 0, paidAt: null }));
		const stools = lakeShow.tags.filter(({ values }) => values.length === 1);
		const cabinets = lakeShow.tags.filter(({ values }) => values.length > 1);
		banner.stools = !cabinets.length;

		if (final) {
			banner.counted = true;
			lakeShow.final = line.at();
			sound('final_hush');
			await line.wait(seconds(BIGGER.hush));
		} else if (!lakeShow.sixSeen && view.lake.every((number) => number > 0)) {
			// all six for the first time: a light runs along the top boards
			lakeShow.sixSeen = true;
			lakeShow.sixAt = line.at();
			sound('big_tally');
			cast('stepBack');
			await line.wait(seconds(SIX.show));
		}

		// the stools: each sits down and its tag goes straight to WIN, the next one sets out while it is still on its way
		if (stools.length) {
			const all = (stools.length - 1) * seconds(PAY.each);
			for (const [n, tag] of stools.entries()) {
				if (n) await line.wait(seconds(PAY.each));
				Object.assign(tag, { strikes: [line.at()], flies: line.at(), over: seconds(PAY.direct), paidAt: line.at() });
				if (!n && !lakeShow.line) writeLine('row.stool', tag.from);
				sound('pay_log');
				cast('nod');
			}
			for (const [n, tag] of stools.entries()) {
				await line.wait(n ? seconds(PAY.each) : seconds(PAY.direct) - all);
				paid += tag.amount;
				winAt(0);
				noteShown('segment', tag.amount);
			}
		}

		let step = 0;
		for (const [c, tag] of cabinets.entries()) {
			const beat = final ? BIGGER.next : PAY.next;
			// LEAVE IT UP: the sections without a part in this spin, all of them with one light knock
			const quiet = tag.soft.flatMap((soft, n) => (soft ? [n] : []));
			const lit = tag.soft.flatMap((soft, n) => (soft ? [] : [n]));
			if (quiet.length) {
				const ripple = seconds(PAY.ripple);
				quiet.forEach((place, n) => (tag.strikes[place] = line.at() + (ripple * (n + 0.5)) / quiet.length));
				sound(stepCue(step++));
				await line.wait(ripple);
			}
			let running = 1;
			for (const [n, place] of lit.entries()) {
				const next = seconds(beat);
				// the dowel before it has been loose since the last blow
				tag.lifts[place] = n ? tag.strikes[lit[n - 1]] : line.at();
				tag.strikes[place] = line.at() + next * STRIKE;
				sound(stepCue(++step), { hitIn: next * STRIKE });
				await line.wait(next * STRIKE);
				running *= tag.values[place];
				winAt(running * PRODUCT_UNIT);
				cast('nod');
				// the second cabinet begins a little before the first is done
				const early = n === lit.length - 1 && c < cabinets.length - 1 ? PAY_OVERLAP : 0;
				await line.wait(next * (stepFactor(n) - STRIKE - early));
			}
			tag.paidAt = line.at();
			paid += tag.amount;
			winAt(0);
			if (!final) sound('pay_total');
			noteShown('segment', tag.amount);
		}
		// WIN takes no more than what is left under the cap
		lakeShow.over = view.over;
		if (final) {
			lakeShow.slamAt = line.at();
			sound(bookEvent.amount >= 100_000 ? 'final_slam_top' : 'final_slam');
			shake(1.4);
			return await line.wait(seconds(BIGGER.slam) + seconds(BIGGER.hold));
		}
		if (cabinets.length) await line.wait(seconds(PAY.hold));
		sound('pay_in');
	},
};

/** what is heard and felt of it, on the wall's own clock (game/wallNow.svelte.ts): nobody waits */
const throughTheRoof = () => {
	const [thud, breaks] = [ROOF.thud, ROOF.breaks].map((share) => seconds(BIGGER.roof) * share);
	sound('big_grow', { hitIn: thud });
	sound('jam_burst', { hitIn: breaks });
	void waitSeconds(thud).then(() => shake(0.8));
	void waitSeconds(breaks).then(() => shake(1.5));
};

/** the stools lean all the way over while the last cell comes down. `beats`: when each of them falls, the lowest one first */
const fillWith = (reel: number, beats: ReturnType<typeof refillBeats>) => {
	const last = beats[beats.length - 1];
	leanTo(reel, { by: LEAN.last, over: last.fall, after: last.at, how: 'even', trembles: true });
	return beats;
};
