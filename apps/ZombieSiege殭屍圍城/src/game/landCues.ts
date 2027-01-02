import { musicClock } from './musicClock.ts';
import type { SfxName } from '../components/Sound.svelte';

/**
 * What a stop sounds like after the stop. Every symbol's landing act (symbolFrameAct.ts) runs on the music: down on the
 * reel's beat, off the card, its own trick, down again one and a half beats later, a last touch. For each reel one
 * symbol is heard, the best one that has not been heard on this board yet: its trick at the beat the drawings show it,
 * and its weight as the reel's four come down. Under every one of those landings is a note, so the five reels answer
 * their own stops with a short phrase in the music's key.
 *
 * `beats` counts from the touchdown; the drawings' times (design/cels/zombie_symbol_motion.py, 507 ms a beat) are beside them.
 */
export type ActCue = { beats: number; name: SfxName; volume: number; rate?: number };

const TRICKS: Record<string, readonly ActCue[]> = {
	H1: [{ beats: 0.75, name: 'act_pump', volume: 0.65 }, { beats: 1, name: 'act_spin', volume: 0.5 }, { beats: 1.5, name: 'act_cock', volume: 0.7 }], // breaks open 415, turns over 520-690, snaps shut 690
	H2: [{ beats: 0.75, name: 'act_lid', volume: 0.7 }, { beats: 2, name: 'act_heart', volume: 0.7 }, { beats: 2.25, name: 'act_heart', volume: 0.55, rate: 1.06 }], // lid 400, hearts 1010, 1140
	H3: [{ beats: 0.75, name: 'act_cans', volume: 0.7 }], // three go up 440, are back 745
	H4: [{ beats: 0.75, name: 'act_stretch', volume: 0.4, rate: 1.5 }, { beats: 1.75, name: 'act_ring', volume: 0.7 }], // aerial out 420, rings 840-1160
	L1: [{ beats: 0.75, name: 'act_spin', volume: 0.4, rate: 1.19 }, { beats: 0.875, name: 'act_fizz', volume: 0.4, rate: 1.19 }, { beats: 1.75, name: 'act_fizz', volume: 0.7 }], // trails foam 430-740, foams 850
	L2: [{ beats: 0.875, name: 'act_cereal', volume: 0.7 }, { beats: 1.75, name: 'act_cereal', volume: 0.5, rate: 1.12 }, { beats: 2, name: 'act_cereal', volume: 0.5, rate: 1.19 }], // thrown 420, caught left 880, right 1000
	L3: [{ beats: 0.875, name: 'act_zap', volume: 0.45, rate: 1.19 }, { beats: 1.5, name: 'act_zap', volume: 0.7 }], // arc 430, meet 765
	L4: [{ beats: 0.75, name: 'act_strip', volume: 0.65, rate: 0.84 }, { beats: 1.75, name: 'act_strip', volume: 0.6 }], // the yo-yo goes up 400, tape out 850-950
	SVSH: [{ beats: 0.75, name: 'act_spin', volume: 0.5, rate: 1.12 }, { beats: 1, name: 'act_spin', volume: 0.4, rate: 1.26 }, { beats: 1.5, name: 'act_cock', volume: 0.75 }], // hat off, revolver turns 400-690
	SVCH: [{ beats: 0.75, name: 'act_pompom', volume: 0.65 }, { beats: 1.75, name: 'act_pompom', volume: 0.5, rate: 1.12 }],
	SVCR: [{ beats: 0.75, name: 'act_spin', volume: 0.5, rate: 0.84 }, { beats: 1.5, name: 'act_salute', volume: 0.6 }], // the box goes up 400, is caught 715
	ZO: [{ beats: 0.75, name: 'act_grab', volume: 0.6 }, { beats: 1.5, name: 'act_bite', volume: 0.5, rate: 0.84 }, { beats: 1.75, name: 'act_bite', volume: 0.7 }, { beats: 2, name: 'act_bite', volume: 0.6, rate: 0.94 }], // head off 400, back on 720, bites 860, 1020
	ZC: [{ beats: 0.75, name: 'act_stretch', volume: 0.65 }, { beats: 1.25, name: 'act_stretch', volume: 0.45, rate: 1.12 }], // neck out 400, the other way 640
	ZJ: [{ beats: 0.75, name: 'act_stretch', volume: 0.6, rate: 1.33 }, { beats: 1.25, name: 'act_grab', volume: 0.45, rate: 0.94 }], // eyes out 430, again 620
};
const WEIGHT: Record<string, SfxName> = {
	H1: 'drop_metal', H3: 'drop_metal', H4: 'drop_box', H2: 'drop_box', L1: 'drop_glass', L2: 'drop_box', L3: 'drop_metal', L4: 'drop_box', S: 'drop_metal',
	SVSH: 'drop_boot', SVCH: 'drop_boot', SVCR: 'drop_boot', ZO: 'drop_body', ZC: 'drop_body', ZJ: 'drop_body', W: 'drop_boot',
};
/** who is heard first */
const ORDER = ['SVSH', 'SVCH', 'SVCR', 'ZO', 'ZC', 'ZJ', 'H1', 'H2', 'H3', 'H4', 'L1', 'L3', 'L2', 'L4', 'W', 'S'];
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
	const note: ActCue = { beats, name: 'land_note', volume: turbo ? 0.35 : 0.5, rate: musicClock.stepRate(PHRASES[spin % PHRASES.length][reel]) };
	const weight: ActCue[] = lead ? [{ beats, name: WEIGHT[lead], volume: turbo ? 0.4 : 0.6, rate: 1 + 0.03 * (reel - 2) }] : [];
	if (turbo) return [note, ...weight];
	const first = lead !== undefined && !heard.has(lead);
	if (first) heard.add(lead);
	return [note, ...weight, ...(first ? (TRICKS[lead] ?? []) : [])];
};

