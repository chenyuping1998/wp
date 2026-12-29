<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { Container, MeshRope, Point, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import type { Scene } from '../game/marginLayout';
	import { PAGE_ART, type Actor } from '../game/sceneLayout';

	/** One page: its painting and everything round the board that moves (game/sceneLayout.ts). Plain pixi nodes moved on one frame loop;
	 *  a page that is not on the screen stands still. */
	type Props = {
		scene: Scene;
		tall: boolean;
		x: number;
		y: number;
		scale: number;
		/** what stands and flies in the margins, canvas px */
		actors: Actor[];
		active: boolean;
	};
	const props: Props = $props();

	const app = getContextApp();
	const parent = getContextParent();
	const root = new Container();
	root.label = `page-${untrack(() => props.scene)}`;
	parent.addToParent(root);

	const TAU = Math.PI * 2;
	/** pieces a waving vine is bent in */
	const ROPE = 36;
	const frac = (n: number) => n - Math.floor(n);
	const hash = (n: number) => frac(Math.sin(n * 127.1 + 311.7) * 43758.5453);

	type Move = (t: number) => void;
	const build = (scene: Scene, tall: boolean, actors: Actor[], place: { x: number; y: number; scale: number }, tex: (key: string) => Texture | undefined): Move[] => {
		root.removeChildren().forEach((child) => child.destroy({ children: true }));
		const [W, H] = tall ? [1080, 1920] : [1920, 1080];
		const moves: Move[] = [];
		const sprite = (key: string, ax = 0.5, ay = 0.5) => {
			const node = new Sprite(tex(key) ?? Texture.EMPTY);
			node.anchor.set(ax, ay);
			return node;
		};
		// the painting and its specks of light, in the painting's own px ...
		const page = new Container();
		page.position.set(place.x, place.y);
		page.scale.set(place.scale);
		root.addChild(page);
		const base = sprite(PAGE_ART[scene][tall ? 'tall' : 'land'], 0, 0);
		base.setSize(W, H);
		page.addChild(base);

		// ... and what stands in its margins, in canvas px
		for (const actor of actors) {
			const frames = actor.keys.map((key) => tex(key) ?? Texture.EMPTY);
			if (actor.kind === 'wave') {
				const [vine] = frames;
				if (vine === Texture.EMPTY) continue;
				const s = actor.h / vine.height;
				const points = Array.from({ length: ROPE + 1 }, (_, n) => new Point((n / ROPE - actor.ax) * vine.width, 0));
				const rope = new MeshRope({ texture: vine, points });
				rope.position.set(actor.x, actor.y);
				rope.scale.set(s);
				root.addChild(rope);
				moves.push((t) => points.forEach((point, n) => (point.y = (actor.amp / s) * Math.sin(TAU * ((n / ROPE) * 1.35 - t / actor.period - actor.phase)))));
				continue;
			}
			const node = sprite(actor.keys[0], actor.ax, actor.ay);
			const s = actor.h / Math.max(1, frames[0].height);
			node.position.set(actor.x, actor.y);
			node.scale.set(s);
			root.addChild(node);
			if (actor.kind === 'swing') moves.push((t) => (node.rotation = (((actor.rest ?? 0) + actor.amp * Math.sin(TAU * (t / actor.period + (actor.phase ?? 0)))) * Math.PI) / 180));
			else if (actor.kind === 'turn') moves.push((t) => (node.rotation = (TAU * t) / actor.period));
			else if (actor.kind === 'flicker') moves.push((t) => (node.texture = frames[Math.floor(t / actor.every) % frames.length]));
			else if (actor.kind === 'sway') moves.push((t) => (node.x = actor.x + actor.rx * Math.sin(TAU * (t / actor.period + actor.phase))));
			else if (actor.kind === 'glimmer')
				moves.push((t) => {
					const u = Math.sin(TAU * (t / actor.period + actor.phase));
					node.scale.set(s * (1 + (actor.grow / 2) * u));
					node.alpha = 1 - actor.dim * (0.5 - 0.5 * u);
				});
			else if (actor.kind === 'drip')
				moves.push((t) => {
					const time = t % actor.period;
					const swell = actor.period - 0.55;
					const fall = Math.min(1, Math.max(0, time - swell) / 0.33);
					node.texture = frames[time < swell ? 0 : fall < 1 ? 1 : 2];
					node.scale.set(s * (time < swell ? 0.3 + 0.7 * Math.min(1, time / swell) : 1));
					node.y = actor.y + actor.drop * fall * fall;
				});
			else if (actor.kind === 'hover')
				moves.push((t) => {
					const u = (TAU * t) / actor.period;
					node.texture = frames[Math.floor(t / 0.17) % 2];
					node.position.set(actor.x + actor.rx * Math.sin(u), actor.y + actor.ry * Math.sin(2 * u));
					// it looks where it flies: the pictures look right
					node.scale.x = Math.cos(u) < 0 ? -s : s;
				});
		}

		const motes = Array.from({ length: PAGE_ART[scene].motes }, (_, i) => {
			// on the gilded page the gold itself sparkles
			const gold = scene === 'gilt';
			const node = sprite(gold ? 'maPiece_star1' : 'maGlow');
			page.addChildAt(node, 1);
			const size = gold ? 26 + 30 * hash(i) : 8 + 10 * hash(i);
			node.setSize(size, size);
			node.tint = gold ? 0xfff0b8 : 0xfff6dc;
			return { node, x: hash(i * 3.1) * W, y: hash(i * 5.7) * H * 0.8, v: gold ? 14 + 16 * hash(i * 7.9) : 8 + 12 * hash(i * 7.9), phase: hash(i * 9.3) * TAU };
		});
		moves.push((t) => {
			for (const mote of motes) {
				const y = frac((mote.y - mote.v * t) / (H * 0.8)) * H * 0.8;
				mote.node.position.set(mote.x + Math.sin(t * 0.5 + mote.phase) * 26, y);
				mote.node.alpha = (scene === 'gilt' ? 0.9 : 0.55) * (0.5 + 0.5 * Math.sin(t * (scene === 'gilt' ? 2.6 : 1.7) + mote.phase)) * Math.min(1, y / 80, (H * 0.8 - y) / 80);
			}
		});
		// petals and here and there a whole blossom, from the trees down to the grass: each swings from side to side and turns over
		const petals = Array.from({ length: PAGE_ART[scene].petals?.[tall ? 'tall' : 'land'] ?? 0 }, (_, i) => {
			const whole = i % 4 < 2;
			const node = sprite(whole ? 'maPiece_blossom' : 'maPiece_petal');
			page.addChild(node);
			const size = whole ? 29 + 7 * hash(i * 2.3) : 21 + 6 * hash(i * 2.3);
			const s = size / Math.max(1, node.texture.width);
			// the board covers the middle of the wide page: they fall on both sides of it, inside the red line round the page
			const x = tall ? hash(i * 3.7) * W : (i % 2 ? 1405 : 120) + hash(i * 3.7) * 390;
			return { node, s, x, y: hash(i * 5.3), v: 62 + 34 * hash(i * 7.1), swing: 24 + 22 * hash(i * 8.7), pace: 0.24 + 0.12 * hash(i * 4.9), phase: hash(i * 9.7), turn: whole ? 0 : 0.35 + 0.3 * hash(i * 6.1) };
		});
		// from under that line, on the wide page down behind the bet bar
		const TOP = tall ? 30 : 60;
		const FALL = H * (tall ? 0.62 : 0.93) - TOP;
		moves.push((t) => {
			for (const { node, s, x, y, v, swing, pace, phase, turn } of petals) {
				const down = frac(y + (v * t) / FALL) * FALL;
				const u = Math.sin(TAU * (pace * t + phase));
				node.position.set(x + swing * u, TOP + down);
				node.rotation = u * 0.7 + phase * TAU;
				node.scale.set(s, s * (turn ? 0.5 + 0.5 * Math.abs(Math.cos(TAU * (turn * t + phase))) : 1));
				node.alpha = Math.min(1, down / 36, (FALL - down) / 60);
			}
		});
		return moves;
	};

	let moves: Move[] = [];
	let clock = 0;
	$effect(() => {
		const { scene, tall, actors, x, y, scale } = props;
		const assets = app.stateApp.loadedAssets as Record<string, Texture | undefined> | undefined;
		if (!assets) return;
		untrack(() => {
			moves = build(scene, tall, actors, { x, y, scale }, (key) => assets[key]);
			for (const move of moves) move(clock);
		});
	});
	onMount(() => {
		let last = performance.now();
		let raf = requestAnimationFrame(function tick(now) {
			const dt = Math.min(0.05, Math.max(0, now - last) / 1000);
			last = now;
			if (props.active) {
				clock += dt;
				for (const move of moves) move(clock);
			}
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
</script>
