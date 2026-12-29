<script lang="ts" module>
	export type EmitterEventStepCelebration =
		/**
		 * The free-game ladder reached x5 or more (SPEC 期待點 #3): the whole screen shakes and camera flashes go off
		 * in the stand; at x12, the title, streamers come down over everything. Fire and forget: the ladder's own
		 * beat (LadderHud) keeps the timing.
		 */
		{ type: 'stepCelebrate'; mult: number };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { Container, Graphics, Sprite, getContextApp } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { featureScaled } from '../game/timeScale';

	const context = getContext();
	const app = getContextApp();

	type Flash = { x: number; y: number; at: number; size: number };
	type Streamer = { x: number; y: number; vx: number; vy: number; spin: number; rot: number; tint: number; w: number; at: number };
	let flashes = $state<Flash[]>([]);
	let streamers = $state<Streamer[]>([]);
	let now = $state(0);
	let raf = 0;
	let shakeUntil = 0;
	let shakeFrom = 0;
	let shakeAmp = 0;
	let last = 0;

	// the game's palette (coral, teal, sand, navy, white): ribbons like the scoreboard's burst
	const TINTS = [0xf26b5b, 0x2bb3a6, 0xf6c35b, 0x2a3f73, 0xfff6e6];

	const stage = () => app.stateApp.pixiApplication?.stage;
	const loop = (t: number) => {
		const dt = last ? Math.min(0.05, (t - last) / 1000) : 0;
		last = t;
		now = t;
		const s = stage();
		if (s) {
			if (t < shakeUntil) {
				// a decaying shake of everything on screen, two sines so it never settles into a pattern
				const p = (t - shakeFrom) / (shakeUntil - shakeFrom);
				const a = shakeAmp * (1 - p) * (1 - p);
				s.position.set(a * Math.sin(t / 17), a * 0.7 * Math.sin(t / 23 + 1.3));
			} else if (s.position.x !== 0 || s.position.y !== 0) s.position.set(0, 0);
		}
		if (streamers.length) {
			const h = context.stateLayoutDerived.canvasSizes().height;
			for (const p of streamers) {
				p.vy = Math.min(p.vy + 380 * dt, 420);
				p.x += (p.vx + 60 * Math.sin((t - p.at) / 260 + p.spin * 4)) * dt;
				p.y += p.vy * dt;
				p.rot += p.spin * 9 * dt;
			}
			streamers = streamers.filter((p) => p.y < h + 40);
		}
		flashes = flashes.filter((f) => t - f.at < featureScaled(220));
		if (t < shakeUntil || streamers.length || flashes.length) raf = requestAnimationFrame(loop);
		else {
			last = 0;
			raf = 0;
		}
	};
	const kick = () => {
		if (!raf) raf = requestAnimationFrame(loop);
	};
	onDestroy(() => {
		cancelAnimationFrame(raf);
		stage()?.position.set(0, 0);
	});

	// paper streamers: solid strips of the palette, flipping as they fall (the flip narrows a strip and darkens its
	// back face). 12-20 film: the fxStreak sprite is a hairline glow and 70 of them did not read at all
	const drawStreamers = (g: PixiGraphics) => {
		g.clear();
		void now;
		for (const p of streamers) {
			const flip = Math.cos(p.rot * 1.7);
			const hw = p.w * 1.3;
			const hh = Math.max(1.5, p.w * 0.42 * Math.abs(flip));
			const c = Math.cos(p.rot);
			const sn = Math.sin(p.rot);
			const pt = (x: number, y: number) => [p.x + x * c - y * sn, p.y + x * sn + y * c];
			g.poly([...pt(-hw, -hh), ...pt(hw, -hh), ...pt(hw, hh), ...pt(-hw, hh)]);
			g.fill({ color: p.tint, alpha: flip > 0 ? 1 : 0.78 });
		}
	};

	context.eventEmitter.subscribeOnMount({
		stepCelebrate: ({ mult }) => {
			const canvas = context.stateLayoutDerived.canvasSizes();
			const t0 = performance.now();
			// the shake: bigger for the higher rungs
			shakeFrom = t0;
			shakeUntil = t0 + featureScaled(mult >= 12 ? 620 : 420);
			shakeAmp = Math.min(canvas.width, canvas.height) * (mult >= 12 ? 0.014 : mult >= 8 ? 0.011 : 0.008);
			// camera flashes in the stand: the upper part of the room, never over the board (12-20 film: a flash on a
			// symbol read as the symbol glinting, not as a camera in the crowd); staggered pops
			const board = stage()?.getChildByLabel('ht-board', true)?.getBounds();
			const onBoard = (x: number, y: number) =>
				!!board && x > board.minX - 24 && x < board.maxX + 24 && y > board.minY - 24 && y < board.maxY + 24;
			const spot = () => {
				for (let k = 0; k < 24; k++) {
					const x = canvas.width * (0.03 + 0.94 * Math.random());
					const y = canvas.height * (0.04 + 0.42 * Math.random());
					if (!onBoard(x, y)) return { x, y };
				}
				return null;
			};
			const count = mult >= 12 ? 22 : mult >= 8 ? 16 : 11;
			for (let i = 0; i < count; i++) {
				setTimeout(() => {
					const at = spot();
					if (!at) return;
					flashes = [
						...flashes,
						{ ...at, at: performance.now(), size: Math.min(canvas.width, canvas.height) * (0.05 + 0.04 * Math.random()) },
					];
					kick();
				}, featureScaled(40 + i * (mult >= 12 ? 55 : 70) + Math.random() * 40));
			}
			if (mult >= 12) {
				// the title: streamers over everything
				const n = 70;
				streamers = Array.from({ length: n }, (_, i) => ({
					x: canvas.width * Math.random(),
					y: -20 - Math.random() * canvas.height * 0.5,
					vx: (Math.random() - 0.5) * 80,
					vy: 120 + Math.random() * 160,
					spin: Math.random() * 2 - 1,
					rot: Math.random() * Math.PI,
					tint: TINTS[i % TINTS.length],
					w: Math.min(canvas.width, canvas.height) * (0.018 + 0.012 * Math.random()),
					at: t0,
				}));
			}
			kick();
		},
	});
</script>

<Container>
	{#each flashes as f, i (f.at + i)}
		{@const age = (now - f.at) / featureScaled(220)}
		{#if age >= 0 && age < 1}
			<Sprite key="fxGlow" anchor={0.5} x={f.x} y={f.y} width={f.size * 2.2} height={f.size * 2.2} blendMode="add" alpha={0.7 * (1 - age)} />
			<Sprite key="fxStar" anchor={0.5} x={f.x} y={f.y} width={f.size * (1 + age)} height={f.size * (1 + age)} blendMode="add" alpha={1 - age} />
		{/if}
	{/each}
	<Graphics draw={drawStreamers} />
</Container>
