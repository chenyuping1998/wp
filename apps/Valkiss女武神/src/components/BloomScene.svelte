<script lang="ts">
	// VALKISS (2026-12-27): the terrace under the burning gate, VK-C plates. Everything that moves sits left or right of the
	// board (plate x < 465 or > 1210): the fire in both bowls, a banner on the left pillar, a bell, mist along the floor,
	// daylight that widens now and then, one feather at a time. Short events with long rests between them.
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import Cel from './Cel.svelte';
	import SceneBanner from './SceneBanner.svelte';
	import { getContext } from '../game/context';

	const props: { mode: 'base' | 'feature'; x: number; y: number; width: number; height: number; active: boolean } = $props();
	const context = getContext();
	const PW = 1672, PH = 941;
	const k = $derived(props.width / PW);
	const at = (x: number, y: number) => ({ x: x * k, y: (y * props.height) / PH });
	const freya = $derived(context.stateGame.hostess === 'freya');
	const scene = $derived(props.mode === 'base'
		? { key: 'bloomBgMain', fire: 0xff9a3c, light: 0xffd08a, cloud: 0xe8c9a4 }
		: freya ? { key: 'bloomBgFgFreya', fire: 0xffb84a, light: 0xffe9c0, cloud: 0xf3e2c6 } : { key: 'bloomBgFgSigrun', fire: 0xff5a24, light: 0xff9a4a, cloud: 0xe8a07a });

	let seconds = $state(0);
	let reduced = $state(false);
	onMount(() => {
		const preference = matchMedia('(prefers-reduced-motion: reduce)');
		const update = () => { reduced = preference.matches; };
		update();
		preference.addEventListener('change', update);
		let previous = performance.now();
		const clock = setInterval(() => {
			const now = performance.now();
			if (props.active && !reduced && !document.hidden) seconds += Math.min(now - previous, 80) / 1000;
			previous = now;
		}, 32);
		return () => {
			clearInterval(clock);
			preference.removeEventListener('change', update);
		};
	});
	// the two gold bowls painted on the plates: rim centre, size of the flame cel, offset into the loop
	const BOWLS = [{ x: 106, y: 516, w: 262, p: 0 }, { x: 1579, y: 531, w: 226, p: 7 }];
	const flicker = (p: number) => (reduced ? 0 : .05 * Math.sin(seconds * 6.3 + p) + .04 * Math.sin(seconds * 10.1 + p));
	// a few embers leave each bowl, one after another
	const EMBERS = Array.from({ length: 6 }, (_, i) => ({ side: i % 2, p: i * .93, s: Math.sin(i * 47.1) * .5 + .5 }));
	function drawEmbers(g: PixiGraphics) {
		g.clear();
		if (reduced) return;
		for (const e of EMBERS) {
			const t = ((seconds + e.p) % 5.5) / 3.2;
			if (t >= 1) continue;
			const b = BOWLS[e.side], p = at(b.x + (e.s - .5) * 60 + Math.sin(t * 5 + e.p) * 18, b.y - 110 - 260 * t);
			g.moveTo(p.x, p.y).lineTo(p.x + Math.cos(t * 5 + e.p) * 3 * k, p.y + 9 * k * (1 - t)).stroke({ color: t < .4 ? 0xffe3a1 : 0xf07a2c, width: (3 - 2 * t) * k, alpha: .85 * Math.sin(Math.PI * t), cap: 'round' });
		}
	}
	// mist creeping along the terrace, left and right of the board only
	const MIST = [{ key: 'vkCloudNear', x: 150, y: 860, w: 620, p: 0 }, { key: 'vkCloudFar', x: 330, y: 800, w: 520, p: 2 }, { key: 'vkCloudNear', x: 1530, y: 860, w: 620, p: 3.4 }, { key: 'vkCloudFar', x: 1350, y: 800, w: 520, p: 1.2 }] as const;
	// daylight through the gate: it opens a little wider for four seconds in every fourteen
	const day = $derived.by(() => { const t = (seconds % 14 - 8) / 4; return reduced || t < 0 || t > 1 ? 0 : Math.sin(Math.PI * t) ** 2; });
	// the banner catches a gust for four seconds out of ten
	const wind = $derived(reduced ? .2 : .2 + .8 * Math.max(0, Math.sin(Math.PI * Math.min(1, ((seconds + 7) % 10) / 4.4))));
	// the bell is pushed once every sixteen seconds and dies away
	const swing = $derived.by(() => { const t = (seconds + 4) % 16; return reduced ? 0 : .1 * Math.sin(t * 2.3) * Math.exp(-t * .5) * Math.min(1, t * 3); });
	// one feather on each side: it rocks down past the board in nine seconds, then the air is empty for a while
	const FEATHERS = [{ x: 330, side: 0, p: 0, every: 21 }, { x: 1300, side: 1, p: 11, every: 21 }];
	const feathers = $derived(reduced ? [] : FEATHERS.flatMap((f) => {
		const n = Math.floor((seconds + f.p) / f.every), t = ((seconds + f.p) % f.every) / 9;
		if (t >= 1) return [];
		const sway = Math.sin(t * 13 + f.p);
		return [{ key: `vkFeather${(n * 2 + f.side) % 6}` as 'vkFeather0', ...at(f.x + sway * 46, 60 + 690 * t + Math.abs(sway) * -14), r: sway * .5 + f.side, a: Math.min(1, t * 8, (1 - t) * 6) }];
	}));
</script>

<Container x={props.x} y={props.y}>
	<Sprite key={scene.key} width={props.width} height={props.height} />
	{#each [at(250, 940), at(1422, 940)] as p, i (i)}
		<Sprite key="vkFan" anchor={{ x: .5, y: 1 }} x={p.x} y={p.y} width={760 * k} height={860 * k} tint={scene.light} alpha={.04 + .12 * day} blendMode="add" />
	{/each}
	{#if scene.key !== 'bloomBgFgFreya'}
		{@const p = at(163, 66)}
		<SceneBanner x={p.x} y={p.y} width={118 * k} height={326 * k} time={seconds} {wind} />
	{/if}
	{#if scene.key !== 'bloomBgFgSigrun'}
		{@const p = at(376, -46)}
		<Sprite key="vkBell" anchor={{ x: .5, y: 0 }} x={p.x} y={p.y} width={104 * k} height={162 * k} rotation={swing} />
	{/if}
	{#each BOWLS as b (b.x)}
		{@const p = at(b.x, b.y)}
		<Sprite key="bloomGlow" anchor={.5} x={p.x} y={p.y - 90 * k} width={b.w * 2 * k} height={b.w * 1.8 * k} tint={scene.fire} alpha={.34 + flicker(b.p)} blendMode="add" />
		<Cel key2="vkFlame" frame={reduced ? 5 : Math.floor(seconds * 12 + b.p) % 16} x={p.x} y={p.y} width={b.w * k} height={b.w * 1.06 * k} anchor={{ x: .5, y: .938 }} />
	{/each}
	<Graphics draw={drawEmbers} />
	{#each MIST as c (c.x)}
		{@const p = at(c.x + (reduced ? 0 : 26 * Math.sin(seconds * .11 + c.p)), c.y)}
		<Sprite key={c.key} anchor={.5} x={p.x} y={p.y} width={c.w * k} height={c.w * .24 * k} tint={scene.cloud} alpha={.34} />
	{/each}
	{#each feathers as f, i (i)}
		<Sprite key={f.key} anchor={.5} x={f.x} y={f.y} width={44 * k} height={44 * k} rotation={f.r} alpha={f.a} />
	{/each}
</Container>
