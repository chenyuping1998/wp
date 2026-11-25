/**
 * The side cast's big win, hand-drawn (2026-11-19, Stone 「Static的右邊人物也改成逐格影片」, then
 * 「原本舉手有點不合理角度 … 用你自己的動作」 and, after the review video, 「接進遊戲 上傳發布」).
 *
 * It stands in for the rig's win_big → win_big_loop → win_big_end (CastSpine43.play keeps those
 * names, so Mascot.svelte is unchanged): the DJ's "YES!" double fist pump, the host shouting into her
 * microphone with her free fist up. Art, prompts and the review video:
 * design/人物逐格_20261119/ (README.md; frames/<who>/ → static/assets/castSpine43/<who>/ss_<who>_win_big.*
 * by frame_anim.py atlas --scale 0.75; the frame names carry the figure so the two sheets never share a Pixi cache key).
 *
 * Drawing 0 is the rig's own rest drawing (assembled.png scaled onto the generated figures), so the
 * swap from the rig at idle t = 0 and back again does not jump. Every frame's anchor is the point
 * between the feet on the ground line.
 */
import type { CastWho } from '../components/CastFigure43.svelte';

export const BIG_FPS = 60;

/** skeleton units per atlas px (1 / (rest scale onto the generated figures × atlas scale 0.75)) */
// the last factor and the anchor x are the in-game fit of drawing 0 to the rig at idle t = 0 (design/人物逐格_20261119/qa/fit_check.*)
export const BIG_UNITS_PER_PX: Record<CastWho, number> = { dj: (1 / (0.636 * 0.75)) * 0.993, host: 1 / (0.622 * 0.75) };
/** the frames' anchor in skeleton units (y up): the rest drawing's feet midpoint vs the rig's origin */
export const BIG_ANCHOR: Record<CastWho, { x: number; y: number }> = { dj: { x: 11.3, y: 5 }, host: { x: -0.7, y: 3 } };

/** atlas order: rest, m_rest_f2, f2, m_f2_f3, f3, m_f3_f4, f4, m_f4_f5, f5, m_f5_f6, f6, m_f6_f7, f7, m_f7_rest */
const REST = 0, M_R2 = 1, F2 = 2, M_23 = 3, F3 = 4, M_34 = 5, F4 = 6, M_45 = 7, F5 = 8, M_56 = 9, F6 = 10, M_67 = 11, F7 = 12, M_7R = 13;
export const BIG_DRAWINGS = 14;

type Step = readonly [drawing: number, frames: number];
/** wind-up, the thrust to the peak (held), settle into the cheer */
export const BIG_IN: readonly Step[] = [[REST, 4], [M_R2, 4], [F2, 9], [M_23, 3], [F3, 3], [M_34, 2], [F4, 10], [M_45, 4], [F5, 16]];
/** mega and up, while the counter runs: the fists pump on the beat (one cycle ≈ 0.47 s) */
export const BIG_LOOP: readonly Step[] = [[M_56, 4], [F6, 8], [M_56, 4], [F5, 12]];
/**
 * back to rest; its first two steps are the loop's first half with the same holds, so an end asked
 * for in that half carries straight on from where the loop is
 */
export const BIG_OUT: readonly Step[] = [[M_56, 4], [F6, 8], [M_67, 4], [F7, 7], [M_7R, 5]];
export const BIG_OUT_SHARED = BIG_OUT[0][1] + BIG_OUT[1][1];

export const stepsFrames = (steps: readonly Step[]) => steps.reduce((sum, [, n]) => sum + n, 0);

/** the drawing `frame` frames into `steps`, or null once they are over */
export const drawingAt = (steps: readonly Step[], frame: number): number | null => {
	let acc = 0;
	for (const [drawing, n] of steps) {
		acc += n;
		if (frame < acc) return drawing;
	}
	return null;
};
