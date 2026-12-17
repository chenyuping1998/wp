// 2026-11-27 (user: the reel stops need motion — shake): one shake for the WHOLE board. BoardFrame's impact
// used to move only the housing while the symbols stayed put, which read as a loose frame rather than a hit.
// Now BoardFrame and BoardContainer (every board layer: symbols, blocks, lines, the conversion) take the same
// offset, so the board moves as one piece: a thump down, a damped rebound, a little sideways shudder.
//
// shakeBoard(strength): 0.1 a light tap … 1 a heavy slam. A weaker request never cuts a stronger one short.
// shakeReel(reel): the landed reel's own column shudders sideways for a moment (ReelSymbol reads reelRattle).

export const boardShake = $state({ x: 0, y: 0, rattle: [] as number[], punch: 1 });

let SHAKE_S = 0.42;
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
	// 重擊（strength > 1）餘震拉長：大獎圖落地要晃得久一點
	const decay = Math.exp(-t * (amp > PX ? 11 * Math.sqrt(PX / amp) : 11));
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
	SHAKE_S = a > PX ? 0.42 * Math.sqrt(a / PX) : 0.42;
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

// ── 12-11 大獎圖（合併大格）落地重擊：2x2 → 6x6 越大越重 ─────────────────────
// 使用者：大獎圖那一輪停輪要撞得更大力，2x2~6x6 漸增。三樣一起放大：
//   1. 整盤震動（boardFrameImpact 強度 1.0 → 2.5，即 12px → 30px，餘震也拉長）
//   2. 盤面「撞進鏡頭」的瞬間放大 punch（+1.2% → +4%，45ms 衝出、320ms 回位）
//   3. 盤框閃光（runImpact 的 flash 跟強度走，上限 1）
/** 0（2x2）… 1（6x6） */
export const slamLevel = (size: number) => Math.max(0, Math.min(1, (size - 2) / 4));
/** boardFrameImpact 的強度 */
export const slamStrength = (size: number) => 1 + 1.5 * slamLevel(size);

const PUNCH_IN_MS = 45;
const PUNCH_OUT_MS = 320;
let punchRaf = 0;
let punchAt = 0;
let punchAmp = 0;
export const slamPunch = (size: number) => {
	const a = 0.012 + 0.028 * slamLevel(size);
	if (punchRaf && a < punchAmp * 0.6) return;
	punchAmp = a;
	punchAt = performance.now();
	const step = (now: number) => {
		const e = now - punchAt;
		let k: number;
		if (e < PUNCH_IN_MS) k = 1 - (1 - e / PUNCH_IN_MS) ** 2;
		else {
			const t = (e - PUNCH_IN_MS) / PUNCH_OUT_MS;
			// 回位帶一點反彈（衝到 -12% 再回 0），像撞到東西
			k = t >= 1 ? 0 : Math.cos(t * Math.PI * 1.5) * (1 - t) ** 1.6;
		}
		boardShake.punch = 1 + punchAmp * k;
		punchRaf = e < PUNCH_IN_MS + PUNCH_OUT_MS ? requestAnimationFrame(step) : 0;
		if (!punchRaf) boardShake.punch = 1;
	};
	cancelAnimationFrame(punchRaf);
	punchRaf = requestAnimationFrame(step);
};
