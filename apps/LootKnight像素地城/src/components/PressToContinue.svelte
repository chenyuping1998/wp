<script lang="ts">
	import { onMount } from 'svelte';
	import { MainContainer, OnPressFullScreen } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { BOARD_ART_DOT } from '../game/constants';
	import { canvasLine, gameText } from '../game/i18nText';
	import { displaySize, displayWide } from '../game/displayText';
	import { musicClock } from '../game/musicClock';
	import DisplayText from './DisplayText.svelte';
	import Plate from './Plate.svelte';

	/** What waits for a press: a gilt plate at the screen's foot that hops on every second beat. The whole screen takes the press. */
	type Props = {
		/** wording; defaults to the generic press-to-continue line */
		label?: string;
		onpress: () => void;
		/** across, main units from the middle */
		dx?: number;
		/** false keeps the tap/space handlers but draws no plate */
		showLabel?: boolean;
	};
	const props: Props = $props();
	const context = getContext();

	const label = $derived(canvasLine(props.label ?? gameText('pressToContinue')));
	const main = $derived(context.stateLayoutDerived.mainLayout());
	const dot = $derived(BOARD_ART_DOT * context.stateGameDerived.boardLayout().scale);
	const size = $derived(displaySize(label, Math.min(300, main.width / dot - 40), 2));
	const width = $derived(displayWide(label, size) + 36);
	const height = $derived(14 * size + 14);

	let hop = $state(0);
	onMount(() => {
		let raf = 0;
		const tick = () => {
			const p = musicClock.phaseMs(2) / (2 * musicClock.beatMs());
			hop = p < 0.2 ? Math.round(4 * Math.sin((p / 0.2) * Math.PI)) : 0;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>

{#if props.showLabel !== false}
	<MainContainer alignVertical="bottom">
		<Container x={Math.round((main.width / 2 + (props.dx ?? 0)) / dot) * dot} y={Math.round(main.height / dot - 8 - height / 2 - hop) * dot}>
			<Plate name={hop > 2 ? 'pl_gold_lit' : 'pl_gold'} x={(-width * dot) / 2} y={(-height * dot) / 2} width={width * dot} height={height * dot} {dot} />
			<DisplayText text={label} {dot} {size} metal="bone" />
		</Container>
	</MainContainer>
{/if}
<OnHotkey hotkey="Space" onpress={() => props.onpress()} />
<OnPressFullScreen onpress={() => props.onpress()} />
