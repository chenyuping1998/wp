<script lang="ts">
	import { untrack } from 'svelte';
	import * as PIXI from 'pixi.js';
	import { Container, getContextApp, getContextParent, Sprite } from 'pixi-svelte';

	import { underBig } from './BigWild.svelte';
	import { liftLayer } from './LiftLayer.svelte';
	import SymbolArt from './SymbolArt.svelte';
	import SymbolWarp, { trackOf, warpOf, warpReady } from './SymbolWarp.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { idlePhase, idleScale } from '../game/idleBreathe';
	import { idleClock, useIdleClock } from '../game/idleClock.svelte';
	import { isTurbo } from '../game/showClock';
	import { stateXstateDerived } from '../game/stateXstate';
	import { useStepBack } from '../game/stepBack.svelte';
	import { cardKey, CARD_SHARE } from '../game/symbolCards';
	import { symbolIdleFrame, IDLE_SPECS } from '../game/symbolIdleMotion';
	import { getSymbolLandMotion, LAND_MS, LAND_TURBO_PACE } from '../game/symbolLandMotion';
	import type { getSymbolInfo } from '../game/utils';

	/** A symbol that is not paying: falling, landing, standing. Its cell's ground stays level; the picture moves on it. */
	type Props = {
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		symbolName: string;
		moving?: boolean;
		landing?: boolean;
		/** 0 to 1.5: how heavily it hits */
		impact?: number;
		cell?: { reel: number; row: number };
		dim?: boolean;
		oncomplete?: () => void;
	};
	const props: Props = $props();

	const back = useStepBack(() => !!props.dim);

	// ── standing: a breath of 1 %, and now and then its own small act (game/symbolIdleMotion.ts) ─────────────────
	const idling = $derived(!props.landing && !props.moving && !props.dim && back.amount < 0.01 && !!props.cell);
	const phase = $derived(props.cell ? idlePhase(props.cell.reel, props.cell.row) : 0);
	const idle = $derived(symbolIdleFrame(props.symbolName, idling ? idleClock.t : 0, idling ? phase : 0));
	const breath = $derived(idling ? idleScale(idleClock.t, phase) : 1);
	$effect(() => {
		if (idling) return useIdleClock();
	});
	// The drawn act (house rule C1b) plays only if this sprite saw its window open while no round was running: the clock is
	// free running, and a cell that starts to idle inside its window would begin in the middle. It runs once, at its own
	// speed; the window is as long as the act (IDLE_SPECS `actMs`), and its last drawing is the resting picture.
	const app = getContextApp();
	const warp = $derived(warpOf(props.symbolInfo.assetKey));
	let windowBefore = false;
	let windowSeen = false;
	const acting = $derived.by(() => {
		const spec = IDLE_SPECS[props.symbolName];
		const open = idling && !!spec?.drawn && idle.actU >= 0;
		if (open && !windowBefore) windowSeen = idle.actU * spec.actMs < 100 && untrack(() => stateXstateDerived.isIdle() && !(props.cell && underBig(props.cell)));
		windowBefore = open;
		return open && windowSeen && warpReady(warp, app.stateApp.loadedAssets);
	});
	// What swings out of its cell lies on the neighbours and on the board's frame, it does not vanish under their ground or
	// at the mask: while it acts the picture (the last thing in the cell) stands in a layer of its own over the board. The
	// other cells keep their places, and so do two that act side by side. A cell that moves is not idling: its picture is
	// back under the mask before the first frame of the fall.
	const home = getContextParent().parent;
	$effect(() => {
		const layer = liftLayer();
		const picture = home.children.at(-1);
		if (!acting || !layer || !picture) return;
		const over = new PIXI.Container({ x: home.x, y: home.y });
		layer.addChild(over).addChild(picture);
		return () => {
			if (!home.destroyed && !picture.destroyed) home.addChild(picture);
			over.destroy();
		};
	});

	// ── landing (game/symbolLandMotion.ts): every symbol comes down in its own way, all of them in the same time ──
	const motion = $derived(getSymbolLandMotion(props.symbolName));
	/** ms since it touched down; -1 = not landing */
	let landT = $state(-1);
	const landing = $derived(landT >= 0 ? motion.frame(landT) : null);
	const weight = $derived(Math.max(0, Math.min(1.5, props.impact ?? 1)));
	const at = (v: number) => 1 + (v - 1) * weight;
	$effect(() => {
		if (!props.landing) return;
		const started = performance.now();
		const pace = untrack(isTurbo) ? LAND_TURBO_PACE : 1;
		let raf = requestAnimationFrame(function tick(now) {
			const t = Math.max(0, now - started) * pace;
			if (t < LAND_MS) {
				landT = t;
				raf = requestAnimationFrame(tick);
				return;
			}
			// at rest before it reports: the cell goes static on this call
			landT = -1;
			props.oncomplete?.();
		});
		return () => {
			cancelAnimationFrame(raf);
			landT = -1;
		};
	});

	const card = $derived(cardKey(props.symbolName));
	const CARD = SYMBOL_SIZE * CARD_SHARE;
</script>

<Container>
	{#if card}
		<Sprite
			key={card}
			anchor={0.5}
			width={CARD}
			height={CARD}
			alpha={back.alpha}
			tint={back.tint}
		/>
	{/if}
</Container>
{#if landing}
	<Container x={landing.dx * SYMBOL_SIZE * weight} y={landing.dy * SYMBOL_SIZE * weight} rotation={landing.rotation * weight}>
		<Container scale={{ x: at(landing.scaleX), y: at(landing.scaleY) }}>
			<Container>
				<SymbolArt symbolInfo={props.symbolInfo} />
			</Container>
			{#if landing.bloomAlpha > 0.01}
				<SymbolArt symbolInfo={props.symbolInfo} overlayTint={landing.bloomTint} overlayAlpha={landing.bloomAlpha * Math.min(1, weight)} />
			{/if}
		</Container>
	</Container>
{:else}
	<Container
		x={idling ? idle.dx * SYMBOL_SIZE : 0}
		y={idling ? idle.dy * SYMBOL_SIZE : 0}
		rotation={idling ? idle.rotation : 0}
		scale={{ x: breath * (idling ? idle.scaleX : 1), y: breath * (idling ? idle.scaleY : 1) }}
		alpha={back.alpha}
		tint={back.tint}
	>
		{#if acting && warp}
			<SymbolWarp name={warp} track={trackOf(warp, 'idle')} size={SYMBOL_SIZE * props.symbolInfo.sizeRatios.width} />
		{:else}
			<SymbolArt symbolInfo={props.symbolInfo} />
		{/if}
	</Container>
{/if}
