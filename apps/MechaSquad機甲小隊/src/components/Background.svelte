<script lang="ts" module>
	export type EmitterEventBackground =
		/** the hangar's own light, 1 = as painted (the merge takes it down) */
		{ type: 'sceneLight'; level: number };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics, Rectangle as PixiRectangle, RenderTexture, Sprite, Texture } from 'pixi.js';
	import { Rectangle, getContextApp, getContextParent } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { MECH_FX } from '../game/mechFx';
	import { musicClock } from '../game/musicClock';

	/**
	 * The hangar behind the board: the base game's bay, CORE RUSH, TITAN PROTOCOL and FINAL FORM, 512x300 (portrait
	 * 292x512) px pictures. Picture and moving parts are drawn off screen at a whole-number scale and shown from there,
	 * so every art px has the same size on every screen.
	 *
	 * What moves stands beside the board, never behind it: the wall fan turns (right), the crane hook hangs and sways and
	 * the robot arm works in short moves with long rests (left), steam leaves the floor grate now and then, and the
	 * warning lamp blinks with the music while a reel is teased and in the free games. Someone welds at the bench now and
	 * then, the sea glints, and by day a gull goes past the door.
	 *
	 * It feels the robot: a blow on the board (boardFrameImpact) sets the hook swinging, brings grit down from the roof and,
	 * a heavy one, sets off the lamp.
	 */
	const context = getContext();
	const app = getContextApp();
	const parent = getContextParent();

	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.height > canvas.width);
	const scene = $derived(
		context.stateGame.gameType !== 'freegame' ? 'Mg' : context.stateGame.bonusType === 'MFG' ? 'Mfg' : context.stateGame.bonusType === 'SFG' ? 'Sfg' : 'Fg',
	);
	const plateKey = $derived(`msScene${scene}${portrait ? 'Port' : ''}`);
	const width = $derived(portrait ? 292 : 512);
	const height = $derived(portrait ? 512 : 300);
	const scale = $derived(Math.max(canvas.width / width, canvas.height / height));

	/** where the cut-out parts sit on the 512x300 picture */
	const PARTS = { fan: [407, 20], lamp: [474, 16], arm: [24, 35], hook: [34, 56] } as const;
	/** out of the door, in landscape and portrait: the opening, the water (x, y, w, h), the gull's height */
	const OPEN = {
		door: [[409, 106, 429, 84, 512, 78, 512, 202, 409, 202], [219, 210, 258, 164, 292, 164, 292, 406, 219, 406]],
		sea: [[411, 207, 72, 12], [220, 412, 72, 46]],
		gull: [112, 232],
	};
	const GULL = { every: 26, seconds: 5.2 };
	const WELD = { x: 22, y: 194, every: 19, seconds: 1.15 };
	const STEAM = { x: 52, y: 262, every: 9, seconds: 2.6 };

	const root = new Container();
	const plate = new Sprite(Texture.EMPTY);
	const parts = new Container();
	const fan = new Sprite(Texture.EMPTY);
	const arm = new Sprite(Texture.EMPTY);
	/** the chain in seven lengths, so that it swings from the arm instead of sliding */
	const LINKS = 7;
	const hook = new Container();
	const links = Array.from({ length: LINKS }, () => hook.addChild(new Sprite(Texture.EMPTY)));
	const lamp = new Sprite(Texture.EMPTY);
	const beam = new Graphics();
	const steam = new Graphics();
	beam.blendMode = 'add';
	parts.addChild(fan, arm, hook, lamp, beam, steam);
	for (const [s, [x, y]] of [[fan, PARTS.fan], [arm, PARTS.arm], [lamp, PARTS.lamp]] as const) {
		s.anchor.set(0);
		s.position.set(x, y);
	}
	hook.position.set(...PARTS.hook);
	const far = new Graphics();
	const gull = new Sprite(Texture.EMPTY);
	const door = new Graphics();
	gull.mask = door;
	const grit = new Graphics();
	root.addChild(plate, far, gull, door, parts, grit);
	const display = new Sprite(Texture.EMPTY);
	display.label = 'hangar-scene';
	display.zIndex = -3;
	parent.addToParent(display);
	let target: RenderTexture | null = null;
	let k = 1;
	const picture = (key: string) => {
		const found = ((app.stateApp.loadedAssets ?? {}) as Record<string, unknown>)[key];
		return found instanceof Texture ? found : Texture.EMPTY;
	};

	$effect(() => {
		plate.texture = picture(plateKey);
		const part = (s: Sprite, key: string) => {
			s.texture = picture(key);
			s.anchor.set(0);
		};
		part(fan, 'msFan0');
		part(arm, 'msSceneArm');
		const chain = picture('msSceneHook');
		if (chain !== Texture.EMPTY)
			links.forEach((link, i) => {
				const { x, y, width: w, height: h } = chain.frame;
				const [top, end] = [Math.round((h * i) / LINKS), Math.round((h * (i + 1)) / LINKS)];
				link.texture = new Texture({ source: chain.source, frame: new PixiRectangle(x, y + top, w, end - top) });
				link.anchor.set(0);
				link.y = top;
			});
		door.clear().poly(OPEN.door[portrait ? 1 : 0]).fill(0xffffff);
		part(lamp, 'msSceneLamp');
		parts.visible = !portrait;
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

	/** a short move and a long rest: [seconds into the cycle, offset], held between */
	const HOOK: [number, number][] = [[0, 0], [0.4, 1], [0.9, 2], [1.6, 1], [2.1, 0], [2.6, -1], [3.3, 0]];
	const ARM: [number, number][] = [[0, 0], [0.12, 1], [0.24, 2], [0.36, 3], [1.6, 2], [1.72, 1], [1.84, 0]];
	const held = (steps: [number, number][], t: number) => [...steps].reverse().find(([at]) => t >= at)?.[1] ?? 0;

	// ── what a blow does ──
	let swing = { at: -1e9, size: 0 };
	let alarmUntil = 0;
	let grains: { x: number; y: number; born: number; slow: number; color: number; size: number }[] = [];
	let light = 1;
	let lightTo = 1;
	context.eventEmitter.subscribeOnMount({
		sceneLight: ({ level }) => (lightTo = level),
		boardFrameImpact: ({ strength = 1 }) => {
			if (strength < 0.4) return;
			const now = performance.now();
			swing = { at: now, size: Math.min(11, 9 * strength) };
			if (strength >= 0.9) alarmUntil = now + 4 * musicClock.beatMs();
			const side = portrait ? 62 : 112;
			const count = Math.min(60, Math.round(26 * strength));
			// it comes down in a few trickles on either side, not as rain
			const spouts = Array.from({ length: 5 }, (_, i) => (i % 2 ? width - Math.random() * side : Math.random() * side));
			for (let i = 0; i < count && grains.length < 110; i++)
				grains.push({
					x: spouts[i % 5] + (Math.random() - 0.5) * 9,
					y: -2 - Math.random() * 4,
					born: now + Math.random() * 420,
					slow: 0.6 + Math.random() * 0.6,
					color: [0xa99076, 0x7d7f79, 0xb2945a, 0xf0cca2][i % 4],
					size: i % 4 === 0 ? 2 : 1,
				});
		},
	});
	const drawGrit = (now: number) => {
		grit.clear();
		grains = grains.filter((grain) => {
			const t = (now - grain.born) / 1000;
			if (t < 0) return true;
			const y = grain.y + 30 * t + 190 * grain.slow * t * t;
			if (y > height - 34) return false;
			grit.rect(Math.round(grain.x), Math.round(y), grain.size, grain.size + (t > 0.5 ? 1 : 0)).fill({ color: grain.color, alpha: t > 0.9 ? 0.5 : 0.85 });
			return true;
		});
	};
	/** the water's glints, each on for a moment; the gull; the welder at the bench */
	const drawFar = (t: number) => {
		const turn = portrait ? 1 : 0;
		const [x, y, w, h] = OPEN.sea[turn];
		far.clear();
		for (let i = 0; i < 9; i++) {
			const cycle = 2.6 + (i % 4) * 0.5;
			const n = Math.floor((t + i * 0.7) / cycle);
			const u = ((t + i * 0.7) % cycle) / cycle;
			if (u > 0.45) continue;
			const long = u < 0.1 || u > 0.35 ? 3 : 6 + (i % 3) * 2;
			far.rect(x + ((i * 37 + n * 23) % (w - 9)), y + ((i * 5 + n * 3) % h), long, 1).fill({ color: 0xfde5c4, alpha: 0.55 });
		}
		const g = (t + 12) % GULL.every;
		gull.visible = (scene === 'Mg' || scene === 'Sfg') && g < GULL.seconds;
		if (gull.visible) {
			const u = g / GULL.seconds;
			const { frames, seconds } = MECH_FX.gull;
			// a few strokes, then it hangs on the wind
			const beat = u < 0.45 || u > 0.75 ? Math.floor(((g / seconds) % 1) * frames) : 3;
			gull.texture = picture(`msFx_gull${beat}`);
			const a = gull.texture.defaultAnchor;
			if (a) gull.anchor.copyFrom(a);
			gull.scale.set(-1, 1);
			gull.position.set(Math.round(width + 14 - u * (width - x + 40)), Math.round(OPEN.gull[turn] + Math.sin(u * 5) * 6 - 12 * u));
			gull.tint = scene === 'Sfg' ? 0xb9c1bf : 0xffffff;
		}
	};
	const drawWeld = (t: number) => {
		const u = (t + 9) % WELD.every;
		if (u >= WELD.seconds) return;
		const on = Math.floor(u / 0.06) % 5 !== 4;
		if (on) {
			for (const [r, a] of [[16, 0.07], [10, 0.13], [5, 0.3]]) beam.rect(WELD.x - r, WELD.y - r, 2 * r, 2 * r).fill({ color: 0x89ccf7, alpha: a });
			beam.rect(WELD.x - 1, WELD.y - 1, 3, 3).fill(0xffffff);
		}
		for (let i = 0; i < 16; i++) {
			const v = (u * 2.1 + i * 0.0625) % 1;
			if (u * 2.1 + i * 0.0625 < 0.4) continue;
			const way = ((i * 7) % 11) - 4;
			beam.rect(WELD.x + Math.round(way * 4 * v), WELD.y + Math.round(-26 * v + 52 * v * v), 1, v < 0.5 ? 2 : 1).fill(v < 0.3 ? 0xffffff : v < 0.65 ? 0xfcad13 : 0xfb6538);
		}
	};

	onMount(() => {
		let raf = 0;
		let drawnAt = 0;
		const begin = performance.now();
		const tick = (now: number) => {
			raf = requestAnimationFrame(tick);
			// the parts step a dozen times a second: no need to draw the scene more often
			if (now - drawnAt < (grains.length || now - swing.at < 2600 ? 30 : 60)) return;
			drawnAt = now;
			const t = Math.max(0, now - begin) / 1000;
			const free = context.stateGame.gameType === 'freegame';
			const teased = context.stateGame.board.some((reel) => reel.reelState.anticipating);
			if (parts.visible) {
				fan.texture = picture(`msFan${Math.floor(t * (free || teased ? 14 : 9)) % 6}`);
				fan.anchor.set(0);
				const since = (now - swing.at) / 1000;
				const sway = held(HOOK, t % 9) + (since < 2.6 ? swing.size * Math.exp(-since * 1.5) * Math.sin(since * 5.4) : 0);
				links.forEach((link, i) => (link.x = Math.round(sway * ((i + 0.4) / LINKS) ** 1.25)));
				arm.y = PARTS.arm[1] + held(ARM, (t + 4) % 7);
				const beat = musicClock.phase(1) / musicClock.beat();
				const on = (free || teased || now < alarmUntil) && beat < 0.5;
				lamp.tint = on ? 0xffffff : 0xb9c1bf;
				beam.clear();
				if (on) {
					const x = PARTS.lamp[0] + Math.round(lamp.texture.width / 2);
					const y = PARTS.lamp[1] + Math.round(lamp.texture.height * 0.6);
					for (const [half, drop, a] of [[7, 5, 0.22], [13, 10, 0.12], [20, 16, 0.07]]) beam.rect(x - half, y - drop, 2 * half, 2 * drop).fill({ color: 0xfb6538, alpha: a });
				}
				drawWeld(t);
				steam.clear();
				const s = (t + 5) % STEAM.every;
				if (s < STEAM.seconds)
					for (let i = 0; i < 9; i++) {
						const u = s / STEAM.seconds - i * 0.06;
						if (u <= 0 || u >= 0.5) continue;
						const v = u / 0.5;
						const d = 3 + Math.round(v * 6) - (i % 3);
						steam
							.rect(STEAM.x + Math.round((((i * 7) % 11) - 5) * (0.5 + v)), STEAM.y - Math.round(v * (34 + (i % 4) * 7)), d, Math.max(2, d - 2))
							.fill({ color: 0xfde5c4, alpha: [0.5, 0.38, 0.24, 0.12][Math.min(3, Math.floor(v * 4))] });
					}
			}
			drawFar(t);
			drawGrit(now);
			light = Math.abs(lightTo - light) < 0.13 ? lightTo : light + Math.sign(lightTo - light) * 0.125;
			const v = Math.round(255 * light);
			display.tint = (v << 16) | (v << 8) | v;
			const renderer = app.stateApp.pixiApplication?.renderer;
			if (renderer && target) renderer.render({ container: root, target, clear: true });
		};
		raf = requestAnimationFrame(tick);
		return () => {
			cancelAnimationFrame(raf);
			root.destroy({ children: true });
			display.destroy();
			target?.destroy(true);
		};
	});
</script>

<Rectangle {...canvas} backgroundColor={0x240a0c} zIndex={-4} />
