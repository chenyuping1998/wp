<script lang="ts">
	import { untrack } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import { BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';
	import { getSymbolX } from '../game/utils';

	/**
	 * The light over the reel that is waited for (`stateGame.teased`): painted, over the grounds of the cells and under what lies on them, so
	 * what falls into it does not cut it up. It goes on quickly, breathes while it is on, and goes out over the reel that has landed while the
	 * next one lights up. Nobody waits for it: `teased` alone says when, this only how it looks.
	 */
	const IN = 0.16;
	const OUT = 0.3;
	const BREATH = { low: 0.8, seconds: 1.3 };

	const context = getContext();
	const reels = Array.from({ length: BOARD_DIMENSIONS.x }, (_, reel) => reel);
	/** how far each is on, 0 to 1 */
	let on = $state(reels.map(() => 0));
	let breath = $state(1);
	let raf = 0;
	let last = 0;
	const step = (now: number) => {
		const past = Math.min(0.05, Math.max(0, now - last) / 1000);
		last = now;
		const { teased } = context.stateGame;
		on = on.map((v, reel) => (reel === teased ? Math.min(1, v + past / IN) : Math.max(0, v - past / OUT)));
		breath = 1 - (1 - BREATH.low) * (0.5 - 0.5 * Math.cos((now / 1000 / BREATH.seconds) * Math.PI * 2));
		raf = teased !== null || on.some((v) => v > 0) ? requestAnimationFrame(step) : 0;
	};
	$effect(() => {
		if (context.stateGame.teased === null) return;
		untrack(() => {
			if (raf) return;
			last = performance.now();
			raf = requestAnimationFrame(step);
		});
	});
	$effect(() => () => cancelAnimationFrame(raf));
	const smooth = (u: number) => u * u * (3 - 2 * u);
</script>

<Container>
	{#each reels as reel (reel)}
		<Sprite key="lkTease" visible={on[reel] > 0} anchor={{ x: 0.5, y: 0 }} x={getSymbolX(reel)} y={0} width={SYMBOL_SIZE} height={BOARD_SIZES.height} alpha={smooth(on[reel]) * breath} />
	{/each}
</Container>
