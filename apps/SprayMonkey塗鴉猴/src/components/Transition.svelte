<script lang="ts" module>
	/** exit: the way back from the free games (11-27: each game's Ink-derived reveal, InkTransition) */
	export type EmitterEventTransition = { type: 'transition'; exit?: boolean };
</script>

<script lang="ts">
	import { waitForResolve } from 'utils-shared/wait';

	import TransitionAnimation from './TransitionAnimation.svelte';
	import InkTransition from './InkTransition.svelte';
	import { getContext } from '../game/context';

	const context = getContext();

	let transitioning = $state(false);
	let exiting = $state(false);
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
		transition: async (e) => {
			exiting = !!e.exit;
			transitioning = true;
			await waitForResolve((resolve) => (onblack = resolve));
		},
	});
</script>

{#if transitioning && exiting}
	<InkTransition onblack={() => onblack()} oncomplete={() => (transitioning = false)} />
{:else if transitioning}
	<TransitionAnimation
		onblack={() => onblack()}
		oncomplete={() => (transitioning = false)}
	/>
{/if}
