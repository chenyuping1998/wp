<script lang="ts">
	import { untrack } from 'svelte';
	import * as PIXI from 'pixi.js';
	import { Container, getContextApp, getContextParent, Sprite } from 'pixi-svelte';

	import { groundLayer } from './GroundLayer.svelte';
	import { liftLayer } from './LiftLayer.svelte';
	import SymbolArt from './SymbolArt.svelte';
	import SymbolValue from './SymbolValue.svelte';
	import SymbolWarp, { trackOf, warpOf, warpReady } from './SymbolWarp.svelte';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { idlePhase, idleScale } from '../game/idleBreathe';
	import { idleClock, useIdleClock } from '../game/idleClock.svelte';
	import { partCall } from '../game/partCall.svelte';
	import { isTurbo } from '../game/showClock';
	import { stateXstateDerived } from '../game/stateXstate';
	import { useStepBack } from '../game/stepBack.svelte';
	import { jamShow } from '../game/jamShow.svelte';
	import { cardKey, CARD_SHARE } from '../game/symbolCards';
	import { symbolIdleFrame, IDLE_SPECS } from '../game/symbolIdleMotion';
	import { landingBegins } from '../game/landingNow';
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
		/** the number on it, and how often it has changed */
		value?: number;
		raised?: number;
		/** a bag that has burst: nothing is in it that could kick */
		spent?: boolean;
		oncomplete?: () => void;
	};
	const props: Props = $props();

	const back = useStepBack(() => !!props.dim);
	/** a bag that goes off is drawn by components/JamSpray.svelte from its first moment until it lies there torn */
	const elsewhere = $derived(jamShow.phase !== 'off' && !!props.cell && jamShow.jars.some(({ reel, row }) => reel === props.cell!.reel && row === props.cell!.row));

	// ── standing: a breath of 1 %, and now and then its own small act (game/symbolIdleMotion.ts) ─────────────────
	const idling = $derived(!props.landing && !props.moving && !props.dim && back.amount < 0.01 && !!props.cell);
	const phase = $derived(props.cell ? idlePhase(props.cell.reel, props.cell.row) : 0);
	const idle = $derived(symbolIdleFrame(props.symbolName, idling && !props.spent ? idleClock.t : 0, idling && !props.spent ? phase : 0));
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
	const playsItself = $derived.by(() => {
		const spec = IDLE_SPECS[props.symbolName];
		const open = idling && !!spec?.drawn && idle.actU >= 0;
		if (open && !windowBefore) windowSeen = idle.actU * spec.actMs < 100 && untrack(() => stateXstateDerived.isIdle());
		windowBefore = open;
		return open && windowSeen && warpReady(warp, app.stateApp.loadedAssets);
	});
	// A part also answers the blow with which its stool becomes one more piece of a cabinet: the same act, once, whatever round is on.
	// Only a blow that comes while it stands here: `heard` is what had been before it came. Nothing waits for it.
	let heard = untrack(() => partCall.seq);
	let called = $state(false);
	$effect(() => {
		const { reel, seq } = partCall;
		if (seq === heard) return;
		heard = seq;
		const mine = untrack(() => props.symbolName === 'B' && props.cell?.reel === reel && warpReady(warp, app.stateApp.loadedAssets) && !playsItself);
		if (!mine) return;
		called = true;
		const over = setTimeout(() => (called = false), IDLE_SPECS.B.actMs);
		return () => {
			clearTimeout(over);
			called = false;
		};
	});
	const acting = $derived(playsItself || (called && idling));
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
		untrack(() => props.cell && landingBegins(props.cell, { name: props.symbolName, started, pace, weight }));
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

	// What swings out of its cell lies on the neighbours and on the board's frame, it does not vanish at the mask: while it acts,
	// and while it comes to rest in a cell at the edge of the board, the picture (the last thing in the cell) stands in a layer
	// of its own over the board. The other cells keep their places, and so do two that act side by side. A cell that moves does
	// neither: its picture is back under the mask before the first frame of the fall.
	const home = getContextParent().parent;
	const atEdge = $derived(!!props.cell && (props.cell.reel % (BOARD_DIMENSIONS.x - 1) === 0 || props.cell.row % (BOARD_DIMENSIONS.y - 1) === 0));
	const lifted = $derived(acting ? 'act' : atEdge && landing ? 'land' : null);
	$effect(() => {
		const layer = liftLayer();
		const picture = home.children.at(-1);
		if (!lifted || !layer || !picture) return;
		// where its cell is in this very picture: it still gives way under the blow, and one that acts from its first moment has not been put into its place yet
		const over = new PIXI.Container();
		over.onRender = () => void over.position.copyFrom(home.position);
		layer.addChild(over).addChild(picture);
		return () => {
			if (!home.destroyed && !picture.destroyed) home.addChild(picture);
			over.destroy();
		};
	});
	// its ground (the first thing in the cell) is drawn with all the others, under every picture
	$effect(() => {
		const layer = groundLayer();
		const ground = home.children[0];
		if (!layer || !ground) return;
		layer.attach(ground);
		return () => layer.detach(ground);
	});

	const card = $derived(cardKey(props.symbolName));
	const CARD = SYMBOL_SIZE * CARD_SHARE;
</script>

<Container>
	{#if card}
		<Sprite
			key={card}
			anchor={0.5}
			y={(landing?.dy ?? 0) * SYMBOL_SIZE * weight}
			width={CARD * at(landing?.scaleX ?? 1)}
			height={CARD * at(landing?.scaleY ?? 1)}
			alpha={back.alpha}
			tint={back.tint}
		/>
	{/if}
</Container>
{#if landing && !elsewhere}
	<Container x={landing.dx * SYMBOL_SIZE * weight} y={landing.dy * SYMBOL_SIZE * weight} rotation={landing.rotation * weight}>
		<Container scale={{ x: at(landing.scaleX), y: at(landing.scaleY) }}>
			<Container>
				<SymbolArt symbolInfo={props.symbolInfo} />
			</Container>
			<Container>
				<SymbolValue name={props.symbolName} value={props.value} raised={props.raised} />
			</Container>
			{#if landing.bloomAlpha > 0.01}
				<SymbolArt symbolInfo={props.symbolInfo} overlayTint={landing.bloomTint} overlayAlpha={landing.bloomAlpha * Math.min(1, weight)} />
			{/if}
		</Container>
	</Container>
{:else if !elsewhere}
	<Container
		x={idling ? idle.dx * SYMBOL_SIZE : 0}
		y={idling ? idle.dy * SYMBOL_SIZE : 0}
		rotation={idling ? idle.rotation : 0}
		scale={{ x: breath * (idling ? idle.scaleX : 1), y: breath * (idling ? idle.scaleY : 1) }}
		alpha={back.alpha}
		tint={back.tint}
	>
		<Container>
			{#if acting && warp}
				<SymbolWarp name={warp} track={trackOf(warp, 'idle')} size={SYMBOL_SIZE * props.symbolInfo.sizeRatios.width} />
			{:else}
				<SymbolArt symbolInfo={props.symbolInfo} />
			{/if}
		</Container>
		<!-- its number is never part of the act: it stands on top, in its place -->
		<SymbolValue name={props.symbolName} value={props.value} raised={props.raised} />
	</Container>
{/if}
