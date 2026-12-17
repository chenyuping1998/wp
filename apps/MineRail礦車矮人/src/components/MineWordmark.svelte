<script lang="ts">
	import { Sprite } from 'pixi-svelte';
	import { WORDMARKS } from '../game/wordmarks';

	type Props = { text: string; x?: number; y?: number; width: number; height: number; alpha?: number };
	const props: Props = $props();
	const art = $derived(WORDMARKS[props.text]);
	const w = $derived(art ? Math.min(props.width, props.height * art.aspect) : 0);
</script>

{#if art}
	<Sprite key={art.key} label={art.key} anchor={0.5} x={props.x ?? 0} y={props.y ?? 0}
		width={w} height={w / art.aspect} alpha={props.alpha ?? 1} />
{/if}
