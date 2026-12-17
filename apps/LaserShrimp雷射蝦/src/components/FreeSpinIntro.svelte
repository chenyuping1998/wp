<script lang="ts" module>
	export type EmitterEventFreeSpinIntro =
		| { type: 'freeSpinIntroShow' }
		| { type: 'freeSpinIntroHide' }
		| { type: 'freeSpinIntroUpdate'; totalFreeSpins: number; extraSpins?: number; initialMultiplier?: number };
</script>

<script lang="ts">
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { CanvasSizeRectangle } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { waitForResolve } from 'utils-shared/wait';
	import { Text } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { gameText } from '../game/i18nText';
	import PressToContinue from './PressToContinue.svelte';
	import FreeSpinAnimation from './FreeSpinAnimation.svelte';
	import GoldText from './GoldText.svelte';

	const context = getContext();

	let show = $state(false);
	let freeSpinsFromEvent = $state(0);
	let initialMultiplier = $state(1);
	let oncomplete = $state(() => {});

	const title = gameText('freeSpins');
	const subtitle = gameText('spinsAwarded');
	const introSubtitle = $derived(initialMultiplier>1?`×${initialMultiplier} MULTIPLIER`:subtitle);

	context.eventEmitter.subscribeOnMount({
		freeSpinIntroShow: () => (show = true),
		freeSpinIntroHide: () => (show = false),
		freeSpinIntroUpdate: async (emitterEvent) => {
			freeSpinsFromEvent = emitterEvent.extraSpins ?? emitterEvent.totalFreeSpins;
			initialMultiplier = emitterEvent.initialMultiplier ?? 1;
			await waitForResolve((resolve) => (oncomplete = resolve));
		},
	});
</script>

<FadeContainer {show}>
	<CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={0.5} />

	<FreeSpinAnimation>
		{#snippet children({ sizes })}
			<Text
				anchor={0.5}
				y={-sizes.height * 0.34}
				text={title}
				style={{
					fontFamily: GAME_FONT,
					fontSize: Math.min(sizes.height * 0.21,sizes.width * 0.11, (sizes.width * 1.5) / title.length),
					fontWeight: GAME_FONT_WEIGHT,
					letterSpacing: 6,
					fill: 0xf2b632,
					stroke: { color: 0x2a1f24, width: 6 },
					dropShadow: { color: 0x000000, blur: 10, distance: 3, angle: Math.PI / 2, alpha: 1 },
				}}
			/>
			<!--
				The count is sized off the interior's HEIGHT, not its width. The supplied
				plaque is wide and shallow, so a width-derived size put a 112px numeral in
				a 232px box that also has to hold a title above and a caption below — the
				numeral's descender box ran straight through AWARDED.
			-->
			<GoldText
				y={sizes.height * 0.02}
				text={freeSpinsFromEvent}
				fontSize={Math.min(sizes.width * 0.2, sizes.height * 0.29)}
			/>
			<Text
				anchor={0.5}
				y={sizes.height * 0.36}
				text={introSubtitle}
				style={{
					fontFamily: GAME_FONT,
					fontSize: Math.min(sizes.width * 0.045, (sizes.width * 1.1) / introSubtitle.length),
					fontWeight: GAME_FONT_WEIGHT,
					letterSpacing: 4,
					fill: 0xf5e3c3,
					stroke: { color: 0x2c1c08, width: 3 },
				}}
			/>
		{/snippet}
	</FreeSpinAnimation>

	<PressToContinue onpress={() => oncomplete()} />
</FadeContainer>
