<script lang="ts">
	/**
	 * One base-game cell: a flat plate and the object on it (assets.ts SYMBOL_KEY; 12-24, Stone's pick B). Everything
	 * that happens to a cell after the stop is read from state the book handlers
	 * set, with its start time:
	 *   - an ore (C) flips over 0.5 s to a gold-nugget WILD or a prize ore whose
	 *     multiplier the client prints (stateGame.coins); an ore turning ×10 or more (B3 12-08, coin.big) hangs
	 *     nearly edge-on before its face shows, then its value plate stamps down at 1.3× and the card flashes
	 *     (the gold rays and the sound are the handler's, bookEventHandlerMap coinReveal);
	 *   - a sack WILD prints WILD ×n once its multiplier is read (stateGame.pots);
	 *   - dynamite glows while it is the beat (stateGame.glow), and the spark's
	 *     dynamite pops in 0.1 -> 1.3 -> 0.9 -> 1.15 -> 1.0 (fx.pop);
	 *   - a winning cell's rim turns gold and its object acts (symbolState 'win'; game/symbolRig.ts, symbolWin.svelte.ts),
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
	import SymbolRig from './SymbolRig.svelte';
	import { LABEL_PART, RIG_MS, type ActKind } from '../game/symbolRig';
	import { labelMove, labelPlace } from '../game/symbolRigView';
	import { LAND_ACT_MS, FRAME_ACT_MS, hasFrameAct, noteSymbolAct, noteWinOnlyAct } from '../game/symbolFrameAct';
	import { SYMBOL_IDLE } from '../game/symbolIdleMotion';
	import {
		WIN_RELEASE_MS,
		winStartFor,
		winAmp,
		winPop,
		winFrameAlpha,
		winRelease,
		winReplay,
		winCells,
		idleActAllowed,
		teaseLive,
	} from '../game/symbolWin.svelte';
	import { SMOOTH_MOTION, beatAt, beatPos, onBeat, burstKey, drawnTable, drawnCycle } from '../game/drawnTime';
	import { ink, fitInk, PLATE_FIELDS } from '../game/inkCentre';
	import { ANTICIPATION } from '../game/anticipation';

	type Props = { reelIndex: number; row: number | null; rawSymbol: RawSymbol; state: SymbolState; spinning: boolean };
	const props: Props = $props();
	const context = getContext();
	const isLow = $derived(props.rawSymbol.name === 'L1' || props.rawSymbol.name === 'L2' || props.rawSymbol.name === 'L3');

	const size = SYMBOL_SIZE * SYMBOL_SCALE;
	const key = $derived(props.row === null ? null : cellKey(props.reelIndex, props.row));
	const coin = $derived(key && props.rawSymbol.name === 'C' ? context.stateGame.coins[key] : undefined);
	const pot = $derived(key && props.rawSymbol.name === 'POT' ? context.stateGame.pots[key] : undefined);
	const stateGameGlow = $derived(context.stateGame.glow);
	/** the trigger's 3.5 s (refTiming entry.glow): three rounds, each dynamite a step behind the one before */
	const TRIGGER_ROUND_MS = 1100;
	const TRIGGER_STEP_MS = 130;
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
				noteSymbolAct(props.rawSymbol.name, winAt, FRAME_ACT_MS);
				if (isLow || (props.rawSymbol.name === 'C' && coin?.type === 'multiplier')) noteWinOnlyAct(winAt, FRAME_ACT_MS);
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
	});

	const FLIP_DRAWN = [0.92, 0.58, 0.16, 0.42, 0.86, 1.04];
	const POP_DRAWN = [0.5, 1.3, 0.9, 1.15, 0.98, 1];
	const GLOW_DRAWN = [1, 0.65, 0.2, 0.65];
	/** 12-16: the turn read every frame - each pose's width at the middle of its drawing, glided between (rest = 1
	 *  either side), so the card turns smoothly through the same six widths; the face still shows at half the turn */
	const flipWidth = (p: number) => {
		if (!SMOOTH_MOTION) return FLIP_DRAWN[Math.min(5, Math.floor(p * 6 + 1e-6))];
		const pos = p * 6;
		if (pos <= 0.5) return 1 + (FLIP_DRAWN[0] - 1) * (pos / 0.5);
		if (pos >= 5.5) return FLIP_DRAWN[5] + (1 - FLIP_DRAWN[5]) * ((pos - 5.5) / 0.5);
		const i = Math.floor(pos - 0.5);
		return FLIP_DRAWN[i] + (FLIP_DRAWN[i + 1] - FLIP_DRAWN[i]) * (pos - 0.5 - i);
	};

	// the frame clock is only read while something on this cell moves
	const now = $derived(animating ? clock.now : 0);

	const flip = $derived.by(() => {
		if (!coin) return null;
		const T = TIMING.base.coinFlip * 1000;
		// a ×10+ ore stops nearly edge-on (bigOreHangAt of its turn, the plain side still showing) for `hang`, then turns on
		const hang = (coin.big?.hang ?? 0) * 1000;
		const stop = ANTICIPATION.bigOreHangAt * T;
		let t = now - coin.flippedAt;
		if (hang > 0) t = t < stop ? t : t < stop + hang ? stop : t - hang;
		const p = Math.max(0, Math.min(1, t / T));
		const face = p >= 0.5;
		// 12-14 (hand-drawn timing): the turn is six poses on twos from its own start instead of |cos| every frame
		// - away, half, edge-on (where a ×10+ ore hangs: bigOreHangAt falls inside this pose), the face a third
		// open, nearly open, a touch wide, then at rest. The face still shows at half the turn (the fourth pose),
		// so the ×n, the WILD and the nugget's act start on the frame they did. One card squashed in steps: a
		// stepped turn, not drawn in-between faces.
		return { face, scaleX: t <= 0 || p >= 1 ? 1 : flipWidth(p) };
	});
	/** B3: seconds (at the highlight's pace) since a ×10+ ore's face showed, or -1 */
	const bigFaceT = $derived(
		coin?.big && coin.type === 'multiplier' ? (now - coin.flippedAt - TIMING.base.coinFlip * 500 - coin.big.hang * 1000) / 1000 / coin.big.pace : -1,
	);
	const STAMP = ANTICIPATION.bigOreStamp;
	// 12-14: the stamp's size is read on twos (1.7, the slam, the bounce, settling) and it is there from its first drawing
	const stampScale = $derived(bigFaceT >= 0 && bigFaceT < STAMP[STAMP.length - 1][0] ? keyed(STAMP, onBeat(bigFaceT, 2)) : 0);
	/** the card's own additive flash as the plate slams down: four exposures on twos, each weaker */
	const bigFlash = $derived(bigFaceT >= ANTICIPATION.bigOreSlam ? Math.max(0, 0.85 * (1 - onBeat(bigFaceT - ANTICIPATION.bigOreSlam, 2) / 0.32)) : 0);
	/** the value plate on the prize face (its scooped corners chamfered): a fraction of the card, about its centre */
	const PLATE = { cy: -0.012, w: 0.72, h: 0.555, cut: 0.085 };
	/** the object on the cell: the ore's faces are the nugget WILD and the prize plate */
	const faceName = $derived(flip?.face ? (coin!.type === 'wild' ? 'W' : 'OP') : props.rawSymbol.name);
	const artKey = $derived(faceName === 'OP' ? 'ttOrePrize' : (SYMBOL_KEY[faceName as keyof typeof SYMBOL_KEY] ?? SYMBOL_KEY.L3));
	/** the act on show and how far in it is, null at rest */
	const act = $derived.by((): { kind: ActKind; ms: number } | null => {
		if (props.spinning || props.row === null) return null;
		// dynamite waiting for the third: the fuse burns; all three down: they go off one after the other, three rounds
		if (glowing && faceName === 'S') {
			const mine = stateGameGlow.findIndex((p) => p.reel === props.reelIndex && p.row === props.row);
			const t = fx.triggerAt === null ? -1 : clock.now - fx.triggerAt - mine * TRIGGER_STEP_MS;
			if (t >= 0 && t < TRIGGER_ROUND_MS * 3 && t % TRIGGER_ROUND_MS < RIG_MS.win) return { kind: 'win', ms: t % TRIGGER_ROUND_MS };
			const landed = clock.now - landedAt;
			if (landed < RIG_MS.land) return { kind: 'land', ms: landed };
			return { kind: 'idle', ms: (landed - RIG_MS.land) % RIG_MS.idle };
		}
		const winAge = winning ? clock.now - winAt : -1;
		const won = winAge >= 0 && winAge < RIG_MS.win ? ({ kind: 'win', ms: winAge } as const) : null;
		if (flip?.face) {
			const age = coin!.type === 'wild' ? clock.now - coin!.flippedAt - TIMING.base.coinFlip * 500 : Infinity;
			return age >= 0 && age < RIG_MS.land ? { kind: 'land', ms: age } : won;
		}
		// the lows act only at a win (C1b)
		if (!hasFrameAct(faceName)) return won;
		const landAge = clock.now - landedAt;
		if (landAge >= 0 && landAge < RIG_MS.land) return { kind: 'land', ms: landAge };
		return won ?? (idleAge >= 0 && idleAge < RIG_MS.idle ? { kind: 'idle', ms: idleAge } : null);
	});
	const plateKey = $derived(['H1', 'H2', 'H3', 'H4'].includes(props.rawSymbol.name) ? `ttCell${props.rawSymbol.name}` : 'ttCellLo');
	/** the printed word rides on its part (the ribbon, the banner, the plate) */
	const ride = $derived(act && LABEL_PART[faceName] ? labelMove(LABEL_PART[faceName], faceName, act.kind, act.ms) : null);
	const label = $derived.by(() => {
		if (!ride) return { x: 0, y: 0, r: 0, sx: 1, sy: 1 };
		return { x: ride.x * size, y: ride.y * size, r: ride.r, sx: ride.sx, sy: ride.sy };
	});
	const labelRest = $derived(LABEL_PART[faceName] ? labelPlace(LABEL_PART[faceName]) : { x: 0, y: 0 });
	let lastDrawn = '';
	$effect(() => {
		const shown = act ? `${artKey}:${act.kind}` : artKey;
		if (!import.meta.env.DEV || props.row === null || props.spinning || lastDrawn === shown) return;
		lastDrawn = shown;
		const w = window as unknown as { __TT_SYMBOL_FRAMES__?: { key: string; cell: string | null; t: number; s: string }[] };
		(w.__TT_SYMBOL_FRAMES__ ??= []).push({ key: shown, cell: key, t: performance.now(), s: props.state });
		if (w.__TT_SYMBOL_FRAMES__.length > 8000) w.__TT_SYMBOL_FRAMES__.splice(0, 2000);
	});
	// 12-14: the spark's dynamite pops in as six drawings on twos (half size, over, under, over, a hair under, rest);
	// it is there from its first drawing (was a scale curve read every frame under a 0.13 s fade-in)
	const popScale = $derived(popping && now >= popping.start ? drawnTable(POP_DRAWN, (now - popping.start) / 1000, 2, 1) : popping ? POP_DRAWN[0] : 1);
	const popAlpha = 1;
	// ── the win (game/symbolWin.svelte.ts) ──
	const winT = $derived(winning ? now - winAt : -1);
	const winScale = $derived(
		winning ? winPop(winT, amp) : releasing ? 1 + (releaseFrom - 1) * winRelease(now - releaseAt) : 1,
	);
	// the lit rim leaves on a cut one drawing after the win ends (it faded over WIN_RELEASE_MS)
	const frameAlpha = $derived(winning ? winFrameAlpha(winT) : releasing && now - releaseAt < 1000 / 12 ? 1 : 0);
	const potPop = $derived(pot ? 1 + 0.25 * Math.max(0, 1 - onBeat(Math.max(0, now - pot.at) / 1000, 2) / 0.3) : 1);
	// 12-14: a waiting dynamite beats in four held states (each for four 24ths: the same 1.5 beats a second the
	// sine had) and its rays are the four ray drawings boiling on threes, turned a step with each (the same
	// average turn as the motor's); the rays are opaque - they pulsed between half and nine tenths see-through
	const glowPulse = $derived(glowing ? drawnCycle(GLOW_DRAWN, now / 1000, 4) : 0);
	const glowScale = $derived(glowing ? 1 + 0.08 * glowPulse : 1);
	const glowStep = $derived(glowing ? beatAt(now / 1000, 3) : 0);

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
	<Sprite key={burstKey(glowStep)} anchor={0.5} rotation={(glowing ? beatPos(now / 1000, 3) * 125 : 0) / 900} width={size * (1.28 + 0.12 * glowPulse)} height={size * (1.28 + 0.12 * glowPulse)} alpha={glowing ? 1 : 0} />
	<Container scale={winScale}>
		<!-- the flat cell; a winner's rim turns gold -->
		<Sprite key={plateKey} anchor={0.5} width={size} height={size} />
		<Sprite key="ttCellLit" anchor={0.5} width={size} height={size} visible={frameAlpha > 0} />
		<Container scale={{ x: (flip?.scaleX ?? 1) * popScale * glowScale, y: popScale * glowScale }} alpha={popAlpha}>
			<Sprite key={artKey} anchor={0.5} width={size} height={size} visible={!act} />
			<!-- (a stamped ×10+ ore flashes once; 12-24: the waiting dynamite burns and breathes by size, its additive
			     twin took the inks out of the palette: pink sticks, lemon rays) -->
			<Sprite key={artKey} anchor={0.5} width={size} height={size} blendMode="add" alpha={bigFlash * 0.4} visible={!act && bigFlash > 0} />
			<!-- always there: a child added later would lie over the words -->
			<Container>
				{#if act}<SymbolRig name={faceName} kind={act.kind} ms={act.ms} {size} />{/if}
			</Container>
			<SymbolIdle name={props.rawSymbol.name} age={idleAge} {size} />
			<Container x={(labelRest.x) * size + label.x} y={(labelRest.y) * size + label.y} rotation={label.r} scale={{ x: label.sx, y: label.sy }} pivot={{ x: labelRest.x * size, y: labelRest.y * size }}>
				{#if faceName === 'S'}
					<Text anchor={0.5} x={scatterAt.x} y={scatterAt.y} scale={scatterAt.k} text="SCATTER" style={scatterStyle} />
				{:else if faceName === 'W'}
					<Text anchor={0.5} x={wildAt.x} y={wildAt.y} scale={wildAt.k} text="WILD" style={wildStyle} />
				{/if}
				{#if flip?.face && prize}
					<!-- the display face's × is a dot at this size: the sign in the title face, the figure in the display face -->
					<Text anchor={0.5} x={prize.sign.x} y={prize.sign.y} scale={prize.k} text="×" style={signStyle} />
					<Text anchor={0.5} x={prize.num.x} y={prize.num.y} scale={prize.k} text={prize.text} style={prize.numStyle} />
				{/if}
			</Container>
			{#if props.rawSymbol.name === 'POT'}
				<Container y={size * 0.3} scale={potPop}>
					<!-- the WILD ×n tag on the game's painted red plate (was a code-drawn ink strip, 12-03) -->
					<Sprite key="ttPanelButton" anchor={0.5} width={size * 0.86} height={size * 0.29} />
					<Text anchor={0.5} x={potTag.x} y={potTag.y} scale={potTag.k} text={potTag.text} style={potStyle} />
				</Container>
			{/if}
		</Container>
	</Container>
	{#if stampScale > 0 && prize}
		<!-- B3: the value plate stamped at up to 1.3x over the opening ore - the ore's own painted plate (the art cut
		     to its outline) and the same ×n, so it lands back exactly on the card's own as it settles to 1 -->
		<Container y={PLATE.cy * size} scale={stampScale}>
			<Graphics
				isMask
				draw={(g: PixiGraphics) => {
					const w = (PLATE.w * size) / 2;
					const h = (PLATE.h * size) / 2;
					const c = PLATE.cut * size;
					g.clear();
					g.poly([-w + c, -h, w - c, -h, w, -h + c, w, h - c, w - c, h, -w + c, h, -w, h - c, -w, -h + c]);
					g.fill({ color: 0xffffff });
				}}
			/>
			<Sprite key="ttOrePrize" anchor={0.5} y={-PLATE.cy * size} width={size} height={size} />
			<Text anchor={0.5} x={prize.sign.x} y={prize.sign.y - PLATE.cy * size} scale={prize.k} text="×" style={signStyle} />
			<Text anchor={0.5} x={prize.num.x} y={prize.num.y - PLATE.cy * size} scale={prize.k} text={prize.text} style={prize.numStyle} />
		</Container>
	{/if}
</Container>
