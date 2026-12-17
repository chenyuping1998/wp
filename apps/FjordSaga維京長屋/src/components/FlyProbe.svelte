<script lang="ts">
	/**
	 * An empty point in whatever container this sits in, published for the line
	 * value flights (game/winFly.svelte.ts): `board` inside the board's container
	 * (board units in, global points out), `meter` at the bar's WIN number.
	 */
	import { Container } from 'pixi.js';
	import { getContextParent } from 'pixi-svelte';
	import { onDestroy } from 'svelte';
	import { flyProbes } from '../game/winFly.svelte';

	type Props = { kind: 'board' | 'meter'; x?: number; y?: number };
	const props: Props = $props();
	const parent = getContextParent();
	const probe = new Container({ label: `flyProbe:${props.kind}` });
	parent.addToParent(probe);
	$effect(() => {
		probe.position.set(props.x ?? 0, props.y ?? 0);
	});

	const board = (x: number, y: number) => {
		const p = probe.toGlobal({ x: x - probe.x, y: y - probe.y });
		const m = probe.worldTransform;
		return { p: { x: p.x, y: p.y }, scale: Math.hypot(m.a, m.b) };
	};
	const meter = () => {
		const p = probe.getGlobalPosition();
		return { x: p.x, y: p.y };
	};
	if (props.kind === 'board') flyProbes.board = board;
	else flyProbes.meter = meter;

	onDestroy(() => {
		if (props.kind === 'board' && flyProbes.board === board) flyProbes.board = null;
		if (props.kind === 'meter' && flyProbes.meter === meter) flyProbes.meter = null;
		probe.destroy();
	});
</script>
