<script lang="ts">
	/**
	 * Loot Knight backdrop life, over the 512×288 / 240×427 pixel plate (Background.svelte), all in whole plate dots.
	 * 2027-01-01 (「繼續加強背景動態效果」) design/build_scene_stir.py drew what stirs most (game/sceneStir.json):
	 *   fire   every torch, brazier and candle its own; on the game's big moments (castReaction) they flare
	 *   light  the stones round a fire, lit as far as it reaches in that drawing
	 *   lamp, ring, splash, crystal, steam   a lamp passing far down the passage, the drop's rings, the lava's foot …
	 *   bats, a rat, a spider (base game), a fish in the lava (free games), a ghost (the boss's hall): now and then
	 * From before (game/sceneLife.json): the cage, the chains, the banners, the cauldron, the lava (design/build_lava.py).
	 * Drawn here: embers, drips, the floor's mist, bubbles, smoke.
	 * Everything stays in the strips beside the board (it covers the middle); a visitor comes, goes, and is long away.
	 * Plain pixi objects on one container, on our own frame clock (no reactive props per frame).
	 */
	import { Container, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import life from '../game/sceneLife.json';
	import stir from '../game/sceneStir.json';
	import { stateGame } from '../game/stateGame.svelte';

	type Props = { scene: 'mg' | 'fg' | 'sfg'; portrait: boolean; x: number; y: number; scale: number };
	type Item = { type: 'lava' | 'loop'; frames: number[]; x: number; y: number; fps?: number; phase?: number};
	/** sceneStir.json: `p_…` belongs to the upright plate; a fire's second dozen is the flare */
	type Stir = { name: string; frames: number[]; x: number; y: number; fps?: number; phase?: number; emberX?: number; emberY?: number; bright?: number };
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
		'fg/life_land': 'lkLifeFgLand',
		'fg/life_port': 'lkLifeFgPort',
		'sfg/life_land': 'lkLifeSfgLand',
		critters: 'lkLifeCritters',
		stir_mg: 'lkStirMg',
		stir_fg: 'lkStirFg',
		stir_sfg: 'lkStirSfg',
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
			// along the top beam of the rack, out from behind the board
			rat: { y: 190, enter: 112, stop: 62, every: 16, phase: 11 },
		},
		port: {
			drips: [
				{ x: 22, from: 8, to: 352, every: 4.6, phase: 1.2 },
				{ x: 221, from: 16, to: 352, every: 6.1, phase: 3.4 },
			],
			rat: { y: 352, enter: 254, stop: 196, every: 19, phase: 13 },
		},
	} as const;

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
		const poses = stirOf('critters', 'spider');
		if (!poses.length) return;
		const thread = dot(0xa0918a);
		const spider = new Sprite(poses[0]);
		spider.anchor.set(0.5, 0.25);
		spider.roundPixels = true;
		thread.alpha = 0.6;
		root.addChild(thread, spider);
		// 12-12 round 2 plate: from the cobweb in the left alcove (plate px)
		const X = 70;
		const TOP = 50;
		const DEEP = 52;
		const every = 21;
		const phase = 10;
		actors.push((t) => {
			const local = (t + phase) % every;
			const down = 2.6;
			const hang = 4.4;
			const up = 2.2;
			let y: number;
			let pose = 0;
			if (local < down) {
				// it lets itself down in three runs
				const p = (local / down) * 3;
				const run = Math.min(2, Math.floor(p));
				const q = Math.min(1, (p - run) * 1.5);
				y = (DEEP / 3) * (run + q * (2 - q));
				pose = q < 1 ? Math.floor(t * 12) : 0;
			} else if (local < down + hang) {
				y = DEEP + Math.round(Math.sin((local - down) * 2.2) * 1.4 * Math.exp(-(local - down) * 0.5));
				pose = local - down > 2 && local - down < 2.8 ? Math.floor(t * 8) : 0;
			} else if (local < down + hang + up) {
				y = DEEP * (1 - (local - down - hang) / up);
				pose = Math.floor(t * 14);
			} else y = -8;
			const on = y > 0;
			spider.visible = thread.visible = on;
			if (!on) return;
			spider.texture = poses[pose % poses.length];
			spider.position.set(X, TOP + Math.round(y));
			thread.position.set(X, TOP);
			thread.height = Math.max(1, Math.round(y));
		});
	};

	// ── sceneStir.json ──────────────────────────────────────────────────────
	const STIR = stir as Record<string, Stir[]>;
	const sheetOf = (which: string) => sheet(which === 'critters' ? 'critters' : `stir_${which}`);
	const stirOf = (which: string, name: string): Texture[] => {
		const textures = sheetOf(which);
		const item = STIR[which].find((one) => one.name === name);
		return (item?.frames ?? []).map((i) => textures[i]).filter(Boolean);
	};
	/** the fires shoot up when the game cheers: seconds on the scene's clock */
	const FLARE_S = 1.25;
	let flareAt = -99;
	const flaring = (t: number) => t >= flareAt && t < flareAt + FLARE_S;

	const addStir = (orient: 'land' | 'port') => {
		const textures = sheetOf(props.scene);
		for (const [i, raw] of STIR[props.scene].entries()) {
			const upright = raw.name.startsWith('p_');
			if (upright !== (orient === 'port')) continue;
			const name = raw.name.replace('p_', '');
			const tex = raw.frames.map((k) => textures[k]).filter(Boolean);
			if (!tex.length || name === 'ghost') continue;
			const s = new Sprite(tex[0]);
			s.position.set(raw.x, raw.y);
			s.roundPixels = true;
			root.addChild(s);
			const fps = raw.fps ?? 10;
			const phase = raw.phase ?? 0;
			if (name === 'fire') {
				const half = tex.length / 2;
				actors.push((t) => (s.texture = tex[((Math.floor(t * fps) + phase) % half) + (flaring(t - i * 0.05) ? half : 0)]));
				addEmbers(raw.emberX ?? raw.x, raw.emberY ?? raw.y, phase + i);
				addBurst(raw.emberX ?? raw.x, raw.emberY ?? raw.y, i);
			} else if (name === 'light') {
				actors.push((t) => (s.texture = tex[flaring(t - i * 0.05) ? (raw.bright ?? 0) : Math.floor(t * fps) % tex.length]));
			} else if (name === 'lamp') {
				actors.push((t) => show(s, tex, (t + 9) % 17, 8));
			} else if (name === 'ring') {
				const d = MG.land.drips[1];
				actors.push((t) => show(s, tex, ((t + d.phase) % d.every) - 1, 12));
			} else if (name === 'fish') {
				actors.push((t) => show(s, tex, (t + 7.5) % 12, 13));
			} else {
				actors.push((t) => (s.texture = tex[(Math.floor(t * fps) + phase + i * 5) % tex.length]));
			}
		}
	};
	/** once through, from `local` = 0; not there before and after */
	const show = (s: Sprite, tex: Texture[], local: number, fps: number) => {
		const k = Math.floor(local * fps);
		s.visible = k >= 0 && k < tex.length;
		if (s.visible) s.texture = tex[k];
	};
	/** a flare throws sparks */
	const addBurst = (ex: number, ey: number, i: number) => {
		for (let k = 0; k < 9; k++) {
			const e = dot(GOLD);
			e.visible = false;
			root.addChild(e);
			const seed = i * 17 + k * 3.7;
			const wide = (hash(seed) - 0.5) * 30;
			const high = 22 + hash(seed + 1) * 26;
			const span = 0.7 + hash(seed + 2) * 0.5;
			actors.push((t) => {
				const a = (t - flareAt - i * 0.05 - hash(seed + 3) * 0.2) / span;
				e.visible = a >= 0 && a < 1;
				if (!e.visible) return;
				e.position.set(Math.round(ex + wide * a), Math.round(ey - high * (1 - (1 - a) ** 2) + 9 * a * a));
				e.tint = a < 0.4 ? GOLD : a < 0.72 ? ORANGE : RED;
			});
		}
	};

	/** three bats, one behind the other, out of the dark toward the viewer: each size is drawn */
	const addBats = (orient: 'land' | 'port') => {
		const sizes = [0, 1, 2].map((i) => stirOf('critters', `bat${i}`));
		if (!sizes[2].length) return;
		const way = orient === 'land' ? { a: [452, 68], b: [398, 52], c: [506, -22] } : { a: [150, 92], b: [215, 96], c: [-26, 24] };
		const every = orient === 'land' ? 14 : 17;
		for (let k = 0; k < 3; k++) {
			const bat = new Sprite(sizes[0][0]);
			bat.anchor.set(0.5);
			bat.roundPixels = true;
			root.addChild(bat);
			actors.push((t) => {
				const p = (((t + every - 6) % every) - k * 0.34) / (2.1 + k * 0.15);
				bat.visible = p >= 0 && p < 1;
				if (!bat.visible) return;
				const q = p * (0.45 + 0.55 * p);
				const at = (n: number) => (1 - q) ** 2 * way.a[n] + 2 * q * (1 - q) * way.b[n] + q * q * way.c[n];
				const wing = t * (10 + k) + k * 2;
				const tex = sizes[p < 0.34 ? 0 : p < 0.7 ? 1 : 2];
				// it rises on the downstroke
				bat.position.set(Math.round(at(0) + (k - 1) * 9 * q), Math.round(at(1) + k * 5 * q + Math.sin((wing / 6) * Math.PI * 2) * (1 + 2 * p)));
				bat.texture = tex[Math.floor(wing) % tex.length];
			});
		}
	};

	/** out along the beam, up on its toes to sniff, a little further, and back in a hurry */
	const addRat = (r: { y: number; enter: number; stop: number; every: number; phase: number }) => {
		const poses = stirOf('critters', 'rat');
		if (poses.length < 18) return;
		const rat = new Sprite(poses[0]);
		rat.anchor.set(0.5, 1);
		rat.roundPixels = true;
		root.addChild(rat);
		const first = r.enter + (r.stop - r.enter) * 0.62;
		actors.push((t) => {
			const local = (t + r.phase) % r.every;
			const inward = Math.sign(r.stop - r.enter);
			let x = r.enter;
			let pose = -1;
			let dir = inward;
			if (local < 0.75) {
				x = r.enter + (first - r.enter) * (local / 0.75);
				pose = Math.floor(local * 20) % 10;
			} else if (local < 2.35) {
				x = first;
				pose = 10 + (Math.floor((local - 0.75) * 9) % 8);
			} else if (local < 2.8) {
				x = first + (r.stop - first) * ((local - 2.35) / 0.45);
				pose = Math.floor(local * 20) % 10;
			} else if (local < 4.3) {
				x = r.stop;
				pose = 10 + (Math.floor((local - 2.8) * 8) % 8);
			} else if (local < 5.2) {
				x = r.stop + (r.enter - r.stop) * ((local - 4.3) / 0.9);
				pose = Math.floor(local * 24) % 10;
				dir = -inward;
			}
			rat.visible = pose >= 0;
			if (pose < 0) return;
			rat.position.set(Math.round(x), r.y + 1);
			rat.scale.x = dir;
			rat.texture = poses[pose];
		});
	};

	/** it comes out of one wall, looks round and goes into the other; left and right by turns */
	const addGhost = (orient: 'land' | 'port') => {
		const poses = stirOf('sfg', 'ghost');
		if (!poses.length) return;
		const ghost = new Sprite(poses[0]);
		ghost.anchor.set(0.5);
		ghost.roundPixels = true;
		root.addChild(ghost);
		const ways =
			orient === 'land'
				? [
						{ from: 8, to: 98, y: 84 },
						{ from: 508, to: 404, y: 40 },
					]
				: [
						{ from: 22, to: 214, y: 78 },
						{ from: 218, to: 24, y: 92 },
					];
		const every = 15;
		const long = 6.5;
		actors.push((t) => {
			const cycle = (t + every - 5) / every;
			const way = ways[Math.floor(cycle) % ways.length];
			const p = (frac(cycle) * every) / long;
			ghost.visible = p < 1;
			if (!ghost.visible) return;
			// it slows down in the middle, where it looks at the board
			const q = p + Math.sin(p * Math.PI * 2) * 0.11;
			ghost.position.set(Math.round(way.from + (way.to - way.from) * q), Math.round(way.y + Math.sin(t * 1.5) * 5 - q * 8));
			ghost.scale.x = way.to > way.from ? 1 : -1;
			ghost.texture = poses[Math.floor(t * 8) % poses.length];
			ghost.alpha = Math.round(Math.min(1, p * 5, (1 - p) * 4) * 0.9 * 8) / 8;
		});
	};

	const addBubbles = (orient: 'land' | 'port') => {
		const pools =
			orient === 'land'
				? [
						// 12-12 round 2 plate: the left lava pool, the foot of the right fall
						{ x0: 12, x1: 78, y: 252 },
						{ x0: 438, x1: 470, y: 222 },
					]
				: [{ x0: 4, x1: 30, y: 334 }];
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
		flareAt = -99;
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
			const fps = it.fps ?? (it.type === 'lava' ? 6 : 8);
			const phase = it.phase ?? 0;
			actors.push((t) => (s.texture = tex[(Math.floor(t * fps) + phase) % tex.length]));
		}
		addStir(orient);
		addMist(orient);
		if (props.scene === 'fg') {
			addBubbles(orient);
			for (const [k, [x, y]] of (orient === 'land' ? [[30, 236], [80, 240], [452, 200]] : [[14, 318]]).entries()) addEmbers(x, y, 20 + k);
		}
		if (props.scene === 'sfg') {
			for (const [i, it] of STIR.sfg.entries()) if (it.name === 'fire' && orient === 'land') addSmoke(it.emberX ?? it.x, (it.emberY ?? it.y) - 4, i * 3.7);
			addGhost(orient);
			return;
		}
		addBats(orient);
		if (props.scene !== 'mg') return;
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
				// (on the puddle it has rings of its own)
				splashL.visible = splashR.visible = on && !(orient === 'land' && i === 1);
				const off = 1 + Math.floor(sp * 8);
				splashL.position.set(d.x - off, d.to - 1 - (off < 2 ? 1 : 0));
				splashR.position.set(d.x + off, d.to - 1 - (off < 2 ? 1 : 0));
			});
		}
		addRat(M.rat);
	};

	$effect(() => {
		props.scene;
		props.portrait;
		(app.stateApp.loadedAssets ?? {})['lkLifeCritters'];
		(app.stateApp.loadedAssets ?? {})['lkStirMg'];
		build();
	});
	/** the torches take part in the big moments, on the blow the figure lands */
	const CHEER = ['winBig', 'dash', 'duel', 'duelWon', 'duelLost'];
	$effect(() => {
		const { kind, at, then } = stateGame.castReaction;
		const moment = CHEER.includes(kind) ? (at ?? performance.now()) : then && CHEER.includes(then.kind) ? (then.at ?? performance.now()) : undefined;
		if (moment !== undefined) flareAt = (moment - sceneStarted) / 1000;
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
