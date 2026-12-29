<script lang="ts">
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import { easeInOut, easeOut, keyframes, overshoot } from '../game/animate';
	import { HP_ART, HUD_ART } from '../game/artMetrics';
	import { SCENE_NUMBER } from '../game/cardRules';
	import config from '../game/config';
	import { VERMILION_DEEP } from '../game/palette';
	import InkText from './InkText.svelte';
	import NineSlice from './NineSlice.svelte';
	import SketchBeast, { type SketchStep } from './SketchBeast.svelte';
	import StruckBeast from './StruckBeast.svelte';

	/** One rule of a feature as a small scene that plays over and over, `size` high round (0, 0); it is never wider than 1.7 of that. */
	export type SketchKind = 'wounds' | 'heads' | 'more' | 'whole' | 'double' | 'kept';
	const props: { kind: SketchKind; t: number; size: number; mult: number; perKill: number } = $props();

	const LOOP = 3.2;
	/** the hare's own health, as in the margin */
	const ORANGE = 0xd0782c;
	const v = $derived((((props.t % LOOP) + LOOP) % LOOP) / LOOP);
	const s = $derived(props.size);
	/** fades between two rounds, so nothing jumps back in sight */
	const fade = $derived(Math.min(1, v * 14, (1 - v) * 14));
	const at = (from: number, to: number) => Math.min(1, Math.max(0, (v - from) / (to - from)));
	const land = overshoot(2);
	const times = (n: number) => `×${n.toLocaleString('en-US')}`;
	const spins = config.feature.rewards.season.find(({ beast }) => beast === 'SNAIL')?.addSpins ?? 0;

	/** two carrots, and the health never comes back */
	const health = $derived(1 - 0.4 * easeOut(at(0.22, 0.3)) - 0.35 * easeOut(at(0.66, 0.74)));
	const HURT: readonly SketchStep[] = [
		{ from: 0, clip: 'idle', look: 'whole', loops: true },
		{ from: 0.2, clip: 'hit', look: 'cracked' },
		{ from: 0.36, clip: 'idle', look: 'cracked', loops: true },
		{ from: 0.64, clip: 'hit', look: 'worn' },
		{ from: 0.8, clip: 'idle_worn', look: 'worn', loops: true },
	];
	const STRUCK: readonly SketchStep[] = [
		{ from: 0, clip: 'idle', look: 'whole', loops: true },
		{ from: 0.24, clip: 'ko', look: 'worn' },
	];
	const OPENED: readonly SketchStep[] = [
		{ from: 0, clip: 'idle_worn', look: 'worn', loops: true },
		{ from: 0.08, clip: 'ko', look: 'worn' },
	];
	const throwAt = $derived(v < 0.5 ? at(0.06, 0.2) : at(0.5, 0.64));
	const bar = $derived({ w: s * 1.05, h: (s * 1.05 * HP_ART.beast.h) / HP_ART.beast.w });
	const track = $derived.by(() => {
		const { w, h, x0, x1, y0, y1 } = HP_ART.beast;
		return { x: bar.w * (x0 / w - 0.5), y: s * 0.36 + bar.h * (y0 / h - 0.5), width: (bar.w * (x1 - x0)) / w, height: (bar.h * (y1 - y0)) / h };
	});
	const plateH = $derived(s * 0.5);
	const plateW = $derived((plateH * HUD_ART.headcount.w) / HUD_ART.headcount.h);
</script>

