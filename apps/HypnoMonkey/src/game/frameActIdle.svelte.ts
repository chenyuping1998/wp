/**
 * Settled-board signature acts, ONE cell at a time (Pickle Panic's idleLife.svelte.ts scheduler, 2026-11-19).
 *
 * Before 11-20 every Hypno symbol ran its code-side act (symbolIdleMotion.ts) on its own per-cell phase, so several
 * cells acted at once. The six symbols with a hand-drawn frame act (H1-H5, S) now take turns instead: every 2.5-4 s
 * one registered cell is picked and plays its drawings once. Only while no round is in progress (the machine is idle)
 * and the tab is visible, and under the same pauses the code-side act obeys (SymbolSprite `idling`): reduced motion,
 * a watch / throw in focus (MedusaThrow focusPaused), a win banner (Win bannerPaused), the dev inspection freeze. The
 * low symbols keep their code-side act on their own phase as before.
 */
import { stateXstateDerived } from './stateXstate';
import { symbolIdleClock } from './symbolIdleClock.svelte';

export const frameActIdle = $state({ featured: '' as string });

const candidates = new Set<string>();
let nextAt = 0;

export const registerIdleAct = (id: string) => {
	candidates.add(id);
	return () => {
		candidates.delete(id);
		if (frameActIdle.featured === id) frameActIdle.featured = '';
	};
};

/** the same pauses that stop the code-side act (SymbolSprite `idling`) stop the drawn one */
export const idleActsAllowed = () =>
	!symbolIdleClock.reduced && !symbolIdleClock.focusPaused && !symbolIdleClock.bannerPaused && !symbolIdleClock.inspection;

export const idleActDone = (id: string) => {
	if (frameActIdle.featured === id) frameActIdle.featured = '';
};

if (typeof window !== 'undefined') {
	const tick = (now: number) => {
		const idle = !document.hidden && stateXstateDerived.isIdle() && idleActsAllowed();
		if (!idle) {
			frameActIdle.featured = '';
			nextAt = now + 1500;
		} else if (!frameActIdle.featured && now >= nextAt && candidates.size) {
			const pool = [...candidates];
			frameActIdle.featured = pool[Math.floor(Math.random() * pool.length)];
			nextAt = now + 2500 + Math.random() * 1500;
		}
		requestAnimationFrame(tick);
	};
	requestAnimationFrame(tick);
}
