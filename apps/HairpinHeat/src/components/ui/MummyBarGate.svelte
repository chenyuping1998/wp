<script lang="ts">
	/**
	 * Mounts the bet bar (MummyBar.svelte) once the hud_1206 kit's measurements are in (game/hudSlices.svelte.ts
	 * fetches static/.../hud_1206/slices.json at run time: a JS import of a static/ file is refused). The Container
	 * is mounted at once, so the bar keeps its place among the stage's children (nothing sorts by zIndex) even if
	 * the numbers arrive after the scene has mounted.
	 */
	import type { LayoutUiProps } from 'components-ui-pixi';
	import { Container } from 'pixi-svelte';
	import MummyBar from './MummyBar.svelte';
	import { hudSlices } from '../../game/hudSlices.svelte';

	const props: LayoutUiProps = $props();
</script>

<Container label="hh-bar-gate">
	{#if hudSlices.data}
		<MummyBar {...props} slices={hudSlices.data} />
	{/if}
</Container>
