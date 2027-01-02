import { musicClock } from './musicClock';
import type { SfxName } from '../components/Sound.svelte';

/**
 * What a stop sounds like after the stop: each reel's loot hops off its cards (330 ms), plays its trick and is down again at
 * LAND_DOWN_MS. For each reel one symbol is heard, the best one not heard on this board yet, and its landing is a note, so
 * the five reels answer their own stops with a short phrase in the music's key. `ms` are the act's own (heist_capers.py).
 */
export type ActCue = { ms: number; name: SfxName; volume: number; rate?: number };
const TRICKS: Record<string, readonly ActCue[]> = {
	W: [{ ms: 330, name: 'act_wild', volume: 0.6 }],
	H1: [{ ms: 340, name: 'act_gold', volume: 0.4, rate: 1.26 }, { ms: 760, name: 'act_gold', volume: 0.62 }],
	H2: [{ ms: 360, name: 'act_ice', volume: 0.55 }],
	H3: [{ ms: 350, name: 'act_watch', volume: 0.6 }],
	H4: [{ ms: 380, name: 'act_case', volume: 0.6 }],
	L1: [{ ms: 340, name: 'act_gem', volume: 0.5 }],
	L2: [{ ms: 340, name: 'act_gem', volume: 0.5, rate: 1.19 }],
	L3: [{ ms: 340, name: 'act_gem', volume: 0.5, rate: 0.84 }],
	L4: [{ ms: 340, name: 'act_gem', volume: 0.5, rate: 1.33 }],
};
const ORDER = ['W', 'H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4'];
/** the five landings' notes, steps of the scale: another phrase every spin */
const PHRASES = [[0, 1, 2, 3, 5], [3, 2, 1, 2, 0], [0, 2, 1, 3, 5], [5, 3, 2, 1, 0], [2, 3, 1, 2, 5]] as const;
const DOWN_MS = 760;

let heard = new Set<string>();
let spin = 0;
/** a reel's cues; Turbo keeps the landing alone */
export const landCues = (reel: number, arts: readonly string[], turbo: boolean): ActCue[] => {
	if (reel === 0) {
		heard = new Set();
		spin += 1;
	}
	const note: ActCue = { ms: turbo ? DOWN_MS / 2 : DOWN_MS, name: 'act_down', volume: turbo ? 0.3 : 0.45, rate: musicClock.stepRate(PHRASES[spin % PHRASES.length][reel] ?? 0) };
	const lead = ORDER.find((art) => arts.includes(art) && !heard.has(art));
	if (turbo || !lead) return [note];
	heard.add(lead);
	return [note, ...TRICKS[lead]];
};

/** and when a symbol pays: one set for each group */
const WINS: Record<string, readonly ActCue[]> = {
	W: [{ ms: 150, name: 'act_wild', volume: 0.5 }],
	H1: [{ ms: 770, name: 'act_gold', volume: 0.45 }, { ms: 870, name: 'act_gold', volume: 0.5, rate: 1.12 }, { ms: 975, name: 'act_gold', volume: 0.7, rate: 1.26 }],
	H2: [{ ms: 380, name: 'act_ice', volume: 0.5 }, { ms: 900, name: 'act_ice', volume: 0.65, rate: 0.84 }],
	H3: [{ ms: 200, name: 'act_watch', volume: 0.6 }, { ms: 930, name: 'act_gold', volume: 0.45, rate: 1.5 }],
	H4: [{ ms: 340, name: 'act_case', volume: 0.6 }, { ms: 850, name: 'act_case', volume: 0.5, rate: 1.19 }],
	L1: [{ ms: 190, name: 'act_gem', volume: 0.45 }, { ms: 610, name: 'act_gem', volume: 0.5, rate: 1.19 }],
	L2: [{ ms: 110, name: 'act_gem', volume: 0.45, rate: 1.19 }, { ms: 900, name: 'act_ice', volume: 0.45, rate: 1.2 }],
	L3: [{ ms: 250, name: 'act_gem', volume: 0.45, rate: 0.84 }, { ms: 980, name: 'act_gold', volume: 0.4, rate: 0.84 }],
	L4: [{ ms: 250, name: 'act_gem', volume: 0.45, rate: 1.33 }, { ms: 935, name: 'act_gold', volume: 0.5, rate: 1.12 }],
};
export const winCues = (art: string): readonly ActCue[] => WINS[art] ?? [];
