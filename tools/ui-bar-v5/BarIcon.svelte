<script lang="ts">
	import { BUY_ICON } from '../../game/buyIcon';
	/**
	 * The v5 bet bar's controls as small inline SVGs, for the rules page's
	 * controls guide — so what the player reads matches what is on the bar
	 * (GlassBar.svelte draws the same shapes on the canvas; the geometry below is
	 * a copy of its crescent / bolt maths).
	 */
	type Kind = 'buy' | 'menu' | 'bet' | 'spin' | 'auto' | 'turbo';
	const { kind }: { kind: Kind } = $props();

	const EDGE = '#ffffffb8';
	const GLASS = '#0b1016';
	const CUT = '#11161c';

	// one refresh arrow: hairline tail thickening to a broad head (MummyBar crescent)
	const crescent = (r: number, a0: number, a1: number, wMax: number) => {
		const N = 28;
		const outer: string[] = [];
		const inner: string[] = [];
		for (let i = 0; i <= N; i++) {
			const k = i / N;
			const a = a0 + (a1 - a0) * k;
			const w = wMax * (0.07 + 0.93 * Math.pow(k, 0.6));
			outer.push(`${(Math.cos(a) * (r + w / 2)).toFixed(2)},${(Math.sin(a) * (r + w / 2)).toFixed(2)}`);
			inner.unshift(`${(Math.cos(a) * (r - w / 2)).toFixed(2)},${(Math.sin(a) * (r - w / 2)).toFixed(2)}`);
		}
		const span = wMax * 0.92;
		const tipA = a1 - (wMax * 1.45) / r;
		const head = [
			`${(Math.cos(a1) * (r + span)).toFixed(2)},${(Math.sin(a1) * (r + span)).toFixed(2)}`,
			`${(Math.cos(a1) * (r - span)).toFixed(2)},${(Math.sin(a1) * (r - span)).toFixed(2)}`,
			`${(Math.cos(tipA) * r).toFixed(2)},${(Math.sin(tipA) * r).toFixed(2)}`,
		];
		return [[...outer, ...inner].join(' '), head.join(' ')];
	};
	const refresh = (r: number) => [
		...crescent(r, -Math.PI * 0.1, -Math.PI * 0.8, r * 0.42),
		...crescent(r, Math.PI * 0.9, Math.PI * 0.2, r * 0.42),
	];
	const MENU_BARS = [-18, 0, 18];
	const bigArrows = refresh(27);
	const smallArrows = refresh(24);
	const BOLT = [0.12, -1, 0.62, -1, 0.22, -0.18, 0.58, -0.18, -0.32, 1, -0.06, 0.14, -0.44, 0.14];
	const bolt = Array.from({ length: BOLT.length / 2 }, (_, i) => `${BOLT[i * 2] * 26},${BOLT[i * 2 + 1] * 26}`).join(' ');
</script>

<svg viewBox="-50 -50 100 100" aria-hidden="true" class="bar-icon">
	<rect x="-46" y="-46" width="92" height="92" rx="22" fill={GLASS} stroke={EDGE} stroke-width="3" />
	{#if kind === 'buy'}
		<!-- the theme glyph (game/buyIcon.ts): white, its cut-outs dark -->
		<g transform="scale(0.62)">
			{#each BUY_ICON as sh, i (i)}
				{@const c = sh.fill === 'ink' ? '#fff' : CUT}
				{#if 'c' in sh}
					<circle cx={sh.c[0]} cy={sh.c[1]} r={sh.c[2]} fill={c} />
				{:else if 's' in sh}
					<path d={sh.s} fill="none" stroke={c} stroke-width={sh.w} stroke-linecap="round" stroke-linejoin="round" />
				{:else}
					<path d={sh.d} fill={c} />
				{/if}
			{/each}
		</g>
	{:else if kind === 'menu'}
		{#each MENU_BARS as y (y)}
			<rect x="-24" y={y - 4} width="48" height="8" rx="4" fill="#fff" />
		{/each}
	{:else if kind === 'bet'}
		<path d="M-30 0 H-8 M8 0 H30 M19 -11 V11" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" />
	{:else if kind === 'spin'}
		{#each bigArrows as pts, i (i)}<polygon points={pts} fill="#fff" />{/each}
	{:else if kind === 'auto'}
		{#each smallArrows as pts, i (i)}<polygon points={pts} fill="#fff" />{/each}
		<polygon points="-6,-10 10,0 -6,10" fill="#fff" />
	{:else}
		<polygon points={bolt} fill="#fff" />
	{/if}
</svg>

<style>
	.bar-icon {
		width: 100%;
		height: 100%;
		display: block;
	}
</style>
