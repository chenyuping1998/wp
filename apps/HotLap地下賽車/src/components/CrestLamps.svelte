<script lang="ts">
	// The five race lamps on the frame's crest (design/build_hotlap_frame.py prints their centres). Red Light Respin
	// lights them red one after another while two Scatters hold; when the respin is over they all go out at once.
	import { onDestroy } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { dashLamp, garage } from '../game/garageMotion.svelte';
	import { bloomBoard } from '../game/bloomBoard.svelte';
	import { getContext } from '../game/context';

	const LAMPS = [535.1, 588.5, 640.5, 692.2, 746.3], LY = 54.8, R = 20;
	const STEP = 150;
	const context = getContext();
	const board = $derived(context.stateGameDerived.boardLayout());
	const u = $derived((board.width * board.scale) / 1000);
	let now = $state(0), raf = 0;
	const tick = (t: number) => {
		now = t;
		raf = bloomBoard.locked.length ? requestAnimationFrame(tick) : 0;
	};
	$effect(() => { if (bloomBoard.locked.length && !raf) raf = requestAnimationFrame(tick); });
	onDestroy(() => cancelAnimationFrame(raf));
	const lit = (i: number) => {
		if (!bloomBoard.locked.length) return dashLamp(i);
		if (bloomBoard.lockFadeAt) return Math.max(0, 1 - (now - bloomBoard.lockFadeAt) / 140);
		return Math.max(0, Math.min(1, (now - bloomBoard.lockedAt - 160 - i * STEP) / 90));
	};
	const red = $derived(bloomBoard.locked.length > 0);
	const blue = $derived(context.stateGame.hostess === 'jade');
	const lens = $derived(red ? 0xff2a1f : blue ? 0x36cbff : 0xffb534);
	function draw(g: PixiGraphics) {
		g.clear();
		for (const [i, x] of LAMPS.entries()) {
			const a = lit(i);
			if (a <= 0) continue;
			g.circle(x - 640, LY - 640, R).fill({ color: red ? 0xc4120c : lens, alpha: .8 * a });
			g.circle(x - 640, LY - 640, R * .74).fill({ color: lens, alpha: .9 * a });
			g.circle(x - 640, LY - 644, R * .39).fill({ color: red ? 0xffb59a : 0xfff7e5, alpha: .85 * a });
		}
	}
</script>

{#if red || garage.stops.some((_,i) => dashLamp(i)>0)}
	<Container x={board.x} y={board.y} scale={u} eventMode="none">
		<Graphics {draw} />
		{#each LAMPS as x, i (x)}
			{#if lit(i) > 0}
				<Sprite key="bloomGlow" anchor={.5} x={x - 640} y={LY - 640} width={115} height={107} tint={lens} alpha={.64 * lit(i)} blendMode="add" />
			{/if}
		{/each}
	</Container>
{/if}
