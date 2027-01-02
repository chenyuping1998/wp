<script lang="ts" module>
	import type { PayingCell } from '../game/fangPresentation';

	export type WinLineData = {
		lineIndex: number;
		symbol: string;
		kind: number;
		win: number;
		positions: PayingCell[];
		symbolCount: number;
		/** 12-20: the line's multiplier (shields), 1 when none */
		multiplier?: number;
	};
	export type EmitterEventWinLines =
		| { type: 'winLinesShow'; wins: WinLineData[]; fast?: boolean; audible?: boolean }
		| { type: 'winLinesHide' }
		| { type: 'winLinesClear' };
</script>

<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import { BaseSprite, Container, Graphics, Sprite, Text, getContextApp } from 'pixi-svelte';
	import type { Graphics as PixiGraphics, Texture } from 'pixi.js';
	import { stateBet } from 'state-shared';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { waitForTimeout } from 'utils-shared/wait';
	import BoardContainer from './BoardContainer.svelte';
	import { getContext } from '../game/context';
	import { musicClock } from '../game/musicClock';
	import { winTimeScale } from '../game/timeScale';
	import { stateGame } from '../game/stateGame.svelte';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { SYMBOL_SIZE, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';
	import { clampUnit, fangLinePoints, fangWinHoldMs, pointOnTrail, type TrailPoint } from '../game/fangPresentation';
	import { FANG_WIN_MS } from '../game/fangActing';
	import { cutFrames, FLIPBOOKS } from '../game/flipbook';

	const context = getContext();
	const app = getContextApp();
	const cell = SYMBOL_SIZE;
	const scale = cell / 118;
	const key = ({ reel, row }: PayingCell) => `${reel},${row}`;
	const reelOf = (point: TrailPoint) => Math.round(point.x / cell - REEL_PADDING);
	const easeOut = (p: number) => 1 - (1 - clampUnit(p)) ** 3;
	const valid = ({ reel, row }: PayingCell) =>
		reel >= 0 && reel < BOARD_DIMENSIONS.x && row >= 1 && row <= BOARD_DIMENSIONS.y;

	let wins = $state.raw<WinLineData[]>([]);
	let reelHits = $state.raw<number[]>([]);
	let clock = $state(0);
	let reelBeat = $state(0.09);
	let endAt = $state(Infinity);
	let reducedMotion = $state(false);
	let labelWidths = $state<Record<string, number>>({});
	let flare = $state.raw<Texture[]>([]);
	let frameRequest = 0;
	let generation = 0;
	let start = 0;
	let speed = 1;

	onMount(() => {
		const assets = app.stateApp.loadedAssets;
		flare = cutFrames(assets?.winFxAmountFlare as Texture | undefined, FLIPBOOKS.winAmountFlare);
		return () => {
			for (const frame of flare) frame.destroy(false);
		};
	});

	const trails = $derived(wins.map(win => {
		const points = fangLinePoints(win.positions, BOARD_DIMENSIONS.x, cell, REEL_PADDING, BOARD_DIMENSIONS.y);
		return { points, win, first: reelOf(points[0]), last: reelOf(points[points.length - 1]) };
	}));
	const lead = $derived(trails.reduce<(typeof trails)[number] | undefined>(
		(best, line) => !best || line.win.win > best.win.win ? line : best, undefined,
	));
	const leadCells = $derived(new Set(lead?.win.positions.map(key)));
	const nodes = $derived.by(() => {
		const active = new Map<string, { key: string; x: number; y: number; hit: number; lead: boolean }>();
		for (const win of wins) {
			for (const p of win.positions) {
				const hit = reelHits[p.reel];
				if (hit === undefined) continue;
				const id = key(p);
				active.set(id, {
					key: id, x: cell * (p.reel + REEL_PADDING), y: cell * (p.row - .5 + .28),
					hit, lead: leadCells.has(id),
				});
			}
		}
		return [...active.values()];
	});
	const labels = $derived.by(() => {
		const groups = new Map<string, { x: number; y: number; last: number; win: number; lead: boolean; mult: number }>();
		for (const line of trails) {
			const { x, y } = line.points[0];
			const id = `${x},${y}`;
			const group = groups.get(id) ?? { x, y: y + cell * .12, last: line.last, win: 0, lead: false, mult: 1 };
			group.win += line.win.win;
			// 12-20 Freya's shields: the line's multiplier rides on its badge
			group.mult = Math.max(group.mult, line.win.multiplier ?? 1);
			group.last = Math.max(group.last, line.last);
			group.lead ||= line === lead;
			groups.set(id, group);
		}
		return [...groups].map(([id, group]) => ({ id, ...group }));
	});

	// 12-20 Freya's shields: a multiplied line shows its multiplier before the amount
	const badgeText = (mult: number, win: number) =>
		(mult > 1 ? '×' + mult + '  ' : '') + bookEventAmountToCurrencyString(win);

	function strokePath(points: TrailPoint[]) {
		let reached = points.length - 1;
		while (reached >= 0 && reelHits[reelOf(points[reached])] === undefined) reached--;
		if (reached < 0) return [];
		const path = points.slice(0, reached + 1);
		const next = points[reached + 1];
		if (next && !reducedMotion) {
			const from = points[reached];
			const age = clock - reelHits[reelOf(from)];
			const progress = clampUnit(age / (reelBeat * (reelOf(next) - reelOf(from))));
			if (progress > 0) {
				const { x, y } = pointOnTrail([from, next], progress)!;
				path.push({ x, y });
			}
		}
		return path;
	}

	// VALKISS (2026-12-22): the line is a groove cut into the stone and filled with molten gold. A spear point cuts it on
	// the reel beat; behind the point the metal is white, then gold, and it cools to a deep red that stays until the win ends.
	const traces = $derived(trails.map(line => ({ line, path: strokePath(line.points), lead: line === lead })).filter(l => l.path.length > 1));
	const HEAT = [0xfff3cf, 0xffd070, 0xf29a34, 0xc8521f, 0x9c2a1c];
	function mix(a: number, b: number, t: number) {
		const ch = (s: number) => Math.round(((a >> s) & 255) + (((b >> s) & 255) - ((a >> s) & 255)) * t) << s;
		return ch(16) | ch(8) | ch(0);
	}
	const heat = (age: number, slow: number) => {
		const v = clampUnit(age / slow) * (HEAT.length - 1.001), n = Math.floor(v);
		return mix(HEAT[n], HEAT[n + 1], v - n);
	};
	function drawTraces(g: PixiGraphics) {
		g.clear();
		for (const { path, lead: main } of traces) {
			const w = scale * (main ? 6 : 3.8);
			const trace = (dy: number) => { g.moveTo(path[0].x, path[0].y + dy); for (const p of path.slice(1)) g.lineTo(p.x, p.y + dy); };
			trace(0); g.stroke({ color: 0x160a07, width: w * 1.9, alpha: .82, join: 'miter', cap: 'butt' });
			trace(w * .8); g.stroke({ color: 0x8c6a48, width: scale * .9, alpha: .55, join: 'miter' });
			for (let n = 1; n < path.length; n++) {
				const a = path[n - 1], b = path[n], from = clock - (reelHits[reelOf(a)] ?? clock);
				for (let q = 0; q < 5; q++) {
					const t0 = q / 5, t1 = (q + 1) / 5 + .02;
					g.moveTo(a.x + (b.x - a.x) * t0, a.y + (b.y - a.y) * t0).lineTo(a.x + (b.x - a.x) * Math.min(1, t1), a.y + (b.y - a.y) * Math.min(1, t1))
						.stroke({ color: heat(Math.max(0, from - t0 * reelBeat), main ? 1.5 : .95), width: w, cap: 'round' });
				}
			}
			if (main) { trace(-w * .2); g.stroke({ color: 0xfff3cf, width: scale * 1.1, alpha: .5, join: 'round', cap: 'round' }); }
		}
		for (const h of heads) {
			const c = Math.cos(h.a), n = Math.sin(h.a), z = scale * (h.main ? 1 : .72);
			const at = (x: number, y: number) => [h.x + (c * x - n * y) * z, h.y + (n * x + c * y) * z];
			g.poly([...at(24, 0), ...at(2, -8.5), ...at(-14, 0), ...at(2, 8.5)]).fill({ color: 0xffe9b8 }).stroke({ color: 0x3a160a, width: 1.4 * z });
		}
	}
	const heads = $derived(traces.filter(({ line }) => reelHits[line.last] === undefined).map(({ path, lead: main }) => {
		const p = path[path.length - 1], o = path[path.length - 2];
		return { x: p.x, y: p.y, a: Math.atan2(p.y - o.y, p.x - o.x), main };
	}));
	const opacity = $derived(clampUnit((endAt - clock) / .16));

	function startClock() {
		cancelAnimationFrame(frameRequest);
		start = performance.now();
		clock = 0;
		const tick = (now: number) => {
			clock = Math.max(0, (now - start) * speed / 1000);
			frameRequest = requestAnimationFrame(tick);
		};
		frameRequest = requestAnimationFrame(tick);
	}

	function reset() {
		generation++;
		cancelAnimationFrame(frameRequest);
		wins = [];
		reelHits = [];
		labelWidths = {};
	}

	onDestroy(() => {
		reset();
		stateGame.winLitCells = null;
	});

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins: incoming, fast, audible }) => {
			reset();
			const usable = incoming.map(win => ({ ...win, positions: win.positions.filter(valid) }))
				.filter(win => win.positions.length);
			if (!usable.length) return;
			const mine = generation;
			const quick = fast || stateBet.isTurbo;
			const stagger = quick ? 40 : Math.round((musicClock.beat() ?? .54) / 6 * 1000);
			const reels = usable.flatMap(win => win.positions.map(p => p.reel));
			const first = Math.min(...reels);
			const last = Math.max(...reels);
			const strongest = usable.reduce((best, win) => win.win > best.win ? win : best);
			const soundReel = Math.min(...strongest.positions.map(p => p.reel));

			speed = winTimeScale();
			reelBeat = stagger * speed / 1000;
			endAt = Infinity;
			reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
			wins = usable;
			startClock();
			context.eventEmitter.broadcast({ type: 'boardShow' });
			if (audible && !reducedMotion) context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_line_bats' });

			for (let reel = 0; reel <= last; reel++) {
				const hit = (performance.now() - start) * speed / 1000;
				reelHits = [...reelHits, hit];
				const positions = [...new Map(usable.flatMap(win => win.positions)
					.filter(p => p.reel === reel).map(p => [key(p), p])).values()];
				if (positions.length) {
					context.eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: positions });
					if (audible && reel === soundReel) {
						context.eventEmitter.broadcast({ type: 'soundSymbolAct', symbol: strongest.symbol, delay: 0 });
					}
					if (audible && (!quick || reel === first || reel === last)) {
						context.eventEmitter.broadcast({ type: 'soundWheel', cue: 'lineDraw', n: reel - first, level: reel === last ? 1 : 0 });
					}
					// 12-20 Freya's shields: a multiplied line rings as it completes
					if (audible && reel === last && usable.some(win => (win.multiplier ?? 1) > 1)) {
						context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'potionWin', delay: 0.06 });
					}
				}
				await waitForTimeout(stagger);
				if (mine !== generation) return;
			}

			const hold = fangWinHoldMs(FANG_WIN_MS, speed, stagger);
			endAt = (performance.now() - start + hold) * speed / 1000;
			await waitForTimeout(hold);
		},
		winLinesHide: reset,
		winLinesClear: reset,
		boardWinAnimCancel: reset,
	});

	$effect(() => {
		stateGame.winLitCells = wins.length ? nodes.map(node => node.key) : null;
	});

	function drawBadge(g: PixiGraphics, textWidth: number, featured: boolean) {
		g.clear();
		const h = cell * .26, w = textWidth + h * .9, top = -h * .5, foot = h * .72;
		// a broad shield: level head with a small notch, sides that turn in to a point
		g.poly([-w / 2, top, -h * .22, top, 0, top + h * .12, h * .22, top, w / 2, top, w / 2, h * .26, w * .3, h * .5, 0, foot, -w * .3, h * .5, -w / 2, h * .26])
			.fill({ color: 0x1c1411 }).stroke({ color: featured ? 0xf2b544 : 0x9c7a3e, width: 1.8 * scale, join: 'miter' });
		g.moveTo(-w * .22, h * .46).lineTo(0, foot - h * .1).lineTo(w * .22, h * .46).stroke({ color: 0xc8322b, width: 1.5 * scale });
	}
