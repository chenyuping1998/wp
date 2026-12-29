import { CUES } from './soundCues';

/**
 * What the show asks for, and the few rules that are about the sounds themselves. The player is game/audioEngine.ts, the
 * wiring components/Sound.svelte. Every file is levelled: nothing here has a volume.
 */
export type CueName = keyof typeof CUES;
type LoopCue = { [K in CueName]: (typeof CUES)[K] extends { loop: unknown } ? K : never }[CueName];
/** bgm_hold = LEAVE IT UP, bgm_big = TALLER THAN THE DOOR */
export type BgmName = 'bgm_base' | 'bgm_hold' | 'bgm_big';
export type LoopName = Exclude<LoopCue, `bgm_${string}`>;
export type SfxName = Exclude<CueName, LoopCue>;

/** a cue that takes over from another one: the older one fades out in this many seconds */
export const TAKES_OVER: Partial<Record<SfxName, { from: readonly SfxName[]; fade: number }>> = {
	jam_burst: { from: ['jam_swell'], fade: 0.03 },
	bigwin_start_2: { from: ['bigwin_start_1'], fade: 0.15 },
	bigwin_start_3: { from: ['bigwin_start_2'], fade: 0.15 },
	bigwin_start_4: { from: ['bigwin_start_3'], fade: 0.15 },
};

/** the sounds a count ends on: seconds until each of them begins to die away. From there on the music is heard again under it, softly, so nothing is silent until the page has gone.
 *  MAX WIN's is counted from the moment the pages have stopped in it (pagesStop.ts) */
export const TAILS = { count_end: 0.4, bigwin_end: 1, bigwin_end_top: 1.4, max_win: 4.4 } as const satisfies Partial<Record<SfxName, number>>;
export type EndName = keyof typeof TAILS;

/** the big-win banner's: a third of all the decoded sound, and most rounds need none of it. They are fetched while the page
 *  is quiet, and decoded only when a round that has a banner begins (`fanfaresFor`) */
export const HEAVY = (Object.keys(CUES) as CueName[]).filter((name) => /^(bigwin_|max_win)/.test(name)) as Exclude<CueName, BgmName>[];
/** the highest banner of a round, by the maths' win levels: 2 BIG WIN to 5, 6 the cap. 0: none */
export const bannerOf = (events: readonly { type: string }[]) =>
	events.reduce((best, event) => {
		const { winLevel = 0 } = event as { winLevel?: number };
		return Math.max(best, event.type === 'wincap' ? 6 : winLevel > 1 ? winLevel : 0);
	}, 0);
/** all that the banners up to this level play: every title's fanfare and bed, and the sounds they end on */
export const fanfaresFor = (level: number): (typeof HEAVY)[number][] => {
	if (level < 2) return [];
	const titles = ([1, 2, 3, 4] as const).slice(0, Math.min(4, level - 1));
	return [...titles.flatMap((n) => [`bigwin_start_${n}`, `bigwin_loop_${n}`] as const), ...(level >= 6 ? (['max_win'] as const) : []), 'bigwin_end', ...(level >= 5 ? (['bigwin_end_top'] as const) : [])];
};

/** the n-th sound of a ladder that has `top` rungs; further steps stay on the last one */
const rung = <N extends number>(n: number, top: N) => Math.max(1, Math.min(top, n)) as N;
export const chainCue = (clearing: number) => `chain_${rung(clearing, 8) as 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8}` as const;
export const stepCue = (step: number) => `pay_step_${rung(step, 6) as 1 | 2 | 3 | 4 | 5 | 6}` as const;
export const riseCue = (reel: number) => `lake_rise_${rung(reel + 1, 6) as 1 | 2 | 3 | 4 | 5 | 6}` as const;
export const scatterCue = (n: number) => `scatter_land_${rung(n, 4) as 1 | 2 | 3 | 4}` as const;
