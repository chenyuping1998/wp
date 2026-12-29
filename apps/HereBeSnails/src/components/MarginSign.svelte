<script lang="ts">
	import type { Snippet } from 'svelte';
	import { Container, getContextApp } from 'pixi-svelte';
	import type { Container as PixiContainer } from 'pixi.js';

	import { easeIn, overshoot } from '../game/animate';
	import { getContext } from '../game/context';
	import { marginTime, progress } from '../game/marginClock.svelte';

	/**
	 * Something a beast holds up: it pops out over `slot`'s place, is read, and flies to where it is counted: the WIN plate of
	 * the bar, or `to`. It stays inside the beasts' margin while it is read, off the board. `children` gets its width.
	 */
	type Props = {
		at: number;
		fly: { at: number; seconds: number } | null;
		place: { x: number; y: number; width: number };
		to?: { x: number; y: number };
		children: Snippet<[number]>;
	};
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();

	/** the middle of the WIN plate as it stands now: the bar places itself (components/ui/MummyBar.svelte) */
	const winPlate = () => {
		const canvas = context.stateLayoutDerived.canvasSizes();
		const plate = app.stateApp.pixiApplication?.stage.getChildByLabel('bar:win', true) as PixiContainer | null | undefined;
		if (!plate?.visible) return { x: canvas.width / 2, y: canvas.height };
		const { x, y, width, height } = plate.getBounds();
		return { x: x + width / 2, y: y + height / 2 };
	};
	const goal = $derived(props.fly ? (props.to ?? winPlate()) : null);
	const u = $derived(props.fly ? easeIn(progress(props.fly.at, props.fly.seconds)) : 0);
	const grown = $derived(0.4 + 0.6 * overshoot(1.6)(progress(props.at, 0.2)));
	const x = $derived(props.place.x + ((goal?.x ?? 0) - props.place.x) * u);
	const y = $derived(props.place.y + ((goal?.y ?? 0) - props.place.y) * u + (props.fly ? 0 : Math.sin(marginTime.t * 2.6) * 2));
</script>

<Container {x} {y} scale={grown * (1 - 0.6 * u)}>
	{@render props.children(props.place.width)}
</Container>
