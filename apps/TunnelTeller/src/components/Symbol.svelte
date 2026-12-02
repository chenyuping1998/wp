<script lang="ts">
	/**
	 * One base-game cell, grey placeholder art (assets.ts SYMBOL_KEY). Everything
	 * that happens to a cell after the stop is read from state the book handlers
	 * set, with its start time:
	 *   - an ore (C) flips over 0.5 s to a gold-nugget WILD or a prize ore whose
	 *     multiplier the client prints (stateGame.coins);
	 *   - a sack WILD prints WILD ×n once its multiplier is read (stateGame.pots);
	 *   - dynamite glows while it is the beat (stateGame.glow), and the spark's
	 *     dynamite pops in 0.1 -> 1.3 -> 0.9 -> 1.15 -> 1.0 (fx.pop);
	 *   - a winning cell pulses (symbolState 'win'), the rest dim (stateGame.winLit).
	 */
	import { Container, Sprite, Text, Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock, progress, keyed } from '../game/clock.svelte';
	import { cellKey } from '../game/stateGame.svelte';
	import { TIMING } from '../game/refTiming';
	import { SYMBOL_KEY, SYMBOL_SIZE, SYMBOL_SCALE, GREY } from '../game/constants';
	import { NUMBER_FONT, GAME_FONT } from '../game/fonts';
	import type { RawSymbol, SymbolState } from '../game/types';
	import { symbolIdleAge } from '../game/symbolIdleMotion';
	import SymbolIdle from './SymbolIdle.svelte';
	import { LAND_ACT_MS, LAND_ACT_SPEED, frameActKey, hasFrameAct, noteSymbolAct } from '../game/symbolFrameAct';
	import { ink, fitInk, PLATE_FIELDS } from '../game/inkCentre';

	type Props = { reelIndex: number; row: number | null; rawSymbol: RawSymbol; state: SymbolState; spinning: boolean };
	const props: Props = $props();
	const context = getContext();

	const size = SYMBOL_SIZE * SYMBOL_SCALE;
	const key = $derived(props.row === null ? null : cellKey(props.reelIndex, props.row));
	const coin = $derived(key && props.rawSymbol.name === 'C' ? context.stateGame.coins[key] : undefined);
	const pot = $derived(key && props.rawSymbol.name === 'POT' ? context.stateGame.pots[key] : undefined);
	const glowing = $derived(
		props.row !== null && context.stateGame.glow.some((p) => p.reel === props.reelIndex && p.row === props.row),
	);
	const popping = $derived(
		fx.pop !== null && props.row !== null && fx.pop.reel === props.reelIndex && fx.pop.row === props.row ? fx.pop : null,
	);
	const winning = $derived(props.state === 'win');
	const dimmed = $derived(key !== null && context.stateGame.winLit !== null && !context.stateGame.winLit.includes(key));
	const animating = $derived(!!coin || !!pot || glowing || !!popping || winning);
	const idleAge = $derived(!props.spinning && !animating && !dimmed && props.row !== null ? symbolIdleAge(props.rawSymbol.name, clock.now, props.reelIndex, props.row) : -1);
	let landedAt = $state(-Infinity);
	let winAt = $state(-Infinity);
	let landing = false;
	let wasWinning = false;
	$effect(() => {
		if (props.state === 'land' && !landing && props.row !== null) {
			landedAt = performance.now();
			noteSymbolAct(props.rawSymbol.name, landedAt, LAND_ACT_MS);
		}
		landing = props.state === 'land';
		if (winning && !wasWinning) {
			winAt = Math.max(performance.now(), landedAt + LAND_ACT_MS);
			noteSymbolAct(props.rawSymbol.name, winAt);
		}
		wasWinning = winning;
	});
	$effect(() => {
		// the nugget's act starts as its face shows, half way through the turn
		if (coin?.type === 'wild') noteSymbolAct('W', coin.flippedAt + TIMING.base.coinFlip * 500, LAND_ACT_MS);
	});

	// the frame clock is only read while something on this cell moves
	const now = $derived(animating ? clock.now : 0);

	const flip = $derived.by(() => {
		if (!coin) return null;
		const p = progress(now, coin.flippedAt, coin.flippedAt + TIMING.base.coinFlip * 1000);
		const face = p >= 0.5;
		return { face, scaleX: Math.max(0.02, Math.abs(Math.cos(p * Math.PI))) };
	});
	const artKey = $derived.by(() => {
		if (flip?.face) {
			if (coin!.type !== 'wild') return 'ttOrePrize';
			const age = clock.now - coin!.flippedAt - TIMING.base.coinFlip * 500;
			return frameActKey('W', age, LAND_ACT_SPEED) ?? SYMBOL_KEY.W;
		}
		if (!props.spinning && props.row !== null && hasFrameAct(props.rawSymbol.name)) {
			const landAge = clock.now - landedAt;
			const winAge = winning ? clock.now - winAt : -1;
			return frameActKey(props.rawSymbol.name, landAge, LAND_ACT_SPEED) ?? frameActKey(props.rawSymbol.name, winAge) ?? frameActKey(props.rawSymbol.name, idleAge) ?? SYMBOL_KEY[props.rawSymbol.name];
		}
		return SYMBOL_KEY[props.rawSymbol.name] ?? SYMBOL_KEY.L3;
	});
	let lastDrawn = '';
	$effect(() => {
		if (!import.meta.env.DEV || props.row === null || props.spinning || lastDrawn === artKey) return;
		lastDrawn = artKey;
		const w = window as unknown as { __TT_SYMBOL_FRAMES__?: { key: string; cell: string | null; t: number }[] };
		(w.__TT_SYMBOL_FRAMES__ ??= []).push({ key: artKey, cell: key, t: performance.now() });
		if (w.__TT_SYMBOL_FRAMES__.length > 8000) w.__TT_SYMBOL_FRAMES__.splice(0, 2000);
	});
	const popScale = $derived(popping ? keyed(TIMING.spark.popKeys, (now - popping.start) / 1000) : 1);
	const popAlpha = $derived(popping ? Math.min(1, (now - popping.start) / 1000 / TIMING.spark.popFadeIn) : 1);
	const winScale = $derived(winning ? 1 + 0.08 * Math.sin(((now % 500) / 500) * Math.PI * 2) : 1);
	const potPop = $derived(pot ? 1 + 0.25 * Math.max(0, 1 - (now - pot.at) / 300) : 1);
	const glowPulse = $derived(glowing ? 0.55 + 0.45 * Math.sin((now / 1000) * Math.PI * 3) : 0);
	const glowScale = $derived(glowing ? 1 + 0.08 * glowPulse : 1);

	const numberStyle = (fontSize: number, fill = GREY.ink) => ({
		fontFamily: NUMBER_FONT,
		fontSize,
		fill,
		stroke: { color: GREY.paper, width: 4, join: 'round' as const },
	});
	// Labels sit on the art's own clean fields, ink-centred (2026-12-02): the prize figure's ×n pair on the
	// ore's cream label, WILD on the nugget's banner, SCATTER on the dynamite's ribbon.
	const scatterStyle = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size * 0.115, fill: GREY.paper, stroke: { color: GREY.ink, width: 2 } };
	const wildStyle = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size * 0.125, fill: GREY.ink };
	const signStyle = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size * 0.24, fill: GREY.ink, stroke: { color: GREY.paper, width: 4, join: 'round' as const } };
	type Field = { cx: number; cy: number; w: number; h: number };
	const labelAt = (field: Field, text: string, style: Parameters<typeof ink>[1]) => {
		const i = ink(text, style);
		const k = fitInk(i, field.w * size * 0.9, field.h * size * 0.92);
		return { x: field.cx * size + i.x * k, y: field.cy * size + i.y * k, k };
	};
	const scatterAt = $derived(labelAt(PLATE_FIELDS.scatterRibbon, 'SCATTER', scatterStyle));
	const wildAt = $derived(labelAt(PLATE_FIELDS.wildBanner, 'WILD', wildStyle));
	const potStyle = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size * 0.15, fill: GREY.paper };
	/** the sack's WILD ×n tag on its ink strip (0.84 x 0.24 of the cell at y 0.3) */
	const potTag = $derived.by(() => {
		const text = pot ? `WILD ×${pot.multiplier}` : 'WILD';
		const i = ink(text, potStyle);
		const k = fitInk(i, size * 0.78, size * 0.19);
		return { text, k, x: i.x * k, y: i.y * k };
	});
	/** the ×n pair: × and figure ink-centred on the label's middle line, the pair centred across it */
	const prize = $derived.by(() => {
		if (!coin || coin.type !== 'multiplier') return null;
		const F = PLATE_FIELDS.orePrize;
		const text = `${coin.multiplier}`;
		const numStyle = numberStyle(size * 0.34);
		const si = ink('×', signStyle);
		const ni = ink(text, numStyle);
		const gap = size * 0.015;
		const k = fitInk({ x: 0, y: 0, w: si.w + gap + ni.w, h: Math.max(si.h, ni.h) }, F.w * size * 0.86, F.h * size * 0.86);
		const left = F.cx * size - ((si.w + gap + ni.w) * k) / 2;
		const midY = F.cy * size;
		return {
			k,
			text,
			numStyle,
			sign: { x: left + (si.w * k) / 2 + si.x * k, y: midY + si.y * k },
			num: { x: left + (si.w + gap) * k + (ni.w * k) / 2 + ni.x * k, y: midY + ni.y * k },
		};
	});
