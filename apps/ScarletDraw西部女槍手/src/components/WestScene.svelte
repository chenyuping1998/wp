<script lang="ts">
	// SCARLET DRAW's town (2027-01-01): one painted plate per mode with its own parts moving in front of it, all kept to
	// the two sides the board leaves open. One clock; each part moves for its own reason and most of them mostly rest:
	// the windmill turns slowly, the saloon doors are pushed once in a while, lanterns hang still until a gust, a
	// tumbleweed crosses every quarter of a minute, dust runs low along the street. When something
	// comes down hard (game/recoil.svelte.ts shocks) everything that hangs is knocked and swings itself quiet, the flames
	// duck, and the heaviest blows shake dust off the eaves.
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { shocks } from '../game/recoil.svelte';
	import { stage } from '../game/stage.svelte';
	import { musicClock } from '../game/musicClock';
	import Cel from './Cel.svelte';

	const props: { mode: 'base' | 'feature'; x: number; y: number; width: number; height: number; active: boolean } = $props();
	const context = getContext();
	const PW = 1672;
	const k = $derived(props.width / PW);

	type Hung = { x: number; y: number; h: number; phase: number };
	type Scene = {
		key: string;
		lanterns: Hung[];
		hitch?: { x: number; w: number; flip?: boolean };
		windmill?: boolean;
		doors?: boolean;
		banner?: boolean;
		sign?: Hung;
		beam?: { x: number; y: number; h: number };
		weedEvery: number;
		night?: boolean;
	};
	const MAIN: Scene = {
		key: 'sdBgMain', windmill: true, doors: true, banner: true, weedEvery: 17,
		lanterns: [{ x: 190, y: 402, h: 130, phase: 0 }, { x: 408, y: 402, h: 120, phase: 2.1 }],
		hitch: { x: 110, w: 360 },
	};
	const SCARLETT: Scene = {
		key: 'sdBgFgScarlett', weedEvery: 9,
		lanterns: [{ x: 330, y: 520, h: 110, phase: 0.8 }, { x: 1560, y: 500, h: 110, phase: 2.9 }],
		hitch: { x: 1590, w: 330, flip: true },
		sign: { x: 200, y: 470, h: 152, phase: 0.3 },
		beam: { x: 300, y: 150, h: 700 },
	};
	const DELILAH: Scene = {
		key: 'sdBgFgDelilah', night: true, weedEvery: 13,
		lanterns: [{ x: 240, y: 405, h: 130, phase: 0.4 }, { x: 1480, y: 390, h: 120, phase: 1.9 }],
		hitch: { x: 130, w: 360 },
	};
	const scene = $derived(props.mode === 'base' ? MAIN : context.stateGame.hostess === 'delilah' ? DELILAH : SCARLETT);
	const part = $derived(scene.night ? 0x8fa0d8 : 0xffffff);

	let s = $state(0);
	let ms = $state(0);
	// the flames keep the music's time, just enough to feel: the first beat of a bar most, then the third
	let pulse = $state(0);
	/** beats into the music, null without it */
	let beatAt = $state<number | null>(null);
	let reduced = $state(false);
	onMount(() => {
		const preference = matchMedia('(prefers-reduced-motion: reduce)');
		const update = () => { reduced = preference.matches; };
		update();
		preference.addEventListener('change', update);
		let previous = performance.now();
		const clock = setInterval(() => {
			const now = performance.now();
			if (props.active && !reduced && !document.hidden) s += Math.min(now - previous, 80) / 1000;
			previous = now;
			const beats = props.active && !reduced ? musicClock.beatsAt(now) : null;
			if (beats !== null && beats > 0) pulse = [1, 0.3, 0.65, 0.3][Math.floor(beats) % 4] * Math.exp(-(beats % 1) * 2.6);
			else if (pulse) pulse = 0;
			if (beats !== beatAt) beatAt = beats;
			if (shocks.length && now - shocks[shocks.length - 1].at < 4200 && props.active && !reduced) ms = now;
		}, 32);
		return () => {
			clearInterval(clock);
			preference.removeEventListener('change', update);
		};
	});

	/** wind: calm most of the time, a gust every eleven seconds that swells and dies away */
	const gustAt = (at: number) => {
		const u = ((at % 11) + 11) % 11;
		return u < 4.6 ? Math.sin(Math.PI * u / 4.6) ** 2 : 0;
	};
	/** the last blows as a swing: -1..1, each thing a little later than the one before */
	const knocked = (phase: number, speed: number) => {
		let sum = 0;
		for (const k of shocks) {
			const t = (ms - k.at) / 1000 - 0.03 * phase;
			if (t > 0 && t < 4) sum += (k.power / 12) * Math.sin(t * speed * 3.1) * Math.exp(-t * 1.25);
		}
		return Math.max(-1, Math.min(1, sum));
	};
	const sway = (phase: number, amp: number, speed = 2.1) =>
		Math.sin(s * speed + phase) * amp * (0.16 + gustAt(s - phase * 0.12)) + amp * 1.1 * knocked(phase, speed);
	const ducked = $derived(Math.max(0, ...shocks.map((k) => { const t = ms - k.at; return t > 0 && t < 700 ? (k.power / 12) * (1 - t / 700) : 0; })));
	const eaves = $derived(shocks.filter((k) => k.power >= 7 && ms > k.at && ms - k.at < 1700).slice(-1).map((k) => (ms - k.at) / 1700)[0] ?? -1);

	// someone leaves the saloon about every twelve seconds: the doors are pushed out and swing themselves quiet
	const push = $derived.by(() => {
		const u = (s + 7) % 12.5;
		if (u > 4.4 || reduced) return 0;
		return u < 0.35 ? Math.sin(Math.PI / 2 * u / 0.35) : Math.cos((u - 0.35) * 5.2) * Math.exp(-(u - 0.35) * 1.15);
	});
	const DOOR = { l: { y: 495, w: 71.25, h: 213 }, r: { y: 499, w: 66.25, h: 204.5 } };
	const doorScale = (lag: number) => Math.cos(1.15 * push * lag + 0.5 * knocked(lag, 2.4));

	// the tumbleweed: rolls right to left, hopping as it goes
	const weed = $derived.by(() => {
		const u = (s + 4) % scene.weedEvery;
		const t = u / 6.4;
		if (t >= 1 || reduced) return null;
		// it comes down on the beat, every second landing the lighter one
		const hop = beatAt === null ? Math.abs(Math.sin(t * Math.PI * 7)) * (1 - 0.35 * Math.sin(t * 9))
			: Math.abs(Math.sin(Math.PI * beatAt)) * (Math.floor(beatAt) % 2 ? 0.55 : 1);
		return { x: PW + 110 - t * (PW + 220), y: 902 - 46 * hop, r: -t * 34, flat: 1 - 0.08 * (1 - Math.min(1, hop * 4)), hop };
	});
	// while something is being waited for the town goes dark and its lanterns burn up
	const flicker = (phase: number) => 0.8 + 0.2 * pulse + stage.dim * (0.35 + 0.4 * pulse) - 0.35 * ducked + 0.1 * Math.sin(s * 7.1 + phase) + 0.06 * Math.sin(s * 12.7 + phase * 3);
	const flameFrame = (phase: number) => Math.floor(s * 11 + phase * 5) % 16;
