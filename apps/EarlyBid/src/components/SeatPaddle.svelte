<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { DIGIT_ART, PADDLE_ART } from '../game/artMetrics';
	import { SEAT_PADDLE, SEAT_ROW, SYMBOL_SIZE } from '../game/constants';
	import type { Seat } from '../game/seatShow.svelte';

	/**
	 * One bidding paddle. Face down it leans on the rail, small, showing its back; it comes up, and is turned about its
	 * handle: one side goes, the other comes, swapped in the frame it is edge-on (game/seatShow.svelte.ts). It never
	 * scrolls or runs through numbers.
	 */
	type Props = {
		seat: Seat;
		/** 0..1: the numbers that count step forward and fill their seats while the total is multiplied */
		grow?: number;
	};
	const props: Props = $props();
	const seat = $derived(props.seat);

	const K = (SYMBOL_SIZE * SEAT_PADDLE.face) / PADDLE_ART.face;
	const forward = $derived(seat.counts ? (props.grow ?? 0) : 0);
	/** where the middle of the face stands: up, its bidder looks over it / down on the rail */
	const UP = $derived({
		x: SYMBOL_SIZE / 2,
		y: -SEAT_ROW * (SEAT_PADDLE.y + (SEAT_PADDLE.readY - SEAT_PADDLE.y) * forward),
		scale: 1 + (SEAT_PADDLE.readFace / SEAT_PADDLE.face - 1) * forward,
		turn: 0,
	});
	const DOWN = { x: SYMBOL_SIZE * 0.76, y: -SEAT_ROW * 0.17, scale: 0.44, turn: 0.34 };

	const mix = (a: number, b: number) => a + (b - a) * seat.up;
	/** a number that does not count hangs a little lower in its seat; its ink stays >= 34 css px on a 390 px phone */
	const dull = $derived(seat.read && !seat.counts);
	const scale = $derived(mix(DOWN.scale, UP.scale * (dull ? 0.98 : 1)) * (1 + seat.pop));
	/** never quite 0: a paddle has an edge */
	const wide = $derived(Math.max(0.06, Math.abs(Math.cos(Math.PI * seat.turn))));
	const front = $derived(seat.turn >= 0.5);
	const side = $derived(!front ? 'swPaddleBack' : !seat.read ? 'swPaddleFront' : seat.counts ? 'swPaddleLit' : 'swPaddleVoid');
	const sunk = $derived(dull ? SEAT_ROW * 0.02 * seat.up : 0);
	/** the painted brown, a shade darker: 4.5 : 1 on all three faces */
	const INK_TINT = 0xbdbdbd;
	const anchor = { x: PADDLE_ART.cx / PADDLE_ART.w, y: PADDLE_ART.cy / PADDLE_ART.h };
</script>

<Container
	x={mix(DOWN.x, UP.x) + seat.nerves * 1.8}
	y={mix(DOWN.y, UP.y) - seat.pop * 14 + sunk}
	rotation={mix(DOWN.turn, UP.turn) + seat.nerves * 0.045}
	scale={{ x: K * scale * wide, y: K * scale }}
>
	<Sprite key={side} {anchor} width={PADDLE_ART.w} height={PADDLE_ART.h} />
	{#if front && seat.digit > 0}
		<Sprite key={`swDigit${seat.digit}`} anchor={0.5} width={DIGIT_ART.size} height={DIGIT_ART.size} tint={INK_TINT} alpha={dull ? 0.92 : 1} />
	{/if}
</Container>
