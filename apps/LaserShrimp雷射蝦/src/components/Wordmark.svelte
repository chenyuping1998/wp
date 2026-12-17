<script lang="ts">
	// The LASER SHRIMP wordmark: top-left on wide screens, top-centre in
	// portrait. Every 8 s a narrow glint crosses it — once, then it rests.
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { wordmarkPlacement } from '../game/stateLayout';
	import { reducedMotion } from '../game/motion';

	let { visible }: { visible: boolean } = $props();
	const ART = { width: 720, height: 261 };

	let now = $state(0);
	onMount(() => {
		let frame = 0;
		const tick = (t: number) => {
			if (!reducedMotion()) now = t / 1000;
			frame = requestAnimationFrame(tick);
		};
		frame = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(frame);
	});

	const at = $derived(wordmarkPlacement());
	const scale = $derived(at.scale);
	const sweep = $derived(((now % 8) / 0.9) * 1.6 - 0.3);
</script>

<Container x={at.x} y={at.y} alpha={visible ? 1 : 0}>
	<Sprite key="wordmark" anchor={0.5} {scale} />
	{#if sweep > -0.3 && sweep < 1.3}
		<!-- the glint is clipped to the letters by the wordmark's own alpha -->
		<Container>
			<Sprite key="wordmark" anchor={0.5} {scale} isMask />
			<Graphics
				blendMode="add"
				alpha={0.55 * Math.sin(Math.min(1, Math.max(0, sweep)) * Math.PI)}
				draw={(g) => {
					const w = ART.width * scale;
					const h = ART.height * scale;
					const x = -w / 2 + sweep * w;
					g.poly([x - 14, -h * 0.5, x + 6, -h * 0.5, x - 6, h * 0.5, x - 26, h * 0.5]).fill({ color: 0xfff3c4, alpha: 0.6 });
				}}
			/>
		</Container>
	{/if}
</Container>
