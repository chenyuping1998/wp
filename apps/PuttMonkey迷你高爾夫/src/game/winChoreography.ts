import { validWinCells, ease, type WinCell } from './puttWinPresentation';

export type WinAward = { symbol: string; kind: number; ways: number; win: number; positions: WinCell[]; symbolCount: number };
export type CellAct = { cell: WinCell; symbol: string; start: number; hit: number; end: number };
export type WinGroup = {
	award: WinAward; index: number; rate: number; focus: number; acts: CellAct[];
	trace: number; score: number; counted: number; release: number; end: number;
};
export type WinCue = { at: number; type: 'focus' | 'trace' | 'act' | 'beat' | 'score' | 'counted' | 'summary' | 'complete'; group: number; act?: CellAct; reel?: number };
export type WinPlan = { groups: WinGroup[]; cells: WinCell[]; cues: WinCue[]; overview: number; summary: number; duration: number; total: number };
type Timing = { symbol: string; durationMs: number; hitMs: number };
export const cellKey = (cell: WinCell) => `${cell.reel},${cell.row}`;

/** One award receives the stage at a time, highest first. Faster modes shorten
 * each complete performance; they never remove anticipation or cut recovery. */
export function createWinPlan(incoming: WinAward[], options: {
	speed?: number; fast?: boolean; turbo?: boolean; beatMs?: number; reels: number; rows: number;
	actor?: (cell: WinCell, symbol: string) => Timing;
}): WinPlan {
	const speed = Math.max(0.1, options.speed ?? 1);
	const awards = incoming.map(w => ({ ...w, positions: validWinCells(w.positions, options.reels, options.rows) }))
		.filter(w => w.positions.length && Number.isFinite(w.win) && w.win >= 0 && w.ways > 0)
		.sort((a, b) => b.win - a.win);
	const beat = options.beatMs ?? 125;
	const overview = awards.length ? beat / Math.min(2, speed) : 0;
	const groups: WinGroup[] = [], cues: WinCue[] = [];
	let cursor = overview;
	for (const [index, award] of awards.entries()) {
		const secondary = index ? Math.min(2.1, 1.35 + Math.max(0, awards.length - 2) * 0.14) : 1;
		const rate = Math.min(3.5, speed * secondary * (options.turbo ? 1.4 : options.fast ? 1.15 : 1));
		// Actor speed and reel rhythm are separate: every primary arrival stays
		// on a musical subdivision even when a secondary award acts faster.
		const step = beat / (options.fast || options.turbo ? 2 : 1);
		const first = Math.min(...award.positions.map(p => p.reel));
		const focus = cursor;
		const entries = award.positions.map(cell => ({cell,timing:options.actor?.(cell,award.symbol)??{symbol:award.symbol,durationMs:1720,hitMs:660}}));
		const firstHit = Math.max(...entries.map(({cell,timing}) => timing.hitMs - (cell.reel - first) * step * rate));
		const arrival = Math.ceil((focus + (90 + firstHit) / rate) / step - 1e-9) * step;
		const acts = entries.map(({cell,timing}) => {
			const hit = arrival + (cell.reel - first) * step;
			const start = hit - timing.hitMs / rate;
			return { cell, symbol: timing.symbol, start, hit, end: start + timing.durationMs / rate };
		});
		const score = Math.max(...acts.map(a => a.hit));
		const counted = score + 320 / rate;
		const release = Math.max(...acts.map(a => a.end), counted + 180 / rate) + 70 / rate;
		const end = release + 170 / rate;
		const trace = Math.max(focus, Math.min(...acts.map(a => a.hit)) - 220 / rate);
		groups.push({ award, index, rate, focus, acts, trace, score, counted, release, end });
		cues.push({ at: focus, type: 'focus', group: index });
		cues.push({ at: trace, type: 'trace', group: index });
		for (const act of acts) cues.push({ at: act.start, type: 'act', group: index, act });
		for (const reel of [...new Set(acts.map(a => a.cell.reel))]) {
			cues.push({ at: Math.max(...acts.filter(a => a.cell.reel === reel).map(a => a.hit)), type: 'beat', group: index, reel });
		}
		cues.push({ at: score, type: 'score', group: index }, { at: counted, type: 'counted', group: index });
		cursor = end + 45 / rate;
	}
	const summary = groups.length ? cursor : 0;
	const duration = groups.length ? summary + 320 / Math.min(2, speed) : 0;
	if (groups.length) cues.push({ at: summary, type: 'summary', group: -1 }, { at: duration, type: 'complete', group: -1 });
	return { groups, cues: cues.sort((a, b) => a.at - b.at), cells: validWinCells(awards.flatMap(w => w.positions), options.reels, options.rows), overview, summary, duration, total: awards.reduce((sum, w) => sum + w.win, 0) };
}

export function winViewAt(plan: WinPlan, time: number) {
	const group = plan.groups.find(g => time >= g.focus && time < g.end);
	const summary = time >= plan.summary && plan.groups.length > 0;
	const phase = summary ? 'summary' : !group ? (time < plan.overview ? 'overview' : 'handoff')
		: time < group.trace ? 'prepare' : time < group.score ? 'perform' : time < group.counted ? 'count' : time < group.release ? 'resolve' : 'release';
	const focusIn = group ? ease((time - group.focus) / (100 / group.rate)) : 0;
	const fade = group ? 1 - ease((time - group.release) / (group.end - group.release)) : 1;
	const progress = group ? ease((time - group.score) / (group.counted - group.score)) : 0;
	return {
		group, phase, progress,
		amount: summary ? plan.total : group && time >= group.score ? group.award.win : 0,
		cells: summary || phase === 'overview' ? plan.cells : group?.award.positions ?? [],
		dim: summary ? 0.4 : group ? 0.62 * focusIn * fade : phase === 'overview' ? 0.45 * ease(time / Math.max(1, plan.overview)) : 0,
		alpha: group ? focusIn * fade : summary ? ease((time - plan.summary) / 90) : 0,
	};
}

/** Timers, not rAF, own game completion. Every wake-up checks cancellation,
 * including hidden-tab catch-up, before dispatching another board command. */
export async function runWinPlan(plan: WinPlan, driver: {
	now: () => number; wait: (ms: number) => Promise<unknown>; active: () => boolean; emit: (cue: WinCue) => void;
	shift?: (lateMs: number) => void;
}) {
	let start = driver.now();
	for (const cue of plan.cues) {
		if (!driver.active()) return false;
		const remaining = cue.at - (driver.now() - start);
		if (remaining > 0) await driver.wait(remaining);
		if (!driver.active()) return false;
		// Timer throttling must not burst several awards into the same frame.
		// Slide the presentation clock so the last painting still gets its act.
		const late = driver.now() - start - cue.at;
		if (late > 50) { start += late; driver.shift?.(late); }
		driver.emit(cue);
	}
	return true;
}
