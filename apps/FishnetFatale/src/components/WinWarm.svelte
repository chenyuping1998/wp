<script lang="ts">
	/**
	 * 12-15: under WebGL the first win of a session froze one frame for 402 ms (probe
	 * new-games/fishnet-fatale/qa/1214-ai-audit/cast_smooth/probe/desk_webgl_cpu1.json, book 6996: about 2.1 s after the
	 * spin press, as the first winners start acting; WebGPU 18 ms at the same moment). It is the first time the GPU
	 * draws a winner; most likely the shine sweep, masked by the symbol's own picture (SymbolArtMesh: a sprite mask,
	 * which WebGL draws through a filter and an offscreen texture it sets up on first use), with the glow, the
	 * rhinestone glints, the lit card and the act drawings uploaded then too. This draws one winner of every kind once,
	 * exactly as SymbolWinAnim does, at 1 % on the intro cards (after loading, before "press to continue"), so that
	 * setup happens on a screen that is standing still. Measured after (12-15, same probe, two runs): the first round's
	 * longest frame 22 ms (one run had a lone 85 ms frame with no upload in it, not in the other).
	 * Same pattern as the Ahoy Sweetheart / Yacht Party BonusSpinWarm (12-15).
	 */
	import { onMount } from 'svelte';
	import { Container } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import SymbolWinAnim from './SymbolWinAnim.svelte';
	import { SYMBOL_INFO_MAP, SYMBOL_SIZE } from '../game/constants';

	const NAMES = ['H1', 'H2', 'H3', 'H4', 'L1'] as const;
	const WARM_MS = 1600; // the longest act (a whole mark) runs through every drawing
	let on = $state(true);
	onMount(() => {
		const t = setTimeout(() => (on = false), WARM_MS);
		return () => clearTimeout(t);
	});
</script>

{#if on}
	<MainContainer>
		<Container x={SYMBOL_SIZE * 2} y={SYMBOL_SIZE * 2} alpha={0.01}>
			{#each NAMES as name, i (name)}
				<SymbolWinAnim {name} symbolInfo={SYMBOL_INFO_MAP[name].win} x={i * SYMBOL_SIZE} y={0} />
			{/each}
		</Container>
	</MainContainer>
{/if}
