<script lang="ts">
	// LIFE IN THE SCENE, rendered in Blender (wp/tools/blender-fx/render_life.py) and played as sprite sequences.
	// Source of truth: wp/tools/blender-fx/runtime/ (copied into each game).
	//
	//   tomb   scarabs walk the flagstones in bursts (walk, stop, walk) and one climbs the left wall
	//   ocean  two schools of fish cross and bank together; jellyfish rise on their own pulse
	//   lab    moths circle the hanging lamp
	// These are modelled, lit creatures with real walk / swim / wing cycles, not silhouettes: the legs step, the
	// tail sweeps, the bell contracts, and the highlight moves as they turn. Each animal advances its own cycle
	// at the speed it is travelling, so a scarab that stops also stops stepping.
	// Plate space is 1920x1080, the same projection as the background art.
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Container as PixiContainer, Sprite as PixiSprite, Graphics as PixiGraphics, type Texture } from 'pixi.js';
	import { FLIPBOOKS, cutFrames } from '../game/flipbook';

	const props: { theme: 'tomb' | 'ocean' | 'lab'; mode: 'base' | 'feature' | 'hold'; x: number; y: number; width: number; height: number; active: boolean } = $props();
	const app = getContextApp(), parent = getContextParent();

	onMount(() => {
		if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
		const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, Texture>;
		const root = new PixiContainer();
		root.label = `scene life ${props.theme}`;
		parent.addToParent(root);
		const made: Texture[][] = [];
		const frames = (key: string, book: keyof typeof FLIPBOOKS) => { const f = cutFrames(assets[key], FLIPBOOKS[book]); made.push(f); return f; };
		const sprite = (anchorY = 0.5) => { const s = new PixiSprite(); s.anchor.set(0.5, anchorY); s.visible = false; root.addChild(s); return s; };
		const updates: ((t: number) => void)[] = [];

		if (props.theme === 'tomb') {
			const walk = frames('lifeScarab', 'scarab');
			// walk 1.3 s, stand 0.7 s
			const strides = (time: number) => Math.floor(time / 2) * 1.3 + Math.min(1.3, time % 2);
			const lanes = [
				{ y: 968, size: 62, period: 43, offset: 4, dir: 1 },
				{ y: 1012, size: 78, period: 61, offset: 27, dir: -1 },
				{ y: 944, size: 46, period: 79, offset: 51, dir: 1 },
			];
			if (walk.length) for (const lane of lanes) {
				const shadow = new PixiGraphics().ellipse(0, 0, 0.36, 0.3).fill({ color: 0x1a0f06, alpha: 0.3 });
				shadow.visible = false; root.addChild(shadow);
				const bug = sprite();
				updates.push((t) => {
					const local = (t + lane.offset) % lane.period, steps = strides(local), travel = steps * 92;
					bug.visible = shadow.visible = travel <= 2120;
					if (!bug.visible) return;
					const x = lane.dir > 0 ? -100 + travel : 2020 - travel, y = lane.y + Math.sin(local * 0.6) * 5;
					bug.position.set(x, y); bug.setSize(lane.size);
					// the sprite walks toward +Y (up); turn it along the lane, with the small wander of a real insect
					bug.rotation = (lane.dir > 0 ? Math.PI / 2 : -Math.PI / 2) + Math.sin(local * 0.9 + lane.y) * 0.12;
					bug.texture = walk[Math.floor(steps * 30) % walk.length];      // steps only while it is moving
					shadow.position.set(x + lane.size * 0.05, y + lane.size * 0.07); shadow.scale.set(lane.size);
				});
			}
			if (walk.length && props.mode === 'base') {
				const bug = sprite();
				updates.push((t) => {
					const local = (t + 12) % 53, steps = strides(local), climb = steps * 70;
					bug.visible = climb < 560;
					if (!bug.visible) return;
					bug.position.set(38 + Math.sin(local * 0.7) * 6, 880 - climb); bug.setSize(52);
					bug.rotation = Math.sin(local) * 0.15; bug.alpha = Math.min(1, (560 - climb) / 60);
					bug.texture = walk[Math.floor(steps * 30) % walk.length];
				});
			}
		}

		if (props.theme === 'ocean' && props.mode !== 'feature') {
			const swim = frames('lifeFish', 'fish'), pulse = frames('lifeJelly', 'jelly');
			const school = Array.from({ length: 9 }, (_, i) => ({ dx: ((i * 53) % 190) - 95, dy: ((i * 89) % 110) - 55, s: 0.8 + (i % 3) * 0.18, phase: i * 0.7 }));
			const passes = [
				{ period: 41, offset: 3, dir: 1, y: 520, size: 62, tint: 0xffffff, alpha: 1 },
				{ period: 59, offset: 33, dir: -1, y: 300, size: 40, tint: 0x9fd8e6, alpha: 0.8 },        // further off: smaller, bluer
			];
			if (swim.length) for (const pass of passes) {
				const fishes = school.map(() => sprite());
				updates.push((t) => {
					const local = (t + pass.offset) % pass.period, visible = local <= 24;
					const u = local / 24, cx = pass.dir > 0 ? -240 + u * 2400 : 2160 - u * 2400;
					const bank = Math.cos(u * Math.PI * 2) * 0.16;                // the school noses up and down as it banks
					const cy = pass.y + Math.sin(u * Math.PI * 2) * 70;
					fishes.forEach((s, i) => {
						s.visible = visible;
						if (!visible) return;
						const f = school[i];
						s.position.set(cx + f.dx + Math.sin(t * 0.8 + f.phase) * 9, cy + f.dy + Math.sin(t * 1.1 + f.phase) * 7);
						const w = pass.size * f.s;
						s.width = w * (224 / 128) * pass.dir; s.height = w;          // negative width faces it left
						s.rotation = bank * pass.dir + Math.sin(t * 1.3 + f.phase) * 0.05;
						s.tint = pass.tint; s.alpha = pass.alpha;
						s.texture = swim[Math.floor(t * 24 + f.phase * 5) % swim.length];
					});
				});
			}
			const jellies = [{ x: 250, period: 47, offset: 0, size: 150, tint: 0xffffff }, { x: 1690, period: 63, offset: 29, size: 118, tint: 0xffd0e6 }, { x: 1560, period: 83, offset: 61, size: 88, tint: 0xbfe6ff }];
			if (pulse.length) jellies.forEach((j, i) => {
				const s = sprite(0.25);
				updates.push((t) => {
					const local = (t + j.offset) % j.period;
					s.visible = local <= 38;
					if (!s.visible) return;
					const frame = (t * 20 + i * 7) % pulse.length, beat = frame / pulse.length;
					// it rises in surges: fastest just after the bell closes
					const surge = Math.sin(Math.PI * Math.min(1, Math.max(0, (beat - 0.2) / 0.6))) * 9;
					s.position.set(j.x + Math.sin(local * 0.35 + i) * 46, 1160 - (local / 38) * 1360 - surge);
					s.width = j.size * (160 / 256); s.height = j.size;
					s.rotation = Math.sin(local * 0.35 + i + 1.2) * 0.12; s.tint = j.tint; s.alpha = 0.9;
					s.texture = pulse[Math.floor(frame)];
				});
			});
		}

		if (props.theme === 'lab') {
			const beat = frames('lifeMoth', 'moth');
			// the hanging lamp of the base and free-game labs; the battery bank has none
			const lamp = props.mode === 'base' ? { x: 1242, y: 232 } : props.mode === 'feature' ? { x: 1210, y: 226 } : null;
			if (beat.length && lamp) [0, 1, 2].forEach((i) => {
				const s = sprite();
				let px = lamp.x, py = lamp.y;
				updates.push((t) => {
					// a wandering orbit: two radii beating against each other, never a clean circle
					const a = t * (1.25 + i * 0.22) * (i % 2 ? -1 : 1) + i * 2.1;
					const r = 46 + i * 15 + 16 * Math.sin(t * 0.63 + i) + 9 * Math.sin(t * 1.9 + i * 3);
					const x = lamp.x + Math.cos(a) * r * 1.25, y = lamp.y + Math.sin(a) * r * 0.62 + 10 * Math.sin(t * 2.3 + i);
					s.visible = true; s.position.set(x, y); s.setSize(30 - i * 4);
					s.rotation = Math.atan2(y - py, x - px) + Math.PI / 2;        // the sprite flies toward +Y (up)
					px = x; py = y;
					s.texture = beat[Math.floor(t * 30 + i * 4) % beat.length];
					s.alpha = 0.92;
				});
			});
		}

		const start = performance.now();
		const update = () => {
			root.visible = props.active;
			if (!props.active) return;
			root.position.set(props.x, props.y); root.scale.set(props.width / 1920, props.height / 1080);
			const t = (performance.now() - start) / 1000;
			for (const fn of updates) fn(t);
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			ticker.remove(update);
			for (const list of made) for (const texture of list) texture.destroy(false);
			root.destroy({ children: true });
		};
	});
</script>
