<script lang="ts">
	import SymbolSpine from './SymbolSpine.svelte';
	import SymbolSprite from './SymbolSprite.svelte';
	import SymbolWinAnim from './SymbolWinAnim.svelte';
	import { getSymbolInfo } from '../game/utils';
	import type { SymbolState, RawSymbol } from '../game/types';
	import { getContext } from '../game/context';

	type Props = {
		x?: number;
		y?: number;
		state: SymbolState;
		cell?:{reel:number;row:number};
		idle?:boolean;
		rawSymbol: RawSymbol;
		oncomplete?: () => void;
		loop?: boolean;
		// forwarded to SymbolSprite: reel speed 0..1, and how hard this symbol
		// lands (see ReelSymbol, which knows both the reel motion and the tier)
		blur?: number;
		impact?: number;
	};

	const props: Props = $props();
	const context = getContext();
	const symbolInfo = $derived(getSymbolInfo({ rawSymbol: props.rawSymbol, state: props.state }));
	const isSprite = $derived(symbolInfo.type === 'sprite');
	const isWin = $derived(props.state === 'win');
</script>

{#if props.rawSymbol.watchValue !== undefined}
	<!-- This slot belongs to a multiplier. There is no totem underneath it. -->
{:else if props.state === 'explosion'}
	<!-- Crumble owns the stone fragments; never play the template explosion. -->
{:else if isSprite && isWin}
	<!-- Individual symbol acting, followed by shared petrification/fracture. -->
	<SymbolWinAnim
		{symbolInfo}
		rawSymbol={props.rawSymbol}
		name={props.rawSymbol.name}
		petrify={props.rawSymbol.name !== 'S'}
		x={props.x}
		y={props.y}
		oncomplete={props.oncomplete}
	/>
{:else if isSprite}
	<SymbolSprite
		rawSymbol={props.rawSymbol}
		name={props.rawSymbol.name}
		cell={props.cell}
		idle={props.idle && (props.state==='static'||props.state==='postWinStatic')}
		{symbolInfo}
		x={props.x}
		y={props.y}
		blur={props.state === 'spin' ? (props.blur ?? 1) : 0}
		landing={props.state === 'land'}
		impact={props.impact}
		oncomplete={props.oncomplete}
	/>
{:else}
	<SymbolSpine
		loop={props.loop}
		{symbolInfo}
		x={props.x}
		y={props.y}
		showWinFrame={props.state === 'win' && props.rawSymbol.name !== 'S'}
		listener={{
			complete: props.oncomplete,
			event: (_, event) => {
				if (event.data?.name === 'wildExplode') {
					context.eventEmitter?.broadcast({ type: 'soundOnce', name: 'sfx_wild_explode' });
				}
			},
		}}
	/>
{/if}

<!-- Nothing is drawn over a symbol here: the win amount sits at the group's
     centre (ScatterWins) and Medusa's multiplier lands once per spin
     (MedusaThrow). Printing anything on the symbol would compete with both. -->
