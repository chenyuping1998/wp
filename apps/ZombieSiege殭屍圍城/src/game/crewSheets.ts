import type { HeroId } from './featureRules';
import { CATCH_FRAMES, CREW_STUNTS } from './crewStunts';

/**
 * The drawn survivors (design/cels/build_zombie_game.py): one spritesheet per action
 * (sprites/zombieSiege/cast/<sh|ch|cr>_<clip>.json), anchored on the feet, all at one art-pixel scale (standing
 * height 150). Holds are 60 fps frames per drawing.
 */
export type SheetTable = { sequence: readonly number[]; holds: readonly number[]; /** whole-body travel of each entry, art px */ travel?: readonly (readonly [number, number])[] };
export type CrewClip =
	| 'idle_blink' | 'watch' | 'shoot' | 'reshoot' | 'dawn'
	| 'win_small' | 'win_big' | 'win_big_low' | 'sigh' | 'flourish' | 'stunt';

/** standing height in art px, and the room the widest clip needs around the feet (x -81..75) */
export const CREW_STAND = 150;
export const CREW_WIDTH = 160;

const CODE: Record<HeroId, string> = { sheriff: 'Sh', cheer: 'Ch', courier: 'Cr' };
const pascal = (s: string) => s.replace(/(^|_)(\w)/g, (_, __, c: string) => c.toUpperCase());
/** asset key of one clip, e.g. zsShWinBig */
export const crewSheetKey = (hero: HeroId, clip: CrewClip) => `zs${CODE[hero]}${pascal(clip)}`;
export const crewStillKey = (hero: HeroId) => `zs${CODE[hero]}Still`;

const run = (holds: readonly number[]): SheetTable => ({ sequence: holds.map((_, i) => i), holds });

/** idle: open, half shut, shut. The breath (one art px) is CrewFigure's; about one blink every 4 s */
export const CREW_IDLE: SheetTable = { sequence: [0, 1, 2, 1, 0, 1, 2, 1], holds: [150, 3, 5, 3, 235, 3, 5, 3] };
/** the idle's breaks: one flourish every this many frames (about 11 s) */
export const FLOURISH_EVERY = 660;

/**
 * watch: into the ready pose, a slow two-drawing breath on it, and back out. Not every drawing of the sheet is used: the
 * sheriff's 2 and 11 have the revolver in his other hand (it jumped from hand to hand all through a spin), the courier's 2
 * stands the box on end for a moment.
 */
type Watch = Record<'enter' | 'loop' | 'exit', SheetTable>;
const HELD: SheetTable = { sequence: [11, 10], holds: [44, 26] };
export const CREW_WATCH: Record<HeroId, Watch> = {
	sheriff: {
		// down a touch, up to tip the hat with the barrel, and low at the hip
		enter: { sequence: [0, 1, 0, 3, 4, 5, 6, 7, 8, 9, 10], holds: [3, 4, 2, 3, 7, 3, 3, 3, 3, 4, 8] },
		loop: { sequence: [10, 9], holds: [44, 26] },
		exit: { sequence: [10, 9, 8, 7, 6, 0], holds: [3, 3, 3, 3, 3, 4] },
	},
	cheer: {
		enter: run([4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 8]),
		loop: HELD,
		exit: { sequence: [11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0], holds: [3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 4] },
	},
	courier: {
		enter: { sequence: [0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11], holds: [4, 4, 4, 3, 3, 3, 3, 3, 3, 4, 8] },
		loop: HELD,
		exit: { sequence: [11, 10, 9, 8, 7, 6, 5, 4, 3, 1, 0], holds: [3, 2, 2, 2, 2, 2, 2, 2, 2, 3, 4] },
	},
};

/** key drawings: shots 0 2 4 6(fires) 8 10 12 15; dawn 0 2 5 7 9 11 13 15; the small ones 0 2 .. 14; big 0 2 .. 12 15 */
export const CREW_ONCE: Record<Exclude<CrewClip, 'idle_blink' | 'watch' | 'stunt'>, SheetTable> = {
	shoot: run([4, 3, 3, 3, 5, 2, 4, 2, 5, 3, 3, 3, 4, 3, 4, 6]),
	reshoot: run([4, 3, 4, 3, 5, 2, 5, 2, 5, 3, 4, 3, 4, 3, 4, 6]),
	dawn: run([5, 4, 5, 4, 4, 6, 4, 8, 4, 10, 5, 10, 5, 8, 6, 12]),
	win_small: run([3, 2, 3, 2, 3, 2, 4, 3, 6, 3, 4, 3, 5, 4, 6]),
	win_big: run([4, 3, 4, 3, 5, 3, 5, 4, 10, 5, 8, 5, 10, 5, 6, 8]),
	win_big_low: run([4, 3, 4, 3, 5, 3, 5, 4, 10, 5, 8, 5, 8, 6, 8]),
	sigh: run([3, 3, 4, 3, 4, 4, 6, 4, 8, 5, 8, 5, 8, 6, 10]),
	flourish: run([6, 4, 5, 4, 6, 4, 6, 4, 10, 5, 6, 5, 8, 6, 8]),
};

