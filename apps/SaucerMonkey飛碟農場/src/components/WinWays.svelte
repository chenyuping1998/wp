<script lang="ts" module>
	export type EmitterEventWinWays =
		| { type: 'winLinesShow'; wins: WinWayData[]; total?: number; fast?: boolean; replay?: boolean }
		| { type: 'winLinesHide' }
		| { type: 'winLinesClear' };

	// One winning SYMBOL, not one line. `ways` is the product of the per-reel
	// counts and is the number the player is shown.
	export type WinWayData = {
		symbol: string;
		kind: number;
		ways: number;
		win: number;
		positions: { reel: number; row: number }[];
		symbolCount: number;
	};
</script>

<script lang="ts">
	import { Container, getContextApp } from 'pixi-svelte';
	import { Tween } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { stateBet } from 'state-shared';
	import { waitForTimeout } from 'utils-shared/wait';

	import { Sprite, Text, Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { GAME_FONT } from '../game/fonts';

	import BoardContainer from './BoardContainer.svelte';
	import GoldText from './GoldText.svelte';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { getSymbolInfo } from '../game/utils';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS, BOARD_SIZES, LOW_LETTER_SCALE, LOW_LETTER_DY, REEL_PADDING } from '../game/constants';
	import type { SymbolName } from '../game/types';
	import { MESH_WINS, MESH_WIN_LONGEST_MS } from '../game/meshWin';
	import { stateBetDerived } from 'state-shared';
	import WinLight from './WinLight.svelte';
	import { FLIP_HIT_MS, FLIP_WIN_MS, hasFlipWin } from './SymbolFlipWin.svelte';
	import { CEL_HIT_MS, CEL_WIN_MS, hasCelAct } from './SymbolCelAct.svelte';
	import { addWinLight, fadeWinLight, type Cell, type LightItem } from '../game/winLight';
	import { gridMs, msToMusicGrid } from '../game/musicClock';

	const context = getContext();
	const app = getContextApp();
	const scorePunch = new Tween(1);
	let score = $state<number | null>(null);


	let wins = $state<WinWayData[]>([]);
	// Reels revealed so far: the wake runs left to right, which is the direction
	// a ways win is read in.
	let revealedReels = $state(0);
	let show = $state(false);

	// One row per winning SYMBOL, because that is how a ways game pays: each
	// symbol has its own count and its own amount, and a single summed total
	// would tell the player a number that appears nowhere in the maths.
	//
	// The symbol is shown as its own icon rather than its code — "A" and "H1"
	// mean nothing on screen, and the tile the player just watched light up is
	// the least ambiguous label there is.
	const rows = $derived(
		wins
			.filter((w) => w.ways > 0)
			.slice()
			.sort((a, b) => b.win - a.win)
			.map((w) => ({
				key: `${w.symbol}-${w.kind}`,
				assetKey: getSymbolInfo({
					rawSymbol: { name: w.symbol as SymbolName },
					state: 'static',
				}).assetKey,
				// the royals share one blank plate and get their letter typeset at
				// runtime (Symbol.svelte); the icon has to do the same, or every low
				// win is labelled with an empty square
				letter: LOW_LETTER[w.symbol],
				ways: w.ways,
			})),
	);

	const ICON = $derived(SYMBOL_SIZE * 0.3);
	// A slim hand-inked score slip sits in the frame's lower margin. It gives
	// the paying symbol and ways a clean reading surface without covering art.
	const drawWaysPlate = (g: PixiGraphics) => {
		const w = SYMBOL_SIZE * 3.85, h = SYMBOL_SIZE * 0.30;
		const PAPER = 0xfff4dc, INK = 0x152d37, ACCENT = 0xe76437;
		g.clear();
		g.poly([-w / 2 + 6, -h / 2, w / 2 - 5, -h / 2 + 1,
			w / 2, 0, w / 2 - 6, h / 2, -w / 2 + 5, h / 2 - 1, -w / 2, 0])
			.fill({ color: PAPER, alpha: 0.98 }).stroke({ color: INK, width: 2.5 });
		g.moveTo(-w / 2 + 28, h / 2 - 5).lineTo(w / 2 - 28, h / 2 - 5)
			.stroke({ color: ACCENT, width: 2 });
		g.circle(-w / 2 + 18, 0, 5).fill(ACCENT); g.circle(w / 2 - 18, 0, 5).fill(ACCENT); g.circle(-w / 2 + 18, 0, 1.5).fill(PAPER); g.circle(w / 2 - 18, 0, 1.5).fill(PAPER);
	};
	const LOW_LETTER: Record<string, string> = { L1: 'A', L2: 'K', L3: 'Q', L4: 'J', L5: '10' };

	// THE WIN LIGHT (2026-11-22, Stake: "the line win animations are too
	// simple"; game/winLight.ts). Reel by reel with the wake: the winning cells
	// light from behind, and a bead of light runs from every winning cell to the
	// same symbol's cells on the next reel. (No column of light up the whole
	// reel: it lit losing cells too and read as odd — user, 2026-11-22.) While the plate cycles through the paying symbols, each
	// symbol's own way is run again and a streak opens under its count.
	const PLATE_Y = BOARD_SIZES.height + SYMBOL_SIZE * 0.12;
	const inView = (p: Cell) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y;
	/** beads along one symbol's way, a reel every `step` ms from `t0` */
	const wayBeads = (positions: Cell[], t0: number, step: number, dur: number): LightItem[] => {
		const cells = positions.filter(inView);
		const reels = [...new Set(cells.map((p) => p.reel))].sort((a, b) => a - b);
		const out: LightItem[] = [];
		reels.forEach((reel, i) => {
			const next = reels[i + 1];
			if (next !== reel + 1) return;
			for (const a of cells.filter((p) => p.reel === reel)) for (const b of cells.filter((p) => p.reel === next)) out.push({ kind: 'bead', from: a, to: b, at: t0 + i * step + 30, dur });
		});
		return out;
	};

	// ONE AT A TIME, HIGHEST FIRST.
	//
	// A ways board can pay six or seven symbols at once, and a list that long
	// under the board is a wall of numbers nobody reads — it also grows downward
	// into whatever is beneath it, which is a layout that breaks on the spin that
	// happens to pay the most. Cycling keeps the strip one line tall whatever
	// happens, and puts the biggest win in front of the player first.
	const CYCLE_MS = 1100;
	let cycle = $state(0);
	let cycleTimer: ReturnType<typeof setInterval> | null = null;

	$effect(() => {
		if (cycleTimer !== null) clearInterval(cycleTimer);
		cycleTimer = null;
		cycle = 0;
		if (rows.length < 2) return;
		cycleTimer = setInterval(() => {
			cycle = (cycle + 1) % rows.length;
		}, CYCLE_MS);
		return () => {
			if (cycleTimer !== null) clearInterval(cycleTimer);
			cycleTimer = null;
		};
	});

	const current = $derived(rows.length ? rows[cycle % rows.length] : undefined);

	// each turn of the plate runs that symbol's own way again (the first turn
	// is the reveal itself)
	$effect(() => {
		const c = current;
		if (!show || !c || rows.length < 2 || cycle === 0) return;
		const w = wins.find((x) => `${x.symbol}-${x.kind}` === c.key);
		if (!w) return;
		const now = performance.now();
		addWinLight(...wayBeads(w.positions, now, 110, 300));
	});

	// Every winning cell across every winning symbol, deduped — two symbols can
	// share a cell only via a Wild, but that is enough to double-draw a frame.
	const litCells = $derived.by(() => {
		const set = new Set<string>();
		for (const win of wins) {
			for (const p of win.positions) {
				if (p.row >= 1 && p.row <= BOARD_DIMENSIONS.y && p.reel < revealedReels) {
					set.add(`${p.reel},${p.row}`);
				}
			}
		}
		return set;
	});

	// One timeline owns the starts and the hits. Different symbols on one reel
	// prepare for different lengths, then meet at that reel's shared beat.
	type Actor = { cell: Cell; symbol: string; lead: number; duration: number };
	let generation = 0;
	const posKey = (p: Cell) => p.reel + ',' + p.row;
	const actorAt = (cell: Cell): Actor => {
		const symbol = stateGame.board[cell.reel]?.reelState.symbols[cell.row]?.rawSymbol.name ?? '';
		// the drawn act (SymbolCelAct, 2026-12-05) wins over the Blender one
		if (hasCelAct(app.stateApp.loadedAssets, symbol)) return { cell, symbol, lead: CEL_HIT_MS, duration: CEL_WIN_MS };
		if (hasFlipWin(app.stateApp.loadedAssets, symbol)) {
			return { cell, symbol, lead: FLIP_HIT_MS[symbol] ?? 460, duration: FLIP_WIN_MS };
		}
		const spec = MESH_WINS[symbol];
		return { cell, symbol, lead: spec?.hitMs ?? 460, duration: spec?.durationMs ?? MESH_WIN_LONGEST_MS };
	};

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins: incoming, total, fast = false, replay }) => {
			const mine = ++generation;
			revealedReels = 0;
			score = null;
			stateGame.winActStarts = {}; stateGame.winActHits = {};
			stateGame.winMotionRates = {};

			const usable = incoming.map(win => ({
				...win,
				positions: win.positions.filter(p => inView(p) && p.reel >= 0 && p.reel < BOARD_DIMENSIONS.x),
			})).filter(win => win.positions.length > 0);
			if (!usable.length) return;
			wins = usable;
			show = true;
			context.eventEmitter.broadcast({ type: 'boardShow' });

			const speed = stateBetDerived.timeScale();
			const subdivision = fast || stateBet.isTurbo ? 8 : 4;
			const step = gridMs(subdivision, stateGame.gameType === 'freegame');
			const cells = new Map<string, Cell>();
			for (const win of usable) for (const cell of win.positions) cells.set(posKey(cell), cell);
			const actors = [...cells.values()].map(actorAt);
			const reels = [...new Set(actors.map(actor => actor.cell.reel))].sort((a, b) => a - b);
			const first = reels[0], last = reels[reels.length - 1];
			const lead = Math.max(...actors.map(actor => actor.lead / speed - (actor.cell.reel - first) * step));
			const firstHit = Math.ceil((lead + 60 / speed) / step) * step;
			const beatAt = (reel: number) => firstHit + (reel - first) * step;
			const startAt = (actor: Actor) => beatAt(actor.cell.reel) - actor.lead / speed;

			let started = performance.now() + msToMusicGrid(subdivision);
			const waitUntil = async (at: number) => {
				const left = started + at - performance.now();
				if (left > 0) await waitForTimeout(left);
				if (mine !== generation) return false;
				const late = performance.now() - started - at;
				if (late > 100) started += late;
				return true;
			};
			const cues = [
				...actors.map(actor => ({ at: startAt(actor), actor, reel: actor.cell.reel })),
				...reels.map(reel => ({ at: beatAt(reel), actor: null, reel })),
			].sort((a, b) => a.at - b.at);
			const complete = Math.max(...actors.map(actor => startAt(actor) + actor.duration / speed), beatAt(last) + 360 / speed);
			addWinLight(...usable.flatMap(w => wayBeads(w.positions, started + firstHit - step, step, step)));
			// the captain fires his remote on the first beat (Mascot.svelte)
			if (!replay) context.eventEmitter.broadcast({ type: 'mascotZap', at: started + firstHit, total: usable.reduce((sum, win) => sum + win.win, 0) });

			for (const cue of cues) {
				if (!await waitUntil(cue.at)) return;
				if (cue.actor) {
					const cell = cue.actor.cell;
					const key = posKey(cell);
					stateGame.winActStarts[key] = started + cue.at;
					stateGame.winMotionRates[key] = speed;
					context.eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: [cell] });
					continue;
				}

				const now = performance.now();
				const paying = actors.filter(actor => actor.cell.reel === cue.reel);
				for (const {cell} of paying) stateGame.winActHits[posKey(cell)] = now;
				revealedReels = cue.reel + 1;
				addWinLight(...paying.flatMap(({ cell }) => [
					{ kind: 'glow' as const, cell, at: now, until: now + 600000 },
					{
						kind: 'impact' as const,
						x: SYMBOL_SIZE * (cell.reel + REEL_PADDING), y: SYMBOL_SIZE * (cell.row - 0.19),
						at: now, width: SYMBOL_SIZE * 0.85, dur: 340 / Math.sqrt(speed),
						alpha: 0.88 / Math.sqrt(paying.length),
					},
				]));
				const final = cue.reel === last;
				if (final) {
					score = total ?? usable.reduce((sum, win) => sum + win.win, 0);
					scorePunch.set(1.2, { duration: 0 });
					scorePunch.set(1, { duration: 210 / Math.sqrt(speed), easing: cubicOut });
					addWinLight({ kind: 'flare', x: BOARD_SIZES.width / 2, y: PLATE_Y + SYMBOL_SIZE * 0.14,
						width: SYMBOL_SIZE * 4.1, at: now });
				}
				if (!replay) {
					const signature = paying.map(actor => actor.symbol).sort().find(symbol => /^H[1-4]$/.test(symbol));
					app.stateApp.pixiApplication?.ticker.addOnce(() => {
						if (mine !== generation || document.hidden) return;
						context.eventEmitter.broadcast({ type: 'soundSaucerScoreBeat', symbol: signature, reel: cue.reel, final });
					}, undefined, -10);
				}
			}
			await waitUntil(complete);
		},
		winLinesHide: () => {
			generation += 1;
			score = null;
			stateGame.winActStarts = {}; stateGame.winActHits = {};
			stateGame.winMotionRates = {};
			fadeWinLight();
			show = false;
			wins = [];
			revealedReels = 0;
		},
		// The round is over. Board listens to this to cancel its symbol
		// animations; this component has to listen too, or the two disagree.
		//
		// winLinesHide alone was not enough. The idle replay is a detached loop,
		// and pressing Spin while one of its passes is inside winLinesShow leaves
		// that pass mid-flight: it wakes from its next await and fires one more
		// boardWithAnimateSymbols — AFTER Board has already cancelled — putting
		// symbols into the win state for a round that has started. That is the
		// win presentation which kept appearing on the following spin.
		boardWinAnimCancel: () => {
			generation += 1;
			score = null;
			stateGame.winActStarts = {}; stateGame.winActHits = {};
			stateGame.winMotionRates = {};
			fadeWinLight();
			show = false;
			wins = [];
			revealedReels = 0;
		},
		winLinesClear: () => {
			generation += 1;
			score = null;
			stateGame.winActStarts = {}; stateGame.winActHits = {};
			stateGame.winMotionRates = {};
			fadeWinLight();
			wins = [];
			revealedReels = 0;
		},
	});

	// THE DIMMING AND THE FRAMES MOVED OUT OF HERE.
	//
	// Winning symbols now play GB100's win moves and grow to 1.3-1.55x over
	// their neighbours (SymbolWinAnim). Drawn from here, above the whole board,
	// the scrim over a losing neighbour dimmed the half of the winning tile that
	// had grown across it, and the fixed cell frame cut straight through it.
	//
	// So this publishes WHICH cells are lit, and WinScrim draws the dimming from
	// inside Board, under the layer the winning symbols play on. The frame is
	// drawn by the symbol itself and moves with it. Reels the wake has not
	// reached are still dimmed whole, so the wins light up out of a dark board.
	$effect(() => {
		stateGame.winLitCells = show && wins.length > 0 ? [...litCells] : null;
	});
