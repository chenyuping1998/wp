<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { Container, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { HALLS, type SceneName } from '../game/sceneLayout';
	import { stateGame } from '../game/stateGame.svelte';

	/**
	 * One hall: the sky and what flies in it, the painting with its open windows in front, and everything in the hall that
	 * moves (game/sceneLayout.ts). Plain pixi nodes moved on one frame loop; a hall that is not on the screen stands still.
	 */
	type Props = {
		scene: SceneName;
		tall: boolean;
		x: number;
		y: number;
		scale: number;
		/** how much of the painting the window cuts off at each side, in its own px */
		crop: number;
		active: boolean;
	};
	const props: Props = $props();

	const app = getContextApp();
	const parent = getContextParent();
	const root = new Container();
	root.label = `hall-${untrack(() => props.scene)}`;
	parent.addToParent(root);

	const TAU = Math.PI * 2;
	const frac = (n: number) => n - Math.floor(n);
	const hash = (n: number) => frac(Math.sin(n * 127.1 + 311.7) * 43758.5453);

	/** a win makes the audience jump: 1 right after it, falling to 0 */
	let cheer = 0;
	$effect(() => {
		const { kind, seq } = stateGame.castReaction;
		if (seq && ['winSmall', 'struck', 'winBig', 'trigger'].includes(kind)) cheer = kind === 'winSmall' ? 0.6 : 1;
	});

	type Actor = (t: number) => void;
	const build = (scene: SceneName, tall: boolean, crop: number, tex: (key: string) => Texture | undefined): Actor[] => {
		root.removeChildren().forEach((child) => child.destroy({ children: true }));
		const hall = HALLS[tall ? 'tall' : 'land'][scene];
		const [W, H] = tall ? [1080, 1920] : [1920, 1080];
		const actors: Actor[] = [];
		const sprite = (key: string, ax = 0.5, ay = 0.5) => {
			const node = new Sprite(tex(key) ?? Texture.EMPTY);
			node.anchor.set(ax, ay);
			return node;
		};
		const put = <T extends Container>(node: T, x: number, y: number, s = 1) => {
			node.position.set(x, y);
			node.scale.set(s);
			root.addChild(node);
			return node;
		};
		const shift = (x: number, side?: 'l' | 'r') => (side === 'l' ? x + crop : side === 'r' ? x - crop : x);

		const sky = put(sprite(hall.sky), W / 2, H * 0.35);
		const cover = Math.max((W * 1.12) / 1280, (H * 0.95) / 720);
		sky.scale.set(cover);
		actors.push((t) => (sky.x = W / 2 + Math.sin(t * 0.05) * W * 0.045));

		for (const piece of hall.far) {
			if (piece.kind === 'cloud') {
				const node = put(sprite(piece.key), 0, piece.y, piece.s);
				const span = W + 700;
				actors.push((t) => (node.x = frac(piece.from + (piece.speed * t) / span) * span - 350));
			} else {
				const wings = piece.keys.map((key) => tex(key) ?? Texture.EMPTY);
				const node = put(sprite(piece.keys[0]), -300, piece.y, piece.s);
				const flight = (W + 600) / piece.speed;
				const period = flight + piece.every;
				actors.push((t) => {
					const at = (t + period * 0.75) % period;
					node.visible = at < flight;
					if (!node.visible) return;
					node.texture = wings[Math.floor(at / 0.17) % 2];
					node.position.set(-300 + at * piece.speed, piece.y - Math.sin((at / flight) * Math.PI) * H * 0.05);
				});
			}
		}

		const base = put(sprite(hall.base, 0, 0), 0, 0);
		base.setSize(W, H);

		for (const piece of hall.near) {
			const x = shift(piece.x, piece.side);
			const s = piece.s ?? 1;
			if (piece.kind === 'swing') {
				const node = put(new Container(), x, piece.y, s);
				const thing = sprite(piece.key, piece.ax, piece.ay);
				node.addChild(thing);
				let light: Sprite | null = null;
				if (piece.glow) {
					light = sprite('fxGlow');
					light.tint = 0xffd68a;
					light.blendMode = 'add';
					light.setSize(thing.texture.width * 2.3, thing.texture.width * 2.3);
					light.y = thing.texture.height * piece.glow;
					node.addChild(light);
				}
				actors.push((t) => {
					node.rotation = ((piece.amp * Math.PI) / 180) * Math.sin(TAU * (t / piece.period + (piece.phase ?? 0)));
					if (light) light.alpha = 0.42 + 0.1 * Math.sin(t * 6.3 + piece.x) + 0.06 * Math.sin(t * 11.7);
				});
			} else if (piece.kind === 'fan') {
				const flat = put(new Container(), x, piece.y);
				flat.scale.set(s, s * 0.3);
				const blades = sprite(piece.key);
				flat.addChild(blades);
				actors.push((t) => (blades.rotation = (TAU * t) / piece.period));
			} else if (piece.kind === 'lamp') {
				const glow = put(sprite('fxGlow'), x, piece.y - 220 * s);
				glow.tint = 0xffd68a;
				glow.blendMode = 'add';
				glow.setSize(420 * s, 420 * s);
				put(sprite(piece.key, 0.5, 1), x, piece.y, s);
				actors.push((t) => (glow.alpha = 0.45 + 0.12 * Math.sin(t * 5.3 + x) + 0.07 * Math.sin(t * 13.1)));
			} else if (piece.kind === 'front') {
				put(sprite(piece.key, 0, 0), piece.x, piece.y, s);
			} else {
				const node = put(sprite(piece.key, 0.5, 1), x, piece.y, s);
				actors.push((t) => {
					const jump = cheer * Math.abs(Math.sin(t * 9 + piece.phase)) * 26;
					node.y = piece.y + 4 * Math.sin(t * 1.3 + piece.phase) - jump;
					node.rotation = 0.03 * Math.sin(t * 0.8 + piece.phase * 2);
				});
			}
		}

		const motes = Array.from({ length: hall.motes }, (_, i) => {
			const node = put(sprite('fxGlow'), 0, 0);
			node.setSize(8 + 10 * hash(i), 8 + 10 * hash(i));
			node.tint = scene === 'fg' ? 0xffd68a : 0xfff6dc;
			return { node, x: hash(i * 3.1) * W, y: hash(i * 5.7) * H * 0.8, v: 8 + 12 * hash(i * 7.9), phase: hash(i * 9.3) * TAU };
		});
		actors.push((t) => {
			for (const mote of motes) {
				const y = frac((mote.y - mote.v * t) / (H * 0.8)) * H * 0.8;
				mote.node.position.set(mote.x + Math.sin(t * 0.5 + mote.phase) * 26, y);
				mote.node.alpha = 0.55 * (0.5 + 0.5 * Math.sin(t * 1.7 + mote.phase)) * Math.min(1, y / 80, (H * 0.8 - y) / 80);
			}
		});
		return actors;
	};

	let actors: Actor[] = [];
	let clock = 0;
	const crop = $derived(Math.round(props.crop));
	$effect(() => {
		const { scene, tall } = props;
		const cut = crop;
		const assets = app.stateApp.loadedAssets as Record<string, Texture | undefined> | undefined;
		if (!assets) return;
		untrack(() => {
			actors = build(scene, tall, cut, (key) => assets[key]);
			for (const actor of actors) actor(clock);
		});
	});
	$effect(() => {
		root.position.set(props.x, props.y);
		root.scale.set(props.scale);
	});
	onMount(() => {
		let last = performance.now();
		let raf = requestAnimationFrame(function tick(now) {
			const dt = Math.min(0.05, Math.max(0, now - last) / 1000);
			last = now;
			if (props.active) {
				clock += dt;
				cheer = Math.max(0, cheer - dt / 1.1);
				for (const actor of actors) actor(clock);
			}
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
</script>
