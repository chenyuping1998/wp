/**
 * The siege's clock in ms: the page's, or the one QA sets (window.__HM_STAGE_CLOCK__, seconds) to watch a shot in slow
 * motion. The figure beside the board (CrewFigure) and the board's stage (ZombieStage) read the same one.
 */
let base: number | undefined;
export const siegeNow = () => {
	const qa = typeof window === 'undefined' ? undefined : (window as { __HM_STAGE_CLOCK__?: () => number }).__HM_STAGE_CLOCK__;
	if (!qa) return performance.now();
	const at = qa() * 1000;
	base ??= performance.now() - at;
	return base + at;
};
