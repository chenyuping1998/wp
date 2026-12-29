<script lang="ts">
	import { Container } from 'pixi-svelte';

	import { overshoot } from '../game/animate';
	import { CAST_RIGS } from '../game/castRigs';
	import type { RigFigure } from '../game/castSpine43';
	import { getContext } from '../game/context';
	import type { FullPage } from '../game/fullPage';
	import RigView from './RigView.svelte';

	/**
	 * The margin comes to look: with every title more of the beasts turn up along the foot of the page and jump. The first is
	 * the hare, the last the snail; at the maximum win its shell is the page they all stand on (WinBackdrop). They stand in one
	 * row on the lower edge: beside the lead, or, where the page is upright, at its feet, all looking to it.
	 */
	const props: { level: number; t: number; place: FullPage } = $props();
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());

	/** `from`: the win level that brings it; in the order they stand */
	const CROWD = [
		{ name: 'cat', from: 4 },
		{ name: 'lion', from: 5 },
		{ name: 'snail', from: 5 },
		{ name: 'owl', from: 5 },
		{ name: 'dragon', from: 4 },
		{ name: 'hare', from: 2 },
	] as const;
	/** units of the rigs from one to the next: beside the lead nobody ever touches anybody, at its feet they stand close */
	const WAY = { beside: 1250, close: 960 };
	const row = $derived.by(() => {
		const { tall, lead, words } = props.place;
		const x0 = tall ? 0 : Math.max(words.x, lead.x + lead.height * 0.4);
		const way = (canvas.width - x0) / CROWD.length;
		const k = Math.min(way / (tall ? WAY.close : WAY.beside), (canvas.height * 0.2) / 960);
		return { k, foot: canvas.height - 26 * k, at: (i: number) => x0 + way * (i + 0.5) };
	});

	/** when each of them came up, on the banner's clock */
	let came = $state<Record<string, number>>({});
	$effect(() => {
		CROWD.forEach(({ name, from }, i) => {
			if (props.level < from) delete came[name];
			else if (came[name] === undefined) came[name] = props.t + 0.14 + 0.13 * (i % 4);
		});
	});
	const land = overshoot(1.6);
	const raise = (rig: RigFigure) => {
		rig.state.setAnimation(0, 'idle', true);
		return () => {};
	};
</script>

<Container>
	{#each CROWD as { name, from }, i (name)}
		{@const age = props.t - (came[name] ?? Infinity)}
		{#if props.level >= from && age > 0}
			{@const up = land(Math.min(1, age / 0.38))}
			{@const jump = Math.abs(Math.sin(age * (3.4 + 0.3 * i) + i)) ** 0.8}
			{@const high = -CAST_RIGS[name].reach[1] * row.k}
			<!-- drawn looking to the left: those at the left of an upright page turn round to the lead -->
			<Container x={row.at(i)} y={row.foot + high * (1.05 - 1.05 * Math.min(up, 1.04)) - high * 0.1 * jump} rotation={0.05 * Math.sin(age * 5 + i)} scale={{ x: props.place.tall && i < CROWD.length / 2 ? -1 : 1, y: 0.95 + 0.07 * jump }}>
				<RigView who={name} scale={row.k} {raise} />
			</Container>
		{/if}
	{/each}
</Container>
