<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import { BIRD_ART } from '../game/artMetrics';
	import { BOARD_SIZES, SEAT_PADDLE, SEAT_ROW, SYMBOL_SIZE } from '../game/constants';
	import { idleClock, useIdleClock } from '../game/idleClock.svelte';
	import { BIRD, FLOOR, LIFT, LIFT_READ } from '../game/seatLayout';
	import { seatShow, type Seat } from '../game/seatShow.svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import { doze, PADDLE_UP } from '../game/swanWake';
	import BoardContainer from './BoardContainer.svelte';
	import SeatPaddle from './SeatPaddle.svelte';
	import SwanBird from './SwanBird.svelte';

	/**
	 * Five bidders above five reels. The seat in front of reel 1 is the swan's; in free spins she has gone to the stage
	 * and her stand keeps the place. Numbers that count are gold and tied together, one that does not is grey.
	 */
	onMount(useIdleClock);

	const BIRDS = ['swan', 'owl', 'toucan', 'magpie', 'peacock'] as const;

	/** 0..1 through a period, offset per seat */
	const loop = (period: number, index: number) => ((idleClock.t + index * 1370) % period) / period;

	/** the swan in the row: asleep she breathes; with her paddle up she keeps a wing on it and sways */
	const swanWake = $derived(seatShow.seats[0].digit || seatShow.seats[0].up > 0.5 ? PADDLE_UP - 0.22 * doze(idleClock.t) : doze(idleClock.t));
	/** her box is out over the board (SwanCloseUp.svelte): the seat stands empty until it is back */
	const swanOut = $derived(seatShow.close > 0);
	const birdPose = (seat: Seat, index: number) => {
		switch (seat.pose) {
			case 'cheer': return loop(480, index) < 0.5 ? 'cheer1' : 'cheer2';
			case 'look': case 'raise': case 'droop': case 'gasp': return seat.pose;
			default: {
				const at = loop(5200 + index * 700, index);
				// a hand on the paddle for as long as it is up
				if (seat.digit) return at > 0.8 ? 'look' : 'raise';
				return at > 0.97 ? 'blink' : at > 0.62 && at < 0.74 ? 'look' : 'idle';
			}
		}
	};
	const hop = (seat: Seat, index: number) =>
		seat.pose === 'cheer' ? -7 * Math.abs(Math.sin(idleClock.t / 95 + index)) : -1.4 * Math.sin(idleClock.t / 620 + index * 1.7);

	const swanAway = $derived(stateGame.scene !== 'mg');
	/** the tie behind the paddles that read as one number */
	const tied = $derived(seatShow.seats.filter((seat) => seat.counts && seat.read).length);
	const paddleY = $derived(SEAT_PADDLE.y + (SEAT_PADDLE.readY - SEAT_PADDLE.y) * seatShow.forward);
</script>

