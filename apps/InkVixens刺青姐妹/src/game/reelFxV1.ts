/**
 * 轉輪效果第一版（Reel FX v1）——照 Pupool Play《Silver Ricochet》
 * 規格與量測：E:\stake\archive\research\silver-ricochet\轉輪與按鈕節奏.md
 *
 * 用法：複製到該款 src/game/reelFxV1.ts，見同資料夾 README.md。
 * 共用轉輪（utils-slots createReelForSpinning）已支援 reelStartRamp /
 * reelStopSchedule / reelLandOvershoot 三個選用參數；這個檔只負責算數值，
 * 以及 spin 鈕、小方鈕、spinBreath 的動作曲線（各款自己接到自己的元件上）。
 */
import type { Container } from 'pixi.js';

// ─── 轉輪 ────────────────────────────────────────────────────────────────

/** 一般／Turbo1／Turbo2 的時間倍率（停輪表、加速時間都乘它） */
export const REEL_FX_V1_TIME_SCALE = [1, 0.5, 0.32] as const;
/** 全速：每格幾 ms（一般 34、Turbo 20） */
export const REEL_FX_V1_MS_PER_CELL = [34, 20, 20] as const;

export const REEL_FX_V1 = {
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

// 2026-12-19（使用者：轉輪快停時最上排像跳圖）：全速直接剎車會衝過頭約 1.26 格，
// 上面那格會整個跑進最上排再被拉回去，看起來像換圖。改成落地前 approachMs 先線性
// 減速到 25% 速度（總時間不變，對拍的停輪時間不動），再衝出約 0.27 格回位。
// 一般速度 outMs 170→140。
const LAND_TIMING = [
	[140, REEL_FX_V1.overshootReturnMs, 130],
	[60, 112, 65],
	[46, 78, 42],
] as const;
const APPROACH_SPEED_RATIO = 0.25;

export function reelLandOptions(level: 0 | 1 | 2) {
	const [outMs, returnMs, approachMs] = LAND_TIMING[level];
	return { size: REEL_FX_V1.overshootSize, outMs, returnMs, approachMs, approachSpeedRatio: APPROACH_SPEED_RATIO };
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
 *   export const SPIN_OPTIONS_DEFAULT = { ...SPIN_OPTIONS_SHARED, ...reelFxV1SpinOptions(SYMBOL_SIZE, 0) };
 *   export const SPIN_OPTIONS_FAST    = { ...SPIN_OPTIONS_SHARED, ...reelFxV1SpinOptions(SYMBOL_SIZE, 1) };
 */
export function reelFxV1SpinOptions(symbolHeight: number, level: 0 | 1 | 2 = 0) {
	const scale = REEL_FX_V1_TIME_SCALE[level];
	const speed = symbolHeight / REEL_FX_V1_MS_PER_CELL[level]; // px / ms
	return {
		reelPreSpinSpeed: speed,
		reelSpinSpeed: speed,
		reelSpinSpeedBeforeBounce: speed,
		reelSpinDelay: level === 0 ? REEL_FX_V1.startStaggerMs : 0,
		reelStaggerInTurbo: true, // 對方 Turbo 也是一軸一軸停，只是間隔減半
		reelBounceSizeMulti: 0, // 由 reelLandOvershoot 接手
		reelBounceBackSpeed: 1,
		reelStartRamp: { durationMs: REEL_FX_V1.accelMs * scale, back: REEL_FX_V1.accelBack },
		reelStopSchedule: {
			firstMs: REEL_FX_V1.stopFirstMs * scale,
			gapMs: REEL_FX_V1.stopGapMs * scale,
		},
		reelLandOvershoot: reelLandOptions(level),
	};
}

// ─── Spin 鈕 ──────────────────────────────────────────────────────────────

/** 按住時底座＋箭頭一起往下（px，對方 158px 寬的按鈕）；瞬間到位、沒有縮放 */
export const SPIN_BUTTON_PRESS_Y = 3;
/** spin ↔ stop 圖示變形 */
export const SPIN_ICON_MORPH_MS = 340;
/**
 * 圖示變形：mix 0→1（easeOutCubic）。
 * 舊圖示 rotation = mix·π、scale = 1-0.7·mix、alpha = 1-mix
 * 新圖示 rotation = (mix-1)·π/2、scale = 0.3+0.7·mix、alpha = mix
 */
export function spinIconMorph(elapsedMs: number) {
	const u = Math.min(1, Math.max(0, elapsedMs / SPIN_ICON_MORPH_MS));
	const mix = 1 - (1 - u) ** 3;
	return {
		out: { rotation: mix * Math.PI, scale: 1 - mix * 0.7, alpha: 1 - mix },
		in: { rotation: ((mix - 1) * Math.PI) / 2, scale: 0.3 + mix * 0.7, alpha: mix },
	};
}

// ─── 小方鈕（± 下注、Turbo、自動、選單、買入）─────────────────────────────

/**
 * 按下 0.9（55ms、easeOutCubic）、放開回 1（155ms、帶 5% 過衝），
 * 同時往下沉 (1-scale)·sinkPx。每次 down 狀態改變時呼叫，同狀態重複呼叫會忽略。
 * sinkPx：對方按鈕約 60px 高時是 28；換算成該款按鈕高度 × 0.47。
 */
export function pressMotion(target: Container, down: boolean, sinkPx = 28) {
	const t = target as Container & { _fxPressDown?: boolean; _fxPressToken?: number };
	if (t._fxPressDown === down) return;
	t._fxPressDown = down;
	const token = (t._fxPressToken = (t._fxPressToken ?? 0) + 1);
	const start = performance.now();
	const from = t.scale.x;
	const to = down ? 0.9 : 1;
	const duration = down ? 55 : 155;
	const tick = () => {
		if (t.destroyed || t._fxPressToken !== token) return;
		const k = Math.min(1, (performance.now() - start) / duration);
		const u = down ? 1 - (1 - k) ** 3 : 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2;
		const scale = from + (to - from) * u;
		t.scale.set(scale);
		t.pivot.y = -(1 - scale) * sinkPx;
		if (k < 1) requestAnimationFrame(tick);
	};
	requestAnimationFrame(tick);
}

/**
 * 同一條曲線的純函式版（給用狀態驅動 scale 的 Svelte 元件）。
 * from：開始時的 scale；down：按下或放開；elapsedMs：從狀態改變起的毫秒。
 * 下沉量 = (1 - scale) × sinkPx。
 */
export function pressScaleAt(from: number, down: boolean, elapsedMs: number) {
	const to = down ? 0.9 : 1;
	const k = Math.min(1, Math.max(0, elapsedMs / (down ? 55 : 155)));
	const u = down ? 1 - (1 - k) ** 3 : 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2;
	return from + (to - from) * u;
}
export const PRESS_MOTION_MS = { down: 55, up: 155 } as const;

// ─── spinBreath：按下 spin 那一刻，下面四個同時開始 ───────────────────────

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
export const COLUMN_SWEEP = {
	alpha: 0.72,
	widthCells: 1.2,
	heightCells: 4.6,
	fadeInMs: 170,
	// 5 軸：中間先亮、往兩邊擴散。其他軸數用 columnSweepTiming 算
	startMs: [133, 67, 0, 33, 167],
	endMs: [720, 653, 553, 620, 720],
} as const;

/** 非 5 軸的盤面：依離中心的距離插值出開始／結束時間 */
export function columnSweepTiming(reelCount: number) {
	if (reelCount === 5)
		return { startMs: [...COLUMN_SWEEP.startMs], endMs: [...COLUMN_SWEEP.endMs] };
	const mid = (reelCount - 1) / 2;
	const startMs: number[] = [];
	const endMs: number[] = [];
	for (let i = 0; i < reelCount; i++) {
		const d = mid === 0 ? 0 : Math.abs(i - mid) / mid; // 0 中間 … 1 兩端
		const left = i < mid;
		startMs.push(Math.round(left ? 33 + d * 100 : d * 167)); // 對方左側略早
		endMs.push(Math.round(553 + d * 167));
	}
	return { startMs, endMs };
}

/** 第 col 欄光柱的 alpha（已乘 COLUMN_SWEEP.alpha） */
export function columnSweepAlpha(col: number, elapsedMs: number, reelCount = 5) {
	const { startMs, endMs } = columnSweepTiming(reelCount);
	const s = startMs[col],
		e = endMs[col],
		peakAt = s + COLUMN_SWEEP.fadeInMs;
	if (elapsedMs <= s || elapsedMs >= e) return 0;
	const k = elapsedMs < peakAt ? smooth((elapsedMs - s) / COLUMN_SWEEP.fadeInMs) : smooth(1 - (elapsedMs - peakAt) / (e - peakAt));
	return k * COLUMN_SWEEP.alpha;
}
