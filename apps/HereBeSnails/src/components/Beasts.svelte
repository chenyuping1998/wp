<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import { placeOf } from '../game/beastPlace';
	import { BEASTS, beastShow, stepsBack } from '../game/beastShow.svelte';
	import { getContext } from '../game/context';
	import { progress, useMarginTime } from '../game/marginClock.svelte';
	import { nearOf, TALLY_SLIP } from '../game/marginLayout';
	import { CONTOUR, VELLUM } from '../game/palette';
	import BeastRig from './BeastRig.svelte';
	import HealthBar from './HealthBar.svelte';
	import RewardToken from './RewardToken.svelte';

	/** The six in the right margin, each in its place (game/marginLayout.ts), and a stroke for every one that has fallen in
	 *  this spin. Nobody is there in GILT TRIP. */
	const context = getContext();
	onMount(useMarginTime);

	const page = $derived(context.stateGameDerived.page());
	const slots = $derived(page.beasts.map((_, slot) => slot));
	const width = $derived(context.stateLayoutDerived.canvasSizes().width);

	/** a hard hit shakes the health it takes, a fall a little more; the beast itself recoils by its own clip */
	const jolt = (slot: number) => {
		const { act } = beastShow.seats[slot];
		const force = act?.clip === 'ko' ? 3 : act?.clip === 'hit' ? act.strength - 1 : 0;
		if (!act || !force) return { x: 0, y: 0 };
		const u = progress(act.at, act.seconds * 0.8);
		const amp = u > 0 && u < 1 ? page.beasts[slot].width * 0.012 * force * (1 - u) : 0;
		return { x: Math.sin(u * 38) * amp * 0.5, y: Math.cos(u * 31) * amp };
	};

	/** a branch under every row, three beasts to a branch at the most: they stand on something. Its wood is `WOOD` of its height thick */
	const LEDGES = ['maLedge_oak', 'maLedge_ivy', 'maLedge_berry'] as const;
	const LEDGE = 960 / 200;
	const WOOD = 0.1;
	const ledges = $derived.by(() => {
		const rows = [...new Set(page.bodies.map(({ foot }) => Math.round(foot)))].sort((a, b) => a - b).map((foot) => page.beasts.filter((_, slot) => Math.round(page.bodies[slot].foot) === foot).sort((a, b) => a.x - b.x).map((box) => ({ ...box, foot })));
		return rows.flatMap((row) => (row.length > 3 ? [row.slice(0, 3), row.slice(3)] : [row])).map((row, n) => {
			const last = row[row.length - 1];
			const width = last.x + last.width - row[0].x;
			const height = width / LEDGE;
			return { key: LEDGES[n % LEDGES.length], x: row[0].x, y: row[0].foot - height * WOOD * 0.45, width, height };
		});
	});

	/** strokes in fives, as anybody counts; from the second one on the whole row is red */
	const STROKE = 48 / 160;
	const written = $derived(progress(beastShow.fellAt, 0.16));
	const strokes = $derived.by(() => {
		const { tally } = page;
		// the slip comes with its first stroke, not ahead of it
		const count = Math.min(beastShow.fallen, 15) - (written > 0 ? 0 : 1);
		if (!tally || count < 1) return [];
		const gap = tally.height * STROKE * 1.35;
		const at = (n: number) => gap * (n + Math.floor(n / 5) * 0.8);
		const left = tally.x + (tally.width - at(count - 1)) / 2;
		return Array.from({ length: count }, (_, n) => ({ x: left + at(n), y: tally.y + tally.height / 2, height: tally.height, isNew: written > 0 && n === count - 1 }));
	});
</script>

<Container>
	{#each ledges as { key, ...box }, n (n)}
		<Sprite {key} {...box} />
	{/each}
</Container>
<Container>
	{#each slots as slot (slot)}
		{@const place = placeOf(slot)}
		<Container alpha={stepsBack(slot) ? 0.35 : 1}>
			<BeastRig who={slot} name={BEASTS[slot]} body={place.body} near={nearOf(page, slot, width)} />
			<Container {...jolt(slot)}><HealthBar who={slot} {place} /></Container>
			<Container><RewardToken who={slot} at={place.token} /></Container>
		</Container>
	{/each}
</Container>
<Container>
	{#if strokes.length}
		<!-- the strokes are written on a slip: the painted pages behind them are as red and as busy as they are -->
		{@const pad = strokes[0].height * 0.42}
		{@const x = strokes[0].x - pad}
		{@const height = strokes[0].height * TALLY_SLIP}
		<Rectangle {x} y={strokes[0].y - height / 2} width={strokes[strokes.length - 1].x - x + pad} {height} borderRadius={height * 0.16} backgroundColor={VELLUM} borderColor={CONTOUR} borderWidth={Math.max(1, height * 0.05)} />
	{/if}
</Container>
<Container>
	{#each strokes as stroke, n (n)}
		{@const grow = stroke.isNew ? written : 1}
		<Sprite
			key={strokes.length > 1 ? 'maTallyHot' : 'maTally'}
			anchor={{ x: 0.5, y: 0 }}
			x={stroke.x}
			y={stroke.y - stroke.height / 2}
			width={stroke.height * STROKE}
			height={stroke.height * grow}
		/>
	{/each}
</Container>
