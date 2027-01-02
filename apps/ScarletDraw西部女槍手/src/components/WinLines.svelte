<script lang="ts" module>
	import type { PayingCell } from '../game/fangPresentation';

	export type WinLineData = {
		lineIndex: number;
		symbol: string;
		kind: number;
		win: number;
		positions: PayingCell[];
		symbolCount: number;
		/** 12-20: the line's potion multiplier (Delilah), 1 when none */
		multiplier?: number;
	};
	export type EmitterEventWinLines =
		| { type: 'winLinesShow'; wins: WinLineData[]; fast?: boolean; audible?: boolean; /** a big-win plaque follows */ big?: boolean; /** the amounts leave their lines and drop into the WIN */ pay?: boolean }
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
	import Cel from './Cel.svelte';
	import { getContext } from '../game/context';
	import { musicClock } from '../game/musicClock';
	import { buildPlan, linePlan, payPlan } from '../game/beatPlan';
	import { throwChips } from '../game/impact.svelte';
	import { payFall, winFoot } from '../game/winFoot';
	import { buildRise, plaqueCue } from '../game/stage.svelte';
	import { jolt } from '../game/recoil.svelte';
	import { winTimeScale } from '../game/timeScale';
	import { musicBeatMs, stateGame } from '../game/stateGame.svelte';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { SYMBOL_SIZE, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';
	import { clampUnit, fangLinePoints, fangWinHoldMs, type TrailPoint } from '../game/fangPresentation';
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
	/** the three beats stamped out before a plaque, on `clock` */
	let stamps = $state.raw<number[]>([]);
	/** the badges on their way to the WIN: when each lands (`clock`), by label */
	let paying = $state.raw<{ id: string; at: number }[]>([]);
	let payFlight = $state(.4);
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
			// 12-20 Delilah's potions: the line's multiplier rides on its badge
			group.mult = Math.max(group.mult, line.win.multiplier ?? 1);
			group.last = Math.max(group.last, line.last);
			group.lead ||= line === lead;
			groups.set(id, group);
		}
		return [...groups].map(([id, group]) => ({ id, ...group }));
	});

	// 12-20 Delilah's potions: a multiplied line shows its multiplier before the amount
	const badgeText = (mult: number, win: number) =>
		(mult > 1 ? '×' + mult + '  ' : '') + bookEventAmountToCurrencyString(win);

	// A paying line is SHOT along its cells (2027-01-01): a bullet leaves the first symbol and runs the line from cell to
	// cell on the reel beat, its streak bending round every corner; where it has passed, a thin thread of hot powder
	// stays, cools from gold to ember and thins out. The biggest line is fired first and burns longest; a second bullet
	// follows it once the board has answered. No creatures, no lightning, no ring of light.
	const pathLength = (points: TrailPoint[]) => points.slice(1).reduce((sum, p, i) => sum + Math.hypot(p.x - points[i].x, p.y - points[i].y), 0);
	/** the stretch of a line between two distances, as points */
	function stretch(points: TrailPoint[], from: number, to: number) {
		const out: { x: number; y: number }[] = [];
		let walked = 0;
		for (let i = 1; i < points.length; i++) {
			const a = points[i - 1], b = points[i], len = Math.hypot(b.x - a.x, b.y - a.y);
			const s = Math.max(from, walked), e = Math.min(to, walked + len);
			if (e > s && len) {
				const at = (d: number) => ({ x: a.x + (b.x - a.x) * (d - walked) / len, y: a.y + (b.y - a.y) * (d - walked) / len });
				if (!out.length) out.push(at(s));
				out.push(at(e));
			}
			walked += len;
		}
		return out;
	}
	const headDistance = (line: (typeof trails)[number]) => {
		// how far the bullet has come: cell to cell with the reel hits
		let walked = 0;
		for (let i = 1; i < line.points.length; i++) {
			const a = line.points[i - 1], b = line.points[i], len = Math.hypot(b.x - a.x, b.y - a.y);
			const hit = reelHits[reelOf(a)];
			if (hit === undefined) return walked;
			const u = clampUnit((clock - hit) / Math.max(.001, reelBeat * Math.max(1, reelOf(b) - reelOf(a))));
			if (u < 1) return walked + len * u;
			walked += len;
		}
		return walked;
	};
	// every stamp sends the bullets again: the biggest line on the first, three on the second, all of them on the third
	const rank = $derived(new Map([...trails].sort((a, b) => b.win.win - a.win.win).map((line, i) => [line, i])));
	const shots = $derived(trails.filter(line => line.points.length > 1 && reelHits[line.first] !== undefined).map((line, i) => {
		const total = pathLength(line.points), main = line === lead;
		const head = reducedMotion ? total : headDistance(line);
		const arrived = reelHits[line.last];
		const cool = arrived === undefined ? 0 : clampUnit((clock - arrived) / (main ? 1.15 : .75));
		// the second bullet, on the biggest line only
		const again = main && arrived !== undefined && !reducedMotion ? (clock - arrived - .42) / .34 : -1;
		const bullets = [] as { d: number; alpha: number }[];
		if (!reducedMotion && (arrived === undefined || clock - arrived < .09)) bullets.push({ d: head, alpha: 1 });
		if (again > 0 && again < 1.1) bullets.push({ d: Math.min(total, again * total), alpha: again > 1 ? 0 : 1 });
		let hot = 0;
		if (!reducedMotion) stamps.forEach((at, n) => {
			const age = clock - at;
			if (age < 0 || (rank.get(line) ?? 0) >= [1, 3, 99][n]) return;
			if (age < .24) bullets.push({ d: total * Math.min(1, age / .2), alpha: 1 - clampUnit((age - .2) / .04) });
			hot = Math.max(hot, (.55 + .2 * n) * Math.exp(-age / .2));
		});
		return { id: i, points: line.points, total, head, main, cool: Math.min(cool, 1 - hot), bullets };
	}));
	function drawShots(g: PixiGraphics) {
		g.clear();
		const trace = (pts: { x: number; y: number }[]) => { g.moveTo(pts[0].x, pts[0].y); for (const p of pts.slice(1)) g.lineTo(p.x, p.y); };
		for (const shot of shots) {
			const burnt = stretch(shot.points, 0, shot.head);
			const left = 1 - shot.cool;
			if (burnt.length > 1 && left > .01) {
				const core = shot.cool < .35 ? 0xffe2a4 : 0xffb25c;
				trace(burnt); g.stroke({ width: cell * (shot.main ? .1 : .06), color: 0xff7a2a, alpha: .2 * left, cap: 'round', join: 'round' });
				trace(burnt); g.stroke({ width: cell * (shot.main ? .028 : .018), color: 0xe8792f, alpha: .8 * left, cap: 'round', join: 'round' });
				trace(burnt); g.stroke({ width: cell * (shot.main ? .012 : .008), color: core, alpha: left, cap: 'round', join: 'round' });
			}
			for (const b of shot.bullets) {
				// the streak tapers towards its tail
				for (const [back, w, a, c] of [[.95, .07, .25, 0xff9540], [.6, .055, .5, 0xffb55e], [.3, .04, .9, 0xfff0cc]] as const) {
					const pts = stretch(shot.points, Math.max(0, b.d - back * cell), b.d);
					if (pts.length < 2) continue;
					trace(pts); g.stroke({ width: cell * w * (shot.main ? 1 : .7), color: c, alpha: a * b.alpha, cap: 'round', join: 'round' });
				}
			}
		}
	}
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
		stamps = [];
		paying = [];
		labelWidths = {};
	}

	onDestroy(() => {
		reset();
		stateGame.winLitCells = null;
	});

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins: incoming, fast, audible, big, pay }) => {
			reset();
			const usable = incoming.map(win => ({ ...win, positions: win.positions.filter(valid) }))
				.filter(win => win.positions.length);
			if (!usable.length) return;
			const mine = generation;
			const quick = fast || stateBet.isTurbo;
			const reels = usable.flatMap(win => win.positions.map(p => p.reel));
			const first = Math.min(...reels);
			const last = Math.max(...reels);
			const strongest = usable.reduce((best, win) => win.win > best.win ? win : best);
			const soundReel = Math.min(...strongest.positions.map(p => p.reel));

			// the bullet reaches the last reel on a beat; the replay while the board sits idle follows the music too
			const plan = linePlan({ now: performance.now(), last, quick, beat: musicBeatMs(), grid: (beats, from) => musicClock.nextAt(beats, from), big });
			// a plaque follows: one bar of stamping up to it, and it comes down on the next downbeat of that count
			const beat = musicBeatMs(), build = big && audible && beat !== null ? buildPlan(plan.hits[last], beat) : null;
			const stagger = plan.gap;
			speed = winTimeScale();
			reelBeat = stagger * speed / 1000;
			endAt = Infinity;
			reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
			wins = usable;
			startClock();
			context.eventEmitter.broadcast({ type: 'boardShow' });
			const total = usable.reduce((sum, win) => sum + win.win, 0);
			if (audible) {
				// everything heard along the run goes out now with its moment; the last cell is the accent
				if (!reducedMotion) context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_line_bats', at: plan.hits[first] });
				context.eventEmitter.broadcast({ type: 'soundSymbolAct', symbol: strongest.symbol, at: plan.hits[soundReel] });
				for (let reel = first; reel <= last; reel++)
					if (!quick || reel === first || reel === last)
						context.eventEmitter.broadcast({ type: 'soundWheel', cue: 'lineDraw', n: reel - first, level: reel === last ? 1 : 0, at: plan.hits[reel] });
				context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'lineHit', value: total, at: plan.hits[last] });
				jolt(total >= 500 ? 6 : total >= 100 ? 4 : 2.2, 1, 0, plan.hits[last]);
				if (build && beat !== null) {
					plaqueCue.at = build.plaqueAt;
					buildRise(plan.hits[last], build.plaqueAt, beat);
					context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'winBuild', at: build.plaqueAt });
					for (const n of [1, 2, 3]) jolt(1.6 + n, 0, 1, plan.hits[last] + n * beat);
				}
			}

			for (let reel = 0; reel <= last; reel++) {
				const ms = plan.hits[reel] - performance.now();
				if (ms > 0 && reel >= first) await waitForTimeout(ms);
				if (mine !== generation) return;
				reelHits = [...reelHits, (plan.hits[reel] - start) * speed / 1000];
				const positions = [...new Map(usable.flatMap(win => win.positions)
					.filter(p => p.reel === reel).map(p => [key(p), p])).values()];
				if (positions.length) context.eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: positions });
			}

			const hold = build ? Math.max(300, plan.hits[last] + build.holdMs - performance.now()) 
				// paid off the lines: the amounts go as soon as the symbols have had their say
				: fangWinHoldMs(FANG_WIN_MS, speed, stagger) * (pay && audible ? .74 : 1);
			if (build && beat !== null) stamps = [1, 2, 3].map((n) => (plan.hits[last] + n * beat - start) * speed / 1000);
			endAt = (build ? build.plaqueAt + 200 - start : performance.now() - start + hold) * speed / 1000;
			await waitForTimeout(hold);
			if (pay && audible && mine === generation) await payOut(mine);
		},
		winLinesHide: reset,
		winLinesClear: reset,
		boardWinAnimCancel: reset,
	});

	// the WIN's place on the board's own grid
	const foot = () => {
		const b = context.stateGameDerived.boardLayout(), p = winFoot(context.stateLayoutDerived);
		return { x: (p.x - b.x) / b.scale + b.pivot.x, y: (p.y - b.y) / b.scale + b.pivot.y };
	};
	/** the smallest amount first, the biggest line last: one coin in the WIN for each, in sixteenths, the last on the beat */
	async function payOut(mine: number) {
		const queue = [...labels].sort((a, b) => Number(a.lead) - Number(b.lead) || a.win - b.win);
		const plan = payPlan({ now: performance.now(), count: queue.length, beat: musicBeatMs(), grid: (beats, from) => musicClock.nextAt(beats, from), k: stateBet.isTurbo ? .55 : 1 });
		const at = foot();
		payFlight = plan.flight * speed / 1000;
		paying = queue.map((label, i) => ({ id: label.id, at: (plan.lands[i] - start) * speed / 1000 }));
		queue.forEach((_, i) => {
			context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'coinIn', n: i + 5 - Math.min(5, queue.length), at: plan.lands[i] });
			throwChips({ at: plan.lands[i], x: at.x, y: at.y - cell * .1, n: 3, power: .5, of: ['brass'], across: cell * .5, aim: -Math.PI / 2, fan: .8 });
		});
		for (const [i, label] of queue.entries()) {
			const ms = plan.lands[i] - performance.now();
			if (ms > 0) await waitForTimeout(ms);
			if (mine !== generation) return;
			stateBet.winBookEventAmount += label.win;
		}
	}
	/** where a badge is on its way down, or null while it sits on its line */
	const flightOf = (id: string, from: { x: number; y: number }) => {
		const p = paying.find((k) => k.id === id);
		if (!p || reducedMotion) return null;
		const t = clampUnit((clock - p.at + payFlight) / payFlight);
		if (t <= 0) return null;
		const u = payFall(t), to = foot(), fall = clampUnit(u);
		// it leans towards the middle first and drops in the end
		return { x: from.x + (to.x - from.x) * Math.min(1, u * 1.25), y: from.y + (to.y - from.y) * u, scale: 1 + .9 * Math.min(1, t / .25) - .7 * fall, fall, alpha: 1 - clampUnit((t - .92) / .08) };
	};

	$effect(() => {
		stateGame.winLitCells = wins.length && nodes.length ? nodes.map(node => node.key) : null;
	});

	function drawBadge(g: PixiGraphics, textWidth: number, featured: boolean) {
		g.clear();
		const h = cell * .24;
		const w = textWidth + h;
		const c = h * .28;
		const outline = featured ? 0xffd68a : 0xc79a5c;
		g.poly([-w / 2 + c, -h / 2, w / 2 - c, -h / 2, w / 2, 0,
			w / 2 - c, h / 2, -w / 2 + c, h / 2, -w / 2, 0])
			.fill({ color: 0x2b120b }).stroke({ color: outline, width: 1.6 * scale });
		g.moveTo(-w * .28, h * .36).lineTo(w * .28, h * .36)
			.stroke({ color: 0xb5322a, width: 1.6 * scale });
	}
