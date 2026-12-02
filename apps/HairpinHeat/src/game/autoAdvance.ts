import { stateReplay } from 'state-shared';

import { stateXstateDerived } from './stateXstate';

/**
 * Whether a panel that waits for the player (the free-game START card, the
 * outro's BACK) should press itself: autoplay presses it (SPEC §2.6), a replay
 * plays through, and in development `?autostart=1` lets an unattended QA run
 * play a whole bonus book.
 */
export const shouldAutoAdvance = () =>
	stateXstateDerived.isAutoBetting() ||
	stateReplay.running ||
	(import.meta.env.DEV && typeof window !== 'undefined' && /[?&]autostart=1(&|$)/.test(window.location.search));
