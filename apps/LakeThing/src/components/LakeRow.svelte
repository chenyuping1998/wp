<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import { easeInOut, easeOut } from '../game/animate';
	import { barSpots } from '../game/barSpots.svelte';
	import { CABINET, DOWEL, HUNG, LABEL, OUTLINE, PAINT, PENCIL, RIM, STOOL, TAG, TALL, WRONG } from '../game/cabinet';
	import { getContext } from '../game/context';
	import { debugging } from '../game/debug';
	import { leanOf, readyAt, riseOf, shadeOf, stoolOf, type Seat, type SegmentTag, type WallLine } from '../game/lakeShow.svelte';
	import { canvasLine, gameText } from '../game/i18nText';
	import { buildOf, centreOf, growthOf, inkShift, labelOf, labelRoom, letters, LINE, lineBeside, lineOver, lineSize, maximumAt, numberNarrow, tagNarrow, tagOf, tagPaid, wallY, type PageLayout, type Rect, type Scene } from '../game/pageLayout';
	import { ACTION_DEEP, PAPER } from '../game/palette';
	import { numberIn, rulesLang } from '../game/rulesCommon';
	import { say } from '../game/say';
	import { seconds, showTier } from '../game/showClock';
	import { progress, showTime, useShowTime } from '../game/showTime.svelte';
	import { BIGGER, crossAt, DROP, dropsAt, GAP, offAt, RISE, SIX, tagLeft } from '../game/showTiming';
	import { LOG_UNIT, segmentsOf, type Segment } from '../game/segments';
	import { noteWrong } from '../game/tableCheck.svelte';
	import { twoLines } from '../game/twoLines';
	import { MAX_WIN_MULTIPLE } from '../game/winLevelMap';
	import InkText from './InkText.svelte';
	import LakeDoor from './LakeDoor.svelte';
	import LakeSection from './LakeSection.svelte';
	import NineSlice from './NineSlice.svelte';

	/**
	 * The wall over the board: six pencil outlines, one over every reel, from the first spin to the last.
	 *
	 * A section on its own is a crooked stool with one small tag stuck on its seat: what it pays, nothing else. Two or more side by side
	 * are ONE cabinet on its own legs: one height, one set of doors, each with its number painted on it at the same place, a round dowel
	 * with a × in every joint, and one paper label on its top edge with what they make together. A stool that becomes a part of one loses
	 * its tag first, then it is a door with a number, and the × beside it comes last (game/timing/lake.ts CROSS). Between a cabinet and the next piece
	 * that pays stands a +. An empty outline has nothing written in it.
	 *
	 * The label is never blank and never counts from 1: from the moment a cabinet stands it says what its numbers make, and another
	 * number when they change. The dowels come up with it, loose. While it is paid they are driven home and the doors light up, from
	 * the left; what steps up is WIN.
	 *
	 * TALLER THAN THE DOOR (`big`): all six are up from the start and grow together, one more slice of body under the doors for every 1
	 * that is added.
	 *
	 * Everything is here from the start and only shown when its turn comes: six sections, five dowels, six tags, as many labels as there
	 * can be cabinets. Nothing is built in the frame it is needed in.
	 */
	type Props = {
		page: PageLayout;
		/** which wall it is: the pencil has another colour on each */
		scene: Scene;
		seats: readonly Seat[];
		/** the segments as the seats have them */
		segments: readonly Segment[];
		/** those that are being paid */
		tags: readonly SegmentTag[];
		/** `final`: TALLER THAN THE DOOR is counted for the last time, since when; `slamAt`: the last word; `flashAt`: it has grown */
		final: number | null;
		slamAt: number | null;
		flashAt: number | null;
		/** all six are up for the first time: since when the light runs along them */
		sixAt: number | null;
		/** the total is more than the round can pay */
		over?: boolean;
		line: WallLine | null;
	};
	const props: Props = $props();
	const context = getContext();
	onMount(useShowTime);

	const page = $derived(props.page);
	const cell = $derived(page.cell);
	const lake = $derived(page.lake);
	/** TALLER THAN THE DOOR */
	const big = $derived(props.scene === 'big');
	const RAD = Math.PI / 180;
	const REELS = props.seats.length;
	/** as many cabinets, stools side by side with nothing between them, as six places can hold */
	const CABINETS = 2;
	const STOOLS = 3;
	const at = <T,>(n: number, make: (n: number) => T) => Array.from({ length: n }, (_, i) => make(i));
	/** up and down again, once */
	const bell = (u: number) => (u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u));

	// ── how high the cabinet stands ──────────────────────────────────────────────────────────────────────────────
	/** its number, on the way from the last one: what stands under the door follows it */
	const sizeOf = ({ value, was, pulse }: Seat) => (pulse && value > 0 ? pulse.from + (value - pulse.from) * easeOut(progress(pulse.at, seconds(RISE.up))) : value || was);
	/** 0 to 1: it is pressed down to make room for the last total, which is larger once it is paid */
	const pressed = $derived(props.final === null ? 0 : easeInOut(progress(props.final, seconds(BIGGER.hush))));
	const MOST = TALL.height + TALL.full;
	const tall = $derived(big ? growthOf(props.seats.map(sizeOf), MOST + (CABINET.height - MOST) * pressed) : null);
	const build = $derived(buildOf(tall));
	const most = $derived(Math.max(...props.seats.map(sizeOf)) - 1);

	// ── what leans ───────────────────────────────────────────────────────────────────────────────────────────────
	const spanOf = (reel: number) => props.segments.find(({ from, to }) => from <= reel && reel <= to) ?? { from: reel, to: reel };
	/** nothing is asked of it: it has stood there for a while, upright, and is not being paid. 0 to 1 */
	const CALM = { after: 0.9, over: 0.6 };
	const calm = $derived.by(() => {
		if (props.tags.length || props.final !== null || props.seats.some(({ lit, lean }) => lit !== null || lean.to)) return 0;
		const last = Math.max(...props.seats.map(({ upAt, downAt, pulse, lean, missed }) => Math.max(upAt ?? 0, downAt ?? 0, pulse?.at ?? 0, missed ?? 0, lean.at > 0 ? lean.at + lean.over : 0)));
		return Math.max(0, Math.min(1, (showTime.t - last - CALM.after) / CALM.over));
	});
	/** 0 to 1 and back to 0 within `long` seconds, once in every `every`; `turn`: which time it is */
	const now = $derived(showTime.t);
	const every = (seconds: number, long: number, shift = 0) => {
		const time = now + shift * seconds;
		return { u: bell((time % seconds) / long), turn: Math.floor(time / seconds) };
	};
	/** a stool rocks on its short leg, and now and then it gets up on that until it is nearly level */
	const swayOf = (reel: number) => {
		const [slow, turn] = [((now + reel * 1.3) / 8) % 1, Math.floor((now + reel * 1.3) / 8)];
		const side = turn % 2 ? 1 - easeInOut(Math.min(1, slow * 8)) : easeInOut(Math.min(1, slow * 8));
		return calm * (1.6 * Math.sin((Math.PI * 2 * now) / 3.25 + reel) - side * 3.4 * props.seats[reel].lean.foot);
	};
	/** a door goes open a little by itself, one at a time, and is shut again; one that hangs stirs, and hangs as it did */
	const idleDoor = $derived.by(() => {
		const { u, turn } = every(10.4, 1.8);
		return { reel: (turn * 5) % REELS, by: calm * u };
	});
	/** a tall thing is never quite still: the whole of it, from its foot. No further, or a corner of the fifth door would be behind the frame */
	const towers = (late = 0) => (big ? 0.0035 * calm * Math.sin((Math.PI * 2 * (now - late)) / 6.5) : 0);
	/** a cabinet leans in one piece, over the corner that is next to the gap */
	const poseOf = (reel: number, late = 0) => {
		const lean = leanOf(props.seats[reel]);
		const { from, to } = spanOf(reel);
		const x = big ? lake.x + lake.width / 2 : lake.x + (lean > 0 ? to + 1 : from) * cell;
		const y = wallY(page, 0);
		return { x: x + openAt(reel) * cell, y, pivot: { x, y }, rotation: lean * 1.3 * RAD + towers(late) };
	};

	// ── the count ────────────────────────────────────────────────────────────────────────────────────────────────
	/** how the blow on a section's number looks: `lift`, its dowel has come loose; `since`, seconds since the blow */
	const blows = $derived(
		props.seats.map((_, reel) => {
			const tag = props.tags.find(({ from, to, values }) => values.length > 1 && from <= reel && reel <= to);
			if (!tag) return null;
			const n = reel - tag.from;
			return { first: n === 0, soft: tag.soft[n], lift: tag.soft[n] ? 0 : easeOut(progress(tag.lifts[n], 0.07)), since: now - tag.strikes[n] };
		}),
	);
	/** cells: a joint stands open while its dowel is loose, and is shut by the blow; all that is right of it moves with it */
	const SEAM = 0.03;
	const seamOf = (reel: number) => {
		const blow = blows[reel];
		return !blow || blow.first || blow.soft ? 0 : SEAM * blow.lift * (blow.since < 0 ? 1 : 1 - Math.min(1, blow.since / 0.03));
	};
	/** what is seen in an open joint is the wood behind it, never the wall: one board from the top to the base, a little wider than the joint */
	const TONGUE = { wide: SEAM + 0.05, colour: PAINT.gap };
	const openAt = (reel: number) => {
		const { from } = spanOf(reel);
		let open = 0;
		for (let r = from + 1; r <= reel; r++) open += seamOf(r);
		return open;
	};

	// ── the sections ─────────────────────────────────────────────────────────────────────────────────────────────
	/** TALLER THAN THE DOOR: the smallest number is the one that is worth most to add to. None while all are the same */
	const least = $derived(big && new Set(props.seats.map(({ value }) => value)).size > 1 ? Math.min(...props.seats.map(({ value }) => value)) : 0);
	const sections = $derived(
		props.seats.map((seat, reel) => {
			const { section } = riseOf(seat, reel);
			const blow = blows[reel];
			const since = blow && blow.since >= 0 ? blow.since : null;
			const shade = shadeOf(seat);
			// it is lit by the blow and stays lit; one without a part in this spin only for a moment
			const lit = since === null ? (least && seat.value === least && props.final === null ? 0.16 + 0.07 * Math.sin(now * 2.4) : 0) : blow?.soft ? 0.4 * bell(since / 0.34) : 1 - 0.45 * Math.min(1, since / 0.4);
			// it flies open as the cabinet shoots up, and shut again
			const flies = seat.upAt === null ? 0 : 0.8 * Math.exp(-6 * Math.max(0, now - seat.upAt)) * Math.abs(Math.sin((now - seat.upAt) * 14));
			const stirs = idleDoor.reel === reel ? idleDoor.by : 0;
			const wrong = WRONG[reel];
			// put in right, and wrong as soon as all of it stands; on its way down it stays as it was
			const off = wrong === 'shut' ? 0 : seat.value > 0 ? offAt(now - dropsAt(seat, showTier()), showTier(), HUNG[wrong].jolts) - HUNG[wrong].jolts * stirs : 1;
			return {
				seat,
				reel,
				pose: poseOf(reel),
				up: section > 0.004,
				// it is up before the one on its left: that one has the leg under their joint
				first: reel > 0 && section > riseOf(props.seats[reel - 1], reel - 1).section + 0.004,
				stool: stoolOf(page, seat, reel, wallY(page, build.height * section), swayOf(reel)),
				// the middle of its door, and of its number
				x: lake.x + (reel + 0.5) * cell,
				y: wallY(page, build.height * section - (build.height - build.number)),
				lit,
				blow: since === null ? 0 : (blow?.soft ? 0.3 : 1) * bell(since / 0.2),
				opens: Math.max(flies, stirs * 0.6),
				off,
				shade: since === null ? shade : 0,
				sits: props.tags.reduce((sum, { from, to, flies }) => (from === reel && to === reel && flies !== null ? 0.06 * bell(progress(flies, 0.2)) : sum), 0),
			};
		}),
	);
	/** since when the last of the doors is dropping that hang wrongly: one knock each, as it comes to hang */
	const drops = $derived(Math.max(...props.seats.map((seat, reel) => (WRONG[reel] === 'shut' || seat.part === 'log' || seat.part === 'none' || dropsAt(seat, showTier()) > now ? -Infinity : dropsAt(seat, showTier())))));
	let heard = -Infinity;
	$effect(() => {
		if (drops <= heard) return;
		heard = drops;
		const since = untrack(() => now) - drops;
		if (since < 0.1) context.eventEmitter.broadcast({ type: 'soundOnce', name: 'tumble_land_1', hitIn: Math.max(0, seconds(DROP.fall) - since) });
	});
	const pop = (at: number | null, by: number) => (at === null ? 1 : 1 + by * bell(progress(at, 0.28)));

	// ── the joints ───────────────────────────────────────────────────────────────────────────────────────────────
	/** the dowel between `reel` and the one after it: it comes out when both of them stand, and stays as high as the one that came last */
	const joints = $derived(
		at(REELS - 1, (reel) => {
			const [left, right] = [props.seats[reel], props.seats[reel + 1]];
			const joined = left.value > 0 && right.value > 0 && left.part !== 'none' && right.part !== 'none';
			const late = (left.upAt ?? -Infinity) > (right.upAt ?? -Infinity) ? reel : reel + 1;
			const { section } = riseOf(props.seats[late], late);
			const cross = crossAt(left, right, showTier());
			const blow = blows[reel + 1];
			// loose: lifted and turned back a little. The blow turns it a quarter, a hair too far, and it is flush
			const turned = !blow ? 0 : blow.since < 0 ? -12 * blow.lift : blow.since < 0.05 ? -12 + 110 * (blow.since / 0.05) : 90 + 8 * (1 - Math.min(1, (blow.since - 0.05) / 0.05));
			const size = !blow ? 1 : blow.since < 0 ? 1 + 0.22 * blow.lift : 0.9 + (blow.soft ? 0.1 : 0.32) * (1 - easeOut(Math.min(1, blow.since / 0.05)));
			const flash = props.flashAt === null ? 0 : bell(progress(props.flashAt, seconds(BIGGER.roll) * 1.6));
			return { reel, up: joined && now >= cross, open: joined && seamOf(reel + 1) > 0, pose: poseOf(reel + 1), y: wallY(page, build.height * section - (build.height - build.number)), rotation: turned * RAD, scale: size * (1 + 0.18 * flash) * (0.5 + 0.5 * easeOut(progress(cross, 0.1))) * pop(cross, 0.25) };
		}),
	);

	// ── the label ────────────────────────────────────────────────────────────────────────────────────────────────
	const payingOf = ({ from }: Segment) => props.tags.find((tag) => tag.from === from) ?? null;
	/** as the rules write it: in German 25,000 would be read as 25. A space in it does not end the line */
	const figure = (value: number) => numberIn(rulesLang(), value).replace(/\s/g, '\u00a0');
	/** a tenth of the number, as it is paid: 0.2 */
	const logText = (value: number) => `${figure((value * LOG_UNIT) / 100)}×`;
	const totalText = (value: number) => `${figure(value)}×`;
	const POP = 0.28;
	/** from its foot, and never larger than there is room for */
	const popOf = (at: number | null) => (at === null ? 1 : 0.72 + 0.28 * easeOut(progress(at, POP)));

	const feeds = ({ from, to }: Segment) => big || props.seats.slice(from, to + 1).some(({ quiet }) => !quiet);
	/** what stands there by now: a section that is still on its way up is not multiplied yet, and the cabinet it comes to keeps its label */
	const standing = $derived(segmentsOf(props.seats.map((seat) => (showTime.t >= readyAt(seat) ? seat.value : 0))).filter(({ from, to }) => to > from));
	/** one for every cabinet that has a part in this spin */
	const labelled = $derived(
		standing.filter(feeds).map((segment) => {
			const text = totalText(segment.product);
			const last = Math.max(...props.seats.slice(segment.from, segment.to + 1).map((seat) => Math.max(readyAt(seat), seat.pulse?.at ?? -Infinity)));
			const paying = payingOf(segment);
			return { segment, at: last > 0 ? last : null, text, box: labelOf(page, segment, text, build.height), paidAt: paying?.paidAt ?? null };
		}),
	);
	/** ... in as many places as there are, whether something stands there or not */
	const labels = $derived(at(CABINETS, (n) => labelled[n] ?? null));
	/** the corner of a label comes up by itself now and then, and lies down again */
	const curl = $derived(every(5.2, 0.9).u * calm * 1.4 * RAD);

	// ── the stools ───────────────────────────────────────────────────────────────────────────────────────────────
	/** what it pays goes to WIN on the bar, in a curve: how long that takes at the most, and from when on it is away */
	const FLIGHT = 0.2;
	const leavesAt = ({ flies, over }: { flies: number | null; over: number }) => (flies === null ? Infinity : flies + over - Math.min(FLIGHT, over));
	/** its tag, from the middle of the stool's foot: it lies on the seat and hangs over with it. When the stool turns out to be a part of a
	 *  cabinet the tag folds down onto the seat and is gone before anything else happens */
	const stools = $derived(
		props.seats.map((seat, reel) => {
			const alone = seat.part === 'log' && seat.value > 0;
			const left = alone ? 1 : tagLeft(seat, now);
			const text = logText(seat.value || seat.was || 1);
			const box = tagOf(page, reel, text);
			const { stool, sits } = sections[reel];
			const paying = props.tags.find(({ from, to }) => from === reel && to === reel) ?? null;
			// there is one tag: while it is on its way the seat is bare, then the next one is laid on it
			const [leaves, back] = paying?.flies != null ? [leavesAt(paying), paying.flies + paying.over] : [Infinity, Infinity];
			return {
				reel,
				text,
				value: seat.value,
				stool,
				box: { ...box, x: box.x - stool.x, y: box.y - wallY(page, 0) + sits * STOOL.height * cell },
				shown: left > 0 && !seat.quiet,
				away: now >= leaves && now < back,
				quiet: alone && seat.quiet,
				scale: now >= back ? easeOut(progress(back, 0.12)) : paying?.flies != null ? 1 + (tagPaid(page, box) - 1) * popOf(paying.flies) : easeOut(left),
				paid: paying?.flies != null && now < back,
			};
		}),
	);
	/** a slip is turned round the middle of its foot: this one is put where its own middle stays */
	const aslant = (box: Rect, turn: number): Rect => ({ ...box, x: box.x - (Math.sin(turn) * box.height) / 2, y: box.y - ((1 - Math.cos(turn)) * box.height) / 2 });
	/** no frame shows what a stool pays next to a × (only with ?lakedebug=1) */
	$effect(() => {
		if (!debugging) return;
		for (const { reel, up } of joints) if (up) for (const beside of [stools[reel], stools[reel + 1]]) if (beside.shown) noteWrong(`the wall: ${beside.text} over reel ${beside.reel + 1} and a × beside it`);
	});
	const flights = $derived(
		at(STOOLS, (n) => {
			const tag = props.tags.filter(({ flies }) => flies !== null)[n];
			if (!tag || tag.flies === null) return null;
			const long = Math.min(FLIGHT, tag.over);
			const u = progress(leavesAt(tag), long);
			if (now < leavesAt(tag) || u >= 1) return null;
			const { text, stool, box } = stools[tag.from];
			const up = -centreOf(box).y;
			const start = { x: stool.x + Math.sin(stool.swing) * up, y: stool.y - Math.cos(stool.swing) * up };
			const v = u * u;
			return { text, x: start.x + (barSpots.win.x - start.x) * v, y: start.y + (barSpots.win.y - start.y) * v - Math.sin(Math.PI * v) * cell * 0.6, scale: 1.1 - 0.35 * v };
		}),
	);

	/** the reels a slip beside this one's label may lie over: up to the tags and labels of its neighbours */
	const freeAt = ({ from }: Segment, neighbours = props.segments) => {
		const before = neighbours.filter(({ to }) => to < from).at(-1);
		const after = neighbours.find((segment) => segment.from > from);
		return { from: before ? before.to + 1 : 0, to: after ? after.from - 1 : props.seats.length - 1 };
	};
	/** ... up to the next cabinet: for a slip that hangs over the stools */
	const clearAt = (segment: Segment) => freeAt(segment, props.segments.filter(({ from, to }) => to > from));
	/** its words, its figure */
	const maximum = $derived(gameText('introMaxWin', { max: '|' }).split(/\s*\|/).map((part, n) => (n ? `${figure(MAX_WIN_MULTIPLE)}${part}` : part)));
	/** the maximum win is named beside the largest total, or over WIN, from the moment it stands until the numbers go */
	const capped = $derived.by(() => {
		if (!props.over || !labelled.length) return null;
		const largest = labelled.reduce((best, one) => (one.segment.product > best.segment.product ? one : best));
		if (payingOf(largest.segment) && largest.paidAt === null) return null;
		return { ...maximumAt(page, largest.box, maximum, barSpots.win, freeAt(largest.segment), clearAt(largest.segment)), at: largest.paidAt };
	});
	/** it hangs on the wall: nothing else that is written has that place */
	const cappedHere = $derived(capped?.rows === 2 ? capped : null);
	/** over the gaps between two that pay, one of them a cabinet at least: at the height of the labels, so the outline stays empty. Not
	 *  over a gap that is looked into again: that has its words there */
	const plus = $derived(
		props.segments.slice(1).flatMap((right, n) => {
			const left = props.segments[n];
			const asked = props.seats.slice(left.to + 1, right.from).some(({ lit }) => lit !== null);
			const pays = (segment: Segment) => props.seats.slice(segment.from, segment.to + 1).some(({ quiet }) => !quiet);
			return !asked && pays(left) && pays(right) && (left.to > left.from || right.to > right.from) ? [lake.x + ((left.to + 1 + right.from) / 2) * cell] : [];
		}),
	);

	// ── the short lines ──────────────────────────────────────────────────────────────────────────────────────────
	const LINES = ['row.again', 'row.joined', 'row.stool'] as const;
	/** on two rows, each a line of its own to the canvas: an Arabic one is isolated by itself */
	const lineOf = (key: WallLine['key']) => twoLines(say(key)).map(canvasLine).join('\n');
	const line = $derived.by(() => {
		if (!props.line) return null;
		const { key, reel, at } = props.line;
		const words = lineOf(key);
		if (key !== 'row.joined') {
			const here = lake.x + (reel + 0.5) * cell;
			const near = plus.find((x) => Math.abs(x - here) < cell * 1.6);
			return { key, at, box: lineOver(page, reel, words, key === 'row.stool', near === undefined ? 0 : Math.sign(here - near)) };
		}
		// beside the label of the cabinet it is about; the maximum win has that place when it is named
		const about = labelled.find(({ segment }) => segment.from <= reel && reel <= segment.to);
		const box = about && !cappedHere ? lineBeside(page, about.box, words, freeAt(about.segment), clearAt(about.segment)) : null;
		return box && { key, at, box };
	});
	/** under a slip that stands there a + waits */
	const pluses = $derived.by(() => {
		const clear = plus.filter((x) => [cappedHere, line].every((slip) => !slip || Math.abs(x - centreOf(slip.box).x) > slip.box.width / 2 + cell * 0.15));
		return at(2, (n) => clear[n] ?? null);
	});
	/** the light that runs along the top boards when all six are up */
	const runs = $derived(props.sixAt === null ? 0 : progress(props.sixAt, seconds(SIX.show)));

	// ── the outlines ─────────────────────────────────────────────────────────────────────────────────────────────
	/** pencil: each breathes a little after the one before it, and now and then one is drawn over once more */
	const pencil = (reel: number) => {
		const { u, turn } = every(10.4, 0.9, 0.5);
		return 0.84 + 0.08 * Math.sin(Math.PI * 2 * (now / 6.5 - reel / 6)) + ((turn * 5) % REELS === reel ? 0.16 * u : 0);
	};
	const glows = ({ lit, missed }: Seat) => (lit !== null ? easeOut(progress(lit, 0.16)) * (0.86 + 0.14 * Math.sin((showTime.t - lit) * 9)) : missed !== null ? 1 - progress(missed, seconds(GAP.miss)) : 0);
	/** a text that is not shown has to say something: figures nobody sees are kept as they were */
	const letterOf = (what: Parameters<typeof letters>[1]) => letters(page, what);
	/** the papers: their pictures' height without the nothing round them, and the corners that are never stretched, px */
	const AIR = RIM * 400;
	const TAG_ART = { key: 'lkLake_tag', high: 136, slice: 40 };
	const LABEL_ART = { key: 'lkLake_label', high: 208, slice: 56 };
	/** the × on a dowel is two bars across a square of DOWEL.mark, a fifth of it thick, with round ends */
	const CROSS = { long: Math.SQRT2 * 0.8 + 0.2, thick: 0.2 };
	/** a figure has nothing under its line: that much higher, of its letter size, its ink stands in the middle */
	const HIGHER = 0.06;
	const PLUS = { size: 0.24, thick: 0.062, colour: 0xe8583f };
