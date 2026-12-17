/**
 * 轉輪效果 v1 的 spinBreath（wp/tools/reel-fx-v1）：按下 spin 那一刻，
 * 盤面群組呼吸 ×1.006、盤框閃一下、逐欄光柱從中間往兩邊亮起。
 * actor.onNewGameStart 呼叫 triggerSpinBreath()；元件讀 spinBreathElapsed()。
 */
import { anchorToPivot } from 'pixi-svelte';
import { stateBet } from 'state-shared';
import { REEL_FX_V1_ON } from './constants';
import { stateLayoutDerived } from './stateLayout';
import { stateGameDerived } from './stateGame.svelte';

const DURATION_MS = 760; // 最晚的光柱 720ms 結束

export const spinBreath = $state({ at: -1e9, now: 0 });
let raf = 0;

export function triggerSpinBreath() {
	if (!REEL_FX_V1_ON) return;
	spinBreath.at = performance.now();
	spinBreath.now = spinBreath.at;
	if (raf) return;
	const tick = () => {
		spinBreath.now = performance.now();
		raf = spinBreath.now - spinBreath.at < DURATION_MS ? requestAnimationFrame(tick) : 0;
	};
	raf = requestAnimationFrame(tick);
}

/** 距離按下 spin 幾毫秒；超過效果時間回傳 Infinity（各曲線都回到靜止值） */
export const spinBreathElapsed = () => {
	const e = spinBreath.now - spinBreath.at;
	return e >= 0 && e < DURATION_MS ? e : Infinity;
};

// ── 鏡頭推近（12-11 使用者加的，不是 Silver Ricochet 原有）────────────────────
// 按下 spin：畫面往盤面中心推近 3.5%（120ms easeOutCubic）、停 60ms、再用 480ms 緩緩拉回。
// Turbo 只推 2%，連轉時不會一直大幅抽動。套在背景、人物、盤框、所有盤面圖層
// （BoardContainer），UI、贏分牌、轉場不動。
const PUSH_IN_MS = 120;
const PUSH_HOLD_MS = 60;
const PUSH_OUT_MS = 480;
const PUSH_AMP = 0.035;
const PUSH_AMP_TURBO = 0.02;

/** 鏡頭倍率（1 = 不推） */
export const cameraPushScale = () => {
	const e = spinBreathElapsed();
	if (!Number.isFinite(e)) return 1;
	const amp = stateBet.isTurbo ? PUSH_AMP_TURBO : PUSH_AMP;
	let k = 0;
	if (e < PUSH_IN_MS) k = 1 - (1 - e / PUSH_IN_MS) ** 3;
	else if (e < PUSH_IN_MS + PUSH_HOLD_MS) k = 1;
	else {
		const t = Math.min(1, (e - PUSH_IN_MS - PUSH_HOLD_MS) / PUSH_OUT_MS);
		k = 1 - (1 - Math.cos(Math.PI * t)) / 2;
	}
	return 1 + amp * k;
};

/** 盤面中心在畫布座標的位置（給直接掛在 stage 上的背景、人物當推近中心） */
export const boardCentreOnCanvas = () => {
	const main = stateLayoutDerived.mainLayout();
	const board = stateGameDerived.boardLayout();
	const pivot = anchorToPivot({ anchor: main.anchor, sizes: { width: main.width, height: main.height } });
	return {
		x: main.x + (board.x - pivot.x) * main.scale,
		y: main.y + (board.y - pivot.y) * main.scale,
	};
};
