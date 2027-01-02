<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { stateUi } from 'state-shared';

	import { getContext } from '../game/context';
	import { landscapeLogoBox, portraitBand, portraitLogoBox } from '../game/cornerLogo';
	import { stateGame } from '../game/stateGame.svelte';

	/**
	 * The game logo (hud/logo.png, 1368x885) in the corner, canvas px.
	 *
	 * Landscape: top left, under the clock line, in the band left of the board;
	 * it may reach over the frame's own wooden border (as in the approved style
	 * frame) but never over the board's opening. Portrait: the left half of the
	 * strip above the board. Stands down while the free-game counter needs the
	 * same slot, and when it would be smaller than MIN_WIDTH.
	 */
	const context = getContext();
	// placement and minimum width: cornerLogo.landscapeLogoBox (shared with the bar's replay panel)

	const box = $derived.by(() => {
		if (stateUi.freeSpinCounterShow || stateGame.gameType === 'freegame') return null;
		const band = portraitBand(context);
		if (band) return portraitLogoBox(band, { left: 0, top: 0, right: 1, bottom: 1 });
		return landscapeLogoBox(context);
	});
</script>

<!-- it comes back after the free games under the transition's cover: the container keeps it from coming out on top -->
<Container>
	{#if box}
		<Sprite key="bbLogo" anchor={0.5} x={box.x} y={box.y} width={box.width} height={box.height} />
	{/if}
</Container>
