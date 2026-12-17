/**
 * Hand-drawn acts for the cast (SPEC §3: "做法照 Fishnet", method A; ported from Fishnet Fatale's castDrawn.ts, which
 * came from Ahoy Sweetheart's).
 *
 * The idle is the Spine rig. A cue whose clip is drawn (win_01, trans_in, …) shows the drawings instead of the rig's
 * parts, on its own clock (the Tan Lines rigs carry no shell clips for them), then hands back to the rig's idle. The
 * first and last drawing of an act that ends at rest is the rig's own rest render, so the hand-over in both
 * directions is the same picture (frame-animation.md).
 *
 * Data: castDrawnData.ts, written by new-games/tan-lines/art/2026-12-17-cast-frames/export_game.py (one webp per
 * drawing; its anchor = the rig origin between the feet, its scale = texture px -> rig units, its ink extents in rig
 * units so the placement sees the drawn reach, and the hand effects start from).
 */
import type { CastWho } from './castRig43';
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
	/** the acting hand in rig units (x right, y down), where effects start */
	hand?: { x: number; y: number };
	/** false: this drawing is left out of the placement measure (the spike held under the fade-out, off the strip) */
	measure?: boolean;
};
export type DrawnClip = {
	frames: DrawnFrame[];
	/** seconds each drawing shows */
	holds: number[];
	loop: boolean;
	/** the rig's keyed events this act stands in for (`cast_release`: the spike's ball leaves, the figure goes) */
	events?: { t: number; name: string }[];
	/** false: the whole clip is left out of the placement measure (one drawing alone: DrawnFrame.measure) */
	measure?: boolean;
};
export type DrawnSet = Partial<Record<string, DrawnClip>>;

/** the data is keyed by the figure's qc-hub id (mg = the ace, fg = the captain), which the Claude review reads */
const FIGURE: Record<CastWho, 'mg' | 'fg'> = { ace: 'mg', captain: 'fg' };
export const castDrawn = (who: CastWho): DrawnSet => CAST_DRAWN_DATA[FIGURE[who]] ?? {};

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

/** ink box of every drawn clip of a figure in rig units (x right, y down), or null when nothing is drawn */
export const drawnExtents = (who: CastWho) => {
	// 12-17: every drawing that shows at full strength is measured. Leaving the whole trans_out out let the ace's
	// take-off back-swing (m_f6_f7, f7) run past the screen edge on 16:10; only the spike under the fade is left out.
	const frames = Object.values(castDrawn(who)).flatMap((clip) =>
		clip && clip.measure !== false ? clip.frames.filter((f) => f.measure !== false) : [],
	);
	if (!frames.length) return null;
	return frames.reduce(
		(b, f) => ({ minX: Math.min(b.minX, f.left), maxX: Math.max(b.maxX, f.right), minY: Math.min(b.minY, f.top), maxY: Math.max(b.maxY, f.bottom) }),
		{ minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity },
	);
};

/** every asset key a figure's drawings need */
export const drawnKeys = (who: CastWho) => {
	const keys = new Set<string>();
	for (const clip of Object.values(castDrawn(who))) for (const f of clip?.frames ?? []) keys.add(f.key);
	return [...keys];
};
