/**
 * THE WIN SIGNAL (2026-12-05, Stake: "The symbol win animations could be
 * improved"). Replaces the ways light of 2026-11-22, which Saucer shared
 * with Putt (one effect per game: the library's bloom / pulse / flare set
 * stays with Putt). Saucer's way is read as a broadcast:
 *
 *   glow    on its beat each winning symbol sends a signal: two soft rings
 *           leave it, a beat apart (Effekseer Sonic_wave_ring005 wrapped
 *           round a circle) — drawn UNDER the winning symbols, over the dimmed
 *           losing ones (Board.svelte, after WinScrim)
 *   impact  a flat ring pressed into the ground as the symbol lands from its
 *           leap (Effekseer Shock_wave_ring002, drawn as an ellipse)
 *   bead    a thin neon trace runs from every winning cell on a reel to every
 *           winning cell on the next and stays lit while the way is shown
 *           (wp/library neon line), so the way reads as one circuit
 *   flare / score  a neon underline drawn outward from the centre under the
 *           amount
 *
 * The light is an accent; the symbols' own leaps carry the win (user,
 * 2026-11-22). No sparkles, no hard rings: the ring textures are feathered on
 * both rims (design/build_saucer_winsignal.py).
 *
 * WinWays decides WHAT lights and WHEN (times are performance.now() ms); the
 * WinLight layers only draw what is on this list, every frame.
 */
export type Cell = { reel: number; row: number };
export type LightItem =
	| { kind: 'glow'; cell: Cell; at: number; until: number; alpha?: number }
	| { kind: 'bead'; from: Cell; to: Cell; at: number; dur: number }
	| { kind: 'impact'; x: number; y: number; width: number; at: number; dur: number; alpha: number }
	| { kind: 'flare' | 'score'; x: number; y: number; width: number; at: number };

export const winLight: { items: LightItem[] } = { items: [] };

export const addWinLight = (...items: LightItem[]) => {
	const now = performance.now();
	// whatever finished long ago is dropped as new light arrives
	winLight.items = winLight.items.filter((it) => now - lightEnd(it) < 200);
	winLight.items.push(...items);
};
export const clearWinLight = () => {
	winLight.items = [];
};
/** the presentation is over: everything still lit fades out from now */
export const fadeWinLight = () => {
	const now = performance.now();
	winLight.items = winLight.items.filter((it) => it.at <= now && lightEnd(it) > now);
	releaseWinLight(now);
};
/** traces and underlines that are holding start their fade now (an award handing over) */
export const releaseWinLight = (at = performance.now()) => {
	for (const it of winLight.items) {
		if (it.kind === 'glow' && it.until > at) it.until = Math.max(it.at, at);
		const r = it as LightItem & { releasedAt?: number };
		if ((it.kind === 'bead' || it.kind === 'flare' || it.kind === 'score') && r.releasedAt === undefined) r.releasedAt = at;
	}
};

// neon frame books: wp/library/wins/lines/styles/styles.json "neon"
export const BOOK = {
	neon: { n: 16, cols: 4, w: 512, h: 128, fps: 24 },
	head: { n: 12, cols: 4, w: 128, h: 128, fps: 24 },
} as const;

/** one signal ring's flight, and the gap before the second ring leaves */
export const RING_MS = 720;
export const RING_GAP = 170;
/** a trace stays lit this long after it arrives, unless released sooner */
export const TRACE_HOLD = 1400;
export const TRACE_FADE = 320;
/** the underline draws out, holds, fades */
export const LINE_DRAW = 260;
export const LINE_HOLD = 900;

const released = (it: LightItem) => (it as LightItem & { releasedAt?: number }).releasedAt;

/** when an item has finished drawing */
export function lightEnd(it: LightItem) {
	switch (it.kind) {
		case 'glow': return it.at + RING_GAP + RING_MS;
		case 'bead': {
			const hold = it.at + it.dur + TRACE_HOLD;
			const r = released(it);
			return Math.min(hold, r === undefined ? hold : Math.max(r, it.at)) + TRACE_FADE;
		}
		case 'impact': return it.at + it.dur;
		case 'score':
		case 'flare': {
			const hold = it.at + LINE_DRAW + LINE_HOLD;
			const r = released(it);
			return Math.min(hold, r === undefined ? hold : Math.max(r, it.at)) + TRACE_FADE;
		}
	}
}
/** 0..1 fade multiplier of a trace or underline at `now` */
export function holdFade(it: LightItem, now: number) {
	const end = lightEnd(it);
	return Math.max(0, Math.min(1, (end - now) / TRACE_FADE));
}
