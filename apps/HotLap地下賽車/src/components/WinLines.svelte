<script lang="ts" module>
	import type { PayingCell } from '../game/fangPresentation';

	export type WinLineData = {
		lineIndex: number;
		symbol: string;
		kind: number;
		win: number;
		positions: PayingCell[];
		symbolCount: number;
		/** 12-20: the line's multiplier (nitro bottles, Full Burn), 1 when none */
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
	import Cel from './Cel.svelte';
	import LineSprint from './LineSprint.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import { getContext } from '../game/context';
	import { musicClock } from '../game/musicClock';
	import { winTimeScale } from '../game/timeScale';
	import { stateGame } from '../game/stateGame.svelte';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { SYMBOL_SIZE, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';
	import { clampUnit, fangLinePoints, fangWinHoldMs, pointOnTrail, roundPayline, sprintDuration, FLAG_END, FLAG_SWEEP, type TrailPoint } from '../game/fangPresentation';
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
	let launchGap = $state(.268);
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
	const blue = $derived(stateGame.hostess === 'jade');
	const primary = $derived(blue ? 0x19bfff : 0xff6415);
	const secondary = $derived(blue ? 0xffa354 : 0x59caff);
	const raceStart = $derived(reelHits[Math.max(...trails.map(line => line.last))]);
	const races = $derived(reducedMotion ? [] : [...trails]
		.sort((a,b) => b.win.win-a.win.win || a.win.lineIndex-b.win.lineIndex)
		.map((line,index) => ({
			line, index,
			offset: index*Math.min(launchGap,3/Math.max(1,trails.length-1)),
			duration: sprintDuration(line.points,cell),
		})));
	const running = $derived(raceStart === undefined ? [] : races
		.map(race => ({ ...race, age: clock-raceStart-race.offset }))
		.filter(race => race.age >= 0 && race.age < race.duration+FLAG_END));
	const startBadgeAt = $derived.by(() => {
		const times = new Map<string,number>();
		if (raceStart === undefined) return times;
		for (const { line, offset, duration } of races) {
			const {x,y} = line.points[0];
			const id = `${x},${y}`;
			const at = raceStart+offset+duration+FLAG_SWEEP-.025;
			times.set(id,Math.max(times.get(id) ?? 0,at));
		}
		return times;
	});
	let cuesPlayed = 0;
	const finishCues = $derived.by(() => {
		const times: number[] = [];
		return races.map(({ offset, duration }) => {
			const time = (offset + duration) / speed;
			if (times.some(previous => Math.abs(time - previous) < .083)) return false;
			times.push(time);
			return true;
		});
	});
	let withSound = $state(false);
	$effect(() => {
		if (!withSound) return;
		for (const race of running) {
			if (race.index < cuesPlayed) continue;
			cuesPlayed = race.index+1;
			if (!finishCues[race.index] || race.age >= race.duration) continue;
			context.eventEmitter.broadcast({
				type:'soundLineSprint', seconds: Math.max(.05,(race.duration-race.age)/speed),
				endReel:race.line.last, soft:race.index>0,
			});
		}
	});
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
			// 12-20 Jade's bottles: the line's multiplier rides on its badge
			group.mult = Math.max(group.mult, line.win.multiplier ?? 1);
			group.last = Math.max(group.last, line.last);
			group.lead ||= line === lead;
			groups.set(id, group);
		}
		return [...groups].map(([id, group]) => ({ id, ...group }));
	});

	// 12-20 Jade's bottles: a multiplied line shows its multiplier before the amount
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

	// Pay once visually for each shared segment, with the largest win on top.
	const traces = $derived.by(() => {
		const paths = new Map<string, { a: TrailPoint; b: TrailPoint; main: boolean; age: number }>();
		for (const line of trails) {
			const path = strokePath(line.points);
			for (let i = 1; i < path.length; i++) {
				const a = path[i - 1], b = path[i], end = line.points[i];
				const id = [a.x, a.y, end.x, end.y].join(',');
				const arrival = reelHits[reelOf(end)];
				if (!paths.has(id) || line === lead)
					paths.set(id, { a, b, main: line === lead, age: arrival === undefined ? -1 : clock - arrival });
			}
		}
		return [...paths.values()].sort((a,b) => Number(a.main) - Number(b.main));
	});
	const heads = $derived(reducedMotion ? [] : traces.filter(t => t.age < 0).map(({a,b,main}) =>
		({ ...b, main, angle: Math.atan2(b.y-a.y,b.x-a.x) })));
	// When the main line has reached its last cell it becomes one continuous
	// road. Round it as the car launches, restore the exact payline at payout.
	const roads = $derived(running.filter(r => r.age < r.duration+.27).map(r => ({
		path:roundPayline(r.line.points,cell*.61*easeOut(r.age/.125)*easeOut((r.duration+.27-r.age)/.19)),
		main:r.line===lead,
	})));
	const road = $derived(roads.find(r => r.main)?.path);
	function drawRoad(g: PixiGraphics, path: TrailPoint[], paint=primary) {
		const layer = (width:number,color:number) => {
			g.moveTo(path[0].x,path[0].y);
			for (let i=1;i<path.length;i++) g.lineTo(path[i].x,path[i].y);
			g.stroke({width:width*scale,color,cap:'round',join:'round'});
		};
		layer(13,0x080d15);
		layer(10,paint);
		layer(6.7,0x1b2330);
		const spacing = scale*17, painted = scale*6;
		let dash=scale*6;
		for (let i=1;i<path.length;i++) {
			const a=path[i-1],b=path[i],dx=b.x-a.x,dy=b.y-a.y;
			const len=Math.hypot(dx,dy);
			if(len<.001) continue;
			while(dash<len) {
				const start=Math.max(0,dash),stop=Math.min(dash+painted,len);
				g.moveTo(a.x+dx*start/len,a.y+dy*start/len)
					.lineTo(a.x+dx*stop/len,a.y+dy*stop/len)
					.stroke({color:0xfff4dd,width:scale*1.7});
				if (dash+painted>len) break;
				dash+=spacing;
			}
			dash-=len;
		}
	}
	function drawTraces(g: PixiGraphics) {
		g.clear();
		for (const {a,b,main,age} of traces) {
			if (main && road) continue;
			const power = reducedMotion ? 0 : 1 - clampUnit(age / .38);
			const stroke = (width: number, color: number, alpha: number) =>
				g.moveTo(a.x,a.y).lineTo(b.x,b.y).stroke({width: width * scale, color, alpha, cap:'round'});
			if (main && !reducedMotion && raceStart === undefined) {
				drawRoad(g,[a,b]);
				continue;
			}
			stroke(main ? 10 : 5, 0x090e16, .86);
			stroke(main ? 7 : 3, main ? primary : secondary, main ? 1 : .72);
			stroke(main ? 3 : 1.3, main ? (blue ? 0xd6faff : 0xffec9c) : 0xfff5ed, (main ? .86 : .48) + power * .14);
		}
		for (const route of roads) drawRoad(g,route.path,route.main ? primary : secondary);
		for (const node of nodes) {
			const n = node.lead && road ? {...node,...road.reduce((best,p) =>
				Math.hypot(p.x-node.x,p.y-node.y)<Math.hypot(best.x-node.x,best.y-node.y) ? p : best)} : node;
			const t = reducedMotion ? 1 : clampUnit((clock - n.hit) / .34);
			const color = n.lead ? primary : secondary;
			const r = scale * ((n.lead ? 6 : 4) + 4 * (1 - t));
			g.poly([n.x-r,n.y,n.x,n.y-r,n.x+r,n.y,n.x,n.y+r]).fill({color}).stroke({width:scale*1.5,color:0x251722});
			g.circle(n.x,n.y,r*.43).fill({color:0xfff8dc});
			if (t < 1) g.circle(n.x,n.y,cell*(.06+.24*easeOut(t))).stroke({color,width:scale*3,alpha:1-t});
		}
	}
	const opacity = $derived(clampUnit((endAt - clock) / .16));
	$effect(() => {
		stateGame.winShade = !wins.length ? 0 : reducedMotion ? 1 : easeOut(clock/.24)*opacity;
	});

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
		cuesPlayed = 0;
		withSound = false;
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
			const stagger = quick ? 40 : Math.round((musicClock.beat() ?? .54) / 4 * 1000);
			const reels = usable.flatMap(win => win.positions.map(p => p.reel));
			const first = Math.min(...reels);
			const last = Math.max(...reels);
			const strongest = usable.reduce((best, win) => win.win > best.win ? win : best);
			const soundReel = Math.min(...strongest.positions.map(p => p.reel));

			speed = winTimeScale();
			launchGap = (musicClock.beat() ?? .536) / 2;
			reelBeat = stagger * speed / 1000;
			endAt = Infinity;
			withSound = !!audible;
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
					// 12-20 Jade's bottles: a multiplied line hisses as it completes
					if (audible && reel === last && usable.some(win => (win.multiplier ?? 1) > 1)) {
						context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'potionWin', delay: 0.06 });
					}
				}
				// Keep the notes on the same grid even if drawing the
				// preceding reel used part of the interval.
				const due = start + (reel+1)*stagger - performance.now();
				if (due > 0) await waitForTimeout(due);
				if (mine !== generation) return;
			}

			const lastFlag = Math.max(0,...races.map(r => r.offset+r.duration+FLAG_END));
			const remaining = (reelHits[last]+lastFlag+.29)*1000/speed - (performance.now()-start);
			const hold = Math.max(fangWinHoldMs(FANG_WIN_MS,speed,stagger),remaining);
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
		const outline = featured ? primary : 0x8b949c;
		g.poly([-w / 2 + c, -h / 2, w / 2 - c, -h / 2, w / 2, 0,
			w / 2 - c, h / 2, -w / 2 + c, h / 2, -w / 2, 0])
			.fill({ color: 0x15171b }).stroke({ color: outline, width: 1.6 * scale });
		g.moveTo(-w * .28, h * .36).lineTo(w * .28, h * .36)
			.stroke({ color: featured ? primary : secondary, width: 1.6 * scale });
		{
			const s = h * .22;
			const x = -w/2 - 2*s;
			g.rect(x,-s*1.5,s*2,s*3).fill(0x10131b);
			for(let i=0;i<3;i++) g.rect(x+s*(i%2),s*(i-1.5),s,s).fill(0xfff5e2);
		}
	}
