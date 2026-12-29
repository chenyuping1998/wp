<script lang="ts">
	import { onMount } from 'svelte';
	import { Sprite } from 'pixi-svelte';

	import { DUST_ART } from '../game/artMetrics';
	import { BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
	import { board } from '../game/stateGame.svelte';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';

	/** a puff at the foot of a reel when its new cells have come down */
	const MS = 380;
	const RATIO = DUST_ART.h / DUST_ART.w;
	let puffs = $state<{ id: number; reel: number; at: number }[]>([]);
	let now = $state(0);
	let nextId = 0;
	const before: string[] = [];
	$effect(() => {
		board.reels.forEach(({ reelState }, i) => {
			if (before[i] === 'dealing' && reelState.motion === 'stopped') puffs.push({ id: nextId++, reel: i, at: performance.now() });
			before[i] = reelState.motion;
		});
	});
	onMount(() => {
		let raf = requestAnimationFrame(function tick(time) {
			if (puffs.length) {
				now = time;
				if (time - puffs[0].at > MS) puffs = puffs.filter((puff) => time - puff.at <= MS);
			}
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
</script>

<BoardContainer>
	{#each puffs as puff (puff.id)}
		{@const u = Math.max(0, Math.min(1, (now - puff.at) / MS))}
		{@const width = SYMBOL_SIZE * (0.7 + 0.7 * (1 - (1 - u) ** 3))}
		<Sprite key="lkDust" anchor={{ x: 0.5, y: 0.92 }} x={getSymbolX(puff.reel)} y={BOARD_SIZES.height} {width} height={width * RATIO} alpha={0.8 * (1 - u) ** 1.4} />
	{/each}
</BoardContainer>
