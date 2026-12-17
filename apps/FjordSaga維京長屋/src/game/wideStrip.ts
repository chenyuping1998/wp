/**
 * A merged (wide) reel drawn as ONE strip of size x size symbols while it spins
 * (2026-11-22). Pure logic, no pixi: WideReels.svelte renders the cells, and
 * design/qa_reels/simulate_wide_strip.mjs drives it with a model of the reel
 * engine to check that nothing regroups on screen and the landing is exact.
 *
 * The strip rides the block's FIRST reel: every `size` cells of that reel's
 * strip make one big cell, drawn at the small cells' own positions, so speed,
 * stop and bounce are the engine's (the block's other reels follow the first,
 * stateGame.spinOptions). Grouping is stored on the reel symbol objects, so the
 * engine rebuilding its strip (new cells on top, the visible ones kept in
 * place) never regroups anything on screen. The landing column is grouped by
 * the block's own rows (offset included) the moment it appears far up the
 * strip, so the strip lands exactly on the blocks Blocks.svelte draws next.
 * Cells already on screen when the strip takes over stay transparent: the small
 * reels keep showing there, and big symbols run in from the top.
 */
import type { RevealBar } from './typesBookEvent';
import type { RawSymbol } from './types';

export type StripSymbol = { rawSymbol: unknown; symbolY: () => number };
type Label = { cell: string; slot: number; final: boolean; symbol: RawSymbol };
export type StripCell = { key: string; top: number; symbol: RawSymbol; final: boolean };
export type WideStrip = {
	key: string;
	reel: number;
	size: number;
	offset: number;
	blocks: RawSymbol[];
	/** landing names of the first reel, rows 0..rows-1 */
	expected: string[];
	labels: WeakMap<object, Label | 'skip'>;
	started: boolean;
	finalLocked: boolean;
	counter: number;
	seed: number;
	rows: number;
	cellSize: number;
};

const PERSONS = ['H1', 'H2', 'H3', 'H4'];
const nameOf = (raw: unknown) => (raw as { name: string }).name;

/** a padding cell becomes a big filler symbol; no 3x3+ Scatter or any spinning WILD exists in the math */
const fillerOf = (raw: unknown, size: number, n: number): RawSymbol => {
	const name = nameOf(raw);
	if (name === 'W' || (name === 'S' && size >= 3)) return { name: PERSONS[n % PERSONS.length] } as RawSymbol;
	return { name } as RawSymbol;
};

export const createWideStrip = (bar: RevealBar, seed: number, rows: number, cellSize: number): WideStrip => ({
	key: `strip-${bar.reel}`,
	reel: bar.reel,
	size: bar.size,
	offset: bar.offset,
	blocks: bar.symbols,
	expected: Array.from({ length: rows }, (_, row) => nameOf(bar.symbols[Math.floor((row + bar.offset) / bar.size)])),
	labels: new WeakMap(),
	started: false,
	finalLocked: false,
	counter: 0,
	seed,
	rows,
	cellSize,
});

/** Advance one frame against the first reel's current strip (index 0 = top); returns the big cells to draw. */
export const stepWideStrip = (strip: WideStrip, syms: readonly StripSymbol[]): StripCell[] => {
	const { labels, size, rows, cellSize: H } = strip;
	// take-over: whatever is on screen right now keeps showing the small reels
	if (!strip.started) {
		for (const sym of syms) {
			const top = sym.symbolY() - 0.5 * H;
			if (top < rows * H && top + H > 0) labels.set(sym, 'skip');
		}
		strip.started = true;
	}
	// the landing column arrives as the strip's first `rows` cells, fresh objects
	if (!strip.finalLocked && syms.length >= rows) {
		let match = true;
		for (let i = 0; i < rows; i++) {
			if (labels.has(syms[i]) || nameOf(syms[i].rawSymbol) !== strip.expected[i]) {
				match = false;
				break;
			}
		}
		if (match) {
			for (let i = 0; i < rows; i++) {
				const k = Math.floor((i + strip.offset) / size);
				labels.set(syms[i], { cell: `F${k}`, slot: i + strip.offset - k * size, final: true, symbol: strip.blocks[k] });
			}
			strip.finalLocked = true;
		}
	}
	// every other new cell joins the big cell below it, filling upward
	let cursor: Label | null = null;
	for (let i = syms.length - 1; i >= 0; i--) {
		const sym = syms[i];
		const known = labels.get(sym);
		if (known) {
			cursor = known === 'skip' ? null : known;
			continue;
		}
		const label: Label =
			cursor && !cursor.final && cursor.slot > 0
				? { ...cursor, slot: cursor.slot - 1 }
				: { cell: `C${strip.counter}`, slot: size - 1, final: false, symbol: fillerOf(sym.rawSymbol, size, strip.seed + strip.counter++) };
		labels.set(sym, label);
		cursor = label;
	}
	// one entry per big cell, positioned from any of its cells
	const seen = new Map<string, StripCell>();
	for (const sym of syms) {
		const label = labels.get(sym);
		if (!label || label === 'skip' || seen.has(label.cell)) continue;
		const top = sym.symbolY() - 0.5 * H - label.slot * H;
		if (top >= rows * H || top + size * H <= 0) continue;
		seen.set(label.cell, { key: label.cell, top, symbol: label.symbol, final: label.final });
	}
	// landing blocks on top: a filler that could not fill its cell before the
	// landing column (an odd padding length) slides under them, never over
	return [...seen.values()].sort((a, b) => Number(a.final) - Number(b.final));
};
