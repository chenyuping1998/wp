<script lang="ts">
	import SymbolSprite from './SymbolSprite.svelte';
	import SymbolWinAnim from './SymbolWinAnim.svelte';
	import { getSymbolInfo } from '../game/utils';
	import type { SymbolState, RawSymbol } from '../game/types';

	/** One cell of the board, by what its reel symbol is doing: SymbolWinAnim while it pays, else SymbolSprite. */
	type Props = {
		x?: number;
		y?: number;
		state: SymbolState;
		rawSymbol: RawSymbol;
		/** the reel symbol itself (its landing act stays with it) */
		id?: object;
		/** the reel's landing is over (SymbolSprite) */
		onsettled?: () => void;
		/** resolves the win this symbol is in (SymbolWinAnim calls it once, done or cut short) */
		onwon?: () => void;
		/** reel speed: 1 spinning, 0.3 bouncing back from the stop */
		blur?: number;
		cell?: { reel: number; row: number };
		/** another cell is paying: this one steps back */
		dim?: boolean;
	};

	const props: Props = $props();
	const symbolInfo = $derived(getSymbolInfo({ rawSymbol: props.rawSymbol, state: props.state }));
</script>

{#if props.state === 'win'}
	<SymbolWinAnim {symbolInfo} symbolName={props.rawSymbol.name} cell={props.cell} x={props.x} y={props.y} onwon={props.onwon} />
{:else}
	<SymbolSprite
		{symbolInfo}
		symbolName={props.rawSymbol.name}
		id={props.id}
		x={props.x}
		y={props.y}
		blur={props.state === 'spin' ? (props.blur ?? 1) : 0}
		landing={props.state === 'land'}
		cell={props.cell}
		dim={props.dim}
		onsettled={props.onsettled}
	/>
{/if}
