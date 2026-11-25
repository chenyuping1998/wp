<script lang="ts">
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import { everyFrame } from '../game/frameLoop';
	import NoboriMesh from './NoboriMesh.svelte';
	import v9 from '../game/sumoV9Layout.json';

	// THE ARENA'S MOVING OBJECTS (review 2026-11-19, 5.3/9: "The background is too
	// static"). The roof tassels, balcony lanterns, the crowd over the rail, the
	// nobori, the shide and the sparrows are painted as separate objects
	// (design/art_request_1119, build_review1119_assets.py) and hung back on the
	// plates they were taken off, each moving about its own attachment point.
	// Everything here is in the PLATE's pixels (1920x1080 landscape, 1080x1920
	// portrait); Background.svelte carries it with the plate's cover and drift,
	// so nothing slides across the painting.
	//
	// The rikishi stands in front of the right of the landscape plate and the
	// top right of the portrait one: what hangs there moves least
	// (cast-reads-off-background).
	type Props = { portrait: boolean; feature: boolean };
	const props: Props = $props();
	const context = getContext();
	// width for a sprite drawn `h` tall, from its own pixels
	const wOf = (key: string, h: number) => {
		const [w, hh] = (v9.sizes as Record<string, number[]>)[key] ?? [1, 1];
		return (h * w) / hh;
	};

	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		return everyFrame(() => {
			t = (performance.now() - start) / 1000;
		});
	});

	// ── tassels: pivot on the knot, slow pendulum, the two out of phase ─────────
	type Tassel = { x: number; y: number; h: number; amp: number; phase: number };
	const TASSELS: Record<'land' | 'port', Tassel[]> = {
		land: [
			{ x: 432, y: 102, h: 178, amp: 0.05, phase: 0 },
			{ x: 1488, y: 102, h: 178, amp: 0.03, phase: 1.9 },
		],
		port: [
			{ x: 96, y: 318, h: 210, amp: 0.05, phase: 0 },
			{ x: 984, y: 318, h: 210, amp: 0.03, phase: 1.9 },
		],
	};

	// ── lanterns: hung on the hooks the plate keeps, each its own swing ─────────
	// [hook x, hook y, height, which sprite, swing]
	const LANTERNS: Record<'land' | 'port', [number, number, number, number, number][]> = {
		land: [
			[22, 262, 98, 1, 1], [100, 311, 92, 2, 1], [168, 350, 86, 3, 1], [222, 383, 80, 4, 1], [268, 412, 74, 5, 1], [312, 435, 68, 6, 1],
			// behind the rikishi: barely moving
			[1895, 252, 98, 1, 0.25], [1818, 311, 92, 2, 0.25], [1750, 350, 86, 3, 0.25], [1698, 383, 80, 4, 0.25], [1650, 412, 74, 5, 0.25], [1606, 435, 68, 6, 0.25],
		],
		port: [
			[190, 432, 128, 2, 1], [318, 432, 116, 4, 1], [446, 432, 104, 6, 1],
		],
	};

	// ── crowd over the left balcony rail ───────────────────────────────────────
	// The rail's top edge runs from (0,580) to (430,690) on the landscape plates:
	// the figures rise from behind it (masked below the rail), one or two at a
	// time while idle, all together on a win of 2x and up.
	const RAIL = (x: number) => 580 + (110 * x) / 430;
	const SEATS = [24, 92, 160, 228, 296, 364];
	const FIG_H = 116;
	let cheerAt = $state(-100);
	context.eventEmitter.subscribeOnMount({
		winUpdate: ({ winLevelData }) => {
			if (winLevelData.level >= 4) cheerAt = t;
		},
	});
	const crowdLift = (i: number) => {
		// big cheer: everyone up within 0.3 s, waving for 2.6 s
		const c = t - cheerAt;
		if (c >= 0 && c < 3) {
			const up = Math.min(1, Math.max(0, (c - i * 0.05) / 0.25));
			const down = Math.min(1, Math.max(0, (3 - c) / 0.4));
			return Math.min(up, down);
		}
		// idle: each seat takes a 1.6 s turn on its own 7.3 s cycle
		const cycle = 7.3;
		const p = (((t + i * 2.9) % cycle) + cycle) % cycle;
		if (p > 1.6) return 0;
		return Math.sin(Math.PI * (p / 1.6)) ** 0.6;
	};
	// which of the 12 painted spectators sits in each seat (fan, towel, cheer)
	const seatSprite = (i: number) => {
		const cheering = t - cheerAt >= 0 && t - cheerAt < 3;
		const row = cheering ? 2 : (i + Math.floor(t / 7.3)) % 2;
		return `v9Crowd${String(row * 4 + (i % 4) + 1).padStart(2, '0')}`;
	};

	// ── shide: a rope across the top corner, six paper streamers swinging ───────
	const SHIDE = { x0: 120, x1: 470, y: 26 };

	// ── sparrows: land on a beam end, hop and peck, fly off; one at a time ──────
	type Perch = { x0: number; x1: number; y: number };
	const PERCH: Record<'land' | 'port', Perch> = {
		land: { x0: 410, x1: 486, y: 139 },
		port: { x0: 150, x1: 520, y: 398 },
	};
	const BIRD_CYCLE = 11;
	const bird = $derived.by(() => {
		const perch = PERCH[props.portrait ? 'port' : 'land'];
		const p = t % BIRD_CYCLE;
		const n = Math.floor(t / BIRD_CYCLE);
		const from = n % 2 ? -1 : 1;
		const sx = perch.x0 + (perch.x1 - perch.x0) * (0.25 + 0.5 * ((n * 0.37) % 1));
		const H = 34;
		if (p < 1.1) {
			// flying in from above and behind
			const k = p / 1.1;
			const e = 1 - (1 - k) ** 2;
			return { key: Math.floor(p * 10) % 2 ? 'v9Sparrow5' : 'v9Sparrow6', x: sx + from * 260 * (1 - e), y: perch.y - 150 * (1 - e) - H * 0.5, h: H * 1.3, flip: from > 0 ? -1 : 1, a: Math.min(1, k * 4) };
		}
		if (p < 8.6) {
			const q = p - 1.1;
			const hop = Math.floor(q / 1.5);
			const inHop = q % 1.5;
			const hx = sx + Math.sin(hop * 2.1) * 18 + (inHop < 0.2 ? 0 : 0);
			const jump = inHop < 0.2 ? Math.sin((inHop / 0.2) * Math.PI) * 9 : 0;
			const peck = inHop > 0.6 && inHop < 1.1;
			return { key: peck ? 'v9Sparrow3' : inHop < 0.2 ? 'v9Sparrow4' : hop % 2 ? 'v9Sparrow2' : 'v9Sparrow1', x: hx, y: perch.y - jump, h: H, flip: hop % 3 === 1 ? 1 : -1, a: 1 };
		}
		if (p < 9.8) {
			const k = (p - 8.6) / 1.2;
			return { key: Math.floor(p * 10) % 2 ? 'v9Sparrow5' : 'v9Sparrow6', x: sx - from * 320 * k * k, y: perch.y - 170 * k - H * 0.5, h: H * 1.3, flip: from > 0 ? 1 : -1, a: Math.min(1, (1 - k) * 4) };
		}
		return null;
	});

	const nobori = $derived(props.feature ? ['v9NoboriSalmon', 'v9NoboriIvory'] : ['v9NoboriIvory', 'v9NoboriSalmon']);
	const tassels = $derived(TASSELS[props.portrait ? 'port' : 'land']);
	const lanterns = $derived(props.portrait && props.feature ? [] : LANTERNS[props.portrait ? 'port' : 'land']);
	const tasselKey = $derived(props.feature ? 'v9TasselFg' : 'v9TasselMg');
