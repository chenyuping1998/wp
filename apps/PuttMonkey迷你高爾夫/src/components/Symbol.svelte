<script lang="ts">
	import { Container, Sprite, getContextApp } from 'pixi-svelte';
	import SymbolFlipWin, { hasFlipWin, hasIdleAct } from './SymbolFlipWin.svelte';
	import SymbolFrameAct from './SymbolFrameAct.svelte';
	import { hasFrameAct } from '../game/symbolFrameAct';
	import SackBadge, { ballFrame, ballStretch } from './SackBadge.svelte';
	import type { PointFrame, Pose, Rig } from '../game/meshWin/meshRig';
	import { collectedCellAlpha } from '../game/collectionPresentation.svelte';

	import SymbolSpine from './SymbolSpine.svelte';
	import SymbolSprite from './SymbolSprite.svelte';
	import SymbolWinAnim from './SymbolWinAnim.svelte';
	import SymbolMeshWin from './SymbolMeshWin.svelte';
	import { IDLES, MESH_LANDS, MESH_WINS, S_TEASE } from '../game/meshWin';
	import { idleCells } from '../game/idleDirector';
	import { BOARD_DIMENSIONS } from '../game/constants';
	import { getSymbolInfo } from '../game/utils';
	import type { SymbolState, RawSymbol } from '../game/types';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE } from '../game/constants';

	type Props = {
		x?: number;
		y?: number;
		reelIndex?: number;
		state: SymbolState;
		rawSymbol: RawSymbol;
		oncomplete?: () => void;
		loop?: boolean;
		// forwarded to SymbolSprite: reel speed 0..1, and how hard this symbol
		// lands (see ReelSymbol, which knows both the reel motion and the tier)
		blur?: number;
		impact?: number;
		/** the padded row on its reel: only cells in view idle */
		row?: number;
	};

	const props: Props = $props();
	const context = getContext();
	const symbolInfo = $derived(getSymbolInfo({ rawSymbol: props.rawSymbol, state: props.state }));
	const isSprite = $derived(symbolInfo.type === 'sprite');
	const isWin = $derived(props.state === 'win');
	// Symbols whose win is a deforming mesh (game/meshWin/*, 2026-10-09): the
	// card stays still and the painting — or the royal's letter — leaps off it.
	// Anything without a rig keeps GB100's whole-tile win move (SymbolWinAnim).
	const isMeshWin = $derived(isWin && props.rawSymbol.name in MESH_WINS);
	// The high symbols' Blender acts (2026-11-22, SymbolFlipWin): when the atlas
	// is loaded the win and the idle act play from it; the mesh is the fallback.
	const app = getContextApp();
	const isFlipWin = $derived(isWin && hasFlipWin(app.stateApp.loadedAssets, props.rawSymbol.name));
	// The drawn acts (2026-12-05, game/symbolFrameAct.ts) come first: eight
	// hand-drawn cels for the landing (2x), the idle and the win of H1-H4, W, S
	// and the prize ball. The Blender and mesh acts stay as the fallback.
	const frameAct = $derived(hasFrameAct(app.stateApp.loadedAssets, props.rawSymbol.name));
	const isFrameWin = $derived(isWin && frameAct);
	const isFrameLand = $derived(props.state === 'land' && frameAct);
	const flipIdle = $derived(hasIdleAct(app.stateApp.loadedAssets, props.rawSymbol.name));
	const lowLetter = $derived(({ L1: 'A', L2: 'K', L3: 'Q', L4: 'J', L5: '10' } as Record<string, string>)[props.rawSymbol.name]);
	// The paintings land through their mesh (meshWin/lands.ts): the body
	// squashes on its card and the loose part reacts. SymbolMeshWin plays any
	// spec; this one reports the land complete instead of a win.
	const isMeshLand = $derived(props.state === 'land' && props.rawSymbol.name in MESH_LANDS);

	// THE IDLE ACT (game/meshWin/idles.ts, GoBananasBoat's method): while this
	// cell sits settled and in view it is on the idle director's register
	// (game/idleDirector.ts), and when it is picked it plays a small act through
	// its own mesh in place of the sprite. Anything that moves the cell — a spin,
	// a landing, a win — takes it off the register at once. A prize ball's badge
	// receives the same mesh pose, so its value follows the gentle idle roll.
	let idleAct = $state<{ id: number } | null>(null);
	let idleId = 0;

	// THE SCATTER'S TELL (meshWin/acts.ts S_TEASE, 2026-10-23): while any reel
	// is held for the feature, every golden flag already standing on the board
	// trembles, harder and harder, and lets go. It is played again for as long
	// as the tease lasts; each pass ends on the drawing, so whenever the tease
	// stops the flag finishes its pass and is still.
	const teasing = $derived(context.stateGame.board.some((reel) => reel.reelState.anticipating));
	const teaseable = $derived(
		isSprite &&
			props.rawSymbol.name === 'S' &&
			props.state === 'static' &&
			(props.blur ?? 0) <= 0.01 &&
			props.row !== undefined &&
			props.row >= 1 &&
			props.row <= BOARD_DIMENSIONS.y,
	);
	let teaseAct = $state<{ id: number } | null>(null);
	let teaseId = 0;
	$effect(() => {
		if (teasing && teaseable && !teaseAct) teaseAct = { id: ++teaseId };
	});
	const teaseDone = () => {
		teaseAct = teasing && teaseable ? { id: ++teaseId } : null;
	};
	const idleable = $derived(
		isSprite &&
			props.state === 'static' &&
			(props.blur ?? 0) <= 0.01 &&
			props.row !== undefined &&
			props.row >= 1 &&
			props.row <= BOARD_DIMENSIONS.y &&
			props.rawSymbol.name in IDLES &&
			!teasing,
	);
	$effect(() => {
		if (!idleable) {
			idleAct = null;
			return;
		}
		return idleCells.add({
			name: props.rawSymbol.name,
			play: () => {
				if (idleAct) return false;
				idleAct = { id: ++idleId };
				return true;
			},
		});
	});

	// EVERY SYMBOL REACTS TO ITS STOP (2026-11-22, user: 停輪時每個圖案做動作，即使沒得分 —
	// so a reviewer sees the board come alive on every spin, not only on a win). As a
	// cell's landing hands back to the still sprite it plays its idle act at once
	// (SymbolFlipWin's Blender idle for the high symbols, the mesh idle for the rest),
	// a little later row by row so a reel reads as a ripple, not a stamp. A win on the
	// cell takes over at once (idleable goes false and clears the act).
	let lastState: SymbolState | undefined;
	$effect(() => {
		const s = props.state;
		const was = lastState;
		lastState = s;
		if (was !== 'land' || s !== 'static') return;
		// a drawn landing already was this symbol's reaction: no second act on top
		if (frameAct) return;
		const timer = setTimeout(() => {
			if (idleable && !idleAct) idleAct = { id: ++idleId };
		}, 40 + (props.row ?? 0) * 55);
		return () => clearTimeout(timer);
	});

	// While the ball plays through its mesh, the value printed on it follows.
	let ballPose = $state<PointFrame | null>(null);
	const onballpose = $derived(
		props.rawSymbol.prize ? (rig: Rig, pose: Pose) => (ballPose = ballFrame(rig, pose)) : undefined,
	);
	const frameOn = $derived(isFrameLand || !!(idleAct && idleable && frameAct));
	const meshOn = $derived(frameOn || isMeshLand || !!(teaseAct && teaseable) || !!(idleAct && idleable) || isMeshWin);
	// a spinning reel stretches the sprite (SymbolSprite's motion blur)
	const spinBlur = $derived(props.state === 'spin' ? (props.blur ?? 1) : 0);
	const ballAt = $derived(meshOn ? ballPose : spinBlur > 0.01 && isSprite ? ballStretch(1 + 0.3 * spinBlur) : null);
