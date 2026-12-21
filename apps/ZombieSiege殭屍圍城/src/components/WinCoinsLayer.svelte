<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	/** One depth of the coin shower (WinCoins.svelte): fx/coin_0..7 (laurel gold coins at eight turns), plain sprites on the app ticker. */
	type Props = { x: number; y: number; emit: boolean; depth: number; alpha: number; seed: number };
	const props: Props = $props();
	const app = getContextApp();
	const root = new PIXI.Container();
	getContextParent().addToParent(root);

	const RATE = 18; // coins a second at depth 1
	const GRAVITY = 1700;
	type Coin = { s: PIXI.Sprite; vx: number; vy: number; spin: number; alive: boolean };
	const pool: Coin[] = [];
	let seed = props.seed * 9301;
	const rnd = () => {
		seed = (seed * 9301 + 49297) % 233280;
		return seed / 233280;
	};
	const texture = (i: number) => (app.stateApp.loadedAssets?.[`hhCoin${i % 8}`] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;
	const spawn = () => {
		let c = pool.find((p) => !p.alive);
		if (!c) {
			c = { s: new PIXI.Sprite(texture(0)), vx: 0, vy: 0, spin: 0, alive: false };
			c.s.anchor.set(0.5);
			root.addChild(c.s);
			pool.push(c);
		}
		c.alive = true;
		c.s.visible = true;
		c.s.position.set((rnd() - 0.5) * 360, 260);
		c.s.texture = texture(Math.floor(rnd() * 8));
		// ~38-65 px at depth 1 (the coin art is ~160 px)
		c.s.scale.set(0.24 + rnd() * 0.17);
		c.s.rotation = rnd() * 6.28;
		c.vx = (rnd() - 0.5) * 900;
		c.vy = -(1050 + rnd() * 650);
		c.spin = (rnd() - 0.5) * 8;
	};

	let carry = 0;
	onMount(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		const tick = () => {
			const dt = Math.min(0.05, (ticker?.deltaMS ?? 16) / 1000);
			root.position.set(props.x, props.y);
			root.scale.set(props.depth);
			root.alpha = props.alpha;
			if (props.emit) {
				carry += RATE * dt;
				while (carry >= 1) {
					carry -= 1;
					spawn();
				}
			}
			for (const c of pool) {
				if (!c.alive) continue;
				c.vy += GRAVITY * dt;
				c.s.x += c.vx * dt;
				c.s.y += c.vy * dt;
				c.s.rotation += c.spin * dt;
				// a coin turning: squash its width with the spin
				c.s.scale.x = Math.abs(c.s.scale.y * Math.cos(c.s.rotation * 1.3)) + 0.02;
				if (c.s.y > 1400) {
					c.alive = false;
					c.s.visible = false;
				}
			}
		};
		ticker?.add(tick);
		return () => ticker?.remove(tick);
	});
</script>
