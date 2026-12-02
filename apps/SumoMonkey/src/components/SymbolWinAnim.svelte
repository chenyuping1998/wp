<script lang="ts">
	import InkFinish from './InkFinish.svelte';
	import { symbolArtRole } from '../game/artFinish';
	import { everyFrame } from '../game/frameLoop';
	import { Container, Sprite, Graphics, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { onMount, untrack } from 'svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import { stateXstateDerived } from '../game/stateXstate';

	import { SYMBOL_SIZE } from '../game/constants';
	import { getSymbolInfo } from '../game/utils';
	import { winMoveOf, WIN_MOVE_MS } from '../game/winMoves';
	import { GAME_FONT } from '../game/fonts';
	import WinCellFrame from './WinCellFrame.svelte';
	import { getContext } from '../game/context';
	import type { FrameCanvas } from '../game/symbolFrameAct';

	type Props = {
		x?: number;
		y?: number;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/** which GB100 move to play: H1, L3, W... */
		symbolName: string;
		letter?: string;
		oncomplete?: () => void;
		// Hand-drawn frame act (game/symbolFrameAct.ts, started by Symbol.svelte as the win begins): the drawing to
		// show INSTEAD of the resting art inside this win move, its canvas, any drawing of the act, the act's pop
		actKey?: string | null;
		actCanvas?: FrameCanvas;
		actFirst?: string;
		actPop?: number;
	};

	const props: Props = $props();

	// THE WIN MOVE, AS GO BANANAS 100 PLAYS IT.
	//
	// This used to be a 5.5% breathing pulse with a faint bloom over the tile,
	// chosen so a winning tile would never overlap its neighbours. It never
	// overlapped anything, and it never looked like anything either: next to
	// GB100, where every symbol has its own 1.4s move and swells to 1.3-1.55x,
	// a win here barely registered.
	//
	// So it plays GB100's moves now — same keys, same timing, per symbol (see
	// game/winMoves.ts for where they came from and how they were converted).
	// Overlapping the neighbours is the point of them, and it works for the same
	// reason it worked in GB100: a winning symbol is drawn on the board's top
	// layer (ReelSymbol sets `animating` for the win state), above every tile
	// that did not win, and above WinScrim's dimming of those tiles.
	//
	// The gold frame is drawn here, around the tile and moving WITH it, rather
	// than as a fixed square on the cell: a fixed frame cut straight across a
	// tile grown past it. GB100 drew its `payframe` alongside the symbol in the
	// same way.
	//
	// Played once. oncomplete fires when it ends, the way the spine's complete
	// did, so Board's hold measures the move rather than guessing at it. Timed
	// with setInterval and Date.now, not requestAnimationFrame: rAF stops in a
	// hidden tab, and the round would wait on a completion that never came.
	const TICK_MS = 16;

	const move = $derived(winMoveOf(props.symbolName));
	let t = $state(0);

	// The pose is sampled once per DISPLAY frame (everyFrame), so the motion is
	// frame-locked instead of stepping on a 16ms interval that drifts against the
	// screen (the stutter Stake's "Poor animations" tag describes). Completion is
	// a separate timeout, which still fires in a hidden tab where rAF stops.
	const context = getContext();
	onMount(() => {
		// Sound.svelte dedupes cards popping on the same frame and climbs the
		// pitch across a reel-by-reel wake; idle replays stay silent there
		context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_win_pop' });
		const start = Date.now();
		let done = false;
		const finish = () => {
			if (done) return;
			done = true;
			t = WIN_MOVE_MS / 1000;
			props.oncomplete?.();
		};
		const stopFrames = everyFrame(() => {
			t = Math.min(WIN_MOVE_MS, Date.now() - start) / 1000;
			if (t * 1000 >= WIN_MOVE_MS) finish();
		});
		const timeout = setTimeout(finish, WIN_MOVE_MS + TICK_MS);
		return () => {
			stopFrames();
			clearTimeout(timeout);
		};
	});

	// linear between keys, as every curve in the source was
	const sample = <K extends number[]>(keys: [number, ...K][], at: number, rest: K): K => {
		if (keys.length === 0) return rest;
		if (at <= keys[0][0]) return keys[0].slice(1) as K;
		for (let i = 1; i < keys.length; i++) {
			const [t1, ...v1] = keys[i];
			if (at <= t1) {
				const [t0, ...v0] = keys[i - 1];
				const k = t1 === t0 ? 1 : (at - t0) / (t1 - t0);
				return v0.map((v, j) => v + (v1[j] - v) * k) as K;
			}
		}
		return keys[keys.length - 1].slice(1) as K;
	};
	// GB100's swells run to 1.45-1.55x and its translates and turns throw the
	// tile half a cell. Filmed 11-19, a 14-cell win was a heap of tilted tiles
	// and frames piled over each other. The frame now stays on its cell (drawn
	// over the tile, WinCellFrame), and the move plays INSIDE it at 30% of the
	// swell and drift and half the turn: the symbols' art fills 0.85-0.93 of a
	// cell, so at the peak the tile meets the ring rather than its neighbour.
	//
	// Review 2026-11-26 ("Board/symbol animations could be improved", on v43): filmed, a winning tile reached about
	// 1.1x and the royals - nine wins in ten in the base game - showed nothing but the paper flash. The move is now
	// a pop of its own: a dip, a snap to PEAK, a settle to HOLD that breathes, and back to rest at the end. How
	// hard it pops depends on how many cells are lit (stateGame.winLitCells): a few winners pop to 1.3x and may
	// brush their neighbours on the snap; a board-wide win stays near 1.15x, so the 11-19 heap never comes back.
	// The royals hang from a rope (the art's own loop), so a winning royal swings on it as it pops: a damped
	// pendulum about the loop. Everything else rocks a little about its centre.
	const ROYALS = new Set(['L1', 'L2', 'L3', 'L4', 'L5']);
	const isRoyal = ROYALS.has(props.symbolName);
	// with its drawn twirl (symbolFrameAct L1-L5) a royal swings less: the turn is the move, the swing its follow-through
	// only a FRESH win plays the drawing (Symbol.svelte: not the idle replay of last round's lines)
	const twirls = isRoyal && !!props.actFirst && untrack(() => !stateXstateDerived.isIdle());
	const ROYAL_SWING = twirls ? 7 : 15;
	const litCount = untrack(() => stateGame.winLitCells?.length ?? 1);
	const k = litCount <= 6 ? 1 : litCount >= 16 ? 0.45 : 1 - (0.55 * (litCount - 6)) / 10;
	const PEAK = 1 + 0.3 * k;
	const HOLD = 1 + 0.13 * k;
	const easeOut = (u: number) => 1 - (1 - u) ** 3;
	const easeInOut = (u: number) => (u < 0.5 ? 4 * u ** 3 : 1 - (-2 * u + 2) ** 3 / 2);
	const END = WIN_MOVE_MS / 1000;
	const pop = (s: number) => {
		if (s < 0.07) return 1 - 0.06 * (s / 0.07);
		if (s < 0.22) return 0.94 + (PEAK - 0.94) * easeOut((s - 0.07) / 0.15);
		if (s < 0.45) return PEAK + (HOLD - PEAK) * easeInOut((s - 0.22) / 0.23);
		if (s < END - 0.25) return HOLD + 0.025 * k * Math.sin(((s - 0.45) * 2 * Math.PI) / 0.7);
		return HOLD + (1 - HOLD) * easeInOut(Math.min(1, (s - (END - 0.25)) / 0.25));
	};
	// the last quarter second brings any swing home with the scale
	const fadeOut = (s: number) => (s < END - 0.3 ? 1 : Math.max(0, 1 - easeInOut((s - (END - 0.3)) / 0.3)));
	const swingDeg = (s: number) =>
		isRoyal
			? s < 0.07
				? 0
				: ROYAL_SWING * k * Math.exp(-(s - 0.07) / 0.6) * Math.sin((2 * Math.PI * (s - 0.07)) / 0.62) * fadeOut(s)
			: 4 * k * Math.exp(-s / 0.6) * Math.sin((2 * Math.PI * s) / 0.5) * fadeOut(s);
	const rotation = $derived((swingDeg(t) * Math.PI) / 180);
	const scale = $derived.by(() => {
		const s = pop(t);
		// the dip squashes, the snap stretches a touch
		const q = t < 0.07 ? 0.04 * (t / 0.07) : t < 0.22 ? 0.04 * (1 - (t - 0.07) / 0.15) : 0;
		return { x: s * (1 + q), y: s * (1 - q) };
	});
	// a paper flash as the tile first lands its pop (Pickle 11-18 card flash)
	// (not on a royal's twirl: its blank back drawings are nearly all paper, and the flash turned them into white cards)
	const flash = $derived(twirls ? 0 : t >= 0.1 && t < 0.36 ? 0.35 * (1 - (t - 0.1) / 0.26) : 0);
	// the royals swing about the top of their rope loop (about 0.42 of the art's height above its centre)
	const pivotY = $derived(isRoyal ? -SYMBOL_SIZE * props.symbolInfo.sizeRatios.height * 0.42 : 0);
	const offset = { x: 0, y: 0 };
	void move;
	void sample;
	const tint = 0xffffff;

	// SALT THROW. A rikishi throws salt before the bout, so a winning tile
	// throws it too: an ink impact ring and a handful of salt grains that burst
	// from the tile in the first 0.7s of its move. Drawn outside the moving
	// container so the grains fly in board space rather than swing with the tile.
	const SALT_MS = 700;
	const seed = props.symbolName.split('').reduce((a, c) => a + c.charCodeAt(0), 0);
	const grains = Array.from({ length: 14 }, (_, i) => {
		const a = (i / 14) * Math.PI * 2 + Math.sin(seed + i * 2.3) * 0.35;
		return { a, v: 0.55 + 0.25 * Math.abs(Math.sin(seed * 1.7 + i)), s: 3 + (i % 3) * 2 };
	});
	const drawSalt = (g: PixiGraphics) => {
		g.clear();
		const u = (t * 1000) / SALT_MS;
		if (u <= 0 || u >= 1) return;
		const out = 1 - (1 - u) ** 3;
		const r = SYMBOL_SIZE * (0.42 + 0.3 * out);
		g.circle(0, 0, r).stroke({ width: 6 * (1 - u), color: 0x282828, alpha: 0.55 * (1 - u) });
		g.circle(0, 0, r * 0.92).stroke({ width: 3 * (1 - u), color: 0xc47d60, alpha: 0.7 * (1 - u) });
		for (const p of grains) {
			const d = SYMBOL_SIZE * (0.3 + p.v * out);
			const x = Math.cos(p.a) * d;
			const y = Math.sin(p.a) * d + SYMBOL_SIZE * 0.25 * u * u;
			const s = p.s * (1 - u * 0.5);
			g.poly([x, y - s, x + s, y, x, y + s, x - s, y]).fill({ color: 0xefeadc, alpha: 1 - u }).stroke({ width: 1.5, color: 0x282828, alpha: 0.8 * (1 - u) });
		}
	};

	const w = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const h = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);

	// The frame hugs the CELL, not the sprite: the royals' hanging tags and the
	// premiums are drawn at different ratios, and a frame sized off each would
	// put some frames over their neighbours (Pickle 11-18).
	const FRAME_SIZE = SYMBOL_SIZE * 0.92;