/** the drawing a shot leaves on: CrewFigure publishes its time (stateGame.castSkillRelease), ZombieStage fires on it */
const RELEASE = 6;

/**
 * A volley: the figure fires once for every row with a survivor on it. Between two shots it goes round RELOAD (from the
 * shot's drawing back to it), fitted to the gap: the sheriff cocks again, the cheerleader's cannon kicks and comes
 * down, the courier pulls the next box out of his bag and winds up. Numbers are [drawing, weight].
 */
const RELOAD: Record<HeroId, Record<'shoot' | 'reshoot', readonly (readonly [number, number])[]>> = {
	sheriff: { shoot: [[6, 4], [7, 2], [8, 6], [9, 3], [10, 5], [5, 3]], reshoot: [[6, 4], [7, 2], [8, 6], [9, 4], [10, 4], [11, 5]] },
	cheer: { shoot: [[6, 4], [7, 2], [8, 5], [9, 4], [3, 3], [4, 5], [5, 2]], reshoot: [[6, 7], [7, 4], [8, 4], [4, 7], [5, 3]] },
	courier: { shoot: [[6, 4], [8, 5], [11, 3], [12, 4], [13, 3], [3, 3], [4, 6], [5, 3]], reshoot: [[6, 7], [8, 6], [9, 5], [5, 4]] },
};
/** the drawing of the wind-up that waits for the beat */
const WOUND_UP = 4;
/** `gap` and `late` (held in the wind-up, so the first shot lands on the music) in frames */
export const volley = (hero: HeroId, clip: 'shoot' | 'reshoot', shots: number, gap: number, late: number, cut = false) => {
	const { holds } = CREW_ONCE[clip];
	const sequence: number[] = [];
	const out: number[] = [];
	const add = (drawing: number, hold: number) => {
		sequence.push(drawing);
		out.push(hold);
	};
	for (let i = 0; i < RELEASE; i++) add(i, holds[i] + (i === WOUND_UP ? late : 0));
	const release = out.reduce((a, b) => a + b, 0);
	const round = RELOAD[hero][clip];
	const weight = round.reduce((n, [, w]) => n + w, 0);
	for (let n = 1; n < shots; n++) for (const [drawing, w] of round) add(drawing, (w / weight) * gap);
	// `cut`: a stunt takes over from the last shot
	for (let i = RELEASE; i < (cut ? RELEASE + 1 : holds.length); i++) add(i, cut ? LAST_SHOT : holds[i]);
	return { table: { sequence, holds: out } as SheetTable, release };
};
/** the last shot's drawing stays up this long before the stunt */
const LAST_SHOT = 3;
/** what the figure does after its last shot (design/cels/zombie_stunts.py); `twoBeats` in frames: the box is caught then */
export const stunt = (hero: HeroId, clip: 'shoot' | 'reshoot', twoBeats: number): SheetTable => {
	const { wait, rows } = CREW_STUNTS[`${CODE[hero].toLowerCase()}_${clip}`];
	return {
		sequence: rows.map(([drawing]) => drawing),
		holds: rows.map(([, , , hold], i) => (i === wait ? Math.max(4, hold + twoBeats - LAST_SHOT - CATCH_FRAMES) : hold)),
		travel: rows.map(([, x, y]) => [x, y] as const),
	};
};
/** where the box meets the courier's hand then, art px from the feet */
export const CREW_CATCH = { x: 52, y: -132 };
/** how far a shot pushes the figure, art px, and it steps back into place: the courier goes after his throw */
const KICKBACK: Record<HeroId, number> = { sheriff: -7, cheer: -9, courier: 7 };
/** `frame` frames after a shot */
export const kickback = (hero: HeroId, heavy: boolean, frame: number) => {
	if (frame < 0 || frame > 20) return 0;
	const push = KICKBACK[hero] * (heavy ? 1.5 : 1);
	return Math.round(push * (frame < 2 ? (frame + 1) / 2 : (1 - (frame - 2) / 18) ** 1.6));
};
/** the travel `frame` frames into a table, eased from drawing to drawing, whole art px */
export const travelAt = (table: SheetTable, frame: number): readonly [number, number] => {
	const { travel, holds } = table;
	if (!travel) return [0, 0];
	let f = Math.max(0, frame);
	for (let i = 0; i < holds.length; i++) {
		if (f < holds[i]) {
			const next = travel[Math.min(i + 1, travel.length - 1)];
			const u = f / holds[i];
			return [Math.round(travel[i][0] + (next[0] - travel[i][0]) * u), Math.round(travel[i][1] + (next[1] - travel[i][1]) * u)];
		}
		f -= holds[i];
	}
	return travel[travel.length - 1];
};
/** out of whatever a clip is showing, back to standing: its last two drawings */
export const settle = (table: SheetTable): SheetTable => ({ sequence: table.sequence.slice(-2), holds: [3, 3], travel: table.travel?.slice(-2) });

