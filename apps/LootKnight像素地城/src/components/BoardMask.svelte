<script lang="ts">
	import { Graphics } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, SYMBOL_WIDTH } from '../game/constants';

	/**
	 * The board's window. A reel at rest has half a cell of headroom over it: the landing acts leap, and those of the
	 * top row were cut flat at the frame (12-25). Nothing else can show there, the tile above the window is not drawn
	 * while the reel stands in its place (SymbolWrap `parked`); the moment the strip moves the window is shut again.
	 */
	const context = getContext();
	const HEADROOM = SYMBOL_SIZE / 2;
	const inPlace = $derived(
		context.stateGame.board.reduce((bits, reel, i) => {
			const { motion, symbols } = reel.reelState;
			const rest = motion === 'stopped' && symbols.length > 0 && Math.abs(symbols[0].symbolY() + SYMBOL_SIZE / 2) < 0.5;
			return rest ? bits | (1 << i) : bits;
		}, 0),
	);
	const height = $derived(context.stateGameDerived.boardLayout().height);
</script>

<Graphics
	isMask
	draw={(g) => {
		context.stateGame.board.forEach((_, i) => {
			const over = inPlace & (1 << i) ? HEADROOM : 0;
			g.rect(i * SYMBOL_WIDTH, -over, SYMBOL_WIDTH, height + over);
		});
		g.fill(0xffffff);
	}}
/>