</script>

<!--
	Win state for sprite symbols. Rendered at local 0,0 inside whatever container
	Symbol.svelte places.
-->
<Container x={(props.x ?? 0) + offset.x} y={(props.y ?? 0) + offset.y + pivotY} {rotation}>
<Container
	y={-pivotY}
	scale={{ x: scale.x * (1 + (props.actPop ?? 0)), y: scale.y * (1 + (props.actPop ?? 0)) }}
>
	<!-- the resting art or a frame-act drawing, never both (see SymbolSprite); the paper flash below lights whichever
	     is shown: a flash of the resting art over a drawing would paint the old outline on it -->
	<!-- the Scatter's star plate / ribbon (house-rules C6), around the art in the same order as SymbolSprite -->
	<InkFinish role={symbolArtRole(props.symbolName)}>
	<Sprite anchor={0.5} key="smSPlate" width={w} height={h} {tint} visible={props.symbolInfo.assetKey === 'gbS'} />
	<Container>
		<Sprite anchor={0.5} key={props.symbolInfo.assetKey} width={w} height={h} {tint} visible={!props.actKey} />
		{#if props.actCanvas && props.actFirst}
			<Sprite
				key={props.actKey ?? props.actFirst}
				anchor={{ x: props.actCanvas.ax, y: props.actCanvas.ay }}
				width={w * props.actCanvas.w}
				height={h * props.actCanvas.h}
				{tint}
				visible={!!props.actKey}
			/>
		{/if}
	</Container>
	<Sprite anchor={0.5} key="smSRibbon" width={w} height={h} {tint} visible={props.symbolInfo.assetKey === 'gbS'} />
	<!-- always mounted: a conditionally mounted child is appended last by
	     pixi-svelte and would wash over the letter and the frame -->
	<Sprite anchor={0.5} key={props.symbolInfo.assetKey} width={w} height={h} alpha={flash} visible={flash > 0 && !props.actKey} blendMode="add" />
	{#if props.actCanvas && props.actFirst}
		<Sprite
			key={props.actKey ?? props.actFirst}
			anchor={{ x: props.actCanvas.ax, y: props.actCanvas.ay }}
			width={w * props.actCanvas.w}
			height={h * props.actCanvas.h}
			alpha={flash}
			visible={flash > 0 && !!props.actKey}
			blendMode="add"
		/>
	{/if}
	{#if props.letter}
		<Text anchor={0.5} text={props.letter} style={{ fontFamily: GAME_FONT, fontWeight: '400', fontSize: props.letter.length > 1 ? 51 : 62, fill: 0x282828 }} />
	{/if}
	</InkFinish>
</Container>
</Container>
<Container x={props.x ?? 0} y={props.y ?? 0}>
	<WinCellFrame width={FRAME_SIZE} height={FRAME_SIZE} />
</Container>
<Graphics x={props.x ?? 0} y={props.y ?? 0} draw={drawSalt} />
