<script lang="ts">
	/**
	 * The top-left clock + game name in this game's ink (the shared UiGameName is white and would vanish on the hall).
	 */
	import { SvelteDate } from 'svelte/reactivity';
	import { Text } from 'pixi-svelte';
	import { uiTheme } from 'components-ui-pixi';

	import { getContext } from '../game/context';
	import { clockFont } from '../game/cornerLogo';

	type Props = { name: string };
	const props: Props = $props();

	/** dark-brown ink of the plates' outlines; a paper-tone edge keeps it legible over a darker patch */
	const INK = 0x1c4236;
	const PAPER_EDGE = 0xfaf1de;

	const reactiveDate = new SvelteDate();
	const clock = $derived(reactiveDate.toLocaleTimeString('en-US', { hour: 'numeric', minute: 'numeric', hour12: false }));
	const size = $derived(clockFont(getContext()));
	const textProps = $derived({
		style: {
			fontFamily: uiTheme.fontFamily,
			fontSize: size,
			fontWeight: uiTheme.fontWeight,
			lineHeight: size * 1.33,
			fill: INK,
			stroke: { color: PAPER_EDGE, width: 5, join: 'round' },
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
