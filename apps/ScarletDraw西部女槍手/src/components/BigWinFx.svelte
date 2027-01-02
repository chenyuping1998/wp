<script lang="ts">
	// Behind the big-win plaque. Every tier adds a thing of its own to what is already there, and everything goes off on
	// the beats the plaque was set to (Win.svelte): BIG the low sun and a volley left and right in turn, SUPER cross-fire
	// and brass flying off it, MEGA the wanted posters torn off the walls, EPIC the dust storm rolling in from both
	// sides, MAX WIN the cylinder itself, turning a chamber a beat.
	import { Container, Sprite } from 'pixi-svelte';
	import Cel from './Cel.svelte';

	const props: {
		x?: number; y?: number; radius?: number;
		/** seconds and beats since the plaque came down */
		s: number; beats: number;
		/** how many tiers are in, 1..5, and the seconds since each came down (negative: not yet) */
		tier: number; since: number[]; reduced?: boolean;
		/** seconds since the last figure fell, negative before */
		finale?: number;
	} = $props();
	const R = $derived(props.radius ?? 520);
	const s = $derived(Math.max(0, props.s)), b = $derived(props.beats);
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const out = (t: number) => 1 - (1 - clamp(t)) ** 3;
	const inFor = (i: number) => (props.tier > i ? out((props.since[i] ?? 0) / 0.5) : 0);
	const noise = (n: number, salt: number) => { const v = Math.sin(n * 127.1 + salt * 311.7) * 43758.5453; return v - Math.floor(v); };

	// a volley every second beat on each side, left on one, right on three
	const secondsPerBeat = $derived(b > 0.01 ? s / b : 0.5);
	const volleys = $derived([-1, 1].map((side, i) => {
		const u = b - i;
		const n = Math.floor(u / 2);
		return { side, n, age: u < 0 ? -1 : (u - n * 2) * secondsPerBeat, lean: 0.3 + 0.14 * noise(n, i), size: 0.95 + 0.25 * noise(n, i + 3) };
	}));
	// the first beat of every bar from SUPER on: one straight up behind the plaque; from MEGA on a smaller pair inside the
	// first two, against them, so no beat is left without a gun
	const salute = $derived.by(() => { const u = b / 4, n = Math.floor(u); return props.tier < 2 || n < 1 ? -1 : (u - n) * 4 * secondsPerBeat; });
	const inner = $derived(props.tier < 3 ? [] : [-1, 1].map((side, i) => { const u = b - 1 + i, n = Math.floor(u / 2); return { side, age: u < 0 ? -1 : (u - n * 2) * secondsPerBeat, lean: 0.16 + 0.12 * noise(n, i + 41) }; }));
	const finale = $derived(props.finale ?? -1);
	// cross-fire: two streaks on every off-beat half, crossing behind the plaque
	const cross = $derived([0, 1].map((i) => {
		const u = b * 2 - 1 - i * 0.5;
		const n = Math.floor(u / 2);
		const age = (u - n * 2) * 0.5 * secondsPerBeat;
		const side = (n + i) % 2 ? 1 : -1;
		const y0 = (noise(n, 11 + i) - 0.2) * R * 0.9;
		return { age: u < 0 ? 9 : age, side, y0, tilt: -side * (0.2 + 0.3 * noise(n, 21 + i)), head: clamp(age / 0.11) };
	}));
	// brass thrown out of every volley: up, over and down past the plaque
	const shells = $derived(volleys.flatMap((v) => [0, 1, 2, 3].map((i) => {
		const t = v.age - 0.03 * i, k = v.n * 7 + i + (v.side > 0 ? 50 : 0);
		const vx = v.side * (120 + 260 * noise(k, 1)), vy = -(760 + 380 * noise(k, 2));
		return { x: v.side * R * 0.66 + vx * t, y: R * 0.2 + vy * t + 1150 * t * t, r: t * (9 + 8 * noise(k, 3)) * v.side, t };
	})).filter((c) => c.t > 0 && c.t < 1.5));
	const posters = [0, 1, 2, 3, 4, 5, 6];
	const sheets = $derived(posters.map((i) => {
		const life = 3.4 + 1.1 * noise(i, 5);
		const u = (((props.since[2] ?? 0) + 0.1 - i * 0.55) / life);
		const n = Math.floor(u), t = u - n, side = i % 2 ? 1 : -1;
		const across = side * R * (1.16 - 0.5 * noise(i + n * 9, 6)) + Math.sin(t * 7 + i) * R * 0.1;
		return { show: u > 0, x: across, y: R * (0.95 - 1.95 * t), flip: Math.cos(t * 11 + i * 2), r: 0.5 * Math.sin(t * 5 + i * 1.7), a: clamp(t * 7) * clamp((1 - t) * 5), key: ['gbB1', 'gbB2', 'gbB3'][i % 3] };
	}));
	const rays = [0, 1, 2, 3, 4, 5, 6];
	const beatGlow = $derived(Math.exp(-((b % 1) * 2.6)));
	const chamber = $derived(Math.floor(Math.max(0, b)) + out(((Math.max(0, b) % 1) * secondsPerBeat) / 0.16));
</script>

