<script lang="ts">
	import { Sprite } from 'pixi-svelte';

	import { BOARD_SIZES } from '../game/constants';
	import BoardContainer from './BoardContainer.svelte';

	const HEIGHT = 20;
</script>

<!-- the moulding between the bidders and the reels: a pushed row comes in from behind it -->
<BoardContainer>
	<Sprite key="swBoardRail" anchor={{ x: 0.5, y: 0.5 }} x={BOARD_SIZES.width / 2} y={-2} width={BOARD_SIZES.width * 1.02} height={HEIGHT} />
</BoardContainer>
