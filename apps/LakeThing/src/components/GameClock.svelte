<script lang="ts">
	/**
	 * The top-left clock + game name in this game's own colours (the shared UiGameName is white and would vanish on the page): ink on the light walls, paper at night and, on a slip of its own, over the cracked ceiling: there it is pale plaster in one window and dark beams in the next.
	 */
	import { SvelteDate } from 'svelte/reactivity';
	import { Rectangle, Text } from 'pixi-svelte';
	import { uiTheme } from 'components-ui-pixi';

	import { getContext } from '../game/context';
	import { CONTOUR, PAPER } from '../game/palette';
	import { underBeams } from '../game/wallNow.svelte';

	type Props = { name: string };
	const props: Props = $props();

	const context = getContext();
	const reactiveDate = new SvelteDate();
	const clock = $derived(reactiveDate.toLocaleTimeString('en-US', { hour: 'numeric', minute: 'numeric', hour12: false }));
	const size = $derived(context.stateGameDerived.page().clock.font);
	const broken = $derived(context.stateGame.scene === 'big' && underBeams() > 0.5);
	const dark = $derived(context.stateGame.scene === 'hold' || broken);
	const textProps = $derived({
		style: {
			fontFamily: uiTheme.fontFamily,
			fontSize: size,
			fontWeight: uiTheme.fontWeight,
			lineHeight: size * 1.33,
			fill: dark ? PAPER : CONTOUR,
		},
	} as const);

	let clockSizes = $state({ width: 0, height: 0 });

	$effect(() => {
		const interval = setInterval(() => reactiveDate.setTime(Date.now()), 1000);
		return () => clearInterval(interval);
	});
</script>

<Rectangle visible={broken} x={-size * 0.4} y={-size * 0.1} width={clockSizes.width + size * 0.8} height={size * 1.5} borderRadius={size * 0.3} backgroundColor={CONTOUR} />
<Text text={clock} onresize={(value) => (clockSizes = value)} {...textProps} />
<Text text={props.name} x={clockSizes.width + 5} {...textProps} />