</script>

{#if wins.length}
	<BoardContainer>
		<Container zIndex={10} sortableChildren alpha={opacity}>
			{#if !reducedMotion}
				{#each nodes as node (node.key)}
					{@const t = clampUnit((clock - node.hit) / .5)}
					{#if t < 1}
						<Sprite key="vkFan" anchor={{ x: .5, y: 1 }} x={node.x} y={node.y + cell * .16} width={cell * .95} height={cell * (.35 + .65 * easeOut(t))}
							tint={node.lead ? 0xffb04a : 0xe0782c} blendMode="add" alpha={(node.lead ? .75 : .42) * (1 - t)} zIndex={2} />
					{/if}
				{/each}
			{/if}
			<Graphics zIndex={3} draw={drawTraces} />
			{#each heads as h, i (i)}
				<Sprite key="fxGlow" anchor={.5} zIndex={4} x={h.x} y={h.y} width={cell * (h.main ? .6 : .42)} height={cell * (h.main ? .4 : .28)}
					tint={0xffb04a} blendMode="add" alpha={.7} />
			{/each}
			{#each labels as label (label.id)}
				{@const hit = reelHits[label.last]}
				{@const age = hit === undefined ? -1 : clock - hit}
				{#if age >= 0}
					{@const enter = reducedMotion ? 1 : easeOut(age / .17)}
					{@const overshoot = reducedMotion ? 0 : .15 * Math.sin(Math.PI * clampUnit(age / .26))}
					{@const texture = flare[Math.floor(age * FLIPBOOKS.winAmountFlare.fps)]}
					{#if texture && label.lead && !reducedMotion}
						<BaseSprite {texture} anchor={.5} x={label.x} y={label.y}
							width={cell * 1.34} height={cell * .34} tint={0xffc864} blendMode="add" alpha={.8} zIndex={4} />
					{/if}
					<Container x={label.x} y={label.y + cell * .10 * (1 - enter)}
						scale={.82 + .18 * enter + overshoot} alpha={enter} zIndex={5}>
						<Graphics draw={g => drawBadge(g, labelWidths[label.id] ?? cell * .5, label.lead)} />
						<Text text={badgeText(label.mult, label.win)} anchor={.5}
							onresize={({ width }) => {
								if (Math.abs((labelWidths[label.id] ?? 0) - width) > .5) {
									labelWidths = { ...labelWidths, [label.id]: width };
								}
							}}
							style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: cell * .17, fill: 0xfff3dc }} />
					</Container>
				{/if}
			{/each}
		</Container>
	</BoardContainer>
{/if}
