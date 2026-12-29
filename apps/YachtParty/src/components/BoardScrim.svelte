<script lang="ts">
	import { MainContainer } from 'components-layout';
	import { Container, Rectangle } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { GREY } from '../game/constants';

	const props: { alpha: number } = $props();
	const context = getContext();
	const main = $derived(context.stateLayoutDerived.mainLayout());
</script>

<MainContainer>
	<Container>
		<!-- 12-13 (v12 rejected, Low quality assets; Tunnel Teller's 12-11 fix): the whole screen dims behind a big win
		     or a panel; the hard-edged box over the board read as a black mask -->
		<Rectangle x={-main.width} y={-main.height} width={main.width * 3} height={main.height * 3} backgroundColor={GREY.ink} alpha={props.alpha * 0.85} />
	</Container>
</MainContainer>
