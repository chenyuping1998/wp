<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import { stateBet } from 'state-shared';
	import { SYMBOL_SIZE } from '../game/constants';
	import { getSymbolInfo } from '../game/utils';
	import { getContext } from '../game/context';
	import { tumbleTiming } from '../game/animationTimeline';
	import { clamp01, winScale, symbolPose } from '../game/symbolMotion';
	import SymbolArtMesh from './SymbolArtMesh.svelte';
	import SymbolActShine from './SymbolActShine.svelte';
	import type { FrameCanvas } from '../game/symbolFrameAct';

	/**
	 * A winner acting for the whole mark (天使奧丁: gold frame 1.47 s + the symbol's own win
	 * animation 1.43 s, then it turns to light and bursts — TumbleLayer).
	 *
	 * Review 2026-11-12, "Poor animations" x2: this used to be Medusa's petrify reskinned — a
	 * 2-5 % wobble for 0.76 s, then the symbol washed pale under a teal spiral. Now the winner
	 * keeps its colours and acts for the full mark: a pop to 1.22x with a hop, a rock and a
	 * breathe while the amount floats out, two shine sweeps, and a warm glow behind it that
	 * swells with the pop and again as it gathers before the burst.
	 */
	import { cardKey, CARD_SIZE } from '../game/symbolCards';
	type Props = { x?: number; y?: number; name: string; symbolInfo: ReturnType<typeof getSymbolInfo>; oncomplete?: () => void; petrify?: boolean;
		// HAND-DRAWN WIN ACT (Stone 2026-11-20, game/symbolFrameAct.ts): for H1-H5 / S the drawings play INSTEAD of the
		// mesh warp; Symbol.svelte runs the act clock (keyed to the cell) and passes the drawing to show, its canvas,
		// any drawing of the act (what the hidden drawing sprite holds), the act's pop, and how long the act still runs.
		actKey?: string | null; actCanvas?: FrameCanvas; actFirst?: string; actPop?: number; actLeft?: () => number };
	const props: Props = $props(), context = getContext();
	const timing = tumbleTiming({ chain: context.stateGame.tumbleChain, turbo: stateBet.isTurbo, turboLevel: stateBet.turboLevel });
	// a scatter that pays acts briefly on its own; a tumble winner acts for the whole mark
	const scatter = props.petrify === false;
	const duration = scatter ? 360 : timing.markMs;
	// drawn: no mesh, the drawings (and the resting sprite between / after them, never both at once)
	const drawn = !!(props.actCanvas && props.actFirst);
	// A drawn Scatter's pay lasts as long as its act (was the 360 ms mesh act): 633 ms normal, 450 ms turbo (from the
	// start; less when it carries on a landing act). Capped so a lost clock cannot hold the round.
	const SCATTER_ACT_CAP_MS = 1200;
	let elapsed = $state(0);
	onMount(() => {
		if (!scatter) props.oncomplete?.(); // ScatterWins owns the shared hold.
		let raf = 0, done = false;
		const start = performance.now();
		const finish = () => { if (!done) { done = true; if (scatter) props.oncomplete?.(); } };
		const scatterDone = (now: number) => now - start >= SCATTER_ACT_CAP_MS || (now - start >= 50 && !(props.actLeft?.() ?? 0));
		const tick = (now: number) => {
			elapsed = Math.max(0, Math.min(duration, now - start));
			if (scatter && drawn) { if (scatterDone(now)) finish(); else raf = requestAnimationFrame(tick); return; }
			if (elapsed < duration) raf = requestAnimationFrame(tick); else finish();
		};
		raf = requestAnimationFrame(tick);
		const fallback = setTimeout(finish, (scatter && drawn ? SCATTER_ACT_CAP_MS : duration) + 100);
		return () => { done = true; cancelAnimationFrame(raf); clearTimeout(fallback); };
	});
	const action = $derived(clamp01(elapsed / duration));
	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);
	// The drawings replace only the local mesh deformation. The full-mark hop,
	// rock, breathing and final gather still follow Pearl Storm's win envelope.
	const pose = $derived(symbolPose(props.name, action));
	const winCard = cardKey(props.name, true);
	// the glow: in with the pop, a slow breathe, and up again as the symbol gathers
	const glow = $derived(
		scatter ? 0 : clamp01(action / 0.1) * (0.4 + 0.12 * Math.sin(action * Math.PI * 4)) + clamp01((action - 0.8) / 0.2) * 0.25,
	);
</script>

<Container x={props.x} y={props.y}>
		<Sprite
			key="fxGlow"
			anchor={0.5}
			width={SYMBOL_SIZE * 1.3 * winScale(action)}
			height={SYMBOL_SIZE * 1.3 * winScale(action)}
			tint={0xffd77a}
			blendMode="add"
			alpha={glow}
		/>
	{#if winCard}
		<!-- the lit card stays put under the acting totem (game/symbolCards.ts) -->
		<Sprite key={winCard} anchor={0.5} width={CARD_SIZE} height={CARD_SIZE} />
	{/if}
	{#if drawn && props.actCanvas && props.actFirst}
		<!-- One picture on the cell: the drawing, or the resting sprite before / after it, never both and never a warp
		     copy. The winner keeps its pop (a whole-sprite scale, not a warp) and its glow; a Scatter only the act's pop. -->
		<Container x={pose.x * width} y={pose.y * height} rotation={pose.rotation}
			scale={{ x: pose.sx * (1 + (props.actPop ?? 0)), y: pose.sy * (1 + (props.actPop ?? 0)) }}>
			<Sprite anchor={0.5} key={props.symbolInfo.assetKey} {width} {height} visible={!props.actKey} />
			<Sprite
				key={props.actKey ?? props.actFirst}
				anchor={{ x: props.actCanvas.ax, y: props.actCanvas.ay }}
				width={width * props.actCanvas.w}
				height={height * props.actCanvas.h}
				visible={!!props.actKey}
			/>
			<SymbolActShine assetKey={props.actKey ?? props.symbolInfo.assetKey}
				canvas={props.actKey ? props.actCanvas : undefined} {width} {height}
				progress={action} alpha={pose.glint} />
		</Container>
	{:else}
		<SymbolArtMesh name={props.name} assetKey={props.symbolInfo.assetKey} progress={action} {width} {height} />
	{/if}
</Container>