</script>

{#if wins.length}
	<BoardContainer>
		<Container zIndex={10} sortableChildren alpha={opacity}>
			{#if !reducedMotion}
				{#each nodes as node (node.key)}
					{@const stamp = stamps.findLast((at) => clock >= at)}
					{#if stamp !== undefined}
						<Cel key="sdDustLand" t={(clock - stamp) / .46} anchor={{ x: .5, y: .8 }} x={node.x} y={node.y + cell * .2}
							width={cell * (node.lead ? .9 : .66)} height={cell * (node.lead ? .5 : .38)} alpha={node.lead ? .6 : .4} />
					{/if}
					{@const age = clock - node.hit}
					{@const texture = bloom[Math.max(0, Math.floor(age * FLIPBOOKS.winBloom.fps))]}
					{#if texture}
						<BaseSprite {texture} anchor={.5} x={node.x} y={node.y}
							width={cell * (node.lead ? 1.06 : .84)} height={cell * (node.lead ? .62 : .50)}
							tint={node.lead ? 0xffa550 : 0xe8b27a} blendMode="screen" alpha={node.lead ? .42 : .24} zIndex={2} />
					{/if}
					<!-- each cell the bullet passes coughs a little powder dust -->
					<Cel key="sdDustLand" t={age / .5} anchor={{ x: .5, y: .8 }} x={node.x} y={node.y + cell * .2}
						width={cell * (node.lead ? .82 : .6)} height={cell * (node.lead ? .46 : .34)} alpha={node.lead ? .55 : .35} />
				{/each}
			{/if}
			<Graphics zIndex={3} blendMode="add" draw={drawShots} />
		</Container>
		<!-- the amounts do not fade with the lines: a small win still has to fall into the WIN -->
		<Container zIndex={11} label="Line amounts" alpha={paying.length ? 1 : opacity}>
			{#each labels as label (label.id)}
				{@const hit = reelHits[label.last]}
				{@const age = hit === undefined ? -1 : clock - hit}
				{@const fly = flightOf(label.id, label)}
				{#if age >= 0}
					{@const enter = reducedMotion ? 1 : easeOut(age / .17)}
					{@const overshoot = reducedMotion ? 0 : .15 * Math.sin(Math.PI * clampUnit(age / .26))}
					{@const texture = flare[Math.floor(age * FLIPBOOKS.winAmountFlare.fps)]}
					{#if texture && label.lead && !reducedMotion}
						<BaseSprite {texture} anchor={.5} x={label.x} y={label.y}
							width={cell * 1.34} height={cell * .34} tint={0xffa24a} blendMode="add" alpha={.85} />
					{/if}
					{#if fly && fly.fall > 0}
						<!-- the heat it drags behind it -->
						<BaseSprite texture={app.stateApp.loadedAssets?.bloomGlow as Texture} anchor={{ x: .5, y: .85 }} x={fly.x} y={fly.y} width={cell * .8 * fly.scale}
							height={cell * (.5 + 1.9 * fly.fall)} tint={0xffa24a} alpha={.5 * fly.alpha} blendMode="add" />
					{/if}
					<Container x={fly?.x ?? label.x} y={fly?.y ?? label.y + cell * .10 * (1 - enter)}
						scale={fly?.scale ?? .82 + .18 * enter + overshoot} alpha={fly?.alpha ?? enter}>
						<Graphics draw={g => drawBadge(g, labelWidths[label.id] ?? cell * .5, label.lead)} />
						<Text text={badgeText(label.mult, label.win)} anchor={.5}
							onresize={({ width }) => {
								if (Math.abs((labelWidths[label.id] ?? 0) - width) > .5) {
									labelWidths = { ...labelWidths, [label.id]: width };
								}
							}}
							style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: cell * .17, fill: 0xfff0d2 }} />
					</Container>
				{/if}
			{/each}
		</Container>
	</BoardContainer>
{/if}
