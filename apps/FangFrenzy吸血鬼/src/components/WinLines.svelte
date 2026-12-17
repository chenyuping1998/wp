<script lang="ts" module>
	import type { PayingCell } from '../game/fangPresentation';

	export type WinLineData = {
		lineIndex: number;
		symbol: string;
		kind: number;
		win: number;
		positions: PayingCell[];
		symbolCount: number;
	};
	export type EmitterEventWinLines =
		| { type: 'winLinesShow'; wins: WinLineData[]; fast?: boolean; audible?: boolean }
		| { type: 'winLinesHide' }
		| { type: 'winLinesClear' };
</script>

<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import { BaseSprite, Container, Graphics, Text, getContextApp } from 'pixi-svelte';
	import type { Graphics as PixiGraphics, Texture } from 'pixi.js';
	import { stateBet } from 'state-shared';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { waitForTimeout } from 'utils-shared/wait';
	import BoardContainer from './BoardContainer.svelte';
	import FangBatActor from './FangBatActor.svelte';
	import FangMoonThread from './FangMoonThread.svelte';
	import { getContext } from '../game/context';
	import { musicClock } from '../game/musicClock';
	import { winTimeScale } from '../game/timeScale';
	import { stateGame } from '../game/stateGame.svelte';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { SYMBOL_SIZE, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';
	import { clampUnit, fangLinePoints, fangWinHoldMs, pointOnTrail, roundPayline, type TrailPoint } from '../game/fangPresentation';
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
	let bloom = $state.raw<Texture[]>([]);
	let flare = $state.raw<Texture[]>([]);
	let frameRequest = 0;
	let generation = 0;
	let start = 0;
	let speed = 1;

	onMount(() => {
		const assets = app.stateApp.loadedAssets;
		bloom = cutFrames(assets?.winFxBloom as Texture | undefined, FLIPBOOKS.winBloom);
		flare = cutFrames(assets?.winFxAmountFlare as Texture | undefined, FLIPBOOKS.winAmountFlare);
		return () => {
			for (const frame of [...bloom, ...flare]) frame.destroy(false);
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
		const groups = new Map<string, { x: number; y: number; last: number; win: number; lead: boolean }>();
		for (const line of trails) {
			const { x, y } = line.points[0];
			const id = `${x},${y}`;
			const group = groups.get(id) ?? { x, y: y + cell * .12, last: line.last, win: 0, lead: false };
			group.win += line.win.win;
			group.last = Math.max(group.last, line.last);
			group.lead ||= line === lead;
			groups.set(id, group);
		}
		return [...groups].map(([id, group]) => ({ id, ...group }));
	});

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

	const paths = $derived(trails.map(line => {
		const points = strokePath(line.points);
		return {
			points: roundPayline(points, cell * .13),
			lead: line === lead,
			moving: reelHits[line.last] === undefined && !reducedMotion,
		};
	}).sort((a, b) => Number(a.lead) - Number(b.lead)));
	const flight = $derived.by(() => {
		if (!lead || lead.points.length < 2 || reducedMotion) return null;
		const path = strokePath(lead.points);
		const head = pointOnTrail(path, 1);
		if (!head) return null;
		const depart = reelHits[lead.last];
		const leave = depart === undefined ? 0 : easeOut((clock - depart) / .34);
		const fade = depart === undefined ? 1 : 1 - clampUnit((clock - depart) / .30);
		return {
			x: head.x + cell * .23 * leave,
			y: head.y - cell * (.28 + .45 * leave),
			angle: Math.max(-.48, Math.min(.48, head.angle * .48 - .6 * leave)),
			alpha: fade * (.55 + .45 * easeOut((clock - reelHits[lead.first]) / .10)),
		};
	});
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
		const h = cell * .24;
		const w = textWidth + h;
		const c = h * .28;
		const outline = featured ? 0xffddd0 : 0xcfe3e8;
		g.poly([-w / 2 + c, -h / 2, w / 2 - c, -h / 2, w / 2, 0,
			w / 2 - c, h / 2, -w / 2 + c, h / 2, -w / 2, 0])
			.fill({ color: 0x301526 }).stroke({ color: outline, width: 1.6 * scale });
		g.moveTo(-w * .28, h * .36).lineTo(w * .28, h * .36)
			.stroke({ color: 0xc14c66, width: 1.6 * scale });
	}
</script>

{#if wins.length}
	<BoardContainer>
		<Container zIndex={10} sortableChildren alpha={opacity}>
			<FangMoonThread lines={paths} {nodes} {clock} {cell} {reducedMotion} zIndex={1} />
			{#if !reducedMotion}
				{#each nodes as node (node.key)}
					{@const age = clock - node.hit}
					{@const texture = bloom[Math.max(0, Math.floor(age * FLIPBOOKS.winBloom.fps))]}
					{#if texture}
						<BaseSprite {texture} anchor={.5} x={node.x} y={node.y}
							width={cell * (node.lead ? 1.06 : .84)} height={cell * (node.lead ? .62 : .50)}
							tint={node.lead ? 0xe77c9c : 0xb3b8ec} blendMode="screen" alpha={node.lead ? .40 : .24} zIndex={2} />
					{/if}
				{/each}
			{/if}
			{#if flight && flight.alpha > 0}
				<Container zIndex={3} x={flight.x} y={flight.y} rotation={flight.angle} alpha={flight.alpha}>
					<FangBatActor width={cell * .70} height={cell * .70} time={clock * 2} energy={1.4} />
				</Container>
			{/if}
			{#each labels as label (label.id)}
				{@const hit = reelHits[label.last]}
				{@const age = hit === undefined ? -1 : clock - hit}
				{#if age >= 0}
					{@const enter = reducedMotion ? 1 : easeOut(age / .17)}
					{@const overshoot = reducedMotion ? 0 : .15 * Math.sin(Math.PI * clampUnit(age / .26))}
					{@const texture = flare[Math.floor(age * FLIPBOOKS.winAmountFlare.fps)]}
					{#if texture && label.lead && !reducedMotion}
						<BaseSprite {texture} anchor={.5} x={label.x} y={label.y}
							width={cell * 1.34} height={cell * .34} tint={0xee789a} blendMode="add" alpha={.85} zIndex={4} />
					{/if}
					<Container x={label.x} y={label.y + cell * .10 * (1 - enter)}
						scale={.82 + .18 * enter + overshoot} alpha={enter} zIndex={5}>
						<Graphics draw={g => drawBadge(g, labelWidths[label.id] ?? cell * .5, label.lead)} />
						<Text text={bookEventAmountToCurrencyString(label.win)} anchor={.5}
							onresize={({ width }) => {
								if (Math.abs((labelWidths[label.id] ?? 0) - width) > .5) {
									labelWidths = { ...labelWidths, [label.id]: width };
								}
							}}
							style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: cell * .17, fill: 0xfff2ef }} />
					</Container>
				{/if}
			{/each}
		</Container>
	</BoardContainer>
{/if}
