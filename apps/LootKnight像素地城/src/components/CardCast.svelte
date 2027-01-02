<script lang="ts">
	import type { Snippet } from 'svelte';
	import { cardActs, type CardAct } from '../game/cardCast';
	import PixelFigure from './PixelFigure.svelte';

	const props: {
		who: 'driver' | 'rival';
		x?: number;
		y?: number;
		height: number;
		act: CardAct;
		alpha?: number;
		fallback: Snippet;
		facing?: 'left' | 'right';
		/** seconds of standing before the last act plays again */
		again?: number;
	} = $props();
</script>

{#key props.who}
	<PixelFigure
		who={props.who}
		x={props.x ?? 0}
		y={props.y ?? 0}
		height={props.height}
		alpha={props.alpha}
		facing={props.facing}
		again={props.again}
		seq={props.act.seq}
		acts={cardActs(props.act)}
	/>
{/key}
