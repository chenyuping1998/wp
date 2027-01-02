<script lang="ts">
	import { stateBet } from 'state-shared';
	import { getContext } from '../game/context';
	import { BOARD_DIMENSIONS, reelCenterX } from '../game/constants';
	import BoardContainer from './BoardContainer.svelte';
	import ImpactDust from './ImpactDust.svelte';

	const context = getContext();
	let brakes = $state<{ id: number; reel: number; heavy: boolean; turbo: boolean }[]>([]);
	let nextId = 0;

	context.eventEmitter.subscribeOnMount({
		reelBrake: ({ reel, teased }) => {
			brakes = [
				...brakes.filter((brake) => brake.reel !== reel),
				{ id: nextId++, reel, heavy: teased || reel === BOARD_DIMENSIONS.x - 1, turbo: stateBet.isTurbo },
			];
		},
	});
</script>

<BoardContainer>
	{#each brakes as brake (brake.id)}
		<ImpactDust
			x={reelCenterX(brake.reel)}
			reel={brake.reel}
			heavy={brake.heavy}
			turbo={brake.turbo}
			oncomplete={() => (brakes = brakes.filter((item) => item.id !== brake.id))}
		/>
	{/each}
</BoardContainer>
