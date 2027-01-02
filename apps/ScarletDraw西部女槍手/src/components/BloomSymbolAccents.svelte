<script lang="ts">
	import { Graphics, Sprite } from 'pixi-svelte';
	import { stateGame } from '../game/stateGame.svelte';

	const props: { name: string; phase: number; size: number } = $props();
	const palette: Record<string, number> = {
		H1: 0xeaceff, H2: 0xff9cc8, H3: 0xadff72, H4: 0xff6997, S: 0xffd787,
		L1: 0xdf93c5, L2: 0xa9d897, L3: 0xff9891, L4: 0xa5b8ff, L5: 0xe8bd80,
	};
	const tint = $derived(props.name === 'W' ? (stateGame.hostess === 'delilah' ? 0xb9ff68 : 0xffa8dc) : palette[props.name]);
	const particles = $derived.by(() => {
		const name = props.name;
		const low = name.startsWith('L');
		const count = low ? 4 : 9;
		return Array.from({ length: count }, (_, i) => {
			const second = i >= (low ? 2 : 5);
			const start = second ? .48 : .17;
			const shift = name === 'H3' ? i * .021 : (i % 3) * .018;
			const t = (props.phase - start - shift) / (name === 'H2' ? .33 : .39);
			if (t <= 0 || t >= 1) return null;
			const eased = 1 - (1 - t) ** 2;
			const alpha = Math.min(1, t * 9) * (1 - t) ** .9;
			const angle = i * 2.39996;
			let x = Math.cos(angle) * (.37 + .24 * eased);
			let y = Math.sin(angle) * (.34 + .21 * eased);
			let r = .03;
			let shape: 'petal' | 'bubble' | 'mist' | 'spark' = 'spark';
			if (name === 'H1' || name === 'H4') {
				const bloom = name === 'H1';
				x = Math.cos(angle + t * .8) * ((bloom ? .12 : .16) + .57 * eased);
				y = -.19 + Math.sin(angle + t * .8) * (.14 + .36 * eased) + (bloom ? -.13 * t : .22 * t);
				r = .04 + (i % 3) * .012;
				shape = 'petal';
			} else if (name === 'H2') {
				const angle = -2.7 + i % 5 * .19;
				x = .10 + Math.cos(angle) * (.08 + .60 * eased);
				y = -.49 + Math.sin(angle) * (.025 + .24 * eased);
				r = .065 + .10 * t;
				shape = 'mist';
			} else if (name === 'H3') {
				x = (i % 5 - 2) * .105 + Math.sin(t * 6 + i) * .055;
				y = -.24 - .57 * eased;
				r = .039 + (i % 4) * .013;
				shape = 'bubble';
			} else if (low) {
				x = (i % 2 ? 1 : -1) * (.28 + .18 * eased);
				y = .23 - (second ? .22 : .14) * eased;
				r = .023;
			}
			return { i, x: x * props.size, y: y * props.size, r: r * props.size, a: alpha, shape, rotation: angle + t * 2.4 };
		}).filter((p) => p !== null);
	});
</script>

{#each particles as p (p.i)}
	{#if p.shape === 'mist' || p.shape === 'bubble'}
		<Sprite key={p.shape === 'mist' ? 'bloomMist' : 'bloomBubble1'} anchor={.5} x={p.x} y={p.y}
			width={p.r * (p.shape === 'mist' ? 3.2 : 2)} height={p.r * 2}
			{tint} alpha={p.a * .85} blendMode="add" />
	{:else}
		<Graphics x={p.x} y={p.y} rotation={p.rotation} draw={(g) => {
			g.clear();
			const r = p.r;
			if (p.shape === 'petal') {
				g.ellipse(0, 0, r, r * .42).fill({ color: tint, alpha: p.a * .81 });
				g.ellipse(-r * .24, -r * .11, r * .42, r * .14).fill({ color: 0xfff3df, alpha: p.a * .57 });
			} else {
				g.poly([0, -r * 1.8, r * .32, -r * .3, r, 0, r * .32, r * .3,
					0, r * 1.8, -r * .32, r * .3, -r, 0, -r * .32, -r * .3]).fill({ color: tint, alpha: p.a * .92 });
			}
		}} />
	{/if}
{/each}
