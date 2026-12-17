<script lang="ts" module>
	type Point = { x: number; y: number };
	export type LightHit = { from: Point; to: Point; start: number; at: number };
</script>

<script lang="ts">
	import { BaseSprite, Graphics, getContextApp } from 'pixi-svelte';
	import { Rectangle, Texture, type Graphics as PixiGraphics } from 'pixi.js';
	import { BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';

	const { hits, progress, periodMs, connected, plate, scoreAt }: {
		hits: LightHit[]; progress: number; periodMs: number; connected: boolean; plate: Point; scoreAt: number;
	} = $props();

	const app = getContextApp();
	const impactFrames = $derived.by(() => {
		const atlas = app.stateApp.loadedAssets?.paylineImpact;
		if (!(atlas instanceof Texture)) return [];
		const size = 192;
		const columns = Math.floor(atlas.width / size);
		return Array.from({ length: columns * Math.floor(atlas.height / size) }, (_, i) =>
			new Texture({ source: atlas.source, frame: new Rectangle((i % columns) * size, Math.floor(i / columns) * size, size, size) }),
		);
	});
	$effect(() => {
		const frames = impactFrames;
		return () => { for (const frame of frames) frame.destroy(false); };
	});

	const BRASS = 0xf4bc65;
	const IVORY = 0xfff0c5;
	const GLASS = 0x9ce3cb;
	const cell = SYMBOL_SIZE;
	const clamp = (p: number) => Math.min(1, Math.max(0, p));
	const ease = (p: number) => 1 - (1 - clamp(p)) ** 2;
	const rail = (p: Point): Point => ({ x: p.x, y: p.y + cell * .30 });
	const along = (a: Point, b: Point, t: number): Point =>
		({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t });

	function light(g: PixiGraphics, a: Point, b: Point, width: number, color: number, alpha: number) {
		if (alpha <= 0) return;
		g.moveTo(a.x, a.y).lineTo(b.x, b.y).stroke({ width, color, alpha, cap: 'round' });
	}

	// A pool of light on the exhibit shelf. The upper fan catches the glass while
	// the brightest part stays low, away from the portrait or the icon.
	function exhibit(g: PixiGraphics, at: Point, opening: number, alpha: number, fan: boolean) {
		if (alpha <= 0) return;
		const half = cell * (.16 + .21 * opening);
		const height = cell * (.47 + .20 * opening);
		const top = Math.max(3, at.y - height);
		if (fan) {
			const x = at.x - half * .17;
			g.poly([x - 2, top, x + 2, top, at.x + half, at.y, at.x - half, at.y])
				.fill({ color: BRASS, alpha: alpha * .18 });
			g.poly([x - 1, top, x + 1, top, at.x + half * .48, at.y, at.x - half * .53, at.y])
				.fill({ color: GLASS, alpha: alpha * .12 });
		}
		g.ellipse(at.x, at.y, half, half * .22).fill({ color: BRASS, alpha: alpha * .24 });
		g.ellipse(at.x, at.y, half * .60, half * .105).fill({ color: IVORY, alpha: alpha * .68 });
	}

	function flecks(g: PixiGraphics, { x, y }: Point, age: number) {
		const u = clamp(age / 360);
		const alpha = (1 - u) ** 1.8;
		for (let i = 0; i < 5; i++) {
			const spread = (i - 2) * cell * (.065 + .083 * ease(u));
			const px = x + spread;
			const py = y - cell * (.08 + (i % 3 + 2) * .09 * ease(u)) + cell * .17 * u ** 2;
			const w = 2.8 * Math.cos(8 * u + i * 1.8);
			g.poly([px - w, py + 2, px + w, py - 4, px + w * 1.45, py + 1, px - w * .46, py + 5])
				.fill({ color: i % 2 ? IVORY : BRASS, alpha: alpha * .82 });
		}
	}

	function draw(g: PixiGraphics) {
		const last = hits[hits.length - 1];
		const out = 1 - ease((progress - .76) / .24);
		for (const [i, hit] of hits.entries()) {
			if (progress < hit.start) continue;
			const from = rail(hit.from);
			const to = rail(hit.to);
			const age = (progress - hit.at) * periodMs;

			if (age < 0) {
				const u = clamp((progress - hit.start) / (hit.at - hit.start));
				const head = along(from, to, u);
				const tail = along(from, to, Math.max(0, u - .55));
				const fade = clamp(u * 4);
				light(g, tail, head, 10, GLASS, .24 * fade);
				light(g, tail, head, 3, IVORY, .96 * fade);
				exhibit(g, head, u * .65, fade * .63, true);
				continue;
			}

			// The lit plinths stay legible behind the score. A single reflection
			// runs back down the connected route once the last exhibit is lit.
			const back = 1 - (progress - last.at) / .30;
			const reflection = connected
				? Math.max(0, 1 - Math.abs(back - i / Math.max(1, hits.length - 1)) * 5)
				: 0;
			if (connected && i > 0) {
				light(g, from, to, 6, BRASS, out * .26);
				light(g, from, to, 1.7, IVORY, out * (.48 + .45 * reflection));
				if (reflection > 0) {
					const u = 1 - clamp(back * (hits.length - 1) - (i - 1));
					light(g, along(from, to, Math.max(0, 1 - u - .22)), along(from, to, 1 - u),
						3.4, GLASS, out * reflection);
				}
			}
			const flash = (1 - clamp(age / 265)) ** 2;
			exhibit(g, to, ease(age / 95), out * (.36 + .64 * flash + .28 * reflection), age < 265 || reflection > .25);
			if (age < 360) flecks(g, to, age);
		}

		const settle = (progress - scoreAt) / .32;
		if (settle < 0 || settle >= 1) return;
		const opacity = Math.sin(Math.PI * settle) * (1 - settle * .52);
		const plinth = { x: plate.x, y: Math.min(BOARD_SIZES.height - 11, plate.y + 20) };
		exhibit(g, plinth, ease(settle * 2), opacity * .96, true);
		flecks(g, plinth, settle * 360);
	}
</script>

<Graphics label="galleryBeam" {draw} />
{#each hits as hit, index}
	{@const age = (progress - hit.at) * periodMs}
	{@const duration = Math.min(360, periodMs * .55)}
	{#if age >= 0 && age < duration && impactFrames.length}
		{@const u = age / duration}
		{@const to = rail(hit.to)}
		<BaseSprite label="gallery:payline-impact"
			texture={impactFrames[Math.floor(u * impactFrames.length)]}
			anchor={.5} x={to.x} y={to.y - cell * .10}
			width={cell * 1.3} height={cell * .82}
			rotation={(index % 3 - 1) * .20} tint={0xffdf9a}
			alpha={.82 * (1 - u ** 2)}
		/>
	{/if}
{/each}
