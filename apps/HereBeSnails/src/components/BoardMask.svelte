<script lang="ts">
	import { Rectangle } from 'pixi-svelte';

	import { BOARD_SIZES } from '../game/constants';
</script>

<!-- the seven reels: what leaves drops out under it, what comes in enters from above it -->
<Rectangle isMask x={0} y={0} width={BOARD_SIZES.width} height={BOARD_SIZES.height} />
