/**
 * Hit feel (2026-12-01 trial, after patch-gg/pixelfx's "acts": wind-up, a 1-2 frame white hero frame, a freeze
 * on contact, a shake, recovery). One place for every strength, so the 11-27 behaviour is HIT_FEEL_OFF exactly.
 *
 *   duel   WHEEL TO WHEEL's decision (DuelReel `tDecide`): the duel clock stops for `duelStop` wall seconds
 *          (turbo `duelStopTurbo`, house-rules A7: a highlight keeps 0.6-0.8 of its length) on the first
 *          frame after the cars have split (`duelStopAfter` duel seconds after the decision: the frame where
 *          they are level says nothing); the cut flash and the reel shake run on wall time through the freeze.
 *          The winner's plate slamming onto the reel recoils the board frame by grade, like a car's plate.
 *
 * Stone 12-01 (video qa/1201-hitfeel/對決定格_改前改後_1201.mp4): adopted. A 2.5% stretch of the drivers' raised cap /
 * flag was tried too and dropped (not visible at 1:1).
 * Dev only: `?hitfeel=0` plays the 11-27 behaviour (side-by-side films); a production build ignores it.
 */
export type HitFeel = {
	duelStop: number;
	duelStopTurbo: number;
	duelStopAfter: number;
	duelFlash: number;
	duelShake: number;
	duelPlateImpact: boolean;
};

export const HIT_FEEL_ON: HitFeel = {
	duelStop: 0.14,
	duelStopTurbo: 0.1,
	// 12-01 contact sheet (qa/1201-hitfeel/duel_decision_3way.jpg): on the decision itself the two cars are level and
	// nothing has happened yet; 0.05 s later the loser's first smoke puff is out and the winner has started to pull
	duelStopAfter: 0.05,
	duelFlash: 0.8,
	// x the 4.5-unit reel shake: 4.5 units is ~3 px on a 1440 desktop; pixelfx shakes ~1% of the picture's height
	duelShake: 2.2,
	duelPlateImpact: true,
};

/** exactly front v7 (11-27) */
export const HIT_FEEL_OFF: HitFeel = {
	duelStop: 0,
	duelStopTurbo: 0,
	duelStopAfter: 0,
	duelFlash: 0.55,
	duelShake: 1,
	duelPlateImpact: false,
};

const devOverride = (): Partial<HitFeel> | null => {
	if (!import.meta.env.DEV || typeof window === 'undefined') return null;
	const q = new URLSearchParams(window.location.search);
	if (q.get('hitfeel') === '0') return HIT_FEEL_OFF;
	// QA: `window.__HH_HIT_FEEL__ = { duelStopAfter: 0.08 }` tries a value without a rebuild (read when a stage starts)
	return (window as unknown as { __HH_HIT_FEEL__?: Partial<HitFeel> }).__HH_HIT_FEEL__ ?? null;
};

/** the strengths in force (read when a stage starts) */
export const hitFeel = (): HitFeel => ({ ...HIT_FEEL_ON, ...(devOverride() ?? {}) });
