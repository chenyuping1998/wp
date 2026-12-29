import { placeOf } from '../beastPlace';
import { act, beastShow, comeIn, deal, FEARS, hearBeast, INKS, isLying, SNAIL_SLOT, splash } from '../beastShow.svelte';
import { countBeat, lasts, marginTime, nextBeat, play } from '../marginClock.svelte';
import { cellCentre } from '../marginLayout';
import { waitSeconds } from '../showClock';
import { BOSS, REWARD, SNAIL } from '../showTiming';
import { wildCue } from '../sounds';
import { board, stateGame, stateGameDerived } from '../stateGame.svelte';
import { noteShown } from '../tableCheck';
import type { Position } from '../types';
import type { BookEventOfType, HandlersOf } from '../typesBookEvent';
import { duck, shake, showWin, sound } from './common';

/**
 * What the beasts pay, once the board has nothing left to clear: in the order they fell, the board in the dark from the
 * first call to the next light. The bosses pay last.
 */

/** a second beast of the same batch pays without a call of its own */
let batch = false;
export const endBatch = (keep: typeof beastShow.bigs = []) => {
	batch = false;
	Object.assign(beastShow, { lit: null, targets: [], sum: null, bigs: keep });
};

type CellReward = Extract<BookEventOfType<'beastReward'>, { positions: Position[] }>;

export const rewardHandlers: HandlersOf<'beastReward' | 'bossPrize'> = {
	beastReward: async (bookEvent) => {
		const { slot } = bookEvent;
		const seat = beastShow.seats[slot];
		nextBeat();
		beastShow.lit = { cells: [], frame: null };
		if (slot === SNAIL_SLOT) await openShell(stateGame.view.feature === 'none');
		// the big WILD rises in the time of the call
		else if (!batch && bookEvent.reward !== 'bigWild') {
			sound('reward_call');
			seat.token.hopAt = marginTime.t;
			if ('positions' in bookEvent) shrink(bookEvent, lasts(REWARD.call));
			await play(REWARD.call);
		}
		batch = true;
		seat.reward = null;
		switch (bookEvent.reward) {
			case 'wild':
			case 'bigWild':
			case 'symbols':
				await changeCells(bookEvent);
				// the next light is a look at what these cells have done
				stateGame.fresh = true;
				break;
			case 'prize':
				sound('prize_show');
				await showPrize(slot, bookEvent.prize, 0);
				break;
			case 'addSpins':
				beastShow.gift = { slot, spins: bookEvent.spins, at: marginTime.t, fly: null };
				sound('spins_add');
				await play(REWARD.addRead);
				beastShow.gift.fly = { at: marginTime.t, seconds: lasts(REWARD.addFly) };
				await play(REWARD.addFly);
				beastShow.gift = null;
				break;
			default:
				sound(bookEvent.reward === 'season' ? 'badge_season' : 'badge_gold');
				beastShow.badge = { feature: bookEvent.reward, at: marginTime.t };
				await play(SNAIL.badge);
				await play(SNAIL.badgeHold);
		}
		if (!seat.coming) nextOne(slot);
		// what follows is a light of its own, or nothing: the board does not stay in the dark for it
		const dark = beastShow.lit;
		void waitSeconds(0.5).then(() => {
			if (beastShow.lit === dark && !stateGame.view.pendingRewards.length) beastShow.lit = null;
		});
	},

	/** what a boss has left behind: after the last clearing of a spin, or after the last spin of HEAD COUNT */
	bossPrize: async (bookEvent) => {
		const { slot, stage } = bookEvent;
		nextBeat();
		// the fourth stands on the board
		beastShow.lit = stage === 4 ? { cells: [], frame: null } : null;
		if (!beastShow.prized) {
			if (!isLying(slot)) act(slot, 'brace', 0.35);
			await play(BOSS.call);
		}
		beastShow.prized = true;
		sound(`boss_prize_${stage}`);
		const hold = lasts([BOSS.hold1, BOSS.hold2, BOSS.hold3, BOSS.hold4][stage - 1]);
		// the fourth has the whole page to itself: the music is gone until it is in WIN
		duck(stage === 4 ? -60 : -6, hold + (stage === 4 ? lasts(BOSS.fly) : 0));
		act(slot, isLying(slot) ? 'ko_yield' : 'yield', hold);
		if (stage >= 3) shake(stage - 2);
		await showPrize(slot, bookEvent.prize, stage);
		beastShow.seats[slot].paidAt = marginTime.t;
		if (!isLying(slot)) act(slot, 'yield_end', 0.35);
		beastShow.lit = null;
		// the prize is in `tumble` already, and no updateTumbleWin follows it
		showWin(stateGame.view.total + stateGame.view.tumble);
	},
};

/** outside the features the shell looks and sounds the same whatever is in it: nothing here may read what it holds */
const openShell = async (sealed: boolean) => {
	if (sealed) {
		duck(-12, lasts(SNAIL.shell) + lasts(SNAIL.shake));
		beastShow.shell = 'closed';
		act(SNAIL_SLOT, 'shell_in', lasts(SNAIL.shell));
		sound('snail_shell');
		await play(SNAIL.shell);
		beastShow.shell = 'shaking';
		act(SNAIL_SLOT, 'shell_shake', lasts(SNAIL.shake));
		sound('snail_shake');
		await play(SNAIL.shake);
	} else {
		// in HEAD COUNT nothing is kept back: it is in its shell in the time of the call
		beastShow.shell = 'closed';
		act(SNAIL_SLOT, 'shell_in', lasts(REWARD.call));
		await play(REWARD.call);
	}
	beastShow.shell = 'open';
	const crack = lasts(SNAIL.crack);
	act(SNAIL_SLOT, 'shell_crack', crack, { until: 'badge_out' });
	sound('snail_crack');
	const { heart, body } = placeOf(SNAIL_SLOT);
	splash({ key: 'maPoof', frames: 4, ...heart, size: body.size * 1.5, seconds: lasts(SNAIL.crack) * 2 });
	countBeat(crack);
	// what was in it comes out as the halves part, and they fall under it
	await hearBeast(SNAIL_SLOT, 'badge_out', crack * 1.5);
};

