<script lang="ts">
	// One layer of the win signal (game/winLight.ts):
	//   under  signal rings, ground shock rings and the neon traces along the way
	//          (mount in Board.svelte right after WinScrim: on the dimmed losing
	//          cells, under the winning symbols, so the symbols stay on top)
	//   over   the neon underline under the ways plate (WinWays' BoardContainer)
	//   score  the underline under the big amount (Win.svelte)
	// All draw in their parent's space.
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Container as PixiContainer, Rectangle, Sprite as PixiSprite, Texture } from 'pixi.js';
	import { SYMBOL_SIZE, REEL_PADDING } from '../game/constants';
	import { BOOK, LINE_DRAW, RING_GAP, RING_MS, holdFade, winLight, type Cell, type LightItem } from '../game/winLight';

	type Props = {
		layer: 'under' | 'over' | 'score';
		/** the glow colour (cores stay white) */
		tint: number;
		/** overall strength */
		strength?: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	// same formulas as WinScrim / getSymbolX: a cell's centre in board space
	const centre = (c: Cell) => ({ x: SYMBOL_SIZE * (c.reel + REEL_PADDING), y: SYMBOL_SIZE * (c.row - 0.5) });
	const easeOut = (u: number) => 1 - Math.pow(1 - u, 3);
	const smooth = (u: number) => u * u * (3 - 2 * u);
	const layerOf = (it: LightItem) => (it.kind === 'score' ? 'score' : it.kind === 'flare' ? 'over' : 'under');

	onMount(() => {
		const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, Texture>;
		const cut = (key: string, b: (typeof BOOK)[keyof typeof BOOK]) => {
			const atlas = assets[key];
			return atlas ? Array.from({ length: b.n }, (_, i) => new Texture({ source: atlas.source, frame: new Rectangle((i % b.cols) * b.w, Math.floor(i / b.cols) * b.h, b.w, b.h) })) : [];
		};
		const neon = { core: cut('signalNeon', BOOK.neon), glow: cut('signalNeonGlow', BOOK.neon) };
		const head = { core: cut('signalNeonHead', BOOK.head), glow: cut('signalNeonHeadGlow', BOOK.head) };
		const ring = assets.signalRing, shock = assets.signalShock;

		const root = new PixiContainer();
		root.label = `win signal ${props.layer}`;
		parent.addToParent(root);
		const pool: PixiSprite[] = [];
		let used = 0;
		const sprite = (tex: Texture, tint: number | null, anchorX = 0.5) => {
			const s = pool[used] ?? (pool[used] = root.addChild(new PixiSprite()));
			used++;
			s.visible = true;
			s.texture = tex;
			s.anchor.set(anchorX, 0.5);
			s.rotation = 0;
			s.alpha = 1;
			s.scale.set(1);
			s.blendMode = 'add';
			s.tint = tint ?? 0xffffff;
			return s;
		};
		/** neon tube from (x,y) along angle `ang` for `len` px */
		const tube = (x: number, y: number, ang: number, len: number, thick: number, frame: number, alpha: number) => {
			if (len < 2 || !neon.core.length) return;
			for (const [tex, tint, a] of [[neon.glow[frame], props.tint, 0.9], [neon.core[frame], null, 1]] as const) {
				if (!tex) continue;
				const s = sprite(tex, tint, 0);
				s.position.set(x, y);
				s.rotation = ang;
				s.width = len;
				s.height = thick;
				s.alpha = alpha * a;
			}
		};
		const tip = (x: number, y: number, ang: number, size: number, frame: number, alpha: number) => {
			for (const [tex, tint] of [[head.glow[frame], props.tint], [head.core[frame], null]] as const) {
				if (!tex) continue;
				const s = sprite(tex, tint);
				s.position.set(x, y);
				s.rotation = ang;
				s.setSize(size);
				s.alpha = alpha;
			}
		};

		const update = () => {
			used = 0;
			const now = performance.now();
			const strength = props.strength ?? 1;
			const neonFrame = Math.floor((now / 1000) * BOOK.neon.fps) % BOOK.neon.n;
			const headFrame = Math.floor((now / 1000) * BOOK.head.fps) % BOOK.head.n;
			for (const it of winLight.items) {
				if (layerOf(it) !== props.layer) continue;
				if (it.kind === 'glow') {
					// two rings leave the symbol a beat apart, grow and thin out
					if (!ring) continue;
					const p = centre(it.cell);
					for (let k = 0; k < 2; k++) {
						const u = (now - it.at - k * RING_GAP) / RING_MS;
						if (u < 0 || u >= 1) continue;
						const e = easeOut(u);
						const s = sprite(ring, props.tint);
						s.position.set(p.x, p.y);
						s.setSize(SYMBOL_SIZE * (0.62 + 1.05 * e) * (k ? 0.92 : 1));
						s.alpha = strength * (it.alpha ?? 1) * (k ? 0.6 : 1) * Math.min(1, u / 0.12) * (1 - smooth(u));
					}
				} else if (it.kind === 'impact') {
					// flat ring on the ground under the landing symbol
					if (!shock) continue;
					const u = (now - it.at) / it.dur;
					if (u < 0 || u >= 1) continue;
					const e = easeOut(u);
					const s = sprite(shock, props.tint);
					s.position.set(it.x, it.y);
					s.width = it.width * (0.55 + 0.75 * e);
					s.height = s.width * 0.3;
					s.alpha = strength * it.alpha * Math.min(1, u / 0.1) * (1 - u);
				} else if (it.kind === 'bead') {
					// neon trace from one winning cell to the next, then held
					const run = now - it.at;
					if (run < 0) continue;
					const a = centre(it.from), b = centre(it.to);
					const dx = b.x - a.x, dy = b.y - a.y, dist = Math.hypot(dx, dy), ang = Math.atan2(dy, dx);
					const u = Math.min(1, run / Math.max(1, it.dur));
					const e = u < 0.5 ? 2 * u * u : 1 - 2 * (1 - u) * (1 - u);
					const fade = holdFade(it, now);
					if (fade <= 0) continue;
					// start and stop just outside the symbols' hearts so the tube reads between them
					const inset = SYMBOL_SIZE * 0.2;
					const len = Math.max(0, (dist - inset * 2) * e);
					const sx = a.x + Math.cos(ang) * inset, sy = a.y + Math.sin(ang) * inset;
					tube(sx, sy, ang, len, SYMBOL_SIZE * 0.2, neonFrame, strength * 0.85 * fade);
					if (u < 1) tip(sx + Math.cos(ang) * len, sy + Math.sin(ang) * len, ang, SYMBOL_SIZE * 0.3, headFrame, strength * fade);
				} else {
					// flare / score: underline drawn outward from the centre
					const run = now - it.at;
					if (run < 0) continue;
					const fade = holdFade(it, now);
					if (fade <= 0) continue;
					const u = easeOut(Math.min(1, run / LINE_DRAW));
					const half = (it.width / 2) * u;
					const thick = Math.min(SYMBOL_SIZE * 0.2, it.width * 0.05);
					tube(it.x, it.y, 0, half, thick, neonFrame, strength * fade);
					tube(it.x, it.y, Math.PI, half, thick, (neonFrame + 5) % BOOK.neon.n, strength * fade);
					if (u < 1) {
						tip(it.x + half, it.y, 0, thick * 1.6, headFrame, strength * fade);
						tip(it.x - half, it.y, Math.PI, thick * 1.6, headFrame, strength * fade);
					}
				}
			}
			for (let i = used; i < pool.length; i++) pool[i].visible = false;
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			ticker.remove(update);
			root.destroy({ children: true });
			for (const t of [...neon.core, ...neon.glow, ...head.core, ...head.glow]) t.destroy(false);
		};
	});
</script>
