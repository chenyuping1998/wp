<script lang="ts">
	/**
	 * One backdrop scene: the plate plus every layer that moves on it, laid out in
	 * the PLATE's own coordinates (game/sceneLayout.ts). Review 2026-11-13: "The
	 * background is too static." — until then the plate never moved at all
	 * (OVERSCAN 1.00) and the only life was StudioLife's sign and pigeon.
	 *
	 * Ported from Wild Alchemy's SceneLife (approved 11-13): plain pixi objects on
	 * one container, updated on our own frame clock, rebuilt only when the scene,
	 * orientation, crop or plate texture changes.
	 *
	 * Things that sit against the UI (the studio sign the free-spin ticket lines up
	 * under, the pigeon walking above the bet bar) stay in StudioLife, in main-layout
	 * units. Everything registered to the drawing lives here.
	 *
	 * Layer kinds (`kind`):
	 *   sprite   a still object (only there because it is its own layer)
	 *   swing    hangs from its anchor and rocks (pendant lamps); `cone` adds the
	 *            lamp's flat light wedge, which flickers
	 *   sway     stands on its anchor and bends (plants)
	 *   spin     turns about its anchor (tape reels, records); `squash` flattens it
	 *            into a turntable ellipse; `burst` = fast rewind every n s
	 *   blink    `keys` = [off, on]; `pattern` beacon | neon
	 *   rise     steam / smoke puffs drifting up and fading
	 *   drift    clouds sliding across `dx` and wrapping
	 *   wave     code-drawn signal trace inside a screen quad
	 *   needles  code-drawn VU needles inside meter windows
	 *   cone     a free light wedge (for a lamp painted into the plate)
	 *   beam     a searchlight wedge sweeping about its foot
	 *   rings    signal arcs spreading from a point
	 *   rain     streak sprites sliding down inside a window rect
	 *   bulbs    a sagging string of bulbs, each twinkling
	 *   fan      a ceiling fan's flat shadow turning over the room (`rpm`, `count` blades, `radius`, `squash`); ink, so
	 *            it never puts a pale light behind the cast
	 *   shade    cloud shadows: flat ink shapes crossing `rect`, wrapping
	 *   hall     a lit corridor window (`rect`): the light breathes, a shadow walks past every `period` s
	 * Code-drawn light is FLAT (one colour, one alpha): the screenprint plate has
	 * painted light streaks, never glows (ART_BRIEF §0).
	 */
	import { Container, Graphics, Matrix, Sprite, Text, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onMount, untrack } from 'svelte';

	import layout from '../game/sceneLayout';
	import { GAME_FONT } from '../game/fonts';

	type SceneName = 'mg' | 'fg';
	type Orient = 'land' | 'port';
	type Props = {
		scene: SceneName;
		orient: Orient;
		/** plate key actually drawn and its size in plate units */
		plateKey: string;
		plateW: number;
		plateH: number;
		/** plate origin and scale on screen (canvas px) */
		x: number;
		y: number;
		scale: number;
		/** plate units the cover fit crops off the left / right edge (landscape) */
		cropL: number;
		cropR: number;
		/** the board frame's top edge on screen (canvas px); layers with
		 *  `aboveBoard` keep clear of it */
		boardTop?: number;
		active: boolean;
	};
	const props: Props = $props();

	type Cone = { x?: number; y?: number; len: number; top: number; bottom: number; angle?: number; color?: number; alpha?: number };
	type Layer = {
		kind: string;
		key?: string;
		keys?: string[];
		only?: Orient;
		edge?: 'l' | 'r';
		x?: number;
		y?: number;
		s?: number;
		ax?: number;
		ay?: number;
		amp?: number;
		period?: number;
		phase?: number;
		rpm?: number;
		squash?: number;
		burst?: number[];
		pattern?: string;
		duty?: number;
		dx?: number;
		dist?: number;
		copies?: number;
		alpha?: number;
		color?: number;
		ink?: number;
		quad?: number[];
		meters?: number[][];
		cone?: Cone;
		len?: number;
		top?: number;
		bottom?: number;
		angle?: number;
		radius?: number;
		count?: number;
		rect?: number[];
		/** beam: blended as light (screen) */
		screen?: boolean;
		speed?: number;
		points?: number[];
		sag?: number;
		/** blink: words printed on the lit face (a light box); they dim with the light */
		label?: { lines: string[]; x?: number; y?: number; size?: number[]; color?: number };
		/** portrait: a shorter screen brings the board frame up over the plate
		 *  (9:16 puts it ~180 plate units higher than 425x812). Keep the layer's
		 *  bottom `gap` above the frame: move it up, no higher than `minY`, then
		 *  shrink it about its anchor down to `minScale`, else leave it out
		 *  (self-check 2026-11-14: the light box sat half behind the board at 375x667). */
		aboveBoard?: { gap?: number; minY?: number; minScale?: number };
	};
	type Scene = { layers: Layer[] };
	const SCENES = layout as unknown as Record<SceneName, Scene>;

	const app = getContextApp();
	const parent = getContextParent();
	const root = new Container();
	root.label = `ss-scene-${props.scene}`;
	parent.addToParent(root);

	const TAU = Math.PI * 2;
	const DEG = Math.PI / 180;
	const frac = (n: number) => n - Math.floor(n);
	const hash = (n: number) => frac(Math.sin(n * 127.1 + 311.7) * 43758.5453);
	const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
	const smooth = (t: number) => {
		const u = Math.max(0, Math.min(1, t));
		return u * u * (3 - 2 * u);
	};
	/** a lamp's flicker: mostly steady, a slow breath, now and then a quick dip */
	const flicker = (t: number, seed: number) => {
		const breath = 0.86 + 0.1 * Math.sin(t * 1.3 + seed) + 0.04 * Math.sin(t * 3.7 + seed * 2);
		const slot = Math.floor(t / 0.11);
		const dip = hash(seed + slot) > 0.985 ? 0.45 : 1;
		return breath * dip;
	};

	type Actor = (t: number, dt: number) => void;

	const wedge = (g: Graphics, c: Cone) => {
		const h = c.len;
		g.clear();
		g.poly([-c.top / 2, 0, c.top / 2, 0, c.bottom / 2, h, -c.bottom / 2, h]).fill({ color: c.color ?? 0xf3ead0, alpha: 1 });
	};

	const build = (scene: Scene, orient: Orient, crop: { l: number; r: number }, tex: (key: string) => Texture | undefined): Actor[] => {
		root.removeChildren().forEach((c) => c.destroy({ children: true }));
		const actors: Actor[] = [];
		const missing: string[] = [];
		const sprite = (key: string, ax = 0.5, ay = 0.5) => {
			const t = tex(key);
			if (!t) missing.push(key);
			const s = new Sprite(t ?? Texture.EMPTY);
			s.anchor.set(ax, ay);
			return s;
		};

		const plate = sprite(props.plateKey, 0, 0);
		plate.width = props.plateW;
		plate.height = props.plateH;
		root.addChild(plate);

		const shiftX = (layer: Layer) => {
			const x = layer.x ?? 0;
			if (orient !== 'land' || !layer.edge) return x;
			return layer.edge === 'l' ? x + crop.l : x - crop.r;
		};

		const fits: { holder: Container; layer: Layer }[] = [];
		scene.layers.forEach((layer, index) => {
			if (layer.only && layer.only !== orient) return;
			// art not delivered yet: the layer waits in the JSON and is skipped
			if (layer.key && !tex(layer.key)) return;
			if (layer.keys && layer.keys.some((k) => !tex(k))) return;
			const seed = index * 7.13 + (props.scene === 'fg' ? 101 : 0);
			const period = layer.period ?? 2;
			const w = TAU / period;
			const ph = (layer.phase ?? 0) * TAU;
			const holder = new Container();
			holder.label = `${layer.kind}:${layer.key ?? index}`;
			holder.position.set(shiftX(layer), layer.y ?? 0);
			root.addChild(holder);
			if (layer.aboveBoard) fits.push({ holder, layer });
			const s = layer.s ?? 1;

			switch (layer.kind) {
				case 'sprite': {
					const node = sprite(layer.key!, layer.ax ?? 0.5, layer.ay ?? 0.5);
					node.scale.set(s);
					holder.addChild(node);
					return;
				}
				case 'swing': {
					// pivot = the hook (anchor at the top); the light hangs off the bulb
					let light: Graphics | null = null;
					if (layer.cone) {
						light = new Graphics();
						wedge(light, layer.cone);
						light.position.set(layer.cone.x ?? 0, layer.cone.y ?? 0);
						light.rotation = (layer.cone.angle ?? 0) * DEG;
						holder.addChild(light);
					}
					const node = sprite(layer.key!, layer.ax ?? 0.5, layer.ay ?? 0);
					node.scale.set(s);
					holder.addChild(node);
					const amp = (layer.amp ?? 2.5) * DEG;
					const top = layer.cone?.alpha ?? 0.14;
					actors.push((t) => {
						holder.rotation = amp * Math.sin(w * t + ph);
						if (light) light.alpha = top * flicker(t, seed);
					});
					return;
				}
				case 'sway': {
					const node = sprite(layer.key!, layer.ax ?? 0.5, layer.ay ?? 1);
					node.scale.set(s);
					holder.addChild(node);
					const amp = (layer.amp ?? 1.5) * DEG;
					actors.push((t) => {
						const a = w * t + ph;
						holder.rotation = amp * Math.sin(a);
						// the top lags the stem: a little skew the other way
						holder.skew.x = -amp * 0.6 * Math.sin(a - 0.9);
					});
					return;
				}
				case 'spin': {
					const node = sprite(layer.key!, 0.5, 0.5);
					node.scale.set(s);
					holder.addChild(node);
					holder.scale.y = layer.squash ?? 1;
					const rate = ((layer.rpm ?? 33) / 60) * TAU;
					const [every, dur] = layer.burst ?? [0, 0];
					let angle = hash(seed) * TAU;
					actors.push((t, dt) => {
						let k = 1;
						if (every > 0) {
							const p = (t + hash(seed) * every) % every;
							// a rewind: ease up to 6x and back down
							if (p < dur) k = 1 + 5 * Math.sin((Math.PI * p) / dur) ** 2;
						}
						angle += rate * k * dt;
						node.rotation = angle;
					});
					return;
				}
				case 'blink': {
					const [offKey, onKey] = layer.keys!;
					const off = sprite(offKey, layer.ax ?? 0.5, layer.ay ?? 0.5);
					const on = sprite(onKey, layer.ax ?? 0.5, layer.ay ?? 0.5);
					off.scale.set(s);
					on.scale.set(s);
					holder.addChild(off, on);
					const words: Text[] = [];
					if (layer.label) {
						const { lines, x = 0, y = 0, size = [40], color = 0x15191f } = layer.label;
						let yy = y;
						lines.forEach((line, i) => {
							const fs = size[i] ?? size[size.length - 1];
							const word = new Text({ text: line, style: { fontFamily: GAME_FONT, fontSize: fs, fill: color } });
							word.anchor.set(0.5);
							word.position.set(x, yy);
							yy += fs * 1.05;
							holder.addChild(word);
							words.push(word);
						});
					}
					const duty = layer.duty ?? 0.5;
					actors.push((t) => {
						let lit: boolean;
						if (layer.pattern === 'neon') {
							// mostly on; every few seconds a short stutter
							const slot = Math.floor(t / 0.08);
							const cycle = Math.floor(t / 5.3 + hash(seed));
							const inStutter = frac(t / 5.3 + hash(seed)) < 0.09;
							lit = !inStutter || hash(seed + slot * 3.1 + cycle) > 0.5;
						} else lit = frac(t / period + (layer.phase ?? 0)) < duty;
						on.alpha = lit ? 1 : 0;
						for (const word of words) word.alpha = lit ? 1 : 0.18;
					});
					return;
				}
				case 'rise': {
					const copies = layer.copies ?? 3;
					const top = layer.alpha ?? 0.8;
					const puffs = Array.from({ length: copies }, (_, i) => {
						const puff = sprite(layer.key!, layer.ax ?? 0.5, layer.ay ?? 1);
						holder.addChild(puff);
						return { puff, i };
					});
					actors.push((t) => {
						for (const { puff, i } of puffs) {
							const p = frac(t / period + i / copies + (layer.phase ?? 0));
							puff.position.set(Math.sin(p * TAU + i * 2) * 6, -(layer.dist ?? 60) * p);
							puff.scale.set(s * (0.7 + 0.4 * p), s * (0.7 + 0.45 * p));
							puff.alpha = top * Math.sin(Math.PI * p) ** 1.3;
						}
					});
					return;
				}
				case 'drift': {
					const node = sprite(layer.key!, 0.5, 0.5);
					node.scale.set(s);
					holder.addChild(node);
					const dx = layer.dx ?? 400;
					actors.push((t) => {
						const p = frac(t / period + (layer.phase ?? 0));
						node.x = dx * p;
						node.alpha = Math.min(1, p / 0.12, (1 - p) / 0.12);
					});
					return;
				}
				case 'wave': {
					// the screen quad: [TLx, TLy, TRx, TRy, BLx, BLy] in plate units;
					// drawn in a 200 x 160 local box mapped onto it
					const [tlx, tly, trx, try_, blx, bly] = layer.quad!;
					const W = 200;
					const H = 160;
					holder.position.set(0, 0);
					const screen = new Container();
					screen.setFromMatrix(new Matrix((trx - tlx) / W, (try_ - tly) / W, (blx - tlx) / H, (bly - tly) / H, tlx, tly));
					holder.addChild(screen);
					const g = new Graphics();
					screen.addChild(g);
					const color = layer.color ?? 0xb8d080;
					const band = layer.rect ?? [0.12, 0.62];
					actors.push((t) => {
						g.clear();
						const y0 = H * band[0];
						const y1 = H * band[1];
						const mid = (y0 + y1) / 2;
						const amp = (y1 - y0) * 0.38;
						// faint grid, then two traces scrolling left; every ~7 s a burst of static
						for (let gx = 20; gx < W; gx += 30) g.moveTo(gx, y0).lineTo(gx, y1);
						g.moveTo(8, mid).lineTo(W - 8, mid);
						g.stroke({ width: 1.2, color, alpha: 0.18 });
						const noisy = frac(t / 7.2 + 0.3) < 0.08;
						for (const [k, a] of [[0, 1], [1, 0.45]] as const) {
							for (let i = 0; i <= 48; i++) {
								const x = 8 + ((W - 16) * i) / 48;
								const u = x / W;
								let v =
									Math.sin(u * 13 - t * 3.1 + k * 1.7) * 0.55 +
									Math.sin(u * 31 - t * 5.3 + k) * 0.25 * (0.6 + 0.4 * Math.sin(t * 0.7 + k)) +
									Math.sin(u * 5 + t * 1.1) * 0.2;
								if (noisy) v += (hash(i * 3.3 + Math.floor(t * 20) + k) - 0.5) * 1.4;
								const y = mid + Math.max(-1, Math.min(1, v)) * amp;
								if (i === 0) g.moveTo(x, y);
								else g.lineTo(x, y);
							}
							g.stroke({ width: k === 0 ? 3 : 2, color, alpha: a });
						}
					});
					return;
				}
				case 'needles': {
					holder.position.set(0, 0);
					const g = new Graphics();
					holder.addChild(g);
					const ink = layer.ink ?? 0x15191f;
					const meters = layer.meters ?? [];
					actors.push((t) => {
						g.clear();
						meters.forEach(([x, y, mw, mh], i) => {
							// a music-ish level: two beats against each other, a fast jitter
							const lvl = Math.max(
								0,
								Math.min(1, 0.45 + 0.28 * Math.sin(t * 4.1 + i * 1.9) + 0.17 * Math.sin(t * 9.7 + i) + 0.1 * (hash(Math.floor(t * 12) + i * 17) - 0.5)),
							);
							const a = (-50 + 100 * lvl) * DEG;
							const px = x + mw / 2;
							const py = y + mh * 0.95;
							const r = mh * 0.85;
							g.moveTo(px, py).lineTo(px + Math.sin(a) * r, py - Math.cos(a) * r);
							g.stroke({ width: Math.max(1.5, mw * 0.05), color: ink });
							g.circle(px, py, Math.max(1.5, mw * 0.06)).fill(ink);
						});
					});
					return;
				}
				case 'cone':
				case 'beam': {
					const g = new Graphics();
					wedge(g, { len: layer.len ?? 200, top: layer.top ?? 40, bottom: layer.bottom ?? 160, color: layer.color });
					g.rotation = (layer.angle ?? 0) * DEG;
					// light only adds: over the moon a plain blue wedge would darken it
					if (layer.screen) g.blendMode = 'screen';
					holder.addChild(g);
					const top = layer.alpha ?? 0.14;
					const amp = (layer.amp ?? 0) * DEG;
					const base = (layer.angle ?? 0) * DEG;
					actors.push((t) => {
						if (layer.kind === 'beam') {
							g.rotation = base + amp * Math.sin(w * t + ph);
							g.alpha = top * (0.85 + 0.15 * Math.sin(t * 2.3 + seed));
						} else g.alpha = top * flicker(t, seed);
					});
					return;
				}
				case 'rings': {
					const g = new Graphics();
					holder.addChild(g);
					const R = layer.radius ?? 160;
					const color = layer.color ?? 0xb8d080;
					const ink = layer.ink ?? 0x15191f;
					const n = layer.count ?? 3;
					const spread = (layer.angle ?? 70) * DEG;
					actors.push((t) => {
						g.clear();
						for (let i = 0; i < n; i++) {
							const p = frac(t / period + i / n);
							const r = 12 + (R - 12) * p;
							const a = Math.sin(Math.PI * p);
							for (const side of [-1, 1]) {
								const c0 = side < 0 ? Math.PI - spread / 2 : -spread / 2;
								g.arc(0, 0, r, c0, c0 + spread).stroke({ width: 7, color: ink, alpha: a * 0.8 });
								g.arc(0, 0, r, c0, c0 + spread).stroke({ width: 4, color, alpha: a });
							}
						}
					});
					return;
				}
				case 'fan': {
					// 12-28 (B22: a tenth of the room moved, and none of the walls): the studio's ceiling fan throws its shadow
					// over the whole room. Its hub is behind the reel case, so what shows is one blade after another crossing
					// the walls and the floor on both sides. One flat ink, hard edges, slow.
					const g = new Graphics();
					const R = layer.radius ?? 1100;
					const n = layer.count ?? 4;
					const half = ((layer.angle ?? 26) * DEG) / 2;
					for (let i = 0; i < n; i++) {
						const a = (TAU * i) / n;
						const at = (r: number, off: number): [number, number] => [Math.cos(a + off) * r, Math.sin(a + off) * r];
						g.poly([...at(R * 0.16, -half * 0.8), ...at(R * 0.96, -half), ...at(R, -half * 0.55), ...at(R, half * 0.55), ...at(R * 0.96, half), ...at(R * 0.16, half * 0.8)]);
					}
					g.fill({ color: layer.ink ?? 0x15191f, alpha: 1 });
					g.alpha = layer.alpha ?? 0.2;
					holder.scale.y = layer.squash ?? 1;
					holder.addChild(g);
					const rate = ((layer.rpm ?? 5) / 60) * TAU;
					actors.push((t) => {
						g.rotation = rate * t + ph;
					});
					return;
				}
				case 'shade': {
					// 12-28: shadows of the clouds over the roof: flat lobes, each its own size, one behind another
					const [rx, ry, rw, rh] = layer.rect!;
					holder.position.set(0, 0);
					const mask = new Graphics().rect(rx, ry, rw, rh).fill(0xffffff);
					holder.addChild(mask);
					const box = new Container();
					box.mask = mask;
					holder.addChild(box);
					const n = layer.count ?? 4;
					const shapes = Array.from({ length: n }, (_, i) => {
						const g = new Graphics();
						const rx0 = (rw / n) * lerp(0.42, 0.62, hash(seed + i * 3.7));
						// lying on the roof: never taller than about half its width (upright screens have a tall floor)
						const ry0 = Math.min(rh * lerp(0.3, 0.44, hash(seed + i * 5.1)), rx0 * 0.5);
						// one outline with humps, so no lobe darkens another
						const pts: number[] = [];
						for (let k = 0; k < 72; k++) {
							const a = (TAU * k) / 72;
							const hump = 0.86 + 0.14 * Math.abs(Math.sin(a * 3.5 + hash(seed + i) * 6));
							pts.push(Math.cos(a) * rx0 * hump, Math.sin(a) * ry0 * hump);
						}
						g.poly(pts).fill({ color: layer.ink ?? 0x15191f });
						g.alpha = layer.alpha ?? 0.22;
						box.addChild(g);
						return g;
					});
					const span = rw * 1.5;
					actors.push((t) => {
						shapes.forEach((g, i) => {
							g.position.set(rx - rw * 0.25 + span * frac(t / period + i / n + (layer.phase ?? 0)), ry + rh * (0.5 + 0.12 * Math.sin(i * 2.1)));
						});
					});
					return;
				}
				case 'hall': {
					// 12-06 (diag vs Sumo: the MG plate's right half — wall, pipes, the studio door — never moved):
					// the corridor behind the door's wired-glass window. Its strip light breathes and now and then
					// someone walks past it, a flat shadow through the frosted glass, alternating direction.
					const [rx, ry, rw, rh] = layer.rect!;
					holder.position.set(0, 0);
					const mask = new Graphics().rect(rx, ry, rw, rh).fill(0xffffff);
					holder.addChild(mask);
					const box = new Container();
					box.mask = mask;
					holder.addChild(box);
					const glow = new Graphics().rect(rx, ry, rw, rh).fill({ color: 0xfff6dc, alpha: 1 });
					box.addChild(glow);
					const fig = new Graphics();
					const hw = rw * 0.42;
					fig.circle(0, 0, hw * 0.78).fill({ color: layer.color ?? 0x3a4060 });
					fig.roundRect(-hw * 1.5, hw * 0.95, hw * 3, rh, hw * 0.9).fill({ color: layer.color ?? 0x3a4060 });
					fig.alpha = layer.alpha ?? 0.55;
					box.addChild(fig);
					const walk = layer.duty ?? 0.3;
					actors.push((t) => {
						glow.alpha = flicker(t, seed) < 0.6 ? 0 : 0.05 + 0.1 * (0.5 + 0.5 * Math.sin(t * 0.9 + seed));
						const n = Math.floor(t / period + (layer.phase ?? 0));
						const p = frac(t / period + (layer.phase ?? 0));
						if (p >= walk) {
							fig.visible = false;
							return;
						}
						const q = p / walk;
						const dir = n % 2 === 0 ? 1 : -1;
						const span = rw + hw * 4;
						fig.visible = true;
						fig.position.set(rx + rw / 2 + dir * (q - 0.5) * span, ry + rh * 0.2 + Math.abs(Math.sin(q * Math.PI * 5)) * 4);
					});
					return;
				}
				case 'rain': {
					const [rx, ry, rw, rh] = layer.rect!;
					holder.position.set(0, 0);
					const mask = new Graphics().rect(rx, ry, rw, rh).fill(0xffffff);
					holder.addChild(mask);
					const box = new Container();
					box.mask = mask;
					holder.addChild(box);
					const keys = layer.keys!;
					const count = layer.count ?? 12;
					const speed = layer.speed ?? 0.6;
					const drops = Array.from({ length: count }, (_, i) => {
						const d = sprite(keys[i % keys.length], 0.5, 0.5);
						d.scale.set(s * lerp(0.7, 1.1, hash(seed + i)));
						box.addChild(d);
						return { d, x: rx + rw * hash(seed + i * 2.7), off: hash(seed + i * 5.1), v: lerp(0.7, 1.3, hash(seed + i * 9.2)) };
					});
					actors.push((t) => {
						for (const r of drops) {
							const p = frac(r.off + (t * speed * r.v) / 1);
							r.d.position.set(r.x - 20 * p, ry - 40 + (rh + 80) * p);
						}
					});
					return;
				}
				case 'bulbs': {
					const [x0, y0, x1, y1] = layer.points!;
					const n = layer.count ?? 9;
					const sag = layer.sag ?? 30;
					holder.position.set(0, 0);
					const wire = new Graphics();
					holder.addChild(wire);
					const pts = Array.from({ length: n }, (_, i) => {
						const u = (i + 0.5) / n;
						return { x: lerp(x0, x1, u), y: lerp(y0, y1, u) + sag * 4 * u * (1 - u) };
					});
					wire.moveTo(x0, y0);
					for (let i = 0; i <= 24; i++) {
						const u = i / 24;
						wire.lineTo(lerp(x0, x1, u), lerp(y0, y1, u) + sag * 4 * u * (1 - u));
					}
					wire.stroke({ width: 3, color: 0x15191f });
					const [offKey, onKey] = layer.keys!;
					const lamps = pts.map((p, i) => {
						const off = sprite(offKey, 0.5, 0);
						const on = sprite(onKey, 0.5, 0);
						for (const b of [off, on]) {
							b.scale.set(s);
							b.position.set(p.x, p.y);
						}
						holder.addChild(off, on);
						return { on, i };
					});
					actors.push((t) => {
						for (const l of lamps) {
							// a chase every 6 s, otherwise lit with the odd dropout
							const chase = frac(t / 6) * n * 2;
							const dark = Math.abs(chase - l.i) < 0.6 || hash(seed + l.i * 3 + Math.floor(t * 2)) > 0.96;
							l.on.alpha = dark ? 0 : 1;
						}
					});
					return;
				}
				default:
					console.warn(`SceneLife: unknown layer kind ${layer.kind}`);
			}
		});
		if (missing.length) console.warn('SceneLife: missing textures', missing);
		if (fits.length && props.boardTop !== undefined) {
			// the frame top in plate units (the drift is a few px; gap covers it)
			const frameTop = (props.boardTop - props.y) / props.scale;
			for (const { holder, layer } of fits) {
				const { gap = 16, minY = -Infinity, minScale = 1 } = layer.aboveBoard!;
				const limit = frameTop - gap;
				const below = holder.getLocalBounds().maxY;
				if (holder.y + below <= limit) continue;
				const y = limit - below;
				if (y >= minY) {
					holder.y = y;
					continue;
				}
				const k = (limit - minY) / below;
				if (k >= minScale) {
					holder.y = minY;
					holder.scale.set(k);
				} else holder.visible = false;
			}
		}
		return actors;
	};

	let actors: Actor[] = [];
	// Deriveds so the per-frame drift (x/y change every frame) never rebuilds the scene.
	const sceneProp = $derived(props.scene);
	const orientProp = $derived(props.orient);
	const plateProp = $derived(props.plateKey);
	const cropL = $derived(Math.round(props.cropL));
	const cropR = $derived(Math.round(props.cropR));
	const boardTop = $derived(props.boardTop === undefined ? undefined : Math.round(props.boardTop));
	let clock = 0;

	$effect(() => {
		const sceneName = sceneProp;
		const orient = orientProp;
		const plateKey = plateProp;
		const crop = { l: cropL, r: cropR };
		void boardTop;
		const assets = app.stateApp.loadedAssets as Record<string, Texture | undefined> | undefined;
		if (!assets?.[plateKey]) return;
		untrack(() => {
			actors = build(SCENES[sceneName], orient, crop, (key) => assets[key]);
			for (const actor of actors) actor(clock, 0);
		});
	});

	$effect(() => {
		root.position.set(props.x, props.y);
		root.scale.set(props.scale);
	});

	onMount(() => {
		let raf = 0;
		let last = performance.now();
		const tick = (now: number) => {
			const dt = Math.min(0.05, (now - last) / 1000);
			last = now;
			if (props.active) {
				clock += dt;
				for (const actor of actors) actor(clock, dt);
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		// root itself is destroyed by addToParent's own unmount
		return () => cancelAnimationFrame(raf);
	});
</script>