/** where the shot leaves the figure on that drawing, art px from the feet (measured on the sheets) */
export const CREW_MUZZLE: Record<HeroId, Record<'shoot' | 'reshoot', { x: number; y: number }>> = {
	sheriff: { shoot: { x: 67, y: -98 }, reshoot: { x: 59, y: -84 } },
	cheer: { shoot: { x: 74, y: -83 }, reshoot: { x: 74, y: -101 } },
	courier: { shoot: { x: 60, y: -90 }, reshoot: { x: 51, y: -90 } },
};

export const tableFrames = (table: SheetTable) => table.holds.reduce((a, b) => a + b, 0);
/** the drawing shown `frame` frames into a table; loops when `loop`, else holds the last one */
export const drawingAt = (table: SheetTable, frame: number, loop: boolean): number => {
	const total = tableFrames(table);
	let f = loop ? ((frame % total) + total) % total : Math.min(Math.max(frame, 0), total - 1);
	for (let i = 0; i < table.holds.length; i++) {
		if (f < table.holds[i]) return table.sequence[i];
		f -= table.holds[i];
	}
	return table.sequence[table.sequence.length - 1];
};

/** what a drawing sounds like as it comes on screen (CrewFigure says it); the shot itself is ZombieStage's */
type Cue = { name: 'crew_cloth' | 'crew_snap'; volume: number };
export const CREW_CUES: Partial<Record<CrewClip, Record<number, Cue>>> = {
	watch: { 4: { name: 'crew_cloth', volume: 0.3 } },
	shoot: { 2: { name: 'crew_cloth', volume: 0.4 } },
	reshoot: { 2: { name: 'crew_cloth', volume: 0.45 } },
	dawn: { 2: { name: 'crew_cloth', volume: 0.4 } },
	win_small: { 4: { name: 'crew_cloth', volume: 0.45 }, 8: { name: 'crew_snap', volume: 0.5 } },
	win_big: { 2: { name: 'crew_cloth', volume: 0.45 }, 12: { name: 'crew_snap', volume: 0.45 } },
	win_big_low: { 2: { name: 'crew_cloth', volume: 0.45 } },
	stunt: {},
	flourish: { 4: { name: 'crew_cloth', volume: 0.28 }, 8: { name: 'crew_snap', volume: 0.3 } },
};

/** and a stunt, by row of its table: what it sounds like there, and where the boots come down in a puff of dust */
type StuntCue = { row: number; name: 'stunt_up' | 'hat_pop' | 'hat_land' | 'drop_boot' | 'act_pompom' | 'boing'; volume: number; rate?: number };
export const STUNT_CUES: Record<HeroId, Record<'shoot' | 'reshoot', readonly StuntCue[]>> = {
	sheriff: {
		shoot: [{ row: 0, name: 'hat_pop', volume: 0.6 }, { row: 24, name: 'hat_land', volume: 0.7 }],
		reshoot: [{ row: 1, name: 'stunt_up', volume: 0.7, rate: 0.9 }, { row: 17, name: 'drop_boot', volume: 0.8 }],
	},
	cheer: {
		shoot: [{ row: 3, name: 'stunt_up', volume: 0.7 }, { row: 20, name: 'drop_boot', volume: 0.7 }, { row: 23, name: 'act_pompom', volume: 0.6 }],
		reshoot: [{ row: 1, name: 'boing', volume: 0.35 }, { row: 9, name: 'drop_boot', volume: 0.5 }, { row: 10, name: 'boing', volume: 0.25, rate: 1.19 }, { row: 16, name: 'drop_boot', volume: 0.45 }],
	},
	courier: {
		shoot: [{ row: 5, name: 'stunt_up', volume: 0.65, rate: 1.1 }, { row: 18, name: 'drop_boot', volume: 0.7 }],
		reshoot: [{ row: 1, name: 'boing', volume: 0.35, rate: 0.9 }, { row: 9, name: 'drop_boot', volume: 0.5 }, { row: 10, name: 'boing', volume: 0.25 }, { row: 16, name: 'drop_boot', volume: 0.45 }],
	},
};
/** the frame a row comes up */
export const rowStart = (table: SheetTable, row: number) => table.holds.slice(0, row).reduce((a, b) => a + b, 0);
