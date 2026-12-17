<script lang="ts" module>
	export type EmitterEventWinLines =
		| { type: 'winLinesShow'; wins: WinLineData[]; fast?: boolean; audible?: boolean }
		| { type: 'winLinesHide' }
		| { type: 'winLinesClear' };

	// One winning PAYLINE. `win` is in book units (hundredths of the bet).
	export type WinLineData = {
		lineIndex: number;
		symbol: string;
		kind: number;
		win: number;
		positions: { reel: number; row: number }[];
		symbolCount: number;
	};
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Container, Graphics, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateBet } from 'state-shared';
	import { waitForTimeout } from 'utils-shared/wait';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import BoardContainer from './BoardContainer.svelte';
	import WinBeams from './WinBeams.svelte';
	import WinGlow from './WinGlow.svelte';
	import { getContext } from '../game/context';
	import { winTimeScale } from '../game/timeScale';
	import { growVoltagePath,drawVoltageReadout,readoutPop,winPresentationHold } from '../game/voltPresentation';
	import { stateGame } from '../game/stateGame.svelte';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { SYMBOL_SIZE, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';

	const context = getContext();

	// The reference (2026-11-06 recording) draws every paying line at once,
	// dims the rest of the board, and prints each line's amount on the cell the
	// line starts from. Volt uses narrow cyan conductors, copper contact nodes
	// and a steel amount pill; the symbol artwork remains readable underneath.
	const REVEAL_STAGGER = { normal: 90, fast: 40 };
	let revealStagger = $state(90);

	let wins = $state<WinLineData[]>([]);
	// the glint's clock, from the moment the lines start
	let glint = $state(-1);
	let glintTimer: ReturnType<typeof setInterval> | undefined;
	const startGlint = () => {
		clearInterval(glintTimer);
		const t0 = performance.now();
		glint = 0;
		glintTimer = setInterval(() => {
			glint = (performance.now() - t0) / 1000;
			// WinScrim draws the halo behind the winning tiles off the same clock
			stateGame.winClock = glint * 1000;
		}, 16);
	};
	onDestroy(() => { clearInterval(glintTimer); generation++; stateGame.winLitCells = null; stateGame.winClock = -1; });
	let labelWidths = $state<Record<string, number>>({});
	let revealedReels = $state(0);
	let show = $state(false);

	// payline rows are 0..rows-1; the padded board puts them at 1..rows
	const cx = (reel: number) => SYMBOL_SIZE * (reel + REEL_PADDING);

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

	// The amount label sits on the line's first cell; two lines starting on the
	// same cell share one label with their sum, so labels never stack.
	const labels = $derived.by(() => {
		const byCell = new Map<string, { x: number; y: number; win: number }>();
		for (const w of wins) {
			const first = w.positions[0];
			if (!first) continue;
			const key = `${first.reel},${first.row}`;
			const prev = byCell.get(key);
			if (prev) prev.win += w.win;
			else byCell.set(key, { x: cx(first.reel), y: -SYMBOL_SIZE + (first.row + 0.86) * SYMBOL_SIZE, win: w.win });
		}
		return [...byCell.values()];
	});

	let animatedKeys = new Set<string>();
	let animationSpeed = 1;
	let contactsAudible = false;
	const posKey = (p: { reel: number; row: number }) => `${p.reel},${p.row}`;
	let generation = 0;

	const animatePositions = (positions: { reel: number; row: number }[]) => {
		const fresh = positions.filter(
			(p) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y && !animatedKeys.has(posKey(p)),
		);
		if (fresh.length === 0) return;
		animationSpeed = Math.min(animationSpeed,winTimeScale());
		for (const p of fresh) animatedKeys.add(posKey(p));
		context.eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: fresh });
		if (contactsAudible) context.eventEmitter.broadcast({ type: 'soundLabPower', cue: 'contact' });
	};

	const reset = () => {
		generation += 1;
		show = false;
		clearInterval(glintTimer);
		glint = -1;
		stateGame.winClock = -1;
		wins = [];
		revealedReels = 0;
	};

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins: incoming, fast, audible = false }) => {
			const mine = ++generation;
			animatedKeys = new Set();
			animationSpeed = winTimeScale();
			contactsAudible = audible;
			revealedReels = 0;

			const usable = incoming.filter((w) => w.positions.length > 0);
			if (usable.length === 0) { reset(); return; }

			wins = usable;
			show = true;
			const stagger = fast || stateBet.isTurbo ? REVEAL_STAGGER.fast : REVEAL_STAGGER.normal;
			revealStagger = stagger;
			startGlint();
			context.eventEmitter.broadcast({ type: 'boardShow' });
			const lastReel = Math.max(...usable.flatMap((w) => w.positions.map((p) => p.reel)));

			for (let reel = 0; reel <= lastReel; reel++) {
				revealedReels = reel + 1;
				animatePositions(usable.flatMap((w) => w.positions.filter((p) => p.reel === reel)));
				await waitForTimeout(stagger);
				if (mine !== generation) return;
			}
			animatePositions(usable.flatMap((w) => w.positions));

			// Finish the LAST reel's 1.5 s gesture, including feature/turbo scaling.
			const hold = winPresentationHold(stagger,animationSpeed);
			await waitForTimeout(hold);
			if (mine !== generation) return;
			clearInterval(glintTimer);
		},
		winLinesHide: reset,
		boardWinAnimCancel: reset,
		winLinesClear: reset,
	});

	$effect(() => {
		stateGame.winLitCells = show && wins.length > 0 ? [...litCells] : null;
	});

	// Lines grow left to right with the wake, so they arrive with the symbols.
	const K = SYMBOL_SIZE / 118; // sizes below are for the 118 px cell

	// THE LINE ITSELF is light now: a Blender-rendered beam laid along the paying
	// path, a strike on each cell as it is reached and a live contact left there
	// (WinBeams.svelte, wp/tools/winline-fx). This component still decides what
	// is shown and when: how far each line has grown, which cells are lit.
	const anchorY = (row: number) => -SYMBOL_SIZE + (row + 0.8) * SYMBOL_SIZE;
	const beamLines = $derived.by(() => {
		const age = Math.max(0, glint * 1000), progress = Math.min(age / revealStagger, revealedReels);
		const seen = new Set<string>(), out: { x: number; y: number }[][] = [];
		for (const win of wins) {
			// Follow only paid positions, never extend into a non-paying reel.
			const positions = win.positions.filter((p) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y).sort((a, b) => a.reel - b.reel);
			const key = positions.map((p) => `${p.reel},${p.row}`).join(';');
			if (seen.has(key)) continue;
			seen.add(key);
			const grown = growVoltagePath(positions.map((p) => ({ x: cx(p.reel), y: anchorY(p.row) })), progress - (positions[0]?.reel ?? 0));
			if (grown.length >= 2) out.push(grown);
		}
		return out;
	});
	const beamNodes = $derived([...litCells].map((cell) => {
		const [reel, row] = cell.split(',').map(Number);
		return { key: cell, x: cx(reel), y: anchorY(row) };
	}));
	// A dark sheath under the light keeps it readable across bright tiles.
	const drawLines = (g: PixiGraphics) => {
		g.clear();
		const thin = wins.length > 6 ? 0.72 : 1;
		for (const points of beamLines) g.poly(points.flatMap((p) => [p.x, p.y]), false).stroke({ width: 13 * K * thin, color: 0x040d12, alpha: 0.5, cap: 'round', join: 'round' });
	};

	/** Copper-capped laboratory readout; its LEDs charge before the amount settles. */
	const drawCartouche = (g: PixiGraphics, w: number) => {
		drawVoltageReadout(g,w,SYMBOL_SIZE,Math.max(0,glint*1000));
	};