</script>

<Container x={props.x} y={props.y} scale={k}>
	<Sprite key={scene.key} width={PW} height={941} />

	{#if scene.beam}
		<!-- the low sun between the buildings; it only breathes -->
		<Sprite key="sdSunbeam" x={scene.beam.x} y={scene.beam.y} anchor={{ x: 0.2, y: 0 }} width={scene.beam.h * 0.676} height={scene.beam.h}
			blendMode="add" alpha={0.17 + (reduced ? 0 : 0.05 * Math.sin(s * 0.5))} />
	{/if}

	{#if scene.windmill}
		<Sprite key="sdWindmillTail" anchor={{ x: 0, y: 0.5 }} x={1392} y={62} width={200} height={84} rotation={sway(0.4, 0.05, 0.9)} />
		<Sprite key="sdWindmill" anchor={0.5} x={1388} y={62} width={300} height={300} rotation={s * 0.33 + 0.35 * gustAt(s)} />
	{/if}

	{#if scene.banner}
		<Container x={300} y={222} rotation={0.122 + sway(0.9, 0.012, 1.4)}>
			<Sprite key="sdBanner" anchor={{ x: 0.5, y: 0.1 }} width={330} height={179 * (1 + sway(0.2, 0.05, 2.6))} />
		</Container>
	{/if}

	{#if scene.doors}
		<!-- the lamplit room, then the two leaves, each on its own side of the doorway (design/scarlet/build_saloon.py) -->
		<Sprite key="sdDoorRoom" x={226} y={462} width={152} height={282} />
		<Sprite key="bloomGlow" anchor={0.5} x={301} y={590} width={200} height={300} tint={0xffa04d} blendMode="add" alpha={0.2 + 0.06 * pulse + 0.3 * Math.min(1, Math.abs(push))} />
		<Sprite key="sdDoorL" x={230.5} y={DOOR.l.y} width={DOOR.l.w * doorScale(1)} height={DOOR.l.h} />
		<Sprite key="sdDoorR" anchor={{ x: 1, y: 0 }} x={369.5} y={DOOR.r.y} width={DOOR.r.w * doorScale(0.8)} height={DOOR.r.h} />
	{/if}

	{#if scene.sign}
		{@const g = scene.sign}
		<Sprite key="sdSign" anchor={{ x: 0.5, y: 0.02 }} x={g.x} y={g.y} width={190} height={g.h} tint={part} rotation={sway(g.phase, 0.1, 1.7)} />
	{/if}

	<Container label="town goes dark">
		{#if stage.dim > 0.004}
			<Graphics alpha={0.64 * stage.dim} draw={(g) => g.clear().rect(-200, -200, PW + 400, 1341).fill({ color: scene.night ? 0x04060f : 0x160406 })} />
		{/if}
	</Container>

	{#each scene.lanterns as l (l.x)}
		{@const light = flicker(l.phase)}
		<Container x={l.x} y={l.y} rotation={sway(l.phase, 0.13)}>
			<Sprite key="bloomGlow" anchor={0.5} y={l.h * 0.64} width={l.h * 2.5} height={l.h * 2.3} tint={0xff9a3d} blendMode="add"
				alpha={(scene.night ? 0.5 : 0.3) * light} />
			<Sprite key="sdLantern" anchor={{ x: 0.5, y: 0 }} width={l.h * 222 / 520} height={l.h} />
			<Cel key="sdFlame" frame={reduced ? 4 : flameFrame(l.phase)} anchor={{ x: 0.5, y: 1 }} x={-l.h * 0.004} y={l.h * 0.735}
				width={l.h * 0.15} height={l.h * 0.2 * (1 - 0.35 * ducked)} blendMode="add" alpha={0.95} />
			<Sprite key="bloomGlow" anchor={0.5} y={l.h * 0.66} width={l.h * 0.5} height={l.h * 0.56} tint={0xffd79a} blendMode="add" alpha={0.5 * light} />
		</Container>
	{/each}

	{#if eaves >= 0}
		{#each scene.lanterns as l, i (l.x)}
			<Cel key="sdSmoke" t={eaves * 1.1 - 0.06 * i} x={l.x + 46} y={l.y - 20 + 150 * eaves} width={230 + 90 * eaves} height={150 + 120 * eaves} tint={scene.night ? 0x9aa0c0 : 0xe2c39a} alpha={0.5 * (1 - eaves)} flip={i === 1} />
		{/each}
	{/if}

	<!-- dust running low along the street -->
	{#each [0, 1, 2] as n (n)}
		{@const u = reduced ? 0.3 + n * 0.3 : ((s * (0.021 + n * 0.006) + n * 0.37) % 1)}
		<Sprite key="sdDust" anchor={0.5} x={PW * (1.25 - 1.5 * u)} y={868 + n * 27} width={760 - n * 90} height={92 - n * 12} tint={part}
			alpha={Math.sin(Math.PI * u) * (0.34 + 0.3 * gustAt(s))} />
	{/each}

	{#if weed}
		<Sprite key="bloomGlow" anchor={0.5} x={weed.x + 6} y={934} width={120} height={24} tint={0x1a0d0a} alpha={0.5 - 0.25 * weed.hop} />
		<Container x={weed.x} y={weed.y} scale={{ x: 2 - weed.flat, y: weed.flat }}>
			<Sprite key="sdTumbleweed" anchor={0.5} width={98} height={98} rotation={weed.r} tint={part} />
		</Container>
		{#if weed.hop < 0.28}
			<Cel key="sdDustLand" frame={Math.min(9, 3 + Math.floor((0.28 - weed.hop) * 20))} anchor={{ x: 0.5, y: 0.86 }} x={weed.x + 26} y={936} width={110} height={74} tint={part} alpha={0.5} />
		{/if}
	{/if}

	{#if scene.hitch}
		{@const p = scene.hitch}
		<Container x={p.x} y={941} scale={{ x: p.flip ? -1 : 1, y: 1 }}>
			<Sprite key="sdHitch" anchor={{ x: 0.5, y: 1 }} width={p.w} height={p.w * 415 / 620} tint={part} />
		</Container>
	{/if}
</Container>
