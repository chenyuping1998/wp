<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	/**
	 * One depth of the coin shower (WinCoins.svelte): lkCutg0-7, a coin in eight drawings to the turn, on the board's dots;
	 * plain sprites on the app ticker. (12-25: sized for the racing game's coins of 160 texels, this game's own, 13 across,
	 * were specks nobody saw.)
	 */
	type Props = {
		x: number;
		y: number;
		/** one dot of the board, in the parent's units, and how many of them a coin's have */
		dot: number;
		size: number;
		emit: boolean;
		/** how far and fast they fly: 1 the board's own depth */
		depth: number;
		/** coins a second */
		rate: number;
		tint: number;
		seed: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const root = new PIXI.Container();
	getContextParent().addToParent(root);

	const GRAVITY = 1700;
	type Coin = { s: PIXI.Sprite; x: number; y: number; vx: number; vy: number; turn: number; spin: number; alive: boolean };
	const pool: Coin[] = [];
	let seed = props.seed * 9301;
	const rnd = () => {
		seed = (seed * 9301 + 49297) % 233280;
		return seed / 233280;
	};
	const texture = (turn: number) => (app.stateApp.loadedAssets?.[`lkCutg${((Math.floor(turn) % 8) + 8) % 8}`] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;
	const spawn = () => {
		let c = pool.find((p) => !p.alive);
		if (!c) {
			c = { s: new PIXI.Sprite(), x: 0, y: 0, vx: 0, vy: 0, turn: 0, spin: 0, alive: false };
			c.s.anchor.set(0.5);
			root.addChild(c.s);
			pool.push(c);
		}
		c.alive = true;
		c.x = (rnd() - 0.5) * 360;
		c.y = 260;
		c.vx = (rnd() - 0.5) * 900;
		c.vy = -(1050 + rnd() * 650);
		c.turn = rnd() * 8;
		// a turn in 0.35 to 0.7 s, one way or the other
		c.spin = (11 + rnd() * 12) * (rnd() < 0.5 ? -1 : 1);
	};

	let carry = 0;
	onMount(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		const tick = () => {
			const dt = Math.min(0.05, (ticker?.deltaMS ?? 16) / 1000);
			root.position.set(props.x, props.y);
			if (props.emit) {
				carry += props.rate * dt;
				while (carry >= 1) {
					carry -= 1;
					spawn();
				}
			}
			for (const c of pool) {
				if (!c.alive) continue;
				c.vy += GRAVITY * dt;
				c.x += c.vx * dt;
				c.y += c.vy * dt;
				c.turn += c.spin * dt;
				c.s.texture = texture(c.turn);
				c.s.tint = props.tint;
				c.s.scale.set(props.dot * props.size);
				c.s.position.set(Math.round((c.x * props.depth) / props.dot) * props.dot, Math.round((c.y * props.depth) / props.dot) * props.dot);
				if (c.y > 1400) c.alive = false;
				c.s.visible = c.alive;
			}
		};
		ticker?.add(tick);
		return () => ticker?.remove(tick);
	});
</script>
