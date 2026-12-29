<script lang="ts" module>
	export type EmitterEventScatterBurst = { type: 'scatterBurst'; positions: { reel: number; row: number }[] };
</script>

<script lang="ts">
	import { SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import FxBurst from './FxBurst.svelte';

	/** the catalogues that open a feature go off one after the other */
	const context = getContext();
	let bursts = $state<{ id: number; x: number; y: number; delay: number }[]>([]);
	let nextId = 0;
	context.eventEmitter.subscribeOnMount({
		scatterBurst: ({ positions }) => {
			bursts = [
				...bursts,
				...positions.map(({ reel, row }, index) => ({ id: nextId++, x: getSymbolX(reel), y: (row + 0.5) * SYMBOL_SIZE, delay: index * 130 })),
			];
		},
	});
</script>

<BoardContainer>
	{#each bursts as burst (burst.id)}
		<FxBurst x={burst.x} y={burst.y} scale={1.15} delay={burst.delay} oncomplete={() => (bursts = bursts.filter((b) => b.id !== burst.id))} />
	{/each}
</BoardContainer>
