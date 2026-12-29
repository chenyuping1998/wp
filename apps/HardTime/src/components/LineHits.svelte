<script lang="ts" module>
	import type { Inmate } from '../game/stateGame.svelte';

	/** one winning cell being struck by the thing that runs along the line */
	export type LineHit = { id: string; who: Inmate; x: number; y: number; at: number; seed: number };
	export const HIT_MS = 260;
</script>

<script lang="ts">
	import { Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import { SYMBOL_SIZE } from '../game/constants';

	type Props = { hits: LineHit[]; now: number };
	const props: Props = $props();

	const TINT: Record<Inmate, number> = { prisoner: 0xff9a4a, digger: 0xf0dcae, bruiser: 0xf6e7c6 };
	const INK = 0x16120d;

	const live = $derived(
		props.hits.map((hit) => ({ ...hit, p: (props.now - hit.at) / HIT_MS })).filter(({ p }) => p >= 0 && p < 1),
	);

	// Quick strokes at the cell's edge, never over the middle: the symbol that
	// paid has to stay readable while it is struck.
	const drawStrokes = (g: PixiGraphics) => {
		g.clear();
		for (const hit of live) {
			const out = 1 - (1 - hit.p) ** 2.2;
			const fade = 1 - hit.p ** 1.6;
			const count = hit.who === 'bruiser' ? 8 : 9;
			for (let i = 0; i < count; i++) {
				const wobble = Math.sin(hit.seed * 7.3 + i * 2.7);
				const angle = ((i + wobble * 0.28) / count) * Math.PI * 2 + hit.seed;
				const cos = Math.cos(angle);
				const sin = Math.sin(angle);
				if (hit.who === 'prisoner') {
					// embers thrown off, falling a little
					const r = SYMBOL_SIZE * (0.2 + (0.36 + wobble * 0.08) * out);
					const y = hit.y + sin * r + SYMBOL_SIZE * 0.14 * hit.p * hit.p;
					g.circle(hit.x + cos * r, y, (3.6 + wobble * 1.4) * (1 - hit.p * 0.6));
					g.fill({ color: i % 3 === 0 ? 0xffd08a : 0xff7a2a, alpha: fade });
					continue;
				}
				const near = SYMBOL_SIZE * (0.3 + 0.17 * out + wobble * 0.02);
				const long = SYMBOL_SIZE * (hit.who === 'bruiser' ? 0.17 : 0.12) * (1 - hit.p * 0.75);
				const line = (width: number, color: number, alpha: number) => {
					g.moveTo(hit.x + cos * near, hit.y + sin * near);
					g.lineTo(hit.x + cos * (near + long), hit.y + sin * (near + long));
					g.stroke({ width, color, alpha, cap: 'round' });
				};
				const width = hit.who === 'bruiser' ? 6.5 : 3.6;
				line(width + 3.5, INK, fade * 0.75);
				line(width, TINT[hit.who], fade);
			}
		}
	};
</script>

{#each live as hit (hit.id)}
	<Sprite key="fxGlow" anchor={0.5} x={hit.x} y={hit.y} tint={TINT[hit.who]} blendMode="add"
		width={SYMBOL_SIZE * (1.0 + 0.5 * hit.p)} height={SYMBOL_SIZE * (1.0 + 0.5 * hit.p)} alpha={0.36 * (1 - hit.p) ** 1.5} />
	{#if hit.who === 'digger'}
		<!-- the glint of struck steel -->
		<Sprite key="fxStar" anchor={0.5} x={hit.x + SYMBOL_SIZE * 0.26} y={hit.y - SYMBOL_SIZE * 0.26} tint={0xfff0cc} blendMode="add"
			rotation={hit.p * 0.9} width={SYMBOL_SIZE * 0.62 * Math.sin(Math.PI * Math.min(1, hit.p * 1.25))}
			height={SYMBOL_SIZE * 0.62 * Math.sin(Math.PI * Math.min(1, hit.p * 1.25))} alpha={0.95 * (1 - hit.p)} />
	{/if}
{/each}
<Graphics draw={drawStrokes} />
