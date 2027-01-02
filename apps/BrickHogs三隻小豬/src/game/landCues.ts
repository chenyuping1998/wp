import { musicClock } from './musicClock.ts';
import type { SfxName } from '../components/Sound.svelte';

/**
 * What a stop sounds like after the stop. Every symbol's landing act (symbolFrameAct.ts) runs on the music: down on the
 * reel's beat, off the card, its own trick, down again one and a half beats later, a last touch. For each reel one
 * symbol is heard, the best one that has not been heard on this board yet: its trick at the beat the drawings show it,
 * and its weight, kept under the stops, as the reel's four come down. The note is on the stop itself: the five of them
 * are a short phrase in the music's key over boom-tak-boom-tak-BOOM (reel_1..5), and its last note is home.
 *
 * `beats` counts from the touchdown; the drawings run at 507 ms a beat.
 */
export type ActCue = { beats: number; name: SfxName; volume: number; rate?: number };

const TRICKS: Record<string, readonly ActCue[]> = {
	H1: [{ beats: 1, name: 'act_pot', volume: 0.55 }], // the lid jumps
	H2: [{ beats: 0.75, name: 'act_cock', volume: 0.5 }], // the vane squeaks round
	H3: [{ beats: 1.5, name: 'act_bellows', volume: 0.55 }], // one pump
	H4: [{ beats: 1, name: 'act_lantern', volume: 0.45 }], // it swings on its ring
	H5: [{ beats: 0.75, name: 'act_basket', volume: 0.45 }], // the apples hop
	L1: [{ beats: 0.75, name: 'act_nut', volume: 0.45 }],
	L2: [{ beats: 0.75, name: 'act_leaf', volume: 0.4 }],
	L3: [{ beats: 1.25, name: 'act_mushroom', volume: 0.45 }],
	L4: [{ beats: 1.25, name: 'act_leaf', volume: 0.35, rate: 1.19 }],
};
const WEIGHT: Record<string, SfxName> = {
	H1: 'drop_iron', H2: 'drop_iron', H3: 'drop_wood', H4: 'drop_iron', H5: 'drop_soft', L1: 'drop_wood', L2: 'drop_soft', L3: 'drop_soft', L4: 'drop_soft', S: 'drop_wood',
};
/** who is heard first */
const ORDER = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L3', 'L2', 'L4', 'S'];
/** the five landings' notes, steps of the scale: another phrase every spin, the last of them always home */
const PHRASES = [[0, 1, 2, 3, 5], [3, 2, 1, 2, 0], [0, 2, 1, 3, 5], [5, 3, 2, 1, 0], [2, 3, 1, 2, 5], [1, 2, 3, 1, 0]] as const;
/** beats from the touchdown to the act's own landing (LAND_DOWN_MS) */
export const LAND_BEATS = 1.5;

let heard = new Set<string>();
let spin = 0;
export const landCuesStart = () => {
	heard = new Set();
	spin += 1;
};
/** a reel's cues; Turbo keeps the landing alone, at its own doubled speed */
export const landCues = (reel: number, arts: readonly string[], turbo: boolean): ActCue[] => {
	const known = ORDER.filter((art) => arts.includes(art));
	const lead = known.find((art) => !heard.has(art) && TRICKS[art]) ?? known[0];
	const beats = turbo ? LAND_BEATS / 2 : LAND_BEATS;
	const note: ActCue = { beats: 0, name: 'land_note', volume: (turbo ? 0.5 : 0.7) + (reel === 4 ? 0.15 : 0), rate: musicClock.stepRate(PHRASES[spin % PHRASES.length][reel]) };
	const weight: ActCue[] = lead ? [{ beats, name: WEIGHT[lead], volume: turbo ? 0.22 : 0.32, rate: 1 + 0.03 * (reel - 2) }] : [];
	if (turbo) return [note, ...weight];
	const first = lead !== undefined && !heard.has(lead);
	if (first) heard.add(lead);
	return [note, ...weight, ...(first ? (TRICKS[lead] ?? []).map((cue) => ({ ...cue, volume: cue.volume * 0.75 })) : [])];
};

/** and when a symbol pays (its win act): one cue for each kind on the board */
const WINS: Record<string, readonly ActCue[]> = {
	H1: [{ beats: 0.5, name: 'act_pot', volume: 0.65 }, { beats: 1.5, name: 'act_pot', volume: 0.5, rate: 1.12 }],
	H2: [{ beats: 0.5, name: 'act_cock', volume: 0.6 }, { beats: 1.5, name: 'act_cock', volume: 0.5, rate: 1.19 }],
	H3: [{ beats: 1, name: 'act_bellows', volume: 0.7 }, { beats: 2, name: 'act_bellows', volume: 0.55, rate: 1.12 }],
	H4: [{ beats: 0.5, name: 'act_lantern', volume: 0.55 }, { beats: 1.5, name: 'act_lantern', volume: 0.5, rate: 1.12 }],
	H5: [{ beats: 0.5, name: 'act_basket', volume: 0.55 }, { beats: 1.5, name: 'act_basket', volume: 0.5, rate: 1.12 }],
	L1: [{ beats: 0.5, name: 'act_nut', volume: 0.5 }, { beats: 1, name: 'act_nut', volume: 0.42, rate: 1.19 }],
	L2: [{ beats: 0.5, name: 'act_leaf', volume: 0.5 }],
	L3: [{ beats: 0.5, name: 'act_mushroom', volume: 0.5 }, { beats: 1.5, name: 'act_mushroom', volume: 0.42, rate: 1.19 }],
	L4: [{ beats: 0.5, name: 'act_leaf', volume: 0.5, rate: 1.19 }],
};
export const winCues = (art: string): readonly ActCue[] => WINS[art] ?? [];
