<script lang="ts">
	/**
	 * Loot Knight backdrop life (12-05, "背景動態不夠多"), over the 512×288 / 240×427 pixel plate (Background.svelte).
	 * design/build_scene_life.py cuts everything from the plate's own pixels (game/sceneLife.json, plate px):
	 *   flame  the torches' / braziers' own flame pixels in 6 drawings, played at 8–11 drawings a second
	 *   glow   the warm-lit pixels around a flame one ramp step brighter; its alpha breathes in steps (12 Hz)
	 *   lava   colour cycling on the free game's lava falls (6 drawings, 6 a second)
	 * and draws, here:
	 *   embers 1-px sparks rise from every flame and cool from gold to red
	 *   drips  a drop falls from the ceiling every few seconds and splashes on the floor (main game)
	 *   bat    now and then a bat flies out of the corridor toward the viewer (main game)
	 *   rat    now and then a rat runs in along the floor, sniffs and runs back (main game)
	 * Everything stands on whole plate pixels and stays in the side bands (the board covers the middle).
	 * Plain pixi objects on one container, on our own frame clock (no reactive props per frame).
	 */
	import { Container, Graphics, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import life from '../game/sceneLife.json';

	type Props = { scene: 'mg' | 'fg' | 'sfg'; portrait: boolean; x: number; y: number; scale: number };
	type Item = { type: 'flame' | 'glow' | 'lava' | 'loop'; frames: number[]; x: number; y: number; fps?: number; phase?: number; emberX?: number; emberY?: number };
	type Plate = { sheet: string | null; items: Item[] };

	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();
	const root = new Container();
	root.label = 'lk-backdrop-life';
	root.zIndex = -2;
	parent.addToParent(root);

	const SHEET_KEY: Record<string, string> = {
		'mg/life_land': 'lkLifeMgLand',
		'mg/life_port': 'lkLifeMgPort',
		'fg/life_land': 'lkLifeFgLand',
		'fg/life_port': 'lkLifeFgPort',
		'sfg/life_land': 'lkLifeSfgLand',
		'sfg/life_port': 'lkLifeSfgPort',
		critters: 'lkLifeCritters',
	};
	const GOLD = 0xffce73;
	const ORANGE = 0xed713e;
	const RED = 0xd34242;
	const WATER = 0xa3b7c9;
	/** the main game's critters and drips, plate px: [landscape, portrait] */
	const MG = {
		land: {
			drips: [
				{ x: 14, from: 4, to: 233, every: 4.2, phase: 0.6 },
				// 12-12 round 2 plate: onto the puddle in the right-hand passage
				{ x: 413, from: 40, to: 238, every: 5.6, phase: 2.9 },
			],
			bat: { from: [456, 118], to: [540, -20], every: 11, phase: 8.8 },
			rat: { y: 251, enter: -12, stop: 70, every: 13, phase: 12.7 },
		},
		port: {
			drips: [
				{ x: 22, from: 8, to: 352, every: 4.6, phase: 1.2 },
				{ x: 221, from: 16, to: 352, every: 6.1, phase: 3.4 },
			],
			bat: { from: [250, 70], to: [-20, 30], every: 18, phase: 7 },
			rat: null,
		},
	} as const;

	const MINE_RAIL_DRAWN_LIFE = true as boolean;
	const frac = (n: number) => n - Math.floor(n);
	const hash = (n: number) => frac(Math.sin(n * 127.1 + 311.7) * 43758.5453);
	const sheet = (key: string): Texture[] => {
		const list = (app.stateApp.loadedAssets ?? {})[SHEET_KEY[key] ?? ''];
		return Array.isArray(list) ? (list as Texture[]) : [];
	};
	const dot = (tint: number) => {
		const s = new Sprite(Texture.WHITE);
		s.width = 1;
		s.height = 1;
		s.tint = tint;
		s.roundPixels = true;
		return s;
	};

	type Actor = (t: number) => void;
	let actors: Actor[] = [];

	/**
	 * 12-11 round 2 ("背景動態要加強"), drawn here until the layered plates arrive (LOOTKNIGHT_第二輪動態生圖單.md §6):
	 *   mist     dithered floor mist puffs drift along the left floor (every scene, tinted per scene)
	 *   spider   a spider lowers itself on a thread from the top-left corner, bobs and climbs back (main game)
	 *   bubbles  lava bubbles swell and pop on both lava pools (free game)
	 *   smoke    thin smoke curls off the candles and torches (boss lair)
	 * All of it whole plate pixels, side bands only; motion comes and goes (long rests in between).
	 */
	const MIST_TINT = { mg: 0xa3b7c9, fg: 0xed713e, sfg: 0xa469a4 } as const;
	const INK = 0x151321;
	const SMOKE = 0x747486;
	const textureCache = new Map<string, Texture>();
	/** a tiny pixel texture from rows of '#'/'.' (white; tinted by the sprite) */
	const pixelTexture = (name: string, rows: string[]) => {
		const hit = textureCache.get(name);
		if (hit) return hit;
		const c = document.createElement('canvas');
		c.width = rows[0].length;
		c.height = rows.length;
		const g = c.getContext('2d')!;
		g.fillStyle = '#fff';
		rows.forEach((row, y) => [...row].forEach((ch, x) => ch === '#' && g.fillRect(x, y, 1, 1)));
		const t = Texture.from(c);
		t.source.scaleMode = 'nearest';
		textureCache.set(name, t);
		return t;
	};
	/** a dithered puff: a checker pattern inside an ellipse, thinning toward the rim */
	const mistTexture = (w: number, h: number) =>
		pixelTexture(
			`mist${w}x${h}`,
			Array.from({ length: h }, (_, y) =>
				Array.from({ length: w }, (_, x) => {
					const d = ((x - (w - 1) / 2) / (w / 2)) ** 2 + ((y - (h - 1) / 2) / (h / 2)) ** 2;
					if (d >= 1) return '.';
					if (d < 0.35) return (x + y) % 2 === 0 ? '#' : '.';
					return (x + 2 * y) % 4 === 0 ? '#' : '.';
				}).join(''),
			),
		);
	const SPIDER = ['#.#.#', '.###.', '#####', '.###.', '#.#.#'];
	const sideRoom = (orient: 'land' | 'port') => (orient === 'land' ? { x0: 58, x1: 134, floor: 236 } : null);

	const addMist = (orient: 'land' | 'port') => {
		const room = sideRoom(orient);
		if (!room) return;
		const tint = MIST_TINT[props.scene];
		for (let k = 0; k < 3; k++) {
			const w = 34 + k * 8;
			const h = 7 + (k % 2) * 2;
			const s = new Sprite(mistTexture(w, h));
			s.tint = tint;
			s.roundPixels = true;
			root.addChild(s);
			const speed = 2.5 + k * 1.1; // plate px a second
			const span = room.x1 - room.x0 + w;
			const offset = k * 37;
			actors.push((t) => {
				const x = room.x0 - w + ((Math.floor(t * speed) + offset) % span);
				s.position.set(x, room.floor - h - k * 5);
				// fade in at the wall, out toward the board: stepped alpha
				const p = (x - room.x0 + w) / span;
				const a = Math.sin(Math.PI * Math.min(1, Math.max(0, p))) * (0.5 + 0.08 * Math.sin(t * 0.4 + k));
				s.alpha = Math.round(a / 0.04) * 0.04;
			});
		}
	};

	const addSpider = () => {
		const thread = dot(0xa0918a);
		const spider = new Sprite(pixelTexture('spider', SPIDER));
		spider.tint = INK;
		spider.anchor.set(0.5, 0);
		spider.roundPixels = true;
		thread.alpha = 0.6;
		root.addChild(thread, spider);
		// 12-12 round 2 plate: from the cobweb in the left alcove (plate px)
		const X = 66;
		const TOP = 50;
		const every = 19;
		const phase = 8;
		actors.push((t) => {
			const local = (t + phase) % every;
			const down = 2.4;
			const hang = 3.6;
			const up = 2.2;
			let y: number;
			if (local < down) y = 46 * (1 - (1 - local / down) ** 2);
			else if (local < down + hang) y = 46 + (Math.floor((local - down) * 2) % 2); // a 1-px bob on the thread
			else if (local < down + hang + up) y = 46 * (1 - (local - down - hang) / up);
			else y = -8;
			const on = y > 0;
			spider.visible = thread.visible = on;
			if (!on) return;
			spider.position.set(X, TOP + Math.round(y));
			thread.position.set(X, TOP);
			thread.height = Math.max(1, Math.round(y));
			// legs wiggle while it moves, still while it hangs
			spider.scale.x = local < down || local > down + hang ? (Math.floor(t * 8) % 2 ? 1 : -1) : 1;
		});
	};

	const addBubbles = (orient: 'land' | 'port') => {
		const pools =
			orient === 'land'
				? [
						// 12-12 round 2 plate: the left lava pool, the foot of the right fall
						// Mine Rail 12-14 plate: the lava pool under the left fall
						{ x0: 30, x1: 160, y: 244 },
					]
				: [{ x0: 140, x1: 186, y: 76 }];
		const shapes = [['#'], ['.#.', '###'], ['.##.', '#..#', '.##.'], ['#..#', '....', '#..#']];
		const textures = shapes.map((rows, i) => pixelTexture(`bubble${i}`, rows));
		for (const [pi, pool] of pools.entries()) {
			for (let k = 0; k < 3; k++) {
				const b = new Sprite(textures[0]);
				b.anchor.set(0.5, 1);
				b.roundPixels = true;
				root.addChild(b);
				const seed = pi * 13 + k * 5.1;
				const every = 1.6 + hash(seed) * 1.8;
				actors.push((t) => {
					const cycle = (t + hash(seed + 1) * every) / every;
					const n = Math.floor(cycle);
					const a = frac(cycle);
					const life = 0.55;
					b.visible = a < life;
					if (!b.visible) return;
					const step = Math.min(3, Math.floor((a / life) * 4));
					b.texture = textures[step];
					b.tint = step === 3 ? GOLD : step === 0 ? ORANGE : 0xffce73;
					const x = pool.x0 + Math.floor(hash(seed + n * 3) * (pool.x1 - pool.x0));
					b.position.set(x, pool.y - (step === 3 ? 1 : 0));
				});
			}
		}
	};

	const addSmoke = (x: number, y: number, seed: number) => {
		for (let k = 0; k < 4; k++) {
			const p = dot(SMOKE);
			root.addChild(p);
			const span = 2.4 + hash(seed + k) * 1.2;
			const offset = k * (span / 4);
			actors.push((t) => {
				const a = frac((t + offset) / span);
				const rise = Math.floor(a * 26);
				const sway = Math.round(Math.sin(a * 6 + seed) * (1 + a * 3));
				p.position.set(x + sway, y - 6 - rise);
				p.alpha = Math.round(((1 - a) * 0.5) / 0.1) * 0.1;
			});
		}
	};
	const addEmbers = (ex: number, ey: number, phase: number) => {
		const count = 6;
		for (let k = 0; k < count; k++) {
			const e = dot(GOLD);
			root.addChild(e);
			const seed = phase * 31 + k * 7.3;
			const span = 1.6 + hash(seed) * 1.2;
			const offset = hash(seed + 1) * 3;
			actors.push((t) => {
				const cycle = (t + offset) / span;
				const n = Math.floor(cycle);
				const a = frac(cycle);
				const rise = a * (18 + hash(seed + n) * 22);
				const sway = Math.sin(a * 5 + n + k) * (1.5 + a * 2) + (hash(seed + n * 3) - 0.5) * 6;
				e.position.set(Math.round(ex + sway), Math.round(ey + 2 - rise));
				e.tint = a < 0.35 ? GOLD : a < 0.7 ? ORANGE : RED;
				e.visible = a < 0.92 && hash(seed + n * 5) > 0.25;
			});
		}
	};
	let sceneStarted = 0;

	const build = () => {
		root.removeChildren().forEach((c) => c.destroy());
		actors = [];
		sceneStarted = performance.now();
		const orient = props.portrait ? 'port' : 'land';
		const plate = (life as unknown as Record<string, Plate>)[`${props.scene}_${orient}`];
		const textures = plate?.sheet ? sheet(plate.sheet) : [];
		for (const it of plate?.items ?? []) {
			const tex = it.frames.map((i) => textures[i]).filter(Boolean);
			if (!tex.length) continue;
			const s = new Sprite(tex[0]);
			s.position.set(it.x, it.y);
			s.roundPixels = true;
			root.addChild(s);
			if (it.type === 'glow') {
				const phase = it.phase ?? 0;
				actors.push((t) => {
					// stepped breathing: two slow waves and a quick flicker, 12 steps a second, 0.06 alpha steps
					const q = Math.floor(t * 12) / 12;
					const v = (orient === 'land' ? 0.46 : 0.32) + 0.18 * Math.sin(q * 1.7 + phase * 9) + 0.08 * Math.sin(q * 5.3 + phase * 3) + 0.07 * (hash(Math.floor(t * 12) + phase * 100) - 0.5);
					s.alpha = Math.max(0, Math.round(v / 0.06) * 0.06);
				});
			} else if (it.type === 'lava') {
				actors.push((t) => (s.texture = tex[Math.floor(t * (it.fps ?? 6)) % tex.length]));
			} else if (it.type === 'loop') {
				// 12-12 round 2: a drawn 12-drawing loop (cage, chain, banners, fires, cauldron), straight through
				const fps = it.fps ?? 8;
				const phase = it.phase ?? 0;
				actors.push((t) => (s.texture = tex[(Math.floor(t * fps) + phase) % tex.length]));
				if (it.emberX !== undefined) addEmbers(it.emberX, it.emberY ?? it.y, phase);
			} else {
				const order = [0, 2, 1, 3, 5, 4];
				const fps = it.fps ?? 10;
				const phase = it.phase ?? 0;
				actors.push((t) => (s.texture = tex[order[(Math.floor(t * fps) + phase) % order.length] % tex.length]));
				addEmbers(it.emberX ?? it.x, it.emberY ?? it.y, phase);
			}
		}
		addMist(orient);
		if (props.scene === 'fg') addBubbles(orient);
		if (props.scene === 'sfg')
			for (const [i, it] of (plate?.items ?? []).entries())
				if (it.type === 'flame' || (it.type === 'loop' && it.emberX !== undefined)) addSmoke(it.emberX ?? it.x, it.emberY ?? it.y, i * 3.7);
		// Mine Rail (12-14): the drops, the bat and the ore are drawn loops in sceneLife.json now; Loot Knight's
		// spider, coded drips, bat and rat belong to its dungeon plate
		if (MINE_RAIL_DRAWN_LIFE || props.scene !== 'mg') return;
		if (orient === 'land') addSpider();
		const M = MG[orient];
		for (const [i, d] of M.drips.entries()) {
			const drop = dot(WATER);
			const splashL = dot(WATER);
			const splashR = dot(WATER);
			root.addChild(drop, splashL, splashR);
			actors.push((t) => {
				const local = (t + d.phase) % d.every;
				const fall = 0.9 + i * 0.1;
				const fallFrac = local / fall;
				drop.visible = fallFrac < 1 && local > 0;
				const g = fallFrac * fallFrac;
				drop.position.set(d.x, Math.round(d.from + (d.to - d.from) * g));
				drop.height = fallFrac > 0.4 ? 2 : 1;
				const sp = local - fall;
				const on = sp >= 0 && sp < 0.25;
				splashL.visible = splashR.visible = on;
				const off = 1 + Math.floor(sp * 8);
				splashL.position.set(d.x - off, d.to - 1 - (off < 2 ? 1 : 0));
				splashR.position.set(d.x + off, d.to - 1 - (off < 2 ? 1 : 0));
			});
		}
		const crit = sheet('critters');
		const C = (life as unknown as { critters: { bat: number[]; rat: number[] } }).critters;
		if (crit.length) {
			const b = M.bat;
			const bat = new Sprite(crit[C.bat[0]]);
			bat.anchor.set(0.5);
			bat.roundPixels = true;
			root.addChild(bat);
			actors.push((t) => {
				const local = (t + b.phase) % b.every;
				const dur = 1.8;
				const p = local / dur;
				bat.visible = p < 1;
				if (!bat.visible) return;
				const e = p * p * (3 - 2 * p) * 0.5 + p * 0.5;
				const bx = b.from[0] + (b.to[0] - b.from[0]) * e;
				const by = b.from[1] + (b.to[1] - b.from[1]) * e + Math.sin(p * 9) * 4;
				bat.position.set(Math.round(bx), Math.round(by));
				// it comes toward the viewer in whole-number sizes
				const size = orient === 'land' ? (p < 0.3 ? 1 : p < 0.6 ? 2 : 3) : 2;
				bat.scale.set(b.to[0] < b.from[0] ? -size : size, size);
				bat.texture = crit[C.bat[Math.floor(local * 9) % 2]];
			});
			const r = M.rat;
			if (r) {
				const rat = new Sprite(crit[C.rat[0]]);
				rat.anchor.set(0.5, 1);
				rat.roundPixels = true;
				root.addChild(rat);
				actors.push((t) => {
					const local = (t + r.phase) % r.every;
					const run = 0.9;
					const sniff = 1.4;
					rat.visible = local < run * 2 + sniff;
					if (!rat.visible) return;
					let x: number;
					let dir = 1;
					let frame = Math.floor(local * 14) % 2;
					if (local < run) x = r.enter + (r.stop - r.enter) * (local / run);
					else if (local < run + sniff) {
						x = r.stop;
						frame = Math.floor(local * 3) % 2;
					} else {
						x = r.stop - (r.stop - r.enter) * ((local - run - sniff) / run);
						dir = -1;
					}
					rat.position.set(Math.round(x), r.y);
					rat.scale.set(dir, 1);
					rat.texture = crit[C.rat[frame]];
				});
			}
		}
	};

	$effect(() => {
		props.scene;
		props.portrait;
		(app.stateApp.loadedAssets ?? {})['lkLifeCritters'];
		build();
	});
	$effect(() => {
		root.position.set(props.x, props.y);
		root.scale.set(props.scale);
	});

	onMount(() => {
		let raf = 0;
		const tick = (now: number) => {
			const t = Math.max(0, now - sceneStarted) / 1000;
			for (const actor of actors) actor(t);
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => {
			cancelAnimationFrame(raf);
			root.destroy({ children: true });
		};
	});
</script>
