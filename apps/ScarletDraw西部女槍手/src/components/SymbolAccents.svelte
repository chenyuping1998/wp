<script lang="ts">
	// What a symbol's act knocks loose: each piece comes from the thing that moved, on the beat it moved
	// (beats: design/scarlet/build_symbols.py). Powder smoke and a spent case for the guns, brass chips off the badge,
	// street dust under the boot, splinters of paint for the letters. No sparkles, no rings.
	import { Graphics, Sprite } from 'pixi-svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import Cel from './Cel.svelte';

	const props: { name: string; phase: number; size: number } = $props();
	const S = $derived(props.size);
	const t = $derived(props.phase * 1.7); // seconds into the 1.7 s act
	const delilah = $derived(stateGame.hostess === 'delilah');

	type Smoke = { at: number; x: number; y: number; w: number; dx: number };
	const SMOKE: Record<string, Smoke[]> = {
		H1: [{ at: 0.34, x: -0.4, y: -0.34, w: 0.5, dx: -0.1 }, { at: 0.62, x: 0.4, y: -0.34, w: 0.5, dx: 0.1 }],
		W: [{ at: 0.4, x: -0.3, y: -0.36, w: 0.46, dx: -0.08 }, { at: 0.68, x: -0.26, y: -0.38, w: 0.5, dx: -0.1 }],
	};
	const DUST: Record<string, { at: number; x: number; y: number; w: number }[]> = {
		H3: [{ at: 0.86, x: 0, y: 0.4, w: 0.9 }],
		H4: [{ at: 0.34, x: -0.06, y: 0.44, w: 0.74 }, { at: 0.78, x: -0.06, y: 0.44, w: 0.98 }],
		L2: [{ at: 0.6, x: 0.16, y: 0.4, w: 0.6 }],
		L3: [{ at: 0.95, x: 0, y: 0.42, w: 0.7 }],
		L5: [{ at: 0.9, x: 0, y: 0.42, w: 0.6 }],
	};
	type Chip = { at: number; x: number; y: number; n: number; speed: number; color: number; size: number };
	const CHIPS: Record<string, Chip> = {
		H2: { at: 0.5, x: 0, y: -0.3, n: 7, speed: 0.95, color: 0xe9bd5f, size: 0.03 },
		S: { at: 0.8, x: 0, y: -0.02, n: 6, speed: 0.8, color: 0xf2cd7c, size: 0.026 },
		L1: { at: 0.5, x: 0, y: 0.36, n: 4, speed: 0.6, color: 0xc9612f, size: 0.026 },
		L2: { at: 0.6, x: 0.16, y: 0.3, n: 4, speed: 0.7, color: 0x9b5a2c, size: 0.026 },
		L3: { at: 0.5, x: 0.2, y: 0.1, n: 4, speed: 0.6, color: 0xd6a866, size: 0.024 },
		L4: { at: 0.45, x: 0, y: -0.34, n: 4, speed: 0.55, color: 0xb9a58c, size: 0.024 },
		L5: { at: 0.45, x: 0, y: -0.2, n: 4, speed: 0.6, color: 0xbd7b43, size: 0.024 },
	};
	const chips = $derived.by(() => {
		const c = CHIPS[props.name];
		if (!c) return [];
		return Array.from({ length: c.n }, (_, i) => {
			const a = t - c.at - (i % 3) * 0.03;
			if (a <= 0 || a > 0.75) return null;
			const dir = -Math.PI / 2 + ((i + 0.5) / c.n - 0.5) * 2.5;
			const v = c.speed * (0.75 + 0.5 * ((i * 0.618) % 1));
			return {
				i, color: c.color, r: c.size * S * (0.8 + 0.5 * ((i * 0.37) % 1)),
				x: (c.x + Math.cos(dir) * v * a) * S, y: (c.y + Math.sin(dir) * v * a + 1.9 * a * a) * S,
				rot: i * 2.1 + a * (i % 2 ? 11 : -9), alpha: Math.min(1, (0.75 - a) * 5),
			};
		}).filter((p) => p !== null);
	});
	// the spent cases tumble out of the revolvers
	const cases = $derived((SMOKE[props.name] ?? []).map((s, i) => {
		const a = t - s.at - 0.05;
		if (a <= 0 || a > 0.8) return null;
		const side = Math.sign(s.x) || 1;
		return { i, x: (s.x * 0.45 - side * 0.42 * a) * S, y: (-0.12 - 1.25 * a + 2.7 * a * a) * S, rot: a * 14 * side, alpha: Math.min(1, (0.8 - a) * 6) };
	}).filter((p) => p !== null));
</script>

{#each DUST[props.name] ?? [] as d (d.at)}
	<Cel key="sdDustLand" t={(t - d.at) / 0.62} anchor={{ x: 0.5, y: 0.86 }} x={d.x * S} y={d.y * S} width={d.w * S} height={d.w * S * 0.72} alpha={0.85} />
{/each}
{#each SMOKE[props.name] ?? [] as s (s.at)}
	{@const u = (t - s.at - 0.06) / 0.85}
	<Cel key="sdSmoke" t={u} x={(s.x + s.dx * u) * S} y={(s.y - 0.18 * u) * S} width={s.w * S} alpha={0.5} tint={props.name === 'W' && delilah ? 0xcfd6ea : 0xe8d9c6} />
{/each}
{#each cases as c (c.i)}
	<Sprite key="sdCasing" anchor={0.5} x={c.x} y={c.y} width={S * 0.055} height={S * 0.135} rotation={c.rot} alpha={c.alpha} />
{/each}
{#each chips as p (p.i)}
	<Graphics x={p.x} y={p.y} rotation={p.rot} alpha={p.alpha} draw={(g) => {
		g.clear();
		g.poly([-p.r, -p.r * 0.5, p.r * 0.9, -p.r * 0.65, p.r * 0.7, p.r * 0.55, -p.r * 0.75, p.r * 0.5]).fill({ color: p.color });
		g.poly([-p.r, -p.r * 0.5, p.r * 0.9, -p.r * 0.65, p.r * 0.2, -p.r * 0.1, -p.r * 0.7, 0]).fill({ color: 0xfff0cf, alpha: 0.5 });
	}} />
{/each}
