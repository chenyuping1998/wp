<script lang="ts" module>
	export type EmitterEventTransition =
		| { type: 'transition' }
		/** resolves when the sand starts to clear (at once if no transition is running) */
		| { type: 'transitionReveal' };
</script>

<script lang="ts">
	import { waitForResolve } from 'utils-shared/wait';

	import TransitionAnimation from './TransitionAnimation.svelte';
	import { getContext } from '../game/context';

	const context = getContext();

	let transitioning = $state(false);
	let onblack = $state(() => {});
	let revealed = true;
	let revealWaiters: (() => void)[] = [];
	const reveal = () => {
		revealed = true;
		revealWaiters.splice(0).forEach((resolve) => resolve());
	};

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
		transition: async () => {
			transitioning = true;
			revealed = false;
			await waitForResolve((resolve) => (onblack = resolve));
		},
		// The FG card waits for this: mounted in the black it would sit over the emblem and its scrim would
		// muddy the sand for the whole hold.
		transitionReveal: async () => {
			if (revealed) return;
			await waitForResolve((resolve) => revealWaiters.push(resolve));
		},
	});
</script>

{#if transitioning}
	<TransitionAnimation
		onblack={() => onblack()}
		onreveal={reveal}
		oncomplete={() => {
			reveal();
			transitioning = false;
		}}
	/>
{/if}
