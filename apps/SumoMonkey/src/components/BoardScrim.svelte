<script lang="ts">
	// Dims the BOARD only (review 2026-11-19 for the big-win plaque; 2026-11-23 for the free-spins cards, which
	// still laid a 50 % black sheet over the whole canvas: the rikishi, the arena and the crowd went grey for
	// the length of every card).
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { Graphics } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';

	type Props = { alpha?: number };
	const props: Props = $props();
	const context = getContext();
	const bl = $derived(context.stateGameDerived.boardLayout());
	const alpha = $derived(props.alpha ?? 0.55);
	const draw = $derived((g: PixiGraphics) => {
		g.clear();
		const sc = bl.scale ?? 1;
		const pad = SYMBOL_SIZE * 0.35 * sc;
		const w = bl.width * sc;
		const h = bl.height * sc;
		g.roundRect(bl.x - w / 2 - pad, bl.y - h / 2 - pad, w + pad * 2, h + pad * 2, SYMBOL_SIZE * 0.2 * sc);
		g.fill({ color: 0x282828, alpha });
	});
</script>

<MainContainer>
	<Graphics {draw} />
</MainContainer>
