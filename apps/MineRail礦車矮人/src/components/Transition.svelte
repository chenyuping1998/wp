<script lang="ts" module>
	export type EmitterEventTransition = { type: 'transition'; mineCart?: boolean };
</script>

<script lang="ts">
	import { waitForResolve } from 'utils-shared/wait';

	import TransitionAnimation from './TransitionAnimation.svelte';
	import MineCartDeparture from './MineCartDeparture.svelte';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';

	const context = getContext();

	let transitioning = $state(false);
	let departing = $state(false);
	let onarrival = $state(() => {});
	let onblack = $state(() => {});

	context.eventEmitter.subscribeOnMount({
		// Resolves at FULL BLACK, not at the end.
		//
		// The caller's next act is to swap the game over — game type, board,
		// counters — and the Hacksaw spec the transition was re-timed against does
		// exactly that inside the black, then reveals the changed game slowly. If
		// this resolved at the end of the animation the swap would happen in plain
		// sight, which is the cut it is there to hide. The component keeps running
		// its own tail (held black, then a one-second reveal) underneath whatever
		// the caller does next, and unmounts itself when that finishes.
		transition: async ({ mineCart }) => {
			stateGame.sceneCovered = true;
			if (mineCart) {
				departing = true;
				await waitForResolve((resolve) => (onarrival = resolve));
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'poster_tear', volume: 0.8 });
			}
			transitioning = true;
			await waitForResolve((resolve) => (onblack = resolve));
		},
	});
</script>

{#if departing}
	<MineCartDeparture oncomplete={() => onarrival()} />
{/if}
{#if transitioning}
	<TransitionAnimation
		onblack={() => { departing = false; onblack(); }}
		onclear={() => (stateGame.sceneCovered = false)}
		oncomplete={() => {
			stateGame.sceneCovered = false;
			transitioning = false;
		}}
	/>
{/if}