/** the fallen one has paid: the next walks in, over what is left of a shell */
const nextOne = (slot: number) => {
	beastShow.shell = null;
	comeIn(slot);
	sound('beast_in');
};

/** a number on a plate, then into WIN. A boss hands it out: the plate comes when its clip says so */
const showPrize = async (slot: number, amount: number, stage: number) => {
	noteShown('prize', amount);
	beastShow.prize = { slot, amount, stage, at: stage ? null : marginTime.t, fly: null };
	const hold = stage ? [BOSS.hold1, BOSS.hold2, BOSS.hold3, BOSS.hold4][stage - 1] : REWARD.prizeRead;
	const out = () => beastShow.prize && (beastShow.prize.at ??= marginTime.t);
	if (stage) void hearBeast(slot, 'prize_out', lasts(hold) * 0.5).then(out);
	await play(hold);
	out();
	const fly = stage ? BOSS.fly : REWARD.prizeFly;
	beastShow.prize.fly = { at: marginTime.t, seconds: lasts(fly) };
	await play(fly);
	sound('prize_in');
	beastShow.prize = null;
};

/** the cells that are about to change draw back */
const shrink = ({ positions }: CellReward, seconds: number) => {
	const page = stateGameDerived.page();
	beastShow.targets = positions.map((cell) => ({ ...cellCentre(page, cell.reel, cell.row), key: `ma${board.cellAt(cell)?.rawSymbol.name ?? 'W'}`, at: marginTime.t, seconds }));
};
/** gold cards one by one, one big card, or a handful of what the next beast is afraid of */
const changeCells = async (event: CellReward) => {
	const { slot, reward, toSymbol, positions } = event;
	const page = stateGameDerived.page();
	const from = placeOf(slot).token;
	const place = ({ reel, row }: Position) => cellCentre(page, reel, row);
	const symbol = toSymbol === 'W' ? { name: toSymbol, wild: true } : { name: toSymbol };
	const frame = toSymbol === 'W' ? null : INKS[FEARS.indexOf(toSymbol)];
	const turn = (cells: readonly Position[]) => {
		cells.forEach((cell) => board.change(cell, symbol));
		const middles = cells.map(place);
		beastShow.targets = beastShow.targets.filter((target) => !middles.some((middle) => Math.hypot(middle.x - target.x, middle.y - target.y) < 1));
		beastShow.lit = { cells: [...(beastShow.lit?.cells ?? []), ...cells], frame };
	};
	if (!beastShow.targets.length) shrink(event, lasts(REWARD.call));

	if (reward === 'bigWild') {
		const middle = { x: (place(positions[0]).x + place(positions[3]).x) / 2, y: (place(positions[0]).y + place(positions[3]).y) / 2 };
		const risen = { x: from.x, y: from.y - page.cell * 0.25 };
		deal({ key: 'maWBig', backed: false, from, to: risen, size: from.size * 0.7, endSize: page.cell * 1.15, lift: 0, seconds: lasts(REWARD.bigRise) });
		await play(REWARD.bigRise);
		sound('bigwild_fly');
		deal({ key: 'maWBig', backed: false, from: risen, to: middle, size: page.cell * 1.15, endSize: page.cell * 2.04, lift: 0.18, seconds: lasts(REWARD.bigJump) });
		await play(REWARD.bigJump);
		sound('bigwild_land');
		duck(-8, 0.6);
		shake(1.5);
		turn(positions);
		beastShow.bigs.push({ ...middle, at: marginTime.t, cells: positions });
		splash({ key: 'maPoof', frames: 4, ...middle, size: page.cell * 3.4, seconds: lasts(REWARD.land) * 2 });
		nextOne(slot);
		await play(REWARD.land);
		await play(REWARD.land);
		return;
	}
	const wild = reward === 'wild';
	const jump = lasts(wild ? REWARD.wildJump : REWARD.symJump);
	const spread = wild ? (positions.length - 1) * lasts(REWARD.wildGap) : lasts(REWARD.symSpread);
	if (!wild) sound('swap_fly');
	await Promise.all(
		positions.map(async (cell, n) => {
			const delay = positions.length > 1 ? (n / (positions.length - 1)) * spread : 0;
			const to = place(cell);
			if (wild) sound('wild_jump', { delay });
			await waitSeconds(delay);
			deal({ key: `ma${toSymbol}`, backed: !wild, from, to, size: from.size * 0.6, endSize: page.cell, lift: wild ? 0.22 : 0.16, seconds: jump });
			await waitSeconds(jump);
			turn([cell]);
			if (!wild) return;
			sound(wildCue(n + 1));
			splash({ key: 'maPoof', frames: 4, ...to, size: page.cell * 1.7, seconds: 0.3 });
		}),
	);
	countBeat(spread + jump);
	if (!wild) {
		sound('swap_land');
		// the beast that is afraid of them has seen where they went
		const next = FEARS.indexOf(toSymbol as (typeof FEARS)[number]);
		if (next >= 0 && !beastShow.seats[next].down) act(next, 'brace', 0.45);
	}
	nextOne(slot);
	await play(REWARD.land);
};
