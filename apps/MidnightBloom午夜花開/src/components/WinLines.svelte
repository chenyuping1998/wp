<script lang="ts" module>
	import type { PayingCell } from '../game/fangPresentation';

	export type WinLineData = {
		lineIndex: number;
		symbol: string;
		kind: number;
		win: number;
		positions: PayingCell[];
		symbolCount: number;
		/** 12-20: the line's potion multiplier (Isolde), 1 when none */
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
	import FangBatActor from './FangBatActor.svelte';
	import FangMoonThread from './FangMoonThread.svelte';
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
	let batEnd = $state(Infinity);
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
		const groups = new Map<string, { x: number; y: number; last: number; win: number; lead: boolean; mult: number }>();
		for (const line of trails) {
			const { x, y } = line.points[0];
			const id = `${x},${y}`;
			const group = groups.get(id) ?? { x, y: y + cell * .12, last: line.last, win: 0, lead: false, mult: 1 };
			group.win += line.win.win;
			// 12-20 Isolde's potions: the line's multiplier rides on its badge
			group.mult = Math.max(group.mult, line.win.multiplier ?? 1);
			group.last = Math.max(group.last, line.last);
			group.lead ||= line === lead;
			groups.set(id, group);
		}
		return [...groups].map(([id, group]) => ({ id, ...group }));
	});

	// 12-20 Isolde's potions: a multiplied line shows its multiplier before the amount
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

	// 2026-12-19 (user: little black bats fly right along the win line - and they REPLACE the white line): no thread
	// is drawn any more; each paying line is traced by a file of small black bats (the game's own H4 bat art tinted to
	// a silhouette, wings beating fast, FangBatActor) flying nose to tail along it, left to right. The file's head
	// rides where the thread's head used to be drawn (same reel-by-reel timing, so the cells still light as it
	// passes), the rest follow at a fixed spacing, and past the last reel they carry on to the right, rising a little
	// and fading. The biggest line gets the longest file. A faint moonlit halo behind each keeps the silhouette
	// readable over dark art.
	// 12-20 Midnight Bloom: the bats are the night moth now, in its own colours (no silhouette tint), head first
	// along the line (the art faces up), with a pale moonlight halo behind
	const MOTH_HEADING = Math.PI / 2;
	// first preview (12-19): at .3 cell and riding the 90 ms-per-reel thread head they read as specks and were gone in
	// half a second. Now they fly at their own pace (BAT_SPEED cells/s from the first paying reel; the cells still
	// light on the reel beat), larger, in a longer file, so the line is on screen for most of the win.
	const BAT_SPACING = .52;
	const BAT_SPEED = 5.2;
	const pathLength = (points: TrailPoint[]) => points.slice(1).reduce((sum, p, i) => sum + Math.hypot(p.x - points[i].x, p.y - points[i].y), 0);
	const bats = $derived.by(() => {
		if (!lead) return [];
		const ordered = [lead, ...trails.filter(line => line !== lead)];
		const out: { id: string; x: number; y: number; angle: number; alpha: number; size: number; flap: number }[] = [];
		ordered.forEach((line, li) => {
			if (line.points.length < 2) return;
			const born = reelHits[line.first];
			if (born === undefined) return;
			const total = pathLength(line.points);
			const depart = reelHits[line.last];
			void depart;
			const count = li === 0 ? 8 : li < 3 ? 6 : 4;
			// the whole file must be off the board before the line's presentation ends (batEnd, in clock seconds):
			// fly faster than BAT_SPEED when the time left is short
			const travel = total / cell + (count - 1) * BAT_SPACING + 1.3;
			const pace = Math.max(BAT_SPEED, travel / Math.max(.4, batEnd - born - .12));
			const head = (clock - born) * pace * cell;
			for (let k = 0; k < count && out.length < 24; k++) {
				const d = head - k * BAT_SPACING * cell;
				if (d < 0) break;
				const exit = Math.max(0, d - total);
				const at = pointOnTrail(line.points, Math.min(1, d / total))!;
				const flap = clock * 3.1 + li * .37 + k * .29;
				const bob = Math.sin(clock * 9 + k * 1.7 + li) * cell * .025;
				const fadeIn = clampUnit(d / (cell * .35));
				const fadeOut = 1 - clampUnit(exit / (cell * 1.3));
				const size = (li === 0 ? .52 : .44) * (k === 0 ? 1 : .9 - .025 * Math.min(k, 4));
				out.push({
					id: `${li}-${k}`,
					x: at.x + exit,
					y: at.y + bob - exit * .3,
					angle: Math.max(-.45, Math.min(.45, (exit ? -.3 : at.angle) * .6)) + .1,
					alpha: fadeIn * fadeOut,
					size,
					flap,
				});
			}
		});
		return out.filter(bat => bat.alpha > .01);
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
			batEnd = (last + 1) * reelBeat + fangWinHoldMs(FANG_WIN_MS, speed, stagger) * speed / 1000;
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
					// 12-20 Isolde's potions: a multiplied line bubbles as it completes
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
			<!-- the bats are the line now: the thread keeps only its cell glows and embers -->
			<FangMoonThread lines={[]} {nodes} {clock} {cell} {reducedMotion} zIndex={1} />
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
			{#each bats as bat (bat.id)}
				<Container zIndex={3} x={bat.x} y={bat.y} rotation={bat.angle + MOTH_HEADING} alpha={bat.alpha}>
					<Sprite key="fxGlow" anchor={.5} width={cell * bat.size * 1.3} height={cell * bat.size * 1.1}
						tint={0xbfe9ff} blendMode="add" alpha={.28} />
					<FangBatActor width={cell * bat.size} height={cell * bat.size} time={bat.flap} energy={1.2} />
				</Container>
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
							width={cell * 1.34} height={cell * .34} tint={0xee789a} blendMode="add" alpha={.85} zIndex={4} />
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
							style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: cell * .17, fill: 0xfff2ef }} />
					</Container>
				{/if}
			{/each}
		</Container>
	</BoardContainer>
{/if}