<Container x={props.x ?? 0} y={props.y ?? 0}>
	<Sprite key="bloomGlow" anchor={0.5} width={R * 2.9} height={R * 2.1} tint={0xff8a35} alpha={(0.28 + 0.045 * props.tier) * inFor(0) + 0.1 * beatGlow} blendMode="add" />
	{#each rays as i (i)}
		<Sprite key="bloomGlow" anchor={{ x: 0.5, y: 0.94 }} y={R * 0.24} rotation={(i / 6 - 0.5) * 2.5 + 0.03 * Math.sin(s * 0.5 + i)} width={R * 0.3} height={R * (1.45 + 0.2 * (i % 2) + 0.1 * props.tier)}
			tint={0xffb866} alpha={(0.1 + 0.025 * props.tier + 0.06 * beatGlow * ((i + Math.floor(b)) % 2)) * inFor(0)} blendMode="add" />
	{/each}
	{#if !props.reduced}
		{#if props.tier > 4}
			{@const grow = inFor(4)}
			<Container rotation={-(chamber * Math.PI) / 3} scale={2.1 - 1.1 * grow} alpha={grow}>
				<Sprite key="bloomGlow" anchor={0.5} width={R * 2.5} height={R * 2.5} tint={0x0d0605} alpha={0.9} />
				{#each rays.slice(0, 6) as i (i)}
					<Sprite key="sdBullet" anchor={0.5} x={Math.cos((i * Math.PI) / 3 - Math.PI / 2) * R * 0.56} y={Math.sin((i * Math.PI) / 3 - Math.PI / 2) * R * 0.56} width={R * 0.54} height={R * 0.54} />
				{/each}
				<Sprite key="sdCylinder" anchor={0.5} width={R * 1.94} height={R * 1.94} tint={0xe0c4a4} />
			</Container>
		{/if}
		{#if props.tier > 3}
			{#each [-1, 1] as side (side)}
				{@const u = ((props.since[3] ?? 0) * 0.3 + (side > 0 ? 0.5 : 0)) % 1}
				<Cel key="sdDustWall" frame={Math.min(15, Math.floor(u * 16))} x={side * R * (1.25 - 0.3 * u)} y={R * 0.3} width={R * 1.7} flip={side > 0}
					alpha={0.55 * inFor(3) * Math.sin(Math.PI * u) ** 0.6} />
			{/each}
		{/if}
		{#if props.tier > 2}
			{#each sheets as p, i (i)}
				{#if p.show}
					<Container x={p.x} y={p.y} rotation={p.r} scale={{ x: Math.sign(p.flip || 1) * Math.max(0.12, Math.abs(p.flip)), y: 1 }} alpha={p.a}>
						<Sprite key={p.key} anchor={0.5} width={R * 0.3} height={R * 0.3} tint={p.flip < 0 ? 0x9a8468 : 0xffffff} />
					</Container>
				{/if}
			{/each}
		{/if}
		<Cel key="sdBurst" t={salute < 0 ? -1 : salute / 0.95} anchor={{ x: 0.5, y: 0.74 }} y={-R * 0.16} width={R * (1.1 + 0.08 * props.tier)} />
		{#each inner as v (v.side)}
			<Cel key="sdBurst" t={v.age < 0 ? -1 : v.age / 0.8} anchor={{ x: 0.5, y: 0.74 }} x={v.side * R * 0.4} y={-R * 0.02} rotation={v.side * v.lean} width={R * 0.78} />
		{/each}
		<!-- the last figure: everything at once, and only then it is quiet -->
		{#if finale >= 0 && finale < 1.3}
			{#each [-1, 0, 1] as side (side)}
				<Cel key="sdBurst" t={finale / 1.2} anchor={{ x: 0.5, y: 0.74 }} x={side * R * 0.7} y={side ? R * 0.34 : -R * 0.14} rotation={side * 0.42} width={R * (side ? 1.5 : 1.25)} />
				<Cel key="sdDustLand" t={finale / 1.1} anchor={{ x: 0.5, y: 0.86 }} x={side * R * 0.7} y={R * 0.62} width={R * 1.1} height={R * 0.6} flip={side > 0} />
			{/each}
		{/if}
		{#each volleys as v (v.side)}
			<Cel key="sdBurst" t={v.age < 0 ? -1 : v.age / 0.86} anchor={{ x: 0.5, y: 0.74 }} x={v.side * R * 0.62} y={R * 0.3} rotation={v.side * v.lean} width={R * 1.12 * v.size * (0.9 + 0.06 * props.tier)} />
		{/each}
		{#if props.tier > 1}
			{#each cross as c, i (i)}
				{#if c.age < 0.24}
					<Sprite key="sdTracer" anchor={{ x: 1, y: 0.5 }} x={c.side * R * (-1.5 + 3 * c.head)} y={c.y0 + Math.tan(c.tilt) * R * (-1.5 + 3 * c.head)} rotation={c.side > 0 ? c.tilt : Math.PI - c.tilt}
						width={R * 1.5 * (1 - 0.6 * clamp((c.age - 0.08) / 0.16))} height={R * 0.09} blendMode="add" alpha={(1 - clamp((c.age - 0.1) / 0.14)) * inFor(1)} />
				{/if}
			{/each}
			{#each shells as c, i (i)}
				<Sprite key="sdCasing" anchor={0.5} x={c.x} y={c.y} width={R * 0.042} height={R * 0.103} rotation={c.r} alpha={clamp((1.5 - c.t) * 4) * inFor(1)} />
			{/each}
		{/if}
		{#each [-1, 0, 1] as side (side)}
			{@const u = (s * 0.42 + side * 0.33 + 1) % 1}
			<Cel key="sdDustLand" t={u} anchor={{ x: 0.5, y: 0.86 }} x={side * R * 0.5} y={R * 0.56} width={R * 0.95} height={R * 0.5} alpha={0.6 * inFor(0)} flip={side > 0} />
		{/each}
	{/if}
</Container>
