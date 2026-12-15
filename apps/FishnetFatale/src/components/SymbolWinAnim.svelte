<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import { stateBet } from 'state-shared';
	import { SYMBOL_SIZE } from '../game/constants';
	import { getSymbolInfo } from '../game/utils';
	import { getContext } from '../game/context';
	import { tumbleTiming } from '../game/animationTimeline';
	import { clamp01, winScale } from '../game/symbolMotion';
	import SymbolArtMesh from './SymbolArtMesh.svelte';
	import { SYMBOL_INFO_MAP } from '../game/constants';
	import { hasFrameAct, frameActKey, frameActMs, frameActPace, frameActRunningSince, noteFrameActStart } from '../game/symbolFrameAct';
	import { cardKey } from '../game/symbolCards';

	/**
	 * A winner acting for the whole mark (天使奧丁: gold frame 1.47 s + the symbol's own win
	 * animation 1.43 s, then it turns to light and bursts — TumbleLayer).
	 *
	 * Review 2026-11-12, "Poor animations" x2: this used to be Medusa's petrify reskinned — a
	 * 2-5 % wobble for 0.76 s, then the symbol washed pale under a teal spiral. Now the winner
	 * keeps its colours and acts for the full mark: a pop to 1.22x with a hop, a rock and a
	 * breathe while the amount floats out, two shine sweeps, and a warm glow behind it that
	 * swells with the pop and again as it gathers before the burst.
	 *
	 * 2026-11-19 (house rule C1b): H1-H4 and S open the win with their hand-drawn frame act
	 * (game/symbolFrameAct.ts) — the drawings replace the texture inside the same mesh, so the pop, the
	 * shine and the deformation act on the drawing. A tumble winner's act fits inside the mark (squeezed in
	 * turbo, where the mark is 240 ms); it always ends on the resting art before the burst.
	 * The Scatter: its win used to swap to s_open.png for 360 ms. The act's peak drawing IS the flared star,
	 * so while the act runs the drawings replace s_open, and the win lasts as long as the act (the open file is
	 * only drawn for a symbol with no act). If the stone's landing act is still running when the win starts, the
	 * win continues it rather than cutting back to drawing 2.
	 */
	type Props = { rawSymbol?: object; x?: number; y?: number; name: string; symbolInfo: ReturnType<typeof getSymbolInfo>; oncomplete?: () => void; petrify?: boolean };
	const props: Props = $props(), context = getContext();
	const timing = tumbleTiming({ chain: context.stateGame.tumbleChain, turbo: stateBet.isTurbo, turboLevel: stateBet.turboLevel });
	// a scatter that pays acts briefly on its own; a tumble winner acts for the whole mark
	const scatter = props.petrify === false;
	const drawn = hasFrameAct(props.name);
	const mountedAt = performance.now();
	// the act on this symbol: continued if one is already running (the stone's landing act), else from now
	const actStart = (drawn && props.rawSymbol ? frameActRunningSince(props.rawSymbol, props.name, mountedAt) : null) ?? mountedAt;
	if (drawn && props.rawSymbol) noteFrameActStart(props.rawSymbol, actStart);
	const duration = scatter ? Math.max(360, drawn ? actStart + frameActMs(props.name) - mountedAt : 0) : timing.markMs;
	// a tumble winner's act must be over before the burst at the end of the mark
	const actPace = scatter ? 1 : frameActPace(props.name, timing.markMs * 0.9);
	const restKey = (SYMBOL_INFO_MAP as Record<string, { static: { assetKey: string } }>)[props.name]?.static.assetKey;
	let elapsed = $state(0);
	onMount(() => {
		if (!scatter) props.oncomplete?.(); // ScatterWins owns the shared hold.
		let raf = 0, done = false;
		const start = mountedAt;
		const finish = () => { if (!done) { done = true; if (scatter) props.oncomplete?.(); } };
		const tick = (now: number) => { elapsed = Math.min(duration, now - start); if (elapsed < duration) raf = requestAnimationFrame(tick); else finish(); };
		raf = requestAnimationFrame(tick);
		const fallback = setTimeout(finish, duration + 100);
		return () => { done = true; cancelAnimationFrame(raf); clearTimeout(fallback); };
	});
	const action = $derived(clamp01(elapsed / duration));
	// the drawing for this frame; after the act the RESTING art (never s_open: the act already showed the flared star)
	const actKey = $derived(drawn ? frameActKey(props.name, mountedAt + elapsed - actStart, actPace) : null);
	const artKey = $derived(actKey ?? (drawn && restKey ? restKey : props.symbolInfo.assetKey));
	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);
	// 12-15 (C7): the lit card stays put under the acting winner (game/symbolCards.ts); only a win lights a cell
	const winCard = cardKey(props.name, true);
	// the glow: in with the pop, a slow breathe, and up again as the symbol gathers
	const glow = $derived(
		scatter ? 0 : clamp01(action / 0.1) * (0.4 + 0.12 * Math.sin(action * Math.PI * 4)) + clamp01((action - 0.8) / 0.2) * 0.25,
	);
	// Review 2026-11-19 ("symbol win animations could be improved"): the pop throws a ring of gold and
	// turquoise sparks out past the tile edge, so every winner reads as a hit, not only the highs with a
	// drawn act. Fixed 560 ms (not a share of the mark) so turbo and long marks spark alike.
	// Self-check 12-14 (AI-feel audit): ten gold/blue clip-art stars sprayed from the tile's centre sat right on the
	// art and read as stock sparkle. Now seven rhinestone glints in the show's own ice-white and turquoise (the win
	// frame's stones), smaller, born at the tile's edge and thrown outward, so the face of the symbol stays clean.
	const SPARK_MS = 620, SPARKS = 7;
	const seed = ((props.x ?? 0) * 7.13 + (props.y ?? 0) * 3.71) % 6.283;
	const sparks = Array.from({ length: SPARKS }, (_, i) => {
		const a = seed + (i / SPARKS) * Math.PI * 2 + Math.sin(i * 12.9898 + seed) * 0.25;
		return { a, reach: 0.3 + 0.22 * ((i * 37) % 7) / 6, size: 0.2 + 0.1 * ((i * 53) % 5) / 4, tint: i % 3 === 2 ? 0x5fe3d6 : 0xe8f6ff, spin: i % 2 ? 1 : -1 };
	});
	// inside the mark: a turbo mark (240 ms) runs the whole burst faster instead of freezing it half-way
	const sparkMs = Math.min(SPARK_MS, duration);
	const sparkT = $derived(scatter ? 1 : clamp01(elapsed / sparkMs));
	const sparkOut = $derived(1 - (1 - sparkT) ** 3);
