/**
 * The golfer played from frames (2026-12-04; Stake review: "The main character
 * is breaking mid-animations"). Every move is baked from his rig at 12 fps
 * (design/frames/), so nothing is posed live. What used to break was the live
 * mix cutting a putt half way; frames cannot be mixed at all, so the rule here
 * is the animator's: a move is only left where it stands at rest.
 *
 *  - Idle breathes close to rest: it hands over on its next frame within CUT.
 *  - The lean-in and the groove stand away from rest: they are entered and
 *    left through baked bridges (bake_golfer_frames.mjs), left on the next
 *    bridge phase (at most 3 frames away).
 *  - A one-shot asked to give way runs on at 3x to its next frame near rest
 *    (or its end) and hands over there; it is never cut mid-swing.
 *
 * Pure: GolferFrames.svelte feeds it time and the wanted move and draws the
 * frame it reports; design/frames/check_golfer_player.mjs drives it offline.
 */
import data from './golferFrames.json';

export type Clip = { x: number; y: number; w: number; h: number; cols: number; n: number; loop: boolean; rest: number[] };
export const FRAMES = data as unknown as {
	fps: number;
	scale: number;
	clips: Record<string, Clip>;
	bridges: Record<string, { in: string; join: number; out: Record<string, string> }>;
};

/** skeleton units from rest under which a one-shot may hand over (≈7 px on screen) */
export const CUT = 12;
const HURRY = 3;

type Segment = {
	clip: string;
	from: number;
	loop: boolean;
	/** the move this segment belongs to (an out bridge belongs to where it goes) */
	move: string;
	bridge?: 'in' | 'out';
};

export type PlayerEvents = { start?: (move: string) => void; complete?: (move: string) => void };

export function createGolferPlayer(events: PlayerEvents = {}) {
	const frameMs = 1000 / FRAMES.fps;
	let wanted = 'idle';
	let seg: Segment = { clip: 'idle', from: 0, loop: true, move: 'idle' };
	let frame = 0;
	let clock = 0;
	let queue: Segment[] = [];
	let completed = false;
	let changed = 0;

	const bridgeClips = new Set(Object.values(FRAMES.bridges).flatMap((b) => [b.in, ...Object.values(b.out)]));
	const known = (move: string) => move in FRAMES.clips && !bridgeClips.has(move);
	const entry = (move: string, idleFrom = 0): Segment[] => {
		const clip = FRAMES.clips[move];
		const bridge = FRAMES.bridges[move];
		if (bridge) return [
			{ clip: bridge.in, from: 0, loop: false, move, bridge: 'in' },
			{ clip: move, from: bridge.join % clip.n, loop: true, move },
		];
		return [{ clip: move, from: move === 'idle' ? idleFrom % clip.n : 0, loop: clip.loop, move }];
	};

	const begin = (next: Segment) => {
		const startsMove = next.bridge !== 'out' && next.move !== seg.move;
		seg = next;
		frame = next.from;
		// a fresh segment shows its first frame for a whole frame (no hurried carry-over)
		clock = 0;
		completed = false;
		changed++;
		if (startsMove && next.move !== 'idle') events.start?.(next.move);
	};

	/** the way out of the current frame, or null if it may not hand over here */
	const exit = (): Segment[] | null => {
		const clip = FRAMES.clips[seg.clip];
		if (seg.bridge) return null; // bridges run to their end
		const bridge = FRAMES.bridges[seg.clip];
		if (bridge) {
			const out = bridge.out[String(frame)];
			if (!out) return null;
			const after = entry(wanted, FRAMES.clips[out].n);
			return [{ clip: out, from: 0, loop: false, move: wanted, bridge: 'out' }, ...after];
		}
		// idle breathes up to ~14 units off its first frame: it waits too (hurried)
		return clip.rest[frame] <= CUT || frame >= clip.n - 1 ? entry(wanted) : null;
	};

	const leaving = () => seg.move !== wanted;

	return {
		get clip() { return seg.clip; },
		get frame() { return frame; },
		get move() { return seg.move; },
		/** bumps on every segment change, for the caller's dissolve */
		get changed() { return changed; },
		/** the sheets wanted now and soon (for loading) */
		needs(): string[] {
			const list = [seg.clip, ...queue.map((s) => s.clip), ...entry(wanted).map((s) => s.clip)];
			const bridge = FRAMES.bridges[seg.clip];
			if (bridge && leaving()) list.push(...Object.values(bridge.out));
			return [...new Set(list)];
		},
		want(move: string) {
			if (!known(move)) move = 'idle';
			if (move === wanted) return;
			wanted = move;
			// an out bridge already heads for rest: what follows it is re-decided
			if (seg.bridge === 'out') queue = entry(wanted, FRAMES.clips[seg.clip].n);
			// an in bridge runs into its loop, which is then left by its own bridges
		},
		/** advance by `ms`; `ready(clip)` says whether a sheet is loaded */
		step(ms: number, ready: (clip: string) => boolean) {
			const hurry = leaving() && !seg.bridge && !FRAMES.bridges[seg.clip];
			clock += ms * (hurry ? HURRY : 1);
			let guard = 64;
			while (clock >= frameMs && guard-- > 0) {
				clock -= frameMs;
				if (leaving()) {
					const path = exit();
					if (path && path.every((s) => ready(s.clip))) {
						begin(path[0]);
						queue = path.slice(1);
						break;
					}
				}
				const clip = FRAMES.clips[seg.clip];
				if (frame < clip.n - 1) frame++;
				else if (seg.loop) frame = 0;
				else if (queue.length && ready(queue[0].clip)) {
					begin(queue.shift()!);
					break;
				}
				else {
					// a one-shot holds its last frame until told where to go
					clock = 0;
					if (!completed && !seg.bridge) {
						completed = true;
						if (!leaving()) events.complete?.(seg.move);
					}
					break;
				}
			}
		},
	};
}
