/**
 * Reel FX v1's spin breath (wp/tools/reel-fx-v1), as on Spray Monkey (2026-12-12, user: give Fang the same reel
 * effect): at the press, the board group breathes ×1.006, the frame flashes, the columns light (FangMoonSweep) and
 * the camera pushes in toward the board centre. actor.onNewGameStart calls triggerSpinBreath(); the components read
 * spinBreathElapsed() / cameraPushScale().
 */
import { ignition } from './garageMotion.svelte';
import { anchorToPivot } from 'pixi-svelte';
import { stateBet } from 'state-shared';
import { REEL_FX_V1_ON } from './constants';
import { stateLayoutDerived } from './stateLayout';
import { stateGameDerived } from './stateGame.svelte';

const DURATION_MS = 900;

export const spinBreath = $state({ at: -1e9, now: 0, rate: 1 });
let raf = 0;

export function triggerSpinBreath() {
	ignition();
	if (!REEL_FX_V1_ON || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
	spinBreath.at = performance.now();
	// Match the rate captured by the starter sound, even if the player
	// changes turbo during the launch.
	spinBreath.rate = stateBet.isTurbo ? 1.28 : 1;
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
	const e = (spinBreath.now - spinBreath.at)*spinBreath.rate;
	return e >= 0 && e < DURATION_MS ? e : Infinity;
};

// The ignition rev peaks as the board reaches the end of the push.
const PUSH_IN_MS = 228;
const PUSH_HOLD_MS = 46;
const PUSH_OUT_MS = 616;
const PUSH_AMP = .162;
const PUSH_AMP_TURBO = .111;

export const cameraPushScale = () => {
	const e = spinBreathElapsed();
	if (!Number.isFinite(e)) return 1;
	const amp = spinBreath.rate > 1 ? PUSH_AMP_TURBO : PUSH_AMP;
	let k = 0;
	if (e < PUSH_IN_MS) k = .5 - .5 * Math.cos(Math.PI * e / PUSH_IN_MS);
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
		y: main.y + (board.y - pivot.y - board.height * board.scale * .14) * main.scale,
	};
};