</script>

{#if show && wins.length > 0}
	<BoardContainer>
		<Container label="Volt winning circuit paths" zIndex={10} sortableChildren>
			<WinGlow layer="gloss" />
			<Graphics draw={drawLines} />
			<WinBeams lines={beamLines} nodes={beamNodes} tint={0x4ff0c8} cell={SYMBOL_SIZE} zIndex={1} />
			{#if revealedReels > 0}
				{#each labels as label (`${label.x},${label.y}`)}
					{@const key = `${label.x},${label.y}`}
					<Container label="Volt circuit score readout" zIndex={5} x={label.x} y={label.y} alpha={Math.min(1,Math.max(0,glint*1000/110))} scale={readoutPop(glint*1000)*Math.min(1,SYMBOL_SIZE*.94/((labelWidths[key]??SYMBOL_SIZE*.5)+30*K))}>
						<Graphics draw={(g: PixiGraphics) => drawCartouche(g, labelWidths[key] ?? SYMBOL_SIZE * 0.5)} />
						<Text
							text={bookEventAmountToCurrencyString(label.win)}
							anchor={{ x: 0.5, y: 0.5 }}
							x={6*K}
							y={1}
							onresize={({ width }) => {
								if (Math.abs((labelWidths[key] ?? 0) - width) > 0.5) labelWidths = { ...labelWidths, [key]: width };
							}}
							style={{
								fontFamily: GAME_FONT,
								fontWeight: GAME_FONT_WEIGHT,
								fontSize: SYMBOL_SIZE * 0.195,
								fill: 0xeafff9,
							}}
						/>
					</Container>
				{/each}
			{/if}
		</Container>
	</BoardContainer>
{/if}
