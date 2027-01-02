<script lang="ts">
	import { Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateGame } from '../game/stateGame.svelte';

	const props: { name: string; phase: number; size: number } = $props();
	// what each symbol throws off in its win act: the winged helm sheds three feathers, the axe strikes chips off one side,
	// the horn blows a breath of dust, the cup throws a crown of gold drops, the gate and the Wild let embers climb
	type Act = 'feather' | 'chip' | 'breath' | 'drop' | 'ember';
	const ACT: Record<string, Act> = { H1: 'feather', H2: 'chip', H3: 'breath', H4: 'drop', S: 'ember', W: 'ember' };
	const act = $derived(ACT[props.name] ?? 'ember');
	const COUNT: Record<Act, number> = { feather: 3, chip: 9, breath: 4, drop: 11, ember: 10 };
	const seed = (i: number) => Math.sin(i * 57.3) * .5 + .5;
	const items = $derived.by(() => {
		const n = props.name.startsWith('L') ? 4 : COUNT[act], S = props.size;
		return Array.from({ length: n }, (_, i) => {
			const s = seed(i), life = act === 'feather' ? .72 : act === 'breath' ? .55 : .46;
			const t = (props.phase - .2 - (i % 4) * .03) / life;
			if (t <= 0 || t >= 1) return null;
			const out = 1 - (1 - t) ** 2, side = i % 2 ? 1 : -1;
			let x = 0, y = 0;
			if (act === 'feather') { x = (i - 1) * .34 + Math.sin(t * 7 + i * 2) * .1; y = -.42 + .74 * t; }
			else if (act === 'chip') { x = .12 + (.18 + .42 * s) * out; y = .06 - (.5 * s + .08) * t + .85 * t * t; }
			else if (act === 'breath') { x = .3 + .42 * out; y = -.16 - .1 * i * out; }
			else if (act === 'drop') { x = side * (.08 + .34 * s) * out; y = -.18 - (.62 + .3 * s) * t + 1.15 * t * t; }
			else { x = (s - .5) * .7 + Math.sin(t * 6 + i) * .03; y = .3 - (.5 + .4 * s) * t; }
			return { i, t, s, x: x * S, y: y * S };
		}).filter((p) => p !== null);
	});
	function draw(g: PixiGraphics) {
		g.clear();
		const S = props.size, freya = stateGame.hostess === 'freya';
		for (const p of items) {
			const a = Math.min(1, (1 - p.t) * 2);
			if (act === 'chip') { const q = S * (.014 + .018 * p.s), r = p.t * 9 + p.i; g.poly([p.x + Math.cos(r) * q * 2, p.y + Math.sin(r) * q * 2, p.x + Math.cos(r + 2.2) * q, p.y + Math.sin(r + 2.2) * q, p.x + Math.cos(r + 4) * q, p.y + Math.sin(r + 4) * q]).fill({ color: p.t < .3 ? 0xfff0c8 : 0xf0903a, alpha: a }); }
			else if (act === 'drop') { const q = S * (.013 + .012 * p.s); g.circle(p.x, p.y, q).fill({ color: 0xf2b544, alpha: a }); g.circle(p.x - q * .3, p.y - q * .3, q * .4).fill({ color: 0xfff3cf, alpha: a }); }
			else if (act === 'ember') g.moveTo(p.x, p.y + S * .03 * (1 - p.t)).lineTo(p.x + Math.cos(p.t * 6 + p.i) * 3, p.y).stroke({ color: p.t < .35 ? 0xfff0c8 : freya && props.name === 'W' ? 0xffd070 : 0xf0802c, width: S * .016 * (1 - p.t * .6), alpha: a, cap: 'round' });
		}
	}
</script>

{#if act === 'feather'}
	{#each items as p (p.i)}
		<Sprite key={`vkFeather${p.i}`} anchor={.5} x={p.x} y={p.y} width={props.size * .24} height={props.size * .24} rotation={Math.sin(p.t * 7 + p.i * 2) * .5} tint={0xfff0d4} alpha={Math.min(1, p.t * 8, (1 - p.t) * 3)} />
	{/each}
{:else if act === 'breath'}
	{#each items as p (p.i)}
		<Sprite key="vkCloud" anchor={.5} x={p.x} y={p.y} width={props.size * (.14 + .34 * p.t)} height={props.size * (.1 + .24 * p.t)} tint={0xe8cfa8} alpha={.55 * Math.sin(Math.PI * p.t)} />
	{/each}
{:else}
	<Graphics {draw} />
{/if}
