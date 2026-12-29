<script lang="ts">
	/**
	 * One backdrop scene (SPEC §3.1): the base plate plus every delivered object
	 * layer, each with its own slow, continuous motion. Replaces Hard Time's
	 * "crop flame patches out of the flat plate" pass.
	 *
	 * Placement is game/sceneLayout.json, in the 1920x1080 plate space; this
	 * component only maps that space onto the screen (`x`, `y`, `scale` from
	 * Background.svelte) and moves things. Plain pixi objects on one container,
	 * updated on our own frame clock — sixty-odd sprites through reactive props
	 * would re-run Svelte effects every frame for nothing.
	 *
	 * Motions (the `motion.type` of a layer):
	 *   swing    hanging things rock about their top anchor (lantern, herbs,
	 *            pendulum, wind chime); `glowAt` adds a flickering light inside
	 *   flicker  candle / brazier flames stretch and breathe about their base
	 *   glow     the moon breathes, with a soft halo
	 *   twinkle  a big star pulses
	 *   rise     steam / smoke: staggered copies drift up, swell and fade
	 *   bubbles  bubbles rise from a point, grow and pop out
	 *   flutter  the pennant waves from its bracket: a mesh, the wave runs out along the cloth and grows toward the tip
	 *   trunk    a palm trunk leans with the wind, its foot stays put (`swing` with `fronds` is its crown: it rides on the
	 *            trunk's top and every frond bends on its own)
	 *   shade    the shadow of a cloud passing over the ground; with `light`, a pool of light instead (the night game)
	 *   bunting  a rope of pennants between two points: the rope sways, every pennant flaps in its turn
	 *   crowd    the stand: heads bob in a slow wave, then a cheer
	 *   perch    the raven bobs and now and then turns round
	 *   dust     motes / star specks rising slowly through the side bands
	 *   meteor   a shooting star every 8–15 s
	 */
	import { Container, MeshPlane, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onMount, untrack } from 'svelte';

	import layout from '../game/sceneLayout.json';

	type SceneName = 'mg' | 'fg';
	type Orient = 'land' | 'port';
	type Props = {
		scene: SceneName;
		orient: Orient;
		/** plate origin and scale on screen (canvas px) */
		x: number;
		y: number;
		scale: number;
		/** only the visible scene runs its clock */
		active: boolean;
		/** plate px cropped off the left / right edge by the cover fit (no drift) */
		cropL?: number;
		cropR?: number;
		/** paper wash behind the cast, canvas px (Background.svelte): stronger below `split` */
		wash?: { left: number; right: number; top: number; bottom: number; split: number };
	};
	const props: Props = $props();

	type Motion = {
		type: string;
		amp?: number;
		period?: number;
		phase?: number;
		tint?: number;
		glowAt?: number[];
		glowSize?: number;
		dist?: number;
		copies?: number;
		alpha?: number | number[];
		keys?: string[];
		count?: number;
		spread?: number;
		s?: number | number[];
		every?: number[];
		zones?: number[][];
		speed?: number[];
		twinkle?: boolean;
		keyName?: string;
		dur?: number;
		/** drift: [left, right] plate x the object wraps across */
		zone?: number[];
		/** fly: seconds per wing beat */
		flap?: number;
		/** swing: degrees the tips of the fronds bend, each frond in its own time (a palm crown, drawn as a mesh) */
		fronds?: number;
		/** trunk / fronds: plate px the top of the trunk leans over */
		lean?: number;
		/** bunting: the ends of the rope and how far it hangs down between them, plate px */
		from?: number[];
		to?: number[];
		sag?: number;
		/** swing with fronds: squashed to this height and laid on the ground as a shadow */
		shadow?: number;
		/** shade: a pool of light instead of a shadow, going to and fro */
		light?: boolean;
		/** shade: width and height, plate px */
		size?: number[];
		/** crowd: seconds a cheer lasts */
		hold?: number | number[];
	};
	// under: drawn below the cast-band wash (the backdrop behind the cast is
	// knocked back with the plate). fx: mirrored.
	// tint: the day's object in the night's light.
	// maxCrop: left out when the cover fit crops more than this (plate px) off
	// its side — a narrow (4:3) screen, where the object would sit cut at the
	// edge or behind the logo.
	type Layer = { key: string; x?: number; y?: number; ax?: number; ay?: number; s?: number; only?: string; under?: boolean; fx?: boolean; maxCrop?: number; tint?: number; motion?: Motion };
	// wash: the cast-band wash colour (default paper)
	type Scene = { base: string; edgeAnchor?: boolean; wash?: number; layers: Layer[] };
	const SCENES = layout as unknown as Record<SceneName, Scene>;

	const app = getContextApp();
	const parent = getContextParent();
	const root = new Container();
	root.label = `wa-scene-${props.scene}`;
	parent.addToParent(root);

	const TAU = Math.PI * 2;
	const DEG = Math.PI / 180;
	const frac = (n: number) => n - Math.floor(n);
	// deterministic per-index noise, so particles do not reshuffle on a rebuild
	const hash = (n: number) => frac(Math.sin(n * 127.1 + 311.7) * 43758.5453);
	const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
	const range = (v: number | number[] | undefined, fallback: number): [number, number] =>
		Array.isArray(v) ? [v[0], v[1] ?? v[0]] : [v ?? fallback, v ?? fallback];

	type Actor = (t: number, dt: number) => void;

	// one wind for everything that hangs in it (12-25, sixth-review lesson from Tunnel Teller "the background is too
	// static": the palm, its trunk and the flags used to rock a couple of degrees about a point): gusts of 4-9 s
	const gust = (t: number) => 0.72 + 0.28 * Math.sin(t * 0.71) + 0.16 * Math.sin(t * 1.53 + 1);
	const leanAt = (t: number) => (0.35 + 0.65 * Math.sin(t * 1.15)) * gust(t);

	/** a picture as a grid whose points can be moved; `bend` gets each point (px of the picture, from its anchor) */
	const cloth = (texture: Texture, ax: number, ay: number, nx: number, ny: number) => {
		const mesh = new MeshPlane({ texture, verticesX: nx, verticesY: ny });
		const w = texture.width;
		const h = texture.height;
		mesh.pivot.set(ax * w, ay * h);
		const buffer = mesh.geometry.getAttribute('aPosition').buffer;
		const rest = Float32Array.from(buffer.data as Float32Array);
		const bend = (move: (x: number, y: number, out: { x: number; y: number }) => void) => {
			const now = buffer.data as Float32Array;
			const out = { x: 0, y: 0 };
			for (let i = 0; i < rest.length; i += 2) {
				out.x = out.y = 0;
				move(rest[i] - ax * w, rest[i + 1] - ay * h, out);
				now[i] = rest[i] + out.x;
				now[i + 1] = rest[i + 1] + out.y;
			}
			buffer.update();
		};
		return { mesh, bend, w, h };
	};

	// the cast-band wash: over the plate, under every object layer.
	//
	// One smooth paper gradient, not bands. It used to be drawn as 14 vertical
	// strips (a stepped ramp) cut by a horizontal seam at `split`: alpha 0.22
	// above, 0.5 below. The seam was a hard line at 32% of the screen height
	// that cut the window behind the alchemist into two colours — read as a pale
	// panel behind the figure, the thing the house rule forbids (QA 11-11 B7).
	//
	// Now alpha(x, y) = ramp(x) · fall(y), painted once into a small canvas
	// texture and stretched over the band (a gradient survives stretching; it
	// has no edges to blur): ramp eases in from 0 at the housing's edge to full
	// strength toward the cast side; fall eases from the light top value to the
	// strong bottom value across a wide band centred on `split`, so the wall
	// gets paler going down without any line where it changes.
	const PAPER = 0xf2e4c4;
	const WASH_TOP_ALPHA = 0.22;
	const WASH_BOTTOM_ALPHA = 0.5;
	const WASH_FLAT_ALPHA = 0.4; // no split (portrait strip above the housing)
	const smooth = (e0: number, e1: number, v: number) => {
		const t = Math.max(0, Math.min(1, (v - e0) / (e1 - e0)));
		return t * t * (3 - 2 * t);
	};
	const washTextures = new Map<string, Texture>();
	const washTexture = (splitFrac: number, colour: number): Texture => {
		// quantised so a resize does not mint a new texture every frame
		const key = `${colour}:${splitFrac <= 0 ? 'flat' : splitFrac.toFixed(2)}`;
		const cached = washTextures.get(key);
		if (cached) return cached;
		const W = 128;
		const H = 256;
		const canvas = document.createElement('canvas');
		canvas.width = W;
		canvas.height = H;
		const ctx = canvas.getContext('2d')!;
		const img = ctx.createImageData(W, H);
		const r = (colour >> 16) & 255;
		const g = (colour >> 8) & 255;
		const b = colour & 255;
		for (let y = 0; y < H; y++) {
			const v = (y + 0.5) / H;
			const fall =
				splitFrac <= 0
					? WASH_FLAT_ALPHA
					: lerp(WASH_TOP_ALPHA, WASH_BOTTOM_ALPHA, smooth(splitFrac - 0.22, splitFrac + 0.33, v));
			for (let x = 0; x < W; x++) {
				const ramp = smooth(0, 0.65, (x + 0.5) / W);
				const i = (y * W + x) * 4;
				img.data[i] = r;
				img.data[i + 1] = g;
				img.data[i + 2] = b;
				img.data[i + 3] = Math.round(255 * ramp * fall);
			}
		}
		ctx.putImageData(img, 0, 0);
		const texture = Texture.from(canvas);
		texture.source.scaleMode = 'linear';
		washTextures.set(key, texture);
		return texture;
	};
	const washLayer = new Sprite();
	const drawWash = () => {
		const w = props.wash;
		if (!w || w.right <= w.left || w.bottom <= w.top) {
			washLayer.visible = false;
			return;
		}
		const toX = (x: number) => (x - props.x) / props.scale;
		const toY = (y: number) => (y - props.y) / props.scale;
		const splitFrac = w.split > w.top ? (w.split - w.top) / (w.bottom - w.top) : 0;
		washLayer.texture = washTexture(splitFrac, SCENES[props.scene].wash ?? PAPER);
		washLayer.visible = true;
		washLayer.position.set(toX(w.left), toY(w.top));
		washLayer.width = toX(w.right) - toX(w.left) + 1;
		washLayer.height = toY(w.bottom) - toY(w.top);
	};

	// Zones in the plate's middle third only show in portrait (the board covers
	// them in landscape); the side-band zones only in landscape (portrait crops
	// the plate to its middle).
	const isCentre = (z: number[]) => z[0] >= 600 && z[2] <= 1300;

	const build = (
		scene: Scene,
		orient: Orient,
		crop: { l: number; r: number },
		tex: (key: string) => Texture | undefined,
	): Actor[] => {
		root.removeChild(washLayer);
		root.removeChildren().forEach((c) => c.destroy({ children: true }));
		const actors: Actor[] = [];
		const sprite = (key: string, ax = 0.5, ay = 0.5) => {
			const s = new Sprite(tex(key));
			s.anchor.set(ax, ay);
			return s;
		};

		// edge anchoring (landscape only): side objects follow the screen edge
		const anchored = scene.edgeAnchor && orient === 'land';
		const shiftX = (x: number) => (!anchored ? x : x < 600 ? x + crop.l : x > 1300 ? x - crop.r : x);
		const shiftZone = (z: number[]) => {
			const d = shiftX((z[0] + z[2]) / 2) - (z[0] + z[2]) / 2;
			return [z[0] + d, z[1], z[2] + d, z[3]];
		};

		const base = sprite(scene.base, 0, 0);
		base.width = 1920;
		base.height = 1080;
		root.addChild(base);
		const underBox = new Container();
		root.addChild(underBox);
		root.addChild(washLayer);

		scene.layers.forEach((layer, index) => {
			const only = layer.only ?? 'both';
			if (only !== 'both' && only !== orient) return;
			if (layer.maxCrop !== undefined && ((layer.x ?? 0) < 960 ? crop.l : crop.r) > layer.maxCrop) return;
			const m = layer.motion;
			const kind = m?.type ?? 'static';
			const seed = index * 7.13 + (props.scene === 'fg' ? 101 : 0);
			const host = layer.under ? underBox : root;

			// ── particle systems ────────────────────────────────────────────
			if (kind === 'dust' && m?.keys && m.zones) {
				const live = m.zones.filter((z) => isCentre(z) === (orient === 'port')).map(shiftZone);
				const count = Math.round((m.count ?? 12) * (orient === 'land' ? 1 : 0.35));
				const [s0, s1] = range(m.s, 0.4);
				const [v0, v1] = range(m.speed, 12);
				const [a0, a1] = range(m.alpha, 0.7);
				const motes = Array.from({ length: count }, (_, i) => {
					const z = live[i % live.length];
					const node = sprite(m.keys![i % m.keys!.length]);
					// portrait shows the plate ~1.4x larger: keep motes mote-sized
					node.scale.set(lerp(s0, s1, hash(seed + i * 3.1)) * (orient === 'land' ? 1 : 0.55));
					host.addChild(node);
					return {
						node,
						z,
						x0: lerp(z[0], z[2], hash(seed + i * 5.7)),
						y0: lerp(z[1], z[3], hash(seed + i * 9.3)),
						v: lerp(v0, v1, hash(seed + i * 2.9)),
						a: lerp(a0, a1, hash(seed + i * 4.4)),
						ph: hash(seed + i * 6.6) * TAU,
						spin: (hash(seed + i * 8.8) - 0.5) * 0.6,
					};
				});
				actors.push((t) => {
					for (const p of motes) {
						const h = p.z[3] - p.z[1];
						const y = p.z[1] + frac((p.y0 - p.z[1] - p.v * t) / h) * h;
						p.node.position.set(p.x0 + Math.sin(t * 0.45 + p.ph) * 16, y);
						p.node.rotation = t * p.spin;
						// fade at the zone's top and bottom so motes never pop
						const edge = Math.min(1, (y - p.z[1]) / 60, (p.z[3] - y) / 60);
						const tw = m.twinkle ? 0.55 + 0.45 * Math.sin(t * 2.1 + p.ph) : 1;
						p.node.alpha = Math.max(0, edge) * p.a * tw;
					}
				});
				return;
			}

			if (kind === 'meteor' && m?.keyName && m.zones) {
				const node = sprite(m.keyName);
				node.scale.set(range(m.s, 0.4)[0]);
				node.alpha = 0;
				host.addChild(node);
				const zones = m.zones.filter((z) => isCentre(z) === (orient === 'port')).map(shiftZone);
				const [e0, e1] = range(m.every, 10);
				const dur = m.dur ?? 0.9;
				let n = 0;
				let start = 3 + hash(seed) * 4;
				let from = { x: 0, y: 0 };
				// the art's head is at the lower left, its tail up and to the right
				const dir = { x: -0.91, y: 0.41 };
				const travel = 460;
				actors.push((t) => {
					if (t >= start + dur) {
						n += 1;
						start = t + lerp(e0, e1, hash(seed + n * 1.7));
						const z = zones[n % zones.length];
						from = { x: lerp(z[0], z[2], hash(seed + n * 3.3)), y: lerp(z[1], z[3], hash(seed + n * 5.1)) };
					}
					const p = (t - start) / dur;
					if (p < 0 || p > 1) {
						node.alpha = 0;
						return;
					}
					node.position.set(from.x + dir.x * travel * p, from.y + dir.y * travel * p);
					node.alpha = Math.min(1, p / 0.15, (1 - p) / 0.35);
				});
				return;
			}

			if (kind === 'bubbles' && m?.keys) {
				const count = m.count ?? 4;
				const [s0, s1] = range(m.s, 0.08);
				const period = m.period ?? 3;
				const bubbles = Array.from({ length: count }, (_, i) => {
					const node = sprite(m.keys![i % m.keys!.length]);
					host.addChild(node);
					return { node, i };
				});
				actors.push((t) => {
					for (const b of bubbles) {
						const cyc = t / period + b.i / count;
						const p = frac(cyc);
						const k = Math.floor(cyc);
						const jitter = hash(seed + b.i * 13 + k * 7.7) - 0.5;
						b.node.position.set(
							shiftX(layer.x ?? 0) + jitter * (m.spread ?? 40) + Math.sin(p * TAU * 1.5 + b.i) * 5,
							(layer.y ?? 0) - (m.dist ?? 80) * p,
						);
						b.node.scale.set(lerp(s0, s1, hash(seed + b.i * 2.2 + k)) * (0.45 + 0.75 * p));
						b.node.alpha = Math.min(1, p / 0.12, (1 - p) / 0.3);
					}
				});
				return;
			}

			// a bird crossing the sky now and then: beats, glides, beats
			if (kind === 'fly' && m?.keys && m.zones) {
				const textures = m.keys.map((k) => tex(k));
				const node = sprite(m.keys[0]);
				const sc = range(m.s, 0.5)[0];
				node.alpha = 0;
				host.addChild(node);
				const [e0, e1] = range(m.every, 12);
				const speed = range(m.speed, 160)[0];
				const flap = m.flap ?? 0.34;
				let n = 0;
				let start = 2 + hash(seed) * 5;
				let path = { x0: 0, x1: 0, y: 0, dur: 1 };
				const aim = () => {
					const z = m.zones![n % m.zones!.length];
					path = { x0: z[0], x1: z[2], y: lerp(z[1], z[3], hash(seed + n * 3.7)), dur: Math.abs(z[2] - z[0]) / speed };
				};
				aim();
				actors.push((t) => {
					if (t >= start + path.dur) {
						n += 1;
						start = t + lerp(e0, e1, hash(seed + n * 1.9));
						aim();
					}
					const p = (t - start) / path.dur;
					if (p < 0 || p > 1) {
						node.alpha = 0;
						return;
					}
					const local = t - start;
					const gliding = frac(local / 2.2) > 0.55;
					const beat = gliding ? 1 : Math.floor(local / (flap / 2)) % 2;
					node.texture = textures[beat] ?? node.texture;
					// the art faces left (beak at the left)
					node.scale.set(path.x1 > path.x0 ? -sc : sc, sc);
					node.position.set(lerp(path.x0, path.x1, p), path.y + Math.sin(local * 2.4) * 8);
					node.alpha = Math.min(1, p / 0.06, (1 - p) / 0.06);
				});
				return;
			}

			// fireworks: a shell opens fast, hangs, sinks a little and fades
			if (kind === 'burst' && m?.keys && m.zones) {
				const count = m.count ?? 1;
				const [s0, s1] = range(m.s, 0.5);
				const [e0, e1] = range(m.every, 4);
				const dur = m.dur ?? 2.4;
				const shells = Array.from({ length: count }, (_, i) => {
					const node = sprite(m.keys![i % m.keys!.length]);
					node.alpha = 0;
					host.addChild(node);
					return { node, i, n: 0, start: 1.2 + i * 1.9 + hash(seed + i) * 2, x: 0, y: 0, s: s0 };
				});
				const aim = (sh: (typeof shells)[number]) => {
					const k = sh.i * 97 + sh.n;
					const z = m.zones![k % m.zones!.length];
					sh.x = lerp(z[0], z[2], hash(seed + k * 2.1));
					sh.y = lerp(z[1], z[3], hash(seed + k * 4.3));
					sh.s = lerp(s0, s1, hash(seed + k * 6.7));
					sh.node.texture = tex(m.keys![(sh.i + sh.n) % m.keys!.length]) ?? sh.node.texture;
				};
				shells.forEach(aim);
				actors.push((t) => {
					for (const sh of shells) {
						if (t >= sh.start + dur) {
							sh.n += 1;
							sh.start = t + lerp(e0, e1, hash(seed + (sh.i * 97 + sh.n) * 1.3));
							aim(sh);
						}
						const p = (t - sh.start) / dur;
						if (p < 0 || p > 1) {
							sh.node.alpha = 0;
							continue;
						}
						const open = 1 - (1 - Math.min(1, p / 0.22)) ** 3;
						sh.node.scale.set(sh.s * (0.3 + 0.7 * open));
						sh.node.position.set(sh.x, sh.y + 26 * p * p);
						sh.node.alpha = Math.min(1, p / 0.05) * (p < 0.4 ? 1 : 1 - (p - 0.4) / 0.6);
					}
				});
				return;
			}

			// the shadow of a cloud, sliding over the ground the way the clouds go
			if (kind === 'shade' && m?.zone && m.size) {
				const node = sprite('fxGlow');
				node.tint = m.tint ?? (m.light ? 0xfff0c0 : 0x5b6f9a);
				node.blendMode = m.light ? 'add' : 'multiply';
				node.width = m.size[0];
				node.height = m.size[1];
				host.addChild(node);
				const [z0, z1] = m.zone;
				const speed = range(m.speed, 40)[0];
				const top = range(m.alpha, 0.4)[0];
				if (m.light) {
					// a lamp turned to and fro over the sand
					const beat = m.period ?? 8;
					node.alpha = top;
					actors.push((t) => {
						const a = (t / beat + (m.phase ?? 0)) * TAU;
						node.position.set(lerp(z0, z1, 0.5 - 0.5 * Math.cos(a)), (layer.y ?? 0) + (m.amp ?? 0) * Math.sin(a * 0.5));
					});
					return;
				}
				actors.push((t) => {
					const x = z0 + frac(((layer.x ?? 0) - z0 + speed * t) / (z1 - z0)) * (z1 - z0);
					node.position.set(x, layer.y ?? 0);
					node.alpha = top * Math.max(0, Math.min(1, (x - z0) / 200, (z1 - x) / 200));
				});
				return;
			}

			if (kind === 'bunting' && m?.keys && m.from && m.to) {
				const [ax0, ay0] = m.from;
				const [bx, by] = m.to;
				const n = m.count ?? 7;
				const sag = m.sag ?? 40;
				const ps = range(m.s, 0.4)[0];
				const beat = m.period ?? 1.1;
				const box = new Container();
				host.addChild(box);
				// the rope: one thin piece of the painted flag pole from knot to knot
				const ropeTex = tex('tlSceneMgPole')!;
				const ropes = Array.from({ length: n + 1 }, () => {
					const r = new Sprite(ropeTex);
					r.anchor.set(0.5, 0);
					box.addChild(r);
					return r;
				});
				const flags = Array.from({ length: n }, (_, i) => {
					const c = cloth(tex(m.keys![i % m.keys!.length])!, 0, 0.5, 9, 3);
					c.mesh.scale.set(ps * 0.92, ps);
					if (m.tint !== undefined) c.mesh.tint = m.tint;
					box.addChild(c.mesh);
					return c;
				});
				if (m.tint !== undefined) for (const r of ropes) r.tint = m.tint;
				const at = (k: number, t: number) => {
					const u = k / (n + 1);
					const hang = 4 * u * (1 - u);
					return {
						x: lerp(ax0, bx, u) + hang * 5 * leanAt(t - u * 0.5),
						y: lerp(ay0, by, u) + hang * (sag + 5 * Math.sin(t * 1.3 + u * 3)),
					};
				};
				actors.push((t) => {
					let from = at(0, t);
					for (let k = 1; k <= n + 1; k++) {
						const to = at(k, t);
						const r = ropes[k - 1];
						const len = Math.hypot(to.x - from.x, to.y - from.y);
						r.position.set(from.x, from.y);
						r.rotation = Math.atan2(to.y - from.y, to.x - from.x) - Math.PI / 2;
						r.scale.set(0.28, (len + 1) / ropeTex.height);
						if (k <= n) {
							const g = gust(t - k * 0.13);
							const a = (t / beat) * TAU - k * 0.9;
							const { mesh, bend, w: tw, h: th } = flags[k - 1];
							mesh.position.set(to.x, to.y);
							// hangs down, lifted by the wind
							mesh.rotation = Math.PI / 2 - (0.24 * g + 0.17 * g * Math.sin(a));
							bend((x, _y, o) => {
								const q = x / tw;
								o.y = 0.17 * th * q * g * Math.sin(TAU * 0.8 * q - a * 1.6);
							});
						}
						from = to;
					}
				});
				return;
			}

			// ── single objects ──────────────────────────────────────────────
			const ax = layer.ax ?? 0.5;
			const ay = layer.ay ?? 0.5;
			const s = layer.s ?? 1;
			const holder = new Container();
			holder.label = layer.key;
			holder.position.set(shiftX(layer.x ?? 0), layer.y ?? 0);
			host.addChild(holder);
			// (keyName: a layer whose own key is no picture, so the opening card leaves it out)
			const pic = m?.keyName ?? layer.key;
			const node = sprite(pic, ax, ay);
			node.scale.set(layer.fx ? -s : s, s);
			if (layer.tint !== undefined) node.tint = layer.tint;

			const period = m?.period ?? 2;
			const w = TAU / period;
			const ph = (m?.phase ?? 0) * TAU;

			if (kind === 'rise') {
				const copies = m?.copies ?? 2;
				const top = range(m?.alpha, 0.8)[0];
				const puffs = Array.from({ length: copies }, (_, i) => {
					const puff = i === 0 ? node : sprite(layer.key, ax, ay);
					holder.addChild(puff);
					return { puff, i };
				});
				actors.push((t) => {
					for (const { puff, i } of puffs) {
						const p = frac(t / period + i / copies + (m?.phase ?? 0));
						puff.position.set(Math.sin(p * TAU + i * 2) * 8, -(m?.dist ?? 60) * p);
						puff.scale.set(s * (0.8 + 0.35 * p), s * (0.75 + 0.4 * p));
						puff.alpha = top * Math.sin(Math.PI * p) ** 1.3;
					}
				});
				return;
			}

			if (kind === 'trunk' || kind === 'flutter' || (kind === 'swing' && m?.fronds)) {
				node.destroy();
				const long = kind === 'flutter';
				const { mesh, bend, w: tw, h: th } = cloth(tex(pic)!, ax, ay, long ? 13 : kind === 'trunk' ? 3 : 17, long ? 4 : kind === 'trunk' ? 9 : 14);
				mesh.scale.set(layer.fx ? -s : s, s * (m?.shadow ?? 1));
				if (layer.tint !== undefined) mesh.tint = layer.tint;
				if (m?.shadow) {
					// what a palm out of the picture throws on the sand: its shape only, so black, thinly
					mesh.tint = 0x000000;
					mesh.alpha = range(m.alpha, 0.26)[0];
				}
				holder.addChild(mesh);
				const lean = m?.lean ?? 0;
				if (kind === 'trunk') {
					// held at the foot: the further up, the more it leans (the crown reads the same lean)
					actors.push((t) => {
						const l = (lean * leanAt(t)) / s;
						bend((_, y, o) => {
							o.x = l * (-y / th) ** 1.6;
						});
					});
				} else if (kind === 'flutter') {
					const amp = (m?.amp ?? 0.16) * th;
					actors.push((t) => {
						const g = gust(t);
						const a = w * t + ph;
						bend((x, _y, o) => {
							const u = Math.max(0, x / tw);
							const k = u ** 0.8 * g;
							o.y = amp * k * Math.sin(TAU * 1.15 * u - a) + amp * 0.35 * u * Math.sin(a * 0.43 + 1);
							o.x = -0.05 * tw * k * (1 + Math.cos(TAU * 1.15 * u - a)) * u;
						});
					});
				} else {
					const amp = (m?.amp ?? 2) * DEG;
					const tip = (m?.fronds ?? 6) * DEG;
					const x0 = holder.position.x;
					const reach = Math.hypot(tw, th) * 0.5;
					actors.push((t) => {
						const g = gust(t);
						holder.position.x = x0 + lean * leanAt(t);
						const turn = amp * Math.sin(w * t + ph);
						bend((x, y, o) => {
							const r = Math.hypot(x, y) / reach;
							const th0 = Math.atan2(y, x);
							// whole turns of the angle only, so the picture closes on itself
							const d = turn + tip * g * r ** 1.5 * (Math.sin(w * 1.6 * t + 2 * th0) + 0.45 * Math.sin(w * 2.7 * t + 5 * th0 + 2));
							const c = Math.cos(d) - 1;
							const q = Math.sin(d);
							o.x = x * c - y * q;
							o.y = x * q + y * c;
						});
					});
				}
				return;
			}

			holder.addChild(node);

			if (kind === 'swing') {
				const amp = (m?.amp ?? 3) * DEG;
				let glow: Sprite | null = null;
				if (m?.glowAt) {
					glow = sprite('fxGlow');
					glow.tint = 0xffd27a;
					glow.blendMode = 'add';
					const size = m.glowSize ?? 100;
					glow.width = size;
					glow.height = size;
					const tx = node.texture.width * s;
					const ty = node.texture.height * s;
					glow.position.set((m.glowAt[0] - ax) * tx, (m.glowAt[1] - ay) * ty);
					holder.addChild(glow);
				}
				actors.push((t) => {
					holder.rotation = amp * Math.sin(w * t + ph);
					if (glow) glow.alpha = 0.32 + 0.14 * Math.sin(t * 7.1 + ph) + 0.08 * Math.sin(t * 13.3);
				});
			} else if (kind === 'flicker') {
				actors.push((t) => {
					const a = w * t + ph;
					holder.scale.set(1 - 0.05 * Math.sin(a + 0.6), 1 + 0.07 * Math.sin(a) + 0.03 * Math.sin(a * 2.7 + 1));
					holder.skew.x = 0.06 * Math.sin(a * 0.5 + 0.3);
					node.alpha = 0.9 + 0.1 * Math.sin(a * 3.3);
				});
			} else if (kind === 'glow') {
				const halo = sprite('fxGlow');
				halo.tint = m?.tint ?? 0xfff3d8;
				const size = Math.max(node.texture.width, node.texture.height) * s * 2.4;
				halo.width = size;
				halo.height = size;
				holder.addChildAt(halo, 0);
				actors.push((t) => {
					const a = w * t + ph;
					halo.alpha = 0.35 + 0.25 * Math.sin(a);
					holder.scale.set(1 + 0.02 * Math.sin(a));
					holder.rotation = 1.5 * DEG * Math.sin(a * 0.5);
				});
			} else if (kind === 'twinkle') {
				actors.push((t) => {
					const a = w * t + ph;
					holder.scale.set(1 + 0.16 * Math.sin(a));
					holder.rotation = 8 * DEG * Math.sin(a * 0.5);
					node.alpha = 0.75 + 0.25 * Math.sin(a + 0.7);
				});
			} else if (kind === 'drift') {
				// clouds: wrap across the zone, fading at its ends (behind the
				// board or past the screen edge, so the fade is rarely seen)
				const z = m?.zone ?? [-400, 2320];
				const span = z[1] - z[0];
				const speed = range(m?.speed, 10)[0];
				const x0 = shiftX(layer.x ?? 0);
				const bob = m?.amp ?? 4;
				const full = range(m?.alpha, 1)[0];
				if (m?.tint !== undefined) node.tint = m.tint;
				actors.push((t) => {
					const x = z[0] + frac((x0 - z[0] + speed * t) / span) * span;
					holder.position.set(x, (layer.y ?? 0) + bob * Math.sin(w * t + ph));
					holder.alpha = full * Math.max(0, Math.min(1, (x - z[0]) / 140, (z[1] - x) / 140));
				});
			} else if (kind === 'crowd') {
				// the stand: arms down, then a cheer (arms up, a little bounce)
				const down = tex(m?.keys?.[0] ?? layer.key);
				const up = tex(m?.keys?.[1] ?? layer.key);
				const [e0, e1] = range(m?.every, 8);
				const [h0, h1] = range(m?.hold, 1.8);
				let n = 0;
				let next = 3 + hash(seed) * 4;
				let from = -10;
				let until = -10;
				holder.removeChild(node);
				node.destroy();
				const { mesh, bend, w: tw, h: th } = cloth(down ?? tex(layer.key)!, ax, ay, 28, 3);
				mesh.scale.set(layer.fx ? -s : s, s);
				holder.addChild(mesh);
				actors.push((t) => {
					if (t >= next) {
						n += 1;
						from = t;
						until = t + lerp(h0, h1, hash(seed + n * 2.7));
						next = until + lerp(e0, e1, hash(seed + n * 1.1));
					}
					const on = t < until;
					const now = on ? up : down;
					if (now && mesh.texture !== now) mesh.texture = now;
					mesh.y = on ? -5 * Math.abs(Math.sin((t - from) * 7)) : 0;
					// their feet stay behind the rail, the heads go up and lean over one after another
					const big = on ? 1.5 : 1;
					bend((x, y, o) => {
						const u = x / tw;
						const up1 = Math.max(0, Math.min(1, 0.6 - (y + ay * th - th / 2) / th));
						o.y = -big * up1 * 9 * (0.5 + 0.5 * Math.sin(t * 2.6 - u * 21));
						o.x = big * up1 * 6 * Math.sin(t * 1.7 - u * 9 + 1);
					});
				});
			} else if (kind === 'halo') {
				// a lamp's light: an additive glow, breathing
				node.tint = m?.tint ?? 0xfff3d8;
				node.blendMode = 'add';
				node.width = m?.glowSize ?? 200;
				node.height = m?.glowSize ?? 200;
				const top = range(m?.alpha, 0.4)[0];
				actors.push((t) => {
					const a = w * t + ph;
					node.alpha = top * (0.8 + 0.2 * Math.sin(a) + 0.05 * Math.sin(a * 5.3));
				});
			} else if (kind === 'perch') {
				const [e0, e1] = range(m?.every, 9);
				let n = 0;
				let next = 4 + hash(seed) * 3;
				let facing = 1;
				let turnAt = -10;
				const TURN = 0.18;
				actors.push((t) => {
					if (t >= next) {
						n += 1;
						facing = -facing;
						turnAt = t;
						// turned away: look back sooner; facing the board: stay longer
						next = t + (facing < 0 ? 1.6 + hash(seed + n) : lerp(e0, e1, hash(seed + n * 2.3)));
					}
					// squash through edge-on: the old facing at p=0, the new one at p=1
					const p = Math.min(1, (t - turnAt) / TURN);
					holder.scale.set(-facing * Math.cos(Math.PI * p) || 0.001, 1 + 0.012 * Math.sin(t * 2.2 + ph));
				});
			}
		});
		return actors;
	};

	let actors: Actor[] = [];
	// Rounded through $derived: the plate's props change every frame (the slow
	// drift), and reading them directly in the build effect rebuilt the whole
	// scene every frame — resetting every timed act (the raven never turned).
	// (Background spreads the per-frame plate object into our props, so every
	// prop read depends on it; these deriveds only pass on real changes.)
	const sceneProp = $derived(props.scene);
	const orientProp = $derived(props.orient);
	const cropL = $derived(Math.round(props.cropL ?? 0));
	const cropR = $derived(Math.round(props.cropR ?? 0));
	let clock = 0;

	// Rebuild only when the scene, orientation, side crop or the plate's
	// texture changes. Everything else is read untracked: the build touches
	// dozens of loadedAssets entries and props, and any of them changing (the
	// plate drift alone does, every frame) used to rebuild the whole scene each
	// frame — resetting every timed act (the raven never turned round).
	$effect(() => {
		const sceneName = sceneProp;
		const orient = orientProp;
		const crop = { l: cropL, r: cropR };
		const assets = app.stateApp.loadedAssets as Record<string, Texture | undefined> | undefined;
		const scene = SCENES[sceneName];
		if (!assets?.[scene.base]) return;
		untrack(() => {
			actors = build(scene, orient, crop, (key) => assets[key]);
			for (const actor of actors) actor(clock, 0);
		});
	});

	$effect(() => {
		root.position.set(props.x, props.y);
		root.scale.set(props.scale);
		drawWash();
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
		return () => cancelAnimationFrame(raf);
	});
</script>
