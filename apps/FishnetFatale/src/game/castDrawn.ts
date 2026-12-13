/**
 * Hand-drawn acts for the cast (SPEC 6.2, method A; ported from Ahoy Sweetheart's castDrawn.ts, 2026-12-13).
 *
 * The idle is the Spine rig. Every other clip the game plays (cast, ready, ready_loop, transform, win_big,
 * win_big_loop, win_big_end, cast_empty) is drawn frame by frame: the rig keeps running that clip underneath for its
 * timing, events and queue, and while it plays dragonCastScene hides the rig's parts and shows the drawing for the
 * clip's track time instead. The first and last drawing of every act is the rig's own rest render, so the hand-over
 * in both directions is the same picture (frame-animation.md). Below the middle of the thighs every drawing IS the
 * rest render (art/2026-12-13-cast-frames/lock_legs.py: the redrawn fishnet would boil).
 *
 * Data: castDrawnData.ts, written by new-games/fishnet-fatale/art/2026-12-13-cast-frames/export_game.py
 * (one webp per drawing; its anchor = the rig origin between the feet, its scale = texture px -> rig units, its ink
 * extents in rig units so the stage clamp sees the drawn reach, and the hand the effects start from).
 */
import { CAST_DRAWN_DATA } from './castDrawnData';

export type DrawnFrame = {
	/** asset key of the drawing */
	key: string;
	/** the rig origin in the drawing, as a fraction of its width / height */
	ax: number;
	ay: number;
	/** rig units per texture pixel */
	scale: number;
	/** ink extents in rig units: x right, y DOWN from the origin (so `top` is negative) */
	left: number;
	right: number;
	top: number;
	bottom: number;
	/** the acting hand in rig units (x right, y down), where effects start; absent = the rig's own release point */
	hand?: { x: number; y: number };
};
export type DrawnClip = {
	frames: DrawnFrame[];
	/** seconds each drawing shows; they add up to the rig clip's duration */
	holds: number[];
	loop: boolean;
};
export type DrawnSet = Partial<Record<string, DrawnClip>>;

export const castDrawn = (who: 'mg' | 'fg'): DrawnSet => (CAST_DRAWN_DATA as Record<string, DrawnSet>)[who] ?? {};

/** the clip's length in seconds */
export const drawnLength = (clip: DrawnClip) => clip.holds.reduce((s, h) => s + h, 0);

/** the drawing for `t` seconds into the clip (looping clips wrap) */
export const drawnAt = (clip: DrawnClip, t: number): DrawnFrame => {
	const total = drawnLength(clip);
	let left = clip.loop && total > 0 ? ((t % total) + total) % total : Math.max(0, t);
	for (let i = 0; i < clip.frames.length; i++) {
		if (left < clip.holds[i]) return clip.frames[i];
		left -= clip.holds[i];
	}
	return clip.frames[clip.frames.length - 1];
};

/** ink box of a whole clip in rig units (x right, y down), or null when the clip is not drawn */
export const drawnExtents = (clip: DrawnClip | undefined) => {
	if (!clip?.frames.length) return null;
	return clip.frames.reduce(
		(b, f) => ({ minX: Math.min(b.minX, f.left), maxX: Math.max(b.maxX, f.right), minY: Math.min(b.minY, f.top), maxY: Math.max(b.maxY, f.bottom) }),
		{ minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity },
	);
};

/** every asset key a figure's drawings need */
export const drawnKeys = (who: 'mg' | 'fg') => {
	const keys = new Set<string>();
	for (const clip of Object.values(castDrawn(who))) for (const f of clip?.frames ?? []) keys.add(f.key);
	return [...keys];
};
