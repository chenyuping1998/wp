import { createBeat, easeIn, linear } from './animate';
import { BOARD_DIMENSIONS } from './constants';
import { SPIN, CLEAR } from './showTiming';
import { seconds, showTier } from './showClock';
import type { Beat } from './timing/beat';
import type { RawSymbol, SymbolState } from './types';

/**
 * One reel of four cells that fall, each on its own: the old board drops out of the page, the new one drops in, and after
 * a clearing whatever is left falls and new cells come in on top.
 *
 *   leave()      the old cells drop out. Nobody waits for it here: the bet is on its way to the server meanwhile
 *   deal(cells)  waits until this reel is empty (and lets the old cells go first if nobody has), then drops the new ones
 *   clear(rows)  these cells are gone: nothing is drawn, the name stays for the check against the book
 *   sink(rows)   these cells are tipped out under the edge, the lowest first, and are gone then (the gap is looked into again)
 *   tumble(top)  the cleared rows close up, `top` comes in from above, listed from the top down
 *   refill(top)  the same, one cell after the other, each with a beginning and a fall of its own. It is over when the last one has
 *                landed; the dip of that landing goes on by itself
 *   raise()      the number on a cell changes where it stands. It does not land again, and nothing it plays starts over
 *   spend()      a bag has burst: it lies there empty, and leaves with the board
 *   settle()     the board at once, no show
 *
 * `deal` takes the seconds THIS reel is held back on top of its usual place in line, `refill` the beats of its cells by how many
 * holes there are. Whoever asks for that may only go by what is on the screen already, never by the cells that are about to come
 * (game/handlers/board.ts).
 *
 * A cell that stays on the board keeps its object and its `id` through a tumble, so its component is not rebuilt.
 */
const ROWS = BOARD_DIMENSIONS.y;
/** cells beyond the last row until nothing of it can be seen */
const OUT = ROWS + 0.4;
/** how far the landing dips, cells */
const DIP = 0.055;
/** seconds from one cell that is tipped out to the one over it */
const DRIP = 0.02;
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
		/** counts how often the number on it has changed since it is here */
		raised: 0,
		/** set by whoever plays the cell's win, called when the win is over */
		oncomplete: () => {},
	});
	return cell;
};
export type ReelSymbol = ReturnType<typeof createCell>;

type Fall = { cell: ReelSymbol; from: number; to: number; at: number; fall: number };
/** for every new cell, the lowest one first: seconds before it begins, and how long it falls. `beats` is told how many there are.
 *  `onCell`: one of them has landed, and `left` are still to come */
export type Refill = { beats: (holes: number) => readonly { at: number; fall: number }[]; bounce: number; onCell: (left: number) => void };

