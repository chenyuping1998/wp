/**
 * THE CAST (2026-11-15): the gorilla charges the Pulse Bomb himself. Energy gathers round him and streams off his
 * hand into the bomb, arriving on the blast's charge beat. Made of the blast's OWN look so it reads as the same
 * energy: the procedural blast smoke (createBlastSmoke), the glow sprite, and the rung palette (blastLook).
 * Mascot draws the aura round him; ReelBlast draws the stream across the board (the mascot's layer is under it).
 */
import type { Texture } from 'pixi.js';
import { createBlastSmoke } from './blastTextures';
import { CHARGE_MS } from './blastTimeline';

let smoke: Texture | null = null;
export const castSmoke = () => (smoke ??= createBlastSmoke() as unknown as Texture);

/** ms from the reelBlast: the aura gathers, converges on the hand, and the stream lands on the charge beat */
export const CAST = { gather: 230, converge: 290, launch: 300, arrive: CHARGE_MS, fade: 260 };

export const castEase = (u: number) => { const a = Math.max(0, Math.min(1, u)); return a * a * (3 - 2 * a); };

/** Orbiters round him (skeleton units, y up, feet at 0) at `t` ms; z > 0 is in front of him. */
export const castAura = (t: number, hand: { x: number; y: number }) => {
	const out: { x: number; y: number; z: number; size: number; alpha: number; rot: number }[] = [];
	for (let i = 0; i < 9; i++) {
		const seed = (i * 0.618) % 1, th0 = seed * Math.PI * 2, w = (5.5 + 2.5 * ((i * 0.37) % 1)) * (i % 3 === 2 ? -1 : 1);
		const u = Math.max(0, t - i * 9) / 1000;
		const grow = castEase((u * 1000) / CAST.gather);
		const th = th0 + w * u;
		let x = 150 * (1 - grow) + (40 + 190 * grow) * Math.cos(th);
		let y = 420 + (120 + 70 * seed) * grow;
		let z = Math.sin(th);
		let alpha = castEase((u * 1000) / 90);
		const g = castEase((u * 1000 - CAST.gather) / (CAST.converge - CAST.gather));
		x += (hand.x - x) * g; y += (hand.y - y) * g; z = z * (1 - g) + g;
		if (u * 1000 > CAST.launch) alpha *= Math.max(0, 1 - (u * 1000 - CAST.launch) / 90);
		out.push({ x, y, z, size: (90 + 70 * grow) * (1 - 0.4 * g), alpha, rot: th0 + u * 3 });
	}
	return out;
};
