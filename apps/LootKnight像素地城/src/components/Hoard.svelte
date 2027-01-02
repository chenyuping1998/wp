<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	/**
	 * A heap of gold that grows while an amount is counted (design/build_hoard.py): `lkHoard` ten stages as wide as the
	 * screen, `lkHeap` four small ones. Coins rain on it out of the dark; each skips once off the slope and lies still, and
	 * the heap jolts when it has grown a stage. x, y: the middle of its floor.
	 */
	type Props = {
		kind: 'lkHoard' | 'lkHeap';
		x: number;
		y: number;
		dot: number;
		/** 0..1, how much of it lies there */
		value: number;
		/** coins a second, and how far above the floor they come from (units) */
		rain?: number;
		from?: number;
		/** the least and the most it shows, of its stages */
		stages?: [number, number];
	};
	const props: Props = $props();
	const app = getContextApp();
	const root = new PIXI.Container();
	const heap = new PIXI.Sprite();
	const air = new PIXI.Container();
	heap.anchor.set(0.5, 1);
	root.addChild(heap, air);
	getContextParent().addToParent(root);

	const loaded = (key: string) => app.stateApp.loadedAssets?.[key] as PIXI.Texture | undefined;
	const GRAVITY = 620; // dots / s²
	type Coin = { s: PIXI.Sprite; x: number; y: number; vx: number; vy: number; turn: number; spin: number; skips: number; alive: boolean };
	const pool: Coin[] = [];

	onMount(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		let stage = -1;
		let grown = 1;
		let carry = 0;
		const tick = () => {
			const dt = Math.min(0.05, (ticker?.deltaMS ?? 16) / 1000);
			const [least, most] = props.stages ?? (props.kind === 'lkHoard' ? [0, 9] : [0, 3]);
			const next = Math.round(least + (most - least) * Math.max(0, Math.min(1, props.value)));
			if (next !== stage) {
				stage = next;
				grown = 0;
			}
			const art = loaded(`${props.kind}${stage}`);
			if (!art) return;
			heap.texture = art;
			grown += dt;
			root.position.set(props.x, props.y);
			heap.scale.set(props.dot);
			// it comes up from below, goes past and settles, in whole dots
			const lift = grown < 0.05 ? 3 : grown < 0.1 ? -2 : grown < 0.16 ? -1 : 0;
			heap.position.set(0, lift * props.dot);

			const high = art.trim?.height ?? art.height;
			const half = (art.orig.width / 2) * (0.5 + 0.5 * Math.min(1, high / (props.kind === 'lkHoard' ? 90 : 26)));
			const surface = (x: number) => high * Math.max(0, 1 - Math.abs(x / half) ** 1.9) ** 0.9;
			carry += (props.rain ?? 0) * dt;
			while (carry >= 1) {
				carry -= 1;
				let c = pool.find((one) => !one.alive);
				if (!c) {
					c = { s: new PIXI.Sprite(), x: 0, y: 0, vx: 0, vy: 0, turn: 0, spin: 0, skips: 0, alive: false };
					c.s.anchor.set(0.5);
					air.addChild(c.s);
					pool.push(c);
				}
				const side = Math.random() + Math.random() - 1;
				Object.assign(c, { alive: true, x: side * half * 0.92, y: (props.from ?? 900) / props.dot, vx: (Math.random() - 0.5) * 30, vy: -60 - Math.random() * 120, turn: Math.random() * 8, spin: (12 + Math.random() * 12) * (Math.random() < 0.5 ? -1 : 1), skips: 0 });
			}
			for (const c of pool) {
				if (!c.alive) continue;
				c.vy -= GRAVITY * dt;
				c.x += c.vx * dt;
				c.y += c.vy * dt;
				c.turn += c.spin * dt;
				const ground = surface(c.x) + 2;
				if (c.y < ground && c.vy < 0) {
					if (c.skips++ > 1 || ground <= 2) c.alive = false;
					else {
						c.y = ground;
						c.vy = -c.vy * 0.26 + Math.random() * 30;
						// down the slope
						c.vx = Math.sign(c.x || 1) * (20 + Math.random() * 60);
					}
				}
				c.s.visible = c.alive;
				c.s.texture = loaded(`lkCutg${((Math.floor(c.turn) % 8) + 8) % 8}`) ?? PIXI.Texture.EMPTY;
				c.s.scale.set(props.dot);
				c.s.position.set(Math.round(c.x) * props.dot, -Math.round(c.y) * props.dot);
			}
		};
		tick();
		ticker?.add(tick);
		return () => ticker?.remove(tick);
	});
</script>
