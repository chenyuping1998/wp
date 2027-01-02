<script lang="ts">
	// A bounty poster on the board: a sheet of paper on ONE nail. It hangs, so everything it does turns about that nail:
	// it swings in when the reel stops, and now and then a breath of wind lifts it. Its prize is printed on it and moves
	// with the sheet. Once collected only the torn strip under the nail is left.
	import { onDestroy } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { posterArt } from '../game/utils';
	import { useIdleClock } from '../game/idleClock.svelte';
	import PosterValue from './PosterValue.svelte';
	import Cel from './Cel.svelte';

	const props: { value: number; spent?: boolean; landing?: boolean; flutter?: boolean; resting?: boolean; focus?: number; oncomplete?: () => void } = $props();
	const ART = SYMBOL_SIZE * 0.9;
	const NAIL = -ART * 0.44;
	const LAND_MS = 620, FLUTTER_MS = 2300;
	let now = $state(0), startAt = $state(-1);
	let raf = 0, timer: ReturnType<typeof setTimeout> | undefined, gone = false;
	const run = (ms: number, done?: () => void) => {
		cancelAnimationFrame(raf);
		clearTimeout(timer);
		startAt = now = performance.now();
		const tick = (t: number) => { now = t; raf = t - startAt < ms ? requestAnimationFrame(tick) : 0; };
		raf = requestAnimationFrame(tick);
		timer = setTimeout(() => { if (!gone) { startAt = -1; done?.(); } }, ms);
	};
	$effect(() => {
		if (props.landing) run(LAND_MS, () => props.oncomplete?.());
		else if (props.flutter) run(FLUTTER_MS);
	});
	$effect(() => { if (props.resting) return useIdleClock(); });
	onDestroy(() => { gone = true; cancelAnimationFrame(raf); clearTimeout(timer); });

	const age = $derived(startAt < 0 ? -1 : Math.max(0, now - startAt));
	const pose = $derived.by(() => {
		if (age < 0) return { r: 0, lift: 0 };
		if (props.landing) {
			const u = age / 1000;
			return { r: 0.17 * Math.sin(u * 15.5) * Math.exp(-u * 5.2), lift: 0.1 * Math.sin(Math.min(Math.PI, u * 9)) * Math.exp(-u * 2) };
		}
		const u = age / FLUTTER_MS, e = Math.sin(Math.PI * u) ** 1.5;
		return { r: 0.1 * e * Math.sin(u * 17), lift: e * (0.07 + 0.05 * Math.sin(u * 31)) };
	});
</script>

<Container y={NAIL} rotation={pose.r} scale={props.focus ?? 1}>
	{#if props.spent}
		<Sprite key="sdTorn" anchor={{ x: 0.5, y: 0.2 }} width={ART * 0.78} height={ART * 0.78 * 85 / 420} tint={0xc9b49c} />
	{:else}
		<!-- the foot of the sheet comes off the wall: a little shorter, its shadow falling away under it -->
		{#if pose.lift > 0.004}
			<Sprite key="bloomGlow" anchor={{ x: 0.5, y: 0.5 }} y={ART * 0.52} width={ART * (1 + pose.lift * 2)} height={ART * 1.05} tint={0x120705} alpha={Math.min(0.5, pose.lift * 5)} />
		{/if}
		<Container scale={{ x: 1 + pose.lift * 0.25, y: 1 - pose.lift * 0.55 }}>
			<Sprite key={posterArt(props.value)} anchor={0.5} y={-NAIL} width={ART} height={ART} />
			<PosterValue value={props.value} size={ART} y={-NAIL} />
		</Container>
	{/if}
</Container>
{#if props.landing && age >= 0 && !props.spent}
	<Cel key="sdDustLand" t={(age - 20) / 420} anchor={{ x: 0.5, y: 0.5 }} y={NAIL} width={ART * 0.5} height={ART * 0.34} alpha={0.55} />
{/if}
