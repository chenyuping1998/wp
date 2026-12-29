export const SPRAY_REEL_FX_TIME_SCALE = [1, 0.5, 0.32] as const;
/** 全速：每格幾 ms（一般 34、Turbo 20） */
export const SPRAY_REEL_FX_MS_PER_CELL = [34, 20, 20] as const;

export const SPRAY_REEL_FX = {
	startStaggerMs: 70, // 各軸啟動錯開（只有一般速度）
	accelMs: 442, // 340 × 1.3，再乘 timeScale
	accelBack: 1.25, // back.in(1.25)：先往上回拉約 0.23 格
	stopFirstMs: 260, // 拿到結果後第一軸落地
	stopGapMs: 235, // 相鄰軸落地間隔
	overshootSize: 0.06, // 衝出後停在 +0.06 格（過程中會先衝到約 1.26 格）
	overshootOutMs: 170,
	overshootReturnMs: 300, // backOut 回位
	blurAtSpeedRatio: 0.3, // the pre-spin stays sharp below 30% of full speed
} as const;

const LAND_TIMING = [
	[SPRAY_REEL_FX.overshootOutMs, SPRAY_REEL_FX.overshootReturnMs],
	[60, 112],
	[46, 78],
] as const;

export function reelLandOptions(level: 0 | 1 | 2) {
	const [outMs, returnMs] = LAND_TIMING[level];
	return { size: SPRAY_REEL_FX.overshootSize, outMs, returnMs };
}

export function reelOvershootMotion(cell: number, speed: number, overshoot: { size: number; outMs: number }) {
	const end = cell * overshoot.size;
	const out = overshoot.outMs;
	const braking = 2 * (speed * out - end) / (out * out);
	const peakMs = speed / braking;
	const peakY = speed * peakMs / 2;
	return { end, peakMs, peakY, bufferRows: Math.ceil(peakY / cell) };
}

/**
 * 回傳要合併進該款 SPIN_OPTIONS_* 的欄位。
 * symbolHeight：該款盤面一格的高度（px，跟傳給 createReelForSpinning 的一樣）。
 * level：0 一般、1 Turbo、2 超級 Turbo。
 *
 *   export const SPIN_OPTIONS_DEFAULT = { ...SPIN_OPTIONS_SHARED, ...spraySpinOptions(SYMBOL_SIZE, 0) };
 *   export const SPIN_OPTIONS_FAST    = { ...SPIN_OPTIONS_SHARED, ...spraySpinOptions(SYMBOL_SIZE, 1) };
 */
export function spraySpinOptions(symbolHeight: number, level: 0 | 1 | 2 = 0) {
	const scale = SPRAY_REEL_FX_TIME_SCALE[level];
	const speed = symbolHeight / SPRAY_REEL_FX_MS_PER_CELL[level]; // px / ms
	return {
		reelPreSpinSpeed: speed,
		reelSpinSpeed: speed,
		reelSpinSpeedBeforeBounce: speed,
		reelSpinDelay: level === 0 ? SPRAY_REEL_FX.startStaggerMs : 0,
		reelStaggerInTurbo: true, // 對方 Turbo 也是一軸一軸停，只是間隔減半
		reelBounceSizeMulti: 0, // 由 reelLandOvershoot 接手
		reelBounceBackSpeed: 1,
		reelStartRamp: { durationMs: SPRAY_REEL_FX.accelMs * scale, back: SPRAY_REEL_FX.accelBack },
		reelStopSchedule: {
			firstMs: SPRAY_REEL_FX.stopFirstMs * scale,
			gapMs: SPRAY_REEL_FX.stopGapMs * scale,
		},
		reelLandOvershoot: reelLandOptions(level),
	};
}

const sineOut = (x: number) => Math.sin((x * Math.PI) / 2);
const smooth = (x: number) => x * x * (3 - 2 * x);

