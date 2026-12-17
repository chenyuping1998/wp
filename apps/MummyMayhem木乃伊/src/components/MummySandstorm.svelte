<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite, Texture } from 'pixi.js';
	import { getContextParent } from 'pixi-svelte';
	import { getContext } from '../game/context';

	const parent = getContextParent();
	const context = getContext();
	const plate = $derived.by(() => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		const scale = Math.max(width / 1920, height / 1080);
		return { x: (width - 1920 * scale) / 2, y: (height - 1080 * scale) / 2, scale };
	});
	const TAU = Math.PI * 2;
	const fract = (n: number) => n - Math.floor(n);
	const random = (seed: number) => fract(Math.sin(seed * 127.1 + 311.7) * 43758.5453);
	const smooth = (n: number) => { const u = Math.max(0, Math.min(1, n)); return u * u * (3 - 2 * u); };

	// A soft, irregular density field gives the sand volume without a flat fog
	// rectangle. All puffs reuse this one small texture, generated once on mount.
	function dustTexture() {
		const size = 128, canvas = document.createElement('canvas');
		canvas.width = canvas.height = size;
		const ctx = canvas.getContext('2d')!;
		const pixels = ctx.createImageData(size, size);
		const noise = (x: number, y: number) => {
			const ix = Math.floor(x), iy = Math.floor(y), fx = smooth(fract(x)), fy = smooth(fract(y));
			const a = random(ix + iy * 79), b = random(ix + 1 + iy * 79);
			const c = random(ix + (iy + 1) * 79), d = random(ix + 1 + (iy + 1) * 79);
			return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy;
		};
		for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
			const dx = (x - 64) / 62, dy = (y - 64) / 62, radius = Math.hypot(dx, dy);
			const density = 0.45 * noise(x / 28, y / 28) + 0.35 * noise(x / 12, y / 12) + 0.2 * noise(x / 5, y / 5);
			const i = (y * size + x) * 4;
			pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = 255;
			pixels.data[i + 3] = Math.round(smooth(1 - radius) ** 0.9 * (0.35 + density * 0.65) * 255);
		}
		ctx.putImageData(pixels, 0, 0);
		return Texture.from(canvas);
	}

	onMount(() => {
		const root = new Container();
		root.label = 'mummy drifting sand';
		root.eventMode = 'none';
		parent.parent.addChild(root);
		parent.parent.sortChildren();
		const texture = dustTexture();
		const make = (count: number, tex: Texture, label: string) => Array.from({ length: count }, (_, i) => {
			const sprite = new Sprite(tex);
			sprite.anchor.set(0.5);
			sprite.label = `${label} ${i}`;
			root.addChild(sprite);
			return sprite;
		});
		const haze = make(22, texture, 'ground dust');
		const grains = make(120, Texture.WHITE, 'wind grain');
		const funnel = make(42, texture, 'sand vortex wisp');
		const spiral = make(72, Texture.WHITE, 'sand vortex grain');
		const foot = make(6, texture, 'vortex foot');
		const media = matchMedia('(prefers-reduced-motion: reduce)');
		let raf = 0, elapsed = 0, previous = performance.now();
		const tick = (now: number) => {
			const dt = Math.min(64, now - previous); previous = now;
			const visible = !context.stateLayout.showLoadingScreen && !media.matches && !document.hidden;
			root.visible = visible;
			if (visible) {
				elapsed += dt / 1000;
				const t = elapsed, fade = smooth(t / 2);
				root.position.set(plate.x, plate.y);
				root.scale.set(plate.scale);
				const mode = context.stateGame.gameType;
				const sand = mode === 'holdandspin' ? 0xd9ba8f : mode === 'freegame' ? 0xf4dca6 : 0xf0d6a7;
				for (let i = 0; i < haze.length; i++) {
					const s = haze[i], seed = random(i + 8);
					const u = fract(t * (0.025 + seed * 0.014) + random(i + 90));
					const x = -300 + u * 2520;
					s.position.set(x, 770 + random(i + 38) * 245 + Math.sin(t * 0.7 + i) * 16);
					s.setSize(230 + seed * 290, 45 + random(i + 54) * 65);
					s.rotation = Math.sin(t * 0.22 + i) * 0.12;
					s.tint = sand;
					s.alpha = fade * Math.sin(Math.PI * u) ** 2 * (0.16 + seed * 0.1);
				}
				for (let i = 0; i < grains.length; i++) {
					const s = grains[i], seed = random(i + 303);
					const u = fract(t * (0.032 + seed * 0.035) + random(i + 709));
					s.position.set(-40 + u * 2000, 600 + random(i + 67) * 410 + Math.sin(t * 1.1 + i) * 12);
					s.setSize(1.6 + seed * 3, 0.8 + seed * 1.2);
					s.rotation = -0.12 + Math.sin(t * 0.6 + i) * 0.1;
					s.tint = i % 4 ? sand : 0xffe4b4;
					s.alpha = fade * Math.sin(Math.PI * u) * (0.14 + seed * 0.35);
				}

				// A small travelling dust devil passes along one side every 24s.
				// It belongs to the background, below the mascot, board and controls.
				const cycle = Math.floor(t / 24), age = t % 24 - 2;
				const wind = smooth(age / 1.4) * (1 - smooth((age - 7) / 2));
				const direction = cycle % 2 ? -1 : 1;
				const cx = direction === 1 ? -90 + age * 70 : 2010 - age * 70;
				const floor = 889 + Math.sin(age * 0.8) * 16;
				for (let i = 0; i < funnel.length + spiral.length; i++) {
					const puff = i < funnel.length;
					const index = puff ? i : i - funnel.length;
					const count = puff ? funnel.length : spiral.length;
					const s = puff ? funnel[index] : spiral[index];
					const u = fract(index / count + t * 0.18);
					const phase = t * 5.2 - u * TAU * 2.5 + (puff ? 0 : random(index + 27) * 0.45);
					const radius = 10 + u * u * 92;
					const bend = Math.sin(age * 0.8) * u * u * 42;
					s.position.set(cx + direction * (Math.sin(phase) * radius + bend), floor - u * 310 + Math.cos(phase) * radius * 0.12);
					s.tint = index % 5 === 0 ? 0xb68d5a : sand;
					s.setSize(puff ? 28 + u * 95 : 1.5 + random(index + 87) * 2.5, puff ? 17 + u * 28 : 1.2);
					s.rotation = puff ? Math.sin(phase) * 0.35 : phase * 0.1;
					s.alpha = wind * Math.sin(Math.PI * u) ** 0.65 * (puff ? 0.6 : 0.72) * (0.65 + 0.35 * (Math.cos(phase) + 1) / 2);
				}
				for (let i = 0; i < foot.length; i++) {
					const s = foot[i], phase = i * TAU / foot.length + t * 1.7;
					s.position.set(cx + Math.sin(phase) * 62, floor + Math.cos(phase) * 9);
					s.setSize(120 + i * 10, 26 + i * 3);
					s.tint = sand; s.alpha = wind * 0.25;
				}
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => { cancelAnimationFrame(raf); root.destroy({ children: true }); texture.destroy(true); };
	});
</script>
