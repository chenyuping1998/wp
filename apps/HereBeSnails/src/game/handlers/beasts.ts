import { stateBet } from 'state-shared';
import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

import { act, BEASTS, beastShow, enterBeasts, fellBeast, hurtBeast, INKS, isBoss, isLying, knock, launch, losesCrown, setQuill, slotOf, SNAIL_SLOT, splash } from '../beastShow.svelte';
import { placeOf } from '../beastPlace';
import { promisedReward, type Promised } from '../bookOrder';
import config from '../config';
import { SYMBOL_SIZE } from '../constants';
import { countBeat, holdMargin, lasts, marginTime, nextBeat, play, startSpin } from '../marginClock.svelte';
import { blastOf, cellCentre } from '../marginLayout';
import { CAP_AMOUNT } from '../roundView';
import { chainBeat, showTier, waitSeconds, type BeatLength } from '../showClock';
import { BEAST, BOSS, CLEAR, GILT, HIT, KILL, STRIKE } from '../showTiming';
import { HIT_CUES, killCue } from '../sounds';
import { board, cast, stateGame, stateGameDerived } from '../stateGame.svelte';
import { noteShown } from '../tableCheck';
import type { Position } from '../types';
import type { ClusterWin, HandlersOf } from '../typesBookEvent';
import { oneBlow, planBlows, type Blow } from '../volleyPlan';
import { duck, shake, showWin, sound } from './common';
import { endBatch, rewardHandlers } from './rewards';

/**
 * The beasts in the margin: what is thrown at them, what they lose, how they fall, the quill. What they pay is in rewards.ts.
 *
 * A clearing's groups are in the air when winInfo is over, and three more events belong to the same picture: beastDamage
 * says what the groups do when they land, updateTumbleWin puts the win on the bar as they do, strikeOut may follow. `volley`
 * below carries the picture from one to the next. Nothing in it is read from later events, except the floating reward's
 * picture (game/bookOrder.ts promisedReward), and that sets no time.
 *
 * Two lengths of beat meet here: what belongs to the clearing gets shorter along a chain (`beatOf`), a fall and the quill
 * take their own (`play` / `lasts`, game/marginClock.svelte.ts).
 */
type BeastEvent = 'beastSpawn' | 'beastDamage' | 'strikeOut' | 'beastReward' | 'bossPrize';

/** a beast that was hit just now and has this much or less left may be struck out (the rules say so): it pants */
const WORN_HP = config.feature.strikeOutMaxHp;
/** ... but the quill looks in only when one of them has this much or less, whether it strikes or not. It would be in the
 *  margin at every third clearing otherwise. One with more left is struck without a warning: the quill comes in late */
const PEEK_HP = 20;

type Point = { x: number; y: number };
type Volley = {
	wins: readonly ClusterWin[];
	beatOf: BeatLength;
	/** what each group does when it lands (game/volleyPlan.ts); null: the beast is down already, the maths says nothing of it */
	blows: (Blow | null)[];
	/** the picture that will float over a beast that falls */
	promised: (slot: number) => Promised;
	/** done when the last group has landed */
	landed: Promise<void>;
	falls: Promise<void>[];
	/** still up, with WORN_HP or less left, and whether the quill looks in at them */
	worn: number[];
	peek: boolean;
};
let volley: Volley | null = null;
/** who may be struck out after the volley that has just landed */
let worn: number[] = [];
/** who has been heard panting in this spin */
const panting = new Set<number>();

/** a new board, or a table put down at once: nothing is in the air any more */
export const dropVolley = () => {
	volley = null;
	worn = [];
	endBatch();
	startSpin();
	panting.clear();
	// HEAD COUNT heals nobody: they shake themselves before every spin, and it does not help
	if (stateGame.view.feature === 'season') beastShow.seats.forEach((seat, slot) => seat.hp < seat.maxHp && !isLying(slot) && act(slot, 'shake_off', 0.25));
};

/** turbo throws every group at once; so does a press of stop */
const together = () => showTier() > 0;