</script>

<Container eventMode="none">
	{#each tassels as tassel, i (i)}
		<Sprite key={tasselKey} anchor={{ x: 0.5, y: 0 }} x={tassel.x} y={tassel.y} height={tassel.h} width={wOf(tasselKey, tassel.h)}
			rotation={tassel.amp * Math.sin(t * 0.9 + tassel.phase) + tassel.amp * 0.3 * Math.sin(t * 2.3 + tassel.phase)} />
	{/each}

	{#each lanterns as [x, y, h, n, k], i (i)}
		<Sprite key={`v9Lantern${n}`} anchor={{ x: 0.5, y: 0 }} {x} {y} height={h} width={wOf(`v9Lantern${n}`, h)}
			rotation={k * (0.06 * Math.sin(t * 1.1 + i * 1.3) + 0.02 * Math.sin(t * 2.7 + i * 2.1))} />
	{/each}

	{#if !props.portrait}
		<!-- crowd: masked to the space above the rail -->
		<Container>
			<Graphics isMask draw={(g) => { g.clear(); g.poly([0, 300, 470, 300, 470, RAIL(470), 0, RAIL(0)]).fill(0xffffff); }} />
			{#each SEATS as sx, i (i)}
				{@const lift = crowdLift(i)}
				<Sprite key={seatSprite(i)} anchor={{ x: 0.5, y: 1 }} x={sx} y={RAIL(sx) + FIG_H * 0.62 - FIG_H * 0.75 * lift + Math.sin(t * 9 + i) * 3 * lift}
					height={FIG_H} width={wOf(seatSprite(i), FIG_H)} rotation={0.06 * Math.sin(t * 6 + i * 1.7) * lift} visible={lift > 0.01} />
			{/each}
		</Container>

		<!-- two nobori standing on the floor in front of the left balcony, under
		     the BUY sign (screen x 0-120 at 16:10 and wider; off the plate's
		     visible part at 4:3, where the tassels, crowd and sparrows carry it) -->
		<NoboriMesh textureKey={nobori[0]} x={150} y={RAIL(150) + 14} height={380} time={t} phase={0} />
		<NoboriMesh textureKey={nobori[1]} x={262} y={RAIL(262) + 14} height={360} time={t} phase={1.7} strength={0.8} />
	{/if}

	{#if !props.portrait || props.feature}
		<!-- shide across the top-left corner (landscape) / along the roof beam (portrait FG) -->
		{@const sh = props.portrait ? { x0: 150, x1: 520, y: 440 } : SHIDE}
		<Sprite key="v9ShideRope" anchor={{ x: 0, y: 0.5 }} x={sh.x0} y={sh.y} width={sh.x1 - sh.x0} height={((sh.x1 - sh.x0) * 167) / 900} />
		{#each [0, 1, 2, 3] as j (j)}
			{@const u = (j + 0.5) / 4}
			{@const sx = sh.x0 + (sh.x1 - sh.x0) * u}
			{@const sy = sh.y + Math.sin(Math.PI * u) * (sh.x1 - sh.x0) * 0.04}
			<Sprite key={`v9Shide${j + 1}`} anchor={{ x: 0.5, y: 0 }} x={sx} y={sy} height={72} width={wOf(`v9Shide${j + 1}`, 72)}
				rotation={0.12 * Math.sin(t * 1.9 + j * 1.4) + 0.05 * Math.sin(t * 4.3 + j)} />
		{/each}
	{/if}

	{#if bird}
		<Sprite key={bird.key} anchor={{ x: 0.5, y: 1 }} x={bird.x} y={bird.y} height={bird.h} width={wOf(bird.key, bird.h) * bird.flip} alpha={bird.a} />
	{/if}
</Container>
