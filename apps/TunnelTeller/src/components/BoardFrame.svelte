<script lang="ts">
	/** The base board's housing, placeholder art (ttBoardFrame), drawn around the board at FRAME_SCALE. */
	import { Sprite } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { FRAME_SCALE } from '../game/stageLayout';
	import { BOARD_SIZES } from '../game/constants';

	const context = getContext();
	const layout = $derived(context.stateGameDerived.boardLayout());
</script>

<Sprite
	key="ttBoardFrame"
	anchor={0.5}
	x={layout.x}
	y={layout.y}
	width={BOARD_SIZES.width * FRAME_SCALE * layout.scale}
	height={BOARD_SIZES.height * FRAME_SCALE * layout.scale}
/>
