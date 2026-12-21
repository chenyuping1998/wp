import type { FighterId } from './fightRules';
import type { SheetTable } from './heroSheetTables';

/**
 * KO Arcade's drawn fighters (12-18, batch 2 keys + in-betweens; design/cels/build_ko_cels.py), one spritesheet
 * per action (static/assets/sprites/koArcade/cast/<fighter>_<clip>.json, 160x160 art px, feet on row 150).
 * Holds are 60 fps frames per drawing, from 動畫需求單 §5-1. The release drawing is where the punch leaves the
 * fist: FightFigure publishes its time as stateGame.castSkillRelease so the board effect launches on it.
 */
export type FighterClip =
	| 'idle'
	| 'watch'
	| 'jab'
	| 'super_col'
	| 'super_row'
	| 'finisher'
	| 'win_small'
	| 'win_big'
	| 'win_big_low'
	| 'sigh'
	| 'cutin';

export const FIGHTER_CLIPS: readonly FighterClip[] = [
	'idle', 'watch', 'jab', 'super_col', 'super_row', 'finisher', 'win_small', 'win_big', 'win_big_low', 'sigh', 'cutin',
];

const pascal = (s: string) => s.replace(/(^|_)(\w)/g, (_, __, c: string) => c.toUpperCase());
/** asset key of one fighter's clip, e.g. koMasterSuperCol */
export const fighterSheetKey = (fighter: FighterId, clip: FighterClip) => `ko${pascal(fighter)}${pascal(clip)}`;

const run = (holds: number[]): SheetTable => ({ sequence: holds.map((_, i) => i), holds });

/**
 * idle sheet: 0 the rest pose, 1-5 the breath (the generated cells 2-6, cloth and chest only), 6 half shut, 7 shut.
 * One breath on the brief's beat, then about 2.5 s on the rest pose with a blink inside it.
 */
export const FIGHTER_IDLE: SheetTable = {
	sequence: [0, 1, 2, 3, 4, 5, 0, 6, 7, 6, 0],
	holds: [8, 6, 6, 8, 6, 6, 70, 3, 5, 3, 80],
};

/** watch: into the ready pose (12 drawings), a slow two-drawing breath on it, the same drawings back out */
export const FIGHTER_WATCH = {
	enter: run([4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 8]),
	loop: { sequence: [11, 10], holds: [44, 26] } as SheetTable,
	exit: { sequence: [11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0], holds: [3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 4] } as SheetTable,
};

export const FIGHTER_ONCE: Record<Exclude<FighterClip, 'idle' | 'watch' | 'cutin'>, SheetTable> = {
	// §3: the release on drawing 6, early; the recovery slow
	jab: run([2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2]),
	super_col: run([5, 4, 4, 3, 3, 2, 3, 1, 2, 2, 3, 3, 4, 4, 5, 8]),
	super_row: run([5, 4, 4, 3, 3, 2, 3, 1, 2, 2, 3, 3, 4, 4, 5, 8]),
	finisher: run([4, 3, 3, 3, 3, 2, 2, 1, 6, 4, 4, 4, 5, 5, 6, 8]),
	win_small: run([3, 2, 2, 2, 3, 2, 2, 6, 3, 2, 2, 3, 3, 4, 6]),
	win_big: run([4, 3, 3, 3, 4, 6, 4, 4, 4, 4, 8, 10, 8, 8, 9, 8]),
	win_big_low: run([5, 3, 3, 3, 5, 3, 3, 10, 5, 3, 3, 5, 5, 6, 10]),
	sigh: run([3, 3, 3, 3, 4, 4, 4, 6, 4, 3, 3, 4, 4, 6, 8]),
};

/** the drawing (0-based) the punch leaves the fist on (動畫需求單 §5-0: jab K4 on 6, super / finisher K5 on 8) */
export const FIGHTER_RELEASE: Partial<Record<FighterClip, number>> = { jab: 5, super_col: 7, super_row: 7, finisher: 7 };

/** 60 fps frames from a table's start to the start of drawing `index` */
export const framesTo = (table: SheetTable, index: number) => table.holds.slice(0, index).reduce((a, b) => a + b, 0);

/** cut-in bust call: 12 drawings on the brief's §2-1 beat */
export const FIGHTER_CUTIN_HOLDS = [3, 2, 2, 2, 3, 2, 2, 4, 4, 4, 4, 4];

// ── 12-18 batch 3: the five opponents (design/cels/build_ko_batch3_cels.py → sprites/koArcade/opponents) ─────────
// facing left; 160x160 art px with the feet on row 150, the boss 240x240 / 230. Holds: 動畫需求單 §5-2.
export type OpponentArt = 'thug' | 'sumo' | 'ninja' | 'champ' | 'boss';
export type OpponentClip = 'enter' | 'idle' | 'hit_small' | 'hit_big' | 'ko';
export const OPPONENT_ARTS: readonly OpponentArt[] = ['thug', 'sumo', 'ninja', 'champ', 'boss'];
export const OPPONENT_CLIPS: readonly OpponentClip[] = ['enter', 'idle', 'hit_small', 'hit_big', 'ko'];
/** opponent index (0-based, fight.opponent) → its drawings; challengers come back as the first four, recoloured */
export const opponentArtOf = (index: number): OpponentArt =>
	index < OPPONENT_ARTS.length ? OPPONENT_ARTS[index] : OPPONENT_ARTS[(index - OPPONENT_ARTS.length) % 4];
export const OPPONENT_CANVAS: Record<OpponentArt, { size: number; foot: number }> = {
	thug: { size: 160, foot: 150 },
	sumo: { size: 160, foot: 150 },
	ninja: { size: 160, foot: 150 },
	champ: { size: 160, foot: 150 },
	boss: { size: 240, foot: 230 },
};
export const opponentSheetKey = (art: OpponentArt, clip: OpponentClip) => `koOpp${pascal(art)}${pascal(clip)}`;
export const OPPONENT_TABLES: Record<OpponentClip, SheetTable> = {
	enter: run([3, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 6, 6, 10]),
	// one round (the taunt on drawings 9-12), then about 2 s on drawing 1
	idle: { sequence: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0], holds: [8, 6, 6, 8, 6, 6, 8, 6, 8, 10, 12, 8, 120] },
	// drawing 1 is the furthest point of the recoil, straight after the hit-stop
	hit_small: run([1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 4, 4, 6]),
	hit_big: run([1, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 4, 5, 6, 8]),
	// knocked out: through the flight to the floor in 1.2 s — the book handler swaps in the next opponent 1.4 s
	// after the KO (bookEventHandlerMap ko), so the last drawing is on screen a moment before the entrance
	ko: run([2, 2, 2, 3, 3, 3, 4, 4, 4, 4, 5, 5, 6, 6, 8, 12]),
};