export const createTumbleReel = ({ reelIndex, initialSymbols, onLand }: { reelIndex: number; initialSymbols: RawSymbol[]; onLand: (how: { reelIndex: number; motion: ReelMotion }) => void }) => {
	const make = (symbols: readonly RawSymbol[]) => symbols.map((symbol, row) => createCell({ ...symbol }, row));
	const reelState = $state({ symbols: make(initialSymbols), motion: 'stopped' as ReelMotion });
	const beat = createBeat();
	/** the cells are on their way out, or have left; null = a board is standing */
	let gone: Promise<void> | null = null;

	/** the last fall that was begun: an older one that is still in its dip does not touch the cells any more */
	let turn = 0;
	/** every cell on its own clock (seconds): gravity down, then a short dip when it lands. `down`: a cell is there */
	const run = async (falls: Fall[], bounce: number, down?: (cell: ReelSymbol, all: boolean) => void) => {
		if (!falls.length) return;
		const mine = ++turn;
		falls.forEach(({ cell, from }) => (cell.offset = from));
		const whole = Math.max(...falls.map(({ at, fall }) => at + fall)) + bounce;
		const landed = new Set<ReelSymbol>();
		await beat.animate(whole * 1000, (u) => {
			if (mine !== turn) return;
			for (const { cell, from, to, at, fall } of falls) {
				const t = u * whole - at;
				const v = Math.max(0, Math.min(1, t / fall));
				const dip = bounce > 0 && t > fall ? DIP * Math.sin(Math.PI * Math.min(1, (t - fall) / bounce)) : 0;
				cell.offset = from + (to - from) * v * v + dip;
				if (down && v >= 1 && !landed.has(cell)) {
					landed.add(cell);
					cell.symbolState = 'land';
					down(cell, landed.size === falls.length);
				}
			}
		}, linear);
	};
	const thud = (_: ReelSymbol, all: boolean) => all && onLand({ reelIndex, motion: reelState.motion });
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
		const fall = seconds(SPIN.outFall);
		const falls = reelState.symbols.map((cell, row) => ({ cell, from: cell.offset, to: OUT, at: from + (ROWS - 1 - row) * seconds(SPIN.outRow), fall }));
		gone = run(falls, 0).then(() => {
			// a refused bet has put the board back already (settle)
			if (reelState.motion === 'leaving') reelState.motion = 'empty';
		});
		return gone;
	};

	const deal = async (symbols: readonly RawSymbol[], held = 0) => {
		const started = performance.now();
		await leave();
		beat.settle();
		const late = (performance.now() - started) / 1000;
		// the reels follow each other from the left; a reel that had to empty itself first has used that time already
		const wait = Math.max(0, reelIndex * seconds(SPIN.inGap) - late) + held;
		gone = null;
		reelState.symbols = make(symbols);
		reelState.motion = 'dealing';
		reelState.symbols.forEach((cell) => (cell.symbolState = 'spin'));
		const fall = seconds(SPIN.inFall);
		const falls = reelState.symbols.map((cell, row) => ({ cell, from: -OUT, to: 0, at: wait + (ROWS - 1 - row) * seconds(SPIN.inRow), fall }));
		await run(falls, seconds(SPIN.inBounce), thud);
		rest();
	};

	/** the cleared rows close up under `top`: every cell that is not where it belongs, and how many rows it has to go. null: none is missing */
	const close = (top: readonly RawSymbol[]) => {
		const old = reelState.symbols;
		const kept = old.filter((cell) => cell.symbolState !== 'explosion');
		if (kept.length === old.length && !top.length) return null;
		beat.settle();
		reelState.motion = 'tumbling';
		const added = top.map((symbol) => createCell({ ...symbol }, 0));
		const strip = [...added, ...kept];
		const moves = strip.flatMap((cell, row) => {
			const from = row < added.length ? row - added.length : old.indexOf(cell);
			cell.symbolIndex = row;
			// how many new cells land before it; the ones that stay go with the first
			return from === row ? [] : [{ cell, from: from - row, to: 0, place: row < added.length ? added.length - 1 - row : null }];
		});
		reelState.symbols = strip;
		return { moves, holes: added.length };
	};

	/** `beatOf`: the column of CLEAR this clearing runs at (game/showClock.ts chainBeat) */
	const tumble = async (top: readonly RawSymbol[], beatOf: (beat: Beat) => number) => {
		const falls = close(top)?.moves.map((move) => ({ ...move, at: 0, fall: beatOf(CLEAR.fall) }));
		if (!falls) return;
		await run(falls, beatOf(CLEAR.bounce), thud);
		rest();
	};

	/** nobody is told what falls, and nothing here looks at it: the beats go by the number of the holes */
	const refill = (top: readonly RawSymbol[], { beats, bounce, onCell }: Refill) =>
		new Promise<void>((resolve) => {
			const closing = close(top);
			if (!closing) return resolve();
			const line = beats(closing.holes);
			let left = closing.holes;
			const falls = closing.moves.map(({ place, ...move }) => ({ ...move, ...line[place ?? 0] }));
			const added = new Set(closing.moves.filter(({ place }) => place !== null).map(({ cell }) => cell));
			void run(falls, bounce, (cell, all) => {
				if (added.has(cell)) onCell(--left);
				if (!all) return;
				reelState.motion = 'stopped';
				resolve();
			}).then(() => {
				if (reelState.motion === 'stopped') rest();
				resolve();
			});
		});

	/** the lowest first, faster and faster, until nothing of it can be seen; what stands between them stays until the reel closes up */
	const sink = async (rows: readonly number[], time: number) => {
		const cells = [...rows].sort((a, b) => b - a).map((row) => reelState.symbols[row]);
		if (!cells.length) return;
		turn++;
		beat.settle();
		cells.forEach((cell) => (cell.symbolState = 'sinking'));
		const own = time - (cells.length - 1) * DRIP;
		await beat.animate(time * 1000, (u) => cells.forEach((cell, n) => (cell.offset = OUT * easeIn(Math.max(0, Math.min(1, (u * time - n * DRIP) / own))))), linear);
		cells.forEach((cell) => (cell.symbolState = 'explosion'));
	};

	return {
		reelIndex,
		reelState,
		leave,
		deal,
		tumble,
		refill,
		clear: (rows: readonly number[]) => rows.forEach((row) => (reelState.symbols[row].symbolState = 'explosion')),
		sink,
		raise: (row: number, value: number) => {
			const cell = reelState.symbols[row];
			if (cell.rawSymbol.value === value) return;
			cell.rawSymbol = { ...cell.rawSymbol, value };
			cell.raised += 1;
		},
		spend: (row: number) => {
			const cell = reelState.symbols[row];
			cell.rawSymbol = { ...cell.rawSymbol, spent: true };
		},
		settle: (symbols: readonly RawSymbol[]) => {
			gone = null;
			turn++;
			reelState.motion = 'stopped';
			beat.skip();
			beat.settle();
			reelState.symbols = make(symbols);
		},
		/** whatever is falling is there now */
		stop: () => beat.skip(),
		/** the turbo column drops the whole board at once: one sound for all six */
		get together() {
			return showTier() > 0;
		},
	};
};
export type TumbleReel = ReturnType<typeof createTumbleReel>;
