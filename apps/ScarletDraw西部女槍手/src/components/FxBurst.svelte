<script lang="ts">
	// A shot fired into the air behind something: the V of powder, sparks and ribbon (fx/burst), once.
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import Cel from './Cel.svelte';

	const props: { x?: number; y?: number; scale?: number; delay?: number; flavour?: 'gold' | 'jungle'; oncomplete?: () => void } = $props();
	const MS = 820;
	const scale = $derived(props.scale ?? 1);
	let t = $state(-1);
	onMount(() => {
		const start = performance.now() + (props.delay ?? 0);
		const timer = setInterval(() => {
			t = Math.min(1, (performance.now() - start) / MS);
			if (t >= 1) { clearInterval(timer); props.oncomplete?.(); }
		}, 16);
		return () => clearInterval(timer);
	});
</script>

{#if t >= 0 && t < 1}
	<Container x={props.x ?? 0} y={props.y ?? 0}>
		<Sprite key="bloomGlow" anchor={0.5} width={190 * scale} height={150 * scale} tint={0xffa04a} alpha={0.4 * Math.sin(Math.PI * Math.min(1, t * 1.5)) ** 1.5} blendMode="add" />
		<Cel key="sdBurst" {t} anchor={{ x: 0.5, y: 0.72 }} y={30 * scale} width={230 * scale} />
	</Container>
{/if}