</script>

{#snippet label(box: Rect, art: { key: string; high: number; slice: number }, text: string, size: number, paid: boolean, scale: number, rotation = 0, narrow: number | null = null)}
	<Container x={box.x + box.width / 2} y={box.y + box.height} {scale} {rotation}>
		<NineSlice key={art.key} x={-box.width / 2} y={-box.height} width={box.width} height={box.height} slice={art.slice} margin={AIR} k={box.height / art.high} />
		<Container y={-box.height / 2 - size * HIGHER} scale={{ x: narrow ?? 1, y: 1 }}>
			<InkText x={inkShift(text) * size} {text} fontSize={size} maxWidth={narrow === null ? labelRoom(page, box) : undefined} tracking={0} fill={paid ? ACTION_DEEP : PAINT.ink} rolls />
		</Container>
	</Container>
{/snippet}

{#snippet bar(long: number, thick: number, colour: number, rotation: number)}
	<Rectangle anchor={0.5} width={long * cell} height={thick * cell} borderRadius={(thick / 2) * cell} backgroundColor={colour} {rotation} />
{/snippet}

<!-- always six of them, and always these: nothing on the wall ever makes room for a seventh -->
<Container>
	{#each props.seats as seat, reel (reel)}
		{@const place = { x: lake.x + reel * cell, y: wallY(page, CABINET.outline + OUTLINE.air), width: cell, height: cell * (CABINET.outline + OUTLINE.air) }}
		<Sprite key="lkLake_outline" {...place} tint={PENCIL[props.scene]} alpha={pencil(reel)} />
		<Sprite key="lkLake_outline_lit" {...place} alpha={glows(seat)} />
	{/each}
</Container>
<Container>
	<!-- the frame's edge: what goes up comes from under it -->
	<Rectangle isMask x={lake.x - cell} y={lake.y - cell} width={lake.width + cell * 2} height={lake.height + cell} />
	<Container>
		{#each joints as { reel, open } (reel)}
			<Container {...poseOf(reel)} visible={open}>
				<Rectangle x={lake.x + (reel + 1 - 0.025) * cell} y={wallY(page, build.height) + cell * 0.012} width={TONGUE.wide * cell} height={(build.height - build.legs - 0.024) * cell} backgroundColor={TONGUE.colour} />
			</Container>
		{/each}
	</Container>
	<Container>
		{#each sections as { seat, reel, pose, first, shade, stool, sits } (reel)}
			<LakeSection {page} {seat} {reel} {pose} {first} {stool} {sits} {tall} under={big ? sizeOf(seat) - 1 : 0} {most} {shade} />
		{/each}
	</Container>
	<!-- the light along the top boards -->
	<Container visible={runs > 0 && runs < 1} alpha={0.75}>
		<Rectangle x={lake.x + (runs * (REELS + 1.2) - 1.2) * cell} y={wallY(page, build.height)} width={cell * 1.2} height={cell * build.top} backgroundColor={PAPER} borderRadius={cell * build.top * 0.4} />
	</Container>
	<!-- the doors in front of all the bodies: one that hangs reaches over the board under it -->
	<Container>
		{#each sections as { reel, pose, up, x, y, off, opens, lit, shade, blow } (reel)}
			<Container {...pose} visible={up}>
				<LakeDoor {page} {reel} {x} {y} low={big} {off} {opens} {lit} {shade} {blow} />
			</Container>
		{/each}
	</Container>
	<Container>
		{#each joints as { reel, up, pose, y, rotation, scale } (reel)}
			<Container {...pose} visible={up}>
				<Container x={lake.x + (reel + 1) * cell} {y} {scale} {rotation}>
					<Sprite key="lkLake_dowel" anchor={0.5} width={cell * DOWEL.size} height={cell * DOWEL.size} />
					<Container y={-DOWEL.up * cell}>
						{@render bar(DOWEL.mark * CROSS.long, DOWEL.mark * CROSS.thick, PAINT.ink, Math.PI / 4)}
						{@render bar(DOWEL.mark * CROSS.long, DOWEL.mark * CROSS.thick, PAINT.ink, -Math.PI / 4)}
					</Container>
				</Container>
			</Container>
		{/each}
	</Container>
	<Container>
		{#each sections as { seat, reel, pose, up, x, y, blow, shade } (reel)}
			{@const number = String(seat.value || seat.was || 1)}
			<Container {...pose} visible={up}>
				<Container {x} {y} scale={(1 + 0.16 * blow) * pop(seat.pulse?.at ?? null, 0.3)}>
					<Container scale={{ x: numberNarrow(page, reel, number), y: 1 }}>
						<!-- its edge is the wood it stands on -->
						<InkText x={inkShift(number) * letterOf('number')} y={-letterOf('number') * HIGHER} text={number} fontSize={letterOf('number')} tracking={0} fill={PAINT.ink} edge={shade > 0.5 ? PAINT.panelDim : PAINT.panel} rolls />
					</Container>
				</Container>
			</Container>
		{/each}
	</Container>
	<!-- the stools' tags: they come up with their stools and hang over with them -->
	<Container>
		{#each stools as { reel, stool, text, value, box, shown, away, quiet, scale, paid } (reel)}
			<Container x={stool.x} y={stool.y} rotation={stool.swing}>
				<Container visible={shown && !away}>
					{@render label(aslant(box, stool.tilt - stool.swing), TAG_ART, text, letterOf('tag'), paid, scale, stool.tilt - stool.swing, tagNarrow(page, box, text))}
				</Container>
				<!-- nothing of it is paid: no tag, and its number stands on the seat -->
				<Container visible={quiet}>
					<InkText y={-(STOOL.height + TAG.quiet) * cell - letterOf('tag') * HIGHER} text={value || 1} fontSize={letterOf('tag')} fill={PENCIL[props.scene]} edge={PENCIL[props.scene]} rolls />
				</Container>
			</Container>
		{/each}
	</Container>
</Container>
<Container>
	{#each pluses as x, n (n)}
		<Container visible={x !== null}>
			<Container x={x ?? 0} y={wallY(page, CABINET.height - LABEL.over + LABEL.height / 2)}>
				{@render bar(PLUS.size, PLUS.thick, PLUS.colour, 0)}
				{@render bar(PLUS.size, PLUS.thick, PLUS.colour, Math.PI / 2)}
			</Container>
		</Container>
	{/each}
</Container>
<Container>
	{#each labels as shown, n (n)}
		<Container {...poseOf(shown?.segment.from ?? 0, 0.8)} visible={shown !== null}>
			{@render label(shown?.box ?? labelOf(page, { from: 0, to: 1 }, '1×'), LABEL_ART, shown?.text ?? '1×', letterOf('total'), shown?.paidAt != null, shown?.paidAt != null ? 1 + (LABEL.paid - 1) * popOf(shown.paidAt) : popOf(shown?.at ?? null), curl)}
		</Container>
	{/each}
</Container>
<Container>
	{#each [capped] as slip}
		{@const box = slip?.box ?? lineOver(page, 1, 'M')}
		{@const letter = slip?.letter ?? lineSize(page, box)}
		<!-- WIN takes no more than the maximum: said where the total stands, or where WIN does, on a slip of its own -->
		<Container label="wall:maximum" {...centreOf(box)} scale={popOf(slip?.at ?? null)} visible={slip !== null}>
			<InkText text={slip?.rows === 1 ? canvasLine(maximum.join(' ')) : maximum.map(canvasLine).join('\n')} fontSize={letter} maxWidth={box.width - letter * LINE.air} fill={ACTION_DEEP} slip={box.height / letter} />
		</Container>
	{/each}
</Container>
<Container>
	{#each LINES as key (key)}
		{@const here = line?.key === key ? line : null}
		{@const box = here?.box ?? lineOver(page, 1, 'M')}
		{@const letter = lineSize(page, box)}
		<Container {...centreOf(box)} scale={popOf(here?.at ?? null)} visible={here !== null}>
			<InkText text={lineOf(key)} fontSize={letter} maxWidth={box.width - letter * LINE.air} slip={box.height / letter} />
		</Container>
	{/each}
</Container>
<Container>
	{#each flights as flight, n (n)}
		{@const box = tagOf(page, 0, flight?.text ?? '1×')}
		<Container x={flight?.x ?? 0} y={flight?.y ?? 0} scale={flight?.scale ?? 1} visible={flight !== null}>
			{@render label({ ...box, x: -box.width / 2, y: -box.height / 2 }, TAG_ART, flight?.text ?? '1×', letterOf('tag'), true, 1, 0, tagNarrow(page, box, flight?.text ?? '1×'))}
		</Container>
	{/each}
</Container>
