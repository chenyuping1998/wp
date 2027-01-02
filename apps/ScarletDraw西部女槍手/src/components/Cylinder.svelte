<script lang="ts">
	// The six-shooter of the free spins: one cartridge per collected poster, and a full cylinder raises the multiplier the
	// next collect uses (bookEventHandlerMap loadCylinder moves it, this only draws it). Each cartridge slides into the
	// chamber at the top and the cylinder clicks one place on; a new level throws out the spent shells, spins it twice round
	// inside a ring of powder fire and stamps the new figure on it. Then it stands still.
	import { onDestroy } from 'svelte';
	import { Container, Sprite, Text } from 'pixi-svelte';
	import config from '../game/config';
	import { bloomBoard } from '../game/bloomBoard.svelte';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import Cel from './Cel.svelte';

	/** `plate`: where the tally plate hangs, from the cylinder's own middle */
	const props: { x: number; y: number; radius: number; plate: { x: number; y: number } } = $props();
	const calm = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
	const STEP = (Math.PI * 2) / config.chambers;
	const LOAD_MS = 130;
	const LEVEL_MS = 620;
	const SETTLE_MS = 420;
	const top = config.collectLevels[config.collectLevels.length - 1];
	const r = $derived(props.radius);

	let now = $state(performance.now());
	let raf = 0;
	const gun = $derived(bloomBoard.cylinder);
	const tick = (t: number) => {
		now = t;
		raf = t < Math.max(gun.loadedAt + SETTLE_MS, gun.levelAt + LEVEL_MS + SETTLE_MS, gun.rounds.at(-1) ?? 0, gun.throwAt + SETTLE_MS) ? requestAnimationFrame(tick) : 0;
	};
	$effect(() => {
		void gun.loadedAt;
		void gun.levelAt;
		void gun.rounds;
		void gun.throwAt;
		if (!raf) raf = requestAnimationFrame(tick);
	});
	onDestroy(() => cancelAnimationFrame(raf));

	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const ease = (t: number) => 1 - (1 - clamp(t)) ** 3;
	const levelAge = $derived(gun.levelAt ? now - gun.levelAt : Infinity);
	const loadAge = $derived(gun.loadedAt ? now - gun.loadedAt : Infinity);
	const loadT = $derived(ease(loadAge / LOAD_MS));
	// the click: it runs a touch past the notch and drops back into it
	const click = $derived(loadAge < SETTLE_MS && loadAge > LOAD_MS ? 0.07 * Math.sin((loadAge - LOAD_MS) / 34) * Math.exp(-(loadAge - LOAD_MS) / 90) : 0);
	// it is shut and spun before the beat, and the figure is stamped on it while it is still running out
	const spinT = $derived(ease((levelAge + gun.windMs) / (LEVEL_MS + gun.windMs)));
	// its figure is thrown at the tally plate: it kicks and turns over once with the throw
	const throwAge = $derived(gun.throwAt ? now - gun.throwAt + gun.throwMs : Infinity);
	const throwT = $derived(throwAge / gun.throwMs);
	const thrown = $derived.by(() => {
		if (calm || throwT < 0 || throwT >= 1) return null;
		// drawn back first, then faster and faster, growing as it comes
		const u = throwT < 0.3 ? -0.06 * Math.sin((Math.PI / 2) * (throwT / 0.3)) : -0.06 + 1.06 * ((throwT - 0.3) / 0.7) ** 2;
		const at = (v: number) => ({ x: props.plate.x * v, y: props.plate.y * v - r * 1.3 * 4 * v * (1 - v) });
		return [0.12, 0.06, 0].map((late) => ({ late, ...at(u - (u > 0.05 ? late : 0)), scale: 1 + 1.25 * clamp(u), rotation: -0.22 * Math.sin(Math.PI * clamp(u)) }));
	});
	const kick = $derived(throwAge >= 0 && throwAge < 700 && !calm ? Math.exp(-throwAge / 120) : 0);
	const throwSpin = $derived(throwAge >= 0 ? ease(throwAge / 620) : 0);
	// the rounds of the collected posters, tipped off the plate: each tumbles over once and goes in at the top chamber
	const flying = $derived(calm ? [] : gun.rounds.map((at, i) => {
		const t = (now - at + gun.flightMs) / gun.flightMs, u = t * t * (3 - 2 * t);
		const from = { x: props.plate.x + r * 0.3 * ((i * 3) % 5 - 2), y: props.plate.y - r * 0.9 }, to = { x: 0, y: -r * 0.577 };
		return {
			i, t, x: from.x + (to.x - from.x) * u, y: from.y + (to.y - from.y) * u - r * (1.5 + 0.25 * (i % 3)) * 4 * u * (1 - u),
			// it stands on its nose as it goes in
			rotation: Math.PI * (-0.25 - 1.75 * u), long: 1 - 0.72 * clamp((t - 0.72) / 0.28),
		};
	}).filter((k) => k.t > 0 && k.t < 1));
	const rotation = $derived(-(gun.bullets - 1 + loadT) * STEP + spinT * Math.PI * 4 - throwSpin * Math.PI * 2 + click);
	// the new figure comes down on it out of the air
	const stampT = $derived(clamp((levelAge + 130) / 130));
	const figure = $derived(levelAge > -130 && levelAge < 1200 && !calm ? (stampT < 1 ? 2.6 - 1.6 * stampT ** 2 : 1 + 0.16 * Math.exp(-levelAge / 90) * Math.cos(levelAge / 40)) : 1);
	const shells = Array.from({ length: 6 }, (_, i) => ({ i, a: -Math.PI / 2 + (i - 2.5) * 0.42, v: 3.6 + ((i * 7) % 5) * 0.32, r: (i % 2 ? 1 : -1) * (11 + i) }));
	const pop = $derived(1 + 0.2 * Math.sin(Math.PI * clamp(levelAge / LEVEL_MS)));
	const full = $derived(gun.multiplier >= top);
	const chambers = Array.from({ length: config.chambers }, (_, i) => ({
		i, x: Math.cos(i * STEP - Math.PI / 2) * 0.577, y: Math.sin(i * STEP - Math.PI / 2) * 0.577,
	}));
