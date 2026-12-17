<script lang="ts">
	/**
	 * Fjord Saga's big moment, the hearth roaring (2026-11-27, Effekseer Pierre "Flame" →
	 * Fire.png, CC0): real flame tongues licking up from the bottom of the screen on both sides,
	 * on top of BigMomentFx's firelight. Like the sample: each tongue is one of the texture's four
	 * flame shapes, born small, swelling as it rises, narrowing and fading at the top, its colour
	 * cooling from yellow-white to deep orange; additive. Only the sides (the board covers the
	 * middle). Screen space; spawns only while `level` is up, and the clock stops when the last
	 * tongue is gone. Only Fjord Saga mounts it (BigMomentFx); the file is shared.
	 */
	import { onDestroy } from 'svelte';
	import { Assets, Container, Rectangle, Sprite, Texture } from 'pixi.js';
	import { getContextParent } from 'pixi-svelte';
	import { getContext } from '../game/context';

	type Props = { level: number; width: number; height: number };
	const props: Props = $props();
	const parent = getContextParent();
	const context = getContext();
	const root = new Container();
	root.label = 'wa-hearth-flames';
	parent.addToParent(root);

	const stem = 'efk_fire';
	let frames: Texture[] = [];
	void Assets.load<Texture>(`${import.meta.env.BASE_URL}assets/sprites/wildAlchemyFx/${stem}.png`).then((t) => {
		const half = t.width / 2;
		frames = [0, 1, 2, 3].map((k) => new Texture({ source: t.source, frame: new Rectangle((k % 2) * half, Math.floor(k / 2) * half, half, half) }));
	});

	type Tongue = { s: Sprite; age: number; life: number; x: number; rise: number; size: number; sway: number; ph: number };
	let tongues: Tongue[] = [];
	let raf = 0;
	let last = 0;
	let spawn = 0;
	const rnd = (a: number, b: number) => a + Math.random() * (b - a);
	const mix = (a: number, b: number, t: number) => {
		const ch = (s: number) => Math.round(((a >> s) & 255) * (1 - t) + ((b >> s) & 255) * t) << s;
		return ch(16) | ch(8) | ch(0);
	};

	const tick = (now: number) => {
		const dt = Math.min(0.05, (now - last) / 1000);
		last = now;
		const { level, width, height } = props;
		if (frames.length && level > 0.05) {
			spawn += dt * 18 * level;
			while (spawn >= 1) {
				spawn -= 1;
				const side = Math.random() < 0.5 ? -1 : 1;
				// the outer 30% each side, thicker toward the edge
				const edge = Math.sqrt(Math.random()) * 0.3;
				const s = new Sprite(frames[Math.floor(Math.random() * frames.length)]);
				s.anchor.set(0.5, 0.85);
				if (Math.random() < 0.5) s.scale.x = -1;
				root.addChild(s);
				tongues.push({ s, age: 0, life: rnd(0.7, 1.1), x: side < 0 ? width * (0.3 - edge) : width * (0.7 + edge), rise: height * rnd(0.08, 0.15), size: height * rnd(0.13, 0.21) * (0.6 + 0.4 * level), sway: rnd(-1, 1), ph: rnd(0, 6.28) });
			}
		}
		tongues = tongues.filter((f) => {
			f.age += dt;
			const u = f.age / f.life;
			if (u >= 1) {
				f.s.destroy();
				return false;
			}
			// swell, then narrow and thin at the top
			const grow = Math.sin(Math.PI * Math.min(1, u * 1.3)) * (1 - 0.3 * u);
			const w = f.size * (0.55 + 0.45 * grow) * (1 - 0.35 * u);
			const h = f.size * (0.7 + 0.6 * grow);
			const t = f.s.texture;
			f.s.scale.set((Math.sign(f.s.scale.x) || 1) * (w / Math.max(1, t.width)), h / Math.max(1, t.height));
			f.s.x = f.x + Math.sin(f.ph + f.age * 7) * f.size * 0.06 + f.sway * f.size * 0.25 * u;
			f.s.y = height * 1.03 - f.rise * u;
			f.s.rotation = f.sway * 0.15 * u;
			// cel colours are baked in the texture (yellow core, orange, red rim; refined 11-27 — the
			// realistic white flame read as a wash on the cartoon hearth); it only dims as it dies
			f.s.tint = mix(0xffffff, 0xffb488, Math.min(1, u * 1.2));
			f.s.alpha = Math.min(1, u * 6) * Math.min(1, (1 - u) * 2.5);
			return true;
		});
		raf = tongues.length || props.level > 0.05 ? requestAnimationFrame(tick) : 0;
	};
	$effect(() => {
		if (props.level > 0.05 && !raf) {
			// 11-28: the fire roars up with it (Lumina campfire crackle)
			context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_theme_big' });
			last = performance.now();
			raf = requestAnimationFrame(tick);
		}
	});
	onDestroy(() => {
		cancelAnimationFrame(raf);
		root.destroy({ children: true });
	});
</script>
