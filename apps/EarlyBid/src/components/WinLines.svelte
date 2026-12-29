<script lang="ts" module>
	export type WinLineData = { lineIndex: number; positions: { reel: number; row: number }[]; win: number };
	export type EmitterEventWinLines =
		| {
				type: 'winLinesShow';
				wins: WinLineData[];
				total: number;
				/** a price is on the table: how much the lines have come to so far */
				onpaid?: (sum: number, count: number) => void;
		  }
		| { type: 'winLinesHide' };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { CanvasTextMetrics, TextStyle } from 'pixi.js';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import config from '../game/config';
	import { BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { showPace } from '../game/showClock';
	import { noteShown } from '../game/tableCheck';
	import {
		birdX, cellCentre, cellId, launchGap, LEAVE, lineY, MAX_TAGS, passOf, RIBBONS, SPEED, timeAtX, volleyLength, winLines, type Point, type WinLine,
	} from '../game/winLines.svelte';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import GoldText from './GoldText.svelte';
	import WinFlecks from './WinFlecks.svelte';

	/**
	 * What lies over the paying pictures: the swallows, the feathers they shake loose, and the prices. The clock of the whole
	 * volley runs here (game/winLines.svelte.ts has the story and the numbers).
	 */
	const context = getContext();

	/** the painted ticket as it lies on the board, units: the canvas, the card on it, the eyelet it is pinned by (from the card's
	 * middle), the empty paper below the eyelet (design/slots/slots.py has the texture's numbers) */
	const TAG = { w: 122, h: 100, bodyW: 116, bodyH: 65, eyelet: -24, textY: 7, font: 32, room: 98, /** canvas middle above the card's */ dy: -15.5 };
	/** two tickets in one column: the lower one's cord must not cross the upper one's figure */
	const TAG_PITCH = 88;
	const PLAQUE = { w: 232, h: 243, anchorY: 390 / 669, font: 50, room: 174 };
	/** the box the sum keeps clear of paying cells, and how near its middle may come to the board's top (the feathers) */
	const SUM_BOX = { w: 226, h: 114, top: 128 };

	/** a figure's height, x its font size, and the least of it a price may show on the screen, px */
	const FIGURE = 0.7;
	const READABLE = 4.4;
	/** every ticket's figures can be read at the size the board has now (a long price is shrunk to the ticket's width) */
	const ticketsReadable = (wins: WinLineData[]) => {
		const style = new TextStyle({ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: TAG.font, letterSpacing: 1 });
		const widest = Math.max(...wins.map((win) => CanvasTextMetrics.measureText(bookEventAmountToCurrencyString(win.win), style).width));
		const unit = context.stateGameDerived.boardLayout().scale * context.stateLayoutDerived.mainLayout().scale;
		return FIGURE * TAG.font * Math.min(1, TAG.room / widest) * unit >= READABLE;
	};

	let raf = 0;
	let generation = 0;
	const clear = () => {
		cancelAnimationFrame(raf);
		Object.assign(winLines, { lines: [], total_ms: 0, passes: {}, at: 0 });
	};
	onDestroy(clear);
	$effect(() => {
		context.stateGame.debugWinLineCount = winLines.lines.length;
	});

	const lineRows = (lineIndex: number) => (config.paylines as Readonly<Record<string, readonly number[]>>)[String(lineIndex)];

	const isWild = (cell: { reel: number; row: number }) => context.stateGame.board[cell.reel]?.reelState.symbols[cell.row]?.rawSymbol.name === 'W';

	/** how far a ticket may hang from its line, units */
	const HANG = [0, 22, 44, 66, 88, 110, 176, 198, 264].flatMap((off) => (off ? [off, -off] : [0]));
	/**
	 * Every line's price hangs on the line, past its last paying picture. All of them are placed together: over the fewest
	 * paying cells (WILD the last to be covered), clear of one another, near the line, the first free reel before the next.
	 * A line of five has no free reel: its ticket keeps to the edge between two cells of the last one.
	 */
	const hang = (paying: { reel: number; row: number }[], lines: { ys: number[]; last: { reel: number; row: number } }[]) => {
		const covers = (x: number, y: number) =>
			paying.reduce((sum, cell) => {
				const at = cellCentre(cell.reel, cell.row);
				const wide = Math.max(0, Math.min(x + TAG.bodyW / 2, at.x + 48) - Math.max(x - TAG.bodyW / 2, at.x - 48));
				const high = Math.max(0, Math.min(y + TAG.bodyH / 2, at.y + 48) - Math.max(y - TAG.bodyH / 2, at.y - 48));
				return sum + ((wide * high) / 9216) * (isWild(cell) ? 6 : 3);
			}, 0);
		const low = TAG.bodyH / 2 + 4;
		const high = BOARD_SIZES.height - TAG.bodyH / 2 - 2;
		const places = lines.map(({ ys, last }) => {
			const reels = ys.map((_, reel) => reel).filter((reel) => reel > last.reel);
			const from = reels.length ? reels.map((reel) => ({ reel, y: ys[reel] })) : [{ reel: last.reel, y: SYMBOL_SIZE * (last.row || 1) }];
			return from
				.flatMap(({ reel, y }, step) =>
					HANG.map((off) => {
						const at = { reel, x: getSymbolX(reel), y: Math.max(low, Math.min(high, y + off)) };
						return { ...at, cost: covers(at.x, at.y) + Math.abs(at.y - y) / SYMBOL_SIZE + step * 0.3 };
					}),
				)
				.sort((one, two) => one.cost - two.cost);
		});
		type Place = (typeof places)[number][number];
		let best: { places: Place[]; cost: number } = { places: places.map((of) => of[0]), cost: Infinity };
		const pick = (i: number, taken: Place[], cost: number) => {
			if (cost >= best.cost) return;
			if (i === places.length) return void (best = { places: taken, cost });
			for (const place of places[i]) {
				const crowd = taken.reduce((sum, other) => {
					const short = other.reel === place.reel ? TAG_PITCH - Math.abs(other.y - place.y) : 0;
					return sum + (short > 0 ? short / 8 + (short > 8 ? 20 : 0) : 0); // a price is never put on another price
				}, 0);
				pick(i + 1, [...taken, place], cost + place.cost + crowd);
			}
		};
		pick(0, [], 0);
		return best.places;
	};

	/** where the sum lies: over the fewest paying cells, WILD the last to be covered, near the middle if it is all the same */
	const sumPlace = (paying: { reel: number; row: number }[]): Point => {
		const { w, h } = SUM_BOX;
		let best = { x: BOARD_SIZES.width / 2, y: BOARD_SIZES.height / 2, cost: Infinity };
		for (let y = SUM_BOX.top; y <= BOARD_SIZES.height - h / 2 - 12; y += SYMBOL_SIZE / 4)
			for (let x = w / 2 + 12; x <= BOARD_SIZES.width - w / 2 - 12; x += SYMBOL_SIZE / 4) {
				let cost = Math.hypot(x - BOARD_SIZES.width / 2, y - BOARD_SIZES.height / 2) / 600;
				for (const cell of paying) {
					const at = cellCentre(cell.reel, cell.row);
					const wide = Math.max(0, Math.min(x + w / 2, at.x + 48) - Math.max(x - w / 2, at.x - 48));
					const high = Math.max(0, Math.min(y + h / 2, at.y + 48) - Math.max(y - h / 2, at.y - 48));
					cost += ((wide * high) / 9216) * (isWild(cell) ? 3 : 1);
				}
				if (cost < best.cost) best = { x, y, cost };
			}
		return { x: best.x, y: best.y };
	};

	const finaleOf = (lines: WinLine[]) => Math.max(...lines.map((line) => Math.max(line.paidAt + 60, passOf(line, line.reach) + 400)));

	/** the best line comes last; ribbons one after the other never have the same colour */
	const plan = (wins: WinLineData[]) => {
		const cells = [...new Map(wins.flatMap((win) => win.positions).map((p) => [cellId(p), p])).values()];
		const streaming = wins.length > MAX_TAGS;
		const summed = streaming || !ticketsReadable(wins);
		const gap = launchGap(wins.length);
		const ordered = [...wins].sort((a, b) => a.win - b.win || a.lineIndex - b.lineIndex);
		const drawn = ordered.flatMap((win) => {
			const rows = lineRows(win.lineIndex);
			const last = win.positions.at(-1);
			return rows && last ? [{ win, last, ys: rows.map((row) => SYMBOL_SIZE * (row + 0.5)) }] : [];
		});
		const tickets = summed ? [] : hang(cells, drawn);
		const lines = drawn.map(({ win, last, ys }, i): WinLine => {
			const ticket = tickets[i];
			const plate = ticket ? { x: ticket.x, y: ticket.y } : { x: 0, y: 0 };
			const endX = ticket && ticket.reel > last.reel ? ticket.x : BOARD_SIZES.width - 8;
			const launch = gap * i;
			return {
				lineIndex: win.lineIndex, ribbon: i % RIBBONS, ys, endX, reach: last.reel, launch, win: win.win, plate,
				paidAt: launch + timeAtX(summed ? getSymbolX(last.reel) + SYMBOL_SIZE / 2 : endX),
			};
		});
		const passes: Record<string, number[]> = {};
		for (const line of lines)
			for (const cell of wins.find((win) => win.lineIndex === line.lineIndex)!.positions) (passes[cellId(cell)] ??= []).push(passOf(line, cell.reel));
		Object.values(passes).forEach((list) => list.sort((a, b) => a - b));
		// the last price is hung: all of them hop once more, a wave from the left
		const finale = finaleOf(lines);
		for (const [id, list] of Object.entries(passes)) list.push(finale + 28 * Number(id.split(',')[0]));
		return { cells, lines, passes, streaming, summed };
	};

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins, total, onpaid }) => {
			const own = ++generation;
			cancelAnimationFrame(raf);
			const { cells, lines, passes, streaming, summed } = plan(wins);
			if (!lines.length) return;
			Object.assign(winLines, { lines, passes, streaming, summed, total, totalAt: summed ? sumPlace(cells) : { x: 0, y: 0 }, at: 0, total_ms: volleyLength(lines) });
			if (summed) noteShown('lines', total);
			else lines.forEach((line) => noteShown('line', line.win));

			const pace = showPace();
			const start = performance.now();
			let paid = 0;
			raf = requestAnimationFrame(function tick(now) {
				winLines.at = Math.max(0, now - start) * pace;
				const came = lines.filter((line) => line.paidAt <= winLines.at);
				if (came.length > paid) {
					paid = came.length;
					onpaid?.(came.reduce((sum, line) => sum + line.win, 0), paid);
				}
				raf = requestAnimationFrame(tick);
			});
			await context.eventEmitter.broadcastAsync({
				type: 'boardWithAnimateSymbols',
				symbolPositions: cells.filter((p) => p.row >= 0 && p.row < BOARD_DIMENSIONS.y),
			});
			if (own === generation) cancelAnimationFrame(raf);
		},
		winLinesHide: () => {
			generation += 1;
			clear();
		},
	});

	const clamp = (u: number) => Math.max(0, Math.min(1, u));
	const leaving = $derived(clamp((winLines.at - (winLines.total_ms - 120)) / 110));

	// ── the birds ────────────────────────────────────────────────────────────────────────────────────────────────
	/** drawings of one wing beat, and ms each of them stands */
	const WINGS = 6;
	const WING_MS = 40;
	/** the ring in her feet, on the canvas: it runs along the line and the ribbon starts in it */
	const BIRD_RING = { x: 0.55, y: 0.7 };
	/** the canvas, units (she is 0.78 of it from tail to beak); smaller in a flock */
	const birdSize = $derived(winLines.lines.length >= 9 ? 92 : winLines.streaming ? 108 : 138);
	/** after the price is hung it climbs away to the right */
	const AWAY_MS = 460;
	const bird = (line: WinLine) => {
		const flown = winLines.at - line.launch;
		const arrival = timeAtX(line.endX);
		const away = clamp((flown - arrival) / AWAY_MS);
		const x = flown < arrival ? birdX(flown) : line.endX + (flown - arrival) * SPEED * 0.62;
		const climb = 250 * away ** 1.7;
		const slope = flown < arrival ? (lineY(line.ys, x + 14) - lineY(line.ys, x - 14)) / 28 : -1.1 * Math.min(1, away * 2.2);
		return {
			show: flown > 0 && away < 1,
			key: `swSwallow${1 + (Math.floor((Math.max(0, flown) + line.lineIndex * 53) / WING_MS) % WINGS)}`,
			x,
			y: lineY(line.ys, Math.min(x, line.endX)) - climb,
			rotation: Math.atan(slope) * 0.75,
			alpha: away > 0.6 ? 1 - (away - 0.6) / 0.4 : 1,
		};
	};

	// ── the prices ───────────────────────────────────────────────────────────────────────────────────────────────
	/** a ticket drops onto the ribbon's end, swings on its eyelet and comes to rest; lit while it is news */
	const ticket = (line: WinLine) => {
		const t = winLines.at - line.paidAt + 20;
		if (t <= 0) return null;
		const u = Math.min(1, t / 170);
		const pop = 1 + 2.6 * (u - 1) ** 3 + 1.6 * (u - 1) ** 2;
		return {
			scale: (0.45 + 0.55 * pop) * (1 - 0.35 * leaving),
			swing: 0.34 * Math.exp(-t / 330) * Math.sin((Math.PI * 2 * t) / 340),
			lit: t < 420,
			alpha: Math.min(1, t / 50) * (1 - leaving),
		};
	};

	/** the prices of the lines that have come in: they are added up one by one, no figure in between is shown */
	const sum = $derived.by(() => {
		if (!winLines.summed) return null;
		const came = winLines.lines.filter((line) => line.paidAt <= winLines.at);
		if (!came.length) return null;
		const since = winLines.at - came[0].paidAt;
		const last = winLines.at - Math.max(...came.map((line) => line.paidAt));
		const whole = came.length === winLines.lines.length;
		const u = Math.min(1, since / 190);
		const pop = 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2;
		const kick = (whole ? 0.17 : 0.07) * Math.exp(-last / (whole ? 130 : 60)) * Math.min(1, last / 24);
		const wave = winLines.at - finaleOf(winLines.lines);
		const bow = wave > 0 && wave < 300 ? 0.06 * Math.sin((Math.PI * wave) / 300) : 0;
		return {
			amount: came.reduce((all, line) => all + line.win, 0),
			scale: (0.5 + 0.5 * pop + kick + bow) * (1 - 0.3 * leaving),
			alpha: Math.min(1, since / 60) * (1 - leaving),
			burst: whole ? clamp(last / 620) : 1,
		};
	});
