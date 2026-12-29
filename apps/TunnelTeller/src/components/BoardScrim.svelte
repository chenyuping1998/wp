<script lang="ts">
	import { MainContainer } from 'components-layout';
	import { Container, Rectangle } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { BOARD_SIZES, BONUS, GREY } from '../game/constants';
	import { FRAME_SCALE } from '../game/stageLayout';

	const props: { alpha: number } = $props();
	const context = getContext();
	const main = $derived(context.stateLayoutDerived.mainLayout());
	const box = $derived.by(() => {
		const bonus = context.stateGame.scene === 'freegame';
		const p = bonus ? context.stateGameDerived.bonusLayout() : context.stateGameDerived.boardLayout();
		const width = (bonus ? BONUS.width : BOARD_SIZES.width * FRAME_SCALE) * p.scale;
		const height = (bonus ? BONUS.height : BOARD_SIZES.height * FRAME_SCALE) * p.scale;
		return { x: p.x - width / 2, y: p.y - height / 2, width, height };
	});
</script>

<MainContainer>
	<Container>
		<!-- 12-11: the whole screen dims (a hard-edged box over the board read as a black mask) -->
		<Rectangle x={-main.width} y={-main.height} width={main.width * 3} height={main.height * 3} backgroundColor={GREY.ink} alpha={props.alpha * 0.85} />
	</Container>
</MainContainer>
