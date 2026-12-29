import { CUES } from './soundCues';

/**
 * What the show asks for, and the few rules that are about the sounds themselves (new-games/early-bid/audio/AUDIO_SLOTS.md).
 * The player is game/audioEngine.ts, the wiring components/Sound.svelte. Every file is levelled: nothing here has a volume.
 */
export type CueName = keyof typeof CUES;
type LoopCue = { [K in CueName]: (typeof CUES)[K] extends { loop: unknown } ? K : never }[CueName];
/** the drive layer is not asked for by name: it runs under bgm_sale and only its level moves */
export type BgmName = 'bgm_base' | 'bgm_feature' | 'bgm_sale';
export type LoopName = Exclude<LoopCue, `bgm_${string}`>;
export type SfxName = Exclude<CueName, LoopCue>;

/** a cue that takes over from another one: the older one fades out in this many seconds */
export const TAKES_OVER: Partial<Record<SfxName, { from: readonly SfxName[]; fade: number }>> = {
	paddle_flip: { from: ['paddle_rise', 'paddle_rise_slow'], fade: 0.04 },
	paddle_flip_slow: { from: ['paddle_rise', 'paddle_rise_slow'], fade: 0.04 },
	row_thud_1: { from: ['row_slide'], fade: 0.04 },
	row_thud_2: { from: ['row_slide'], fade: 0.04 },
	row_thud_3: { from: ['row_slide'], fade: 0.04 },
	swan_wake: { from: ['swan_stir'], fade: 0.04 },
	swan_sleep: { from: ['swan_stir'], fade: 0.04 },
	gavel_strike: { from: ['gavel_lift'], fade: 0.02 },
	gavel_strike_heavy: { from: ['gavel_lift'], fade: 0.02 },
	bigwin_start_2: { from: ['bigwin_start_1'], fade: 0.15 },
	bigwin_start_3: { from: ['bigwin_start_2'], fade: 0.15 },
	bigwin_start_4: { from: ['bigwin_start_3'], fade: 0.15 },
};

/** decoded only when a big win has become possible: a third of all the decoded sound, and most rounds never need it */
export const HEAVY = (Object.keys(CUES) as CueName[]).filter((name) => /^(bigwin_|max_win)/.test(name)) as Exclude<CueName, BgmName>[];

/** the sale's second layer: silent up to 7 winning lines, all of it from 18 */
export const saleDrive = (count: number) => (count >= 18 ? 1 : count >= 13 ? 0.7 : count >= 8 ? 0.35 : 0);

/** the sound of a number, once its face is fully on the screen and never before */
export const faceCue = (digit: number): SfxName => (digit >= 7 ? 'digit_high' : digit >= 4 ? 'digit_mid' : 'digit_low');
/** the n-th number of the row lights up, each one a step higher than the last */
export const lightCue = (n: number) => `digit_light_${Math.min(5, Math.max(1, n)) as 1 | 2 | 3 | 4 | 5}` as const;
