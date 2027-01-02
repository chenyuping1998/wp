<script lang="ts" module>
	import type { WinPhrase } from '../game/winPhrase';

	export type EmitterEventWinLines =
		| {
				type: 'winLinesShow';
				wins: WinLineData[];
				replay?: boolean;
				/** a capped board: lines carry no amounts and this one total is said instead */
				total?: number;
				/** when everything happens (game/winPhrase.ts); a replay makes its own, without a stroke */
				phrase?: WinPhrase;
				/** the total flies to the WIN field at the end (not when the board number is about to count it) */
				bank?: boolean;
		  }
		| { type: 'winLinesHide' }
		| { type: 'winLinesClear' };

	export type WinLineData = {
		lineIndex: number;
		/** the paying symbol: lines of one symbol show together */
		symbol: string;
		positions: { reel: number; row: number }[];
		symbolCount: number;
		/** book units (100 = 1x bet), already multiplied */
		win?: number;
		winWithoutMult?: number;
		/** the expanded reels' multipliers inside the run, added (1 when none) */
		multiplier?: number;
	};
</script>

<script lang="ts">
	/**
	 * The win lines (12-25, 使用者：「得分的線演繹要再精緻一點…來做出符合這款的演繹」): the knight cuts the treasure open.
	 *
	 * On the music's grid (game/winPhrase.ts): he strikes, the crescent leaves his blade, swings round the left end of the
	 * board (game/lineFlight.ts) and takes the cells one by one. It cuts the board from symbol to symbol, white-hot, then a
	 * fine inlay of gold, and knocks coins and stones out of every symbol; they leap along the line and come down on the
	 * amount's plate as it is stamped (game/lineLoot.ts). A light runs down the line and the total leaves for the WIN
	 * field, coins after it. In the free games the blade is the boss's staff, violet. The drawings: fx/line/line_cut
	 * (design/build_line_cut.py), one for every frame and heading; CelLayer puts them up, no component per piece.
	 *
	 * What several lines share is drawn once, every line is drawn (Stake on Deadwood Express, 2026-10-04: "When multiple
	 * paylines cross each other, only one winning payline is visually displayed"), and the plates lie on the seam under the
	 * symbols: an amount a line for one or two lines, from three on one a symbol.
	 */
	import type { Container as PixiContainer } from 'pixi.js';
	import { Container, getContextApp, getContextParent } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import BoardContainer from './BoardContainer.svelte';
	import CelSheet from './CelSheet.svelte';
	import ParentRef from './ParentRef.svelte';
	import PixelText from './PixelText.svelte';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, SYMBOL_WIDTH, REEL_PADDING, BOARD_ART_DOT, BOARD_DIMENSIONS } from '../game/constants';
	import { GOLD_LIGHT } from '../game/palette';
	import { dotsWide } from '../game/pixelText';
	import { isTurbo } from '../game/timeScale';
	import { musicClock, until } from '../game/musicClock';
	import { lineGroups, planWinPhrase } from '../game/winPhrase';
	import { burstsWith, comeIn, crescentAt, throwFrom, WAKE_MS, type Burst, type CrescentCel, type Flight, type Point } from '../game/lineFlight';
	import { cappedTag, cutCel, cutsOf, drainMs, heapOf, lootAt, lootCel, lootOf, tagsOf, TAG, type Cut, type PaidLine, type Piece, type Tag } from '../game/lineLoot';
	import { castStage } from '../game/castStage';
	import { boardThud } from '../game/boardThud.svelte';
	import type { CelLayer } from '../game/celLayer';

	const context = getContext();
	const app = getContextApp();
	const parent = getContextParent().parent;
	const DOT = BOARD_ART_DOT;

	/** a line with its crescent's flight: `hits`, the moments it is on each cell, come from the phrase */
	type ActiveLine = Flight &
		PaidLine & {
			lineIndex: number;
			/** the longest line of its group carries the group's sound: four lines must not stack four */
			leads: boolean;
			multiplier?: number;
		};

	let show = $state(false);
	let lines: ActiveLine[] = [];
	let cuts: Cut[] = [];
	let loot: Piece[] = [];
	let bursts: Burst[] = [];
	let tags = $state.raw<Tag[]>([]);
	/** the capped board's one plate is twice the size */
	let size = $state(1);
	/** the lines of the showing before this one, on their way out */
	let going: { cuts: Cut[]; at: number } | undefined;
	/** when this showing's own lines begin to go (the idle replay's do, at its end) */
	let drain = $state<number>();
	/** whose blade it is: K the knight's, B the boss's */
	let tone = 'K';
	let bank = $state.raw<{ from: Point; to: Point; at: number; ms: number; amount: number }>();
	/** when the total set out: the heaps on the plates go down to a coin as theirs follow it */
	let gone = Infinity;
	/** the presentation's clock: one frame of the display each */
	let clock = $state(0);
	let tickRaf = 0;

	/** the drawings under the figures of the plates, and the loot over them */
	let under: CelLayer | undefined;
	let over: CelLayer | undefined;
	/** the lines' own container (BoardContainer's), to bring the figure's hand into board coordinates */
	let linesNode: PixiContainer | undefined;

	// ── the amounts ───────────────────────────────────────────────────────────

	/** a very long amount is drawn smaller, not over its neighbours */
	const WIDEST = 66 * DOT;
	const money = (amount: number) => bookEventAmountToCurrencyString(amount);
	const textWidth = (amount: number) => Math.min(WIDEST, dotsWide(money(amount)) * DOT);

	/** the plate is stamped: it falls on its moment, squashes, and rests; at the end it folds away */
	const TAG_IN = 75;
	const TAG_OUT = 110;
	const plateAt = (tag: Tag, now: number) => {
		if (drain !== undefined && now >= drain) return { x: 1, y: Math.max(0, 1 - (now - drain) / TAG_OUT), alpha: 1 };
		const age = now - tag.stamp;
		if (age < 0) {
			const p = Math.max(0, 1 + age / TAG_IN);
			return { x: 1.7 - 0.7 * p * p, y: 1.7 - 0.7 * p * p, alpha: p };
		}
		const k = age > 420 ? 0 : Math.exp(-age / 85) * Math.cos(age / 36);
		return { x: 1 + 0.17 * k, y: 1 - 0.22 * k, alpha: 1 };
	};
	const shown = (tag: Tag, now: number) => now >= tag.stamp - TAG_IN && !(drain !== undefined && now >= drain + TAG_OUT);

	const bankTotal = (from: Point, amount: number, at: number, ms: number) => {
		const target = app.stateApp.pixiApplication?.stage.getChildByLabel('lk-win-target', true);
		if (!target) return;
		const hud = parent.toLocal(target.getGlobalPosition());
		const b = context.stateGameDerived.boardLayout();
		bank = {
			from,
			to: { x: (hud.x - b.x) / b.scale + b.pivot.x, y: (hud.y - b.y) / b.scale + b.pivot.y },
			at, ms, amount,
		};
		gone = at;
	};
	/** picked up and thrown: slow off the board, fast into the WIN field */
	const bankAt = ({ to, at, ms }: NonNullable<typeof bank>, start: Point, now: number) => {
		const u = (now - at) / ms;
		if (u < 0 || u >= 1) return null;
		const p = u * u * (1.6 - 0.6 * u);
		return { u, p, x: start.x + (to.x - start.x) * p, y: start.y + (to.y - start.y) * p - Math.sin(Math.PI * p) * 46 };
	};

	// ── one frame ─────────────────────────────────────────────────────────────

	const paint = (now: number) => {
		if (!under || !over) return;
		under.start();
		over.start();
		const cut = (item: Cut, out?: number) => {
			const cel = cutCel(item, now, tone, out);
			if (cel) under!.put(`lkCut${cel}`, item.x, item.y);
		};
		for (const item of going?.cuts ?? []) cut(item, going!.at);
		for (const item of cuts) cut(item, drain);
		for (const burst of bursts) {
			const k = Math.floor((now - burst.at) / 33);
			if (k >= 0 && k < 9) under.put(`lkCut${tone}S${Math.floor(burst.x / SYMBOL_WIDTH) % 2}${k}`, burst.x, burst.y);
		}
		// lines that run together show one crescent; the wakes lie under all of them, and are short when many fly abreast
		const flying = [0, 1, 2, 3].map((wake) => {
			const each = new Map<string, CrescentCel>();
			for (const line of lines) {
				const at = crescentAt(line, now - wake * WAKE_MS, wake);
				if (at) each.set(`${at.cel} ${at.flipX} ${at.flipY} ${Math.round(at.x)} ${Math.round(at.y)}`, at);
			}
			return each;
		});
		for (let wake = flying[0].size > 3 ? 1 : 3; wake >= 0; wake--) {
			for (const at of flying[wake].values()) under.put(`lkCut${tone}${at.cel}`, at.x, at.y, at);
		}
		for (const tag of tags) {
			if (!shown(tag, now)) continue;
			const pose = plateAt(tag, now);
			const at = { scaleX: pose.x * size, scaleY: pose.y * size, alpha: pose.alpha, loose: true };
			const y = tag.y - (DOT / 2) * at.scaleY;
			const left = tag.x - tag.half * at.scaleX;
			// (the middle first, a dot too long under either end: no hairline where they meet)
			under.put(`lkCutT${tag.metal}m`, left + (TAG.left - 1) * DOT * at.scaleX, y, { ...at, scaleX: (((2 * tag.half) / DOT - TAG.left - TAG.right + 2) / 4) * at.scaleX });
			under.put(`lkCutT${tag.metal}l`, left, y, at);
			under.put(`lkCutT${tag.metal}r`, left + (2 * tag.half - TAG.right * DOT) * at.scaleX, y, at);
			const heap = Math.min(heapOf(tag, loot, now), Math.max(1, 3 - Math.floor((now - gone) / 60)));
			if (heap && pose.y > 0.6) over.put(`lkCutP${tag.metal}${heap}`, tag.heap.x, tag.heap.y + 6.5 * DOT * size, { scaleX: size, scaleY: size });
		}
		for (const piece of loot) {
			const at = lootAt(piece, now);
			if (at) over.put(`lkCut${lootCel(piece, now)}`, at.x, at.y);
		}
		if (bank) {
			// a few coins go along with the total
			for (const [n, tag] of tags.entries()) {
				for (let k = tags.length > 2 ? 2 : 4; k > 0; k--) {
					const at = bankAt(bank, tag.heap, now - k * 42 - n * 20);
					if (at) over.put(`lkCut${tag.metal}${(Math.floor(now / 40) + k * 3) % 8}`, at.x, at.y + (k % 2 ? 9 : -7));
				}
			}
		}
		under.finish();
		over.finish();
	};
	const wipe = () => {
		for (const layer of [under, over]) {
			layer?.start();
			layer?.finish();
		}
	};

	// Symbol centre X: same formula as getSymbolX in utils.ts
	const symbolCenterX = (reel: number) => SYMBOL_WIDTH * (reel + REEL_PADDING);
	// Payline rows (0..4) map to padded array indices (1..5)
	const symbolCenterY = (row: number) => (row - 0.5) * SYMBOL_SIZE;

	// ── the symbols wake as they are hit ──────────────────────────────────────
	// A position may sit on several winning lines; animating the same one twice
	// re-assigns symbolState='win' without retriggering the effect and the game
	// would hang waiting for a completion that never fires. Dedupe per volley.
	let animatedKeys = new Set<string>();
	/** the cells' wins under way: the next event waits until the last symbol is back on its card */
	let playing: Promise<unknown>[] = [];
	let paid = false;
	const posKey = (p: { reel: number; row: number }) => `${p.reel},${p.row}`;

	// Bumped by every show, hide and clear. winLinesShow awaits the whole volley
	// before running its safety-net animation, so without this that trailing call
	// still fires after the volley has been cancelled — and since the idle replay
	// can be interrupted mid-volley by the player spinning, it would scatter win
	// animations across a board that is already spinning again.
	let showGeneration = 0;

	const animatePositions = (positions: { reel: number; row: number }[]) => {
		const fresh = positions.filter((position) => {
			const key = posKey(position);
			if (position.row < 1 || position.row > BOARD_DIMENSIONS.y || animatedKeys.has(key)) return false;
			animatedKeys.add(key);
			return true;
		});
		if (fresh.length === 0) return;
		context.stateGame.winningCells = [...context.stateGame.winningCells, ...fresh];
		if (paid) context.stateGame.paidLineFxCells = [...context.stateGame.paidLineFxCells, ...fresh];
		playing.push(context.eventEmitter.broadcastAsync({ type: 'boardWithAnimateSymbols', symbolPositions: fresh, preserveFocus: true }));
	};

	/** the sounds are handed to the audio clock this long before their moment, to start on it exactly */
	const AHEAD_MS = 34;
	/** cells of each line already hit / already heard, amounts already dropped, coins already heard */
	let hitCells: number[] = [];
	let heardCells: number[] = [];
	let stamped = new Set<number>();
	let rung = new Set<number>();
	let clinks: { at: number; step: number; volume: number }[] = [];
	/** everything whose moment has come by `now` (every display frame, and after each wait of the show below) */
	const drive = (now: number) => {
		lines.forEach((line, n) => {
			if (line.leads) {
				while (heardCells[n] < line.hits.length && now >= line.hits[heardCells[n]] - AHEAD_MS) {
					const i = heardCells[n]++;
					// each cell a step up the music's scale, a later group two steps higher; the idle replay stays quiet
					context.eventEmitter.broadcast({ type: 'soundCue', name: 'line_hit', volume: paid ? 0.62 : 0.16, rate: musicClock.step(Math.min(9, i + line.group * 2)), fit: true, at: line.hits[i], dip: paid ? 0.12 : undefined });
				}
				if (paid && !rung.has(line.group) && now >= line.stamp - AHEAD_MS) {
					rung.add(line.group);
					context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_winlevel_small', at: line.stamp });
				}
			}
			const from = hitCells[n];
			while (hitCells[n] < line.hits.length && now >= line.hits[hitCells[n]]) hitCells[n]++;
			if (hitCells[n] > from) {
				bursts = burstsWith(bursts, line.points.slice(from, hitCells[n]).map((point, i) => ({ ...point, at: line.hits[from + i] })), now);
				animatePositions(line.positions.slice(0, hitCells[n]));
			}
			if (now >= line.stamp && !stamped.has(line.group)) {
				stamped.add(line.group);
				if (paid) boardThud.hit('stamp');
			}
		});
		while (clinks.length && now >= clinks[0].at - AHEAD_MS) {
			const { at, step, volume } = clinks.shift()!;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'coin_hop', volume, rate: musicClock.step(step), fit: true, at });
		}
	};
	/** the coins as they are heard: a tick where they touch down on the way, a run up the scale as they land on the plate */
	const clinksOf = (pieces: readonly Piece[]) => {
		const heard: typeof clinks = [];
		const add = (at: number, step: number, volume: number) => {
			if (!heard.some((other) => Math.abs(other.at - at) < 48)) heard.push({ at, step, volume });
		};
		for (const piece of pieces) if (piece.at.length > 2) add(piece.at[1], 2, 0.3);
		const landings = pieces.map((piece) => piece.at[piece.at.length - 1]).sort((a, b) => a - b);
		landings.forEach((at, i) => add(at, Math.min(8, 3 + i), 0.42));
		return heard.sort((a, b) => a.at - b.at);
	};

	const startTicker = () => {
		cancelAnimationFrame(tickRaf);
		const step = (now: number) => {
			if (!show) return;
			clock = now;
			drive(now);
			paint(now);
			tickRaf = requestAnimationFrame(step);
		};
		tickRaf = requestAnimationFrame(step);
	};
	const clear = () => {
		paid = false;
		context.stateGame.paidLineFxCells = [];
		showGeneration += 1;
		if (show) context.stateGame.winningCells = [];
		bank = undefined;
		show = false;
		going = undefined;
		drain = undefined;
		lines = [];
		cuts = [];
		loot = [];
		tags = [];
		bursts = [];
		clinks = [];
		// (see stateGame.debugWinLineCount)
		context.stateGame.debugWinLineCount = 0;
		cancelAnimationFrame(tickRaf);
		wipe();
	};

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins, total, replay, phrase, bank: banks = true }) => {
			const generation = ++showGeneration;
			paid = !replay;
			context.stateGame.paidLineFxCells = [];
			context.stateGame.winningCells = [];
			animatedKeys = new Set();
			playing = [];
			bursts = [];
			stamped = new Set();
			rung = new Set();
			bank = undefined;
			gone = Infinity;

			// all lines of one symbol run together, left to right; a second symbol's follow a beat later
			const { order, cells } = lineGroups(wins);
			const drawn = wins
				.map((win) => ({ win, positions: [...win.positions].sort((a, b) => a.reel - b.reel) }))
				.filter(({ positions }) => positions.length > 1);
			if (drawn.length === 0) return;
			const plan = phrase && phrase.groups.length === order.length ? phrase : planWinPhrase({ cells, turbo: isTurbo() });
			const built = drawn.map(({ win, positions }): ActiveLine => {
				const group = order.indexOf(win.symbol);
				const { hits, stamp } = plan.groups[group];
				const line: ActiveLine = {
					lineIndex: win.lineIndex,
					symbol: win.symbol,
					points: positions.map((p) => ({ x: symbolCenterX(p.reel), y: symbolCenterY(p.row) })),
					positions,
					group,
					// (a line shorter than its group's longest keeps the group's step)
					hits: hits.slice(0, positions.length),
					stamp,
					leads: drawn.findIndex((item) => item.win.symbol === win.symbol && item.positions.length === cells[group]) === drawn.findIndex((item) => item.win === win),
					win: win.win,
					multiplier: win.multiplier,
				};
				return { ...line, way: comeIn(line) };
			});

			tone = (castStage.current?.who ?? (context.stateGame.gameType === 'freegame' ? 'rival' : 'driver')) === 'rival' ? 'B' : 'K';
			// the lines still up from the showing before drain away while the blade is on its way
			going = show && cuts.length ? { cuts, at: Math.min(performance.now(), drain ?? Infinity) } : undefined;
			drain = undefined;
			size = total === undefined ? 1 : 2;
			tags = total === undefined ? tagsOf(built, textWidth) : [cappedTag(total, plan.end, textWidth)];
			cuts = cutsOf(built);
			loot = lootOf(built, tags, { beat: plan.beat, quiet: replay });
			clinks = paid ? clinksOf(loot) : [];
			hitCells = built.map(() => 0);
			heardCells = built.map(() => 0);
			lines = built;
			clock = performance.now();
			show = true;
			context.stateGame.debugWinLineCount = lines.length;
			context.eventEmitter.broadcast({ type: 'boardShow' });
			startTicker();

			if (plan.cut !== undefined) {
				// the figure's stroke: the first symbol's crescents leave the blade on it
				await until(plan.cut);
				if (generation !== showGeneration) return;
				const hand = castStage.current?.hand();
				const now = performance.now();
				if (hand && linesNode && now < plan.groups[0].hits[0] - 60) {
					const from = linesNode.toLocal(hand);
					lines = lines.map((line) => (line.group === 0 ? { ...line, way: throwFrom(from, line, Math.min(now, Math.max(plan.cut!, now - 20)), SYMBOL_SIZE) } : line));
					context.eventEmitter.broadcast({ type: 'soundCue', name: 'sword_draw', volume: 0.35, rate: 1.2 });
				}
			}
			await until(plan.end);
			if (generation !== showGeneration) return;
			// a hidden tab draws no frames: whatever it missed has happened by now
			drive(performance.now());
			animatePositions(wins.flatMap((win) => win.positions));
			// the amounts stand for half a beat (a beat when a multiplier has to be read too), then the total goes to the
			// WIN field and lands there a beat later; the idle replay lets them stand a beat longer
			const leave = plan.end + plan.beat * (built.some((line) => (line.multiplier ?? 1) > 1) ? 1 : 0.5) + (replay ? plan.beat : 0);
			const land = leave + plan.beat;
			await until(leave);
			if (generation !== showGeneration) return;
			const sum = total ?? built.reduce((acc, line) => acc + (line.win ?? 0), 0);
			if (paid && banks && sum > 0) {
				bankTotal(tags[tags.length - 1], sum, leave, land - leave);
				await until(land - AHEAD_MS);
				if (generation !== showGeneration) return;
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'count_tick', volume: 0.55, rate: musicClock.step(5), fit: true, at: land });
			}
			await until(land);
			// (the next round or a win banner can take the board as soon as this returns)
			if (generation === showGeneration) await Promise.all(playing);

			// cancelled while the volley ran — do not touch the board
			if (generation !== showGeneration) return;

			if (replay) {
				drain = performance.now();
				await until(drain + drainMs(Math.max(...cells) - 1));
				if (generation !== showGeneration) return;
			}
			bank = undefined;
			context.stateGame.winningCells = [];
			context.stateGame.paidLineFxCells = [];
		},
		winLinesHide: clear,
		winLinesClear: clear,
	});
