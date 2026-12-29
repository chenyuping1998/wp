<script lang="ts">
	import { BIRD_ART } from '../game/artMetrics';
	import { BIRD } from '../game/seatLayout';
	import { swanDraw } from '../game/swanWake';
	import WarpSprite from './WarpSprite.svelte';

	/** the swan in her seat, as awake as `wake` says; (0, 0) is where she sits. `big` = the drawings for the close-up */
	const props: { wake: number; big?: boolean } = $props();
	const draw = $derived(swanDraw(props.wake));
	const height = (BIRD * BIRD_ART.h) / BIRD_ART.size;
</script>

<WarpSprite key={`swBird_swan_${draw.pose}${props.big ? '_big' : ''}`} y={height / 2 - BIRD} width={BIRD} {height} warp={draw.warp} />
