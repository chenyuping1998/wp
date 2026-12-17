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
	import sceneObjects from '../game/heroSceneLife.json';

	type Props = { scene: 'mg' | 'fg' | 'sfg'; portrait: boolean; x: number; y: number; scale: number };
	type Item = { type: 'flame' | 'glow' | 'lava'; frames: number[]; x: number; y: number; fps?: number; phase?: number; emberX?: number; emberY?: number };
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
				{ x: 497, from: 40, to: 168, every: 5.6, phase: 2.9 },
			],
			bat: { from: [456, 118], to: [540, -20], every: 17, phase: 6 },
			rat: { y: 251, enter: -12, stop: 70, every: 21, phase: 11 },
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

	const build = () => {
		root.removeChildren().forEach((c) => c.destroy());
		actors = [];
		const orient = props.portrait ? 'port' : 'land';
		// Hero Squad 12-11: the main game's plate is the forest camp now (heroSquad/scene/mg): Loot Knight's
		// torches, drips, bat and rat belonged to its dungeon plate. The camp's own life (fire, banner, lantern)
		// comes from the BG object sheets of a later batch.
		// 12-11 batch 3: the crystal cave and the dragon's lair are Hero Squad's own plates now too (heroSquad/scene),
		// so Loot Knight's flame / glow / lava cut-outs no longer match anything: every scene takes its objects from
		// heroSceneLife.json, the camp also its pixel-effect fire, fireflies and leaves
		buildObjects(props.scene, orient);
		if (props.scene === 'mg') buildCamp(orient);
	};

	// 12-11 the forest camp's life from wp/library/pixelfx (design/build_hero_fx.py, game palette, 1 fx px = 1 plate px):
	// the fire burns in the stone ring, fireflies wander the dark wood on both sides, now and then leaves come down
	// from the big tree on the left. Only in the side bands (the board covers the middle): each field is clipped.
	const CAMP = {
		land: { fire: [120, 246], flies: [[0, 60, 160, 170], [360, 40, 152, 190]], leaves: [[0, 0, 170, 230]] },
		port: { fire: [100, 110], flies: [[0, 130, 240, 140]], leaves: [[120, 0, 120, 120]] },
	} as const;
	const fxSheet = (name: string): Texture[] => {
		const list = (app.stateApp.loadedAssets ?? {})[`hsfx_${name}`];
		return Array.isArray(list) ? (list as Texture[]) : [];
	};
	const field = (name: string, box: readonly number[], fps: number, phase: number) => {
		const tex = fxSheet(name);
		if (!tex.length) return;
		const [bx, by, bw, bh] = box;
		const clip = new Graphics().rect(bx, by, bw, bh).fill(0xffffff);
		const s = new Sprite(tex[0]);
		s.roundPixels = true;
		// the field is 320 px wide: centre it on the band so its edge never shows
		s.position.set(Math.round(bx + bw / 2 - tex[0].width / 2), by);
		s.mask = clip;
		root.addChild(clip, s);
		actors.push((t) => (s.texture = tex[Math.floor(t * fps + phase) % tex.length]));
	};
	// the moving objects of the batch-3 sheets (design/cels/build_hero_scene.py): swings ping-pong, one-shots
	// (a drip, a lava bubble, coins sliding) play once every `every` s and rest on their first drawing
	type SceneObj = { obj: string; x: number; y: number; hang?: boolean; fps: number; swing?: boolean; every?: number; phase?: number };
	const buildObjects = (scene: 'mg' | 'fg' | 'sfg', orient: 'land' | 'port') => {
		const list = (sceneObjects as Record<string, SceneObj[]>)[`${scene}_${orient}`] ?? [];
		for (const it of list) {
			const list2 = (app.stateApp.loadedAssets ?? {})[`hsObj_${it.obj}`];
			const tex = Array.isArray(list2) ? (list2 as Texture[]) : [];
			if (!tex.length) continue;
			const s = new Sprite(tex[0]);
			s.anchor.set(0.5, it.hang ? 0 : 1);
			s.roundPixels = true;
			s.position.set(it.x, it.y);
			root.addChild(s);
			const n = tex.length;
			const phase = it.phase ?? 0;
			if (it.every) {
				const every = it.every;
				actors.push((t) => {
					const f = Math.floor((((t + phase) % every) + every) % every * it.fps);
					s.texture = tex[f < n ? f : 0];
				});
			} else if (it.swing) {
				// 0 1 2 3 2 1 …, the swing's ends held a beat longer
				const order = [0, 0, 1, 2, 3, 3, 2, 1];
				actors.push((t) => (s.texture = tex[order[Math.floor(t * it.fps + phase) % order.length] % n]));
			} else {
				actors.push((t) => (s.texture = tex[Math.floor(t * it.fps + phase) % n]));
			}
		}
	};
	const buildCamp = (orient: 'land' | 'port') => {
		const C = CAMP[orient];
		const fire = fxSheet('bg_campfire');
		if (fire.length) {
			const s = new Sprite(fire[0]);
			s.anchor.copyFrom(fire[0].defaultAnchor ?? { x: 0.5, y: 1 });
			s.roundPixels = true;
			s.position.set(C.fire[0], C.fire[1]);
			root.addChild(s);
			actors.push((t) => (s.texture = fire[Math.floor(t * 15) % fire.length]));
		}
		C.flies.forEach((box, i) => field('bg_fireflies', box, 10, i * 13));
		C.leaves.forEach((box, i) => field('bg_leaves', box, 8, i * 7));
	};

	$effect(() => {
		props.scene;
		props.portrait;
		(app.stateApp.loadedAssets ?? {})['lkLifeCritters'];
		(app.stateApp.loadedAssets ?? {})['hsfx_bg_campfire'];
		(app.stateApp.loadedAssets ?? {})['hsObj_lantern'];
		build();
	});
	$effect(() => {
		root.position.set(props.x, props.y);
		root.scale.set(props.scale);
	});

	onMount(() => {
		let raf = 0;
		const start = performance.now();
		const tick = (now: number) => {
			const t = (now - start) / 1000;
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
