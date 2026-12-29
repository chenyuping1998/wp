<script lang="ts">
	import SymbolSprite from './SymbolSprite.svelte';
	import SymbolWinAnim from './SymbolWinAnim.svelte';
	import { getSymbolInfo } from '../game/utils';
	import type { SymbolState, RawSymbol } from '../game/types';

	type Props = {
		state: SymbolState;
		rawSymbol: RawSymbol;
		oncomplete?: () => void;
		/** it is falling: no idle, no act */
		moving?: boolean;
		/** how hard it lands */
		impact?: number;
		/** its place on the board: the phase of its idle, the slot of its burst */
		cell?: { reel: number; row: number };
		/** counts how often its number has changed since it is here */
		raised?: number;
		/** another cell pays: this one steps back */
		dim?: boolean;
	};

	const props: Props = $props();
	const symbolInfo = $derived(getSymbolInfo({ rawSymbol: props.rawSymbol, state: props.state }));
</script>

{#if props.state === 'win'}
	<SymbolWinAnim {symbolInfo} symbolName={props.rawSymbol.name} value={props.rawSymbol.value} cell={props.cell} oncomplete={props.oncomplete} />
{:else}
	<SymbolSprite
		{symbolInfo}
		symbolName={props.rawSymbol.name}
		moving={props.moving}
		landing={props.state === 'land'}
		impact={props.impact}
		cell={props.cell}
		value={props.rawSymbol.spent ? undefined : props.rawSymbol.value}
		spent={props.rawSymbol.spent}
		raised={props.raised}
		dim={props.dim}
		oncomplete={props.oncomplete}
	/>
{/if}
