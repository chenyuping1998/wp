<script lang="ts" module>
	export type EmitterEventTransition = { type: 'transition'; vaults?: { reel: number; row: number }[] };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';

	import TransitionAnimation from './TransitionAnimation.svelte';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';

	const context = getContext();

	let transitioning = $state(false);
	let vaults = $state<{ reel: number; row: number }[]>([]);
	let onblack: (() => void) | undefined;
	onDestroy(() => {
		onblack?.();
		stateGame.breachMs = -1;
		stateGame.sceneCovered = false;
	});

	context.eventEmitter.subscribeOnMount({
		// Swap the board under full cover: lobby light on entry, lift on return.
		transition: ({ vaults: cells }) => {
			return new Promise<void>((resolve) => {
				onblack = resolve;
				vaults = cells ?? [];
				stateGame.sceneCovered = true;
				transitioning = true;
			});
		},
	});
</script>

{#if transitioning}
	<TransitionAnimation
		{vaults}
		onblack={() => {
			onblack?.();
			onblack = undefined;
		}}
		onclear={() => (stateGame.sceneCovered = false)}
		oncomplete={() => {
			stateGame.sceneCovered = false;
			stateGame.breachMs = -1;
			transitioning = false;
		}}
	/>
{/if}
