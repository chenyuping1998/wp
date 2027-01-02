import { GUARD_ACTS } from './guardCels';
const fallHolds = [3, 3, 3, 4, 3, 3, 3, 3, 2, 2, 2, 2, 5, 3, 6];
const fall = 260;
export const BREACH = {
	fall,
	thud: fall + Math.round((fallHolds.slice(0, 12).reduce((a, b) => a + b, 0) * 1000) / 60),
	open: 1090,
	flare: 1390,
	cover: 2020,
	clear: 2130,
	end: 2540,
	turbo: 1.55,
};

/** One projection for the plate, the door leaves, the guard and the full-screen light.
 * The top of the portrait plate slides up on short screens. The floor stays put. */
export function sceneFit(canvas: { width: number; height: number }, frame: { right: number; top: number }) {
	const portrait = canvas.height > canvas.width;
	const w = portrait ? 292 : 512;
	const h = portrait ? 512 : 300;
	const sy = Math.max(canvas.width / w, canvas.height / h);
	const sx = Math.min(sy, canvas.width / (portrait ? 260 : 480));
	const x = Math.round(Math.min((canvas.width - w * sx) / 2, canvas.width - (portrait ? 269 : 499) * sx));
	const y = Math.round((canvas.height - h * sy) / 2);
	const shift = portrait ? Math.min(0, Math.floor((frame.top - y) / sy) - 182) : 0;
	const door = portrait ? { x: 222, y: 71, half: 48, bottom: 176 } : { x: 448, y: 86, half: 54, bottom: 233 };
	const guardX = portrait ? 226 : Math.round(Math.min(463, Math.max(450, (frame.right - x) / sx + 47)));
	const foot = door.bottom + (portrait ? 0 : 4);
	return { x, y, sx, sy, shift, door, guardX, foot, portrait };
}

// All eight poses share one mount. Keep the 64 x 56 sheet below the visible
// top of the centre-cropped lobby, even when the player resizes mid-pan.
export function lobbyCameraPlacement(
	fit: ReturnType<typeof sceneFit>,
	frameLeft: number,
	logo: { x: number; y: number; width: number; height: number } | null,
) {
	const { sx, sy } = fit;
	// clear of the window's top edge, with a strip of wall over it
	const y = Math.max(28, Math.ceil(9 - fit.y / sy)) + 9;
	const right = Math.floor((frameLeft - 6 - fit.x) / sx);
	const x = logo ? Math.max(52, Math.ceil((logo.x + logo.width / 2 + 6 - fit.x) / sx)) : 52;
	// Short windows need the space over the character's head. On taller
	// layouts with a narrow side column the mount can sit below the logo.
	if (logo && right - x < 64 && (fit.y >= 0 || right - x < 32)) {
		return { x: 52, y: Math.max(y, Math.ceil((logo.y + logo.height / 2 + 8 - fit.y) / sy)), scale: 1 };
	}
	return { x, y, scale: Math.max(0, Math.min(1, (right - x) / 64)) };
}

/** the guard's expression act `name`, `t` s in: its drawing, or undefined once it is over */
function expression(name: keyof typeof GUARD_ACTS, t: number) {
	const { first, holds } = GUARD_ACTS[name];
	let left = Math.floor(t * 20 + 1e-6);
	for (let i = 0; i < holds.length; i++) if ((left -= holds[i]) < 0) return first + i;
	return undefined;
}
const PASTIMES = ['whistle', 'suspect', 'yawn', 'proud', 'doze'] as const;
/** s of quiet before each pastime, and from one to the next */
const QUIET = 3.5, TURN = 6.5;

// Follow visible reel motion only. Never use the pending payout or future symbols. What he makes of a win, a tease that
// came to nothing and the open vaults comes with the crew's own cue, after the board has shown it.
export function makeGuardReaction() {
	let start = -Infinity, stopped = -Infinity, startled = -Infinity, aim = -Infinity;
	let running = false, lastSeq = -1, tease = false, pastime = 0, turn = -1, caught = false;
	let mood: { name: 'angry' | 'panic' | 'relief'; at: number } | undefined;
	return (t: number, moving: number, near: boolean, cue: { kind: string; seq: number }, release = t) => {
		const action = cue.seq !== lastSeq ? cue.kind : '';
		lastSeq = cue.seq;
		if (moving && !running) {
			start = t;
			tease = false;
			mood = undefined;
			// the reels catch him at it
			caught = turn >= 0 && expression(PASTIMES[pastime % PASTIMES.length], quietFor(t) - QUIET - turn * TURN) !== undefined;
			startled = -Infinity;
		}
		if (moving && near && !tease) {
			tease = true;
			startled = t;
		}
		if (!moving && running) stopped = t;
		running = !!moving;
		if (action === 'key' || action === 'collect') {
			aim = t;
			startled = Math.max(t, release);
			mood = { name: action === 'key' ? 'panic' : 'angry', at: startled + 0.48 };
		}
		if (action === 'winBig') mood = { name: 'panic', at: t };
		if (action === 'sigh') mood = { name: 'relief', at: t };
		const shock = t - startled;
		if (shock < 0) {
			// He follows the raised tool, then recoils as it fires.
			return 20 + Math.min(11, Math.floor((1 + shock / Math.max(0.01, startled - aim)) * 12));
		}
		if (shock < 0.48) return 32 + Math.min(4, Math.floor(shock / 0.072));
		if (running) {
			if (tease) return 34 + Math.round(1 + Math.sin(shock * 8));
			if (caught && t - start < 0.3) return GUARD_ACTS.doze.first + 8 + Math.min(1, Math.floor((t - start) / 0.15));
			const lean = Math.floor((t - start) / 0.045);
			if (lean < 8) return 20 + lean;
			// With the last two reels in motion he squints at the far end.
			return (moving <= 2 ? 28 : 24) + Math.round(1.5 + 1.5 * Math.cos((t - start - 0.36) * 7));
		}
		if (mood) {
			const face = t >= mood.at ? expression(mood.name, t - mood.at) : undefined;
			if (face !== undefined) return face;
			if (t >= mood.at) {
				stopped = Math.max(stopped, t - 0.48);
				mood = undefined;
			}
		}
		const rest = quietFor(t);
		if (rest < 0.48) return [37,38,38,39,39,20][Math.floor(rest / 0.08)];
		// left alone he finds something to do, then goes back to his rounds
		if (rest < QUIET) {
			turn = -1;
			return undefined;
		}
		const now = Math.floor((rest - QUIET) / TURN);
		if (now !== turn) {
			turn = now;
			pastime++;
		}
		return expression(PASTIMES[pastime % PASTIMES.length], rest - QUIET - turn * TURN);
	};
	function quietFor(t: number) {
		return t - Math.max(stopped, startled + 0.48, 0);
	}
}
export type SceneFit = ReturnType<typeof sceneFit>;

export function guardFrame(t: number, ms: number) {
	if (ms < 0) {
		const scan = t % 5.6;
		if (scan > 1.4 && scan < 2.6) return 2 + Math.min(2, Math.floor(Math.min(scan - 1.4, 2.6 - scan) * 9));
		return t % 3.1 < 0.13 ? 1 : Math.floor(t * 1.4) % 2 ? 2 : 0;
	}
	if (ms < BREACH.fall) return 4;
	let f = (ms - BREACH.fall) * 0.06;
	let i = 0;
	while (i < fallHolds.length - 1 && f >= fallHolds[i]) f -= fallHolds[i++];
	return 5 + i;
}
