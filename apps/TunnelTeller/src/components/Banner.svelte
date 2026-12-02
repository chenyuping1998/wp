<script lang="ts">
	/** A short banner over the scene (MAX WIN when the cap is reached). */
	import { Container, Graphics, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { MainContainer } from 'components-layout';
	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock, progress } from '../game/clock.svelte';
	import { GREY } from '../game/constants';
	import { GAME_FONT } from '../game/fonts';
	import { gameText } from '../game/i18nText';

	const context = getContext();
	const main = $derived(context.stateLayoutDerived.mainLayout());
	const p = $derived(fx.banner ? progress(clock.now, fx.banner.start, fx.banner.end) : 0);
	const scale = $derived(p < 0.1 ? 0.6 + 4 * p : 1);
</script>

{#if fx.banner}
	<MainContainer>
		<Container x={main.width / 2} y={main.height * 0.4} {scale} alpha={p > 0.85 ? (1 - p) / 0.15 : 1}>
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					g.roundRect(-300, -70, 600, 140, 26);
					g.fill({ color: GREY.ink, alpha: 0.92 });
					g.roundRect(-300, -70, 600, 140, 26);
					g.stroke({ width: 6, color: GREY.paper });
				}}
			/>
			<Text anchor={0.5} text={gameText('maxWin')} style={{ fontFamily: GAME_FONT, fontWeight: '800', fontSize: 84, fill: GREY.paper }} />
		</Container>
	</MainContainer>
{/if}
