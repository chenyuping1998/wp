<script lang="ts" module>
	export type EmitterEventWinLines =
		| {
				type: 'winLinesShow';
				wins: WinLineData[];
				replay?: boolean;
				/** a capped board: groups carry no amounts and this one total is said instead */
				total?: number;
		  }
		| { type: 'winLinesHide' }
		| { type: 'winLinesClear' }
		| { type: 'winDeposit'; turbo: boolean };

	export type WinLineData = {
		lineIndex: number;
		/** the paying symbol */
		symbol: string;
		positions: { reel: number; row: number }[];
		symbolCount: number;
		/** book units (100 = 1x bet) */
		win?: number;
		winWithoutMult?: number;
		multiplier?: number;
	};
</script>

<script lang="ts">
	import { Container, Graphics, Text } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { waitForTimeout } from 'utils-shared/wait';
	import { stateBet } from 'state-shared';

	import BoardContainer from './BoardContainer.svelte';
	import { barFootprint } from '../game/barFootprint.svelte';
	import {
		artNameOf, BOARD_ART_DOT as U,
		BOARD_DIMENSIONS,
		BOARD_SIZES,
		SYMBOL_HEIGHT,
		reelCenterX,
		rowCenterY,
	} from '../game/constants';
	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { CREW_LIGHT, heroPick } from '../game/heroPick.svelte';
	import { musicClock } from '../game/musicClock';
	import { REF_TIMING } from '../game/refTiming';
	import { turboPick } from '../game/timeScale';
	import { strikeHits } from '../game/strikeHits';
	import { winCues } from '../game/landCues';
	import { banknote, cap, impact, pixelPen } from '../game/heistFx';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	/**
	 * Ways wins (animation brief §2-2). No line is drawn: every cell of one paying symbol plays its win act at the same
	 * moment, the amount pops out of the middle of the group, and the next symbol follows. When all have been said the
	 * amounts run down into the bar's WIN field. The idle replay is silent and its amounts stay put. Whole art px only.
	 */
	const context = getContext();

	type Cell = { reel: number; row: number };
	type Group = { index: number; cells: Cell[]; win?: number; x: number; y: number; contact: number; shownAt: number; flyAt: number };

	const PLATE = { w: 64, h: 19 };
	const TOTAL = { w: 128, h: 30 };
	/** the plate's rise out of the group, art px, with a small rebound */
	const POP = [-4, 1, 4, 5, 4, 2, 0, -1, 0];
	const gapMs = (turbo:boolean) => musicClock.beat() * (turbo ? 250 : 625);
	const FLY = { normal: 430, turbo: 225 };
	let silent = $state(false);
	let fast = $state(false);

	let groups = $state<Group[]>([]);
	let capTotal = $state<number | undefined>(undefined);
	let now = $state(0);
	let raf = 0;
	let generation = 0;
	const heard = new Set<number>();

	$effect(() => {
		context.stateGame.debugWinLineCount = groups.length;
	});
	$effect(() => () => cancelAnimationFrame(raf));

	const snap = (v: number) => Math.round(v / U) * U;
	const startClock = () => {
		cancelAnimationFrame(raf);
		const step = (t: number) => {
			const was = now;
			now = t;
			if (!silent) {
				for (const group of groups) {
					if (was < group.shownAt && t >= group.shownAt && !heard.has(group.index)) {
						heard.add(group.index);
						context.eventEmitter.broadcast({ type: 'soundCue', name: 'ways_hit', volume: 0.68, rate: musicClock.stepRate(group.index), duration: fast ? 0.18 : 0.28 });
					}
				}
			}
			if (
				groups.some(
					(g) => !Number.isFinite(g.shownAt) || t < g.shownAt + 1100 || (Number.isFinite(g.flyAt) && t < g.flyAt + 740),
				)
			)
				raf = requestAnimationFrame(step);
		};
		raf = requestAnimationFrame(step);
	};

	const visible = (p: Cell) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y;
	/** each plate on the lower edge of its group's most central cell; one that would sit on another takes the next cell */
	const build = (wins: WinLineData[]): Group[] => {
		const placed: Group[] = [];
		const ordered = [...wins].sort((a, b) => (b.win ?? 0) - (a.win ?? 0));
		const h = (PLATE.h + 1) * U;
		const w = (PLATE.w - 2) * U;
		ordered.forEach((win, index) => {
			const cells = win.positions.filter(visible);
			if (!cells.length) return;
			const cx = cells.reduce((n, c) => n + reelCenterX(c.reel), 0) / cells.length;
			const cy = cells.reduce((n, c) => n + rowCenterY(c.row), 0) / cells.length;
			const spots = cells
				.map((c) => ({ x: reelCenterX(c.reel), y: rowCenterY(c.row) }))
				.sort((a, b) => Math.hypot(a.x - cx, a.y - cy) - Math.hypot(b.x - cx, b.y - cy));
			// first the lower edges, then the upper ones
			const edge = SYMBOL_HEIGHT / 2 - (PLATE.h / 2) * U;
			const tries = [1, -1].flatMap((side) => spots.map((s) => ({ x: snap(s.x), y: snap(s.y + side * edge) })));
			const free = (p: { x: number; y: number }) =>
				!placed.some((q) => Math.abs(q.x - p.x) < w && Math.abs(q.y - p.y) < h);
			const spot = tries.find(free) ?? tries[0];
			placed.push({ index, cells, win: win.win, ...spot, contact: Infinity, shownAt: Infinity, flyAt: Infinity });
		});
		return placed;
	};

	/** the bar's WIN field in this container's units */
	const target = () => {
		const main = context.stateLayoutDerived.mainLayout();
		const canvas = context.stateLayoutDerived.canvasSizes();
		const board = context.stateGameDerived.boardLayout();
		const x = ((barFootprint.winX || canvas.width / 2) - main.x) / main.scale + main.width * main.anchor;
		const y = ((barFootprint.winY || canvas.height * 0.92) - main.y) / main.scale + main.height * main.anchor;
		return { x: (x - board.x) / board.scale + board.pivot.x, y: (y - board.y) / board.scale + board.pivot.y };
	};

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins, total, replay }) => {
			const mine = ++generation;
			const turbo = stateBet.isTurbo;
			const gone = () => mine !== generation;
			if (!turbo && !replay) {
				const lead = musicClock.untilNext(4);
				if (lead > 0) await waitForTimeout(lead * 1000);
				if (gone()) return;
			}
			const next = build(wins);
			if (!next.length) return;
			fast = turbo;
			silent = !!replay;
			if (!replay) {
				await context.eventEmitter.broadcastAsync({ type: 'crewStrike', skill: 'collect', targets: next[0].cells });
				if (gone()) return;
			}
			capTotal = undefined;
			heard.clear();
			groups = next;
			context.eventEmitter.broadcast({ type: 'boardShow' });
			startClock();

			// a cell on two groups plays once: starting it again would leave the round waiting on the first
			const played = new Set<string>();
			for (let i = 0; i < groups.length; i++) {
				const group = groups[i];
				group.contact = performance.now();
				const fresh = group.cells.filter((c) => !played.has(`${c.reel},${c.row}`));
				fresh.forEach((c) => played.add(`${c.reel},${c.row}`));
				if (fresh.length)
					context.eventEmitter.broadcast({
						type: 'boardWithAnimateSymbols',
						symbolPositions: fresh,
						lit: groups.slice(0, i).flatMap((g) => g.cells),
					});
				if (!replay) {
					const cell = group.cells[0];
					const symbol = context.stateGame.board[cell.reel].reelState.symbols.find((s) => s.symbolIndex === cell.row);
					const speed = turbo ? 2 : 1;
					if (symbol)
						for (const { ms, name, volume, rate } of winCues(artNameOf(symbol.rawSymbol)))
							context.eventEmitter.broadcast({ type: 'soundCue', name, volume: volume * (turbo ? 0.7 : 1), rate, delay: ms / 1000 / speed });
				}
				group.shownAt = group.contact + musicClock.beat() * (turbo ? 500 : 1000);
				if (i < groups.length - 1) {
					// the crew's work goes on from these cells to the next symbol's
					groups[i + 1].contact = group.contact + gapMs(turbo);
					if (!replay) context.eventEmitter.broadcast({ type: 'crewChain', from: group.cells, targets: groups[i + 1].cells.filter((c) => !played.has(`${c.reel},${c.row}`)), at: groups[i + 1].contact });
					await waitForTimeout(gapMs(turbo));
					if (gone()) return;
				}
			}
			if (total !== undefined) capTotal = total;
			// a wide group is reached cell by cell: the amount waits for the last of it
			const last = groups[groups.length - 1];
			const late = replay ? 0 : Math.max(0, ...last.cells.map((c) => (strikeHits.get(`${c.reel}:${c.row}`) ?? 0) - last.contact));
			await waitForTimeout(Math.min(700, late) + (turbo ? 305 : 565) + turboPick(REF_TIMING.lines.hold) * 1000);
			if (gone() || replay || total !== undefined) return;

			const fly = turbo ? FLY.turbo : FLY.normal;
			const start = performance.now();
			groups.forEach((g, i) => (g.flyAt = start + i * (turbo ? 25 : 60)));
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'key_pull', volume: 0.36, rate: 1.35, duration: fly / 1000 });
			startClock();
			await waitForTimeout(fly + (groups.length - 1) * (turbo ? 25 : 60));
			if (gone()) return;
			context.eventEmitter.broadcast({ type: 'winDeposit', turbo });
		},
		winLinesHide: () => {
			generation += 1;
			groups = [];
			capTotal = undefined;
		},
		winLinesClear: () => {
			generation += 1;
			groups = [];
			capTotal = undefined;
		},
	});

	const at = (g: Group, t = now) => {
		const age = t - g.shownAt;
		if (age < 0 || g.win === undefined) return null;
		const rise = POP[Math.min(POP.length - 1, Math.floor(age / (fast ? 13 : 26)))] * U;
		const u = cap((t - g.flyAt) / (fast ? FLY.turbo : FLY.normal));
		if (u >= 1) return null;
		const to = u > 0 ? target() : g;
		const e = u * u * (2 - u);
		const arc = Math.sin(u * Math.PI);
		return {
			x: snap(g.x + (to.x - g.x) * e + arc * U * (g.index % 2 ? -20 : 20)),
			y: snap(g.y - rise + (to.y - g.y + rise) * e - arc * U * 23),
			flight: u,
		};
	};
	const light = $derived(CREW_LIGHT[heroPick.hero]);
	const drawLoot = (g: PixiGraphics) => {
		g.clear();
		if (silent) return;
		const box = pixelPen(g, U);
		const dot = (p: { x: number; y: number }) => ({ x: p.x / U, y: p.y / U });
		for (const group of groups) {
			const age = (now - group.shownAt) * (fast ? 2 : 1);
			if (group.win === undefined) continue;
			if (age >= -205 && age < 0) {
				for (const p of group.cells) {
					const origin = { x: reelCenterX(p.reel) / U, y: rowCenterY(p.row) / U };
					const seed = p.row + 4 * p.reel;
					const travel = 205 - (seed % 4) * 14;
					banknote(box, origin, dot(group), 1 + age / travel, seed);
				}
			}
			if (age >= 0 && age < 260) impact(box, heroPick.hero, dot(group), age / 260, group.index);
			if (now < group.flyAt) continue;
			for (let i = 5; i >= 1; i--) {
				const sample = now - i * (fast ? 11 : 20);
				if (sample < group.flyAt) continue;
				const p = at(group, sample);
				if (!p) continue;
				const x = p.x / U;
				const y = p.y / U;
				const half = [4, 6, 3, 2][Math.floor(p.flight * 16 + i) % 4];
				const tail = i > 2;
				box(x - half, y - 2, 2 * half, 5, 0x0f0212, tail ? 0.6 : 1);
				box(x - half + 1, y - 1, 2 * half - 2, 3, tail ? 0x1b7b8c : 0x78dc90);
				if (!tail) box(x - half + 1, y - 1, half, 1, 0xfee9a6);
			}
		}
	};
	const style = (size: number) => ({
		fontFamily: DISPLAY_FONT,
		fontWeight: DISPLAY_FONT_WEIGHT,
		fontSize: size * U,
		fill: 0xfedd23,
		stroke: { color: 0x0f0212, width: 2 * U, join: 'miter' as const },
	});
	let widths = $state<Record<number, number>>({});
	const fit = (width: number | undefined, room: number) => (width && width > room ? room / width : 1);