/** and when a symbol pays (its win act): one cue for each kind on the board */
const WINS: Record<string, readonly ActCue[]> = {
	H1: [{ beats: 0.25, name: 'act_pump', volume: 0.6 }, { beats: 0.75, name: 'act_cock', volume: 0.7 }, { beats: 1, name: 'act_spin', volume: 0.5 }, { beats: 1.75, name: 'act_blast', volume: 0.8 }], // breaks open 140, loaded and shut 375, turns over 540, goes off 900
	H2: [{ beats: 0.5, name: 'act_lid', volume: 0.75 }, { beats: 1, name: 'act_heart', volume: 0.75 }, { beats: 1.5, name: 'act_heart', volume: 0.7, rate: 1.12 }],
	H3: [{ beats: 0.5, name: 'act_cans', volume: 0.75 }, { beats: 1, name: 'act_cans', volume: 0.6, rate: 1.06 }, { beats: 1.5, name: 'act_cans', volume: 0.6, rate: 1.12 }, { beats: 1.875, name: 'act_cans', volume: 0.5, rate: 0.94 }], // juggled 250-890, home 950
	H4: [{ beats: 0.375, name: 'act_stretch', volume: 0.45, rate: 1.5 }, { beats: 0.75, name: 'act_ring', volume: 0.75 }, { beats: 1.5, name: 'act_ring', volume: 0.65, rate: 1.06 }],
	L1: [{ beats: 0.25, name: 'act_cereal', volume: 0.4, rate: 1.3 }, { beats: 1.25, name: 'act_fizz', volume: 0.85 }], // shaken, goes up 620
	L2: [{ beats: 0.625, name: 'act_cereal', volume: 0.75 }, { beats: 1, name: 'act_cereal', volume: 0.6, rate: 1.06 }, { beats: 1.25, name: 'act_cereal', volume: 0.6, rate: 1.12 }, { beats: 1.875, name: 'act_cereal', volume: 0.6, rate: 1.26 }], // poured 320-660, hops back in 850-1200
	L3: [{ beats: 0.5, name: 'act_zap', volume: 0.5, rate: 0.84 }, { beats: 1, name: 'act_zap', volume: 0.75 }, { beats: 1.5, name: 'act_zap', volume: 0.6, rate: 1.12 }], // round each other 210, meet 530
	L4: [{ beats: 0.25, name: 'act_strip', volume: 0.5, rate: 1.19 }, { beats: 0.75, name: 'act_spin', volume: 0.45, rate: 1.5 }, { beats: 1.75, name: 'act_strip', volume: 0.75, rate: 0.84 }], // laid down 130, rolled up 400, flies 880
	SVSH: [{ beats: 0.5, name: 'act_cock', volume: 0.75 }],
	SVCH: [{ beats: 0.5, name: 'act_pompom', volume: 0.7 }, { beats: 1, name: 'act_pompom', volume: 0.6, rate: 1.12 }],
	SVCR: [{ beats: 0.75, name: 'act_salute', volume: 0.75 }],
	W: [{ beats: 0.5, name: 'wild_tape', volume: 0.5 }],
};
export const winCues = (art: string): readonly ActCue[] => WINS[art] ?? [];
