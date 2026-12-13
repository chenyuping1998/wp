<script lang="ts" module>
	export type EmitterEventFreeSpinCounter =
		| { type: 'freeSpinCounterShow' }
		| { type: 'freeSpinCounterHide' }
		| { type: 'freeSpinCounterUpdate'; current?: number; total?: number };
</script>

<script lang="ts">
	import { GAME_FONT, TITLE_FONT, GAME_FONT_WEIGHT, spacingFor } from '../game/fonts';
	import { stateUrlDerived } from 'state-shared';
	import { MainContainer } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { Sprite, Text } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { SYMBOL_SIZE } from '../game/constants';
	import { gameText } from '../game/i18nText';
	import GoldText from './GoldText.svelte';
	import geometry from '../game/artGeometry.json';

	const context = getContext();

	// Delft tile plaque left of the board (fs_counter.png, 512×320): title over count inside its white panel
	// (boxes measured by design/delft/build_delft_art.py plates)
	const PANEL_RATIO = 512 / 320;
	const BANDS = geometry.fsCounter;
	const panelWidth = $derived(SYMBOL_SIZE * 2.1);
	const panelSizes = $derived({ width: panelWidth, height: panelWidth / PANEL_RATIO });
	const isPortrait = $derived(context.stateLayoutDerived.layoutType() === 'portrait');
	const position = $derived(
		isPortrait
			? {
					// Portrait: above the left edge, clear of the assistant and her watch.
					x: context.stateGameDerived.boardLayout().x - context.stateGameDerived.boardLayout().width * 0.5 + SYMBOL_SIZE * 0.05,
					y:
						context.stateGameDerived.boardLayout().y -
						context.stateGameDerived.boardLayout().height * 0.5 -
						panelSizes.height * 1.28 -
						SYMBOL_SIZE * 3.3,
				}
			: {
					x:
						context.stateGameDerived.boardLayout().x -
						context.stateGameDerived.boardLayout().width * 0.5 -
						panelSizes.width -
						SYMBOL_SIZE * 0.6,
					// Near the top, clear of the clock-and-name line the popout sizes print large;
					// the running-total plate
					// sits below it on the same side (MedusaThrow.svelte).
					y: context.stateLayoutDerived.mainLayout().height * 0.085,
				},
	);

	let show = $state(false);
	// `current` = the spin being played, 1-based, straight from the math's
	// updateFreeSpin.amount; `total` = window size
	let current = $state(1);
	let total = $state(0);

	const title = $derived(gameText('freeSpins'));

	context.eventEmitter.subscribeOnMount({
		freeSpinCounterShow: () => (show = true),
		freeSpinCounterHide: () => (show = false),
		freeSpinCounterUpdate: (emitterEvent) => {
			if (emitterEvent.current !== undefined) current = emitterEvent.current;
			if (emitterEvent.total !== undefined) total = emitterEvent.total;
		},
	});

</script>

<MainContainer>
	<FadeContainer {show} {...position}>
		<Sprite key="mgFsPanel" {...panelSizes} />

		<!-- title on the upper band, auto-shrunk for long locales -->
		<Text
			anchor={0.5}
			x={panelSizes.width * 0.5}
			y={panelSizes.height * BANDS.title.y}
			text={title}
			style={{
				fontFamily: TITLE_FONT,
				fontSize: Math.min(panelSizes.width * 0.1, (panelSizes.width * BANDS.title.w * 1.15) / Math.max(1, title.length)),
				fontWeight: GAME_FONT_WEIGHT,
				letterSpacing: spacingFor(stateUrlDerived.lang(), 1),
				// Fishnet 12-13: champagne lettering on the plate's navy enamel (Delft had cobalt on white); one
				// colour, because a fill array renders as plain white in pixi v8
				fill: 0xe6cf9a,
				stroke: { color: 0x0e1530, width: 3 },
				wordWrap: false,
			}}
		/>

		<!-- free game: current spin of total -->
		<GoldText
			x={panelSizes.width * 0.5}
			y={panelSizes.height * BANDS.count.y}
			text={`${Math.min(current, total)} / ${total}`}
			fontSize={Math.min(panelSizes.width * 0.19, panelSizes.height * BANDS.count.h * 0.8)}
			maxWidth={panelSizes.width * BANDS.count.w * 0.8}
		/>
	</FadeContainer>
</MainContainer>
