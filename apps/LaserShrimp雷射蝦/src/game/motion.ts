import samples from './symbol-hit.generated.json';
import { SYMBOL_ART } from './constants';
import type { SymbolName } from './types';

export type Pose = { x: number; y: number; sx: number; sy: number; rotation: number };
type Clip = { duration: number; frames: number[][]; contact?: number; seat?: number };
type Material = Clip & { apex: number; landing: number; settle: Clip; signal: Clip };

export const restPose: Pose = { x: 0, y: 0, sx: 1, sy: 1, rotation: 0 };
export const materialOf = (name: SymbolName): Material => samples[SYMBOL_ART[name]];
export const wildConversion: Clip = samples.wild.convert;
export const clamp01 = (n: number) => Math.min(1, Math.max(0, n));
export const ease = (n: number) => { const p = clamp01(n); return p * p * (3 - 2 * p); };
export const lerp = (a: number, b: number, p: number) => a + (b - a) * p;
export const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export function samplePose(clip: Clip, age: number, footprint: number, strength = 1, direction = 1): Pose {
	const index = clamp01(age / clip.duration) * (clip.frames.length - 1);
	const a = clip.frames[Math.floor(index)];
	const b = clip.frames[Math.ceil(index)];
	const at = (i: number) => lerp(a[i], b[i], index % 1);
	return {
		x: at(0) * footprint * .01 * direction * strength,
		y: at(1) * footprint * .01 * strength,
		sx: 1 + (at(2) - 1) * strength,
		sy: 1 + (at(3) - 1) * strength,
		rotation: at(4) * Math.PI / 180 * (direction < -.18 ? -1 : 1) * strength,
	};
}

// If a frame is late, present each beat in order instead of skipping over it.
export function playMotion(duration: number, draw: (age: number) => void, active = () => true) {
	return new Promise<void>((resolve, reject) => {
		let prior: number | undefined;
		let elapsed = 0;
		const tick = (now: number) => {
			if (!active()) return resolve();
			elapsed = Math.min(duration, elapsed + Math.min(42, now - (prior ?? now)));
			prior = now;
			try { draw(elapsed); } catch (error) { reject(error); return; }
			if (elapsed < duration) requestAnimationFrame(tick);
			else resolve();
		};
		requestAnimationFrame(tick);
	});
}
