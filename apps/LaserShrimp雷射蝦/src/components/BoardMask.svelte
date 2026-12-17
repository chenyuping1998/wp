<script lang="ts">
	import { Rectangle } from 'pixi-svelte';
	import { BOARD_SIZES, CELL_W } from '../game/constants';
</script>

<!-- wide enough sideways that a popping symbol is not clipped at the edge reels -->
<Rectangle isMask x={-CELL_W} width={BOARD_SIZES.width + CELL_W * 2} height={BOARD_SIZES.height} />
