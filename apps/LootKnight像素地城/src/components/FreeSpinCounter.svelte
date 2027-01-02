<script lang="ts" module>
	export type EmitterEventFreeSpinCounter =
		| { type: 'freeSpinCounterShow' }
		| { type: 'freeSpinCounterHide' }
		| { type: 'freeSpinCounterUpdate'; current?: number; total?: number; added?: number };
</script>

<script lang="ts">
	import { MainContainer } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { Container } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { canvasLine, gameText } from '../game/i18nText';
	import { hudLayout } from '../game/hudLayout';
	import { GOLD, GOLD_LIGHT } from '../game/palette';
	import { dotsWide, evenDot } from '../game/pixelText';
	import { stateGame } from '../game/stateGame.svelte';
	import { FEATURE_NAMES } from '../game/featureRules';
	import Plate from './Plate.svelte';
	import PixelText from './PixelText.svelte';
	import DisplayText from './DisplayText.svelte';
	import { displayWide } from '../game/displayText';

	// The feature's name over n / N, top left (hudLayout), on a card plate cut to them. A retrigger lands as "+N"
	// popping off the number (+2 / +4 from scatters, +3 per CHEST SPIN).
	const context = getContext();
	const hud = $derived(hudLayout(context));
	const box = $derived(hud.counter);
	// pop-out S (hudLayout compact): no room for the feature's name on a ~72 px plate, so the count alone fills it
	// (self-check 2026-11-17 [195]). The feature is still named by the meter / the intro card.
	const compact = $derived(hud.compact);
	/** the plate and its lines, in dots; `dot` is as large as the box allows. The count is in the display face. */
	const plate = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout().scale;
		const width = Math.ceil(Math.max(compact ? 0 : dotsWide(title), displayWide(countText(total)))) + (compact ? 14 : 20);
		const height = compact ? 26 : 46;
		return { width, height, dot: evenDot(Math.min(box.width / width, box.height / height) * main) / main, rows: compact ? [0, 0] : [-12, 7] };
	});

	let show = $state(false);
	let current = $state(1);
	let total = $state(0);
	let added = $state(0);
	let bump = $state(0);
	let bumpRaf = 0;
	const startBump = () => {
		cancelAnimationFrame(bumpRaf);
		const start = performance.now();
		const frame = (now: number) => {
			const p = Math.min(1, (now - start) / 900);
			bump = p;
			if (p < 1) bumpRaf = requestAnimationFrame(frame);
		};
		bumpRaf = requestAnimationFrame(frame);
	};

	const countText = (n: number) => (compact ? `${n}/${total}` : `${n} / ${total}`);
	const title = $derived(
		stateGame.bonusType === 'SFG' ? FEATURE_NAMES.sfg : stateGame.bonusType === 'FG' ? FEATURE_NAMES.fg : canvasLine(gameText('freeSpins')),
	);

	context.eventEmitter.subscribeOnMount({
		freeSpinCounterShow: () => (show = true),
		freeSpinCounterHide: () => (show = false),
		freeSpinCounterUpdate: (emitterEvent) => {
			if (emitterEvent.current !== undefined) current = emitterEvent.current;
			if (emitterEvent.total !== undefined) {
				if (show && total > 0 && emitterEvent.total > total) {
					added = emitterEvent.added ?? emitterEvent.total - total;
					startBump();
				}
				total = emitterEvent.total;
			}
		},
	});

	const pop = $derived(bump > 0 && bump < 1 ? Math.sin(Math.PI * Math.min(1, bump * 2.2)) : 0);
</script>

<MainContainer>
	<FadeContainer {show} x={box.x + box.width / 2} y={box.y + box.height / 2}>
		{@const { width, height, dot, rows } = plate}
		<Plate
			name="pl_card"
			x={(-width * dot) / 2}
			y={(-height * dot) / 2}
			width={width * dot}
			height={height * dot}
			{dot}
		/>
		<PixelText y={(rows[0] - 1) * dot} alpha={compact ? 0 : 1} text={title} {dot} fill={GOLD} />
		<Container y={(rows[1] - 1) * dot} scale={1 + 0.2 * pop}>
			<DisplayText text={countText(Math.min(Math.max(current, 0), total))} {dot} size={1} />
		</Container>
		{#if bump > 0 && bump < 1}
			<!-- over the plate's right rim, clear of the name -->
			<PixelText
				x={(width / 2 + 5) * dot}
				y={(rows[1] - 2 - 22 * bump) * dot}
				alpha={1 - Math.max(0, bump - 0.6) / 0.4}
				text={`+${added}`}
				{dot}
				size={3}
				fill={GOLD_LIGHT}
				edge
			/>
		{/if}
	</FadeContainer>
</MainContainer>
