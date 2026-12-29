<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { overshoot } from '../game/animate';
	import { HUD_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { hudLayout } from '../game/hudLayout';
	import { seatShow } from '../game/seatShow.svelte';
	import { noteShown } from '../game/tableCheck';
	import GoldText from './GoldText.svelte';
	import { MainContainer } from 'components-layout';

	/**
	 * What the paddles say so far, as one number: ×2, ×25, ×251. There is no plate while there is no number, so nothing
	 * ever reads ×0. It jumps every time the number grows; how high does not depend on the number.
	 */
	const context = getContext();
	const ART = HUD_ART.number;
	const box = $derived(hudLayout(context).multiplier);
	const has = $derived(seatShow.length > 0 && !context.stateGame.featureSplashShow);

	const POP_MS = 420;
	const pop = overshoot(2.2);
	let u = $state(1);
	$effect(() => {
		if (!seatShow.reads || !seatShow.length) return;
		noteShown('multiplier', seatShow.value);
		const start = performance.now();
		let raf = requestAnimationFrame(function tick(now) {
			u = Math.min(1, Math.max(0, now - start) / POP_MS);
			if (u < 1) raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
	const scale = $derived(u >= 1 ? 1 : 1.12 - 0.12 * pop(u));
	const lit = $derived(1 - u);
</script>

{#if has}
	<MainContainer>
		<Container x={box.x + box.width / 2} y={box.y + box.height / 2} {scale}>
			<Container>
				{#if lit > 0}
					<Sprite key="fxGlow" anchor={0.5} width={box.width * 1.6} height={box.height * 2.4} tint={0xffd978} blendMode="add" alpha={lit} />
				{/if}
			</Container>
			<Sprite key={u < 0.7 ? 'swNumberPlateLit' : ART.key} anchor={0.5} width={box.width} height={box.height} />
			<GoldText
				variant="ink"
				text={`×${seatShow.value}`}
				y={box.height * (ART.fieldCy - 0.5) - box.height * 0.005}
				fontSize={box.height * ART.fieldH * 1.24}
				maxWidth={box.width * ART.fieldW * 0.94}
				fill={0xc53d22}
				fontFamily={DISPLAY_FONT}
				fontWeight={DISPLAY_FONT_WEIGHT}
			/>
		</Container>
	</MainContainer>
{/if}
