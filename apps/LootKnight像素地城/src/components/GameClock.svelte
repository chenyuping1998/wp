<script lang="ts">
	/** The clock in the top left corner, in the game's pixel face. It stands down where it would touch the board's frame
	 *  (4:3 and the smallest pop-out, self-check 2026-11-14 [195]). */
	import { SvelteDate } from 'svelte/reactivity';

	import { getContext } from '../game/context';
	import { housingRect } from '../game/cornerLogo';
	import { CAPS, dotsWide } from '../game/pixelText';
	import PixelText from './PixelText.svelte';

	const context = getContext();
	const now = new SvelteDate();
	const clock = $derived(now.toLocaleTimeString('en-US', { hour: 'numeric', minute: 'numeric', hour12: false }));
	const EDGE = 12;
	const dot = $derived(context.stateLayoutDerived.canvasSizes().height < 700 ? 1 : 2);
	const housing = $derived(housingRect(context));
	const clear = $derived(housing.left >= EDGE + dotsWide(clock) * dot + 4 || housing.top >= EDGE + CAPS * dot + 4);

	$effect(() => {
		const interval = setInterval(() => now.setTime(Date.now()), 1000);
		return () => clearInterval(interval);
	});
</script>

<PixelText text={clock} x={EDGE} y={EDGE + (CAPS * dot) / 2} anchor={0} {dot} alpha={clear ? 0.85 : 0} edge />
