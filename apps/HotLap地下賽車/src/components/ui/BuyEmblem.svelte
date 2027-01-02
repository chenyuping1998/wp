<script lang="ts">
	/**
	 * The feature menu's pictures (HOT LAP, 2026-12-22), drawn as vectors so the menu needs no painted art:
	 * burn = tyre tracks on fire (1-3 pairs by tier), nitro = bottles (1-3 by tier), driver = a rev counter,
	 * sure = the counter in the red with a tick, green = the start gantry on green.
	 */
	type Kind = 'burn' | 'nitro' | 'driver' | 'sure' | 'green';
	const { kind, level = 1 }: { kind: Kind; level?: number } = $props();
	const spread = $derived(level === 1 ? [0] : level === 2 ? [-34, 34] : [-58, 0, 58]);
	const TICKS = Array.from({ length: 21 }, (_, i) => {
		const a = Math.PI * (.85 + 1.3 * (i / 20));
		return { x1: Math.cos(a) * 50, y1: Math.sin(a) * 50, x2: Math.cos(a) * (i % 5 ? 43 : 38), y2: Math.sin(a) * (i % 5 ? 43 : 38), hot: i > 15 };
	});
</script>

<svg viewBox="-120 -70 240 140" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
	<defs>
		<radialGradient id="be-{kind}"><stop offset="0" stop-color={kind === 'nitro' ? '#2f7fc4' : kind === 'green' ? '#1f8a4a' : '#b5400f'} stop-opacity=".75" /><stop offset="1" stop-color="#15171b" stop-opacity="0" /></radialGradient>
		<linearGradient id="be-b" x2="1" y2="0"><stop offset="0" stop-color="#123a63" /><stop offset=".3" stop-color="#d9f0ff" /><stop offset=".55" stop-color="#2f7fc4" /><stop offset="1" stop-color="#0f2d4d" /></linearGradient>
	</defs>
	<rect x="-400" y="-200" width="800" height="400" fill="#15171b" />
	<g stroke="#2a2f36" stroke-width="7">{#each [-150, -90, -30, 30, 90, 150] as x (x)}<path d={`M${x} 70 l46 -140`} />{/each}</g>
	<ellipse rx="112" ry="68" fill={`url(#be-${kind})`} />
	{#if kind === 'burn'}
		<!-- twin tracks running away to the horizon, lit from their edges, short flames along the outside -->
		{#each spread as x (x)}
			{#each [-1, 1] as s (s)}
				{@const a = x + s * 17}
				{@const b = x * .5 + s * 6}
				<path d={`M${a - 8} 72 L${b - 2.5} -50 L${b + 2.5} -50 L${a + 8} 72 Z`} fill="#070707" stroke="#ff6a14" stroke-width="1.6" />
				{#each [0, 1, 2, 3, 4, 5, 6] as n (n)}
					{@const u = 1 - (1 - n / 7) ** 1.7}
					<path d={`M${a + (b - a) * u - 7 * (1 - u * .75)} ${66 - 116 * u} l${14 * (1 - u * .75)} ${-5 * (1 - u * .7)}`} stroke="#ff9a3d" stroke-opacity=".5" stroke-width={2.4 * (1 - u * .6)} />
				{/each}
				{#each [0, 1, 2, 3, 4] as n (n)}
					{@const u = .04 + n * .17}
					{@const q = 1 - u * .72}
					{@const fx = a + (b - a) * u + s * 9 * q}
					{@const fy = 64 - 114 * u}
					<path d={`M${fx - 6 * q} ${fy} C${fx - 6 * q} ${fy - 13 * q} ${fx + s * 2 * q} ${fy - 17 * q} ${fx + s * 7 * q} ${fy - 31 * q} C${fx + s * 11 * q} ${fy - 15 * q} ${fx + 8 * q} ${fy - 6 * q} ${fx + 5 * q} ${fy} Z`} fill="#ff6a14" />
					<path d={`M${fx - 3 * q} ${fy} C${fx - 3 * q} ${fy - 7 * q} ${fx + s * 1.5 * q} ${fy - 9 * q} ${fx + s * 4 * q} ${fy - 17 * q} C${fx + s * 6 * q} ${fy - 8 * q} ${fx + 4 * q} ${fy - 3 * q} ${fx + 2.5 * q} ${fy} Z`} fill="#ffd27a" />
				{/each}
			{/each}
		{/each}
	{:else if kind === 'nitro'}
		{#each spread as x, i (x)}
			<g transform={`translate(${x} ${level === 3 && i === 1 ? -6 : 4}) rotate(${level === 1 ? 14 : (i - (level - 1) / 2) * 13})`}>
				<path d="M-20 -24 Q-20 -40 -7 -42 H7 Q20 -40 20 -24 V44 Q20 52 12 52 H-12 Q-20 52 -20 44 Z" fill="url(#be-b)" stroke="#07131f" stroke-width="2.5" />
				<rect x="-19" y="-12" width="38" height="5" fill="#ff7a1a" /><rect x="-19" y="32" width="38" height="8" fill="#ff7a1a" />
				<rect x="-11" y="-54" width="22" height="9" rx="3" fill="#c3cad1" stroke="#07131f" stroke-width="2.5" /><rect x="-6" y="-46" width="12" height="6" fill="#8b949c" />
			</g>
		{/each}
	{:else if kind === 'driver' || kind === 'sure'}
		<circle r="58" fill="#0f1114" stroke="#aab2ba" stroke-width="5" />
		{#each TICKS as k, i (i)}<path d={`M${k.x1} ${k.y1} L${k.x2} ${k.y2}`} stroke={k.hot ? '#ff3a26' : '#e8ecef'} stroke-width={i % 5 ? 2 : 4} />{/each}
		<path d="M0 7 L46 -12 L0 -7 Z" transform={kind === 'sure' ? 'rotate(34)' : 'rotate(-62)'} fill="#ff5a14" /><circle r="8" fill="#d5dbe0" />
		{#if kind === 'sure'}<path d="M-20 27 L-7 39 L20 15" fill="none" stroke="#ffcf4a" stroke-width="9" stroke-linecap="square" />{/if}
	{:else}
		<rect x="-84" y="-36" width="168" height="62" rx="7" fill="#0f1114" stroke="#aab2ba" stroke-width="4" /><path d="M-52 26 V74 M52 26 V74" stroke="#6d747d" stroke-width="9" />
		{#each [-52, 0, 52] as x (x)}<circle cx={x} cy="-5" r="20" fill="#35d06c" /><circle cx={x - 5} cy="-11" r="6" fill="#dfffe9" />{/each}
	{/if}
</svg>

<style>
	svg { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
</style>