/** the groups are lit: whoever is afraid of them has seen it */
export const aimVolley = (wins: readonly ClusterWin[], beatOf: BeatLength) => {
	// a big WILD stays in one piece, whether it pays or not, until the board falls (quillAway)
	endBatch(beastShow.bigs);
	nextBeat();
	countBeat(beatOf(CLEAR.light) + beatOf(CLEAR.fall) + beatOf(CLEAR.bounce) + beatOf(CLEAR.reread));
	volley = { wins, beatOf, blows: [], promised: () => ({ reward: 'sealed' }), landed: Promise.resolve(), falls: [], worn: [], peek: false };
	const gold = stateGame.view.feature === 'gold';
	// one group says at once what it pays, and so does a volley. Groups that go one by one say it as they hit
	if (gold || wins.length === 1 || together()) tellGroups();
	if (gold) return;
	for (const slot of new Set(wins.map((win) => slotOf(win.symbol)))) {
		beastShow.seats[slot].afraid = marginTime.t;
		if (!isLying(slot)) act(slot, 'brace', Math.max(0.35, beatOf(CLEAR.light)));
	}
};
const tellGroups = () => stateGame.groups.forEach((group) => (group.at ??= marginTime.t));

/** the light is over. HEAD COUNT and the main game throw the groups; a gilded page turns them into leaf */
export const throwVolley = () => {
	if (!volley) return;
	const now = volley;
	now.landed = stateGame.view.feature === 'gold' ? leaf(now) : throwAll(now);
};
const popCue = (n: number) => `pop_${(1 + ((stateGame.clearing + n) % 3)) as 1 | 2 | 3}` as const;
const leaf = ({ wins, beatOf }: Volley) => {
	sound(popCue(0));
	board.clear(wins.flatMap((win) => win.positions));
	return waitSeconds(beatOf(GILT.pop));
};

/** one after the other, by slot. A long chain or a fourth beast shortens the gap; a beast that falls is watched first */
const throwAll = async (now: Volley) => {
	const { wins, beatOf } = now;
	const flights: Promise<void>[] = [];
	const long = stateGame.clearing >= 4;
	for (const [n, win] of wins.entries()) {
		if (n && !together()) {
			const gap = long ? CLEAR.volleyFast[0] : beatOf(n >= 3 ? CLEAR.volleyFast : CLEAR.volley);
			countBeat(gap);
			await waitSeconds(gap);
			if (now.blows[n - 1]?.falls) await flights[n - 1];
			await Promise.all(now.falls);
		}
		// one arm: a volley is one swing, and in the fast row every second one
		if (n === 0 || (!together() && ((!long && n < 3) || n % 2 === 0))) cast('throw', beatOf(CLEAR.gather), win.symbol);
		if (together()) tellGroups();
		flights.push(throwGroup(now, win, n));
	}
	countBeat(beatOf(CLEAR.gather) + beatOf(CLEAR.fly));
	await Promise.all(flights);
	if (wins.length > 1 && together()) {
		// what the slips said, none of them over the cap
		const amount = stateGame.groups.reduce((sum, group) => sum + group.amount, 0);
		stateGame.groups = [];
		if (amount) beastShow.sum = { amount, at: marginTime.t };
	}
};