{#snippet number(text: string, room: number, edgeWidth?: number)}
	<InkText {text} fontSize={s * SCENE_NUMBER} maxWidth={s * room} fill={VERMILION_DEEP} {edgeWidth} />
{/snippet}
<!-- GILT TRIP's plate, shorter than in the show, its rim as thin as there -->
{#snippet gilt(text: string, scale: number | { x: number; y: number }, lit: number)}
	<Container y={s * 0.2} {scale}>
		{#each [['maGiltPlate', 1], ['maGiltPlateLit', lit]] as const as [key, alpha] (key)}
			<NineSlice {key} x={-s * 0.62} y={-s * 0.3} width={s * 1.24} height={s * 0.6} slice={60} k={(s * 0.4) / HUD_ART.gilt.h} {alpha} />
		{/each}
		{@render number(text, 0.8)}
	</Container>
{/snippet}

<Container alpha={fade}>
	{#if props.kind === 'wounds'}
		<Container x={s * 0.14} y={s * 0.24}>
			<SketchBeast who="hare" size={s * 0.76} {v} steps={HURT} />
		</Container>
		<Sprite key={HP_ART.beast.key} anchor={0.5} y={s * 0.36} width={bar.w} height={bar.h} />
		<Rectangle {...track} width={track.width * health} backgroundColor={ORANGE} />
		<Sprite
			key="maThrow_l1"
			anchor={0.5}
			x={s * (-0.72 + 0.7 * throwAt)}
			y={-s * (0.02 + 0.32 * Math.sin(Math.PI * throwAt))}
			width={s * 0.34}
			height={s * 0.34}
			rotation={throwAt * 5}
			alpha={throwAt > 0 && throwAt < 1 ? 1 : 0}
		/>
	{:else if props.kind === 'heads'}
		{@const struck = at(0.2, 0.3)}
		{@const down = at(0.42, 0.5)}
		<Container x={-s * 0.34} y={-s * 0.03}>
			<StruckBeast s={s * 0.74} {v} steps={STRUCK} struck={easeOut(struck)} />
		</Container>
		<Container y={s * 0.25} scale={down < 1 ? 1 : 0.86 + 0.14 * land(at(0.5, 0.6))}>
			<Sprite key="maHeadcountPlate" anchor={0.5} width={plateW} height={plateH} />
			{@render number(times(down < 1 ? props.mult : props.mult + props.perKill), 1)}
		</Container>
		<!-- what the beast is worth comes out of it and goes down into the plate -->
		<Container x={s * (0.4 - 0.2 * down)} y={s * (-0.28 + 0.4 * down * down)} scale={easeOut(at(0.28, 0.36)) * (1 - 0.4 * down)} alpha={down < 1 && v > 0.28 ? 1 : 0}>
			{@render number(`+${props.perKill}`, 0.8)}
		</Container>
	{:else if props.kind === 'more'}
		{@const up = land(at(0.24, 0.42))}
		{@const tag = { w: s * 1.12, h: (s * 1.12 * HUD_ART.spins.h) / HUD_ART.spins.w }}
		<Container x={-s * 0.44} y={s * 0.46}>
			<SketchBeast who="snail" size={s * 0.7} {v} steps={OPENED} />
		</Container>
		<Container x={s * (-0.3 + 0.62 * up)} y={s * (0.2 - 0.3 * up)} scale={Math.max(0.01, up) * (1 + 0.03 * Math.sin(v * 30))}>
			<Sprite key="maRewardSpins" anchor={0.5} width={tag.w} height={tag.h} />
			<Container y={tag.h * (HUD_ART.spins.fieldCy - 0.5)}>{@render number(`+${spins}`, 0.62)}</Container>
		</Container>
	{:else if props.kind === 'whole'}
		{@const fly = easeInOut(at(0.22, 0.44))}
		{@const hit = at(0.44, 0.56)}
		<Container scale={1 + 0.1 * Math.sin(Math.PI * hit)}>
			{#each ['maH1', 'maL1', 'maM2'] as key, i (key)}
				<Sprite {key} anchor={0.5} x={s * (-0.65 + 0.3 * i)} y={s * 0.09 * (i % 2 ? -1 : 1)} width={s * 0.4} height={s * 0.4} />
			{/each}
		</Container>
		<Container x={s * 0.43} y={s * (-0.42 + 0.42 * fly - 0.16 * Math.sin(Math.PI * fly))} scale={v < 0.44 ? 0.7 + 0.42 * fly : 1 + 0.12 * (1 - land(hit))} alpha={at(0.08, 0.2)}>
			<Sprite key="maGiltSheet" anchor={0.5} width={s * 0.84} height={s * 0.84} />
			<Container y={-s * 0.04}>{@render number(times(props.mult), 0.7, 0.16)}</Container>
		</Container>
	{:else if props.kind === 'double'}
		{@const turn = at(0.4, 0.6)}
		{#each [0, 1, 2] as i (i)}
			<Container x={s * (i - 1) * 0.36} y={-s * 0.32} scale={1 + 0.14 * Math.sin(Math.PI * at(0.1 + 0.03 * i, 0.3 + 0.03 * i))}>
				<Sprite key="maCell_h2" anchor={0.5} width={s * 0.36} height={s * 0.36} />
				<Sprite key="maH2" anchor={0.5} width={s * 0.32} height={s * 0.32} />
			</Container>
		{/each}
		{@render gilt(times(turn < 0.36 ? props.mult : props.mult * 2), { x: 1, y: keyframes(turn, [[0, 1], [0.36, 0.04], [0.72, 1.18], [1, 1]]) }, turn < 0.36 ? 0 : 1 - at(0.7, 0.92))}
	{:else}
		{@const glow = Math.sin(Math.PI * at(0.34, 0.86))}
		{#each [0, 1, 2] as i (i)}
			<Sprite key="maCell_empty" anchor={0.5} x={s * (i - 1) * 0.36} y={-s * 0.32} width={s * 0.36} height={s * 0.36} />
		{/each}
		{@render gilt(times(props.mult * 2), 1 + 0.08 * glow, glow)}
	{/if}
</Container>
