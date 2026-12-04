<script lang="ts">
	/** The base board's housing (ttBoardFrame), drawn around the board at FRAME_SCALE. It takes the reels'
	 *  kick with them (impact.ts kickOffset, also in BoardContainer). */
	import { Sprite } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { FRAME_SCALE } from '../game/stageLayout';
	import { BOARD_SIZES } from '../game/constants';
	import { clock } from '../game/clock.svelte';
	import { kickOffset } from '../game/impact';

	const context = getContext();
	const layout = $derived(context.stateGameDerived.boardLayout());
</script>

<Sprite
	key="ttBoardFrame"
	anchor={0.5}
	x={layout.x}
	y={layout.y + kickOffset(clock.now)}
	width={BOARD_SIZES.width * FRAME_SCALE * layout.scale}
	height={BOARD_SIZES.height * FRAME_SCALE * layout.scale}
/>
