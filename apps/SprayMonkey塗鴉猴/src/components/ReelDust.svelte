<script lang="ts">
	import { untrack } from 'svelte';
	import { stateBet } from 'state-shared';
	import { reelLand } from '../game/reelLand.svelte';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_SIZES, BOARD_DIMENSIONS } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import ImpactDust from './ImpactDust.svelte';

	// Use the same impact stamp as the reel's squash. A merged strip emits one
	// wide burst at its lead reel, even though it spans several engine reels.
	const context = getContext();
	let puffs = $state<{ id: number; reel: number; width: number; heavy: boolean; fast: boolean }[]>([]);
	let nextId = 0;
	const shown: number[] = [];

	$effect(() => {
		const next = reelLand.at.flatMap((stamp, reel) => {
			if (stamp === undefined || stamp === shown[reel]) return [];
			shown[reel] = stamp;
			const bar = context.stateGame.bars.find(b => b.size > 1 && reel >= b.reel && reel < b.reel + b.size);
			if (bar && bar.reel !== reel) return [];
			const heavy = !!bar || reel === BOARD_DIMENSIONS.x - 1;
			const fast = stateBet.isTurbo;
			if (fast && !heavy) return [];
			return [{ id: nextId++, reel, width: bar?.size ?? 1, heavy, fast }];
		});
		if (next.length) puffs = [...untrack(() => puffs), ...next];
	});
</script>

<BoardContainer>
	{#each puffs as puff (puff.id)}
		<ImpactDust
			x={getSymbolX(puff.reel) + (puff.width - 1) * SYMBOL_SIZE / 2}
			widthScale={puff.heavy ? 1.3 + (puff.width - 1) * 0.42 : 1}
			heavy={puff.heavy}
			fast={puff.fast}
			y={BOARD_SIZES.height - SYMBOL_SIZE * 0.06}
			oncomplete={() => (puffs = puffs.filter((p) => p.id !== puff.id))}
		/>
	{/each}
</BoardContainer>
