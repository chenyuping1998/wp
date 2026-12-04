<script lang="ts">
	import type { Snippet } from 'svelte';
	import { stateBet, stateConfig, stateUrlDerived } from 'state-shared';

	const props: { children: Snippet } = $props();
	// The shared authenticate component keeps a returned closed round as
	// history. It must not replace this game's server-nominated opening amount.
	// Run before mounting the game, rather than correcting a visible first spin.
	if (!stateUrlDerived.replay()) {
		const round = stateBet.betToResume;
		if (round && !round.active) {
			stateBet.betToResume = null;
			stateBet.activeBetModeKey = 'BASE';
			if (stateConfig.defaultBetLevel > 0) {
				stateBet.betAmount = stateConfig.defaultBetLevel;
				stateBet.wageredBetAmount = stateConfig.defaultBetLevel;
			}
		} else if (round?.active && round.mode) {
			stateBet.activeBetModeKey = round.mode.toUpperCase();
		}
	}
</script>

{@render props.children()}
