<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	/** A handful of stars thrown out of one point. Plays once and reports back. */
	const props: { x?: number; y?: number; scale?: number; delay?: number; oncomplete?: () => void } = $props();
	const DURATION = 850;
	const TINTS = [0xffd978, 0xfff3cf, 0xe0a52e, 0xf08a6a];
	const sparks = Array.from({ length: 14 }, (_, i) => ({
		angle: (i / 14) * Math.PI * 2 + (Math.random() - 0.5) * 0.5,
		speed: 150 + Math.random() * 130,
		size: 26 + Math.random() * 26,
		life: 0.55 + Math.random() * 0.3,
		tint: TINTS[i % 4],
		spin: (Math.random() - 0.5) * 6,
		delay: Math.random() * 0.09,
	}));

	let t = $state(-1);
	onMount(() => {
		const start = performance.now() + (props.delay ?? 0);
		let raf = requestAnimationFrame(function tick(now) {
			t = now < start ? -1 : Math.min(1, (now - start) / DURATION);
			if (t >= 1) return props.oncomplete?.();
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
	const s = $derived(props.scale ?? 1);
	const open = $derived(1 - (1 - Math.min(1, t * 3)) ** 3);
</script>

{#if t >= 0 && t < 1}
	<Container x={props.x ?? 0} y={props.y ?? 0}>
		<Sprite key="swWinBurst" anchor={0.5} width={230 * s * open} height={230 * s * open} rotation={t * 0.4} alpha={(1 - t) ** 1.4} />
		{#each sparks as spark, i (i)}
			{@const at = Math.max(0, (t * DURATION) / 1000 - spark.delay)}
			{@const p = at / spark.life}
			{#if p > 0 && p < 1}
				<Sprite
					key="fxStar"
					anchor={0.5}
					x={Math.cos(spark.angle) * spark.speed * at * s}
					y={(Math.sin(spark.angle) * spark.speed * at + 130 * at * at) * s}
					width={spark.size * s * (1 - p * 0.6)}
					height={spark.size * s * (1 - p * 0.6)}
					rotation={spark.angle + spark.spin * at}
					tint={spark.tint}
					alpha={p < 0.12 ? p / 0.12 : 1 - (p - 0.12) / 0.88}
				/>
			{/if}
		{/each}
	</Container>
{/if}
