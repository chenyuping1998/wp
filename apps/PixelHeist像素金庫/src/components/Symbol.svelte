<script lang="ts">
	import SymbolSprite from './SymbolSprite.svelte';
	import SymbolWinAnim from './SymbolWinAnim.svelte';
	import { getSymbolInfo } from '../game/utils';
	import type { SymbolState, RawSymbol } from '../game/types';
	import { artNameOf } from '../game/constants';

	type Props = {
		x?: number;
		y?: number;
		state: SymbolState;
		rawSymbol: RawSymbol;
		oncomplete?: () => void;
		loop?: boolean;
		// forwarded to SymbolSprite: reel speed 0..1, and how hard this symbol
		// lands (see ReelSymbol, which knows both the reel motion and the tier)
		blur?: number;
		impact?: number;
		// anticipation lift, while this symbol's reel is being teased
		focus?: { scale: number; bloom: number };
		// board position, for the idle breath's per-cell phase
		cell?: { reel: number; row: number };
		// true while another cell is paying: this one steps back
		dim?: boolean;
		/** false: ReelSymbol draws the card under the board's objects */
		card?: boolean;
	};

	const props: Props = $props();
	const symbolInfo = $derived(getSymbolInfo({ rawSymbol: props.rawSymbol, state: props.state }));
	const isSprite = $derived(symbolInfo.type === 'sprite');
	const isWin = $derived(props.state === 'win');
</script>

{#if isSprite && isWin}
	<!-- Win state for sprite symbols: programmatic scale+glow animation -->
	<SymbolWinAnim
		{symbolInfo}
		symbolName={artNameOf(props.rawSymbol)}
		cell={props.cell}
		card={props.card}
		x={props.x}
		y={props.y}
		oncomplete={props.oncomplete}
	/>
{:else if isSprite}
	<SymbolSprite
		{symbolInfo}
		symbolName={artNameOf(props.rawSymbol)}
		x={props.x}
		y={props.y}
		blur={props.state === 'spin' ? (props.blur ?? 1) : 0}
		landing={props.state === 'land'}
		focus={props.focus}
		cell={props.cell}
		dim={props.dim}
		card={props.card}
		oncomplete={props.oncomplete}
	/>
{/if}
