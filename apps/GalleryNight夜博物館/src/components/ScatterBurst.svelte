<script lang="ts" module>
	export type EmitterEventScatterBurst = {
		type: 'scatterBurst';
		positions: { reel: number; row: number }[];
	};
</script>

<script lang="ts">
	import { getContext } from '../game/context';
	import { getSymbolX, getSymbolY } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import FxBurst from './FxBurst.svelte';

	// Free-game trigger celebration: a gold burst on every scatter. 12-25: they have answered one by one by then
	// (bookEventHandlerMap freeSpinTrigger), so they go off together, on the beat, with only a ripple left to right.
	const context = getContext();

	let bursts = $state<{ id: number; x: number; y: number; delay: number }[]>([]);
	let nextId = 0;

	context.eventEmitter.subscribeOnMount({
		scatterBurst: ({ positions }) => {
			const ordered = [...positions].sort((a, b) => a.reel - b.reel);
			bursts = [
				...bursts,
				...ordered.map((pos, index) => ({
					id: nextId++,
					x: getSymbolX(pos.reel),
					// 12-25: this game's books have no padding row; the burst used to go off one cell above its Scatter
					y: getSymbolY(pos.row),
					delay: index * 18,
				})),
			];
		},
	});
</script>

<BoardContainer>
	{#each bursts as burst (burst.id)}
		<FxBurst
			x={burst.x}
			y={burst.y}
			scale={1.15}
			delay={burst.delay}
			oncomplete={() => (bursts = bursts.filter((b) => b.id !== burst.id))}
		/>
	{/each}
</BoardContainer>