</script>

<Container x={props.x} y={props.y}>
	<Sprite key="bloomGlow" anchor={0.5} y={r * 0.08} width={r * 2.7} height={r * 2.7} tint={0x120604} alpha={0.75} />
	<Container scale={pop} x={-Math.sign(props.plate.x) * r * 0.16 * kick}>
		<Container {rotation}>
			<!-- the breech behind the chambers, so an empty one is a dark hole -->
			<Sprite key="bloomGlow" anchor={0.5} width={r * 3} height={r * 3} tint={0x0d0605} alpha={1} />
			{#each chambers as c (c.i)}
				{#if full || c.i < gun.bullets}
					{@const fresh = !full && c.i === gun.bullets - 1 && loadAge < LOAD_MS}
					<Sprite key="sdBullet" anchor={0.5} x={c.x * r} y={c.y * r} width={r * 0.56 * (fresh ? 1.6 - 0.6 * loadT : 1)}
						height={r * 0.56 * (fresh ? 1.6 - 0.6 * loadT : 1)} alpha={fresh ? 0.4 + 0.6 * loadT : 1} />
				{/if}
			{/each}
			<Sprite key="sdCylinder" anchor={0.5} width={r * 2} height={r * 2} />
		</Container>
		<Sprite key="bloomGlow" anchor={0.5} width={r * 1.15} height={r * 1.15} tint={0x1c0a06} alpha={0.95} />
		<Text
			anchor={0.5}
			text={`×${gun.multiplier}`}
			scale={figure}
			alpha={levelAge > -130 && levelAge < 1200 && !calm ? clamp(stampT * 3) : 1}
			style={{
				fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT,
				fontSize: r * (gun.multiplier >= 10 ? 0.44 : 0.56),
				fill: 0xffdf9c, stroke: { color: 0x2b120b, width: r * 0.09 },
			}}
		/>
	</Container>
	{#if levelAge >= 0 && levelAge < 900 && !calm}
		{#each shells as s (s.i)}
			{@const t = levelAge / 1000}
			<Sprite key="sdCasing" anchor={0.5} x={r * (0.5 * Math.cos(s.a) + Math.cos(s.a) * s.v * t)} y={r * (0.5 * Math.sin(s.a) + Math.sin(s.a) * s.v * t + 6.4 * t * t)}
				width={r * 0.17} height={r * 0.42} rotation={s.a + Math.PI / 2 + s.r * t} alpha={clamp((0.9 - t) * 5)} />
		{/each}
	{/if}
	{#if levelAge >= 0 && levelAge < LEVEL_MS + 240}
		<Cel key="sdLevel" t={levelAge / (LEVEL_MS + 240)} width={r * 2.9} blendMode="add" />
	{/if}
	{#if loadAge < SETTLE_MS && !full}
		<Cel key="sdSmoke" t={(loadAge - LOAD_MS * 0.6) / 330} y={-r * 0.62} width={r * 0.9} alpha={0.35} />
	{/if}
	{#each flying as f (f.i)}
		<Sprite key="sdBulletUp" anchor={0.5} x={f.x} y={f.y} width={r * 0.31} height={r * f.long} rotation={f.rotation} alpha={clamp(f.t * 6)} />
	{/each}
	{#if thrown}
		{#each thrown as f (f.late)}
			<Text anchor={0.5} x={f.x} y={f.y} text={`×${gun.multiplier}`} scale={f.scale} rotation={f.rotation} alpha={f.late ? 0.32 - f.late : 1}
				style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: r * 0.62, fill: 0xffe08c, stroke: { color: 0x3a120a, width: r * 0.1 } }} />
		{/each}
	{/if}
	<Text
		anchor={0.5}
		y={r * 1.2}
		text="NEXT COLLECT"
		style={{
			fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: r * 0.23,
			fill: 0xffe9bf, stroke: { color: 0x2b120b, width: r * 0.07 },
		}}
	/>
</Container>
