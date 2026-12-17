<script lang="ts" module>
	type Point = { x: number; y: number };
	export type SprayHit = { from: Point; to: Point; start: number; at: number };
</script>

<script lang="ts">
	import { BaseSprite, Graphics, getContextApp } from 'pixi-svelte';
	import { Rectangle, Texture, type Graphics as PixiGraphics } from 'pixi.js';
	import { BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';

	const props: { hits: SprayHit[]; progress: number; periodMs: number; connected: boolean; plate: Point; scoreAt: number } = $props();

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

	const PINK = 0xff4c89;
	const MINT = 0x68f0d8;
	const CREAM = 0xffd5cd;
	const OUTLINE = 0x361b39;
	const cell = SYMBOL_SIZE;
	const clamp = (p: number) => Math.min(1, Math.max(0, p));
	const ease = (p: number) => 1 - (1 - clamp(p)) ** 3;

	function paintedPoint(hit: SprayHit, u: number): Point {
		return {
			x: hit.from.x + (hit.to.x - hit.from.x) * u,
			y: hit.from.y + (hit.to.y - hit.from.y) * u + cell * (.30 + .052 * Math.sin(u * Math.PI)),
		};
	}

	function stroke(g: PixiGraphics, hit: SprayHit, from: number, to: number, width: number, color: number, alpha: number, offset = 0) {
		if (to <= from || alpha <= 0) return;
		const start = paintedPoint(hit, from);
		const mid = paintedPoint(hit, (from + to) / 2);
		const end = paintedPoint(hit, to);
		g.moveTo(start.x, start.y + offset)
			.quadraticCurveTo(mid.x, 2 * mid.y - (start.y + end.y) / 2 + offset, end.x, end.y + offset)
			.stroke({ width, color, alpha, cap: 'round' });
	}

	function jet(g: PixiGraphics, hit: SprayHit, u: number, opacity: number) {
		const tail = Math.max(0, u - .46);
		const source = paintedPoint(hit, tail);
		const head = paintedPoint(hit, u);
		const direction = Math.atan2(head.y - source.y, head.x - source.x);
		const dx = Math.cos(direction);
		const dy = Math.sin(direction);
		const nx = -dy;
		const ny = dx;
		const half = cell * .044 * clamp(u * 5);
		g.poly([source.x, source.y, head.x + nx * half, head.y + ny * half, head.x - nx * half, head.y - ny * half])
			.fill({ color: PINK, alpha: opacity * .72 });
		stroke(g, hit, tail, u, 2.1, CREAM, opacity * .88);
		for (let i = 0; i < 8; i++) {
			const p = paintedPoint(hit, tail + (u - tail) * (i + 1) / 9);
			const scatter = half * Math.sin(i * 2.53) * (1 + i * .16);
			g.ellipse(p.x + nx * scatter, p.y + ny * scatter, 1.5 + i % 3 * .66, 1.2)
				.fill({ color: i % 3 ? PINK : MINT, alpha: opacity * .69 });
		}
	}

	function splat(g: PixiGraphics, hit: SprayHit, age: number, out: number, hero: boolean) {
		const at = paintedPoint(hit, 1);
		const open = ease(age / 145);
		const wet = (1 - clamp(age / 390)) ** 1.45;
		const width = cell * (hero ? .17 : .11) * (.54 + .46 * open);
		const direction = Math.atan2(hit.to.y - hit.from.y, hit.to.x - hit.from.x);
		const alpha = out * (.74 + .24 * wet);

		// Closely spaced lobes bleed into one wet paint mark. The lower edge
		// pulls into drips as the spray loses pressure.
		g.ellipse(at.x, at.y, width, width * .28).fill({ color: OUTLINE, alpha: alpha * .91 });
		g.ellipse(at.x - width * .08, at.y - 1.5, width * .86, width * .21).fill({ color: PINK, alpha });
		for (let i = 0; i < (hero ? 3 : 2); i++) {
			const x = at.x + (i - 1) * width * .47;
			const drop = (4 + i * 2.1) * (0.27 + .73 * ease(age / 320));
			g.moveTo(x, at.y + 1).lineTo(x + i * .48, Math.min(BOARD_SIZES.height - 2, at.y + drop))
				.stroke({ width: 2.6 - i * .24, color: i === 2 ? MINT : PINK, alpha: alpha * .93, cap: 'round' });
		}

		if (wet <= 0) return;
		for (let i = 0; i < (hero ? 10 : 5); i++) {
			const angle = direction + (i - (hero ? 4.5 : 2)) * (hero ? .36 : .72);
			const travel = cell * (.067 + (i % 4) * .052) * (.24 + open);
			const x = clamp((at.x + Math.cos(angle) * travel) / BOARD_SIZES.width) * BOARD_SIZES.width;
			const y = clamp((at.y + Math.sin(angle) * travel * .68 + age / 85) / BOARD_SIZES.height) * BOARD_SIZES.height;
			const r = 1.5 + (i % 4) * (hero ? 1.06 : .53);
			g.ellipse(x, y, r * (1 + .31 * wet), r * .77)
				.fill({ color: i % 3 ? PINK : MINT, alpha: wet * out * .95 });
		}
	}

	function draw(g: PixiGraphics) {
		const { hits, progress, connected, plate, scoreAt } = props;
		const lastAt = hits[hits.length - 1].at;
		const out = 1 - ease((progress - .76) / .24);
		for (const [i, hit] of hits.entries()) {
			if (progress < hit.start) continue;
			const age = (progress - hit.at) * props.periodMs;
			const u = clamp((progress - hit.start) / (hit.at - hit.start));
			if (connected && i > 0) {
				const wet = .54 + .46 * (1 - clamp(age / 320));
				stroke(g, hit, 0, u, 10, OUTLINE, out * wet * .87, 2);
				stroke(g, hit, 0, u, 6.5, PINK, out * wet);
				stroke(g, hit, .18, Math.min(.55, u), 2, MINT, out * wet * .78, -1.6);
			}
			if (age < 0) jet(g, hit, u, clamp(u * 5));
			else splat(g, hit, age, out, hit.at === lastAt && (connected || hits.length <= 3));
		}

		// A short fan from the score tag echoes the last nozzle release.
		const snap = (progress - scoreAt) / .29;
		if (snap < 0 || snap >= 1) return;
		const dry = (1 - snap) ** 1.5;
		const spread = 42 + 24 * ease(snap);
		for (const side of [-1, 1]) {
			for (let i = 0; i < 3; i++) {
				const x = plate.x + side * (spread + i * 7);
				const y = plate.y + (i - 1) * (5 + snap * 13);
				g.moveTo(x - side * (8 - i), y + i - 2).lineTo(x, y)
					.stroke({ width: 4 - i * .65, color: i === 1 ? MINT : PINK, alpha: dry * .92, cap: 'round' });
			}
		}
	}
</script>

<Graphics label="sprayJet" {draw} />
{#each props.hits as hit}
	{@const age = (props.progress - hit.at) * props.periodMs}
	{@const duration = Math.min(330, props.periodMs * .53)}
	{#if age >= 0 && age < duration && impactFrames.length}
		{@const u = age / duration}
		{@const to = paintedPoint(hit, 1)}
		<BaseSprite label="spray:payline-impact"
			texture={impactFrames[Math.floor(u * impactFrames.length)]}
			anchor={.5} x={to.x} y={to.y - cell * .085}
			width={cell * 1.24} height={cell * .88}
			rotation={Math.atan2(hit.to.y - hit.from.y, hit.to.x - hit.from.x) * .55}
			tint={0xff77a3} alpha={.72 * (1 - u ** 2)}
		/>
	{/if}
{/each}
