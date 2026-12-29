<script lang="ts">
	import { MainContainer } from 'components-layout';
	import { Container, Sprite, Text } from 'pixi-svelte';

	import { SALE_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { hudLayout } from '../game/hudLayout';
	import { canvasLine } from '../game/i18nText';
	import { INK } from '../game/palette';
	import { say } from '../game/say';
	import NineSlice from './NineSlice.svelte';

	/** WHITE GLOVE SALE: winning lines out of twenty. It starts at 0 / 20: a bare 20 would read as twenty counted. */
	const context = getContext();
	const sale = $derived(context.stateGame.sale);
	const box = $derived(hudLayout(context).sale);
	const k = $derived(box.width / SALE_ART.w);
	const share = $derived(Math.min(1, sale.count / sale.target));
	const title = canvasLine(say('ui.winningLines'));

	let titleWidth = $state(0);
	const TITLE = 62;
	const fit = $derived(titleWidth > SALE_ART.field.w * 0.94 ? (SALE_ART.field.w * 0.94) / titleWidth : 1);

	let bump = $state(0);
	$effect(() => {
		if (!sale.count) return;
		const start = performance.now();
		let raf = requestAnimationFrame(function tick(now) {
			const u = Math.min(1, Math.max(0, now - start) / 320);
			bump = 0.3 * (1 - u) ** 2;
			if (u < 1) raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
</script>

{#if sale.show && !context.stateGame.featureSplashShow}
	<MainContainer>
		<Container x={box.x} y={box.y} scale={k}>
			<Sprite key="swSaleCounter" width={SALE_ART.w} height={SALE_ART.h} />
			<Text
				text={title}
				anchor={0.5}
				x={SALE_ART.w / 2}
				y={SALE_ART.field.y + 42}
				scale={fit}
				onresize={(size) => (titleWidth = size.width / fit)}
				style={{ fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: TITLE, fill: INK }}
			/>
			<Text
				text={`${Math.min(sale.count, sale.target)} / ${sale.target}`}
				anchor={0.5}
				x={SALE_ART.w / 2}
				y={SALE_ART.field.y + 124}
				scale={1 + bump}
				style={{ fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: 104, fill: 0xc53d22 }}
			/>
			{#if share > 0}
				<NineSlice key="swSaleFill" x={SALE_ART.track.x} y={SALE_ART.track.y} width={Math.max(SALE_ART.track.h, SALE_ART.track.w * share)} height={SALE_ART.track.h} slice={22} k={1} />
			{/if}
		</Container>
	</MainContainer>
{/if}
