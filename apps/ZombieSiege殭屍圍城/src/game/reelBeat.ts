/**
 * The reels on the music's grid.
 *
 * Reel FX v1 (reelFxV1.ts) gives the movement: the pull back, the overshoot, the spring. Its time table stopped the
 * reels 260 + 235 x i ms after the result, wherever the music was. Here the whole row is planned when the reels are
 * told their result: the first lands on the next beat, then one every eighth, so reels 1, 3 and 5 are on beats and
 * the heavy fifth closes on one. Turbo: a sixteenth, then thirty-seconds. A teased reel takes one bar (Turbo: half).
 *
 * `at` is the moment the reel is HEARD and its symbols hit their cards. An ordinary reel does that as the strip
 * arrives; the heavy one at the bottom of its overshoot, so its strip arrives that much earlier. The tween ends on
 * the first frame after its time, so it is aimed a little early; the sound is scheduled on `at` itself.
 *
 * The start is on the grid too: the moment the strips turn from up to down, and the clank with it, is on a sixteenth
 * (Turbo: a thirty-second) after the press. The pull back is that little bit longer or shorter.
 *
 * stateGame.svelte.ts wraps each reel's preSpin / prepareToSpin round plan() and reads options() back as spinOptions.
 * A free spin and a held Space have no pre-spin: those reels start from rest with a short launch.
 */
import { musicClock } from './musicClock.ts';
import { REEL_FX_V1, REEL_FX_V1_MS_PER_CELL, REEL_FX_V1_TIME_SCALE } from './reelFxV1.ts';

/** 0 normal, 1 turbo */
export type SpinLevel = 0 | 1;

/** the soonest the first reel may land after the result: the strips already running / starting from rest */
const LEAD_RUNNING = [215, 120] as const;
const LEAD_REST = [480, 240] as const;
/** grid points per beat: where the first reel may land, and the step from reel to reel */
const FIRST_GRID = [1, 4] as const;
const STEP_GRID = [2, 8] as const;
/** beats a teased reel keeps the player waiting after the one before it */
export const TEASE_BEATS = [4, 2] as const;
const AIM_MS = 12;

/** half a cell up, then down: as big as the pre-spin's start (reelFxV1 accelBack) in the shorter time there is */
const LAUNCH = { ms: [300, 140], back: 2.2 } as const;
const LAUNCH_AREA = (LAUNCH.back + 1) / 4 - LAUNCH.back / 3;

type Stop = {
	at: number;
	/** when the strip arrives: `at`, less the fall into the overshoot for the heavy reel */
	landAt: number;
	cells: number;
	teased: boolean;
	launch?: { ms: number; delayMs: number; back: number };
};

/** ms from the strip's arrival to the bottom of its overshoot (utils-slots reelOvershootMotion) */
export const peakMs = (cellSize: number, speed: number) => {
	const { overshootOutMs: out, overshootSize: size } = REEL_FX_V1;
	return (speed * out * out) / (2 * (speed * out - cellSize * size));
};

/** ms from the row's start to the moment the first strip turns from up to down */
export const turnMs = (level: SpinLevel, fromRest: boolean) => {
	const back = fromRest ? LAUNCH.back : REEL_FX_V1.accelBack;
	const ms = fromRest ? LAUNCH.ms[level] : REEL_FX_V1.accelMs * REEL_FX_V1_TIME_SCALE[level];
	return (ms * back) / (back + 1);
};

/** grid points per beat the strips may turn on, and how much of the ordinary pull back is the least */
const TURN_GRID = [4, 8] as const;
const TURN_MIN = 0.86;

export const createReelBeat = (cellSize: number, reels: number, rows: number) => {
	let stops: (Stop | undefined)[] = [];
	let startedAt = 0;
	/** the pre-spin's ramp against the ordinary one, and how long a start from rest waits */
	let ramp = 1;
	let held = 0;
	return {
		/** the row is starting again: forget the last plan */
		clear: () => (stops = []),
		/** the row lets go now: performance.now() at which the first strip turns */
		start(level: SpinLevel, fromRest: boolean): number {
			const now = performance.now();
			const ms = turnMs(level, fromRest);
			const at = musicClock.running() ? musicClock.next(fromRest ? ms : ms * TURN_MIN, TURN_GRID[level]) : now + ms;
			ramp = fromRest ? 1 : (at - now) / ms;
			held = fromRest ? at - now - ms : 0;
			return at;
		},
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
				: musicClock.next(fromRest ? LEAD_REST[level] + held : LEAD_RUNNING[level], FIRST_GRID[level]);
			const fall = reel === reels - 1 ? peakMs(cellSize, cellSize / REEL_FX_V1_MS_PER_CELL[level]) : 0;
			const landAt = at - fall - AIM_MS;
			const ms = landAt - startedAt;
			const launch = fromRest ? { ms: LAUNCH.ms[level], delayMs: held + (level === 0 ? reel * 26 : 0), back: LAUNCH.back } : undefined;
			const running = launch ? ms - launch.delayMs - launch.ms * (1 - LAUNCH_AREA) : ms;
			const cells = Math.max(rows, previous?.cells ?? 0, Math.round(running / REEL_FX_V1_MS_PER_CELL[level]));
			return (stops[reel] = { at, landAt, cells, teased, launch });
		},
		stop: (reel: number) => stops[reel],
		/** what reel FX v1's options become for one reel: its plan once it has one */
		options(reel: number, level: SpinLevel) {
			const plan = stops[reel];
			return {
				reelSpinDelay: level === 0 ? musicClock.beatMs() / 8 : 0,
				reelStartRamp: { durationMs: REEL_FX_V1.accelMs * REEL_FX_V1_TIME_SCALE[level] * ramp, back: REEL_FX_V1.accelBack },
				reelStopSchedule: {
					firstMs: (plan?.cells ?? rows) * REEL_FX_V1_MS_PER_CELL[level],
					gapMs: 0,
					anticipated: true,
					landAt: plan?.landAt,
				},
				reelLaunch: plan?.launch,
			};
		},
	};
};
