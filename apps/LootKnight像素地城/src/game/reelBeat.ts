/**
 * The reels on the music's grid (12-25, 使用者：「轉輪的節奏也加強」「音效節奏更對上節拍」).
 *
 * Reel FX v1 stopped the five reels at 260 + 235 × i ms after the result came in, wherever the music was. Here the
 * whole row is planned when the reels are told their result: the first stop on the next beat, then one reel every
 * eighth, so reels 1, 3 and 5 land on beats and 2 and 4 between them, and the heavy fifth always closes on a beat.
 * Turbo does the same on sixteenths and super turbo on thirty-seconds. A teased reel takes exactly one bar.
 *
 * The plan gives each strip a whole number of cells and an appointment (reelStopSchedule.landAt, utils-slots); the
 * engine trims the strip's speed a few percent to keep it. The appointment is AIM_MS before the beat because a tween
 * ends on the first frame AFTER its time; the stop's sound is scheduled on the beat itself (`at`, Sound.svelte), so
 * the ear gets the exact grid and the eye is within a frame of it.
 *
 * stateGame.svelte.ts wraps each reel's preSpin / prepareToSpin around plan() and reads options() back as the reel's
 * spinOptions. Free spins and a held Space have no pre-spin: those reels start from rest with a short launch
 * (reelLaunch, utils-slots) instead of being at full speed on their first frame.
 */
import { musicClock } from './musicClock.ts';

/** 0 normal, 1 turbo, 2 super turbo */
export type SpinLevel = 0 | 1 | 2;

/** full speed, ms per cell */
export const MS_PER_CELL = [34, 20, 20] as const;
/** the soonest the first reel may land after the result: with the reels already running / starting from rest */
const LEAD_RUNNING = [215, 130, 84] as const;
const LEAD_REST = [330, 200, 130] as const;
/** grid points per beat: where the first reel may land, and the step from reel to reel */
const FIRST_GRID = [1, 4, 8] as const;
const STEP_GRID = [2, 4, 8] as const;
/** beats a teased reel keeps the player waiting after the one before it */
const TEASE_BEATS = [4, 2, 2] as const;
/** a tween ends 0-17 ms after its time (the next frame): aim the strip this much ahead of the beat */
const AIM_MS = 15;
/** cells of the window: a strip slides at least its own length */
const REEL_CELLS = 7;

/** the press: speed ramps up with back.in (the strips pull back a third of a cell first), a thirty-second apart */
const RAMP = { ms: [380, 210, 140], back: 1.5 } as const;
/** the same start for strips standing still when their result is already known */
const LAUNCH = { ms: [200, 96, 56], back: 1.7 } as const;
const LAUNCH_AREA = (LAUNCH.back + 1) / 4 - LAUNCH.back / 3;

/**
 * The landing: past the stop by about half a cell, back in one pull. A reel is at rest again before the next one hits
 * (v1 took 470 ms, so two reels were always swinging at once and no single stop had an edge). The fifth is the slab:
 * deeper and slower.
 */
const LANDING = {
	each: [
		{ size: 0.06, outMs: 62, returnMs: 140 },
		{ size: 0.06, outMs: 44, returnMs: 62 },
		{ size: 0.06, outMs: 30, returnMs: 30 },
	],
	last: [
		{ size: 0.09, outMs: 86, returnMs: 250 },
		{ size: 0.08, outMs: 56, returnMs: 130 },
		{ size: 0.08, outMs: 44, returnMs: 90 },
	],
} as const;

type Stop = {
	/** performance.now() of the beat this reel lands on */
	at: number;
	/** the strip's length: the window's own cells and what runs past before them */
	cells: number;
	teased: boolean;
	launch?: { ms: number; delayMs: number; back: number };
};

export const createReelBeat = (cellSize: number, reels: number) => {
	let stops: (Stop | undefined)[] = [];
	let startedAt = 0;

	return {
		/** the row is starting again: forget the last plan (the pre-spin runs at the plain full speed) */
		clear: () => (stops = []),

		/** called for reel 0, 1, 2 … in turn, as the engine hands each its result */
		plan({ reel, level, teased, fromRest }: { reel: number; level: SpinLevel; teased: boolean; fromRest: boolean }): Stop {
			const beat = musicClock.beatMs();
			if (reel === 0) {
				stops = [];
				startedAt = performance.now();
			}
			const previous = stops[reel - 1];
			const at = previous
				? previous.at + (teased ? TEASE_BEATS[level] : 1 / STEP_GRID[level]) * beat
				: musicClock.next((fromRest ? LEAD_REST : LEAD_RUNNING)[level] + AIM_MS, FIRST_GRID[level]);
			const ms = at - AIM_MS - startedAt;
			const launch = fromRest
				? { ms: LAUNCH.ms[level], delayMs: level === 0 ? reel * 26 : 0, back: LAUNCH.back }
				: undefined;
			const running = launch ? ms - launch.delayMs - launch.ms * (1 - LAUNCH_AREA) : ms;
			const cells = Math.max(REEL_CELLS, previous?.cells ?? 0, Math.round(running / MS_PER_CELL[level]));
			const stop = { at, cells, teased, launch };
			stops[reel] = stop;
			return stop;
		},

		stop: (reel: number) => stops[reel],

		/** the engine's spin options for one reel: its plan once it has one, else the running pre-spin */
		options(reel: number, level: SpinLevel) {
			const plan = stops[reel];
			const speed = cellSize / MS_PER_CELL[level];
			return {
				reelPreSpinSpeed: speed,
				reelSpinSpeed: speed,
				reelSpinSpeedBeforeBounce: speed,
				reelSpinDelay: level === 0 ? musicClock.beatMs() / 8 : 0,
				reelStaggerInTurbo: true,
				reelBounceSizeMulti: 0,
				reelBounceBackSpeed: 1,
				reelStartRamp: { durationMs: RAMP.ms[level], back: RAMP.back },
				reelStopSchedule: {
					firstMs: (plan?.cells ?? REEL_CELLS) * MS_PER_CELL[level],
					gapMs: 0,
					anticipated: true,
					landAt: plan && plan.at - AIM_MS,
				},
				reelLaunch: plan?.launch,
				reelLandOvershoot: LANDING[reel === reels - 1 ? 'last' : 'each'][level],
			};
		},
	};
};