<BoardContainer>
	<!-- box, bidder, rail: in three passes, so that one mask keeps the bodies behind their rails -->
	<Container>
		{#each seatShow.seats as seat, index (index)}
			{@const dull = seat.read && !seat.counts}
			<Container x={index * SYMBOL_SIZE}>
				<Sprite key={dull ? 'swSeatBoxVoid' : 'swSeatBox'} y={-SEAT_ROW} width={SYMBOL_SIZE} height={SEAT_ROW} />
				<Container>
					{#if seat.lit > 0.01 || (seat.counts && seat.read)}
						<Sprite key="swSeatBoxLit" y={-SEAT_ROW} width={SYMBOL_SIZE} height={SEAT_ROW} alpha={Math.max(seat.lit, seat.counts ? 0.45 : 0)} />
					{/if}
				</Container>
			</Container>
		{/each}
	</Container>
	<Container>
		<Rectangle isMask x={-SYMBOL_SIZE} y={-SEAT_ROW * 4} width={BOARD_SIZES.width + SYMBOL_SIZE * 2} height={SEAT_ROW * 4 - 6} />
		{#each seatShow.seats as seat, index (index)}
			<Container x={(index + 0.5) * SYMBOL_SIZE}>
				{#if index === 0 && swanAway}
					<Sprite key="swSeatStand" anchor={{ x: 0.5, y: 1 }} y={FLOOR} width={BIRD} height={BIRD} />
				{:else if index === 0 && seat.pose !== 'cheer'}
					<Container visible={!swanOut} y={FLOOR - (LIFT[0] + (seat.counts ? LIFT_READ * seatShow.forward : 0)) * Math.min(1, seat.up)}>
						<SwanBird wake={swanWake} />
					</Container>
				{:else}
					<Sprite
						visible={index > 0 || !swanOut}
						key={`swBird_${BIRDS[index]}_${index === 0 ? 'cheer' : birdPose(seat, index)}`}
						anchor={{ x: 0.5, y: BIRD_ART.size / BIRD_ART.h }}
						y={FLOOR - (LIFT[index] + (seat.counts ? LIFT_READ * seatShow.forward : 0)) * Math.min(1, seat.up) + hop(seat, index)}
						width={BIRD}
						height={(BIRD * BIRD_ART.h) / BIRD_ART.size}
					/>
				{/if}
			</Container>
		{/each}
	</Container>
	<Container>
		{#each seatShow.seats as seat, index (index)}
			{@const dull = seat.read && !seat.counts}
			<Sprite key={dull ? 'swSeatRailVoid' : seat.counts && seat.read ? 'swSeatRailLit' : 'swSeatRail'} x={index * SYMBOL_SIZE} y={-SEAT_ROW} width={SYMBOL_SIZE} height={SEAT_ROW} />
		{/each}
	</Container>

	<Container>
		{#if tied > 1}
			<Sprite key="swSaleFill" x={SYMBOL_SIZE * 0.4} y={-SEAT_ROW * paddleY - 9} width={(tied - 0.8) * SYMBOL_SIZE} height={18} tint={0xffd978} />
		{/if}
	</Container>

	<!-- the light that runs up the reel from the paddle on the board to its bidder -->
	<Container>
		{#each seatShow.seats as seat, index (index)}
			{#if seat.stamp > 0}
				{@const from = (seat.stampRow + 0.5) * SYMBOL_SIZE}
				{@const y = from + (-SEAT_ROW * 0.4 - from) * seat.stamp}
				<Sprite key="fxStreak" anchor={{ x: 1, y: 0.5 }} x={(index + 0.5) * SYMBOL_SIZE} {y} rotation={-Math.PI / 2} width={SYMBOL_SIZE * 1.7} height={SYMBOL_SIZE * 0.3} tint={0xffd978} blendMode="add" />
				<Sprite key="fxStar" anchor={0.5} x={(index + 0.5) * SYMBOL_SIZE} {y} rotation={seat.stamp * 3} width={SYMBOL_SIZE * 0.6} height={SYMBOL_SIZE * 0.6} tint={0xfff3cf} blendMode="add" />
			{/if}
		{/each}
	</Container>

	<!-- the handles end behind the moulding under the seats; upwards a paddle may jump out of its seat -->
	<Container>
		<Rectangle isMask x={-SYMBOL_SIZE} y={-SEAT_ROW * 4} width={BOARD_SIZES.width + SYMBOL_SIZE * 2} height={SEAT_ROW * 4 - 3} />
		{#each seatShow.seats as seat, index (index)}
			<Container visible={index > 0 || !swanOut} x={index * SYMBOL_SIZE} zIndex={seat.pop > 0.01 || seat.nerves ? 2 : 1}>
				<Container>
					{#if seat.pop > 0.01 && seat.read && seat.counts}
						<Sprite key="fxGlow" anchor={0.5} x={SYMBOL_SIZE / 2} y={-SEAT_ROW * paddleY} width={SYMBOL_SIZE * 2.2} height={SYMBOL_SIZE * 2.2} tint={0xffd978} blendMode="add" alpha={Math.min(1, seat.pop * 3)} />
					{/if}
				</Container>
				<SeatPaddle {seat} grow={seatShow.forward} />
			</Container>
		{/each}
	</Container>
</BoardContainer>
