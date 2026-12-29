import { createBeat, linear } from './animate';
import { BOARD_DIMENSIONS } from './constants';
import { SPIN, CLEAR } from './showTiming';
import { seconds, showTier } from './showClock';
import type { Beat } from './timing/beat';
import type { RawSymbol, SymbolState } from './types';

/**
 * One reel of five cells that fall, each on its own: the old board drops out of the page, the new one drops in, and after
 * a clearing whatever is left falls and new cells come in on top.
 *
 *   leave()      the old cells drop out. Nobody waits for it here: the bet is on its way to the server meanwhile
 *   deal(cells)  waits until this reel is empty (and lets the old cells go first if nobody has), then drops the new ones
 *   clear(rows)  these cells are gone: nothing is drawn, the name stays for the check against the book
 *   tumble(top)  the cleared rows close up, `top` comes in from above, listed from the top down
 *   change()     a cell turns into another symbol where it stands (a beast's reward)
 *   settle()     the board at once, no show
 *
 * A cell that stays on the board keeps its object and its `id` through a tumble, so its component is not rebuilt.
 */
const ROWS = BOARD_DIMENSIONS.y;
/** cells beyond the last row until nothing of it can be seen */
const OUT = ROWS + 0.4;
/** how far the landing dips, cells */
const DIP = 0.055;
export type ReelMotion = 'stopped' | 'leaving' | 'empty' | 'dealing' | 'tumbling';

let nextId = 0;
const createCell = (rawSymbol: RawSymbol, symbolIndex: number, offset = 0) => {
	const cell = $state({
		id: nextId++,
		rawSymbol,
		/** the row, 0 at the top */
		symbolIndex,
		symbolState: 'static' as SymbolState,
		/** cells below (+) or above (-) its row while it falls */
		offset,
		/** set by whoever plays the cell's win, called when the win is over */
		oncomplete: () => {},
	});
	return cell;
};
export type ReelSymbol = ReturnType<typeof createCell>;

type Fall = { cell: ReelSymbol; from: number; to: number; at: number };

export const createTumbleReel = ({ reelIndex, initialSymbols, onLand }: { reelIndex: number; initialSymbols: RawSymbol[]; onLand: (how: { reelIndex: number; motion: ReelMotion }) => void }) => {
	const make = (symbols: readonly RawSymbol[]) => symbols.map((symbol, row) => createCell({ ...symbol }, row));
	const reelState = $state({ symbols: make(initialSymbols), motion: 'stopped' as ReelMotion });
	const beat = createBeat();
	/** the cells are on their way out, or have left; null = a board is standing */
	let gone: Promise<void> | null = null;

	/** every cell on its own clock (seconds): gravity down, then a short dip when it lands */
	const run = async (falls: Fall[], fall: number, bounce: number, landing: boolean) => {
		if (!falls.length) return;
		falls.forEach(({ cell, from }) => (cell.offset = from));
		const whole = Math.max(...falls.map(({ at }) => at)) + fall + bounce;
		const landed = new Set<ReelSymbol>();
		await beat.animate(whole * 1000, (u) => {
			for (const { cell, from, to, at } of falls) {
				const t = u * whole - at;
				const v = Math.max(0, Math.min(1, t / fall));
				const dip = bounce > 0 && t > fall ? DIP * Math.sin(Math.PI * Math.min(1, (t - fall) / bounce)) : 0;
				cell.offset = from + (to - from) * v * v + dip;
				if (landing && v >= 1 && !landed.has(cell)) {
					landed.add(cell);
					cell.symbolState = 'land';
					if (landed.size === falls.length) onLand({ reelIndex, motion: reelState.motion });
				}
			}
		}, linear);
	};
	const rest = () => {
		reelState.symbols.forEach((cell, row) => {
			cell.symbolIndex = row;
			cell.offset = 0;
		});
		reelState.motion = 'stopped';
	};

	const leave = () => {
		if (gone) return gone;
		beat.settle();
		reelState.motion = 'leaving';
		// a win that was still running ends here
		reelState.symbols.forEach((cell) => cell.symbolState !== 'explosion' && (cell.symbolState = 'spin'));
		const from = reelIndex * seconds(SPIN.outGap);
		const falls = reelState.symbols.map((cell, row) => ({ cell, from: cell.offset, to: OUT, at: from + (ROWS - 1 - row) * seconds(SPIN.outRow) }));
		gone = run(falls, seconds(SPIN.outFall), 0, false).then(() => {
			// a refused bet has put the board back already (settle)
			if (reelState.motion === 'leaving') reelState.motion = 'empty';
		});
		return gone;
	};

	const deal = async (symbols: readonly RawSymbol[]) => {
		const started = performance.now();
		await leave();
		beat.settle();
		const late = (performance.now() - started) / 1000;
		// the reels follow each other from the left; a reel that had to empty itself first has used that time already
		const wait = Math.max(0, reelIndex * seconds(SPIN.inGap) - late);
		gone = null;
		reelState.symbols = make(symbols);
		reelState.motion = 'dealing';
		reelState.symbols.forEach((cell) => (cell.symbolState = 'spin'));
		const falls = reelState.symbols.map((cell, row) => ({ cell, from: -OUT, to: 0, at: wait + (ROWS - 1 - row) * seconds(SPIN.inRow) }));
		await run(falls, seconds(SPIN.inFall), seconds(SPIN.inBounce), true);
		rest();
	};

	/** `beatOf`: the column of CLEAR this clearing runs at (game/showClock.ts chainBeat) */
	const tumble = async (top: readonly RawSymbol[], beatOf: (beat: Beat) => number) => {
		const old = reelState.symbols;
		const kept = old.filter((cell) => cell.symbolState !== 'explosion');
		if (kept.length === old.length && !top.length) return;
		beat.settle();
		reelState.motion = 'tumbling';
		const added = top.map((symbol) => createCell({ ...symbol }, 0));
		const falls: Fall[] = [];
		const strip = [...added, ...kept];
		strip.forEach((cell, row) => {
			const from = row < added.length ? row - added.length : old.indexOf(cell);
			if (from !== row) falls.push({ cell, from: from - row, to: 0, at: 0 });
			cell.symbolIndex = row;
		});
		reelState.symbols = strip;
		await run(falls, beatOf(CLEAR.fall), beatOf(CLEAR.bounce), true);
		rest();
	};

	return {
		reelIndex,
		reelState,
		leave,
		deal,
		tumble,
		clear: (rows: readonly number[]) => rows.forEach((row) => (reelState.symbols[row].symbolState = 'explosion')),
		change: (row: number, symbol: RawSymbol) => {
			const cell = reelState.symbols[row];
			cell.rawSymbol = { ...symbol };
			cell.symbolState = 'land';
		},
		settle: (symbols: readonly RawSymbol[]) => {
			gone = null;
			reelState.motion = 'stopped';
			beat.skip();
			beat.settle();
			reelState.symbols = make(symbols);
		},
		/** whatever is falling is there now */
		stop: () => beat.skip(),
		/** the turbo column drops the whole board at once: one sound for all seven */
		get together() {
			return showTier() > 0;
		},
	};
};
export type TumbleReel = ReturnType<typeof createTumbleReel>;
