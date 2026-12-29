<script lang="ts">
	import { MainContainer } from 'components-layout';
	import { Container, Sprite } from 'pixi-svelte';
	import { stateUi } from 'state-shared';

	import { HUD_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { hudLayout } from '../game/hudLayout';
	import { canvasLine, gameText } from '../game/i18nText';
	import { INK } from '../game/palette';
	import GoldText from './GoldText.svelte';

	/** FREE SPINS n / N of RISING RESERVE. WHITE GLOVE SALE has no spins to count, it has SaleCounter.svelte. */
	const context = getContext();
	const ART = HUD_ART.freeSpins;
	const box = $derived(hudLayout(context).freeSpins);
	const fieldW = $derived(box.width * ART.fieldW);
	const fieldH = $derived(box.height * ART.fieldH);
	const title = canvasLine(gameText('freeSpins'));
	const total = $derived(stateUi.freeSpinCounterTotal);
	const current = $derived(Math.min(stateUi.freeSpinCounterCurrent, total));

	/** more spins land with a jump */
	let bump = $state(0);
	let known = 0;
	$effect(() => {
		const grown = known > 0 && total > known;
		known = total;
		if (!grown) return;
		const start = performance.now();
		let raf = requestAnimationFrame(function tick(now) {
			const u = Math.min(1, Math.max(0, now - start) / 480);
			bump = Math.sin(Math.PI * u);
			if (u < 1) raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
</script>

{#if context.stateGame.reserve.show && total > 0 && !context.stateGame.featureSplashShow}
	<MainContainer>
		<Container x={box.x + box.width / 2} y={box.y + box.height * ART.fieldCy}>
			<Sprite key={ART.key} anchor={{ x: 0.5, y: ART.fieldCy }} width={box.width} height={box.height} />
			<GoldText variant="ink" y={-fieldH * 0.25} text={title} fontSize={fieldH * 0.42} maxWidth={fieldW} fill={INK} />
			<Container y={fieldH * 0.21} scale={1 + 0.22 * bump}>
				<GoldText
					variant="ink"
					text={current > 0 ? `${current} / ${total}` : `${total}`}
					fontSize={fieldH * 0.6}
					maxWidth={fieldW}
					fill={0xc53d22}
					fontFamily={DISPLAY_FONT}
					fontWeight={DISPLAY_FONT_WEIGHT}
				/>
			</Container>
		</Container>
	</MainContainer>
{/if}
