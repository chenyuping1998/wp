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
	 * The free spins' number on a hanging board (ui/spins.png, 56x64): this spin over the total. On the frame's left post
	 * in landscape (the pilot stands at the right); upright it hangs over the board's top left, where the logo steps out.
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
	const place = $derived(portrait ? { x: 18, y: -60 } : { x: -19 - 28, y: 40 });
	/** the board's writing field, 44x52 round the picture's centre */
	const FIELD = { x: 0, y: -22, w: 44 };
	const style = (size: number, fill: number) => ({
		fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: size * U, fill,
		stroke: { color: 0x240a0c, width: 2 * U, join: 'miter' as const },
	});
	let wide = $state(0);
</script>

{#if show}
	<BoardContainer>
		<Container x={place.x * U} y={place.y * U} zIndex={41}>
			<Sprite key="msSpins" anchor={0.5} scale={U} />
			<Container x={FIELD.x * U} y={(FIELD.y + 14) * U} scale={wide > FIELD.w * U ? (FIELD.w * U) / wide : 1}>
				<Text anchor={0.5} text={`${Math.min(Math.max(1, current), total)}`} style={style(24, 0xfcad13)} onresize={({ width }) => (wide = width)} />
			</Container>
			<Text anchor={0.5} x={FIELD.x * U} y={(FIELD.y + 34) * U} text={`/${total}`} style={style(13, 0xfde5c4)} />
		</Container>
	</BoardContainer>
{/if}
