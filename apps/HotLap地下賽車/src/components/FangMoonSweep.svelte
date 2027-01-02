<script lang="ts">
	// Reel FX v1's column light at the spin press, HOT LAP's own: on each reel a slanted headlight beam slides down
	// from above the board and fades - a wide amber shaft with a thin warm-white core. Same timing table as v1 (the
	// middle reel first, spreading out).
	import { Sprite, Graphics, Container } from 'pixi-svelte';
	import type { Graphics as Ink } from 'pixi.js';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { columnSweepAlpha, columnSweepTiming } from '../game/reelFxV1';
	import { stateGame } from '../game/stateGame.svelte';
	import { spinBreathElapsed } from '../game/spinBreath.svelte';
	import BoardContainer from './BoardContainer.svelte';

	const COLS = BOARD_DIMENSIONS.x;
	const MID_Y = (BOARD_DIMENSIONS.y * SYMBOL_SIZE) / 2;
	const LEAN = 0.2;
	const columns = Array.from({ length: COLS }, (_, i) => i);
	const timing = columnSweepTiming(COLS);
	const time = $derived(spinBreathElapsed());
	const accent = $derived(stateGame.hostess==='jade' ? 0x36cdff : 0xff8b28);
	// Project pairs of lane markings from the vanishing point. Leave the
	// middle of the reels and the driver's face clear through the push.
	function lanes(g: Ink) {
		g.clear();
		const s = SYMBOL_SIZE, centre = getSymbolX(2);
		for (let i=0; i<13; i++) {
			const p = (time-12-i*10)/445;
			if (p<=0 || p>=1) continue;
			const a = Math.sin(p*Math.PI)**1.4;
			const depth = .76+1.1*p*p;
			const slope = ((i*7)%13-6)/6;
			const span = (.34+.18*(i%4))*a;
			for (const side of [-1,1]) {
				// The driver occupies the upper-right side of the garage.
				if (side > 0 && slope < 0) continue;
				const x = centre+side*s*(2.55+depth*.69+.05*(i%3));
				const y = MID_Y+s*slope*depth*1.33;
				const dx = side*s*span, dy = s*slope*span*.76;
				g.moveTo(x,y).lineTo(x+dx,y+dy).lineTo(x,y+.04*s*a)
					.closePath().fill({color:accent,alpha:.77*a});
				g.moveTo(x,y).lineTo(x+dx*.66,y+dy*.66)
					.stroke({width:s*.013,alpha:a*.84,color:0xfff5dc});
			}
		}
	}
</script>

<BoardContainer>
	{#if time < 590}
		<Graphics draw={lanes} eventMode="none" blendMode="add" />
	{/if}
	{#each columns as col (col)}
		{@const a = columnSweepAlpha(col, time, COLS)}
		{#if a > 0}
			{@const u = (time-timing.startMs[col])/(timing.endMs[col]-timing.startMs[col])}
			{@const drop = (.5-u)*SYMBOL_SIZE*4.85}
			<Sprite key="fxGlow" anchor={0.5} x={getSymbolX(col) - drop * Math.sin(LEAN)} y={MID_Y - drop} rotation={LEAN}
				width={SYMBOL_SIZE * 1.38} height={SYMBOL_SIZE * 5.3} tint={accent} blendMode="add" alpha={a * .88} />
			<Container x={getSymbolX(col)} y={MID_Y-drop} rotation={-.12} alpha={a}>
				<Sprite key="hlLightTrail" anchor={.5} width={SYMBOL_SIZE*1.26} height={SYMBOL_SIZE*.15} tint={accent} blendMode="add" />
				<Sprite key="hlLightTrail" anchor={.5} width={SYMBOL_SIZE*.93} height={SYMBOL_SIZE*.047} blendMode="add" />
				{#each [-1,1] as side}
					<Sprite key="hlLightTrail" x={side*SYMBOL_SIZE*.35} y={-SYMBOL_SIZE*.58} anchor={.5}
						width={SYMBOL_SIZE*1.55} height={SYMBOL_SIZE*.053} rotation={Math.PI*.54} tint={accent} blendMode="add" />
				{/each}
			</Container>
			<Sprite key="fxGlow" anchor={0.5} x={getSymbolX(col) - drop * Math.sin(LEAN)} y={MID_Y - drop} rotation={LEAN}
				width={SYMBOL_SIZE * 0.32} height={SYMBOL_SIZE * 4.4} tint={0xfff0d8} blendMode="add" alpha={a * 0.85} />
		{/if}
	{/each}
</BoardContainer>