const isIn = (cells: readonly Position[], { reel, row }: Position) => cells.some((cell) => cell.reel === reel && cell.row === row);
/** a cell that is gone leaves with a bang of its own: that long, s, and as large as this, in cells */
const POP = { seconds: 0.34, size: 1.3 };
const throwGroup = async (now: Volley, win: ClusterWin, n: number) => {
	const { wins, beatOf } = now;
	const page = stateGameDerived.page();
	const gather = beatOf(CLEAR.gather);
	const fly = beatOf(CLEAR.fly);
	const slot = slotOf(win.symbol);
	// a WILD that two groups share stays for the last of them; until then the waiting ones keep the light
	const waiting = wins
		.slice(n + 1)
		.flatMap((other) => other.positions)
		.filter((cell, i, all) => !isIn(all.slice(0, i), cell));
	// what stays on the board is not in the bunch, it only counts: for the damage, and for the place where they meet
	const going = win.positions.filter((cell) => !isIn(waiting, cell));
	const cells = going.map((cell) => ({ ...cellCentre(page, cell.reel, cell.row), wild: board.cellAt(cell)?.rawSymbol.name === 'W' }));
	board.clear(going);
	beastShow.bigs = beastShow.bigs.filter(({ cells }) => !cells.every((cell) => board.cellAt(cell)?.symbolState === 'explosion'));
	beastShow.lit = waiting.length ? { cells: waiting, frame: 'group' } : null;
	const to = placeOf(slot).heart;
	const way = ({ x, y }: Point) => Math.hypot(to.x - x, to.y - y);
	cells.sort((a, b) => way(a) - way(b));
	for (const { x, y } of cells) splash({ key: `maHit_${win.symbol.toLowerCase()}`, frames: 4, x, y, size: page.cell * POP.size, seconds: POP.seconds, under: true });
	launch({ symbol: win.symbol, ink: INKS[slot], cells, to, size: page.cell * 0.72, gather, fly });
	// it is won as its symbols burst: WIN counts from there on, not only when they land
	showWin(Math.min(CAP_AMOUNT, stateBet.winBookEventAmount + win.win));
	if (n === 0 || !together()) sound(popCue(n));
	await waitSeconds(gather);
	if (n === 0 || !together()) sound(`throw_${(1 + (n % 2)) as 1 | 2}`);
	await waitSeconds(fly);
	land(now, slot, win, n);
};

/** what bursts where a group lands, in sizes of the beast, by how hard it hits; never on the board */
const BLAST = [0, 1.35, 1.6, 1.9] as const;
/** a group has reached the margin: one cell of health per symbol goes */
const land = (now: Volley, slot: number, win: ClusterWin, n: number) => {
	const seat = beastShow.seats[slot];
	const { heart, body } = placeOf(slot);
	seat.afraid = null;
	if (stateGame.groups[n]) stateGame.groups[n].at ??= marginTime.t;
	const blow = now.blows[n];
	if (!blow) {
		knock(slot, lasts(HIT.react));
		splash({ key: 'maSplat', frames: 1, ...heart, size: body.size * 0.8, seconds: lasts(HIT.react) });
		return sound('hit_none');
	}
	// they land in the same moment: the last one does it for all of them
	const next = now.blows[n + 1];
	if (!blow.last && next && together()) {
		now.blows[n + 1] = oneBlow(blow, next);
		return;
	}
	const strength = blow.damage >= 100 ? 3 : blow.damage >= 70 ? 2 : 1;
	const after = together() ? n * 0.04 : 0;
	hurtBeast(slot, blow.hp, blow.damage, { bar: lasts(HIT.bar), count: lasts(HIT.count), after });
	// it lies there, or it is losing its crown
	if (blow.lying || losesCrown(slot)) knock(slot, lasts(HIT.react));
	else act(slot, 'hit', lasts(HIT.react), { strength, after });
	splash({ key: `maHit_${win.symbol.toLowerCase()}`, frames: 4, ...heart, size: Math.min(body.size * BLAST[strength], blastOf(stateGameDerived.page(), heart)), seconds: lasts(HIT.react) * 0.7 });
	noteShown('hit', blow.damage);
	sound(HIT_CUES[slot]);
	if (strength === 3) {
		sound('hit_huge');
		duck(-4, 0.4);
	} else if (strength === 2) sound('hit_big');
	sound(`beast_${BEASTS[slot]}`, { delay: 0.04 });
	if (blow.mark) passMark(slot, blow.mark);
	else if (blow.falls) now.falls.push(fall(slot, now.promised(slot)));
	else if (!isBoss(slot) && blow.last && blow.hp <= WORN_HP) {
		now.worn.push(slot);
		now.peek ||= blow.hp <= PEEK_HP;
		if (!panting.has(slot)) sound('beast_low');
		panting.add(slot);
	}
};
/** a boss has come past one of its four marks: it looks worse, and the prize of that mark is lit */
const passMark = (slot: number, mark: 1 | 2 | 3 | 4) => {
	noteShown('mark', slot * 10 + mark);
	sound(`boss_mark_${mark}`);
	beastShow.seats[slot].marked = { at: marginTime.t, seconds: lasts(BOSS.mark) };
	// the last one has nothing left after it: it goes down and stays there until the spin (HEAD COUNT: the round) is over
	act(slot, mark === 4 ? 'ko' : 'stage_up', lasts(BOSS.mark) * (mark === 4 ? 0.48 : 1), { strength: mark });
};

