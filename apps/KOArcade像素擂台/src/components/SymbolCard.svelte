<script lang="ts">
	import { Sprite } from 'pixi-svelte';

	import { SYMBOL_WIDTH, SYMBOL_HEIGHT, CARD_FILL, CARD_FILL_BY_NAME, SYMBOL_CARD } from '../game/constants';
	import { boardLook } from '../game/boardLook';
	import { heroPick } from '../game/heroPick.svelte';

	// 12-02 board-look trial b: the deep cards (only the six pastel ones have a dark version)
	const DARK: Record<string, string> = { bbCardH1: 'bbCardH1Dark', bbCardH2: 'bbCardH2Dark', bbCardH3: 'bbCardH3Dark', bbCardH4: 'bbCardH4Dark', bbCardH5: 'bbCardH5Dark', bbCardL: 'bbCardLDark' };

	/**
	 * The framed card a symbol stands on (review 2026-11-18, "Low quality assets":
	 * frameless stickers on a flat navy board). Static: the object art above it
	 * keeps its own idle acts, landing and win motion; the card only follows the
	 * cell's dimming and an optional brighten.
	 */
	type Props = { name: string; x?: number; y?: number; alpha?: number; tint?: number; scale?: number };
	const props: Props = $props();
	// 12-18 KO Arcade: W is the picked fighter's KO floor tile (cracked boards / ring mat / circuit board; assets.ts
	// points hs<Hero>Tile at sprites/koArcade/mech/w_<fighter>.png), the W symbol itself draws nothing on it
	const TILE: Record<string, string> = { knight: 'hsKnightTile', archer: 'hsArcherTile', mage: 'hsMageTile' };
	const key = $derived(
		props.name === 'W'
			? TILE[heroPick.hero]
			: boardLook === 'b' ? (DARK[SYMBOL_CARD[props.name]] ?? SYMBOL_CARD[props.name]) : SYMBOL_CARD[props.name],
	);
	const fill = $derived(CARD_FILL_BY_NAME[props.name] ?? CARD_FILL);
</script>

{#if key}
	<Sprite
		{key}
		anchor={0.5}
		x={props.x ?? 0}
		y={props.y ?? 0}
		width={SYMBOL_WIDTH * fill.width * (props.scale ?? 1)}
		height={SYMBOL_HEIGHT * fill.height * (props.scale ?? 1)}
		alpha={props.alpha ?? 1}
		tint={props.tint ?? 0xffffff}
	/>
{/if}
