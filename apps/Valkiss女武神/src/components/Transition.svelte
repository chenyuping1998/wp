<script lang="ts" module>
	import type { HostessId } from '../game/hostessPlay.svelte';

	export type EmitterEventTransition = { type: 'transition'; cover?: () => void; featureHostess?: HostessId; direction?: 'enter' | 'exit' };
</script>

<script lang="ts">
	import { waitForResolve } from 'utils-shared/wait';

	import BloomFeatureEntry from './BloomFeatureEntry.svelte';
	import { getContext } from '../game/context';

	const context = getContext();

	let transitioning = $state(false);
	let oncomplete = $state(() => {});
	let cover = $state<(() => void) | undefined>(undefined);
	let featureHostess = $state<HostessId>('sigrun');
	let direction = $state<'enter' | 'exit'>('enter');
	const coverScene = () => cover?.();
	const finish = () => {
		const resolve = oncomplete;
		transitioning = false;
		cover = undefined;
		resolve();
	};

	context.eventEmitter.subscribeOnMount({
		transition: async (event) => {
			cover = event.cover;
			featureHostess = event.featureHostess ?? context.stateGame.hostess;
			direction = event.direction ?? 'enter';
			transitioning = true;
			await waitForResolve((resolve) => (oncomplete = resolve));
		},
	});
</script>

{#if transitioning}
	<BloomFeatureEntry hostess={featureHostess} {direction} oncover={coverScene} oncomplete={finish} />
{/if}