/** `slot` is at nothing: everything stands still, then it drops what it had */
const fall = async (slot: number, promised: Promised) => {
	const nth = Math.min(3, beastShow.fallen);
	noteShown('fall', slot);
	const token = lasts(KILL.token);
	const release = holdMargin();
	sound(killCue(nth + 1));
	duck(-6, 0.6);
	cast('fallen');
	const length = lasts(KILL.fall);
	fellBeast(slot, promised, { after: length - token, seconds: token });
	act(slot, 'ko', length, { strength: nth + 1 });
	const freeze = lasts(KILL.freeze) + nth * lasts(KILL.freezeStep);
	countBeat(freeze);
	await waitSeconds(freeze);
	release();
	const { body, heart } = placeOf(slot);
	splash({ key: 'maPoof', frames: 4, x: heart.x, y: body.foot - body.size * 0.25, size: body.size * (1.1 + 0.15 * nth), seconds: length });
	sound('token_rise', { delay: length - token });
	await play(KILL.fall);
};

export const volleyLanded = () => volley?.landed ?? Promise.resolve();
/** the tip of the quill comes in beside all it may strike. It does not say which of them, or whether it means it */
const lookIn = (slots: number[]) => {
	sound('quill_peek');
	setQuill('peek', lasts(STRIKE.peek) * 0.7, { slots, slot: null });
	return play(STRIKE.peek);
};
/** from the hit to the board falling. When a beast has very little left the quill looks in first, whether it strikes or not */
export const volleyRest = async () => {
	const now = volley;
	volley = null;
	worn = now?.worn ?? [];
	if (!now || stateGame.view.feature === 'gold') return;
	// the last hit is read in any case: the beast that fell may have been an earlier group's
	const rest = now.peek ? lookIn(now.worn) : waitSeconds(now.beatOf(CLEAR.hitLead));
	await Promise.all([rest, ...now.falls]);
};
/** the board moves on: the sum of a volley has been read, a big WILD that is left is four WILDs again (what falls takes them
 *  apart), and a quill that has not struck goes away */
export const quillAway = () => {
	Object.assign(beastShow, { sum: null, bigs: [] });
	if (beastShow.quill.phase !== 'peek') return;
	sound('quill_back');
	cast('dud');
	setQuill('back', lasts(STRIKE.quillBack));
};

/**
 * A spin of the main game has won nothing: every second time one of them has something to say about it, and every fourth
 * time the knight is cross with himself. When, and which of them, is read from the board, so a round looks the same whenever
 * it is shown. Nobody waits for it, and the next spin runs on under it (beastShow enterBeasts); turbo and a press of stop
 * leave it out. The snail is the one the knight is afraid of.
 */
