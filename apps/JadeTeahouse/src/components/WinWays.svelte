<script lang="ts" module>
	export type EmitterEventWinWays =
		| { type: 'winLinesShow'; wins: WinWayData[]; fast?: boolean; replay?: boolean }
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
	import { Container } from 'pixi-svelte';
	import { stateBet } from 'state-shared';
	import { waitForTimeout } from 'utils-shared/wait';

	import { Sprite, Text } from 'pixi-svelte';
	import { GAME_FONT } from '../game/fonts';

	import BoardContainer from './BoardContainer.svelte';
	import GoldText from './GoldText.svelte';
	import WinInk from './WinInk.svelte';
	import { everyFrame } from '../game/frameLoop';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { getSymbolInfo } from '../game/utils';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS, BOARD_SIZES } from '../game/constants';
	import type { SymbolName } from '../game/types';
	import { MESH_WIN_LONGEST_MS } from '../game/meshWin';
	import { FLIP_WIN_MS } from './SymbolFlipWin.svelte';
	import { stateBetDerived } from 'state-shared';

	const context = getContext();

	// WHY THIS IS NOT A LINE PRESENTATION
	//
	// Gen-1 and gen-2 drew a coloured polyline per payline and ran a grenade along
	// it. A ways game has no line to run along: a symbol pays wherever it lands on
	// its reel, and a single win can involve eight scattered cells with no path
	// between them. Drawing one would invent a shape the maths does not have.
	//
	// So this follows what ways games actually do — Megaways, Nolimit, Pragmatic
	// all present the same way, and players arrive already knowing how to read it:
	//
	//   1. the board dims
	//   2. the winning cells stay bright, with a frame around each
	//   3. a badge states how many WAYS paid
	//
	// The dimming is drawn as rectangles over the NON-winning cells rather than as
	// a scrim with holes cut in it. A 4x5 board is 20 cells, so the rect list is
	// trivial, and it avoids pixi v8's mask/hole API entirely — inverse masks are
	// the kind of thing that works until a version bump.

	const REVEAL_STAGGER = { normal: 90, fast: 40 };
	const HOLD_AFTER_MS = 220;

	// A symbol's win act runs ~1.2-1.5s (game/meshWin). The reveal itself is far
	// shorter, so without a hold the next spin wipes the symbols mid-leap, the
	// painting snapping back onto its card. The hold covers the longest act on
	// the board (GoBananasBoat's rule), at the round's speed.
	// the Blender acts run 1.5 s (SymbolFlipWin)
	const WIN_ANIM_VISIBLE_MS = Math.max(MESH_WIN_LONGEST_MS, FLIP_WIN_MS);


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
				win: w.win,
				positions: w.positions,
			})),
	);

	const ICON = $derived(SYMBOL_SIZE * 0.3);
	// A slim hand-inked score slip sits in the frame's lower margin. It gives
	// the paying symbol and ways a clean reading surface without covering art.
	const LOW_LETTER: Record<string, string> = { L1: 'A', L2: 'K', L3: 'Q', L4: 'J', L5: '10' };
	// the icon + "N WAYS  amount" pair is longer on its right, so the pair sits a little left of centre
	const LINE_SHIFT = SYMBOL_SIZE * 0.55;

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
	// the symbol whose WAY the gold brush writes (WinInk): the same one the badge names, so the stroke and the
	// slip under the board always talk about the same win; a new show (a replay pass) writes it afresh
	let showId = $state(0);
	const ink = $derived(current ? { key: `${showId}:${current.key}`, positions: current.positions } : undefined);

	// THE SLIP'S TIMING (slot-motion-recipes §2.5): it drops in on the first reel (a 0.33 s 1 -> 1.12 -> 1
	// settle, falling 10 px), and every time it turns to the next symbol the icon and the line give one 0.25 s
	// pulse while the old reading fades out under the new — the strip itself barely moves (the plank 1 -> 1.02).
	let now = $state(performance.now());
	let shownAt = $state(0);
	let turnedAt = $state(0);
	$effect(() => {
		if (!show) return;
		return everyFrame(() => (now = performance.now()));
	});
	$effect(() => {
		cycle;
		turnedAt = performance.now();
	});
	const ease = (u: number) => { const v = Math.max(0, Math.min(1, u)); return v * v * (3 - 2 * v); };
	const pop = (t: number, ms: number, peak: number) => (t < 0 || t > ms ? 1 : t < ms * 0.3 ? 1 + (peak - 1) * ease(t / (ms * 0.3)) : 1 + (peak - 1) * (1 - ease((t - ms * 0.3) / (ms * 0.7))));
	const slipIn = $derived(ease((now - shownAt) / 220));
	const slipScale = $derived(pop(now - shownAt, 330, 1.12));
	const plankScale = $derived(pop(now - turnedAt, 250, 1.02));
	const lineScale = $derived(pop(now - turnedAt, 250, 1.12));
	const lineAlpha = $derived(ease((now - turnedAt) / 160));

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

	// --- symbol animations, fired reel by reel in the wake -------------------
	// A cell can belong to more than one winning symbol; animating it twice
	// re-assigns symbolState='win' without retriggering, and the game hangs
	// waiting for a completion that never fires. Dedupe per reveal.
	let animatedKeys = new Set<string>();
	const posKey = (p: { reel: number; row: number }) => `${p.reel},${p.row}`;

	// Bumped by every show, hide and clear, so a volley cancelled midway cannot
	// keep animating a board that has already started spinning again.
	let generation = 0;

	const animatePositions = (positions: { reel: number; row: number }[]) => {
		const fresh = positions.filter(
			(p) =>
				p.row >= 1 &&
				p.row <= BOARD_DIMENSIONS.y &&
				!animatedKeys.has(posKey(p)),
		);
		if (fresh.length === 0) return;
		for (const p of fresh) animatedKeys.add(posKey(p));
		context.eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: fresh });
	};

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins: incoming, fast }) => {
			const mine = ++generation;
			animatedKeys = new Set();
			revealedReels = 0;

			const usable = incoming.filter((w) => w.positions.length > 0);
			if (usable.length === 0) return;

			wins = usable;
			showId += 1;
			shownAt = performance.now();
			show = true;
			context.eventEmitter.broadcast({ type: 'boardShow' });

			const stagger = fast || stateBet.isTurbo ? REVEAL_STAGGER.fast : REVEAL_STAGGER.normal;

			// Widest win decides how far the wake travels; reels beyond it hold
			// nothing, so stopping there keeps a 3-of-a-kind from waiting out two
			// empty steps.
			const lastReel = Math.max(...usable.flatMap((w) => w.positions.map((p) => p.reel)));

			for (let reel = 0; reel <= lastReel; reel++) {
				revealedReels = reel + 1;
				animatePositions(usable.flatMap((w) => w.positions.filter((p) => p.reel === reel)));
				await waitForTimeout(stagger);
				if (mine !== generation) return;
			}

			// Safety net, and it runs BEFORE the hold. Anything the wake missed —
			// a dropped frame, a position on a reel past lastReel — gets the whole
			// hold to play in rather than starting its 1.4s spine at the moment the
			// round moves on. animatedKeys makes it a no-op for everything already lit.
			animatePositions(usable.flatMap((w) => w.positions));

			// Turbo opts out of the extended hold: there the player asked for speed
			// and a clipped win animation is the trade they made.
			const elapsed = (lastReel + 1) * stagger;
			const hold = stateBet.isTurbo
				? HOLD_AFTER_MS
				: Math.max(HOLD_AFTER_MS, WIN_ANIM_VISIBLE_MS / stateBetDerived.timeScale() - elapsed);
			await waitForTimeout(hold);
			if (mine !== generation) return;
		},
		winLinesHide: () => {
			generation += 1;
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
			show = false;
			wins = [];
			revealedReels = 0;
		},
		winLinesClear: () => {
			generation += 1;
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

{#if show && wins.length > 0}
	<BoardContainer>
		<Container zIndex={10}>
			<WinInk win={ink} reach={revealedReels} />
			{#if revealedReels > 0 && current}
				{@const y0 = BOARD_SIZES.height + SYMBOL_SIZE * 0.12}
				{@const y = y0 - 10 * (1 - slipIn)}
				<!-- the logo signboard's top plank (sushiV8/ways_plate.png, 9:1), not
				     the flat print-style strip it was drawn as -->
				<Container x={BOARD_SIZES.width / 2} {y} scale={slipScale * plankScale} alpha={slipIn}>
					<Sprite key="v8WaysPlate" anchor={0.5} x={0} y={0} width={SYMBOL_SIZE * 3.6} height={SYMBOL_SIZE * 0.36} />
				</Container>
				<Container x={BOARD_SIZES.width / 2} {y} scale={slipScale * lineScale} alpha={slipIn * lineAlpha}>
				<!-- icon then count, as one centred pair: the icon is anchored on its
				     right edge and the text on its left, so the pair stays balanced
				     about the board's centre however long the number is. -->
				<Sprite
					anchor={{ x: 1, y: 0.5 }}
					key={current.assetKey}
					x={-SYMBOL_SIZE * 0.07 - LINE_SHIFT}
					y={0}
					width={ICON}
					height={ICON}
				/>
				{#if current.letter}
					<Text
						anchor={0.5}
						x={-SYMBOL_SIZE * 0.07 - LINE_SHIFT - ICON / 2}
						y={0}
						text={current.letter}
						style={{
							fontFamily: GAME_FONT,
							fontWeight: '400',
							fontSize: ICON * (current.letter.length > 1 ? 0.36 : 0.44),
							fill: 0x1e1b1a,
						}}
					/>
				{/if}
				<GoldText
					text={`${current.ways.toLocaleString()} ${current.ways === 1 ? 'WAY' : 'WAYS'}  ${bookEventAmountToCurrencyString(current.win)}`}
					fontSize={SYMBOL_SIZE * 0.22}
					x={SYMBOL_SIZE * 0.07 - LINE_SHIFT}
					y={0}
					anchor={{ x: 0, y: 0.5 }}
					maxWidth={BOARD_SIZES.width * 0.36}
					letterSpacing={1}
				/>
				</Container>
			{/if}
		</Container>
	</BoardContainer>
{/if}
