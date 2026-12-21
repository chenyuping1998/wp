<script lang="ts">
	// The three loading-screen panels' art (2026-12-20, replaces FangIntroIllustration's two wheels): the Moon Respin
	// (two Scatters held in moonlight), Vesper's vine climbing a reel into WILDS, Isolde's potions. Built from the
	// game's own props (design/build_bloom_fx.py); one small move each, then still.
	import { Container, Sprite } from 'pixi-svelte';

	const props: { index: number; width: number; height: number; elapsed: number; reducedMotion: boolean } = $props();
	const u = $derived(Math.min(props.width / 1.18, props.height));
	const t = $derived(props.reducedMotion ? 99 : props.elapsed / 1000);
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const ease = (v: number) => 1 - (1 - clamp(v)) ** 3;
	// panel 0: two Scatters, the moonlight comes down on them
	const moon = $derived(ease((t - 0.9) / 0.6));
	// panel 1: a vine climbs three cells, each turns WILD as it passes
	const vine = $derived(clamp((t - 1.3) / 1.1) * 3);
	// panel 2: three potions drop in, one after the other
	const drop = (i: number) => ease((t - 1.6 - i * 0.22) / 0.4);
	const POTIONS = [
		{ art: 'bloomPotion2', px: -0.34, py: 0.12 },
		{ art: 'bloomPotion3', px: 0, py: -0.06 },
		{ art: 'bloomPotion5', px: 0.34, py: 0.12 },
	];
</script>

<Container x={props.width / 2} y={props.height / 2}>
	{#if props.index === 0}
		{#each [-1, 1] as side (side)}
			<!-- 12-20 on the ivory card an added beam would vanish: a cool blue pane of light instead -->
			<Sprite key="bloomMoonlock" anchor={0.5} x={side * u * 0.3} width={u * 0.34} height={u * 0.98} alpha={0.75 * moon} tint={0x8ea6e0} />
			<Sprite key="gbS" anchor={0.5} x={side * u * 0.3} width={u * 0.36} height={u * 0.36} />
		{/each}
	{:else if props.index === 1}
		{#each [0, 1, 2] as n (n)}
			{@const y = u * 0.32 - n * u * 0.32}
			{@const part = clamp(vine - n)}
			<Sprite key={part >= 1 ? 'gbW' : 'gbL2'} anchor={0.5} y={y} width={u * 0.3} height={u * 0.3} />
			{#if part > 0}
				<Sprite
					key={n === 0 ? 'bloomVineRoot' : n === 2 ? 'bloomVineTop' : 'bloomVineSeg'}
					anchor={{ x: 0.5, y: 1 }}
					y={y + u * 0.16}
					width={u * 0.3 * (n === 2 ? 0.41 : 0.93)}
					height={u * 0.32 * part}
					alpha={1 - clamp((vine - 3.6) / 0.6) * 0.65}
				/>
			{/if}
		{/each}
	{:else}
		{#each POTIONS as p, i (p.art)}
			<Sprite
				key={p.art}
				anchor={0.5}
				x={p.px * u}
				y={p.py * u - (1 - drop(i)) * u * 0.6}
				width={u * 0.36}
				height={u * 0.35}
				alpha={clamp(drop(i) * 3)}
			/>
		{/each}
	{/if}
</Container>
