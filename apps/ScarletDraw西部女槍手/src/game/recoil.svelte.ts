/**
 * What a blow does to the picture (2027-01-02). The scene used to stand like a wall: guns went off, stamps fell, plaques
 * landed and nothing gave. jolt() is one hit: the whole game is pushed `power` pixels the way the hit went and springs back
 * inside a third of a second (Game.svelte, the town a little less than the board so the two come apart), and the things
 * that hang in the town answer it in their own time (WestScene: lanterns, doors, banner, dust).
 *
 * Powers: a reel .8, the last one 1.8, a pistol 2.4, a rifle 3.6, a nail 1.2, a stamp 5, the last stamp 9, a plaque 12.
 * Half as strong in turbo, nothing at all with reduced motion.
 */
import { stateBet } from 'state-shared';

type Jolt = { at: number; x: number; y: number };
const SPRING_MS = 62;
const LIFE_MS = 420;
const MAX = 14;
let jolts: Jolt[] = [];
let raf = 0;

export const recoil = $state({ x: 0, y: 0 });
/** the last blows, for what hangs in the scene and for her (castMotion.ts): `at` performance.now(), `power` as given, `down` 0..1 how much of it goes into the ground */
export const shocks: { at: number; power: number; down: number }[] = [];

const calm = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;

const tick = () => {
	const now = performance.now();
	jolts = jolts.filter((j) => now - j.at < LIFE_MS);
	let x = 0, y = 0;
	for (const j of jolts) {
		const t = now - j.at;
		if (t < 0) continue;
		// out in one frame, back through the middle once, then still
		const s = Math.cos(t / (SPRING_MS * 0.72)) * Math.exp(-t / SPRING_MS);
		x += j.x * s;
		y += j.y * s;
	}
	recoil.x = Math.max(-MAX, Math.min(MAX, x));
	recoil.y = Math.max(-MAX, Math.min(MAX, y));
	raf = jolts.length ? requestAnimationFrame(tick) : 0;
	if (!raf) recoil.x = recoil.y = 0;
};

/** a hit of `power` pixels travelling along (x, y), at `at` (now, or a moment to come) */
export const jolt = (power: number, x = 0, y = 1, at = performance.now()) => {
	if (calm()) return;
	const size = Math.hypot(x, y) || 1, k = (stateBet.isTurbo ? 0.5 : 1) * power;
	jolts.push({ at, x: (x / size) * k, y: (y / size) * k });
	if (power >= 2) {
		shocks.push({ at, power, down: Math.max(0, y / size) });
		if (shocks.length > 12) shocks.shift();
	}
	if (!raf) raf = requestAnimationFrame(tick);
};