</script>

<Container x={props.x} y={props.y}>
	{#if glow > 0}
		<Sprite
			key="fxGlow"
			anchor={0.5}
			width={SYMBOL_SIZE * 1.3 * winScale(action)}
			height={SYMBOL_SIZE * 1.3 * winScale(action)}
			tint={0xffd77a}
			blendMode="add"
			alpha={glow}
		/>
	{/if}
	{#if winCard}
		<Sprite key={winCard} anchor={0.5} {width} {height} />
	{/if}
	<SymbolArtMesh name={props.name} assetKey={artKey} progress={action} {width} {height} />
	{#each sparks as s}
		<Sprite
			key="fxStar"
			anchor={0.5}
			x={Math.cos(s.a) * SYMBOL_SIZE * (0.5 + s.reach * sparkOut)}
			y={Math.sin(s.a) * SYMBOL_SIZE * (0.5 + s.reach * sparkOut) + SYMBOL_SIZE * 0.12 * sparkT * sparkT}
			width={SYMBOL_SIZE * s.size * (1.2 - 0.7 * sparkT)}
			height={SYMBOL_SIZE * s.size * (1.2 - 0.7 * sparkT)}
			rotation={s.spin * sparkT * 2.4}
			tint={s.tint}
			blendMode="add"
			alpha={sparkT >= 1 ? 0 : 0.85 * clamp01(sparkT / 0.08) * (1 - sparkT) ** 1.3}
		/>
	{/each}
</Container>
