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
		| { type: 'winLinesClear' };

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
	import { stateBet } from 'state-shared';

	import type { Graphics as PixiGraphics } from 'pixi.js';
	import type { SfxName } from './Sound.svelte';

	import config from '../game/config';
	import BoardContainer from './BoardContainer.svelte';
	import { barFootprint } from '../game/barFootprint.svelte';
	import { BOARD_ART_DOT as U, BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_HEIGHT, artNameOf, reelCenterX, rowCenterY } from '../game/constants';
	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { CREW_LIGHT, heroPick } from '../game/heroPick.svelte';
	import { winCues } from '../game/landCues';
	import { mechSpot } from '../game/mechSpot';
	import { musicClock, delayTo, until } from '../game/musicClock';
	import { REF_TIMING } from '../game/refTiming';
	import { turboPick } from '../game/timeScale';

	/**
	 * Line wins (animation brief §2-2): for every line one fine welding spark leaves the board's left edge and runs along the
	 * line; each paying cell plays its act as the round goes through it, and the amount comes up where it ends. The next
	 * line's round is on its way before the last one is home. When all have been said the amounts run down into the bar's
	 * WIN field.
	 *
	 * A line the robot stands on says its bare amount first; then the robot's plate fires a bolt at it and the amount turns
	 * into the multiplied one, the xN landing on its shoulder.
	 *
	 * On the music: a round goes through one reel every sixteenth (Turbo a thirty-second), the first reel of every line on an
	 * eighth, each reel it goes through a step up the scale; the amount comes up a sixteenth after the last, and the
	 * amounts reach the bar on a beat.
	 * The idle replay is silent and its amounts stay put. Whole art px only.
	 */
	const context = getContext();

	type Cell = { reel: number; row: number };
	type Group = {
		index: number; cells: Cell[]; win?: number;
		/** the mech's, when the line runs through it */
		multiplier: number; x: number; y: number; shownAt: number; flyAt: number;
		/** the amount before the multiplier, and when the bolt that carries it lands (Infinity: none does) */
		bare?: number; hitAt: number; from?: { x: number; y: number };
		/** the line's own corners in art px, and when its round leaves */
		path: { x: number; y: number }[]; firedAt: number;
	};

	const PLATE = { w: 64, h: 17 };
	const TOTAL = { w: 128, h: 30 };
	/** the plate's rise out of the group, art px, 40 ms a step */
	const POP = [-3, 1, 3, 2, 0];
	/** from one reel to the next, art px: a sixteenth of the music */
	const COLUMN = 64;
	/** beats between two rounds: closer together when there are many */
	const gapFor = (lines: number, turbo: boolean) => (turbo ? (lines <= 5 ? 1 / 4 : 1 / 8) : lines <= 3 ? 1 : lines <= 8 ? 1 / 2 : 1 / 4);
	/** ms a round takes for one art px */
	let perDot = 2;
	/** the line stays this long behind the round */
	const TRAIL_MS = 620;
	const FLY = { normal: 340, turbo: 170 };

	let groups = $state<Group[]>([]);
	let capTotal = $state<number | undefined>(undefined);
	let now = $state(0);
	let raf = 0;
	let generation = 0;

	$effect(() => {
		context.stateGame.debugWinLineCount = groups.length;
	});
	$effect(() => () => cancelAnimationFrame(raf));

	const snap = (v: number) => Math.round(v / U) * U;
	const startClock = () => {
		cancelAnimationFrame(raf);
		const step = (t: number) => {
			// 60 a second is plenty for whole dots: fifteen lines are rebuilt each time
			if (t - now > 13 || t < now) now = t;
			if (groups.length || capTotal !== undefined) raf = requestAnimationFrame(step);
		};
		raf = requestAnimationFrame(step);
	};

	const visible = (p: Cell) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y;
	const artX = (reel: number) => Math.round(reelCenterX(reel) / U);
	const artY = (row: number) => Math.round(rowCenterY(row) / U);
	const pathOf = (win: WinLineData, cells: Cell[]) => {
		const line = (config.paylines as Readonly<Record<string, readonly number[]>>)[String(win.lineIndex)];
		const last = Math.max(...cells.map((c) => c.reel));
		const rows = line ? line.slice(0, last + 1).map((row) => row + 1) : [...cells].sort((a, b) => a.reel - b.reel).map((c) => c.row);
		const points = rows.map((row, reel) => ({ x: artX(reel), y: artY(row) }));
		return [{ x: -10, y: points[0].y }, ...points];
	};
	/** the line's height at an art-px column */
	const heightAt = (path: { x: number; y: number }[], x: number) => {
		for (let i = 1; i < path.length; i++) {
			const [a, b] = [path[i - 1], path[i]];
			if (x <= b.x) return Math.round(a.y + ((b.y - a.y) * (x - a.x)) / (b.x - a.x));
		}
		return path[path.length - 1].y;
	};
	/** each plate on the lower edge of its line's last cell; one that would sit on another takes the next cell */
	const build = (wins: WinLineData[]): Group[] => {
		const placed: Group[] = [];
		const ordered = [...wins].sort((a, b) => (b.win ?? 0) - (a.win ?? 0));
		// a board full of lines: one plate for each paying symbol with the sum of its lines, or the plates hide the board
		const said = new Map<string, Group>();
		const summed = wins.length > 5;
		const h = (PLATE.h + 1) * U;
		const w = (PLATE.w - 2) * U;
		ordered.forEach((win, index) => {
			const cells = win.positions.filter(visible);
			if (!cells.length) return;
			const spots = cells
				.map((c) => ({ x: reelCenterX(c.reel), y: rowCenterY(c.row) }))
				.sort((a, b) => b.x - a.x);
			const first = said.get(win.symbol);
			if (summed && first) {
				if (win.win !== undefined) {
					first.win = (first.win ?? 0) + win.win;
					first.bare = (first.bare ?? 0) + (win.winWithoutMult ?? win.win);
				}
				if (first.multiplier !== (win.multiplier ?? 1)) first.multiplier = 1;
				placed.push({ index, cells, multiplier: 1, x: 0, y: -9999, shownAt: Infinity, flyAt: Infinity, hitAt: Infinity, path: pathOf(win, cells), firedAt: Infinity });
				return;
			}
			// first the lower edges, then the upper ones
			const edge = SYMBOL_HEIGHT / 2 - (PLATE.h / 2) * U;
			const tries = [1, -1].flatMap((side) => spots.map((s) => ({ x: snap(s.x), y: snap(s.y + side * edge) })));
			const free = (p: { x: number; y: number }) => !placed.some((q) => Math.abs(q.x - p.x) < w && Math.abs(q.y - p.y) < h);
			const spot = tries.find(free) ?? tries[0];
			placed.push({ index, cells, win: win.win, bare: win.winWithoutMult ?? win.win, multiplier: win.multiplier ?? 1, ...spot, shownAt: Infinity, flyAt: Infinity, hitAt: Infinity, path: pathOf(win, cells), firedAt: Infinity });
			said.set(win.symbol, placed[placed.length - 1]);
		});
		return placed;
	};

	/** the bar's WIN field in this container's units */
	const target = () => {
		const main = context.stateLayoutDerived.mainLayout();
		const canvas = context.stateLayoutDerived.canvasSizes();
		const board = context.stateGameDerived.boardLayout();
		const x = (canvas.width / 2 - main.x) / main.scale + main.width * main.anchor;
		const y = ((barFootprint.top > 0 ? barFootprint.top : canvas.height * 0.92) - main.y) / main.scale + main.height * main.anchor;
		return { x: (x - board.x) / board.scale + board.pivot.x, y: (y - board.y) / board.scale + board.pivot.y };
	};

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins, total, replay }) => {
			const mine = ++generation;
			const turbo = stateBet.isTurbo;
			const gone = () => mine !== generation;
			const next = build(wins);
			if (!next.length) return;
			capTotal = undefined;
			groups = next;
			context.eventEmitter.broadcast({ type: 'boardShow' });
			startClock();

			// a cell on two lines plays once: starting it again would leave the round waiting on the first
			const played = new Set<string>();
			const lit: Cell[] = [];
			const beat = musicClock.beatMs();
			perDot = beat / (turbo ? 8 : 4) / COLUMN;
			const gap = gapFor(groups.length, turbo) * beat;
			/** the run-in, from off the board to the first reel */
			const runIn = (artX(0) - groups[0].path[0].x) * perDot;
			const first = replay ? performance.now() + runIn : musicClock.next(runIn, turbo ? 4 : 2);
			// every cue is handed over now, to be heard on its own moment: a timer would be a frame late
			const say = (at: number, name: SfxName, volume: number, rate = 1) => {
				if (!replay) context.eventEmitter.broadcast({ type: 'soundCue', name, volume, rate, delay: delayTo(at), act: true });
			};
			const onBeat = (at: number) => {
				const b = musicClock.beatsAt(at);
				return b !== null && Math.abs(b - Math.round(b)) < 0.06;
			};
			/** the plate the bolts leave from; the idle replay shows the finished amounts */
			const gun = replay ? null : mechSpot.at;
			let bolts = 0;
			const ticks = new Map<number, number>();
			const kinds = new Set<string>();
			// every arrival of every round, in time order
			const beats = groups.flatMap((group, i) => {
				const from = first + i * gap - runIn;
				const arrive = (x: number) => from + (x - group.path[0].x) * perDot;
				const cells = [...group.cells].sort((a, b) => a.reel - b.reel);
				say(from, 'line_fly', 0.5, musicClock.stepRate(i % 4));
				cells.forEach((cell, n) => {
					const at = arrive(artX(cell.reel));
					// two at once are a chord, more are noise
					const slot = Math.round(at / 12);
					const together = ticks.get(slot) ?? 0;
					ticks.set(slot, together + 1);
					if (together < 2) say(at, 'line_hit', (0.62 - 0.2 * together) * (onBeat(at) ? 1.25 : 0.9), musicClock.stepRate(n + (i % 3)));
					// and what the symbol does, once for each kind, three kinds at most
					const raw = context.stateGame.board[cell.reel]?.reelState.symbols[cell.row]?.rawSymbol;
					const art = raw ? artNameOf(raw) : '';
					if (kinds.has(art) || kinds.size >= (turbo ? 1 : 3)) return;
					const cues = winCues(art);
					if (cues.length) kinds.add(art);
					for (const cue of cues) say(at + (cue.beats * beat) / (turbo ? 2 : 1), cue.name, cue.volume, cue.rate);
				});
				const shown = arrive(group.path[group.path.length - 1].x) + beat / (turbo ? 8 : 4);
				if (group.win !== undefined) say(shown, 'plate_pop', groups.length > 4 ? 0.4 : 0.6, musicClock.stepRate(i % 5));
				const bolt: { at: number; run: () => void }[] = [];
				if (gun && group.win !== undefined && group.bare !== undefined && group.bare < group.win) {
					// an eighth after the amount is up, on the grid of its own group (Turbo a sixteenth)
					const hit = shown + beat / (turbo ? 4 : 2);
					const away = hit - boltMs(turbo);
					if (bolts++ < 4) {
						say(away, 'mult_shot', 0.5, musicClock.stepRate(bolts));
						say(hit, 'mult_hit', bolts > 2 ? 0.5 : 0.75, musicClock.stepRate(bolts));
					}
					bolt.push({ at: shown + 1, run: () => ((group.from = gun), context.eventEmitter.broadcast({ type: 'mechShoot', delay: delayTo(away) })) });
					bolt.push({ at: hit, run: () => context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.2 }) });
					group.hitAt = hit;
				}
				return [
					...bolt,
					{ at: from, run: () => (group.firedAt = from) },
					...cells.map((cell) => ({ at: arrive(artX(cell.reel)), run: () => {
						const key = `${cell.reel},${cell.row}`;
						if (played.has(key)) return;
						played.add(key);
						lit.push(cell);
						context.eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: [cell], lit: [...lit] });
					} })),
					{ at: shown, run: () => (group.shownAt = shown) },
				];
			}).sort((a, b) => a.at - b.at);
			for (const step of beats) {
				await until(step.at);
				if (gone()) return;
				step.run();
			}
			if (total !== undefined) capTotal = total;
			const hold = (turbo ? 160 : 200) + turboPick(REF_TIMING.lines.hold) * 1000;
			if (replay || total !== undefined) {
				await until(performance.now() + hold);
				return;
			}
			// the amounts reach the bar on a beat
			const fly = turbo ? FLY.turbo : FLY.normal;
			const apart = turbo ? 25 : 60;
			const travel = fly + (groups.length - 1) * apart;
			const home = musicClock.next(hold + travel, turbo ? 2 : 1);
			groups.forEach((g, i) => (g.flyAt = home - travel + i * apart));
			say(home, 'line_win', 0.75);
			await until(home);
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

	const boltMs = (turbo: boolean) => (turbo ? 90 : 150);
	/** the robot's multiplier on its way to the amounts: a core bolt with a tail, and eight hot dots where it lands */
	const drawBolts = (g: PixiGraphics) => {
		g.clear();
		for (const group of groups) {
			if (!group.from || group.hitAt === Infinity) continue;
			const ms = boltMs(stateBet.isTurbo);
			const u = (now - group.hitAt) / ms + 1;
			if (u < 0) continue;
			if (u < 1) {
				const a = { x: group.from.x / U, y: group.from.y / U };
				const b = { x: group.x / U, y: group.y / U };
				const bow = Math.min(16, Math.abs(b.x - a.x) * 0.16);
				const at = (v: number) => ({ x: a.x + (b.x - a.x) * v, y: a.y + (b.y - a.y) * v - 4 * v * (1 - v) * bow });
				for (let i = 9; i >= 0; i--) {
					const v = u * u - i * 0.035;
					if (v < 0) continue;
					const p = at(v);
					const r = i === 0 ? 4 : i < 3 ? 3 : i < 6 ? 2 : 1;
					g.rect(Math.round(p.x - r) * U, Math.round(p.y - r) * U, 2 * r * U, 2 * r * U).fill(i < 2 ? 0xff94d4 : i < 6 ? 0xd0389c : 0x6a1a5c);
				}
				const p = at(u * u);
				g.rect(Math.round(p.x - 2) * U, Math.round(p.y - 2) * U, 4 * U, 4 * U).fill(0xfdfdfd);
			} else if (now - group.hitAt < 260) {
				const v = (now - group.hitAt) / 260;
				for (let i = 0; i < 12; i++) {
					const turn = (i / 12) * Math.PI * 2 + 0.3;
					const far = (18 + ((i * 5) % 4) * 7) * (1 - (1 - v) ** 2);
					g.rect(Math.round(group.x / U + Math.cos(turn) * (16 + far)) * U, Math.round(group.y / U + Math.sin(turn) * (4 + far * 0.8) + 10 * v * v) * U, (v < 0.5 ? 2 : 1) * U, (v < 0.5 ? 2 : 1) * U).fill(v < 0.3 ? 0xfdfdfd : v < 0.65 ? 0xff94d4 : 0xd0389c);
				}
			}
		}
	};
	/** the amount a plate says now, the jump it makes as it is multiplied, and whether the xN is on it */
	const KNOCK = [1.5, 1.34, 1.16, 1.06, 0.96, 1];
	const said = (g: Group) => {
		if (g.hitAt === Infinity) return { amount: g.win!, scale: 1, tag: g.multiplier > 1, hot: false };
		const age = now - g.hitAt;
		if (age < 0) return { amount: g.bare!, scale: 1, tag: false, hot: false };
		return { amount: g.win!, scale: KNOCK[Math.min(KNOCK.length - 1, Math.floor(age / 34))], tag: g.multiplier > 1, hot: age < 68 };
	};

	/** the rounds in the air, and the thin line each leaves for a moment */
	const drawRounds = (g: PixiGraphics) => {
		g.clear();
		for (const group of groups) {
			const age = now - group.firedAt;
			if (!(age >= 0)) continue;
			const start = group.path[0].x;
			const end = group.path[group.path.length - 1].x;
			const head = Math.min(end, Math.round(start + age / perDot));
			const home = age - (end - start) * perDot;
			if (home > TRAIL_MS) continue;
			// behind it: one dot in two, thinning out in three steps
			const alpha = home < 0 ? 0.8 : [0.8, 0.5, 0.25][Math.min(2, Math.floor((home / TRAIL_MS) * 3))];
			// one path and one fill for each of the two inks; level dots side by side are one rectangle
			for (const fresh of [false, true]) {
				const [from, to] = home >= 0 ? (fresh ? [0, 0] : [start, head]) : fresh ? [Math.max(start, head - 43), head] : [start, head - 43];
				let any = false;
				for (let x = from; x < to; x++) {
					if (!fresh && x % 4 >= 2) continue;
					const y = heightAt(group.path, x);
					const before = x > start ? heightAt(group.path, x - 1) : y;
					let wide = 1;
					if (y === before) while (x + wide < to && (fresh || (x + wide) % 4 < 2) && heightAt(group.path, x + wide) === y) wide++;
					g.rect(x * U, Math.min(y, before) * U, wide * U, (Math.abs(y - before) || 1) * U);
					any = true;
					x += wide - 1;
				}
				if (any) g.fill({ color: fresh ? light.band : light.hi, alpha: fresh ? 1 : alpha });
			}
			if (home < 0) {
				const y = heightAt(group.path, head);
				g.rect((head - 8) * U, (heightAt(group.path, head - 8) - 1) * U, 5 * U, 3 * U).fill(light.band);
				g.rect((head - 4) * U, (y - 1) * U, 5 * U, 3 * U).fill(0xfdfdfd);
				g.rect((head + 1) * U, y * U, 2 * U, U).fill(light.hi);
			}
			// hot dots thrown off the weld: each falls away and cools from white to amber to red
			for (let i = 0; i < 64; i++) {
				const x = start + 10 + i * 5;
				if (x > end) break;
				const old = age - (x - start) * perDot;
				if (old < 0 || old > 320) continue;
				const u = old / 320;
				const side = ((i * 7) % 5) - 2;
				const fall = -9 * u + 26 * u * u;
				g.rect((x - 3 + Math.round(side * 5 * u)) * U, (heightAt(group.path, x) + Math.round(fall * (0.6 + ((i * 3) % 4) * 0.2))) * U, U, u < 0.5 ? 2 * U : U).fill(u < 0.25 ? 0xfdfdfd : u < 0.6 ? 0xfcad13 : 0xc92f2f);
			}
		}
	};

	const at = (g: Group) => {
		const age = now - g.shownAt;
		if (age < 0 || g.win === undefined) return null;
		const rise = POP[Math.min(POP.length - 1, Math.floor(age / 40))] * U;
		const u = Math.min(1, Math.max(0, (now - g.flyAt) / (stateBet.isTurbo ? FLY.turbo : FLY.normal)));
		if (u >= 1) return null;
		const to = u > 0 ? target() : g;
		const e = u * u;
		return { x: snap(g.x + (to.x - g.x) * e), y: snap(g.y - rise + (to.y - g.y) * e) };
	};
	const light = $derived(CREW_LIGHT[heroPick.hero]);
	const style = (size: number) => ({
		fontFamily: DISPLAY_FONT,
		fontWeight: DISPLAY_FONT_WEIGHT,
		fontSize: size * U,
		fill: 0xfcad13,
		stroke: { color: 0x240a0c, width: 2 * U, join: 'miter' as const },
	});
	let widths = $state<Record<number, number>>({});
	const fit = (width: number | undefined, room: number) => (width && width > room ? room / width : 1);
