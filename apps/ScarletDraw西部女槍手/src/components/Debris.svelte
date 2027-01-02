<script lang="ts">
	// Chips that jump out of whatever was hit (game/impact.svelte.ts throwChips): splinters, scraps of poster, nails, brass and
	// leather cut from the game's own art (design/scarlet/build_impact.py), and the dust that is driven out with them
	// (fx/dust_land; here, so it plays out whatever becomes of what raised it). Each is thrown once, tumbles and falls. One
	// pool of sprites moved by hand, so a blow costs no component.
	import { onMount } from 'svelte';
	import { Container, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { dueChips, duePuffs, type Chip, type Puff } from '../game/impact.svelte';
	import { celFrames } from './Cel.svelte';

	const app = getContextApp();
	const layer = new Container();
	layer.label = 'Debris';
	layer.eventMode = 'none';
	getContextParent().addToParent(layer);

	const S = SYMBOL_SIZE, GRAVITY = S * 15, MOST = 90;
	const FRAMES: Record<Chip, number[]> = { wood: [0, 1, 2, 3, 4, 5, 6], paper: [7, 8, 9], nail: [10], brass: [11, 12], leather: [13, 14, 15] };
	type Piece = { sprite: Sprite; at: number; life: number; x: number; y: number; vx: number; vy: number; g: number; r: number; spin: number; flip: number; size: number };
	const live: Piece[] = [], idle: Sprite[] = [];
	const clouds: (Puff & { sprite: Sprite })[] = [], cloudLayer = layer.addChild(new Container()), chipLayer = layer.addChild(new Container());
	const between = (a: number, b: number) => a + Math.random() * (b - a);

	onMount(() => {
		const step = () => {
			const now = performance.now(), due = dueChips(now);
			for (const c of due) {
				const frames = celFrames(app.stateApp.loadedAssets?.sdChips as Texture | undefined);
				if (!frames.length) continue;
				for (let i = 0; i < c.n && live.length < MOST; i++) {
					const kind = c.of[i % c.of.length], sprite = idle.pop() ?? chipLayer.addChild(new Sprite({ anchor: 0.5 }));
					const paper = kind === 'paper', aim = (c.aim ?? -Math.PI / 2) + between(-1, 1) * (c.fan ?? Math.PI), v = S * c.power * between(2.4, 7.2) * (paper ? 0.75 : 1);
					sprite.texture = frames[FRAMES[kind][Math.floor(Math.random() * FRAMES[kind].length)]];
					sprite.visible = true;
					live.push({
						sprite, at: c.at, life: between(520, 860) * (paper ? 1.15 : 1), x: c.x + between(-0.5, 0.5) * (c.across ?? S * 0.5), y: c.y + between(-0.1, 0.1) * S,
						// thrown off the wall, so mostly upwards whatever the fan
						vx: Math.cos(aim) * v, vy: Math.sin(aim) * v - S * c.power * 1.6, g: GRAVITY * (paper ? 0.6 : 1),
						r: between(0, 6.28), spin: between(-15, 15) * (paper ? 0.5 : 1), flip: between(7, 17), size: (S / 150) * between(0.55, 1.05) * (kind === 'nail' ? 0.8 : 1),
					});
				}
			}
			const dust = celFrames(app.stateApp.loadedAssets?.sdDustLand as Texture | undefined);
			for (const puff of duePuffs(now)) {
				if (!dust.length) continue;
				const sprite = cloudLayer.addChild(new Sprite({ texture: dust[0], tint: 0xcfa680 }));
				sprite.anchor.set(0.5, 0.82);
				clouds.push({ ...puff, sprite });
			}
			for (let i = clouds.length - 1; i >= 0; i--) {
				const c = clouds[i], t = (now - c.at) / c.ms;
				if (t >= 1) { c.sprite.destroy(); clouds.splice(i, 1); continue; }
				const out = 1 - (1 - t) ** 3, k = (c.width / dust[0].width) * (0.7 + 0.45 * out);
				c.sprite.texture = dust[Math.min(15, Math.floor(t * 16))];
				c.sprite.position.set(c.x + c.dir * c.width * 0.42 * out, c.y);
				c.sprite.scale.set(k * (c.dir < 0 ? -1 : 1), k * 0.82);
				c.sprite.alpha = 0.8 * Math.min(1, (1 - t) * 2.2);
			}
			for (let i = live.length - 1; i >= 0; i--) {
				const p = live[i], age = now - p.at, t = age / 1000;
				if (age >= p.life) { p.sprite.visible = false; idle.push(p.sprite); live.splice(i, 1); continue; }
				const drag = (1 - Math.exp(-2.2 * t)) / 2.2;
				p.sprite.position.set(p.x + p.vx * drag, p.y + p.vy * drag + 0.5 * p.g * t * t);
				p.sprite.rotation = p.r + p.spin * t;
				// it comes off the wall towards you, then drops away
				const near = p.size * (1 + 0.55 * Math.sin(Math.PI * Math.min(1, age / p.life)));
				const turn = Math.cos(p.flip * t);
				p.sprite.scale.set(near, near * (Math.abs(turn) < 0.16 ? 0.16 : turn));
				p.sprite.alpha = Math.min(1, (p.life - age) / 200);
			}
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(step);
		return () => { ticker.remove(step); layer.destroy({ children: true }); };
	});
</script>
