<script lang="ts">
	/**
	 * The pool of light on a big reply card that got away (fx.plaqueMiss; the handler in bookEventHandlerMap also
	 * lights her through winLit, so the rest of the board dims): a slow ray burst and a ring, tier 4 wider. Drawn in
	 * Board.svelte between the dimmed board and the lit cells, so the light sits behind her and she stays in view;
	 * her plaque lifting off is drawn over everything by YachtFx.
	 */
	import { Sprite } from 'pixi-svelte';
	import { fx } from '../game/stateFx.svelte';
	import { clock } from '../game/clock.svelte';
	import { SYMBOL_SIZE } from '../game/constants';

	const S = SYMBOL_SIZE;
	const miss = $derived(fx.plaqueMiss);
	const age = $derived(miss ? (clock.now - miss.start) / 1000 : -1);
	/** in over 0.15 s, out over the 0.2 s after the hold */
	const light = $derived(miss && age >= 0 ? Math.max(0, Math.min(1, age / 0.15, 1 - (age - miss.hold) / 0.2)) : 0);
</script>

{#if miss && light > 0}
	{#each miss.cells as c (`${c.reel},${c.row}`)}
		{@const ring = S * (c.tier >= 4 ? 1.7 : 1.4)}
		<Sprite key="ypBurst" anchor={0.5} x={S * (c.reel + 0.5)} y={S * (c.row + 0.5)} width={ring * 1.15} height={ring * 1.15} rotation={age * 0.5} alpha={0.7 * light} />
		<Sprite key="ypRing" anchor={0.5} x={S * (c.reel + 0.5)} y={S * (c.row + 0.5)} width={ring} height={ring} rotation={-age * 0.9} alpha={light} />
	{/each}
{/if}
