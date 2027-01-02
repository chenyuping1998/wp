/**
 * The reels land in the music's time (2026-12-26).
 *
 * Reel FX v1 let them go every 235 ms after the result, wherever the tune was. Now the whole row is planned the moment
 * the result is in: straight eighths, the way the surf kit plays, closing on a beat with the fifth reel. When that close
 * would keep the player waiting the same row is played as triplets, a beat earlier; over all phases the row closes when
 * v1's did. Turbo rolls it in sixteenths, super turbo faster still. A teased reel takes two beats, the last of them three.
 *
 * The plan gives each strip a whole number of cells and an appointment (utils-slots reelStopSchedule.landAt). The picture
 * is aimed AIM_MS ahead because a tween ends on the first frame after its time; the stop's sound is given to the audio
 * clock for the beat itself (stateGame cueStops). design/check_reel_beat.mjs runs planRow over every phase of the beat.
 */
export type SpinLevel = 0 | 1 | 2;

/** full speed, ms per cell (Reel FX v1) */
export const MS_PER_CELL = [34, 20, 20] as const;
/** the soonest the first reel may land after the result: reels already running / standing still */
export const LEAD_RUNNING = [200, 124, 84] as const;
export const LEAD_REST = [330, 190, 130] as const;
/** beats after the result: a normal row of eighths that would close later than this is played as triplets */
export const LATEST_BEATS = 2.93;
/** beats a teased reel keeps the player waiting: any but the last / the last */
export const TEASE_BEATS = [[2, 3], [1, 2], [1, 2]] as const;
export const AIM_MS = 13;
const WINDOW_CELLS = 6;
const LAUNCH = { ms: [200, 96, 56], back: 1.6 } as const;
const LAUNCH_AREA = (LAUNCH.back + 1) / 4 - LAUNCH.back / 3;

/** the gaps a row may be played in, in beats: first choice, and the quicker one */
const GAPS = (level: SpinLevel, feature: boolean): [number, number] =>
	level === 0 ? [1 / 2, 1 / 3]
		// the free game stays a spin to watch in turbo too: its rolls are a step slower
		: level === 1 ? (feature ? [1 / 3, 1 / 4] : [1 / 4, 1 / 6])
			: feature ? [1 / 4, 1 / 6] : [1 / 6, 1 / 8];

type Row = { teased: boolean[]; level: SpinLevel; feature?: boolean; beat: number; /** ms to the next beat */ toBeat: number; lead: number };

/** When each reel lands, in ms after now. Pure arithmetic. */
export const planRow = ({ teased, level, feature = false, beat, toBeat, lead }: Row): number[] => {
	const tease = teased.indexOf(true), plain = tease < 0 ? teased.length : tease;
	const back = Math.max(0, plain - 1);
	// turbo may close on the half beat, or it would be no quicker
	const step = level > 0 && tease < 0 ? beat / 2 : beat;
	const closeAfter = (ms: number) => toBeat + Math.ceil((ms - toBeat) / step - 1e-6) * step;
	const gaps = GAPS(level, feature), ends = gaps.map((gap) => closeAfter(lead + gap * back * beat));
	const quick = level === 0 ? ends[1] < ends[0] && ends[0] > LATEST_BEATS * beat : ends[1] < ends[0];
	const gap = gaps[quick ? 1 : 0] * beat, end = ends[quick ? 1 : 0];
	const out: number[] = [];
	let at = 0;
	teased.forEach((isTeased, i) => {
		if (i < plain) at = end - gap * (back - i);
		// a reel after a teased one is teased too, or follows it an eighth later
		else at += (isTeased ? TEASE_BEATS[level][teased.lastIndexOf(true) === i ? 1 : 0] : 1 / 2) * beat;
		out.push(at);
	});
	return out;
};

export type Stop = { at: number; cells: number; teased: boolean; onBeat: boolean; launch?: { ms: number; delayMs: number; back: number } };
type Tempo = { beatMs: () => number; toBeat: () => number };

export const createReelBeat = (cellSize: number, reels: number, tempo: Tempo) => {
	let stops: (Stop | undefined)[] = [];
	let anticipation: number[] = [];
	return {
		/** the coming result's tease (bookEventHandlerMap reveal): reel 1 has to know how the row ends */
		announce: (next: number[]) => (anticipation = next),
		clear: () => (stops = []),
		plan({ level, fromRest, feature }: { level: SpinLevel; fromRest: boolean; feature: boolean }) {
			const now = performance.now(), beat = tempo.beatMs(), toBeat = tempo.toBeat();
			const teased = Array.from({ length: reels }, (_, i) => (anticipation[i] ?? 0) > 0);
			const row = planRow({ teased, level, feature, beat, toBeat, lead: (fromRest ? LEAD_REST : LEAD_RUNNING)[level] + AIM_MS });
			let cells = WINDOW_CELLS;
			stops = row.map((ms, i) => {
				const launch = fromRest ? { ms: LAUNCH.ms[level], delayMs: level === 0 ? i * 24 : 0, back: LAUNCH.back } : undefined;
				const running = ms - AIM_MS - (launch ? launch.delayMs + launch.ms * (1 - LAUNCH_AREA) : 0);
				cells = Math.max(cells, Math.round(running / MS_PER_CELL[level]));
				const phase = (((ms - toBeat) / beat) % 1 + 1) % 1;
				return { at: now + ms, cells, teased: teased[i], onBeat: phase < 0.02 || phase > 0.98, launch };
			});
		},
		stop: (reel: number) => stops[reel],
		/**
		 * The engine's options for one reel once it is planned.
		 * @param sinkMs the heavy reel is heard at the bottom of its dip, this long after its strip has arrived
		 */
		options(reel: number, level: SpinLevel, sinkMs = 0) {
			const plan = stops[reel];
			return {
				reelStopSchedule: { firstMs: (plan?.cells ?? WINDOW_CELLS) * MS_PER_CELL[level], gapMs: 0, anticipated: true, landAt: plan && plan.at - AIM_MS - sinkMs },
				reelLaunch: plan?.launch,
			};
		},
	};
};