/** 整個遊戲畫面（amplitude 0.006）或 Logo（0.0346）的 scale；0→33ms 漲、33→300ms 退 */
export function breathScale(elapsedMs: number, amplitude = 0.006) {
	if (elapsedMs <= 0 || elapsedMs >= 300) return 1;
	const k =
		elapsedMs < 33.3 ? sineOut(elapsedMs / 33.3) : 1 - sineOut((elapsedMs - 33.3) / (300 - 33.3));
	return 1 + k * amplitude;
}
export const BREATH_AMPLITUDE = { stage: 0.006, logo: 0.0346 } as const;

/** 盤框閃光：盤框圖 add 疊白色，回傳 alpha（峰值 0.7） */
export function frameFlashAlpha(elapsedMs: number, peak = 0.7) {
	const rise = 50,
		hold = 67,
		fall = 283;
	if (elapsedMs <= 0) return 0;
	if (elapsedMs < rise) return (elapsedMs / rise) * peak;
	if (elapsedMs < rise + hold) return peak;
	const a = (elapsedMs - rise - hold) / fall;
	return a >= 1 ? 0 : (1 - a) ** 1.9 * peak;
}

/** 逐欄光柱：寬 1.2 格、高 4.6 格、add。顏色各款依主題換（對方是 #FFD460） */

export const spraySpinTier = (fast: boolean, tier: number): 0 | 1 | 2 => fast ? (tier === 2 ? 2 : 1) : 0;

export function sprayCameraScale(ms: number, turbo: boolean) {
	const k = ms < 120 ? easeOut(ms / 120)
		: ms < 180 ? 1 : (1 + Math.cos(Math.PI * Math.min(1, (ms - 180) / 480))) / 2;
	return 1 + (turbo ? 0.02 : 0.035) * k;
}
const easeOut = (t: number) => 1 - (1 - t) ** 3;

export function sprayColumnAlpha(column: number, count: number, ms: number) {
	const mid = (count - 1) / 2;
	const side = mid > 0 ? Math.abs(column - mid) / mid : 0;
	const delay = 145 * side - (column < mid ? 28 * side : 0);
	const end = 720 - 170 * side;
	if (ms <= delay || ms >= end) return 0;
	return 0.72 * smooth(Math.min(1, (ms - delay) / 170)) * smooth(Math.min(1, (end - ms) / 230));
}

type Motion = 'fake' | 'spinning' | 'bouncing' | 'stopped';

// Measure strip velocity, rebasing when the engine exchanges padding strips.
export function createSprayReelBlur(symbolSize: number) {
	let previous: { now: number; offset: number; key: unknown } | undefined;
	let amount = 0;
	return {
		sample({ now, offset, key, motion, fullSpeed = 0 }: { now: number; offset: number; key: unknown; motion: Motion; fullSpeed?: number }) {
			const last = previous;
			previous = { now, offset, key };
			if (motion === 'stopped') return (amount = 0);
			if (!last || last.key !== key) return amount;
			const dt = now - last.now;
			const travel = offset - last.offset;
			if (dt <= 0 || dt > 180 || Math.abs(travel) > Math.max(symbolSize * 1.5, fullSpeed * dt * 1.32)) return amount;
			const cellsPerMs = Math.abs(travel) / dt / symbolSize;
			let target: number;
			if (motion === 'fake') {
				const onset = SPRAY_REEL_FX.blurAtSpeedRatio;
				const speedRatio = fullSpeed > 0 ? travel / dt / fullSpeed : 0;
				const u = Math.max(0, Math.min(1, (speedRatio - onset) / (1 - onset)));
				target = symbolSize * 0.075 * u * u * (3 - 2 * u);
			} else if (motion === 'bouncing') {
				target = Math.min(symbolSize * 0.018, symbolSize * cellsPerMs * 2.1);
			} else {
				target = symbolSize * Math.min(0.14, cellsPerMs * 5.04);
			}
			// The filter falls away before the strike and stays off on the stopped reel.
			const response = motion === 'bouncing' ? 12 : target < amount ? 24 : motion === 'fake' ? 28 : 45;
			amount += (target - amount) * (1 - Math.exp(-dt / response));
			return amount;
		},
	};
}
