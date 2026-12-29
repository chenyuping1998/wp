<script lang="ts">
	import { onMount } from 'svelte';
	import { Sprite } from 'pixi-svelte';

	import { BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';

	/** a puff at the foot of a reel in the frame it stops, and of all five when a pushed board comes down */
	const context = getContext();
	const MS = 380;
	const RATIO = 207 / 482;
	let puffs = $state<{ id: number; reel: number; at: number }[]>([]);
	let now = $state(0);
	let nextId = 0;
	const before: string[] = [];
	$effect(() => {
		context.stateGame.board.forEach((reel, i) => {
			const motion = reel.reelState.pushing ? 'pushing' : reel.reelState.motion;
			if ((before[i] === 'spinning' && motion === 'bouncing') || (before[i] === 'pushing' && motion !== 'pushing')) {
				puffs.push({ id: nextId++, reel: i, at: performance.now() });
			}
			before[i] = motion;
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
		<Sprite key="fxDust" anchor={{ x: 0.5, y: 0.92 }} x={getSymbolX(puff.reel)} y={BOARD_SIZES.height} {width} height={width * RATIO} tint={0xf3e7cf} alpha={0.8 * (1 - u) ** 1.4} />
	{/each}
</BoardContainer>
