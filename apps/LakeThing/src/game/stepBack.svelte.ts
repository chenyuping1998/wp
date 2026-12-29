import { untrack } from 'svelte';

import { stateGame } from './stateGame.svelte';

/** Stepping back while others pay: what does not pay goes this pale and this dull, and comes back in the same time. */
const DIM_MS = 140;
const DIM_ALPHA = 0.46;
const DIM_TINT = 0xb8a29c;

/** Called while a component is set up. `amount` 0 = in the light, 1 = stepped back */
export const useStepBack = (dim: () => boolean) => {
	let amount = $state(0);
	$effect(() => {
		const target = dim() ? 1 : 0;
		// untracked: this effect must not depend on the value its own loop writes, or every tick restarts the ramp
		const from = untrack(() => amount);
		if (from === target) return;
		// a full-screen banner has just opened: nothing half lit may be seen under it
		if (target === 0 && stateGame.winCelebrationShow) {
			amount = 0;
			return;
		}
		const started = performance.now();
		let raf = requestAnimationFrame(function tick(now) {
			// clamped at 0 too: on a long frame the timestamp can precede `started`
			const u = Math.max(0, Math.min(1, (now - started) / DIM_MS));
			amount = from + (target - from) * u;
			if (u < 1) raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
	const alpha = $derived(1 - (1 - DIM_ALPHA) * amount);
	const tint = $derived.by(() => {
		if (amount < 0.01) return 0xffffff;
		const channel = (shift: number) => Math.round(0xff + (((DIM_TINT >> shift) & 0xff) - 0xff) * amount);
		return (channel(16) << 16) | (channel(8) << 8) | channel(0);
	});
	return {
		get amount() {
			return amount;
		},
		get alpha() {
			return alpha;
		},
		get tint() {
			return tint;
		},
	};
};
