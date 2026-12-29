<script lang="ts">
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { bookEventAmountToCountUpString, bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { easeOut } from '../game/animate';
	import { GAVEL_ART, PANEL_SLICE, SOLD_ART } from '../game/artMetrics';
	import { BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { INK } from '../game/palette';
	import { seatShow } from '../game/seatShow.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import GoldText from './GoldText.svelte';
	import NineSlice from './NineSlice.svelte';

	/**
	 * The one multiplication of a spin (or of a whole sale). First the sum as it stands, "line wins × number"; the gavel
	 * winds up and comes down on the table beside the card; the whole table jumps, SOLD! is stamped over the card and the
	 * sum runs up to what it pays, as the book settles it. SOLD appears here and nowhere else.
	 *
	 * The figures stand in the middle of the card. The gavel comes in from the left, large: raised, its head is beside the
	 * figures, and when it is down it lies under them, so nothing is ever read through it. From the left, because the cast
	 * stands on the right and makes the same blow at the same moment (and the swan holds her paddle up there until then).
	 */
	const W = SYMBOL_SIZE * 4.8;
	const H = SYMBOL_SIZE * 2.1;
	const MIDDLE = BOARD_SIZES.height * 0.41;
	const gavel = $derived(seatShow.gavel);

	const SIZE = SYMBOL_SIZE * 2.9;
	const PIVOT = { x: GAVEL_ART.pivot.x / GAVEL_ART.size, y: GAVEL_ART.pivot.y / GAVEL_ART.size };
	/** turned this far, the head stands upright and its face lies flat on the table */
	const FLAT = -0.38;
	const REST = 0.15;
	const HIGH = 0.62;
	/** where the head meets the table, and the end of the handle it turns about */
	const HIT = { x: SYMBOL_SIZE * 1.15, y: SYMBOL_SIZE * 2.24 };
	const HAND = { x: HIT.x + SIZE * 0.79, y: HIT.y - SIZE * 0.042 };

	/** until it falls it keeps to the side, clear of the figures */
	const aside = $derived(!gavel ? 0 : gavel.swing >= 1 ? 26 * (2 - gavel.swing) : 26 + 50 * (1 - gavel.swing ** 3));
	/** the head jumps back off the table twice before it lies still */
	const bounce = (u: number) => (u <= 0 || u >= 1 ? 0 : Math.abs(Math.sin(u * Math.PI * 2.2)) * 0.11 * (1 - u) ** 2.4);
	const up = $derived(!gavel ? 0 : gavel.swing <= 1 ? gavel.swing : 2 - gavel.swing);
	const angle = $derived(!gavel ? 0 : gavel.struck ? FLAT + bounce(gavel.after) : gavel.swing <= 1 ? REST + (HIGH - REST) * gavel.swing : FLAT + (HIGH - FLAT) * (2 - gavel.swing));
	const shock = $derived(gavel?.struck ? Math.min(1, gavel.after * 1.7) : 0);
	/** SOLD and its number stand in the middle together */
	const stampW = W * 0.52;
	const factor = $derived(gavel ? { text: `×${gavel.value}`, size: gavel.length >= 4 ? 50 : 62 } : { text: '', size: 0 });
	const factorW = $derived(factor.text.length * factor.size * 0.56);
</script>

{#if gavel}
	<BoardContainer>
		<Container x={BOARD_SIZES.width / 2} y={MIDDLE} alpha={gavel.alpha}>
			<Sprite key="fxGlow" anchor={0.5} width={W * 1.4} height={H * 1.9} tint={0x2b211c} alpha={0.6} />
			<Container>
				{#if shock > 0 && shock < 1}
					<Sprite key="fxGlow" anchor={0.5} y={-H * 0.3} width={W * (1.1 + 0.4 * shock)} height={H * (1.5 + 0.6 * shock)} tint={0xffd58a} alpha={0.8 * (1 - shock)} />
					<Sprite key="swWinBurst" anchor={0.5} y={-H * 0.34} width={W * (0.75 + 0.6 * easeOut(shock))} height={W * (0.75 + 0.6 * easeOut(shock))} alpha={Math.min(1, 1.8 * (1 - shock))} />
				{/if}
			</Container>
			<!-- the card takes the blow too: it is pressed down on the side of the gavel and swings back -->
			<Container rotation={gavel.struck ? -0.035 * Math.sin(gavel.after * 15) * (1 - gavel.after) ** 2 : 0} scale={1 + 0.05 * up}>
				<NineSlice key="swPanel" x={-W / 2} y={-H / 2} width={W} height={H} slice={PANEL_SLICE.slice} k={0.42} />
				<Container>
					{#if !gavel.struck}
						<GoldText
							variant="ink"
							text={`${bookEventAmountToCurrencyString(gavel.lineWin)} × ${gavel.value}`}
							fontSize={78}
							maxWidth={W * 0.68}
							fill={INK}
							fontFamily={DISPLAY_FONT}
							fontWeight={DISPLAY_FONT_WEIGHT}
						/>
					{:else}
						<GoldText
							variant="ink"
							text={bookEventAmountToCountUpString(gavel.shown, gavel.amount)}
							y={H * 0.07}
							fontSize={92 * (1 + 0.1 * Math.sin(Math.PI * Math.min(1, gavel.after)))}
							maxWidth={W * 0.8}
							fill={INK}
							fontFamily={DISPLAY_FONT}
							fontWeight={DISPLAY_FONT_WEIGHT}
						/>
						<Container y={-H * 0.44} rotation={-0.05} scale={1 + 1.1 * (1 - gavel.stamp)} alpha={Math.min(1, gavel.stamp * 3)}>
							<Sprite key="swSoldStamp" anchor={0.5} x={-factorW / 2} width={stampW} height={(stampW * SOLD_ART.h) / SOLD_ART.w} />
							<Text
								text={factor.text}
								anchor={{ x: 0, y: 0.5 }}
								x={stampW / 2 - factorW / 2 + 6}
								y={H * 0.15}
								style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: factor.size, fill: 0xc53d22, stroke: { color: 0xfff3d6, width: 10, join: 'round' } }}
							/>
						</Container>
					{/if}
				</Container>
			</Container>
			<!-- drawn for a right hand; here it is the mirror image -->
			<Container scale={{ x: -1, y: 1 }}>
				<!-- its shadow gathers under the head as it comes down -->
				<Sprite key="fxGlow" anchor={0.5} x={HIT.x + aside} y={HIT.y} width={SIZE * (0.75 + 0.5 * up)} height={SIZE * 0.2} tint={0x120c08} alpha={0.85 - 0.5 * up} />
				<Container>
					{#if shock > 0 && shock < 1}
						<Sprite key="swImpact" anchor={0.5} x={HIT.x} y={HIT.y} width={SIZE * (0.7 + 0.9 * easeOut(shock))} height={SIZE * (0.35 + 0.45 * easeOut(shock))} alpha={Math.min(1, 1.6 * (1 - shock))} />
						<Sprite key="fxDust" anchor={{ x: 0.5, y: 0.92 }} x={HIT.x} y={HIT.y + 8} width={SIZE * (0.6 + 0.8 * easeOut(shock))} height={SIZE * (0.6 + 0.8 * easeOut(shock)) * 0.43} tint={0xf3e7cf} alpha={0.95 * (1 - shock)} />
					{/if}
				</Container>
				<Sprite key="swGavel" anchor={PIVOT} x={HAND.x + aside + 170 * (1 - gavel.arrive)} y={HAND.y - 26 * up} width={SIZE * (1 + 0.1 * up)} height={SIZE * (1 + 0.1 * up)} rotation={angle} />
			</Container>
		</Container>
	</BoardContainer>
{/if}
