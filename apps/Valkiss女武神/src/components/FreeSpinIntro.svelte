<script lang="ts" module>
	export type EmitterEventFreeSpinIntro =
		| { type: 'freeSpinIntroShow' }
		| { type: 'freeSpinIntroHide' }
		| { type: 'freeSpinIntroUpdate'; totalFreeSpins: number; extraSpins?: number };
</script>

<script lang="ts">
	import { CanvasSizeRectangle } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { waitForResolve } from 'utils-shared/wait';

	import { getContext } from '../game/context';
	import { gameText } from '../game/i18nText';
	import PressToContinue from './PressToContinue.svelte';
	import FreeSpinAnimation from './FreeSpinAnimation.svelte';
	import GoldText from './GoldText.svelte';

	const context = getContext();

	let show = $state(false);
	let freeSpinsFromEvent = $state(0);
	let oncomplete = $state(() => {});

	const title = gameText('freeSpins');
	const subtitle = gameText('spinsAwarded');

	context.eventEmitter.subscribeOnMount({
		freeSpinIntroShow: () => (show = true),
		freeSpinIntroHide: () => (show = false),
		freeSpinIntroUpdate: async (emitterEvent) => {
			freeSpinsFromEvent = emitterEvent.extraSpins ?? emitterEvent.totalFreeSpins;
			await waitForResolve((resolve) => (oncomplete = resolve));
		},
	});
</script>

<FadeContainer {show}>
	<CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={0.5} />

	<FreeSpinAnimation>
		{#snippet children({ sizes })}
			<!-- the number on the left, what it counts in two lines beside it -->
			<GoldText x={-sizes.width * .33} text={freeSpinsFromEvent} fontSize={sizes.height * .98}
				maxWidth={sizes.width * .32} maxHeight={sizes.height * 1.1} fill={[0xfff6e0, 0xffc45a, 0xc07a14]} />
			<GoldText x={sizes.width * .17} y={-sizes.height * .19} text={title}
				fontSize={sizes.height * .38} maxWidth={sizes.width * .62} maxHeight={sizes.height * .5} fill={0xffe9bf} />
			<GoldText x={sizes.width * .17} y={sizes.height * .24} text={subtitle}
				fontSize={sizes.height * .28} maxWidth={sizes.width * .62} maxHeight={sizes.height * .4} fill={0xf3e6c8} />
		{/snippet}
	</FreeSpinAnimation>

	<PressToContinue onpress={() => oncomplete()} />
</FadeContainer>
