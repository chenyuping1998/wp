<script lang="ts">
	/**
	 * 12-15: the BONUS's first round stalled as its seats started spinning. That spin was the first time the GPU drew
	 * the seats' blur, through their mask (15 card shapes: too many points to batch, so the mask has its own shader),
	 * with the strip's tiles, and it set those up right then: one frame of 140-226 ms on this Mac's real GPU (Chrome,
	 * WebGPU and WebGL); later rounds smooth. This draws the first round's spin once, exactly as BonusBoard.svelte will
	 * (same place and scale, every seat spinning, the same blur and mask), at 1 % while the transition into the BONUS
	 * holds its painted wall over the whole screen (TIMING.transition.entry.white at 1, up to the scene swap). The setup
	 * cost lands there, out of sight; the camera's pull-back onto the board starts after the swap. Into the FREE GAME
	 * nothing is drawn.
	 */
	import { BlurFilter } from 'pixi.js';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock } from '../game/clock.svelte';
	import { TIMING } from '../game/refTiming';
	import { BONUS, SEAT_SPIN_BLUR, SEAT_STRIP_KEYS, bonusColX, bonusRowY } from '../game/constants';

	const context = getContext();
	/** from the wall's full hold to the swap (3.05 -> 3.25 s into the 6.5) */
	const FROM = TIMING.transition.entry.white[1][0];
	const TO = TIMING.transition.toBonusSwitch;
	const on = $derived.by(() => {
		const tr = fx.transition;
		if (!tr || tr.dir !== 'toBonus' || context.stateGame.feature !== 'BONUS') return false;
		const t = (clock.now - tr.start) / 1000;
		return t >= FROM && t < TO;
	});
	const layout = $derived(context.stateGameDerived.bonusLayout());
	const blur = [new BlurFilter(SEAT_SPIN_BLUR)];
	const C = BONUS.cell;
	/** BonusBoard's seat card (ypSEAT's ink inside its cell) */
	const CARD = { w: C * 0.88, h: C * 0.96, r: C * 0.1 };
	/** every seat, as in a first round (all empty): three tiles of the strip each, every tile used */
	const SEATS = Array.from({ length: BONUS.cols * BONUS.seats }, (_, i) => ({ col: i % BONUS.cols, row: Math.floor(i / BONUS.cols) }));
</script>

{#if on}
	<MainContainer>
		<Container x={layout.x} y={layout.y} scale={layout.scale} pivot={{ x: BONUS.width / 2, y: BONUS.height / 2 }} alpha={0.01}>
			<Container filters={blur}>
				<Graphics
					isMask
					draw={(g) => {
						for (const s of SEATS) g.roundRect(bonusColX(s.col) - CARD.w / 2, bonusRowY(s.row) - CARD.h / 2, CARD.w, CARD.h, CARD.r).fill(0xffffff);
					}}
				/>
				{#each SEATS as s, i (i)}
					{#each [-1, 0, 1] as j (j)}
						<Sprite key={SEAT_STRIP_KEYS[(i * 3 + j + 1) % SEAT_STRIP_KEYS.length]} anchor={0.5} x={bonusColX(s.col)} y={bonusRowY(s.row) + C * j * 0.5} width={C} height={C} />
					{/each}
				{/each}
			</Container>
		</Container>
	</MainContainer>
{/if}