</script>

<Container alpha={dimmed ? 0.4 : props.spinning ? 0.92 : 1}>
	<!-- dynamite waiting / triggering: rays turning behind it and a pulsing ring, under the stick.
	     Always mounted (alpha 0 when idle): pixi appends a conditional child last, over the symbol. -->
	<Sprite key="ttBurst" anchor={0.5} rotation={glowing ? now / 900 : 0} width={size * (1.28 + 0.12 * glowPulse)} height={size * (1.28 + 0.12 * glowPulse)} alpha={glowing ? 0.5 + 0.4 * glowPulse : 0} />
	<Graphics
		alpha={glowing ? 1 : 0}
		draw={(g: PixiGraphics) => {
			g.clear();
			if (!glowing) return;
			g.circle(0, 0, size * 0.56);
			g.fill({ color: GREY.glow, alpha: 0.18 + 0.22 * glowPulse });
			g.circle(0, 0, size * 0.56);
			g.stroke({ width: 9, color: GREY.glow, alpha: 0.7 + 0.3 * glowPulse });
		}}
	/>
	{#if winning}
		<Graphics
			draw={(g: PixiGraphics) => {
				g.clear();
				g.roundRect(-size / 2 - 4, -size / 2 - 4, size + 8, size + 8, 20);
				g.stroke({ width: 6, color: GREY.glow, alpha: 0.95 });
			}}
		/>
	{/if}
	<Container scale={{ x: (flip?.scaleX ?? 1) * popScale * winScale * glowScale, y: popScale * winScale * glowScale }} alpha={popAlpha}>
		<Sprite key={artKey} anchor={0.5} width={size} height={size} />
		<SymbolIdle name={props.rawSymbol.name} age={idleAge} {size} />
		{#if props.rawSymbol.name === 'S'}
			<Text anchor={0.5} x={scatterAt.x} y={scatterAt.y} scale={scatterAt.k} text="SCATTER" style={scatterStyle} />
		{:else if props.rawSymbol.name === 'W' || (flip?.face && coin?.type === 'wild')}
			<Text anchor={0.5} x={wildAt.x} y={wildAt.y} scale={wildAt.k} text="WILD" style={wildStyle} />
		{/if}
		{#if flip?.face && prize}
			<!-- the display face's × is a dot at this size: the sign in the title face, the figure in the display face -->
			<Text anchor={0.5} x={prize.sign.x} y={prize.sign.y} scale={prize.k} text="×" style={signStyle} />
			<Text anchor={0.5} x={prize.num.x} y={prize.num.y} scale={prize.k} text={prize.text} style={prize.numStyle} />
		{/if}
		{#if props.rawSymbol.name === 'POT'}
			<Container y={size * 0.3} scale={potPop}>
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						g.roundRect(-size * 0.42, -size * 0.12, size * 0.84, size * 0.24, 10);
						g.fill({ color: GREY.ink, alpha: 0.85 });
					}}
				/>
				<Text anchor={0.5} x={potTag.x} y={potTag.y} scale={potTag.k} text={potTag.text} style={potStyle} />
			</Container>
		{/if}
	</Container>
</Container>
