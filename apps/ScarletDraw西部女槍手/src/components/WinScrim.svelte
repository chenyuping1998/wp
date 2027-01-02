<script lang="ts">
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import { onDestroy } from 'svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import { bloomBoard, cellKey } from '../game/bloomBoard.svelte';
	import WinGlow from './WinGlow.svelte';
	import { SYMBOL_SIZE, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';

	// THE WIN DIMMING, DRAWN BETWEEN THE TWO BOARD LAYERS.
	//
	// Board draws resting tiles on one layer and animating ones on another above
	// it, and a winning symbol is on the animating one. Drawn here, between them,
	// the dimming covers every tile that did not win and none of the ones that
	// did — including the parts of a winning tile that have grown out across a
	// losing neighbour during its win move. Drawn over the whole board, as it
	// used to be from WinWays, it dimmed those parts too, so a symbol swelling
	// into its neighbour looked like it was sliding under a shadow.
	//
	// Which cells are lit is WinWays' decision (stateGame.winLitCells); this only
	// draws it. Rendered inside Board's BoardContainer, so it is already in board
	// coordinates.
	const SCRIM = 0x05070a;
	const SCRIM_ALPHA = 0.62;

	// 2027-01-02: a bounty collect dims the board too, more lightly: what is left lit is what she is about to shoot at and
	// the heroines it goes to. It comes down as the reels settle and goes with the plate.
	const SPOT_ALPHA = 0.46;
	let spot = $state(0);
	let raf = 0, last = 0;
	let cells = $state.raw<string[]>([]);
	const step = (now: number) => {
		const s = bloomBoard.spot, want = s && now >= s.at ? 1 : 0, dt = Math.min(50, now - last);
		last = now;
		if (s) cells = [...s.posters.map((p) => cellKey(p.cell)), ...s.collectors.map(cellKey)];
		spot = want ? Math.min(1, spot + dt / 220) : Math.max(0, spot - dt / 260);
		raf = s || spot > 0 ? requestAnimationFrame(step) : 0;
	};
	$effect(() => {
		if (!bloomBoard.spot || raf) return;
		last = performance.now();
		raf = requestAnimationFrame(step);
	});
	onDestroy(() => cancelAnimationFrame(raf));

	// same formula as getSymbolX in utils.ts
	const cellX = (reel: number) => SYMBOL_SIZE * (reel + REEL_PADDING) - SYMBOL_SIZE / 2;
	// board rows are 1..numRows in the padded array; row 0 and numRows+1 are the
	// padding cells either side and are never lit
	const cellY = (row: number) => -SYMBOL_SIZE + row * SYMBOL_SIZE;

	const draw = (g: PixiGraphics) => {
		g.clear();
		const won = stateGame.winLitCells, lit = won ?? (spot > 0 ? cells : null);
		if (!lit) return;
		const set = new Set(lit);
		for (let reel = 0; reel < BOARD_DIMENSIONS.x; reel++) {
			for (let row = 1; row <= BOARD_DIMENSIONS.y; row++) {
				if (set.has(`${reel},${row}`)) continue;
				g.rect(cellX(reel), cellY(row), SYMBOL_SIZE, SYMBOL_SIZE);
			}
		}
		g.fill({ color: SCRIM, alpha: won ? SCRIM_ALPHA : SPOT_ALPHA * spot });
	};
</script>

<Graphics {draw} />
<!-- light behind the winning tiles, over the dimmed ones -->
<WinGlow />