</script>

{#if wins.length}
	<BoardContainer>
		<Container zIndex={10} sortableChildren alpha={opacity}>
			{#if !reducedMotion}
				{#each nodes as node (node.key)}
					{@const t = clampUnit((clock - node.hit) / .38)}
					<!-- the head passes: a flat headlamp streak through the cell, gone before the next one -->
					{#if t < 1}
						<Sprite key="fxGlow" anchor={.5} x={node.x + cell * .22 * t} y={node.y} width={cell * (.7 + .7 * t)} height={cell * .16}
							tint={node.lead ? primary : secondary} blendMode="add" alpha={(node.lead ? .9 : .55) * (1 - t)} zIndex={2} />
					{/if}
				{/each}
			{/if}
			<Graphics zIndex={3} draw={drawTraces} />
			{#if !reducedMotion}
				{#each traces as seg}
					{#if seg.main && seg.age < .52}
						{@const dx = seg.b.x-seg.a.x}
						{@const dy = seg.b.y-seg.a.y}
						<Container x={seg.a.x} y={seg.a.y} rotation={Math.atan2(dy,dx)} zIndex={4}>
							<Cel key2={blue ? 'hlCoolant' : 'hlIgnition'} frame={Math.floor(clock*24)%16} x={0} y={0} anchor={{x:0,y:.5}}
								width={Math.hypot(dx,dy)} height={cell*.18} alpha={.5*(1-clampUnit(seg.age/.35))} blendMode="add" />
						</Container>
					{/if}
				{/each}
			{/if}
			{#each running as race (race.index)}
				<Container zIndex={6} alpha={race.index===0 ? 1 : .93}>
					<LineSprint crowded={races.length > 3 && race.index > 0} points={race.line.points} age={race.age} duration={race.duration} {cell} {blue} />
				</Container>
			{/each}
			{#each heads as h, i (i)}
				<Sprite key="hlLightTrail" anchor={{x:1,y:.5}} zIndex={4} x={h.x} y={h.y}
					rotation={h.angle} width={cell*.65} height={cell*.2} tint={h.main ? primary : secondary} blendMode="add" />
				<Sprite key="fxGlow" anchor={.5} zIndex={4} x={h.x} y={h.y} width={cell * (h.main ? .6 : .42)} height={cell * (h.main ? .34 : .24)}
					tint={0xfff0d6} blendMode="add" alpha={.95} />
			{/each}
			{#each labels as label (label.id)}
				{@const hit = reelHits[label.last]}
				{@const age = hit === undefined ? -1 : clock - (startBadgeAt.get(label.id) ?? hit)}
				{#if age >= 0}
					{@const enter = reducedMotion ? 1 : easeOut(age / .17)}
					{@const overshoot = reducedMotion ? 0 : .15 * Math.sin(Math.PI * clampUnit(age / .26)) + (label.lead ? .12 * Math.sin(Math.PI * clampUnit((age - .37) / .2)) : 0)}
					{@const texture = flare[Math.floor(age * FLIPBOOKS.winAmountFlare.fps)]}
					{#if texture && label.lead && !reducedMotion}
						<BaseSprite {texture} anchor={.5} x={label.x} y={label.y}
							width={cell * 1.34} height={cell * .34} tint={primary} blendMode="add" alpha={.85} zIndex={4} />
					{/if}
					<Container x={label.x} y={label.y + cell * .10 * (1 - enter)}
						scale={.82 + .18 * enter + overshoot} alpha={enter} zIndex={7}>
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
