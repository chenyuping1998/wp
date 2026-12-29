<script lang="ts">
	import { Rectangle } from 'pixi-svelte';

	import { BOARD_SIZES } from '../game/constants';
</script>

<!-- the reels only: the seats stand above it, and a pushed row leaves and enters under it -->
<Rectangle isMask x={0} y={0} width={BOARD_SIZES.width} height={BOARD_SIZES.height} />
