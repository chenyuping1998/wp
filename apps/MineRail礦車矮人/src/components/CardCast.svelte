<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { CardAct } from '../game/cardCast';
	import PixelFigure from './PixelFigure.svelte';

	const props: {
		who: 'driver' | 'rival';
		x?: number;
		y?: number;
		height: number;
		act: CardAct;
		rate?: number;
		alpha?: number;
		fallback: Snippet;
		facing?: 'left' | 'right';
		again?: number;
	} = $props();
	const action = $derived(props.act.clip === 'win_big' ? 'celebrate' : props.act.clip === 'watch' ? 'react' : 'idle');
</script>

<PixelFigure
	who={props.who}
	x={props.x ?? 0}
	y={props.y ?? 0}
	height={props.height}
	alpha={props.alpha}
	facing={props.facing}
	rate={props.rate}
	repeat={props.again}
	seq={props.act.seq}
	{action}
/>