</script>

<!-- beads and flares (game/winLight.ts); the backlights are in Board.svelte -->
<BoardContainer>
	<Container zIndex={10}>
		<WinLight layer="over" tint={0xa8ffc4} />
	</Container>
</BoardContainer>

{#if show && wins.length > 0}
	<BoardContainer>
		<Container zIndex={10}>
			{#if revealedReels > 0 && current}
				{@const y = BOARD_SIZES.height + SYMBOL_SIZE * 0.12}
				<Graphics draw={drawWaysPlate} x={BOARD_SIZES.width / 2} {y} />
				<!-- icon then count, as one centred pair: the icon is anchored on its
				     right edge and the text on its left, so the pair stays balanced
				     about the board's centre however long the number is. -->
				<Sprite
					anchor={{ x: 1, y: 0.5 }}
					key={current.assetKey}
					x={BOARD_SIZES.width / 2 - SYMBOL_SIZE * 0.96}
					{y}
					width={ICON}
					height={ICON}
				/>
				{#if current.letter}
					<Text
						anchor={0.5}
						x={BOARD_SIZES.width / 2 - SYMBOL_SIZE * 0.96 - ICON / 2}
						y={y + ICON * LOW_LETTER_DY}
						text={current.letter}
						style={{
							fontFamily: GAME_FONT,
							fontWeight: '400',
							fontSize: ICON * (current.letter.length > 1 ? 0.36 : 0.44) * LOW_LETTER_SCALE,
							fill: 0x141a33,
						}}
					/>
				{/if}
				<GoldText
					text={`${current.ways.toLocaleString()} ${current.ways === 1 ? 'WAY' : 'WAYS'}`}
					fontSize={SYMBOL_SIZE * 0.22}
					x={BOARD_SIZES.width / 2 - SYMBOL_SIZE * 0.85}
					{y}
					anchor={{ x: 0, y: 0.5 }}
					maxWidth={SYMBOL_SIZE * 0.94}
					letterSpacing={1}
				/>
				{#if score !== null}
					<Container label="ways amount" x={BOARD_SIZES.width / 2 + SYMBOL_SIZE * 1.55} {y} scale={scorePunch.current}>
						<GoldText text={bookEventAmountToCurrencyString(score)} fontSize={SYMBOL_SIZE * 0.22}
							anchor={{ x: 1, y: 0.5 }} maxWidth={SYMBOL_SIZE * 1.42} />
					</Container>
				{/if}
			{/if}
		</Container>
	</BoardContainer>
{/if}
