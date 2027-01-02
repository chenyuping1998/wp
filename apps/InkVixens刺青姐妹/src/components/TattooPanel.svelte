<script lang="ts">
	// The back piece of the free spins (2027-01-02 math): a stencil of five panels, ten segments each. Every winning line
	// inks one segment; a finished panel fills with colour and kicks once; all five make the Masterpiece (wins x5).
	// Placeholder drawing in code - the painted back piece replaces drawStencil / drawColour when its art arrives.
	import { onDestroy } from 'svelte';
	import { MainContainer } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { Container, Graphics, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import config from '../game/config';
	import { bloomBoard, INK_COLOR, PANEL_MS } from '../game/bloomBoard.svelte';
	import { cutLine, inkLine, type Pt } from '../game/inkStroke';
	import { SYMBOL_SIZE } from '../game/constants';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { getContext } from '../game/context';

	const context = getContext();
	const PANELS = config.panels, LINES = config.panelLines;
	const COLORS = ['H4', 'H3', 'H2', 'H1', 'H3'].map((s) => INK_COLOR[s]);
	let show = $state(false);
	context.eventEmitter.subscribeOnMount({
		freeSpinCounterShow: () => (show = true),
		freeSpinCounterHide: () => (show = false),
	});

	// Beside the board under the spin counter; in portrait, over the board to the right of the counter.
	const box = $derived.by(() => {
		const layout = context.stateLayoutDerived.mainLayout();
		const board = context.stateGameDerived.boardLayout();
		const type = context.stateLayoutDerived.layoutType();
		const half = board.width * board.scale * 0.64;
		const rail = board.x - half;
		const frameTop = board.y - board.height * board.scale * 0.64;
		if (type === 'portrait' || rail < 120) {
			const left = board.x + SYMBOL_SIZE * 1.6;
			const h = Math.min(SYMBOL_SIZE * 2.1, frameTop - 24);
			return { x: left, y: frameTop - h - 12, w: Math.max(90, layout.width - left - 14), h };
		}
		const counter = Math.min(SYMBOL_SIZE * 2.65, rail - 32) / (824 / 622);
		const y = layout.height * 0.05 + counter + 10;
		const w = Math.min(rail - 28, SYMBOL_SIZE * 2);
		// the bar's buy tile stands in the same corner: end above it
		return { x: (rail - w) / 2, y, w, h: Math.max(120, layout.height * 0.605 - y) };
	});

	// one serpentine, top to bottom: panel n is the n-th bend, so the whole piece reads as a single animal
	const art = $derived({ x: box.w * 0.14, y: box.h * 0.15, w: box.w * 0.72, h: box.h * 0.66 });
	const panelPath = (n: number): Pt[] => {
		const side = n % 2 ? -1 : 1;
		const h = art.h / PANELS;
		return Array.from({ length: 41 }, (_, i) => {
			const t = i / 40;
			return {
				x: art.x + art.w / 2 + side * Math.sin(Math.PI * t) * art.w * (0.47 - 0.05 * n),
				y: art.y + h * (n + t - 0.16 * Math.sin(Math.PI * 2 * t)),
			};
		});
	};
	const paths = $derived(Array.from({ length: PANELS }, (_, n) => panelPath(n)));
	const lengthOf = (points: Pt[]) => points.slice(1).reduce((sum, p, i) => sum + Math.hypot(p.x - points[i].x, p.y - points[i].y), 0);

	// the fill of a finished panel spreads once, then stays
	let now = $state(0);
	let raf = 0;
	const run = (t: number) => {
		now = t;
		raf = t < bloomBoard.tattoo.panelAt + PANEL_MS ? requestAnimationFrame(run) : 0;
	};
	$effect(() => {
		if (bloomBoard.tattoo.panelAt && !raf) raf = requestAnimationFrame(run);
	});
	onDestroy(() => cancelAnimationFrame(raf));
	const age = $derived(bloomBoard.tattoo.panelAt ? Math.max(0, Math.min(1, (now - bloomBoard.tattoo.panelAt) / PANEL_MS)) : 1);
	const kick = $derived(1 + 0.07 * Math.sin(Math.PI * Math.min(1, age * 2.2)) * (age < 0.46 ? 1 : 0));

	function draw(g: PixiGraphics) {
		const { inked, level } = bloomBoard.tattoo;
		const w = Math.max(4, art.w * 0.045);
		g.roundRect(0, 0, box.w, box.h, 12).fill({ color: 0x0e1316, alpha: 0.78 }).stroke({ color: 0x6fe0cf, width: 1.6, alpha: 0.55 });
		paths.forEach((points, n) => {
			// finished panels: the bend is coloured in
			if (n < level) {
				const t = n === level - 1 ? 1 - (1 - age) ** 3 : 1;
				const middle = { x: (points[0].x + points[40].x) / 2, y: (points[0].y + points[40].y) / 2 };
				g.poly(points.map((p) => ({ x: middle.x + (p.x - middle.x) * t, y: middle.y + (p.y - middle.y) * t })))
					.fill({ color: COLORS[n % COLORS.length], alpha: 0.9 });
			}
			// the stencil, then the ink over it
			g.moveTo(points[0].x, points[0].y);
			for (const p of points.slice(1)) g.lineTo(p.x, p.y);
			g.stroke({ color: 0x6fe0cf, width: w * 0.4, alpha: 0.45 });
			const part = Math.max(0, Math.min(1, (inked - n * LINES) / LINES));
			if (part > 0) inkLine(g, cutLine(points, lengthOf(points) * part), w, 0xe9d9c2);
		});
	}
	const level = $derived(bloomBoard.tattoo.level);
	const done = $derived(level >= PANELS);
	const style = $derived((size: number, fill: number) => ({ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: size, fill }));
	const size = $derived(Math.min(box.w * 0.125, box.h * 0.085));
</script>

<MainContainer>
	<FadeContainer {show} x={box.x + box.w / 2} y={box.y + box.h / 2}>
		<Container pivot={{ x: box.w / 2, y: box.h / 2 }} scale={kick}>
			<Graphics {draw} />
			<Text anchor={0.5} x={box.w / 2} y={box.h * 0.07} text="BACK PIECE" style={style(size, 0x6fe0cf)} />
			<Text
				anchor={0.5}
				x={box.w / 2}
				y={box.h * 0.91}
				text={done ? `MASTERPIECE ${bloomBoard.tattoo.multiplier}×` : `${level} / ${PANELS} PANELS`}
				style={style(done ? size * 0.92 : size, done ? 0xffd27a : 0xf4e6d2)}
			/>
		</Container>
	</FadeContainer>
</MainContainer>
