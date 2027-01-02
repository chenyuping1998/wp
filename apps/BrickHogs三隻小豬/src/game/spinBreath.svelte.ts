/**
 * Reel FX v1's spin breath (wp/tools/reel-fx-v1): at the press, the board group breathes ×1.006, the frame flashes, the columns light (TorchSweep) and
 * the camera pushes in toward the board centre. actor.onNewGameStart calls triggerSpinBreath(); the components read
 * spinBreathElapsed() / cameraPushScale().
 */
import { anchorToPivot } from 'pixi-svelte';
import { stateBet } from 'state-shared';
import { stateLayoutDerived } from './stateLayout';
import { stateGameDerived } from './stateGame.svelte';

const DURATION_MS = 960;

export const spinBreath = $state({ at: -1e9, now: 0 });
let raf = 0;

export function triggerSpinBreath() {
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

// the camera push. 2027-01-01 (user: bigger): 9% in over 200 ms, held while the strips are pulled up (they turn at
// 295 ms), out as they run; Turbo 5.5% on a shorter curve. It was 6% and never seen on a desktop window: Game.svelte's
// limit kept the whole frame inside the screen, and the frame stands at its edge.
const PUSH = {
	normal: { amp: 0.09, in: 200, hold: 130, out: 620 },
	turbo: { amp: 0.055, in: 110, hold: 50, out: 380 },
} as const;

export const cameraPushScale = () => {
	const e = spinBreathElapsed();
	if (!Number.isFinite(e)) return 1;
	const { amp, in: pushIn, hold, out } = stateBet.isTurbo ? PUSH.turbo : PUSH.normal;
	let k = 0;
	if (e < pushIn) k = 1 - (1 - e / pushIn) ** 3;
	else if (e < pushIn + hold) k = 1;
	else {
		const t = Math.min(1, (e - pushIn - hold) / out);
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
