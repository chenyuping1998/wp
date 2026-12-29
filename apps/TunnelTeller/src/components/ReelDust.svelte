<script lang="ts">
	/**
	 * Grit off a reel's floor as it lands (impact.ts dust; Wild Alchemy's ReelDust is the model): two small
	 * puffs of the painted dust cloud (ttFxPuff) rolling out from the reel's foot and a few gold grains
	 * (ttBgGrain) hopping up, all inside the reel window (the mask is always mounted: a pixi-svelte mask
	 * that unmounts leaves its parent's mask dangling). Board units; drawn by Board.svelte over the reels.
	 */
	import { Container, Rectangle, Sprite } from 'pixi-svelte';
	import { fx } from '../game/stateFx.svelte';
	import { clock } from '../game/clock.svelte';
	import { DUST_S } from '../game/impact';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { onBeat } from '../game/drawnTime';

	const C = SYMBOL_SIZE;
	const now = $derived(clock.now);
	const live = $derived(fx.dust.filter((d) => now >= d.start && now - d.start < DUST_S * 1000));
	/** deterministic scatter per puff and grain */
	const rnd = (id: number, k: number) => {
		const x = Math.sin(id * 12.9898 + k * 78.233) * 43758.5453;
		return x - Math.floor(x);
	};
	const GRAINS = [0, 1, 2, 3];
</script>

<Container>
	<Rectangle isMask width={BOARD_SIZES.width} height={BOARD_SIZES.height} />
	{#each live as d (d.id)}
		<!-- 12-14 (hand-drawn timing): five drawings on twos from the landing; the puffs roll out and then shrink
		     away, the grains hop and shrink - nothing fades in or out -->
		{@const p = onBeat((now - d.start) / 1000, 2) / DUST_S}
		{@const out = 1 - (1 - p) ** 2}
		{@const gone = p > 0.55 ? 1 - ((p - 0.55) / 0.45) * 0.75 : 1}
		<Container x={(d.reel + 0.5) * C} y={BOARD_SIZES.height}>
			{#each [-1, 1] as side (side)}
				<Sprite
					key="ttFxPuff"
					anchor={{ x: 0.5, y: 0.75 }}
					x={side * C * (0.14 + 0.24 * out) * d.size}
					y={-C * 0.03 - C * 0.1 * out * d.size}
					scale={{ x: (-side * C * (0.3 + 0.2 * out) * d.size * gone) / 415, y: (C * (0.26 + 0.2 * out) * d.size * gone) / 410 }}
					alpha={0.8}
				/>
			{/each}
			{#each GRAINS as g (g)}
				{@const vx = (rnd(d.id, g) - 0.5) * 2.2 * C}
				{@const vy = -(0.9 + 0.8 * rnd(d.id, g + 7)) * C * Math.min(1.4, d.size)}
				{@const t = p * DUST_S}
				<Sprite
					key="ttBgGrain"
					anchor={0.5}
					x={vx * t}
					y={-C * 0.04 + vy * t + 0.5 * 7 * C * t * t}
					rotation={t * (6 + 8 * rnd(d.id, g + 3))}
					width={C * 0.09 * (0.8 + 0.5 * rnd(d.id, g + 5)) * gone}
					height={C * 0.075 * (0.8 + 0.5 * rnd(d.id, g + 5)) * gone}
				/>
			{/each}
		</Container>
	{/each}
</Container>
