<script lang="ts">
	// HOT LAP (2026-12-26): the crew's garage under the flyover, HL-C plates. Everything that moves sits left or right
	// of the board (plate x < 465 or > 1210): hanging lamp, chequered flag, air hose, fan, drum fires, ground steam,
	// passing cars, wet floor reflections and sparks. Keep the centre quiet and the drivers unlit.
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import Cel from './Cel.svelte';
	import { garage, gust, spring } from '../game/garageMotion.svelte';
	import SceneFlag from './SceneFlag.svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';

	const props: { mode: 'base' | 'feature'; x: number; y: number; width: number; height: number; active: boolean } = $props();
	const context = getContext();
	const PW = 1672, PH = 941;
	const k = $derived(props.width / PW);
	const at = (x: number, y: number) => ({ x: x * k, y: (y * props.height) / PH });
	const jade = $derived(context.stateGame.hostess === 'jade');
	const scene = $derived(props.mode === 'base'
		? { key: 'bloomBgMain', steam: 0xd8c4ae }
		: jade ? { key: 'bloomBgFgJade', steam: 0xbfe0f4 } : { key: 'bloomBgFgRoxy', steam: 0xf0bfa4 });

	let seconds = $state(0);
	let reduced = $state(false);
	onMount(() => {
		const preference = matchMedia('(prefers-reduced-motion: reduce)');
		const update = () => { reduced = preference.matches; };
		update();
		preference.addEventListener('change', update);
		let previous = performance.now();
		let clock = 0;
		const tick = (now:number) => {
			if (props.active && !reduced && !document.hidden) seconds += Math.min(now - previous, 80) / 1000;
			previous = now;
			clock = requestAnimationFrame(tick);
		};
		clock = requestAnimationFrame(tick);
		return () => {
			cancelAnimationFrame(clock);
			preference.removeEventListener('change', update);
		};
	});
	type Light = { x: number; y: number; w: number; h: number; tint: number; phase: number; floor?: number };
	const WARM = 0xff9a3c, ICE = 0x74c8ff;
	const LIGHTS: Record<string, Light[]> = {
		bloomBgMain: [
			{ x: 392, y: 72, w: 300, h: 130, tint: WARM, phase: 0, floor: 600 },
			{ x: 1446, y: 202, w: 330, h: 120, tint: WARM, phase: 5.3 },
		],
		bloomBgFgRoxy: [{ x: 220, y: 158, w: 300, h: 110, tint: WARM, phase: 2 }],
		bloomBgFgJade: [
			{ x: 152, y: 157, w: 300, h: 130, tint: ICE, phase: 1.2, floor: 800 },
			{ x: 1530, y: 155, w: 300, h: 130, tint: ICE, phase: 6.4, floor: 760 },
		],
	};
	// steady, with one double dip every eleven seconds
	const lamp = (phase: number) => {
		const t = (seconds + phase) % 11;
		return t > 10.2 ? .45 + .55 * Math.abs(Math.cos((t - 10.2) * 7.8)) : 1;
	};
	// a slow sway that is still most of the time: one push, dying away, every `every` seconds
	const sway = (every: number, phase: number, freq: number) => {
		const t = (seconds + phase) % every;
		return Math.sin(t * freq) * Math.exp(-t * .55) * Math.min(1, t * 4);
	};
	// Keep the cloth moving between stronger gusts.
	const wind = $derived.by(() => {
		return .52 + .47 * Math.sin(seconds * .65) ** 2 + .84*gust(85);
	});
	const air = $derived(reduced ? 0 : gust(160));
	const launchAge = $derived(garage.time-garage.start);
	// Double flash, with a longer second beam reflected on the wet concrete.
	const beam = $derived.by(() => {
		const t = (seconds + 4.1) % 5.9;
		return Math.max(gust(), Math.exp(-(((t - .4) / .16) ** 2)) + Math.exp(-(((t - 1.06) / .34) ** 2)));
	});
	// Tail lights pass behind the chain link in base and along the flyover in free games.
	const ROAD: Record<string, [number, number][]> = {
		bloomBgMain: [[465, 459], [422, 462], [372, 465]],
		bloomBgFgRoxy: [[1205, 62], [1333, 125], [1470, 168]],
		bloomBgFgJade: [[1318, 14], [1387, 64], [1444, 140]],
	};
	function drawPass(g: PixiGraphics) {
		g.clear();
		const road = ROAD[scene.key], t = (seconds % 3.8) / (props.mode === 'base' ? .68 : 1.35);
		if (!road || reduced || t >= 1) return;
		const on = (u: number) => {
			const n = Math.min(1.999, Math.max(0, u) * 2), i = Math.floor(n), f = n - i;
			return at(road[i][0] + (road[i + 1][0] - road[i][0]) * f, road[i][1] + (road[i + 1][1] - road[i][1]) * f);
		};
		for (let i = 0; i < 6; i++) {
			const u = t - (5 - i) * .035;
			if (u < 0) continue;
			const p = on(u), q = on(Math.min(1, u + .035));
			g.moveTo(p.x, p.y).lineTo(q.x, q.y).stroke({ color: i > 4 ? 0xffa08a : 0xff2a1f, width: 3.4 * k, alpha: Math.sin(Math.PI * t) * (i + 1) / 7, cap: 'round' });
		}
	}
	const DRUMS = [{ x: 57, y: 384, w: 150, p: 0 }, { x: 1634, y: 396, w: 150, p: 7 }];
	const workshop = $derived(scene.key === 'bloomBgMain');
	const benchX = 1240;
	const grinding = $derived((seconds + 1) % 4.7);
	const arc = $derived(grinding < 1.35 ? Math.sin(Math.PI * grinding / 1.35) * (.64 + .36 * Math.sin(37 * seconds)) : 0);

	function drawSparks(g: PixiGraphics) {
		g.clear();
		if (reduced || scene.key === 'bloomBgFgJade') return;
		// Grinding sparks fall from the bench lip. Embers lift off the two fuel drums.
		const count = workshop ? 24 : 32;
		for (let i = 0; i < count; i++) {
			const age = workshop ? (grinding - (i * .293 % 1)) / .72 : (seconds * (.48 + i % 5 * .07) + i * .413) % 1;
			if (age <= 0 || age >= 1) continue;
			const d = DRUMS[i % 2];
			const point = (u: number) => workshop
				? at(benchX + (45 + Math.cos(i * 4) * 95) * u, 481 - (52 + i % 6 * 15) * u + 263 * u * u)
				: at(d.x + 31 * Math.cos(i) + 21 * Math.sin(6 * u + i) + 33 * u, d.y - 70 - 210 * u);
			const p = point(age), q = point(Math.max(0, age - (workshop ? .05 : .018)));
			g.moveTo(p.x, p.y).lineTo(q.x, q.y).stroke({
				width: (1.6 + i % 3 * .55) * k, color: i % 3 ? 0xff9635 : 0xffedaf,
				alpha: Math.sin(Math.PI * age) ** .55, cap: 'round',
			});
		}
	}
	const STEAM = [{ x: 150, y: 812, p: 0 }, { x: 330, y: 846, p: 3.1 }, { x: 1392, y: 840, p: 1.6 }, { x: 1550, y: 806, p: 4.4 }];
