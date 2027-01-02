<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, RenderTexture, Sprite, Texture } from 'pixi.js';
	import { Rectangle, getContextApp, getContextParent } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { housingRect, landscapeLogoBox } from '../game/cornerLogo';
	import { makeScenery } from '../game/sceneLife';
	import { lobbyCameraPlacement, makeGuardReaction, sceneFit } from '../game/sceneTiming';

	/**
	 * The scene behind the board: the bank lobby, the vault room (HOLD & SPIN, BIG VAULT) and the central bank
	 * (CENTRAL BANK), 512x300 (portrait 292x512) px pictures. Picture and moving objects are drawn off screen at a
	 * whole-number scale and shown from there, so every art px has the same size on every screen.
	 * The objects stand at the sides, clear of the board, and rest most of the time.
	 */
	const context = getContext();
	const app = getContextApp();
	const parent = getContextParent();

	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.height > canvas.width);
	const scene = $derived(context.stateGame.gameType !== 'freegame' ? 'Mg' : context.stateGame.holdKind === 'MHS' ? 'Cb' : 'Hs');
	const plateKey = $derived(`phScene${scene}${portrait ? 'Port' : ''}`);
	const width = $derived(portrait ? 292 : 512);
	const height = $derived(portrait ? 512 : 300);
	const fit = $derived(sceneFit(canvas, housingRect(context)));
	const scale = $derived(fit.sy);

	/** drawing index and seconds, played once every `every` s; the first drawing is the rest */
	type Moving = { key: string; x: number; y: number; every: number; steps: [number, number][] };
	const beats = (order: number[], hold: number): [number, number][] => order.map((n) => [n, hold]);
	const OBJECTS: Record<string, Moving[]> = {
		// the camera looks across the lobby, waits, and turns back
		Mg: [{ key: 'phObjCamera', x: 0, y: 0, every: 5.8, steps: [...beats([1, 2, 3], 0.14), [4, 1.6], ...beats([5, 6, 7], 0.14)] }],
		// two turns of the warning lamp
		Hs: [{ key: 'phObjSiren', x: 466, y: 5, every: 6, steps: beats([0, 1, 2, 3, 4, 5, 0, 1, 2, 3, 4, 5], 0.11) }],
		// the great door's gear catches one tooth further
		Cb: [{ key: 'phObjGearDoor', x: 450, y: 122, every: 5, steps: beats([1, 2, 3, 4, 5], 0.14) }],
	};

	const camera = $derived(lobbyCameraPlacement(fit, housingRect(context).left, landscapeLogoBox(context)));
	const root = new Container();
	const plate = new Sprite(Texture.EMPTY);
	root.addChild(plate);
	const display = new Sprite(Texture.EMPTY);
	display.label = 'heist-scene';
	display.zIndex = -3;
	parent.addToParent(display);
	let target: RenderTexture | null = null;
	let k = 1;
	let moving: { s: Sprite; list: Texture[]; o: Moving }[] = [];
	let life: ReturnType<typeof makeScenery> | undefined;
	const loaded = () => (app.stateApp.loadedAssets ?? {}) as Record<string, unknown>;

	$effect(() => {
		const picture = loaded()[plateKey];
		plate.texture = picture instanceof Texture ? picture : Texture.EMPTY;
		life?.destroy();
		const guard = loaded().phObjGuard;
		life = picture instanceof Texture ? makeScenery(root, scene, portrait, picture, Array.isArray(guard) ? guard : []) : undefined;
		moving.forEach(({ s }) => s.destroy());
		moving = [];
		if (portrait) return;
		for (const o of OBJECTS[scene]) {
			const list = loaded()[o.key];
			if (!Array.isArray(list) || !list.length) continue;
			const s = new Sprite(list[0] as Texture);
			s.anchor.set(0);
			s.position.set(o.x, o.y);
			root.addChild(s);
			moving.push({ s, list: list as Texture[], o });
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
		display.scale.set(fit.sx / k, fit.sy / k);
		display.position.set(fit.x, fit.y);
	});

	onMount(() => {
		let raf = 0;
		const guardReaction = makeGuardReaction();
		const begin = performance.now();
		let previous = -1;
		let lastFit: typeof fit | undefined;
		let lastLife: typeof life;
		const tick = (now: number) => {
			raf = requestAnimationFrame(tick);
			const ms = context.stateGame.breachMs;
			const step = Math.floor(now / (ms >= 0 ? 16 : 50));
			if (step === previous && fit === lastFit && life === lastLife) return;
			previous = step;
			lastFit = fit;
			lastLife = life;
			const t = Math.max(0, now - begin) / 1000;
			const game = context.stateGame;
			let reelsInMotion = 0, near = false;
			if (scene === 'Mg' && ms < 0) {
				for (const { reelState } of game.board) {
					if (reelState.motion === 'stopped') continue;
					reelsInMotion++;
					if (reelState.anticipating) near = true;
				}
			}
			life?.update(t, ms, fit, guardReaction(t, reelsInMotion, near || game.scatterCounter >= 5, game.castReaction, (game.castSkillRelease - begin) / 1000));
			for (const { s, list, o } of moving) {
				if (o.key === 'phObjCamera') {
					s.position.set(camera.x, camera.y);
					s.scale.set(Math.max(1, Math.floor(k * camera.scale)) / k);
				}
				let u = (t + 0.5 * o.every) % o.every;
				let drawing = 0;
				for (const [n, seconds] of o.steps) {
					if (u < seconds) {
						drawing = n;
						break;
					}
					u -= seconds;
				}
				s.texture = list[drawing % list.length];
			}
			const renderer = app.stateApp.pixiApplication?.renderer;
			if (renderer && target) renderer.render({ container: root, target, clear: true });
		};
		raf = requestAnimationFrame(tick);
		return () => {
			cancelAnimationFrame(raf);
			life?.destroy();
			root.destroy({ children: true });
			display.destroy();
			target?.destroy(true);
		};
	});
</script>

<Rectangle {...canvas} backgroundColor={0x0f0212} zIndex={-4} />
