/**
 * Reel FX v1's spin breath (wp/tools/reel-fx-v1), as on Spray Monkey (2026-12-12, user: give Fang the same reel
 * effect): at the press, the board group breathes ×1.006, the frame flashes, the columns light (FangMoonSweep) and
 * the camera pushes in toward the board centre. actor.onNewGameStart calls triggerSpinBreath(); the components read
 * spinBreathElapsed() / cameraPushScale().
 */
import { anchorToPivot } from 'pixi-svelte';
import { stateBet } from 'state-shared';
import { REEL_FX_V1_ON } from './constants';
import { stateLayoutDerived } from './stateLayout';
import { stateGameDerived } from './stateGame.svelte';

const DURATION_MS = 900;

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

/** ms since the press; Infinity once every curve is back at rest */
export const spinBreathElapsed = () => {
	const e = spinBreath.now - spinBreath.at;
	return e >= 0 && e < DURATION_MS ? e : Infinity;
};

// the camera push (Spray Monkey's, 12-11): was 3.5% in over 120 ms, a 60 ms hold, 480 ms back; turbo 2%.
// 2026-12-19 (user: the push after spin should be stronger): 6% in over 130 ms, held 110 ms, 600 ms back; turbo 3.5%.
// 130 + 110 + 600 = 840 ms, inside DURATION_MS.
const PUSH_IN_MS = 130;
const PUSH_HOLD_MS = 110;
const PUSH_OUT_MS = 600;
const PUSH_AMP = 0.06;
const PUSH_AMP_TURBO = 0.035;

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

/** the board centre in canvas coordinates (the push centre for layers hung on the stage) */
export const boardCentreOnCanvas = () => {
	const main = stateLayoutDerived.mainLayout();
	const board = stateGameDerived.boardLayout();
	const pivot = anchorToPivot({ anchor: main.anchor, sizes: { width: main.width, height: main.height } });
	return {
		x: main.x + (board.x - pivot.x) * main.scale,
		y: main.y + (board.y - pivot.y) * main.scale,
	};
};