const TAUNT_EVERY = 2;
const CROSS_EVERY = 4;
export const taunt = () => {
	const { board: cells, feature } = stateGame.view;
	if (!cells || feature !== 'none' || showTier() > 0) return;
	const n = numberOf(cells.map((reel) => reel.map(({ name }) => name).join()).join());
	if (n % CROSS_EVERY === 1) cast('dud');
	if (n % TAUNT_EVERY) return;
	const slot = Math.floor(n / TAUNT_EVERY) % BEASTS.length;
	act(slot, 'taunt', BEAST.taunt[0]);
	if (slot === SNAIL_SLOT) cast('scared');
};
/** a whole number that has nothing to see of the text it is made from */
const numberOf = (text: string) => {
	let n = 0x811c9dc5;
	for (const letter of text) n = Math.imul(n ^ letter.charCodeAt(0), 0x01000193);
	n = Math.imul(n ^ (n >>> 15), 0x2c1b3c6d);
	n = Math.imul(n ^ (n >>> 12), 0x297a2d39);
	return (n ^ (n >>> 15)) >>> 0;
};

export const beastHandlers: HandlersOf<BeastEvent> = {
	...rewardHandlers,

	/** six before a spin, or one in a fallen one's place. The board does not wait for them */
	beastSpawn: async (bookEvent) => {
		const { beasts } = bookEvent;
		if (beasts.length === 1 && !beastShow.seats[beasts[0].slot].coming) sound('beast_in');
		enterBeasts(beasts);
	},

	/** the groups are still in the air: this is what they do when they land */
	beastDamage: async (bookEvent, { bookEvents }) => {
		const { hits } = bookEvent;
		const promised = (slot: number) => promisedReward(bookEvents, bookEvent, slot, stateGame.view.feature);
		if (volley) {
			const { damagePerSymbol: perCell, bossStages: stages } = config.feature;
			Object.assign(volley, { blows: planBlows(volley.wins, hits, stateGame.before.beasts, { perCell, stages }), promised });
			await volley.landed;
			return;
		}
		// a round that is resumed between the groups and their landing: what they did, without them
		for (const { slot, hp, damage } of hits) hurtBeast(slot, hp, damage, { bar: lasts(HIT.bar), count: lasts(HIT.count) });
		await Promise.all(hits.filter(({ slot, hp }) => hp === 0 && !isBoss(slot)).map(({ slot }) => fall(slot, promised(slot))));
	},

	/** the quill crosses one out: the page goes quiet, the hand comes in, one stroke, the word */
	strikeOut: async (bookEvent, { bookEvents }) => {
		const { slot, damage } = bookEvent;
		// it has been looking at all who have little left; which one it means is seen at the stroke. It has not come yet when
		// they all had more than PEEK_HP, or when the round is resumed right here
		if (beastShow.quill.phase !== 'peek') await lookIn(worn.includes(slot) ? worn : [slot]);
		const { slots } = beastShow.quill;
		cast('strike');
		sound('strike_hush');
		duck(-14, lasts(STRIKE.hush) + lasts(STRIKE.hold) + lasts(STRIKE.stroke));
		beastShow.lit = { cells: [], frame: null };
		setQuill('raised', lasts(STRIKE.hush), { slots, slot: null });
		await play(STRIKE.hush);
		await play(STRIKE.hold);
		sound('strike_line');
		const stroke = lasts(STRIKE.stroke);
		setQuill('stroke', stroke, { slot });
		beastShow.struck = { slot, at: marginTime.t, seconds: stroke, wordAt: null };
		countBeat(stroke);
		// halfway across it the ink reaches the beast
		await waitSeconds(stroke * 0.5);
		// what it took is read until it falls
		hurtBeast(slot, 0, damage, { bar: 0.05, count: Math.min(lasts(HIT.count), stroke * 0.5 + lasts(STRIKE.read)) });
		act(slot, 'hit', lasts(HIT.react), { strength: 3 });
		noteShown('hit', damage);
		await waitSeconds(stroke * 0.5);
		sound('strike_stamp');
		duck(-8, 0.8);
		beastShow.struck.wordAt = marginTime.t;
		setQuill('read', lasts(STRIKE.read), { slot });
		await play(STRIKE.read);
		await fall(slot, promisedReward(bookEvents, bookEvent, slot, stateGame.view.feature));
		Object.assign(beastShow, { struck: null, lit: null });
		setQuill('away', 0, { slots: [], slot: null });
	},
};
