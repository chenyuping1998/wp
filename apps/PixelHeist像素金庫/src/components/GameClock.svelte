<script lang="ts">
	import { UI_COLORS } from '../game/palette';
	/**
	 * The top-left clock + game name, in this game's ink.
	 *
	 * Same layout as the shared UiGameName (components-ui-pixi), whose fill is a
	 * hard-coded WHITE: on Wild Alchemy's parchment backdrop white type all but
	 * vanished. Kept in the app so the shared package stays untouched.
	 */
	import { SvelteDate } from 'svelte/reactivity';
	import { Container, Text, REM } from 'pixi-svelte';
	import { uiTheme } from 'components-ui-pixi';

	import { getContext } from '../game/context';
	import { housingRect } from '../game/cornerLogo';

	type Props = { name: string };
	const props: Props = $props();

	/** dark-brown ink of the plates' outlines; a paper-tone edge keeps it legible over a darker patch */
	const INK = 0x3b2414;
	const PAPER_EDGE = UI_COLORS.paper;

	const reactiveDate = new SvelteDate();
	const clock = $derived(reactiveDate.toLocaleTimeString('en-US', { hour: 'numeric', minute: 'numeric', hour12: false }));
	const textProps = {
		style: {
			fontFamily: uiTheme.fontFamily,
			fontSize: REM * 1.5,
			fontWeight: uiTheme.fontWeight,
			lineHeight: REM * 2,
			fill: INK,
			stroke: { color: PAPER_EDGE, width: 3 },
		},
	} as const;

	let clockSizes = $state({ width: 0, height: 0 });

	// The line is REM-sized and pinned 20 px in from the top-left corner, while
	// the housing scales with the window: at 4:3 and at pop-out S it sat on the
	// frame and the first reel (self-check 2026-11-14 [195]). It keeps its size
	// where it is clear; otherwise it shrinks to fit beside or above the housing,
	// and stands down when that would take it under half size.
	const context = getContext();
	const LEFT = 20;
	const fit = $derived.by(() => {
		const w = clockSizes.width;
		const h = REM * 2;
		if (!w) return 1;
		const housing = housingRect(context);
		const clear = housing.left >= LEFT + w + 4 || housing.top >= h + 2;
		if (clear) return 1;
		const beside = (housing.left - 4 - LEFT) / w;
		const above = (housing.top - 2) / h;
		const scale = Math.min(1, Math.max(beside, above));
		return scale < 0.5 ? 0 : scale;
	});

	$effect(() => {
		const interval = setInterval(() => reactiveDate.setTime(Date.now()), 1000);
		return () => clearInterval(interval);
	});
</script>

<Container scale={fit} visible={fit > 0}>
	<Text text={clock} onresize={(value) => (clockSizes = value)} {...textProps} />
	<Text text={props.name} x={clockSizes.width + 5} {...textProps} />
</Container>
