import { CAST_RELEASE_MS } from './bloomBoard.svelte';
import type { HostessId } from './hostessPlay.svelte';

export const FEATURE_ENTRY = {
	scarlett: { bloom: 150, line: 235, release: CAST_RELEASE_MS, impact: 855, cover: 1125, reveal: 1230, end: 1990 },
	delilah: { bloom: 145, line: 205, release: CAST_RELEASE_MS, impact: 860, cover: 1130, reveal: 1235, end: 1995 },
} as const satisfies Record<HostessId, {
	bloom: number;
	line: number;
	release: number;
	impact: number;
	cover: number;
	reveal: number;
	end: number;
}>;

export const FEATURE_EXIT = {
	scarlett: { bloom: 70, line: 155, release: 310, impact: 610, cover: 790, reveal: 880, end: 1870 },
	delilah: { bloom: 60, line: 140, release: 320, impact: 655, cover: 825, reveal: 915, end: 1905 },
} as const;

/** when her first bullet of the entry is to leave the barrel (performance.now()): set by freeSpinTrigger, on a beat */
export const entryCue = { releaseAt: 0 };

export const entryEase = (t: number) => {
	const p = Math.max(0, Math.min(1, t));
	return p * p * (3 - 2 * p);
};

type Point = { x: number; y: number };

// Tangent and normal keep the elongated textures aligned with a curved cast.
export function spellArc(from: Point, to: Point, progress: number, lift: number, curl: number) {
	const t = Math.max(0, Math.min(1, progress));
	const dx = to.x - from.x;
	const dy = to.y - from.y;
	const angle = Math.atan2(dy - Math.cos(Math.PI * t) * Math.PI * lift,
		dx + Math.cos(Math.PI * t * 2) * Math.PI * 2 * curl);
	return {
		x: from.x + dx * t + Math.sin(Math.PI * t * 2) * curl,
		y: from.y + dy * t - Math.sin(Math.PI * t) * lift,
		angle,
	};
}
