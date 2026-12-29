<script lang="ts">
	import { stateUrlDerived } from 'state-shared';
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
	import { TITLE_FONT, spacingFor } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import { ink, fitInk } from '../game/inkCentre';
	import { drawnTable } from '../game/drawnTime';

	const context = getContext();
	const main = $derived(context.stateLayoutDerived.mainLayout());
	const p = $derived(fx.banner ? progress(clock.now, fx.banner.start, fx.banner.end) : 0);
	// 12-14 (hand-drawn timing): the plate lands as five drawings on twos (small, nearly, over, a touch over, rest)
	// and leaves in two (a touch larger, small) and a cut; it grew on a straight line and faded out
	const IN = [0.6, 0.9, 1.08, 1.02];
	const scale = $derived.by(() => {
		if (!fx.banner) return 1;
		const left = fx.banner.end - clock.now;
		// 12-16: the same sizes, glided through every frame (it jumped from drawing to drawing)
		if (left < 2000 / 12) {
			const k = 1 - Math.max(0, left) / (2000 / 12);
			return k < 0.5 ? 1 + 0.12 * k : 1.06 - (k - 0.5) * 2 * 0.44;
		}
		return drawnTable(IN, Math.max(0, clock.now - fx.banner.start) / 1000, 2, 1);
	});
	const PLATE_W = 1000;
	const PLATE_H = 360;
	const FIELD = { y: -3, w: 600, h: 84 };
	const style = { fontFamily: TITLE_FONT, fontWeight: '800' as const, fontSize: 96, fill: GREY.ink, stroke: { color: GREY.paper, width: 6, join: 'round' as const }, letterSpacing: spacingFor(stateUrlDerived.lang(), 4) };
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
		<Container x={main.width / 2} y={main.height * 0.4} scale={scale * fit} visible={p < 1}>
			<Sprite key="ttWinTier4" anchor={0.5} width={PLATE_W} height={PLATE_H} />
			<Text anchor={0.5} x={at.x} y={at.y} scale={at.k} text={words} style={style} />
		</Container>
	</MainContainer>
{/if}