</script>

<BoardContainer>
	<ParentRef onref={(node) => (linesNode = node)} />
	<CelSheet onlayer={(layer) => (under = layer)} />
	<!-- (the containers keep what comes later in its place between the two sheets) -->
	<Container label="lk-win-amounts">
		{#if show}
			{#each tags as tag (`${tag.group} ${tag.x} ${tag.y} ${tag.stamp}`)}
				{#if shown(tag, clock)}
					{@const pose = plateAt(tag, clock)}
					<Container x={tag.x} y={tag.y} scale={{ x: pose.x * size, y: pose.y * size }} alpha={pose.alpha}>
						<PixelText text={money(tag.amount)} dot={DOT} x={-tag.half + TAG.text * DOT} anchor={0} maxWidth={WIDEST} />
					</Container>
				{/if}
			{/each}
		{/if}
	</Container>
	<CelSheet onlayer={(layer) => (over = layer)} />
	<Container label="lk-win-bank">
		{#if show && bank}
			{@const at = bankAt(bank, bank.from, clock)}
			{#if at}
				<Container
					x={Math.round(at.x / DOT) * DOT}
					y={Math.round(at.y / DOT) * DOT}
					scale={1 + 0.35 * Math.sin(Math.PI * Math.min(1, at.u * 1.6)) - 0.25 * at.p}
					alpha={Math.min(1, (1 - at.p) * 6)}
				>
					<PixelText text={money(bank.amount)} dot={DOT} maxWidth={WIDEST} fill={GOLD_LIGHT} edge />
				</Container>
			{/if}
		{/if}
	</Container>
</BoardContainer>
