<script lang="ts">
	import { Container, Rectangle, Sprite, Text } from 'pixi-svelte';

	import { BAR_KIT } from '../game/barKit';
	import { BOARD_SIZES, SEAT_ROW, SYMBOL_SIZE } from '../game/constants';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { canvasLine } from '../game/i18nText';
	import { BONE } from '../game/palette';
	import { say } from '../game/say';
	import { FLOOR, LIFT } from '../game/seatLayout';
	import { seatShow } from '../game/seatShow.svelte';
	import BarSlice from './ui/BarSlice.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import NineSlice from './NineSlice.svelte';
	import SeatPaddle from './SeatPaddle.svelte';
	import SwanBird from './SwanBird.svelte';

	/**
	 * Will she wake? Her box leaves the row, comes down over the reels three times its size, and everything of her beat
	 * happens there: the breath, the eye, the head, the paddle and its number. Then it goes home and the row is read.
	 * It is the box of the first seat with the same bird and the same paddle in it, so where it starts and where it ends
	 * nothing jumps; the seat it has left stands empty meanwhile (Seats.svelte).
	 */
	const ZOOM = 3;
	const TOP = 12;
	const swan = $derived(seatShow.seats[0]);
	const close = $derived(seatShow.close);
	const scale = $derived((1 + (ZOOM - 1) * close) * (1 + 0.06 * seatShow.push));
	/** the middle of its foot: at home under reel 1's seat, up close in the middle of the board */
	const at = $derived({
		x: SYMBOL_SIZE / 2 + (BOARD_SIZES.width / 2 - SYMBOL_SIZE / 2) * close,
		y: (TOP + SEAT_ROW * ZOOM) * close,
	});
	const caption = $derived(seatShow.caption ? canvasLine(say(`ui.${seatShow.caption}`)) : '');
	const PLATE = { w: SYMBOL_SIZE * 3.7, h: 50 };
	const FRAME = { out: 6.5 };
</script>

<BoardContainer>
	<Container visible={close > 0}>
		<Sprite key="fxGlow" anchor={0.5} x={at.x} y={at.y - (SEAT_ROW * scale) / 2} width={SYMBOL_SIZE * scale * 2.1} height={SEAT_ROW * scale * 2.1} tint={0xffd58a} alpha={0.55 * close + 0.35 * seatShow.flash} />
		<Sprite
			key="swWinBurst"
			anchor={0.5}
			x={at.x}
			y={at.y - (SEAT_ROW * scale) / 2}
			width={SYMBOL_SIZE * scale * (1.1 + 0.75 * (1 - seatShow.flash))}
			height={SYMBOL_SIZE * scale * (1.1 + 0.75 * (1 - seatShow.flash))}
			alpha={Math.min(1, seatShow.flash * 1.6)}
			visible={seatShow.flash > 0.01}
		/>
		<Container x={at.x + swan.nerves * 1.5} y={at.y} {scale}>
			<Container x={-SYMBOL_SIZE / 2}>
				<!-- the box is an arch with nothing behind its corners; out of the row it gets the wall and the frame of the house -->
				<Container alpha={Math.min(1, close * 3)}>
					<Sprite key="swBoardBacking" width={SYMBOL_SIZE} height={SEAT_ROW} y={-SEAT_ROW} />
					<NineSlice key="swBoardFrame" x={-FRAME.out} y={-SEAT_ROW - FRAME.out} width={SYMBOL_SIZE + FRAME.out * 2} height={SEAT_ROW + FRAME.out * 2} slice={128} margin={4} k={FRAME.out / 58} />
				</Container>
				<Sprite key="swSeatBox" y={-SEAT_ROW} width={SYMBOL_SIZE} height={SEAT_ROW} />
				<Sprite key="swSeatBoxLit" y={-SEAT_ROW} width={SYMBOL_SIZE} height={SEAT_ROW} alpha={Math.max(swan.lit, 0.55 * seatShow.flash, 0.18 * seatShow.push)} />
				<Container>
					<Rectangle isMask x={0} y={-SEAT_ROW * 1.4} width={SYMBOL_SIZE} height={SEAT_ROW * 1.4 - 6} />
					<Container x={SYMBOL_SIZE / 2} y={FLOOR - LIFT[0] * Math.min(1, swan.up)}>
						<SwanBird wake={seatShow.wake} big />
					</Container>
				</Container>
				<Sprite key={swan.read ? 'swSeatRailLit' : 'swSeatRail'} y={-SEAT_ROW} width={SYMBOL_SIZE} height={SEAT_ROW} />
				<Container>
					<Rectangle isMask x={-SYMBOL_SIZE} y={-SEAT_ROW * 2} width={SYMBOL_SIZE * 3} height={SEAT_ROW * 2 - 3} />
					<SeatPaddle seat={swan} grow={0} />
				</Container>
			</Container>
		</Container>
	</Container>
	<Container visible={!!caption && close > 0.4} x={BOARD_SIZES.width / 2} y={TOP + SEAT_ROW * ZOOM + 6} alpha={Math.min(1, Math.max(0, close * 2.5 - 1))}>
		<BarSlice part={BAR_KIT.plate} x={-PLATE.w / 2} y={-PLATE.h / 2} width={PLATE.w} height={PLATE.h} k={PLATE.h / BAR_KIT.plate.size[1]} />
		<Text text={caption} anchor={0.5} style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: 23, fill: BONE }} />
	</Container>
</BoardContainer>
