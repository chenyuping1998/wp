<script lang="ts" module>
	import { Rectangle, Texture } from 'pixi.js';

	/** the four painted strokes on ypBgWaves.png (lifted off the plates by new-games/yacht-party/qa/v23-1226/tools/lift_glints.py) */
	const FRAMES = [
		[6, 6, 366, 26],
		[6, 38, 261, 24],
		[6, 68, 222, 24],
		[6, 98, 174, 18],
	] as const;
	// cut once and kept: they share the loaded sheet's source. Destroying a texture source while the scene changes froze
	// Rap Sheet v38 (Pixi 8.8.1, `_resourceId`), so nothing here is ever destroyed but the sprites.
	let cut: { sheet: Texture; shapes: Texture[] } | null = null;
	const shapesOf = (sheet: Texture) => {
		if (cut?.sheet !== sheet) cut = { sheet, shapes: FRAMES.map(([x, y, w, h]) => new Texture({ source: sheet.source, frame: new Rectangle(x, y, w, h) })) };
		return cut.shapes;
	};
</script>

<script lang="ts">
	/**
	 * v23 (2026-12-26; Tunnel Teller's sixth review: "The background is too static"): the sea rolls. Swells are born small
	 * at the horizon and come toward the viewer, growing: each is one of the plate's own painted strokes, drawn three
	 * times in flat poster colours - a dark trough, a lighter swell, the cream crest. The still strokes they replace were
	 * taken off the plates.
	 *
	 * Every stroke stays whole inside `box` (screen px; it may only run off the screen's own edge), so nothing slips
	 * behind the board or a figure (house-rules C2). Plain pixi sprites on the scene's clock, a fixed number of them.
	 */
	import { Container, Sprite } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { clock } from '../game/clock.svelte';
	import type { Box } from '../game/backgroundScene';

	type Props = {
		box: Box;
		/** screen y of the horizon and of the nearest water: the perspective the swells follow */
		horizon: number;
		near: number;
		/** screen px per plate px */
		scale: number;
		count: number;
		/** seconds from the horizon to the viewer */
		period: number;
		/** the three colours: trough, swell, crest */
		tints: [number, number, number];
		screenW: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	const root = new Container();
	root.label = 'sea-swell';
	const under = new Container();
	const body = new Container();
	const crest = new Container();
	root.addChild(under, body, crest);
	parent.addToParent(root);

	const shapes = shapesOf((app.stateApp.loadedAssets?.ypBgWaves as Texture | undefined) ?? Texture.EMPTY);
	const make = (layer: Container) => {
		const s = new Sprite(shapes[0]);
		s.anchor.set(0.5);
		layer.addChild(s);
		return s;
	};
	const MAX = 40;
	const waves = Array.from({ length: MAX }, () => ({ under: make(under), body: make(body), crest: make(crest) }));

	const frac = (n: number) => n - Math.floor(n);
	const hash = (n: number) => frac(Math.sin(n * 127.1 + 311.7) * 43758.5453);
	const smooth = (a: number, b: number, v: number) => {
		const u = Math.max(0, Math.min(1, (v - a) / (b - a)));
		return u * u * (3 - 2 * u);
	};
	const GOLD = 0.61803399;
	/** how fast the rows open up toward the viewer */
	const DEPTH = 1.7;

	$effect(() => {
		const t = clock.now / 1000;
		const { box, horizon, near, scale, count, period, tints, screenW } = props;
		const W = box.x1 - box.x0, H = box.y1 - box.y0;
		const depthAt = (y: number) => Math.max(0, Math.min(1, (y - horizon) / Math.max(1, near - horizon))) ** (1 / DEPTH);
		const u0 = depthAt(box.y0), u1 = depthAt(box.y1);
		const on = W > 40 && H > 14 ? Math.min(MAX, count) : 0;
		for (let i = 0; i < MAX; i++) {
			const w = waves[i];
			if (i >= on) {
				w.under.visible = w.body.visible = w.crest.visible = false;
				continue;
			}
			const life = t / period + i / on;
			const n = Math.floor(life), v = life - n;
			const id = i + n * on;
			const shape = FRAMES[Math.floor(hash(id * 3.7) * 4)];
			const tex = shapes[FRAMES.indexOf(shape)];
			const u = u0 + (u1 - u0) * v;
			const y = horizon + (near - horizon) * u ** DEPTH;
			const k = 0.24 + 0.86 * u;
			const swell = 0.82 + 0.18 * Math.sin(t * 1.9 + i * 2.4);
			const a = smooth(0, 0.12, v) * (1 - smooth(0.9, 1, v));
			const width = Math.min(W * 0.94, shape[2] * scale * k * (0.95 + 0.45 * hash(id * 5.3)));
			const slide = Math.sin(t * 0.55 + i * 1.7) * 16 * scale * k;
			// the left edge may run off the screen, never past the box's other sides
			const half = (width * 1.1) / 2;
			const lo = box.x0 <= 0 ? box.x0 - half * 0.5 : box.x0 + half;
			const hi = box.x1 >= screenW ? box.x1 + half * 0.5 : box.x1 - half;
			const x = Math.max(Math.min(lo, hi), Math.min(hi, lo + (hi - lo) * frac(id * GOLD + 0.17) + slide));
			const thick = shape[3] * scale * k;
			const show = (s: Sprite, dx: number, dy: number, sw: number, sh: number, tint: number) => {
				s.visible = a > 0.01;
				s.texture = tex;
				s.position.set(x + dx, y + dy);
				s.width = sw;
				s.height = Math.max(0.5, sh);
				s.tint = tint;
				s.alpha = a;
			};
			show(w.under, width * 0.03, thick * 0.95, width * 1.06, thick * 2.3 * swell, tints[0]);
			show(w.body, 0, -thick * 0.1, width * 1.1, thick * 2.7 * swell, tints[1]);
			show(w.crest, -width * 0.03, -thick * 0.45, width * (0.62 + 0.26 * swell), thick * (0.5 + 0.35 * swell), tints[2]);
		}
	});
</script>
