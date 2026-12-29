<script lang="ts">
	/**
	 * A short banner over the scene (MAX WIN when the cap is reached). On the game's own painted plate (the
	 * MEGA tier's, ypWinTier4: 12-13 the ship's-wheel plate of art 2026-12-13-cards-transitions). The words are
	 * ink-centred on its empty cream field (BigWin's tier-4 title box: plate px 1000 x 365 from the centre, y 17,
	 * 500 x 66).
	 */
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock, progress } from '../game/clock.svelte';
	import { GREY } from '../game/constants';
	import { stateUrlDerived } from 'state-shared';
	import { GAME_FONT, spacingFor } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import { ink, fitInk } from '../game/inkCentre';

	const context = getContext();
	const main = $derived(context.stateLayoutDerived.mainLayout());
	const p = $derived(fx.banner ? progress(clock.now, fx.banner.start, fx.banner.end) : 0);
	const scale = $derived(p < 0.1 ? 0.6 + 4 * p : 1);
	const PLATE_W = 1000;
	const PLATE_H = 365;
	const FIELD = { y: 17, w: 500, h: 66 };
	const style = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: 96, fill: 0xd2483c, stroke: { color: GREY.ink, width: 10, join: 'round' as const }, letterSpacing: spacingFor(stateUrlDerived.lang(), 4) };
	const words = $derived(gameText('maxWin'));
	const at = $derived.by(() => {
		const i = ink(words || ' ', style);
		const k = fitInk(i, FIELD.w, FIELD.h);
		return { x: i.x * k, y: FIELD.y + i.y * k, k };
	});
	/** the plate fits the main layout's width with a margin (portrait is narrow) */
	const fit = $derived(Math.min(1, (main.width * 0.9) / PLATE_W));
</script>

{#if fx.banner}
	<MainContainer>
		<Container x={main.width / 2} y={main.height * 0.4} scale={scale * fit} alpha={p > 0.85 ? (1 - p) / 0.15 : 1}>
			<Sprite key="ypWinTier4" anchor={0.5} width={PLATE_W} height={PLATE_H} />
			<Text anchor={0.5} x={at.x} y={at.y} scale={at.k} text={words} style={style} />
		</Container>
	</MainContainer>
{/if}