</script>

{#snippet body(oncomplete: (() => void) | undefined)}
	{#if isFrameLand}
		<SymbolFrameAct {symbolInfo} symbolName={props.rawSymbol.name} mode="land" {oncomplete} onbadge={(f) => (ballPose = f)} />
	{:else if isMeshLand}
		<SymbolMeshWin
			{symbolInfo}
			symbolName={props.rawSymbol.name}
			spec={MESH_LANDS[props.rawSymbol.name]}
			showWinFrame={false}
			fixedSpeed
			x={0}
			y={0}
			{oncomplete}
			onpose={onballpose}
		/>
	{:else if teaseAct && teaseable}
		{#key teaseAct.id}
			<SymbolMeshWin
				{symbolInfo}
				symbolName={props.rawSymbol.name}
				spec={S_TEASE}
				showWinFrame={false}
				fixedSpeed
				x={0}
				y={0}
				oncomplete={teaseDone}
			/>
		{/key}
	{:else if idleAct && idleable && frameAct}
		{#key idleAct.id}
			<SymbolFrameAct {symbolInfo} symbolName={props.rawSymbol.name} mode="idle" oncomplete={() => (idleAct = null)} onbadge={(f) => (ballPose = f)} />
		{/key}
	{:else if idleAct && idleable && flipIdle}
		{#key idleAct.id}
			<SymbolFlipWin {symbolInfo} symbolName={props.rawSymbol.name} idle oncomplete={() => (idleAct = null)} />
		{/key}
	{:else if idleAct && idleable}

		{#key idleAct.id}
			<SymbolMeshWin
				{symbolInfo}
				symbolName={props.rawSymbol.name}
				spec={IDLES[props.rawSymbol.name]}
				showWinFrame={false}
				x={0}
				y={0}
				oncomplete={() => (idleAct = null)}
				onpose={onballpose}
			/>
		{/key}
	{:else if isFrameWin}
		<SymbolFrameAct
			{symbolInfo}
			symbolName={props.rawSymbol.name}
			mode="win"
			motionRate={stateGame.winMotionRates[`${props.reelIndex},${props.row}`]}
			startedAt={stateGame.winActStarts[`${props.reelIndex},${props.row}`]}
			hitAt={stateGame.winActHits[`${props.reelIndex},${props.row}`]}
			showWinFrame={props.rawSymbol.name !== 'S'}
			{oncomplete}
		/>
	{:else if isFlipWin}
		<SymbolFlipWin
			{symbolInfo}
			symbolName={props.rawSymbol.name}
			motionRate={stateGame.winMotionRates[`${props.reelIndex},${props.row}`]}
			startedAt={stateGame.winActStarts[`${props.reelIndex},${props.row}`]}
			hitAt={stateGame.winActHits[`${props.reelIndex},${props.row}`]}
			showWinFrame={props.rawSymbol.name !== 'S'}
			{oncomplete}
		/>
	{:else if isMeshWin}

		<SymbolMeshWin
			{symbolInfo}
			symbolName={props.rawSymbol.name}
			reel={props.reelIndex}
			motionRate={stateGame.winMotionRates[`${props.reelIndex},${props.row}`]}
			startedAt={stateGame.winActStarts[`${props.reelIndex},${props.row}`]}
			hitAt={stateGame.winActHits[`${props.reelIndex},${props.row}`]}
			showWinFrame={props.rawSymbol.name !== 'S'}
			x={0}
			y={0}
			{oncomplete}
		/>
	{:else if isSprite && isWin}
		<!-- Win state for sprite symbols: GB100's per-symbol win move -->
		<SymbolWinAnim {symbolInfo} symbolName={props.rawSymbol.name}  x={0} y={0} {oncomplete} />
	{:else if isSprite}
		<SymbolSprite
			{symbolInfo}
			x={0}
			y={0}
			blur={props.state === 'spin' ? (props.blur ?? 1) : 0}
			landing={props.state === 'land'}
			impact={props.impact}
			{oncomplete}
		/>
	{:else}
		<SymbolSpine
			loop={props.loop}
			{symbolInfo}
			x={0}
			y={0}
			listener={{
				complete: oncomplete,
				event: (_, event) => {
					if (event.data?.name === 'wildExplode') {
						context.eventEmitter?.broadcast({ type: 'soundOnce', name: 'sfx_wild_explode' });
					}
				},
			}}
		/>
	{/if}
{/snippet}

<Container x={props.x ?? 0} y={props.y ?? 0} alpha={collectedCellAlpha(props.reelIndex,props.row)}>
	{#if !lowLetter}
		<!-- Shared menu-slip frame remains present in spin/land/win/static states. -->
		<Sprite key={props.rawSymbol.name==='H1'?'v8BackH1':props.rawSymbol.name==='H2'?'v8BackH2':props.rawSymbol.name==='S'?'v8BackS':'gbSymbolPaper'} anchor={0.5} width={SYMBOL_SIZE} height={SYMBOL_SIZE} />
	{/if}
	{@render body(props.oncomplete)}
</Container>

{#if props.rawSymbol.prize}
	<!-- Keep the value centred on the white golf ball. -->
	<SackBadge prize={props.rawSymbol.prize} x={props.x ?? 0} y={props.y ?? 0} alpha={collectedCellAlpha(props.reelIndex,props.row)} landing={props.state === 'land'} frame={ballAt} />
{/if}