</script>

<Container x={props.x} y={props.y}>
	<Sprite key={scene.key} width={props.width} height={props.height} />
	{#each LIGHTS[scene.key] as l (l.x)}
		{@const p = at(l.x, l.y)}
		{@const on = reduced ? 1 : lamp(l.phase)}
		<Sprite key="bloomGlow" anchor={.5} x={p.x} y={p.y} width={l.w * k} height={l.h * k} tint={l.tint} alpha={.5 * on} blendMode="add" />
		{#if l.floor}
			{@const q = at(l.x + 90, l.floor)}
			<Sprite key="bloomGlow" anchor={.5} x={q.x} y={q.y} width={420 * k} height={120 * k} tint={l.tint} alpha={.18 * on} blendMode="add" />
		{/if}
	{/each}
	{#if scene.key === 'bloomBgMain'}
		{@const flag = at(286, 262)}
		{@const hose = at(1298, 176)}
		{@const fan = at(1262, 382)}
		{@const light = at(112, 606)}
		<SceneFlag x={flag.x} y={flag.y} width={168 * k} height={177 * k} time={seconds} wind={reduced ? .3 : wind} />
		<Sprite key="hlHose" anchor={{ x: .55, y: .01 }} x={hose.x} y={hose.y} width={74 * k} height={198 * k} rotation={reduced ? 0 : .17 * sway(5, 3, 2.6) + .036 * Math.sin(seconds * 2) - .155*spring(launchAge-190)} />
		<!-- the fan stands on the bench; its blades turn under the still grille -->
		<Sprite key="hlFanBlades" anchor={.5} x={fan.x + (148 - 150) / 300 * 104 * k} y={fan.y + 134.3 / 300 * 104 * k} width={245 / 300 * 104 * k} height={245 / 300 * 104 * k} rotation={reduced ? 0 : (seconds * 7) % (Math.PI * 2)} />
		<Sprite key="hlFan" anchor={{ x: .5, y: 0 }} x={fan.x} y={fan.y} width={104 * k} height={104 * k} />
		{#if beam > .01 && !reduced}
			<Sprite key="hlLightTrail" anchor={{x:.78,y:.5}} x={light.x+147*k} y={light.y-8*k}
				width={(295+190*beam)*k} height={45*k} rotation={-.14} tint={0xffdb98} alpha={.74*beam} blendMode="add"/>
			<Sprite key="bloomGlow" anchor={.5} x={light.x} y={light.y} width={475 * k} height={234 * k} tint={0xffe0a0} alpha={.94 * beam} blendMode="add" />
			<Sprite key="bloomGlow" anchor={.5} x={light.x} y={light.y + 238 * k} width={490 * k} height={99 * k} rotation={-.14} tint={0xffb553} alpha={.54 * beam} blendMode="add" />
		{/if}
	{:else if scene.key === 'bloomBgFgRoxy'}
		{#each DRUMS as d (d.x)}
			{@const p = at(d.x, d.y)}
			<Cel key2="hlFlame" frame={reduced ? 3 : Math.floor(seconds * 13 + d.p) % 16} x={p.x} y={p.y} width={d.w * k} height={d.w * (1.2+.32*air) * k} rotation={air*.14} anchor={{ x: .5, y: .955 }} />
			<Sprite key="bloomGlow" anchor={.5} x={p.x} y={p.y - 60 * k} width={360 * k} height={320 * k} tint={0xff7a24} alpha={.3 + (reduced ? 0 : .05 * Math.sin(seconds * 6.3 + d.p) + .04 * Math.sin(seconds * 10.1 + d.p))} blendMode="add" />
		{/each}
	{/if}
	{#if scene.key !== 'bloomBgFgJade'}
		{@const p = at(scene.key === 'bloomBgMain' ? 86 : 330, -14)}
		{@const a = reduced ? 0 : .115 * sway(6, 2, 1.7) + .042 * Math.sin(1.85 * seconds) - .12*spring(launchAge-75)}
		<Sprite key="hlLamp" anchor={{ x: .5, y: 0 }} x={p.x} y={p.y} width={118 * k} height={228 * k} rotation={a} />
		<Sprite key="bloomGlow" anchor={.5} x={p.x - Math.sin(a) * 185 * k} y={p.y + 185 * k} width={230 * k} height={200 * k} tint={WARM} alpha={.5} blendMode="add" />
	{/if}
	<Graphics draw={drawPass} />
	<Graphics draw={drawSparks} />
	{#if !reduced}
		{#if workshop && arc > 0}
			{@const bench = at(benchX, 481)}
			<Sprite key="bloomGlow" x={bench.x} y={bench.y} anchor={.5} width={190*k} height={125*k} tint={0xffdc94} alpha={arc} blendMode="add" />
			<Sprite key="bloomGlow" x={bench.x} y={bench.y+282*k} anchor={.5} width={336*k} height={72*k} tint={WARM} alpha={.45*arc} blendMode="add" />
		{/if}
		{#each [-1, 1] as side}
			{@const u = ((seconds + (side > 0 ? 2.2 : 0)) % 4.8) / 4.8}
			{@const mist = at(PW/2 + side * (792 - 213*u), 762 - 203*u)}
			<Sprite key="hlSteam" anchor={.5} x={mist.x} y={mist.y} width={(260+330*u)*k} height={(85+168*u)*k}
				rotation={side*.35} tint={scene.steam} alpha={(scene.key === 'bloomBgFgJade' ? .64 : .39) * Math.sin(Math.PI*u)} />
			{@const floor = at(PW/2 + side * (777 - 299*u), 790 + side*57*u)}
			<Sprite key="bloomGlow" anchor={.5} x={floor.x} y={floor.y} width={322*k} height={87*k}
				rotation={-.24*side} tint={scene.key === 'bloomBgFgRoxy' ? WARM : ICE} alpha={.33*Math.sin(Math.PI*u)**2} blendMode="add" />
		{/each}
		{#each STEAM as s (s.x)}
			{@const t = ((seconds + s.p) % 5.6) / 5.6}
			{@const p = at(s.x + (s.x < PW/2 ? 1 : -1) * (120*t+68*air), s.y - 128*t-38*air)}
			<Sprite key="hlSteam" anchor={.5} x={p.x} y={p.y} width={(300 + 160 * t) * k} height={(40 + 62 * t) * k}
				tint={scene.steam} alpha={.52 * Math.sin(Math.PI * t)} />
		{/each}
	{/if}
</Container>
