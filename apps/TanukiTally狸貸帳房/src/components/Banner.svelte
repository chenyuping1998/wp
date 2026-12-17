<script lang="ts">
	/**
	 * A short banner over the scene (MAX WIN when the cap is reached). On the game's own painted plate (the
	 * fourth big-win tier's gold band; 2026-12-02 — before, a code-drawn ink rounded rectangle with a paper
	 * stroke, "border effects"). The words are ink-centred on the band's clean gold field (BigWin's tier-4
	 * amount box: plate px 1000 x 360 from the centre, y -3, 600 x 84).
	 */
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock, progress } from '../game/clock.svelte';
	import { GREY } from '../game/constants';
	import { GAME_FONT } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import { ink, fitInk } from '../game/inkCentre';

	const context = getContext();
	const main = $derived(context.stateLayoutDerived.mainLayout());
	const p = $derived(fx.banner ? progress(clock.now, fx.banner.start, fx.banner.end) : 0);
	const scale = $derived(p < 0.1 ? 0.6 + 4 * p : 1);
	const PLATE_W = 1000;
	const PLATE_H = 360;
	const FIELD = { y: -3, w: 600, h: 84 };
	const style = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: 96, fill: 0xe8b64a, stroke: { color: GREY.ink, width: 8, join: 'round' as const }, letterSpacing: 4 }; // ochre on the indigo signboard (12-05)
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
			<Sprite key="ttWinTier4" anchor={0.5} width={PLATE_W} height={PLATE_H} />
			<Text anchor={0.5} x={at.x} y={at.y} scale={at.k} text={words} style={style} />
		</Container>
	</MainContainer>
{/if}