</script>

{#snippet plate(size: { w: number; h: number }, edge: number)}
	<!-- a stepped-corner pixel plate: ink, a one-px edge in the pilot's light, night inside -->
	<Graphics
		draw={(g) => {
			const { w, h } = size;
			const box = (inset: number, color: number) => {
				g.rect((-w / 2 + inset + 2) * U, (-h / 2 + inset) * U, (w - 2 * inset - 4) * U, (h - 2 * inset) * U).fill(color);
				g.rect((-w / 2 + inset) * U, (-h / 2 + inset + 2) * U, (w - 2 * inset) * U, (h - 2 * inset - 4) * U).fill(color);
			};
			g.clear();
			box(0, 0x240a0c);
			box(1, edge);
			box(2, 0x1f2530);
		}}
	/>
{/snippet}

{#if groups.length}
	<BoardContainer>
		<Container zIndex={20}>
			<Graphics draw={drawRounds} />
			{#each groups as group (group.index)}
				{@const place = at(group)}
				{#if place}
					{@const word = said(group)}
					<Container x={place.x} y={place.y} zIndex={20 + group.index}>
						<Container scale={word.scale}>
							{@render plate(PLATE, word.hot ? 0xfdfdfd : light.band)}
							<Container scale={fit(widths[group.index], (PLATE.w - 8) * U)}>
								<Text anchor={0.5} text={bookEventAmountToCurrencyString(word.amount)} style={style(11)} onresize={({ width }) => (widths[group.index] = width)} />
							</Container>
						</Container>
						{#if word.tag}
							<!-- the mech's multiplier on this line, a small tag on the plate's shoulder -->
							<Container x={-(PLATE.w / 2 - 6) * U} y={-(PLATE.h / 2 + 3) * U}>
								{@render plate({ w: 12 + 6 * `${group.multiplier}`.length, h: 13 }, 0xd0389c)}
								<Text anchor={0.5} text={`x${group.multiplier}`} style={{ ...style(8), fill: 0xffffff }} />
							</Container>
						{/if}
					</Container>
				{/if}
			{/each}
			<Graphics draw={drawBolts} zIndex={80} />
			{#if capTotal !== undefined}
				<Container x={BOARD_SIZES.width / 2} y={BOARD_SIZES.height / 2} zIndex={90}>
					{@render plate(TOTAL, 0xfcad13)}
					<Container scale={fit(widths[-1], (TOTAL.w - 10) * U)}>
						<Text anchor={0.5} text={bookEventAmountToCurrencyString(capTotal)} style={style(20)} onresize={({ width }) => (widths[-1] = width)} />
					</Container>
				</Container>
			{/if}
		</Container>
	</BoardContainer>
{/if}
