<script lang="ts">
	// GoldText for an amount that rolls: same look, but a character is only drawn the first time it is needed
	// (game/goldGlyphs.ts).
	import { onMount } from 'svelte';
	import { BaseSprite, Container, getContextApp } from 'pixi-svelte';
	import GoldText from './GoldText.svelte';
	import { canSetByGlyph, goldGlyph, setLine } from '../game/goldGlyphs';

	const props: { text: string; fontSize: number; y?: number; maxWidth?: number; maxHeight?: number } = $props();
	const app = getContextApp();
	let fontsReady = $state(false);
	onMount(() => { void document.fonts?.ready.then(() => { fontsReady = true; }); });
	const renderer = $derived(app.stateApp.pixiApplication?.renderer);
	const line = $derived.by(() => { void fontsReady; return setLine(props.text, props.fontSize); });
	const fit = $derived.by(() => {
		const effects = 2 * Math.max(4, props.fontSize * 0.15);
		return Math.min(1, (props.maxWidth ?? Infinity) / (line.width + effects), (props.maxHeight ?? Infinity) / (line.height + effects));
	});
	const glyphs = $derived(renderer && canSetByGlyph(props.text) ? [...props.text].map((char) => goldGlyph(renderer, char, props.fontSize)) : null);
</script>

{#if glyphs}
	<Container y={props.y ?? 0} scale={fit}>
		<Container label="Outline">
			{#each glyphs as glyph, i (i)}<BaseSprite texture={glyph.under} anchor={0.5} x={line.at[i]} />{/each}
		</Container>
		<Container label="Face">
			{#each glyphs as glyph, i (i)}<BaseSprite texture={glyph.face} anchor={0.5} x={line.at[i]} />{/each}
		</Container>
	</Container>
{:else}
	<GoldText text={props.text} fontSize={props.fontSize} y={props.y} maxWidth={props.maxWidth} maxHeight={props.maxHeight} />
{/if}
