<script lang="ts">
	/**
	 * The feature menu's pictures (VALKISS, 2026-12-22), drawn as vectors so the menu needs no painted art:
	 * spear = molten spears rising (1-3 by tier), shield = round shields (1-3 by tier, three overlap as a wall),
	 * wings = a pair of wings round a gem, sure = the wings with a tick, gate = two doors ajar with daylight between.
	 */
	type Kind = 'spear' | 'shield' | 'wings' | 'sure' | 'gate';
	const { kind, level = 1 }: { kind: Kind; level?: number } = $props();
	const spread = $derived(level === 1 ? [0] : level === 2 ? [-1, 1] : [-1, 0, 1]);
	const FEATHERS = [[64, -52, 15], [66, -34, 14], [60, -17, 13], [50, -2, 12], [38, 11, 11]].map(([x, y, w], i) =>
		`M10 ${14 - i * 2} C${x * .45} ${y - 4} ${x * .8} ${y - w * .6} ${x + 24 - i * 3} ${y - w} C${x + 18} ${y + w * .3} ${x * .7} ${y + w * 1.4} 10 ${24 - i} Z`);
</script>

<svg viewBox="-120 -70 240 140" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
	<defs>
		<radialGradient id="ve-{kind}" cy=".7"><stop offset="0" stop-color={kind === 'spear' ? '#c8421f' : kind === 'shield' ? '#a8772c' : '#b8571f'} stop-opacity=".8" /><stop offset="1" stop-color="#120d0c" stop-opacity="0" /></radialGradient>
		<linearGradient id="ve-gold" x2="1" y2="1"><stop offset="0" stop-color="#fff0c8" /><stop offset=".45" stop-color="#f2b544" /><stop offset="1" stop-color="#8f5a1c" /></linearGradient>
		<linearGradient id="ve-hot" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff3cf" /><stop offset=".5" stop-color="#ffb23c" /><stop offset="1" stop-color="#c8322b" /></linearGradient>
	</defs>
	<rect x="-400" y="-200" width="800" height="400" fill="#120d0c" />
	<ellipse cy="14" rx="118" ry="74" fill={`url(#ve-${kind})`} />
	{#if kind === 'spear'}
		{#each spread as s (s)}
			<g transform={`translate(${s * (level === 2 ? 26 : 44)} ${s === 0 ? -2 : 8}) rotate(${s * (level === 2 ? 11 : 17)})`}>
				<path d="M-3 -8 H3 V90 H-3 Z" fill="#5c3a22" stroke="#120d0c" stroke-width="2" />
				<path d="M-7 -14 H7 V-3 H-7 Z M-6 6 H6 V11 H-6 Z" fill="url(#ve-gold)" stroke="#120d0c" stroke-width="1.6" />
				<path d="M0 -66 C7 -48 15 -38 13 -28 L5 -14 H-5 L-13 -28 C-15 -38 -7 -48 0 -66 Z" fill="url(#ve-hot)" stroke="#120d0c" stroke-width="2.4" />
				<path d="M0 -56 V-18" stroke="#fff6dc" stroke-width="2" />
			</g>
		{/each}
	{:else if kind === 'shield'}
		{#each level === 3 ? [-1, 1, 0] : spread as s (s)}
			<g transform={`translate(${s * (level === 2 ? 38 : 58)} ${s === 0 && level === 3 ? 4 : 0})`}>
				<circle r="46" fill="#120d0c" /><circle r="43" fill="url(#ve-gold)" /><circle r="34" fill="#3a1c14" />
				{#each [0, 45, 90, 135] as a (a)}<path d="M0 -34 L5 -12 L0 0 L-5 -12 Z M0 34 L5 12 L0 0 L-5 12 Z" transform={`rotate(${a})`} fill={a % 90 ? '#8f5a1c' : '#d9a23c'} />{/each}
				{#each [22, 67, 112, 157, 202, 247, 292, 337] as a (a)}<circle cx={Math.cos(a * Math.PI / 180) * 38.5} cy={Math.sin(a * Math.PI / 180) * 38.5} r="2.4" fill="#5c3a16" />{/each}
				<circle r="12" fill="url(#ve-gold)" stroke="#120d0c" stroke-width="2.4" /><circle cx="-3" cy="-4" r="3.4" fill="#fff6dc" />
				<path d="M-31 -30 A43 43 0 0 1 8 -42" fill="none" stroke="#fff6dc" stroke-width="3" stroke-linecap="round" />
			</g>
		{/each}
	{:else if kind === 'wings' || kind === 'sure'}
		{#each [-1, 1] as m (m)}
			<g transform={`scale(${m} 1)`}>
				{#each FEATHERS as d (d)}
					<path {d} fill="url(#ve-gold)" stroke="#120d0c" stroke-width="2.4" />
				{/each}
			</g>
		{/each}
		<path d="M0 -24 L17 4 L0 46 L-17 4 Z" fill="url(#ve-hot)" stroke="#120d0c" stroke-width="3" />
		{#if kind === 'sure'}<path d="M-26 26 L-7 45 L31 3" fill="none" stroke="#120d0c" stroke-width="17" stroke-linejoin="round" /><path d="M-26 26 L-7 45 L31 3" fill="none" stroke="#fff3cf" stroke-width="9" stroke-linejoin="round" />{/if}
	{:else}
		<path d="M-20 -58 L20 -58 L42 70 L-42 70 Z" fill="#ffe7b0" /><path d="M-9 -58 H9 L17 70 H-17 Z" fill="#fffaf0" />
		{#each [-1, 1] as m (m)}
			<g transform={`scale(${m} 1)`}>
				<path d="M18 -52 L70 -64 V70 H18 Z" fill="#2b1f19" stroke="#0b0706" stroke-width="2.4" />
				<path d="M26 -44 L62 -52 V-6 H26 Z M26 4 H62 V64 H26 Z" fill="#1a1210" stroke="#8f6a2c" stroke-width="2" />
				<path d="M44 -42 L50 -28 L46 -24 V-12 H42 V-24 L38 -28 Z" fill="#c98a2c" /><path d="M19.5 -52 V70" stroke="#ffb23c" stroke-width="3.4" />
				<path d="M74 -70 H88 V70 H74 Z" fill="#33251f" stroke="#0b0706" stroke-width="2" />
			</g>
		{/each}
	{/if}
</svg>

<style>
	svg { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
</style>