</script>

{#if winLines.lines.length}
	<BoardContainer>
		<Container><WinFlecks /></Container>
		<Container>
			{#each winLines.lines as line (line.lineIndex)}
				{@const b = bird(line)}
				<Sprite key={b.key} visible={b.show} anchor={BIRD_RING} x={b.x} y={b.y} width={birdSize} height={birdSize} rotation={b.rotation} alpha={b.alpha} />
			{/each}
		</Container>
		<Container>
			{#if !winLines.summed}
				{#each winLines.lines as line (line.lineIndex)}
					{@const t = ticket(line)}
					{#if t}
						<!-- it is pinned to the ribbon by its eyelet and swings about it -->
						<Container x={line.plate.x} y={line.plate.y + TAG.eyelet} rotation={t.swing} scale={t.scale} alpha={t.alpha}>
							<Sprite key={t.lit ? 'swPriceTagLit' : 'swPriceTag'} anchor={0.5} y={TAG.dy - TAG.eyelet} width={TAG.w} height={TAG.h} />
							<GoldText variant="ink" fill={0x2b211c} text={bookEventAmountToCurrencyString(line.win)} y={TAG.textY - TAG.eyelet} fontSize={TAG.font} maxWidth={TAG.room} />
						</Container>
					{/if}
				{/each}
			{:else if sum}
				<Container x={winLines.totalAt.x} y={winLines.totalAt.y} scale={sum.scale} alpha={sum.alpha}>
					<Sprite key="swWinBurst" visible={sum.burst < 1} anchor={0.5} width={220 + 180 * sum.burst} height={(220 + 180 * sum.burst) * 0.8} rotation={0.15 * sum.burst} alpha={1 - sum.burst} />
					<Sprite key="swPrizePlaque" anchor={{ x: 0.5, y: PLAQUE.anchorY }} width={PLAQUE.w} height={PLAQUE.h} />
					<GoldText variant="ink" fill={0xb93220} text={bookEventAmountToCurrencyString(sum.amount)} fontSize={PLAQUE.font} maxWidth={PLAQUE.room} />
				</Container>
			{/if}
		</Container>
	</BoardContainer>
{/if}
