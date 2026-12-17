// 2026-11-27 (user: the reel stops need motion — shake): one shake for the WHOLE board. BoardFrame's impact
// used to move only the housing while the symbols stayed put, which read as a loose frame rather than a hit.
// Now BoardFrame and BoardContainer (every board layer: symbols, blocks, lines, the conversion) take the same
// offset, so the board moves as one piece: a thump down, a damped rebound, a little sideways shudder.
//
// shakeBoard(strength): 0.1 a light tap … 1 a heavy slam. A weaker request never cuts a stronger one short.
// shakeReel(reel): the landed reel's own column shudders sideways for a moment (ReelSymbol reads reelRattle).

export const boardShake = $state({ x: 0, y: 0, rattle: [] as number[] });

const SHAKE_S = 0.42;
let energy = 0;
let raf = 0;
let start = 0;
let amp = 0;

const tick = (now: number) => {
	const t = (now - start) / 1000;
	if (t >= SHAKE_S) {
		boardShake.x = 0;
		boardShake.y = 0;
		energy = 0;
		raf = 0;
		return;
	}
	const decay = Math.exp(-t * 11);
	energy = amp * decay;
	// starts moving down at once (sine from 0), rings out
	boardShake.y = amp * decay * Math.sin(t * 52);
	boardShake.x = amp * 0.32 * decay * Math.sin(t * 67 + 1.2);
	raf = requestAnimationFrame(tick);
};

/** px at strength 1 */
const PX = 12;

export const shakeBoard = (strength: number) => {
	const a = PX * strength;
	if (a < energy) return;
	amp = a;
	energy = a;
	start = performance.now();
	if (!raf) raf = requestAnimationFrame(tick);
};

// per-reel sideways shudder after it lands
const RATTLE_S = 0.16;
const rattleAt: number[] = [];
let rraf = 0;
const rtick = (now: number) => {
	let live = false;
	const next = boardShake.rattle.slice();
	for (let i = 0; i < rattleAt.length; i++) {
		const t = (now - (rattleAt[i] ?? -1e9)) / 1000;
		if (t >= 0 && t < RATTLE_S) {
			next[i] = 2.6 * Math.exp(-t * 22) * Math.sin(t * 95);
			live = true;
		} else next[i] = 0;
	}
	boardShake.rattle = next;
	rraf = live ? requestAnimationFrame(rtick) : 0;
};
export const shakeReel = (reel: number) => {
	rattleAt[reel] = performance.now();
	if (!rraf) rraf = requestAnimationFrame(rtick);
};
