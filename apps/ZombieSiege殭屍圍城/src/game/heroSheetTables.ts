/**
 * Hero Squad: the timing of the heroes' drawn sheets, shared by the board figure (PixelFigure) and the pick
 * cards (HeroPickCards). Holds are 60 fps frames per entry of `sequence` (indices into the sheet's drawings).
 */
export type SheetTable = { sequence: readonly number[]; holds: readonly number[] };

/** 12-11 in-betweens: 12 breathing drawings (chest lift under the cloth sway) on the brief's §3-1 table, then a
 * 2.5 s rest on drawing 1 with the blink (13 half shut, 14 shut) inside it */
export const HERO_IDLE_14: SheetTable = {
	sequence: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0, 12, 13, 12, 0],
	holds: [8, 6, 6, 8, 6, 6, 8, 6, 6, 8, 6, 6, 70, 3, 5, 3, 80],
};

/** 8 keys + 8 in-betweens, the release (K5) on drawing 8 held one frame */
export const HERO_SKILL_16: SheetTable = {
	sequence: Array.from({ length: 16 }, (_, i) => i),
	holds: [6, 5, 5, 5, 4, 4, 7, 1, 2, 2, 3, 3, 4, 4, 5, 8],
};
export const HERO_SKILL_RELEASE_DRAWING = 7;

/** the drawing shown `frame` 60 fps frames into a table; loops when `loop`, else holds the last drawing */
export const sheetDrawingAt = (table: SheetTable, frame: number, loop: boolean): number => {
	const total = table.holds.reduce((a, b) => a + b, 0);
	let f = loop ? ((frame % total) + total) % total : Math.min(Math.max(frame, 0), total - 1);
	for (let i = 0; i < table.holds.length; i++) {
		if (f < table.holds[i]) return table.sequence[i];
		f -= table.holds[i];
	}
	return table.sequence[table.sequence.length - 1];
};

export const sheetFrames = (table: SheetTable) => table.holds.reduce((a, b) => a + b, 0);

/** select card: the pick pose into the rest pose (pick, 2 in-betweens, rest) before the skill; the rest pose
 * is the skill's drawing 1, so the skill follows on without a jump */
export const HERO_PICK_READY_4: SheetTable = { sequence: [0, 1, 2, 3], holds: [4, 4, 4, 3] };

// ── 12-11 second delivery: the side figure's reactions (animation brief §3-1), full drawings with in-betweens ──

/** `watch` (12 drawings, the ready pose last): into the pose, hold it with a slow two-drawing breath, back out
 * reversed (watch_end); a cue that comes while ready plays the exit first, so the exit is kept short */
export const HERO_WATCH_12 = {
	enter: { sequence: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], holds: [4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 0] },
	loop: { sequence: [11, 10], holds: [44, 26] },
	exit: { sequence: [11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0], holds: [3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 4] },
} as const;

const run = (holds: number[]): SheetTable => ({ sequence: holds.map((_, i) => i), holds });
export const HERO_WIN_SMALL_15 = run([3, 2, 2, 2, 3, 2, 2, 6, 3, 2, 2, 3, 3, 4, 6]);
export const HERO_WIN_BIG_16 = run([4, 3, 3, 3, 4, 6, 4, 4, 4, 4, 8, 10, 8, 8, 9, 8]);
/** win_big_low: the win_small timing stretched to about 1.2 s (72 frames) */
export const HERO_WIN_BIG_LOW_15 = run([5, 3, 3, 3, 5, 3, 3, 10, 5, 3, 3, 5, 5, 6, 10]);
/** 12-13 Loot Knight's disappointment: hope, the miss, down on one knee (index 10), head up; then the stand-up */
export const HERO_SIGH_KNEEL_15 = run([3, 3, 4, 8, 4, 3, 3, 4, 3, 3, 5, 6, 8, 8, 24]);
export const HERO_STANDUP_12 = run([4, 3, 3, 3, 3, 3, 3, 3, 4, 4, 5, 8]);
/** 12-13 the idle flourish (sword toss / staff polish / arrow check), slow, every other idle break */
export const HERO_FLOURISH_15 = run([6, 5, 5, 6, 5, 5, 8, 6, 6, 14, 8, 6, 6, 6, 8]);

// ── the board heroes (§3-2, 64 x 64 art px, feet at 58) and the banner busts' idle (§3-3) ──
/** one breath, then 3 s on the first drawing */
export const BOARD_IDLE_12: SheetTable = {
	sequence: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0],
	holds: [8, 6, 6, 8, 6, 6, 8, 6, 6, 8, 6, 6, 180],
};
export const BOARD_WALK_12 = run([2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]);
/** 12-11 walking off the board: 12 dissolve drawings (design/build_hero_exit.py) inside the 0.35 s step */
export const BOARD_EXIT_12 = run([2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]);
export const BOARD_LEVELUP_15 = run([3, 2, 2, 2, 2, 2, 3, 10, 4, 3, 3, 3, 4, 4, 6]);
/** a dimmed bust's idle: 3 keys + 3 in-betweens, a slow loop with a long hold on the first drawing */
export const BUST_IDLE_6: SheetTable = { sequence: [0, 1, 2, 3, 4, 5, 0], holds: [6, 5, 8, 5, 6, 5, 40] };
