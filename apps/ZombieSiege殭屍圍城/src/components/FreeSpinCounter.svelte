<script lang="ts" module>
	export type EmitterEventFreeSpinCounter =
		| { type: 'freeSpinCounterShow' }
		| { type: 'freeSpinCounterHide' }
		| { type: 'freeSpinCounterUpdate'; current?: number; total?: number };
</script>

<script lang="ts">
	import { Container, Sprite, Text } from 'pixi-svelte';

	import BoardContainer from './BoardContainer.svelte';
	import { getContext } from '../game/context';
	import { BOARD_ART_DOT as U } from '../game/constants';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';

	/**
	 * The free spins' number on a hanging board (ui/spins.png, 44x72): this spin over the total. On the frame's right
	 * post in landscape; upright it hangs over the board's top left, where the logo steps out.
	 */
	const context = getContext();
	let show = $state(false);
	let current = $state(0);
	let total = $state(10);
	context.eventEmitter.subscribeOnMount({
		freeSpinCounterShow: () => (show = true),
		freeSpinCounterHide: () => (show = false),
		freeSpinCounterUpdate: (event) => {
			current = event.current ?? current;
			total = event.total ?? total;
		},
	});
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.height > canvas.width);
	const place = $derived(portrait ? { x: 18, y: -68 } : { x: 320 + 14 + 21, y: 40 });
	/** the board's writing field [13, 20, 23, 32], from the picture's centre */
	const FIELD = { x: 13 + 11.5 - 22, y: 20 - 36, w: 21 };
	const style = (size: number, fill: number) => ({
		fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: size * U, fill,
		stroke: { color: 0x1c0618, width: 2 * U, join: 'miter' as const },
	});
	let wide = $state(0);
</script>

{#if show}
	<BoardContainer>
		<Container x={place.x * U} y={place.y * U} zIndex={41}>
			<Sprite key="zsSpins" anchor={0.5} scale={U} />
			<Container x={FIELD.x * U} y={(FIELD.y + 11) * U} scale={wide > FIELD.w * U ? (FIELD.w * U) / wide : 1}>
				<Text anchor={0.5} text={`${Math.min(Math.max(1, current), total)}`} style={style(18, 0xfeef6f)} onresize={({ width }) => (wide = width)} />
			</Container>
			<Text anchor={0.5} x={FIELD.x * U} y={(FIELD.y + 25) * U} text={`/${total}`} style={style(10, 0xfde5b9)} />
		</Container>
	</BoardContainer>
{/if}
