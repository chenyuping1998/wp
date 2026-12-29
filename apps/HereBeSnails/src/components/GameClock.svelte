<script lang="ts">
	/**
	 * The top-left clock + game name in this game's ink (the shared UiGameName is white and would vanish on the page).
	 */
	import { SvelteDate } from 'svelte/reactivity';
	import { Text } from 'pixi-svelte';
	import { uiTheme } from 'components-ui-pixi';

	import { getContext } from '../game/context';
	import { CONTOUR, VELLUM } from '../game/palette';

	type Props = { name: string };
	const props: Props = $props();

	const context = getContext();
	const reactiveDate = new SvelteDate();
	const clock = $derived(reactiveDate.toLocaleTimeString('en-US', { hour: 'numeric', minute: 'numeric', hour12: false }));
	const size = $derived(context.stateGameDerived.page().clock.font);
	const textProps = $derived({
		style: {
			fontFamily: uiTheme.fontFamily,
			fontSize: size,
			fontWeight: uiTheme.fontWeight,
			lineHeight: size * 1.33,
			fill: CONTOUR,
			stroke: { color: VELLUM, width: 5, join: 'round' },
		},
	} as const);

	let clockSizes = $state({ width: 0, height: 0 });

	$effect(() => {
		const interval = setInterval(() => reactiveDate.setTime(Date.now()), 1000);
		return () => clearInterval(interval);
	});
</script>

<Text text={clock} onresize={(value) => (clockSizes = value)} {...textProps} />
<Text text={props.name} x={clockSizes.width + 5} {...textProps} />
