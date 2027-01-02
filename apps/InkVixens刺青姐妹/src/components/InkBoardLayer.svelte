<script lang="ts">
	// Ink Vixens board features (2027-01-02 math), drawn over the reels from game/bloomBoard.svelte.ts:
	//   Second Pass Respin  the held reels stand under a sheet of stencil film while the others spin again
	//   Sable               the needle draws one unbroken line through neighbouring cells; each turns WILD as it passes
	//   Ruby                colour floods the chosen low symbols and dries into one high symbol
	// Motion is short and then still: nothing here loops while idle.
	import { onDestroy, onMount } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { bloomBoard, FLOOD_CLEAR_MS, FLOOD_COVER_MS, INK_COLOR, type CastPoint } from '../game/bloomBoard.svelte';
	import { cutLine, drawNeedle, inkBlot, inkLine, type Pt } from '../game/inkStroke';
	import { getContext } from '../game/context';
	import BoardContainer from './BoardContainer.svelte';

	const context = getContext();
	let reduced = $state(false);
	onMount(() => {
		const preference = matchMedia('(prefers-reduced-motion: reduce)');
		const update = () => { reduced = preference.matches; };
		update();
		preference.addEventListener('change', update);
		return () => preference.removeEventListener('change', update);
	});
	const S = SYMBOL_SIZE;
	// padded row r is centred at (r - 0.5) * S (same as the reels and the win lines)
	const cx = (reel: number) => getSymbolX(reel);
	const cy = (row: number) => row * S - S / 2;
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const easeOut = (t: number) => 1 - (1 - t) ** 3;
	const LINE_COLOR = 0xc22b45;
	const STENCIL = 0x6fe0cf;
	const FADE_MS = 620;

	// one clock, running only while something on the layer is still moving
	let now = $state(performance.now());
	let raf = 0;
	const busyUntil = () => {
		let t = 0;
		const { needle, needleFadeAt, floods, locked, lockFadeAt } = bloomBoard;
		if (needle) t = Math.max(t, (needleFadeAt || Infinity) + FADE_MS + 50);
		for (const f of floods) t = Math.max(t, f.at + (FLOOD_COVER_MS + FLOOD_CLEAR_MS) * f.k + 50);
		if (locked.length) t = Math.max(t, (lockFadeAt || Infinity) + 700);
		return t;
	};
	const tick = (t: number) => {
		now = t;
		raf = t < busyUntil() ? requestAnimationFrame(tick) : 0;
	};
	$effect(() => {
		// any change to the layer's state wakes the clock
		void bloomBoard.needle;
		void bloomBoard.needleFadeAt;
		void bloomBoard.floods;
		void bloomBoard.locked;
		void bloomBoard.lockFadeAt;
		if (!raf) raf = requestAnimationFrame(tick);
	});
	onDestroy(() => cancelAnimationFrame(raf));

	const toBoard = (p: CastPoint) => {
		const b = context.stateGameDerived.boardLayout();
		return { x: (p.x - b.x) / b.scale + b.pivot.x, y: (p.y - b.y) / b.scale + b.pivot.y };
	};

	// ---- Second Pass Respin: stencil film over the held reels --------------------------------------------
	const lockAlpha = $derived.by(() => {
		if (!bloomBoard.locked.length) return 0;
		const into = clamp((now - bloomBoard.lockedAt) / 320);
		const out = bloomBoard.lockFadeAt ? 1 - clamp((now - bloomBoard.lockFadeAt) / 600) : 1;
		return easeOut(into) * out;
	});
	function drawFilm(g: PixiGraphics) {
		bloomBoard.locked.forEach((reel, index) => {
			const grow = reduced ? 1 : easeOut(clamp((now - bloomBoard.lockedAt - index * 60) / 420));
			const h = (S * BOARD_DIMENSIONS.y - 6) * grow;
			if (h < 24) return;
			const x = cx(reel) - S / 2 + 3, y = 3, w = S - 6;
			g.roundRect(x, y, w, h, 7).fill({ color: STENCIL, alpha: 0.13 }).stroke({ color: STENCIL, width: 2.4, alpha: 0.85 });
			// registration marks: the sheet is pinned at its four corners
			const m = 15;
			for (const [px, py, sx, sy] of [[x, y, 1, 1], [x + w, y, -1, 1], [x, y + h, 1, -1], [x + w, y + h, -1, -1]]) {
				g.moveTo(px + sx * 7, py + sy * (7 + m)).lineTo(px + sx * 7, py + sy * 7).lineTo(px + sx * (7 + m), py + sy * 7)
					.stroke({ color: 0xe9fffa, width: 3, alpha: 0.9 });
			}
		});
	}

	// ---- Sable: the needle line --------------------------------------------------------------------------
	const needlePoints = $derived<Pt[]>(bloomBoard.needle?.cells.map((c) => ({ x: cx(c.reel), y: cy(c.row) })) ?? []);
	const needleRun = $derived(bloomBoard.needle ? (now - bloomBoard.needle.at) / bloomBoard.needle.cellMs : -1);
	const needleFade = $derived(bloomBoard.needleFadeAt ? clamp((now - bloomBoard.needleFadeAt) / FADE_MS) : 0);
	// the first cell is reached after one cell-time (the needle comes in from her hand), then one cell each
	const drawn = $derived(needlePoints.length ? cutLine(needlePoints, Math.max(0, Math.min(needleRun - 1, needlePoints.length - 1)) * S) : []);
	const tip = $derived.by(() => {
		const origin = bloomBoard.needle?.from;
		if (!needlePoints.length || needleRun < 0) return null;
		if (needleRun >= 1) return drawn[drawn.length - 1];
		const to = needlePoints[0];
		const from = origin && !reduced ? toBoard(origin) : { x: to.x + S * 0.9, y: to.y - S * 0.9 };
		const t = easeOut(clamp(needleRun));
		return { x: from.x + (to.x - from.x) * t, y: from.y + (to.y - from.y) * t - Math.sin(Math.PI * t) * S * 0.3 };
	});
	const working = $derived(needleRun >= 1 && needleRun < needlePoints.length);
	const lift = $derived(clamp((needleRun - needlePoints.length) / 1.1));
	function drawInkedLine(g: PixiGraphics) {
		if (!bloomBoard.needle || needleFade >= 1) return;
		const alpha = 1 - needleFade;
		needlePoints.forEach((p, n) => {
			const since = needleRun - 1 - n;
			if (since < 0) return;
			const spread = easeOut(clamp(since / 1.5));
			inkBlot(g, p.x, p.y, S * (0.2 + 0.36 * spread), n + 1, LINE_COLOR, alpha * 0.55 * (1 - spread));
		});
		inkLine(g, drawn, S * 0.075, LINE_COLOR, alpha, needleFade);
	}

	const shade = (color: number, k: number) => {
		const part = (shift: number) => Math.min(255, Math.round(((color >> shift) & 255) * k)) << shift;
		return part(16) | part(8) | part(0);
	};
	// ---- Ruby: colour floods -----------------------------------------------------------------------------
	function drawFloods(g: PixiGraphics) {
		for (const f of bloomBoard.floods) {
			const age = (now - f.at) / f.k;
			if (age < 0 || age > FLOOD_COVER_MS + FLOOD_CLEAR_MS) continue;
			const cover = easeOut(clamp(age / FLOOD_COVER_MS));
			const dry = clamp((age - FLOOD_COVER_MS) / FLOOD_CLEAR_MS);
			const x = cx(f.cell.reel), y = cy(f.cell.row), seed = f.cell.reel * 5 + f.cell.row;
			const color = INK_COLOR[f.to] ?? LINE_COLOR;
			const alpha = (1 - dry) ** 1.4;
			// wet pigment: a dark rim, the colour inside it, a second pass that never lines up with the first
			const r = S * (0.52 * cover + 0.05 * dry);
			inkBlot(g, x, y, r, seed, shade(color, 0.42), alpha * 0.95);
			inkBlot(g, x + S * 0.015, y - S * 0.02, r * 0.88, seed + 3, color, alpha);
			inkBlot(g, x - S * 0.06, y + S * 0.05, r * 0.62, seed + 8, shade(color, 1.28), alpha * 0.4);
			if (reduced) continue;
			// a few small drops thrown clear of the edge
			for (let i = 0; i < 5; i++) {
				const a = seed * 1.7 + i * 1.256 + (i % 2) * 0.3;
				const d = S * (0.34 + (0.2 + (i % 3) * 0.05) * cover);
				inkBlot(g, x + Math.cos(a) * d, y + Math.sin(a) * d, S * (0.022 + (i % 3) * 0.013) * cover, seed + i, color, alpha);
			}
		}
	}
</script>

<BoardContainer>
	{#if lockAlpha > 0}
		<Graphics draw={drawFilm} alpha={lockAlpha} eventMode="none" />
	{/if}
	<Graphics draw={drawFloods} eventMode="none" />
	<Graphics draw={drawInkedLine} eventMode="none" />
	{#if tip && lift < 1}
		<Graphics
			x={tip.x + (working && !reduced ? Math.sin(now * 0.19) * 1.6 : 0) + lift * S * 0.5}
			y={tip.y + (working && !reduced ? Math.cos(now * 0.23) * 2.2 : 0) - lift * S * 0.6}
			alpha={1 - lift}
			draw={(g) => drawNeedle(g, S, LINE_COLOR)}
			eventMode="none"
		/>
	{/if}
</BoardContainer>
