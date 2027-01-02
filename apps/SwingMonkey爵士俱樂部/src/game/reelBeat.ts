/**
 * The reels land in the band's time (2026-12-26, 「轉輪的節奏也加強」).
 *
 * Reel FX v1 let them go every 235 ms after the result, wherever the tune was. Now the whole row is planned the moment
 * the result is in, as the drummer would play it: a run of swung eighths, long-short-long-short, that always closes on a
 * beat with the heavy fifth reel. When that close would keep the player waiting, the same row is played as triplets
 * instead, one beat earlier. Turbo rolls it in sixteenths, super turbo in sixteenth triplets or faster. A teased reel
 * takes two beats, the last of them four.
 *
 * The plan gives each strip a whole number of cells and an appointment (utils-slots reelStopSchedule.landAt). The
 * picture is aimed AIM_MS ahead because a tween ends on the first frame after its time; the stop's sound is scheduled
 * on the beat itself (Sound.svelte soundReelStop). design/check_reel_beat.mjs runs planRow over every phase of the beat.
 */
export type SpinLevel = 0 | 1 | 2;

/** full speed, ms per cell (Reel FX v1) */
export const MS_PER_CELL = [34, 20, 20] as const;
/** the soonest the first reel may land after the result: reels already running / standing still */
export const LEAD_RUNNING = [200, 124, 84] as const;
export const LEAD_REST = [330, 190, 130] as const;
/** a normal row that would close later than this after the result is played as triplets */
export const LATEST_SWUNG_MS = 1434;
/** beats a teased reel keeps the player waiting: any but the last / the last */
export const TEASE_BEATS = [[2, 4], [1, 2], [1, 2]] as const;
export const AIM_MS = 13;
/** cells of the window: a strip slides at least its own length */
const REEL_CELLS = 6;
const LAUNCH = { ms: [200, 96, 56], back: 1.6 } as const;
const LAUNCH_AREA = (LAUNCH.back + 1) / 4 - LAUNCH.back / 3;

/** where the reels before the closing one fall, in beats back from it */
const run = (gap: number) => (back: number) => back * gap;
const swung = (swing: number) => (back: number) => Math.ceil(back / 2) * (1 - swing) + Math.floor(back / 2) * swing;

/**
 * When each reel lands, in ms after now. Pure arithmetic.
 * @param toBeat ms from now to the next beat
 */
export const planRow = ({ teased, level, feature = false, beat, swing, toBeat, lead }: { teased: boolean[]; level: SpinLevel; feature?: boolean; beat: number; swing: number; toBeat: number; lead: number }): number[] => {
	const first = teased.indexOf(true);
	const plain = first < 0 ? teased.length : first;
	const back = Math.max(0, plain - 1);
	/** the first point at or after `ms` that lies on a beat, or on the swung eighth where `half` allows it */
	const close = (ms: number, half: boolean) => {
		const base = toBeat + Math.ceil((ms - toBeat) / beat - 1e-6) * beat;
		const off = base - beat + swing * beat;
		return half && off >= ms - 1e-6 ? off : base;
	};
	// the free game stays a spin to watch in turbo too: its rolls are a step slower
	const tries = level === 0 ? [swung(swing), run(1 / 3)] : (feature ? [[1 / 3, 1 / 4], [1 / 4, 1 / 6]] : [[1 / 4, 1 / 6], [1 / 6, 1 / 8]])[level - 1].map(run);
	const ends = tries.map((shape) => close(lead + shape(back) * beat, level > 0 && first < 0));
	const pick = level === 0 ? (ends[0] <= LATEST_SWUNG_MS * (beat / 468.75) || ends[1] >= ends[0] ? 0 : 1) : ends[1] < ends[0] ? 1 : 0;
	const out: number[] = [];
	let at = 0;
	teased.forEach((isTeased, i) => {
		if (i < plain) at = ends[pick] - tries[pick](back - i) * beat;
		// a reel after a teased one is teased too, or follows it at the plain eighth
		else at += (isTeased ? TEASE_BEATS[level][teased.lastIndexOf(true) === i ? 1 : 0] : 1 / 2) * beat;
		out.push(at);
	});
	return out;
};

export type Stop = { at: number; cells: number; teased: boolean; onBeat: boolean; launch?: { ms: number; delayMs: number; back: number } };

type Tempo = { beatMs: () => number; swing: () => number; toBeat: () => number };

export const createReelBeat = (cellSize: number, reels: number, tempo: Tempo) => {
	let stops: (Stop | undefined)[] = [];
	let anticipation: number[] = [];
	return {
		/** the coming result's tease (bookEventHandlerMap reveal): reel 1 has to know how the row ends */
		announce: (next: number[]) => (anticipation = next),
		clear: () => (stops = []),
		plan({ level, fromRest, feature }: { level: SpinLevel; fromRest: boolean; feature: boolean }) {
			const now = performance.now(), beat = tempo.beatMs();
			const teased = Array.from({ length: reels }, (_, i) => (anticipation[i] ?? 0) > 0);
			const toBeat = tempo.toBeat();
			const row = planRow({ teased, level, feature, beat, swing: tempo.swing(), toBeat, lead: (fromRest ? LEAD_REST : LEAD_RUNNING)[level] + AIM_MS });
			let cells = REEL_CELLS;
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
			const speed = cellSize / MS_PER_CELL[level];
			return {
				reelPreSpinSpeed: speed,
				reelSpinSpeed: speed,
				reelSpinSpeedBeforeBounce: speed,
				reelStaggerInTurbo: true,
				reelStopSchedule: { firstMs: (plan?.cells ?? REEL_CELLS) * MS_PER_CELL[level], gapMs: 0, anticipated: true, landAt: plan && plan.at - AIM_MS - sinkMs },
				reelLaunch: plan?.launch,
			};
		},
	};
};
