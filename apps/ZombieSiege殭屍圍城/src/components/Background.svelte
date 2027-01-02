<script lang="ts" module>
	/** a light that is over in a moment (a shot, a shell), from a point on the stage; without one, from the right */
	export type EmitterEventBackground = { type: 'sceneFlash'; from?: { x: number; y: number } | null; tint: number; power: number };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics, Rectangle as Rect, RenderTexture, Sprite, Texture } from 'pixi.js';
	import { Rectangle, getContextApp, getContextParent } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { musicClock } from '../game/musicClock';
	import { FLASH_SECONDS, sceneClouds, sceneCrows, sceneLights, type Beam, type Cloud, type Flash, type Light, type SceneName } from '../game/sceneLights';

	/**
	 * The scene behind the board: the rooftop at dusk, by night (HOLD TILL DAWN), by night with the richer light
	 * (BACKUP ARRIVES, ALL-OUT ASSAULT), and the sunrise of the last free spin, 512x300 (portrait 292x512) px pictures.
	 * Picture and moving objects are drawn off screen at a whole-number scale and shown from there, so every art px has
	 * the same size on every screen. The objects stand at the right side, clear of the board, and rest most of the time;
	 * only the canvas on the line and the lights never do.
	 *
	 * The light is real (game/sceneLights.ts): clouds, crows and beams pass behind what stands on the roof, and every lamp
	 * lights the wood, the steel and the floor near it. From back to front:
	 *   plate, clouds, sky light (added), front cut-out, objects, [shapes of light x what the front and the objects give back, glows] (added), lamp
	 * The light pictures are drawn at 1 px per art px, so a beam's edge is as coarse as the drawings. Upright screens
	 * show the picture alone: the board and the crew cover all but its edges.
	 */
	const context = getContext();
	const app = getContextApp();
	const parent = getContextParent();

	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.height > canvas.width);
	const scene: SceneName = $derived(
		context.stateGame.gameType !== 'freegame' ? 'Mg' : context.stateGame.dawnBroke ? 'Dawn' : context.stateGame.bonusType === 'FG' ? 'Fg' : 'Sfg',
	);
	const plateKey = $derived(`zsScene${scene}${portrait ? 'Port' : ''}`);
	const width = $derived(portrait ? 292 : 512);
	const height = $derived(portrait ? 512 : 300);
	const scale = $derived(Math.max(canvas.width / width, canvas.height / height));

	/**
	 * drawing index and seconds, played once every `every` s; drawing -1 = not there. `go` walks the object along
	 * while its steps run, `loop` repeats them for the length of the walk.
	 */
	type Moving = {
		key: string; x: number; y: number; every: number; offset?: number; rest?: number;
		steps: [number, number][]; go?: { x: number; y: number; seconds: number };
	};
	const beats = (order: number[], hold: number): [number, number][] => order.map((n) => [n, hold]);
	const climb = (every: number, offset: number): Moving => ({
		key: 'zsObjClimb', x: 440, y: 150, every, offset, rest: -1,
		// two hands on the ledge, the head comes up, a look, a wave, and down again
		steps: [[0, 0.5], [1, 0.3], [2, 0.35], [3, 0.7], [4, 0.4], [5, 0.35], [6, 0.35], [5, 0.35], [3, 0.4], [2, 0.3], [0, 0.4]],
	});
	const flare: Moving = { key: 'zsObjFlare', x: 474, y: -48, every: 17, offset: 9, rest: -1, steps: beats([0, 1, 2, 3, 4, 5], 0.18), go: { x: -26, y: 200, seconds: 8 } };
	const OBJECTS: Record<string, Moving[]> = {
		Mg: [
			// a shape shuffles past behind the parapet
			{ key: 'zsObjWalkers', x: 512, y: 169, every: 21, offset: 6, rest: -1, steps: beats([0, 1, 2, 3, 4, 5, 6, 7], 0.17), go: { x: -150, y: 0, seconds: 11 } },
			// the shop sign stutters and stays lit
			{ key: 'zsObjNeon', x: 392, y: 30, every: 11, rest: 3, steps: [[0, 0.07], [1, 0.12], [2, 0.07], [0, 0.5], [1, 0.09], [0, 0.07], [3, 0.1], [0, 0.07], [1, 0.6]] },
			// the canvas on the line fills and streams in the wind, without an end (design/build_scene_cloth.py)
			{ key: 'zsObjSheet', x: 404, y: 152, every: 4, offset: 0, steps: beats(Array.from({ length: 60 }, (_, i) => i), 1 / 15) },
		],
		Fg: [climb(13, 3), flare],
		Sfg: [climb(10, 2), flare],
		Dawn: [],
	};
	/** parts of the picture that stand in front of the walker: the sign's posts and the washing line's */
	const FRONT: Record<string, [number, number, number, number][]> = { Mg: [[377, 118, 18, 118], [395, 160, 14, 76], [419, 118, 10, 84]] };

	const root = new Container();
	const plate = new Sprite(Texture.EMPTY);
	const objects = new Container();
	/** the night over the sunrise while it fades */
	const before = new Sprite(Texture.EMPTY);
	before.visible = false;
	const clouds = new Container();
	const front = new Sprite(Texture.EMPTY);
	const lamp = new Sprite(Texture.EMPTY);
	lamp.visible = false;

	// ── the light pictures, drawn on black; the sky's and the near one are added to the scene ──
	const skyLight = new Container();
	const skyShapes = new Container();
	const skyBeams = new Graphics();
	skyLight.addChild(skyShapes, skyBeams);
	const nearLight = new Container();
	const surfShapes = new Container();
	const albedo = new Sprite(Texture.EMPTY);
	/** the moving objects again, over the front: they take the light with their own colours, not with what is behind */
	const mirror = new Container();
	/** albedo + mirror in one opaque picture: the lights, which are not opaque, cannot be the factor */
	const givesBack = new Container();
	givesBack.addChild(albedo, mirror);
	const factor = new Sprite(Texture.EMPTY);
	factor.blendMode = 'multiply';
	const airShapes = new Container();
	const airBeams = new Graphics();
	nearLight.addChild(surfShapes, factor, airShapes, airBeams);
	skyBeams.blendMode = airBeams.blendMode = 'add';
	let skyPicture: RenderTexture | null = null;
	let nearPicture: RenderTexture | null = null;
	let factorPicture: RenderTexture | null = null;
	const skyGlow = new Sprite(Texture.EMPTY);
	const nearGlow = new Sprite(Texture.EMPTY);
	skyGlow.blendMode = nearGlow.blendMode = 'add';
	skyGlow.visible = nearGlow.visible = false;
	root.addChild(plate, clouds, skyGlow, front, objects, before, nearGlow, lamp);
	const display = new Sprite(Texture.EMPTY);
	display.label = 'roof-scene';
	display.zIndex = -3;
	parent.addToParent(display);
	let target: RenderTexture | null = null;
	let k = 1;
	let moving: { s: Sprite; twin: Sprite | null; list: Texture[]; o: Moving }[] = [];
	let cuts: Texture[] = [];
	let shown = '';
	let brokeAt = -1;
	const loaded = () => (app.stateApp.loadedAssets ?? {}) as Record<string, unknown>;
	const picture = (key: string) => {
		const found = loaded()[key];
		return found instanceof Texture ? found : Texture.EMPTY;
	};

	/** everything a scene's light needs is there: until then, and upright, the plain picture stands */
	let lit = false;
	let scatters = 0;
	let flashes: Flash[] = [];
	let sceneAt = performance.now();
	/** the light is down while a reel is teased, 0..1 */
	let hush = 0;
	/** how bright the picture itself stands: a little down, for the lamps to tell */
	const AMBIENT: Record<SceneName, number> = { Mg: 0.86, Fg: 0.9, Sfg: 0.9, Dawn: 1 };
	const SIGN = [0, 0.55, 0.3, 1];

	const shape = (name: string) => picture(`zsLight_${name}`);
	/** as many sprites as there are things to show, used again every time */
	const fill = <T extends Light | Cloud>(holder: Container, list: T[], dress?: (s: Sprite, item: T) => void) => {
		while (holder.children.length < list.length) holder.addChild(new Sprite(Texture.EMPTY));
		holder.children.forEach((child, i) => {
			const s = child as Sprite;
			const item = list[i];
			s.visible = !!item;
			if (!item) return;
			const texture = shape(item.shape);
			if (s.texture !== texture) {
				s.texture = texture;
				if (texture.defaultAnchor) s.anchor.copyFrom(texture.defaultAnchor);
			}
			s.position.set(item.x, item.y);
			dress?.(s, item);
		});
	};
	const glow = (s: Sprite, light: Light) => {
		s.blendMode = 'add';
		s.tint = light.tint;
		s.alpha = light.a;
	};
	const wedge = (g: Graphics, list: Beam[]) => {
		g.clear();
		for (const b of list) {
			const edge = (side: number) => {
				const at = ((b.angle + (side * b.spread) / 2) * Math.PI) / 180;
				return [b.x + Math.cos(at) * b.length, b.y + Math.sin(at) * b.length];
			};
			g.poly([b.x, b.y, ...edge(-1), ...edge(1)]).fill({ color: b.tint, alpha: b.a });
		}
	};
	const grey = (v: number) => Math.round(Math.min(1, v) * 255) * 0x010101;

	context.eventEmitter.subscribeOnMount({
		sceneFlash: ({ from, tint, power }) => {
			if (!lit) return;
			const x = from ? (from.x - display.x) / scale : 470;
			const y = from ? (from.y - display.y) / scale : 200;
			flashes = [...flashes, { x, y, tint, power, at: (performance.now() - sceneAt) / 1000 }];
		},
		soundScatterCounterIncrease: () => (scatters += 1),
		soundScatterCounterClear: () => (scatters = 0),
	});

	$effect(() => {
		const next = picture(plateKey);
		if (scene === 'Dawn' && shown.startsWith('zsScene') && !shown.includes('Dawn') && !shown.includes('Mg') && shown.endsWith('Port') === portrait) {
			before.texture = plate.texture;
			before.visible = true;
			brokeAt = performance.now();
		} else before.visible = false;
		if (shown !== plateKey) sceneAt = performance.now();
		flashes = [];
		shown = plateKey;
		front.texture = portrait ? Texture.EMPTY : picture(`zsFront${scene}`);
		albedo.texture = portrait ? Texture.EMPTY : picture(`zsAlbedo${scene}`);
		lit = front.texture !== Texture.EMPTY && albedo.texture !== Texture.EMPTY && shape('glow190') !== Texture.EMPTY;
		front.visible = clouds.visible = skyGlow.visible = nearGlow.visible = lit;
		if (!lit) {
			lamp.visible = false;
			plate.tint = 0xffffff;
		}
		plate.texture = next;
		for (const holder of [objects, mirror]) holder.removeChildren().forEach((child) => child.destroy());
		cuts.forEach((t) => t.destroy());
		cuts = [];
		moving = [];
		if (portrait || next === Texture.EMPTY) return;
		for (const o of OBJECTS[scene]) {
			const list = loaded()[o.key];
			if (!Array.isArray(list) || !list.length) continue;
			const s = new Sprite(list[0] as Texture);
			s.anchor.set(0);
			s.position.set(o.x, o.y);
			objects.addChild(s);
			// the sign and the flare are lights themselves, the walker a shape against the sky
			const twin = o.key === 'zsObjSheet' || o.key === 'zsObjClimb' ? new Sprite(list[0] as Texture) : null;
			if (twin) {
				twin.anchor.set(0);
				mirror.addChild(twin);
			}
			moving.push({ s, twin, list: list as Texture[], o });
			if (o.key === 'zsObjWalkers') {
				for (const [x, y, w, h] of FRONT[scene] ?? []) {
					const cut = new Texture({ source: next.source, frame: new Rect(next.frame.x + x, next.frame.y + y, w, h) });
					cuts.push(cut);
					const front = new Sprite(cut);
					front.position.set(x, y);
					objects.addChild(front);
				}
			}
		}
	});
	$effect(() => {
		const resolution = app.stateApp.pixiApplication?.renderer?.resolution ?? 1;
		const want = Math.max(1, Math.min(Math.ceil(scale * resolution - 0.05), Math.floor(2048 / Math.max(width, height))));
		if (!target || want !== k || target.width !== width * want || target.height !== height * want) {
			k = want;
			// a new target every time: a resized RenderTexture stops clearing (pixi v8)
			const old = target;
			target = RenderTexture.create({ width: width * k, height: height * k, scaleMode: 'linear', antialias: false, resolution: 1 });
			display.texture = target;
			old?.destroy(true);
			root.scale.set(k);
		}
		display.scale.set(scale / k);
		display.position.set(Math.round((canvas.width - width * scale) / 2), Math.round((canvas.height - height * scale) / 2));
	});

	onMount(() => {
		let raf = 0;
		let drawnAt = 0;
		const begin = performance.now();
		const light = (renderer: NonNullable<typeof app.stateApp.pixiApplication>['renderer'], now: number, seconds: number) => {
			const t = Math.max(0, now - sceneAt) / 1000;
			const teased = context.stateGame.board.some((reel) => reel.reelState.anticipating);
			hush += Math.max(-seconds / 0.35, Math.min(seconds / 0.35, (teased ? 1 : 0) - hush));
			// in eight steps, like the sunrise
			const level = AMBIENT[scene] * (1 - 0.34 * (Math.round(hush * 8) / 8));
			plate.tint = front.tint = grey(level);
			let sign = 0;
			let flare: { x: number; y: number } | null = null;
			for (const { s, twin, list, o } of moving) {
				if (o.key === 'zsObjNeon') sign = SIGN[list.indexOf(s.texture)] ?? 0;
				else if (o.key === 'zsObjFlare') flare = s.visible ? { x: s.x + 13, y: s.y + 41 } : null;
				else s.tint = grey(level);
				if (twin) {
					twin.texture = s.texture;
					twin.position.copyFrom(s.position);
					twin.visible = s.visible;
				}
			}
			flashes = flashes.filter((f) => t - f.at < FLASH_SECONDS);
			const state = { t, beat: musicClock.phase(1) / musicClock.beat(), pays: context.stateGame.winningCells.length > 0, scatters, sign, flare, flashes };
			const { lights, beams, lamp: hung } = sceneLights(scene, state);
			for (const [holder, where] of [[skyShapes, 'sky'], [surfShapes, 'surf'], [airShapes, 'air']] as const) fill(holder, lights.filter((l) => l.in === where), glow);
			wedge(skyBeams, beams.filter((b) => b.in === 'sky'));
			wedge(airBeams, beams.filter((b) => b.in === 'air'));
			fill(clouds, [...sceneClouds(scene, t), ...sceneCrows(scene, t)], (s) => (s.tint = grey(level)));
			lamp.visible = !!hung;
			if (hung) {
				lamp.texture = shape(`lamp${hung.pose}`);
				lamp.anchor.set(0.5, 0);
				lamp.position.set(hung.x, hung.y);
				lamp.tint = hung.lit ? 0xffffff : 0x9a8fa8;
			}
			const make = () => RenderTexture.create({ width: 512, height: 300, scaleMode: 'nearest', antialias: false, resolution: 1 });
			skyPicture ??= make();
			nearPicture ??= make();
			factorPicture ??= make();
			skyGlow.texture = skyPicture;
			factor.texture = factorPicture;
			nearGlow.texture = nearPicture;
			renderer.render({ container: skyLight, target: skyPicture, clear: true, clearColor: [0, 0, 0, 1] });
			renderer.render({ container: givesBack, target: factorPicture, clear: true, clearColor: [0, 0, 0, 1] });
			renderer.render({ container: nearLight, target: nearPicture, clear: true, clearColor: [0, 0, 0, 1] });
		};
		const tick = (now: number) => {
			raf = requestAnimationFrame(tick);
			// the drawings move ten times a second and the lights thirty: no need to draw the scene more often
			if (now - drawnAt < 30) return;
			const seconds = Math.min(0.1, (now - drawnAt) / 1000);
			drawnAt = now;
			const t = Math.max(0, now - begin) / 1000;
			if (before.visible) {
				// the sky turns in eight steps, 0.8 s
				const u = Math.floor(Math.max(0, now - brokeAt) / 100) / 8;
				before.alpha = Math.max(0, 1 - u);
				if (u >= 1) before.visible = false;
			}
			for (const { s, list, o } of moving) {
				const into = (t + o.every - (o.offset ?? o.every * 0.5)) % o.every;
				let drawing = o.rest ?? 0;
				let u = into;
				if (o.go) {
					if (into >= o.go.seconds) u = Infinity;
					else {
						u = into % o.steps.reduce((n, step) => n + step[1], 0);
						const way = into / o.go.seconds;
						s.position.set(o.x + Math.round(o.go.x * way), o.y + Math.round(o.go.y * way));
					}
				}
				for (const [n, seconds] of o.steps) {
					if (u < seconds) {
						drawing = n;
						break;
					}
					u -= seconds;
				}
				s.visible = drawing >= 0;
				if (drawing >= 0) s.texture = list[drawing % list.length];
			}
			const renderer = app.stateApp.pixiApplication?.renderer;
			if (!renderer || !target) return;
			if (lit) light(renderer, now, seconds);
			renderer.render({ container: root, target, clear: true });
		};
		raf = requestAnimationFrame(tick);
		return () => {
			cancelAnimationFrame(raf);
			root.destroy({ children: true });
			skyLight.destroy({ children: true });
			givesBack.destroy({ children: true });
			nearLight.destroy({ children: true });
			factorPicture?.destroy(true);
			skyPicture?.destroy(true);
			nearPicture?.destroy(true);
			cuts.forEach((t) => t.destroy());
			display.destroy();
			target?.destroy(true);
		};
	});
</script>

<Rectangle {...canvas} backgroundColor={0x1c0618} zIndex={-4} />
