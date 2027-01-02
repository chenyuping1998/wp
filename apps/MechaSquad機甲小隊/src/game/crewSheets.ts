import type { HeroId } from './featureRules';

/**
 * The drawn pilots (design/cels/build_mecha_game.py): one spritesheet per action
 * (sprites/mechaSquad/cast/<p1|p2|p3>_<clip>.json), anchored on the feet, all at one art-pixel scale (standing
 * height 150). Holds are 60 fps frames per drawing.
 */
export type SheetTable = { sequence: readonly number[]; holds: readonly number[] };
export type CrewClip =
	| 'idle_blink' | 'watch' | 'command' | 'upgrade'
	| 'win_small' | 'win_big' | 'win_big_low' | 'sigh' | 'flourish';

/** standing height in art px, and the room the widest clip needs around the feet (x -81..75) */
export const CREW_STAND = 150;
export const CREW_WIDTH = 160;

const CODE: Record<HeroId, string> = { striker: 'P1', scout: 'P2', mechanic: 'P3' };
const pascal = (s: string) => s.replace(/(^|_)(\w)/g, (_, __, c: string) => c.toUpperCase());
/** asset key of one clip, e.g. msP1WinBig */
export const crewSheetKey = (hero: HeroId, clip: CrewClip) => `ms${CODE[hero]}${pascal(clip)}`;
export const crewStillKey = (hero: HeroId) => `ms${CODE[hero]}Still`;

const run = (holds: readonly number[]): SheetTable => ({ sequence: holds.map((_, i) => i), holds });

/** idle: open, half shut, shut. The breath (one art px) is CrewFigure's; about one blink every 4 s */
export const CREW_IDLE: SheetTable = { sequence: [0, 1, 2, 1, 0, 1, 2, 1], holds: [150, 3, 5, 3, 235, 3, 5, 3] };
/** the idle's breaks: one flourish every this many frames (about 11 s) */
export const FLOURISH_EVERY = 660;

/** watch: into the ready pose, a slow two-drawing breath on it, the same drawings back out */
export const CREW_WATCH = {
	enter: run([4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 8]),
	loop: { sequence: [11, 10], holds: [44, 26] } as SheetTable,
	exit: { sequence: [11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0], holds: [3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 4] } as SheetTable,
};

/** holds per drawing; the order goes out on drawing RELEASE of `command` */
export const CREW_ONCE: Record<Exclude<CrewClip, 'idle_blink' | 'watch'>, SheetTable> = {
	command: run([3, 2, 3, 2, 3, 2, 8, 3, 5, 3, 4, 3, 4, 3, 4, 5]),
	upgrade: run([4, 3, 4, 3, 4, 3, 8, 4, 8, 4, 10, 5, 8, 4, 5, 6]),
	win_small: run([3, 2, 3, 2, 3, 2, 4, 3, 6, 3, 4, 3, 5, 4, 6]),
	win_big: run([4, 3, 4, 3, 5, 3, 5, 4, 10, 5, 8, 5, 10, 5, 6, 8]),
	win_big_low: run([4, 3, 4, 3, 5, 3, 5, 4, 10, 5, 8, 5, 8, 6, 8]),
	sigh: run([3, 3, 4, 3, 4, 4, 6, 4, 8, 5, 8, 5, 8, 6, 10]),
	flourish: run([6, 4, 5, 4, 6, 4, 6, 4, 10, 5, 6, 5, 8, 6, 8]),
};

/** the drawing the order goes out on: CrewFigure publishes its time (stateGame.castSkillRelease), MechStage starts on it */
export const RELEASE = 6;

/** out of whatever a clip is showing, back to standing: its last two drawings */
export const settle = (table: SheetTable): SheetTable => ({ sequence: table.sequence.slice(-2), holds: [3, 3] });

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

/** what a drawing sounds like as it comes on screen (CrewFigure says it) */
type Cue = { name: 'crew_cloth' | 'crew_snap'; volume: number };
export const CREW_CUES: Partial<Record<CrewClip, Record<number, Cue>>> = {
	watch: { 4: { name: 'crew_cloth', volume: 0.3 } },
	command: { 2: { name: 'crew_cloth', volume: 0.4 }, 6: { name: 'crew_snap', volume: 0.5 } },
	upgrade: { 2: { name: 'crew_cloth', volume: 0.45 }, 10: { name: 'crew_snap', volume: 0.45 } },
	win_small: { 4: { name: 'crew_cloth', volume: 0.45 }, 8: { name: 'crew_snap', volume: 0.5 } },
	win_big: { 2: { name: 'crew_cloth', volume: 0.45 }, 12: { name: 'crew_snap', volume: 0.45 } },
	win_big_low: { 2: { name: 'crew_cloth', volume: 0.45 } },
	flourish: { 4: { name: 'crew_cloth', volume: 0.28 }, 8: { name: 'crew_snap', volume: 0.3 } },
};
