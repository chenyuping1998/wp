<script lang="ts">
	/**
	 * Background motion (2026-10-14 trial). Everything moves on top of the
	 * approved plates using pieces cut from those plates (design/build_bg_fx.py),
	 * so no new painting is involved. All coordinates are PLATE pixels (1920×1080);
	 * Background.svelte hands in the plate's on-screen placement.
	 *
	 *   free spins  flow   the brine gush flows (displacement over its own cut-out)
	 *               drip   drops swell at the pipe mouth and the tank nozzle, fall,
	 *                      splash and ring the puddle
	 *   base game   bubbles  bubbles rise inside the two fermentation tanks
	 *               stars    sky stars glint now and then
	 *
	 * Which ones run: ?bgfx=flow,drip,bubbles,stars | all | none (default all),
	 * so each can be judged on its own. (A rotating-beacon trial was dropped on
	 * 2026-10-15: both lamps sit behind the board at 16:9.) House style holds: flat inks, hard edges,
	 * no glow, no blur (ART_BRIEF §0).
	 */
	import * as PIXI from 'pixi.js';
	import { onMount, onDestroy } from 'svelte';
	import { getContextParent, getContextApp } from 'pixi-svelte';
	import meta from '../../static/assets/pickle/bg_fx_meta.json';

	type Props = { mode: 'base' | 'feature'; portrait?: boolean; x: number; y: number; scale: number };
	const props: Props = $props();

	const INK = 0x20231d;
	const BRINE = 0x6a9f35;
	const BRINE_DARK = 0x31572c;
	const PAPER = 0xfff0cf;

	const wanted = (() => {
		const all = ['flow', 'drip', 'bubbles', 'stars', 'steam'];
		try {
			const q = new URLSearchParams(location.search).get('bgfx');
			if (q === null || q === 'all') return new Set(all);
			if (q === 'none') return new Set<string>();
			return new Set(q.split(','));
		} catch {
			return new Set(all);
		}
	})();

	const parent = getContextParent();
	const app = getContextApp();
	const root = new PIXI.Container();
	parent.addToParent(root);
	// remounted when the plate switches between landscape and portrait
	onDestroy(() => {
		root.parent?.removeChild(root);
		root.destroy({ children: true });
	});
	$effect(() => {
		root.position.set(props.x, props.y);
		root.scale.set(props.scale);
	});

	const tex = (key: string) => app.stateApp.loadedAssets?.[key] as PIXI.Texture | undefined;
	const rand = (a: number, b: number) => a + Math.random() * (b - a);
	type Step = (t: number, dt: number) => void;
	const steps: Step[] = [];

	// ── FREE SPINS ────────────────────────────────────────────────────────────
	if (props.mode === 'feature' && !props.portrait) {
		// flow: the gush's own pixels, pushed along a streaky map that scrolls down
		// the stream. The map is long along the flow and short across it, so the
		// result reads as liquid running, not as a heat shimmer.
		const brineTex = tex('bgFxBrine');
		const flowTex = tex('bgFxFlow');
		if (wanted.has('flow') && brineTex && flowTex) {
			flowTex.source.addressMode = 'repeat';
			const map = new PIXI.Sprite(flowTex);
			map.scale.set(2.6);
			map.renderable = false;
			const brine = new PIXI.Sprite(brineTex);
			brine.position.set(meta.brine.x, meta.brine.y);
			const filter = new PIXI.DisplacementFilter({ sprite: map, scale: { x: 13, y: 22 } });
			brine.filters = [filter];
			root.addChild(map, brine);
			const tile = 256 * 2.6;
			steps.push((t) => {
				// down and slightly left, like the gush; a slow breathing of the
				// strength so the run surges instead of moving at constant speed
				map.y = (t * 140) % tile;
				map.x = -((t * 22) % tile);
				const surge = 1 + 0.25 * Math.sin(t * 1.7) + 0.1 * Math.sin(t * 4.3);
				filter.scale.x = 13 * surge;
				filter.scale.y = 22 * surge;
			});
		}

		// drip: three sources measured on the brine cut-out (plate px)
		if (wanted.has('drip')) {
			const layer = new PIXI.Container();
			root.addChild(layer);
			const SOURCES = [
				{ x: 226, y: 300, floor: 520, every: [1.4, 2.6], splash: false },
				{ x: 697, y: 735, floor: 878, every: [1.0, 2.0], splash: true },
				{ x: 750, y: 898, floor: 925, every: [1.8, 3.2], splash: true },
			];
			type Drop = { g: PIXI.Graphics; sx: number; y: number; vy: number; phase: 'grow' | 'fall'; age: number; floor: number; splash: boolean };
			type Bit = { g: PIXI.Graphics; x: number; y: number; vx: number; vy: number; age: number; life: number; ring?: boolean };
			const drops: Drop[] = [];
			const bits: Bit[] = [];
			const next = SOURCES.map((s) => rand(0, s.every[1]));
			const drawDrop = (g: PIXI.Graphics, r: number, stretch: number) => {
				g.clear();
				// teardrop: round bottom, pointed top, ink outline like the plate
				const h = r * 2.2 * stretch;
				g.moveTo(0, -h)
					.bezierCurveTo(r * 0.5, -h * 0.55, r, -r * 0.2, r, 0)
					.arc(0, 0, r, 0, Math.PI)
					.bezierCurveTo(-r, -r * 0.2, -r * 0.5, -h * 0.55, 0, -h)
					.fill(BRINE)
					.stroke({ width: 3, color: INK });
				g.circle(-r * 0.35, -r * 0.1, r * 0.22).fill(PAPER);
			};
			steps.push((_, dt) => {
				SOURCES.forEach((s, i) => {
					next[i] -= dt;
					if (next[i] <= 0) {
						next[i] = rand(s.every[0], s.every[1]);
						const g = new PIXI.Graphics();
						g.position.set(s.x, s.y);
						layer.addChild(g);
						drops.push({ g, sx: s.x, y: s.y, vy: 0, phase: 'grow', age: 0, floor: s.floor, splash: s.splash });
					}
				});
				for (let i = drops.length - 1; i >= 0; i--) {
					const d = drops[i];
					d.age += dt;
					if (d.phase === 'grow') {
						// swells on the lip, wobbles, lets go
						const k = Math.min(1, d.age / 0.7);
						drawDrop(d.g, 3 + 6 * k, 0.9 + 0.25 * Math.sin(d.age * 18) * (1 - k * 0.6));
						d.g.y = d.y + 6 * k;
						if (d.age > 0.75) {
							d.phase = 'fall';
							d.y += 6;
						}
					} else {
						d.vy += 2400 * dt;
						d.y += d.vy * dt;
						drawDrop(d.g, 8, 1 + Math.min(0.9, d.vy / 1400));
						d.g.y = d.y;
						if (d.y >= d.floor) {
							layer.removeChild(d.g);
							d.g.destroy();
							drops.splice(i, 1);
							if (d.splash) {
								for (let k = 0; k < 5; k++) {
									const g = new PIXI.Graphics().circle(0, 0, rand(2, 4.5)).fill(BRINE).stroke({ width: 2, color: INK });
									layer.addChild(g);
									bits.push({ g, x: d.sx, y: d.floor, vx: rand(-180, 180), vy: rand(-420, -200), age: 0, life: 0.5 });
								}
							}
							const ring = new PIXI.Graphics();
							layer.addChild(ring);
							bits.push({ g: ring, x: d.sx, y: d.floor + 4, vx: 0, vy: 0, age: 0, life: 0.9, ring: true });
						}
					}
				}
				for (let i = bits.length - 1; i >= 0; i--) {
					const b = bits[i];
					b.age += dt;
					const k = b.age / b.life;
					if (k >= 1) {
						layer.removeChild(b.g);
						b.g.destroy();
						bits.splice(i, 1);
						continue;
					}
					if (b.ring) {
						// ripple on the puddle, seen at a glance angle: a flat ellipse
						b.g.clear().ellipse(0, 0, 8 + 46 * k, (8 + 46 * k) * 0.28).stroke({ width: 2.5, color: BRINE_DARK, alpha: 1 - k });
						b.g.position.set(b.x, b.y);
					} else {
						b.vy += 1600 * dt;
						b.x += b.vx * dt;
						b.y += b.vy * dt;
						b.g.position.set(b.x, b.y);
						b.g.alpha = 1 - k * k;
					}
				}
			});
		}

	}

	// ── BASE GAME ─────────────────────────────────────────────────────────────
	if (props.mode === 'base' && !props.portrait) {
		const maskTex = tex('bgFxTank');
		if (wanted.has('bubbles') && maskTex) {
			const layer = new PIXI.Container();
			const mask = new PIXI.Sprite(maskTex);
			mask.position.set(meta.tanks.x, meta.tanks.y);
			layer.mask = mask;
			root.addChild(mask, layer);
			// GAS IN LIQUID, not discs on glass (review 2026-10-22, "Low quality
			// assets": the first pass drew opaque cream balls with black rims and
			// they read as ping-pong balls stuck on the tank). Now: rings in the
			// tank's own dark ink over a lighter wash of its own pink, a single
			// glint, rising in a few fixed streams from the bottom of each column,
			// growing and speeding up as they climb, and popping into a ripple at
			// that column's surface (bg_fx_meta.json tankCols).
			const TANK_INK = 0x5a2618;
			const TANK_LIGHT = 0xf3a088;
			const cols = meta.tankCols.cols as ([number, number] | null)[];
			const step = meta.tankCols.step as number;
			const usable = cols.map((c, i) => (c ? i : -1)).filter((i) => i >= 0);
			// 7 streams, spread over the usable columns
			const streams = Array.from({ length: 7 }, (_, k) => usable[Math.floor(((k + 0.5) / 7) * usable.length)]);
			type B = { g: PIXI.Graphics; x: number; y: number; v: number; r0: number; ph: number; top: number; bottom: number; life: number };
			type Pop = { g: PIXI.Graphics; age: number };
			const bubbles: B[] = [];
			const pops: Pop[] = [];
			const draw = (g: PIXI.Graphics, r: number) => {
				g.clear()
					.ellipse(0, 0, r * 1.06, r * 0.94)
					.fill({ color: TANK_LIGHT, alpha: 0.38 })
					.stroke({ width: Math.max(1.5, r * 0.16), color: TANK_INK, alpha: 0.85 });
				g.ellipse(-r * 0.38, -r * 0.4, r * 0.3, r * 0.18).fill({ color: 0xffffff, alpha: 0.9 });
			};
			const spawn = (fresh: boolean) => {
				const col = streams[Math.floor(Math.random() * streams.length)];
				const [top, bot] = cols[col]!;
				const g = new PIXI.Graphics();
				layer.addChild(g);
				const b: B = {
					g,
					x: meta.tanks.x + col * step + 4 + rand(-6, 6),
					y: meta.tanks.y + (fresh ? bot - 6 : rand(top + 20, bot)),
					v: rand(28, 48),
					r0: Math.random() < 0.75 ? rand(3, 7) : rand(8, 13),
					ph: rand(0, 6),
					top: meta.tanks.y + top + 10,
					bottom: meta.tanks.y + bot,
					life: 0,
				};
				bubbles.push(b);
			};
			for (let k = 0; k < 26; k++) spawn(false);
			let spawnClock = 0;
			steps.push((t, dt) => {
				spawnClock += dt;
				while (spawnClock > 0.16 && bubbles.length < 34) {
					spawnClock -= 0.16;
					spawn(true);
				}
				for (let i = bubbles.length - 1; i >= 0; i--) {
					const b = bubbles[i];
					const climb = Math.max(0, Math.min(1, (b.bottom - b.y) / Math.max(1, b.bottom - b.top)));
					// buoyancy: faster and a little bigger the higher it gets
					b.y -= b.v * (1 + 1.2 * climb) * dt;
					const r = b.r0 * (1 + 0.35 * climb);
					draw(b.g, r);
					b.g.position.set(b.x + Math.sin(t * 3.1 + b.ph) * (1.5 + r * 0.25), b.y);
					if (b.y <= b.top) {
						const ring = new PIXI.Graphics();
						ring.position.set(b.x, b.top);
						layer.addChild(ring);
						pops.push({ g: ring, age: 0 });
						layer.removeChild(b.g);
						b.g.destroy();
						bubbles.splice(i, 1);
					}
				}
				for (let i = pops.length - 1; i >= 0; i--) {
					const p = pops[i];
					p.age += dt;
					const k = p.age / 0.35;
					if (k >= 1) {
						layer.removeChild(p.g);
						p.g.destroy();
						pops.splice(i, 1);
						continue;
					}
					p.g.clear().ellipse(0, 0, 4 + 14 * k, (4 + 14 * k) * 0.35).stroke({ width: 2, color: TANK_INK, alpha: 0.8 * (1 - k) });
				}
			});
		}

		if (wanted.has('stars')) {
			const layer = new PIXI.Container();
			root.addChild(layer);
			const glints = meta.stars.map((s: { x: number; y: number; r: number }) => {
				const g = new PIXI.Graphics();
				g.position.set(s.x, s.y);
				layer.addChild(g);
				return { g, s, at: rand(0, 6), dur: rand(0.35, 0.6) };
			});
			steps.push((t) => {
				for (const gl of glints) {
					const local = (t - gl.at) % 5.5;
					gl.g.clear();
					if (local < 0 || local > gl.dur) continue;
					// a four-point glint pops out and back, hard-edged
					const k = Math.sin((local / gl.dur) * Math.PI);
					const R = (gl.s.r + 6) * (0.6 + 1.2 * k);
					const w = R * 0.22;
					gl.g.poly([0, -R, w, -w, R, 0, w, w, 0, R, -w, w, -R, 0, -w, -w]).fill(PAPER);
				}
			});
		}
	}

	// ── DRAWN OBJECTS + STEAM (review 2026-11-18, "background too static") ───────
	// Codex-drawn pieces (design/art_request_1118, picked + keyed by
	// build_bg_objects.py) placed on the plate in plate px. Everything moving
	// lives beside or above the cook, never behind him (house rule: the cast
	// reads off a quiet wall). Portrait plates (1080x1920) get their own spots.
	const sp = (key: string, ax: number, ay: number) => {
		const t = tex(key);
		if (!t) return null;
		const s = new PIXI.Sprite(t);
		s.anchor.set(ax, ay);
		return s;
	};
	const objects = new PIXI.Container();
	root.addChild(objects);
	const P = !!props.portrait;
	const base = props.mode === 'base';
	// hanging lamp: pendulum from its cord top
	const lampSpot = base ? (P ? null : { x: 1612, y: -8, amp: 0.05, period: 3.6, key: 'bgObjLamp', scale: 0.78 })
		: (P ? { x: 210, y: -8, amp: 0.08, period: 2.4, key: 'bgObjWorkLamp', scale: 1.35 } : { x: 1598, y: -8, amp: 0.08, period: 2.4, key: 'bgObjWorkLamp' });
	if (lampSpot) {
		const lamp = sp(lampSpot.key, 0.5, 0);
		if (lamp) {
			lamp.position.set(lampSpot.x, lampSpot.y);
			lamp.scale.set((lampSpot as { scale?: number }).scale ?? 1);
			objects.addChild(lamp);
			steps.push((t) => {
				// a slow swing with a little extra kick now and then, as if the extractor caught it
				const kick = 1 + 0.6 * Math.max(0, Math.sin(t * 0.37)) ** 6;
				lamp.rotation = lampSpot.amp * kick * Math.sin((t / lampSpot.period) * Math.PI * 2);
			});
		}
	}
	// kitchen clock over the painted one: the minute hand ticks every second
	if (base && !P) {
		const face = sp('bgObjClock', 0.5, 0.5), hh = sp('bgObjHandH', 0.5, 0.864), mh = sp('bgObjHandM', 0.5, 0.916);
		if (face && hh && mh) {
			for (const o of [face, hh, mh]) { o.position.set(1771, 212); objects.addChild(o); }
			steps.push((t) => {
				const sec = Math.floor(t);
				const snap = Math.min(1, (t - sec) / 0.08);
				const back = snap < 1 ? 0 : Math.max(0, 0.05 - (t - sec - 0.08)) * 0.4;
				mh.rotation = ((sec - 1 + snap) * Math.PI * 2) / 60 + back;
				hh.rotation = 1.1 + (t * Math.PI * 2) / 720;
			});
		}
	}
	// wall vent fan (FG, landscape): blades spin behind the grille
	if (!base && !P) {
		const fan = sp('bgObjFan', 0.5, 0.5), grille = sp('bgObjGrille', 0.5, 0.5);
		if (fan && grille) {
			fan.position.set(1792, 238); grille.position.set(1792, 238);
			objects.addChild(fan); objects.addChild(grille);
			steps.push((t) => { fan.rotation = t * 4.2; });
		}
	}
	// a flying saucer crosses the space windows every so often
	{
		const saucer = sp('bgObjSaucer', 0.5, 0.5);
		if (saucer) {
			objects.addChildAt(saucer, 0);
			// only seen through the space windows (plate px), never in front of the room
			const win = P ? (base ? [0, 0, 1080, 520] : [0, 0, 1080, 470]) : base ? [150, 0, 1250, 150] : [0, 0, 1250, 320];
			const winMask = new PIXI.Graphics().rect(win[0], win[1], win[2], win[3]).fill(0xffffff);
			objects.addChild(winMask);
			saucer.mask = winMask;
			const W = P ? 1080 : 1920;
			const yBase = P ? (base ? 300 : 230) : (base ? 70 : 60);
			const sc = P ? 1.25 : 0.85;
			let next = rand(2, 5), dir = 1, start = -1;
			saucer.visible = false;
			steps.push((t, dt) => {
				if (start < 0) {
					next -= dt;
					if (next > 0) return;
					start = t; dir = Math.random() < 0.5 ? 1 : -1; saucer.visible = true;
				}
				const k = (t - start) / 7.5;
				if (k >= 1) { start = -1; next = rand(9, 15); saucer.visible = false; return; }
				saucer.x = dir > 0 ? -160 + (W + 320) * k : W + 160 - (W + 320) * k;
				saucer.y = yBase + 14 * Math.sin(k * Math.PI * 6);
				saucer.rotation = 0.06 * Math.sin(k * Math.PI * 6 + 1) * dir;
				saucer.scale.set(sc * (dir > 0 ? 1 : -1), sc);
			});
		}
	}
	// portrait plates have no measured star list: four-point glints scattered over
	// the space window band, popping in and out like the landscape ones
	if (P) {
		const glints = Array.from({ length: 14 }, () => {
			const g = new PIXI.Graphics();
			g.position.set(rand(60, 1020), base ? rand(15, 190) : rand(15, 120));
			objects.addChild(g);
			return { g, at: rand(0, 4), dur: rand(0.35, 0.6), r: rand(4, 9) };
		});
		steps.push((t) => {
			for (const gl of glints) {
				const local = (t - gl.at) % 4.2;
				gl.g.clear();
				if (local < 0 || local > gl.dur) continue;
				const k = Math.sin((local / gl.dur) * Math.PI);
				const R = (gl.r + 6) * (0.6 + 1.2 * k);
				const w = R * 0.22;
				gl.g.poly([0, -R, w, -w, R, 0, w, w, 0, R, -w, w, -R, 0, -w, -w]).fill(PAPER);
			}
		});
	}
	// slime drips (FG portrait, at the burst pipe), six drawn frames
	if (!base && P) {
		const frames = [0, 1, 2, 3, 4, 5].map((i) => tex(`bgObjDrip${i}`)).filter(Boolean) as PIXI.Texture[];
		if (frames.length === 6) {
			for (const [x, y, off] of [[40, 742, 0], [118, 905, 1.3]] as const) {
				const d = new PIXI.Sprite(frames[0]);
				d.anchor.set(0.5, 0); d.position.set(x, y); d.scale.set(1.2);
				objects.addChild(d);
				steps.push((t) => { const f = Math.floor(((t + off) % 1.6) / 0.16); d.texture = frames[Math.min(5, f)]; d.visible = f < 6; });
			}
		}
	}
	// steam / fumes: the drawn 6-frame puff, at the valves that stay visible
	if (wanted.has('steam')) {
		const frames = [0, 1, 2, 3, 4, 5].map((i) => tex(`bgObjSteam${i}`)).filter(Boolean) as PIXI.Texture[];
		const sources = base
			? (P ? [{ x: 96, y: 500, every: [2.2, 3.6] }, { x: 830, y: 1700, every: [2.6, 4.2] }] : [{ x: 420, y: 610, every: [2.2, 3.8] }, { x: 262, y: 80, every: [3.0, 5.0] }, { x: 96, y: 460, every: [2.6, 4.4] }])
			: (P ? [{ x: 170, y: 1790, every: [1.9, 3.2] }, { x: 560, y: 1850, every: [2.3, 3.8] }] : [{ x: 170, y: 900, every: [1.8, 3.2] }, { x: 370, y: 960, every: [2.2, 3.6] }, { x: 96, y: 340, every: [2.8, 4.6] }]);
		if (frames.length === 6) {
			const layer = new PIXI.Container();
			objects.addChild(layer);
			const puffs: { s: PIXI.Sprite; age: number; dur: number }[] = [];
			const next = sources.map((src) => rand(0.2, src.every[1]));
			steps.push((t, dt) => {
				sources.forEach((src, i) => {
					next[i] -= dt;
					if (next[i] > 0) return;
					next[i] = rand(src.every[0], src.every[1]);
					const s = new PIXI.Sprite(frames[0]);
					s.anchor.set(0.5, 1); s.position.set(src.x, src.y);
					s.scale.set((Math.random() < 0.5 ? -1 : 1) * (P ? 1.3 : 0.95), P ? 1.3 : 0.95);
					if (!base) s.tint = 0xd8f0b4;
					layer.addChild(s);
					puffs.push({ s, age: 0, dur: rand(0.95, 1.25) });
				});
				for (let i = puffs.length - 1; i >= 0; i--) {
					const p = puffs[i];
					p.age += dt;
					const k = p.age / p.dur;
					if (k >= 1) { p.s.destroy(); puffs.splice(i, 1); continue; }
					p.s.texture = frames[Math.min(5, Math.floor(k * 6))];
					p.s.y -= dt * 22;
				}
			});
		}
	}

	onMount(() => {
		let raf = 0;
		let last = performance.now();
		let t = 0;
		const tick = (now: number) => {
			// capped like Background.svelte: a background tab must not come back
			// to a flood of drops
			const dt = Math.min(now - last, 100) / 1000;
			last = now;
			t += dt;
			for (const s of steps) s(t, dt);
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>
