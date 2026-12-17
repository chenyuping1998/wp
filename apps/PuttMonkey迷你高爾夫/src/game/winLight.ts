/**
 * THE WIN LIGHT (2026-11-22, after Stake's "the line win animations are too
 * simple"; Volt Monster's layered line win, made for WAYS). A ways win has no
 * line, so the eye is led along the way itself, in layers:
 *
 *   glow   a soft backlight swells behind each winning cell as its painting
 *          acts, and holds until the award hands over (drawn UNDER the winning
 *          symbols, over the dimmed losing ones — Board.svelte, after WinScrim)
 *   bead   a bead of light runs from every winning cell on a reel to every
 *          winning cell on the next, arriving on that reel's beat
 *   beam   a column of light rising up a reel (Saucer's tractor beams)
 *   flare  a streak that opens under the amount as it is revealed
 *
 * White light on transparent (wp/library/wins/ways, rendered in Blender by
 * tools/winline-fx/render_ways.py): the glow takes the game's tint, the core
 * stays white. No rings, no sparkles (user rule).
 *
 * WinWays decides WHAT lights and WHEN (times are performance.now() ms); the two
 * WinLight layers only draw what is on this list, every frame.
 */
export type Cell = { reel: number; row: number };
export type LightItem =
	| { kind: 'glow'; cell: Cell; at: number; until: number; alpha?: number }
	| { kind: 'bead'; from: Cell; to: Cell; at: number; dur: number }
	| { kind: 'beam'; reel: number; at: number }
	| { kind: 'impact'; x: number; y: number; width: number; at: number; dur: number; alpha: number }
	| { kind: 'flare'; x: number; y: number; width: number; at: number };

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
/** the presentation is over: beads and flares go, the glows fade out from now */
export const fadeWinLight = () => {
	const now = performance.now();
	winLight.items = winLight.items.filter((it) => it.kind === 'glow' && it.at <= now);
	releaseWinLight(now);
};
/** shorten every glow so it fades out from now (an award handing over) */
export const releaseWinLight = (at = performance.now()) => {
	for (const it of winLight.items) if (it.kind === 'glow' && it.until > at) it.until = Math.max(it.at, at);
};

// frame books: wp/library/wins/ways/ways.json
export const BOOK = {
	pillar: { n: 20, cols: 10, w: 128, h: 512, fps: 30 },
	bloom: { n: 18, cols: 6, w: 256, h: 256, fps: 30 },
	pulse: { n: 16, cols: 4, w: 256, h: 64, fps: 24 },
	flare: { n: 18, cols: 3, w: 512, h: 128, fps: 30 },
} as const;
/** the bloom is fully grown by this frame and starts to fade after it */
export const BLOOM_HOLD = 8;
const BEAD_FADE = 250;

export function lightEnd(it: LightItem) {
	switch (it.kind) {
		case 'glow': return it.until + ((BOOK.bloom.n - BLOOM_HOLD) / BOOK.bloom.fps) * 1000;
		case 'bead': return it.at + it.dur + BEAD_FADE;
		case 'beam': return it.at + (BOOK.pillar.n / BOOK.pillar.fps) * 1000;
		case 'impact': return it.at + it.dur;
		case 'flare': return it.at + (BOOK.flare.n / BOOK.flare.fps) * 1000;
	}
}
export { BEAD_FADE };