</script>

{#snippet plate(size: { w: number; h: number }, edge: number)}
	<!-- a stepped-corner pixel plate: ink, a one-px edge in the crew member's light, night inside -->
	<Graphics
		draw={(g) => {
			const { w, h } = size;
			const box = (inset: number, color: number) => {
				g.rect((-w / 2 + inset + 2) * U, (-h / 2 + inset) * U, (w - 2 * inset - 4) * U, (h - 2 * inset) * U).fill(
					color,
				);
				g.rect((-w / 2 + inset) * U, (-h / 2 + inset + 2) * U, (w - 2 * inset) * U, (h - 2 * inset - 4) * U).fill(
					color,
				);
			};
			g.clear();
			box(0, 0x0f0212);
			box(1, edge);
			box(2, 0x20172e);
		}}
	/>
{/snippet}

{#if groups.length}
	<BoardContainer>
		<Container zIndex={20}>
			<Graphics label="ways-transfer" draw={drawLoot} />
			{#each groups as group (group.index)}
				{@const place = at(group)}
				{#if place}
					<Container label={place.flight > 0 ? "win-plate-flight" : "win-plate"} x={place.x} y={place.y} zIndex={20 + group.index}>
						{@render plate(PLATE, now - group.shownAt < 110 ? light.hi : light.band)}
						<Container scale={fit(widths[group.index], (PLATE.w - 8) * U)}>
							<Text
								anchor={0.5}
								text={bookEventAmountToCurrencyString(group.win!)}
								style={style(13)}
								onresize={({ width }) => (widths[group.index] = width)}
							/>
						</Container>
					</Container>
				{/if}
			{/each}
			{#if capTotal !== undefined}
				<Container x={BOARD_SIZES.width / 2} y={BOARD_SIZES.height / 2} zIndex={90}>
					{@render plate(TOTAL, 0xfdab05)}
					<Container scale={fit(widths[-1], (TOTAL.w - 10) * U)}>
						<Text
							anchor={0.5}
							text={bookEventAmountToCurrencyString(capTotal)}
							style={style(20)}
							onresize={({ width }) => (widths[-1] = width)}
						/>
					</Container>
				</Container>
			{/if}
		</Container>
	</BoardContainer>
{/if}
