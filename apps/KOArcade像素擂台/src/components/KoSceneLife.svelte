<script lang="ts">
	/**
	 * KO Arcade backdrop life (12-18, 美術需求單 §6-3), over the 512×300 / 292×512 pixel plates (Background.svelte),
	 * on the plate's own pixel grid. Everything stays in the side bands (the board covers the middle) and is quiet
	 * most of the time (動態節制: a move, then seconds of stillness).
	 *   MG  night-market rooftop: the lantern string swings under the awning, the cat on the water tower stretches
	 *       now and then, the neon signs flicker off and on, a plane's light crosses the far sky
	 *   FG  underground ring: both caged lamps swing, a crowd group behind each fence cheers in turn, camera flashes
	 *   SFG storm rooftop: the helipad beacon turns, rain on both sides, lightning lights the plate
	 * Drawn objects: design/cels/build_ko_batch3_cels.py (sprites/koArcade/scene); positions in game/koSceneLife.ts.
	 */
	import { Container, Graphics, RenderTexture, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import { KO_SCENE, type KoObj } from '../game/koSceneLife';

	type Props = { scene: 'mg' | 'fg' | 'sfg'; portrait: boolean; plateKey: string; x: number; y: number; scale: number; width: number; height: number };
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();
	/**
	 * 12-19 上機回饋 #5 (背景網格不完美): the 512×300 plate was drawn straight to the screen at a fractional scale
	 * (≈3.03 on a 1550 px window) with nearest sampling, so plate pixels came out 3 and 4 screen px wide in an
	 * uneven pattern — the grid lines, railings and tiles wobbled. Now the plate and everything living on it render
	 * off-screen at a WHOLE-number scale k (every plate pixel exactly k×k) and that picture is drawn to the screen
	 * with linear sampling (scale / k ≤ 1 on most screens), so every pixel is the same size and edges stay crisp.
	 */
	const root = new Container();
	root.label = 'ko-backdrop-life';
	const plate = new Sprite(Texture.EMPTY);
	plate.roundPixels = true;
	const display = new Sprite(Texture.EMPTY);
	display.label = 'ko-backdrop';
	display.zIndex = -3;
	parent.addToParent(display);
	let rt: RenderTexture | null = null;
	let k = 1;
	const MAX_SIDE = 2048;
	const fitTarget = () => {
		// screen pixels per plate pixel: the layout scale times the renderer's resolution (DPR)
		const res = app.stateApp.pixiApplication?.renderer?.resolution ?? 1;
		const want = Math.max(1, Math.min(Math.ceil(props.scale * res - 0.05), Math.floor(MAX_SIDE / Math.max(props.width, props.height))));
		if (rt && want === k && rt.width === props.width * k && rt.height === props.height * k) return;
		k = want;
		// a new target, never a resize (pixi v8: a resized RenderTexture stops clearing)
		const old = rt;
		rt = RenderTexture.create({ width: props.width * k, height: props.height * k, scaleMode: 'linear', antialias: false, resolution: 1 });
		display.texture = rt;
		old?.destroy(true);
		root.scale.set(k);
	};

	const RAIN = 0x92839c;
	const WHITE = 0xfaeee7;
	const RED = 0xd41d10;

	const frac = (n: number) => n - Math.floor(n);
	const hash = (n: number) => frac(Math.sin(n * 127.1 + 311.7) * 43758.5453);
	const assets = () => (app.stateApp.loadedAssets ?? {}) as Record<string, unknown>;
	const sheet = (key: string): Texture[] => {
		const v = assets()[key];
		return Array.isArray(v) ? (v as Texture[]) : [];
	};
	const tex = (key: string): Texture | null => {
		const v = assets()[key];
		return v instanceof Texture ? v : null;
	};
	const dot = (tint: number, w = 1, h = 1) => {
		const s = new Sprite(Texture.WHITE);
		s.width = w;
		s.height = h;
		s.tint = tint;
		s.roundPixels = true;
		return s;
	};

	type Actor = (t: number) => void;
	let actors: Actor[] = [];

	/** one drawn object: loop, ping-pong swing, or a one-shot every `every` s resting on drawing 1 */
	const object = (o: KoObj) => {
		const list = sheet(o.key);
		if (!list.length) return;
		const s = new Sprite(list[0]);
		s.anchor.set(0.5, o.anchorY);
		s.roundPixels = true;
		s.position.set(o.x, o.y);
		if (o.flip) s.scale.x = -1;
		root.addChild(s);
		const n = list.length;
		const phase = o.phase ?? 0;
		if (o.every) {
			const every = o.every;
			actors.push((t) => {
				const f = Math.floor(((((t + phase) % every) + every) % every) * o.fps);
				s.texture = list[f < n ? f : 0];
			});
		} else if (o.swing) {
			// 0 1 0 3 …: the lantern / lamp drawings are rest, right, rest, left; the ends held a beat longer
			const order = [0, 1, 1, 0, 3, 3];
			actors.push((t) => (s.texture = list[order[Math.floor(t * o.fps + phase) % order.length] % n]));
		} else {
			actors.push((t) => (s.texture = list[Math.floor(t * o.fps + phase) % n]));
		}
	};

	/** a full-plate overlay picture switched in hard steps (the neon going dark) */
	const flicker = (key: string, every: number, phase: number) => {
		const t0 = tex(key);
		if (!t0) return;
		const s = new Sprite(t0);
		s.roundPixels = true;
		s.visible = false;
		root.addChild(s);
		// off-on-off-on in 60 ms steps, then a longer dark beat, then back on
		const steps = [0.06, 0.06, 0.06, 0.12, 0.05, 0.35];
		actors.push((t) => {
			const u = (((t + phase) % every) + every) % every;
			let acc = 0;
			let on = false;
			for (let i = 0; i < steps.length; i++) {
				acc += steps[i];
				if (u < acc) {
					on = i % 2 === 0;
					break;
				}
			}
			s.visible = on;
		});
	};

	/**
	 * 12-19 上機回饋 #4: the neon never sits still — it shimmers (a 60–120 ms dip now and then) and every 5 s changes
	 * colour (A plate's own pink/cyan → B swapped → C violet/lime), switching with a stutter; the water tower's rim
	 * light and the floor puddles are in the same pictures, so they change with it.
	 */
	const neonCycle = (key: string) => {
		const list = sheet(key);
		if (list.length < 5) return;
		const s = new Sprite(list[0]);
		s.roundPixels = true;
		s.visible = false;
		root.addChild(s);
		const HOLD = 5;
		actors.push((t) => {
			const slot = Math.floor(t / HOLD);
			const into = t - slot * HOLD;
			let colour = slot % 3;
			// the switch stutters between the old colour and the new for 0.36 s
			if (into < 0.36 && Math.floor(into / 0.06) % 2 === 1) colour = (slot + 2) % 3;
			const tick = Math.floor(t * 10);
			const dim = hash(tick) < 0.07 || (hash(tick + 0.5) < 0.03 && frac(t * 10) < 0.5);
			// list: 0 A dim, 1 B, 2 B dim, 3 C, 4 C dim
			const index = colour === 0 ? (dim ? 0 : -1) : colour === 1 ? (dim ? 2 : 1) : dim ? 4 : 3;
			s.visible = index >= 0;
			if (index >= 0) s.texture = list[index];
		});
	};

	/**
	 * 12-19 上機回饋 #1: the water-tower cat lives a little — sits and blinks, stands and stretches, walks along the
	 * roof rim (drawings 8-11, 6 fps, a whole pixel at a time), sits and licks a paw at the far end, walks back.
	 * Drawings (build_ko_cat_walk.py): 0 sit, 1 blink, 2 rise, 3 stretch, 4 arch, 5 stand, 6 sit tall, 7 lick,
	 * 8-11 walk. Drawn facing left; walking right is mirrored.
	 */
	const cat = (path: { x0: number; x1: number; y: number }) => {
		const list = sheet('koObjCat');
		if (list.length < 12) return;
		const s = new Sprite(list[0]);
		s.anchor.set(0.5, 1);
		s.roundPixels = true;
		root.addChild(s);
		const PERIOD = 18;
		const WALK = 3;
		actors.push((t) => {
			const u = (t + 2) % PERIOD;
			let f = 0;
			let x = path.x0;
			let right = false;
			const walkFrame = (w: number) => 8 + (Math.floor(w * 6) % 4);
			if (u < 3) f = u > 1.6 && u < 1.75 ? 1 : 0;
			else if (u < 3.8) f = u < 3.25 ? 2 : u < 3.6 ? 3 : 4;
			else if (u < 3.8 + WALK) {
				const w = u - 3.8;
				f = walkFrame(w);
				x = path.x0 + (path.x1 - path.x0) * (w / WALK);
				right = true;
			} else if (u < 9.8) {
				x = path.x1;
				const v = u - 6.8;
				f = v < 0.8 ? 6 : Math.floor(v * 3) % 2 === 0 ? 7 : 6;
			} else if (u < 10.4) {
				x = path.x1;
				f = u < 10.1 ? 4 : 5;
			} else if (u < 10.4 + WALK) {
				const w = u - 10.4;
				f = walkFrame(w);
				x = path.x1 + (path.x0 - path.x1) * (w / WALK);
			} else f = u > 15.5 && u < 15.65 ? 1 : 0;
			s.texture = list[f];
			s.scale.x = right ? -1 : 1;
			s.position.set(Math.round(x), path.y);
		});
	};

	/** a plane's blinking light crossing the far sky */
	const plane = (from: readonly number[], to: readonly number[], every: number, phase: number) => {
		const d = dot(RED);
		root.addChild(d);
		const dur = 14;
		actors.push((t) => {
			const u = (((t + phase) % every) + every) % every;
			d.visible = u < dur && Math.floor(u * 2.5) % 2 === 0;
			const k = Math.min(1, u / dur);
			d.position.set(Math.round(from[0] + (to[0] - from[0]) * k), Math.round(from[1] + (to[1] - from[1]) * k));
			d.tint = Math.floor(u * 2.5) % 4 === 0 ? WHITE : RED;
		});
	};

	/** camera flashes: a 2×2 white pixel in the stands, one at a time, now and then */
	const flashes = (boxes: readonly (readonly number[])[]) => {
		const d = dot(WHITE, 2, 2);
		root.addChild(d);
		actors.push((t) => {
			const slot = Math.floor(t * 1.6);
			const on = hash(slot) < 0.28 && frac(t * 1.6) < 0.12;
			d.visible = on;
			if (on) {
				const b = boxes[Math.floor(hash(slot + 7) * boxes.length)];
				d.position.set(Math.round(b[0] + hash(slot + 3) * b[2]), Math.round(b[1] + hash(slot + 5) * b[3]));
			}
		});
	};

	/** rain: 1×4 streaks falling slightly left, only inside the given boxes */
	const rain = (boxes: readonly (readonly number[])[], count: number) => {
		boxes.forEach((b, bi) => {
			for (let i = 0; i < count; i++) {
				const d = dot(RAIN, 1, 4);
				d.alpha = 0.7;
				root.addChild(d);
				const sx = hash(bi * 100 + i) * b[2];
				const sp = 180 + hash(bi * 100 + i + 50) * 80;
				const ph = hash(bi * 100 + i + 90) * 10;
				actors.push((t) => {
					const y = ((t + ph) * sp) % (b[3] + 8);
					d.position.set(Math.round(b[0] + ((sx - y * 0.25) % b[2] + b[2]) % b[2]), Math.round(b[1] + y - 4));
				});
			}
		});
	};

	/** lightning: the whole plate lit in two hard flashes, every `every` s */
	const lightning = (every: number) => {
		const g = new Graphics().rect(0, 0, props.width, props.height).fill(0xdfe6ff);
		g.alpha = 0;
		root.addChild(g);
		const steps: [number, number][] = [[0.05, 0.45], [0.05, 0], [0.04, 0.3], [0.12, 0.12], [0.1, 0]];
		actors.push((t) => {
			const u = (t + 3) % every;
			let acc = 0;
			let a = 0;
			for (const [dt, v] of steps) {
				acc += dt;
				if (u < acc) {
					a = v;
					break;
				}
			}
			g.alpha = a;
		});
	};

	const build = () => {
		root.removeChildren().forEach((c) => {
			if (c !== plate) c.destroy();
		});
		actors = [];
		const t0 = tex(props.plateKey);
		plate.texture = t0 ?? Texture.EMPTY;
		if (t0) t0.source.scaleMode = 'nearest';
		root.addChild(plate);
		const c = KO_SCENE[props.scene][props.portrait ? 'port' : 'land'];
		if (c.neonCycle) neonCycle(c.neonCycle);
		if (c.neonOff) flicker(c.neonOff, 7.5, 2);
		for (const o of c.objects) object(o);
		if (c.cat) cat(c.cat);
		if (c.plane) plane(c.plane.from, c.plane.to, c.plane.every, 4);
		if (c.flashes) flashes(c.flashes);
		if (c.rain) rain(c.rain, c.rainCount ?? 40);
		if (c.lightning) lightning(c.lightning);
	};

	$effect(() => {
		props.scene;
		props.portrait;
		props.width;
		props.height;
		props.plateKey;
		for (const k of ['koObjLanterns', 'koObjCat', 'koObjLamp', 'koObjBeacon', 'koObjCrowdA', 'koObjCrowdB', 'koSceneMgNeonOffFar', 'koSceneMgNeonOffPort', 'koSceneMgNeonCycleFar', 'koSceneMgNeonCyclePort']) assets()[k];
		build();
	});
	$effect(() => {
		props.width;
		props.height;
		fitTarget();
		display.position.set(props.x, props.y);
		display.scale.set(props.scale / k);
	});

	onMount(() => {
		let raf = 0;
		const start = performance.now();
		const tick = (now: number) => {
			const t = (now - start) / 1000;
			for (const actor of actors) actor(t);
			const renderer = app.stateApp.pixiApplication?.renderer;
			if (renderer && rt) renderer.render({ container: root, target: rt, clear: true });
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => {
			cancelAnimationFrame(raf);
			root.removeChild(plate);
			plate.destroy();
			root.destroy({ children: true });
			display.destroy();
			rt?.destroy(true);
		};
	});
</script>
