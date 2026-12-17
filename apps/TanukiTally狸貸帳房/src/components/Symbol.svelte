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
	 *   - a winning cell hits, flashes and plays its own move (symbolState 'win'; game/symbolWin.svelte.ts),
	 *     the rest darken toward the ink (stateGame.winLit).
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
	import KeyTurn from './KeyTurn.svelte';
	import { stateBet } from 'state-shared';
	import { LAND_ACT_MS, LAND_ACT_SPEED, FRAME_ACT_MS, frameActKey, hasFrameAct, landSquash, noteSymbolAct, winOnlyFrameKey, noteWinOnlyAct } from '../game/symbolFrameAct';
	import { SYMBOL_IDLE } from '../game/symbolIdleMotion';
	import {
		WIN_ACT_SPEED,
		WIN_RELEASE_MS,
		winStartFor,
		winAmp,
		winPop,
		winFlash,
		winGlints,
		winFrameAlpha,
		winReplay,
		winCells,
		idleActAllowed,
		teaseLive,
	} from '../game/symbolWin.svelte';
	import { easeOutCubic } from '../game/clock.svelte';
	import { ink, fitInk, PLATE_FIELDS } from '../game/inkCentre';

	type Props = { reelIndex: number; row: number | null; rawSymbol: RawSymbol; state: SymbolState; spinning: boolean };
	const props: Props = $props();
	const context = getContext();
	const isLow = $derived(props.rawSymbol.name === 'L1' || props.rawSymbol.name === 'L2' || props.rawSymbol.name === 'L3');

	const size = SYMBOL_SIZE * SYMBOL_SCALE;
	const key = $derived(props.row === null ? null : cellKey(props.reelIndex, props.row));
	const coin = $derived(key && props.rawSymbol.name === 'C' ? context.stateGame.coins[key] : undefined);
	const keyTurnStart = $derived(coin?.type === 'key' ? coin.flippedAt + TIMING.base.coinFlip * 500 : undefined);
	const keyTurnDuration = $derived(stateBet.isTurbo ? 340 : LAND_ACT_MS);
	const pot = $derived(key && props.rawSymbol.name === 'POT' ? context.stateGame.pots[key] : undefined);
	const glowing = $derived(
		props.row !== null && context.stateGame.glow.some((p) => p.reel === props.reelIndex && p.row === props.row),
	);
	const popping = $derived(
		fx.pop !== null && props.row !== null && fx.pop.reel === props.reelIndex && fx.pop.row === props.row ? fx.pop : null,
	);
	const winning = $derived(props.state === 'win');
	const dimmed = $derived(key !== null && context.stateGame.winLit !== null && !context.stateGame.winLit.includes(key));
	// a cell easing back to rest after its presentation (the hit's settled scale would otherwise snap)
	let releasing = $state(false);
	const animating = $derived(!!coin || !!pot || glowing || !!popping || winning || releasing);
	const idleOk = $derived(!props.spinning && !animating && !dimmed && props.row !== null);
	// an idle act starts only from its first drawing: a cell that comes back to rest in the middle of its
	// idle window (after a win, a dim, a landing) waits for its next window instead of entering mid-act
	let idleSince = $state(performance.now());
	$effect(() => {
		if (idleOk) idleSince = performance.now();
	});
	const idleAge = $derived.by(() => {
		if (!idleOk || props.row === null) return -1;
		const age = symbolIdleAge(props.rawSymbol.name, clock.now, props.reelIndex, props.row);
		const start = clock.now - age;
		return age >= 0 && start >= idleSince - 34 && idleActAllowed(start, SYMBOL_IDLE[props.rawSymbol.name].duration) ? age : -1;
	});
	let landedAt = $state(-Infinity);
	let winAt = $state(-Infinity);
	let releaseAt = $state(-Infinity);
	let releaseFrom = 1;
	let landing = false;
	let wasWinning = false;
	const amp = $derived(winAmp(context.stateGame.winLit?.length ?? 0));
	/** two dynamite are down and reels still run: every stopped cell but the dynamite darkens */
	const teasing = $derived(teaseLive());
	const teaseDim = $derived(teasing && !props.spinning && !glowing && props.row !== null);
	$effect(() => {
		if (props.state === 'land' && !landing && props.row !== null) {
			landedAt = performance.now();
			noteSymbolAct(props.rawSymbol.name, landedAt, LAND_ACT_MS);
		}
		landing = props.state === 'land';
		if (winning && !wasWinning) {
			// lit in reel order, behind the spark running along the line (WinLines)
			winAt = Math.max(winStartFor(performance.now(), props.reelIndex), landedAt + LAND_ACT_MS);
			// the idle replay's acts never hold the next spin
			if (!winReplay.active) {
				noteSymbolAct(props.rawSymbol.name, winAt, FRAME_ACT_MS / WIN_ACT_SPEED);
				if (isLow || (props.rawSymbol.name === 'C' && coin?.type === 'multiplier')) noteWinOnlyAct(winAt, FRAME_ACT_MS / WIN_ACT_SPEED);
			}
			if (key) winCells[key] = winAt;
			releasing = false;
		}
		if (!winning && wasWinning) {
			if (key) delete winCells[key];
			releaseAt = performance.now();
			releaseFrom = winPop(releaseAt - winAt, amp);
			releasing = true;
			setTimeout(() => (releasing = false), WIN_RELEASE_MS + 40);
		}
		wasWinning = winning;
	});
	$effect(() => {
		// the nugget's act starts as its face shows, half way through the turn
		if (coin?.type === 'wild') noteSymbolAct('W', coin.flippedAt + TIMING.base.coinFlip * 500, LAND_ACT_MS);
		if (keyTurnStart !== undefined) noteWinOnlyAct(keyTurnStart, keyTurnDuration);
	});

	// the frame clock is only read while something on this cell moves
	const now = $derived(animating ? clock.now : 0);

	const flip = $derived.by(() => {
		if (!coin) return null;
		const p = progress(now, coin.flippedAt, coin.flippedAt + TIMING.base.coinFlip * 1000);
		const face = p >= 0.5;
		return { face, scaleX: Math.max(0.02, Math.abs(Math.cos(p * Math.PI))) };
	});
	const keyFace = $derived(flip?.face === true && keyTurnStart !== undefined);
	const keyTurning = $derived(keyTurnStart !== undefined && flip?.face === true && now < keyTurnStart + keyTurnDuration);
	const artKey = $derived.by(() => {
		const winAgeNow = winning ? clock.now - winAt : -1;
		if (flip?.face) {
			if (keyFace) return 'ttUpKEY';
			// the prize face: a glint runs round its bezel at a win (label pixels unchanged: the game prints ×n on it)
			if (coin!.type === 'multiplier') return winOnlyFrameKey('OP', winAgeNow, WIN_ACT_SPEED) ?? 'ttOrePrize';
			const age = clock.now - coin!.flippedAt - TIMING.base.coinFlip * 500;
			return frameActKey('W', age, LAND_ACT_SPEED) ?? frameActKey('W', winAgeNow, WIN_ACT_SPEED) ?? SYMBOL_KEY.W;
		}
		// the lows play their drawn win eight (Stone 12-02 picked drawn over cut-out parts)
		if (winning && !props.spinning && isLow)
			return winOnlyFrameKey(props.rawSymbol.name, winAgeNow, WIN_ACT_SPEED) ?? SYMBOL_KEY[props.rawSymbol.name];
		if (!props.spinning && props.row !== null && hasFrameAct(props.rawSymbol.name)) {
			const landAge = clock.now - landedAt;
			const winAge = winning ? clock.now - winAt : -1;
			return frameActKey(props.rawSymbol.name, landAge, LAND_ACT_SPEED) ?? frameActKey(props.rawSymbol.name, winAge, WIN_ACT_SPEED) ?? frameActKey(props.rawSymbol.name, idleAge) ?? SYMBOL_KEY[props.rawSymbol.name];
		}
		return SYMBOL_KEY[props.rawSymbol.name] ?? SYMBOL_KEY.L3;
	});
	let lastDrawn = '';
	$effect(() => {
		if (!import.meta.env.DEV || props.row === null || props.spinning || lastDrawn === artKey) return;
		lastDrawn = artKey;
		const w = window as unknown as { __TT_SYMBOL_FRAMES__?: { key: string; cell: string | null; t: number; s: string }[] };
		(w.__TT_SYMBOL_FRAMES__ ??= []).push({ key: artKey, cell: key, t: performance.now(), s: props.state });
		if (w.__TT_SYMBOL_FRAMES__.length > 8000) w.__TT_SYMBOL_FRAMES__.splice(0, 2000);
	});
	const popScale = $derived(popping ? keyed(TIMING.spark.popKeys, (now - popping.start) / 1000) : 1);
	const popAlpha = $derived(popping ? Math.min(1, (now - popping.start) / 1000 / TIMING.spark.popFadeIn) : 1);
	// ── the win (game/symbolWin.svelte.ts) ──
	const winT = $derived(winning ? now - winAt : -1);
	const winScale = $derived(
		winning ? winPop(winT, amp) : releasing ? releaseFrom + (1 - releaseFrom) * easeOutCubic(Math.min(1, (now - releaseAt) / WIN_RELEASE_MS)) : 1,
	);
	const flash = $derived(winning && !keyTurning ? winFlash(winT) : 0);
	const glints = $derived(winning && !isLow ? winGlints(winT, size) : null);
	const name = $derived(props.rawSymbol.name);
	const framed = $derived(keyFace || name === 'POT' || (flip?.face && coin?.type === 'multiplier'));
	// Keep the hand-drawn frame and its silhouette at the same scale within each tier.
	const artSize = $derived(size * (isLow ? 0.88 : name === 'H1' || name === 'H2' ? 1.08 : 1));
	const frameAlpha = $derived(winning ? winFrameAlpha(winT) : releasing ? 1 - Math.min(1, (now - releaseAt) / WIN_RELEASE_MS) : 0);
	const potPop = $derived(pot ? 1 + 0.25 * Math.max(0, 1 - (now - pot.at) / 300) : 1);
	const glowPulse = $derived(glowing ? 0.55 + 0.45 * Math.sin((now / 1000) * Math.PI * 3) : 0);
	// the landing squash and rebound (2026-12-06 review "Poor animations"), on cells with a drawn act
	const squash = $derived(!props.spinning && props.row !== null && hasFrameAct(props.rawSymbol.name) ? landSquash(clock.now - landedAt) : { x: 1, y: 1 });
	const glowScale = $derived(glowing ? 1 + 0.08 * glowPulse : 1);

	const numberStyle = (fontSize: number, fill = GREY.ink) => ({
		fontFamily: NUMBER_FONT,
		fontSize,
		fill,
		stroke: { color: GREY.paper, width: 4, join: 'round' as const },
	});
	// Labels sit on the art's own clean fields, ink-centred (2026-12-02): the prize figure's ×n pair on the
	// ore's cream label, WILD on the nugget's banner, SCATTER on the dynamite's ribbon.
	const wildStyle = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size * 0.125, fill: GREY.ink };
	const signStyle = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size * 0.24, fill: GREY.ink, stroke: { color: GREY.paper, width: 4, join: 'round' as const } };
	type Field = { cx: number; cy: number; w: number; h: number };
	const labelAt = (field: Field, text: string, style: Parameters<typeof ink>[1]) => {
		const i = ink(text, style);
		const k = fitInk(i, field.w * size * 0.9, field.h * size * 0.92);
		return { x: field.cx * size + i.x * k, y: field.cy * size + i.y * k, k };
	};
	const wildAt = $derived(labelAt(PLATE_FIELDS.wildBanner, 'WILD', wildStyle));
	const potStyle = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size * 0.15, fill: GREY.paper };
	/** the sack's WILD ×n tag on its ink strip (0.84 x 0.24 of the cell at y 0.3) */
	const potTag = $derived.by(() => {
		const text = pot ? `WILD ×${pot.multiplier}` : 'WILD';
		const i = ink(text, potStyle);
		const k = fitInk(i, size * 0.66, size * 0.15);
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

<!-- losers darken toward the ink (v7 faded them toward the paper, so a cream winner sat on a pale board) -->
<Container alpha={props.spinning ? 0.92 : 1} tint={dimmed || teaseDim ? 0x77685c : 0xffffff}>
	<!-- (the winner's ray burst is drawn under every winning card: WinBursts.svelte) -->
	<!-- dynamite waiting / triggering: rays turning behind it, under the stick.
	     Always mounted (alpha 0 when idle): pixi appends a conditional child last, over the symbol. -->
	<Sprite key="ttBurst" anchor={0.5} rotation={glowing ? now / 900 : 0} width={size * (1.28 + 0.12 * glowPulse)} height={size * (1.28 + 0.12 * glowPulse)} alpha={glowing ? 0.5 + 0.4 * glowPulse : 0} />
	<Container scale={{ x: (flip?.scaleX ?? 1) * popScale * winScale * glowScale * squash.x, y: popScale * winScale * glowScale * squash.y }} alpha={popAlpha}>
		<Sprite key={artKey} anchor={0.5} y={size * 0.025} width={artSize * 1.02} height={artSize} tint={0x0b1425} alpha={0.24} visible={!keyFace && !isLow && !props.spinning} />
		{#if keyFace}
			<KeyTurn start={keyTurnStart} {now} size={artSize} duration={keyTurnDuration} />
		{:else}
			<Sprite key={artKey} anchor={0.5} width={artSize} height={artSize} />
		{/if}
		<!-- the hit's flash: the card added onto itself -->
		<!-- (a waiting dynamite breathes with the same additive twin; its code-drawn ring went 12-02) -->
		<Sprite key={artKey} anchor={0.5} width={artSize} height={artSize} blendMode="add" alpha={flash + (glowing ? 0.1 + 0.22 * glowPulse : 0)} visible={flash > 0 || glowing} />
		<!-- a framed card wears its own frame gilded while it is lit (replaces v7's code-drawn outline) -->
		<Sprite key="ttWinFrame" anchor={0.5} width={size} height={size} alpha={frameAlpha} visible={framed && frameAlpha > 0} />
		<SymbolIdle name={props.rawSymbol.name} age={idleAge} size={artSize} />
		<!-- the 12-05 firework and pouch carry no ribbon: no SCATTER / WILD print on them; a flipped ore still says what it became -->
		{#if keyFace}
			<Container y={size * 0.34}>
				<Sprite key="ttPanelButton" anchor={0.5} width={size * 0.54} height={size * 0.21} />
				<Text anchor={0.5} text="KEY" style={potStyle} />
			</Container>
		{:else if flip?.face && coin?.type === 'wild'}
			<Text anchor={0.5} x={wildAt.x} y={wildAt.y} scale={wildAt.k} text="WILD" style={wildStyle} />
		{/if}
		{#if flip?.face && prize}
			<!-- the display face's × is a dot at this size: the sign in the title face, the figure in the display face -->
			<Text anchor={0.5} x={prize.sign.x} y={prize.sign.y} scale={prize.k} text="×" style={signStyle} />
			<Text anchor={0.5} x={prize.num.x} y={prize.num.y} scale={prize.k} text={prize.text} style={prize.numStyle} />
		{/if}
		{#if props.rawSymbol.name === 'POT'}
			<Container y={size * 0.3} scale={potPop}>
				<!-- the WILD ×n tag on the game's painted red plate (was a code-drawn ink strip, 12-03) -->
				<Sprite key="ttPanelButton" anchor={0.5} width={size * 0.86} height={size * 0.29} />
				<Text anchor={0.5} x={potTag.x} y={potTag.y} scale={potTag.k} text={potTag.text} style={potStyle} />
			</Container>
		{/if}
	</Container>
	<!-- four painted gold glints popping round a winner -->
	{#each [0, 1, 2, 3] as i (i)}
		<Sprite
			key="ttFxSparkle"
			anchor={0.5}
			x={glints?.[i].x ?? 0}
			y={glints?.[i].y ?? 0}
			rotation={glints?.[i].rotation ?? 0}
			width={size * 0.3 * (glints?.[i].scale ?? 0)}
			height={size * 0.17 * (glints?.[i].scale ?? 0)}
			visible={!!glints?.[i].visible}
		/>
	{/each}
</Container>
