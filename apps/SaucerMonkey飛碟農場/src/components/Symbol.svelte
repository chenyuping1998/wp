<script lang="ts">
	import { Container, Sprite, getContextApp } from 'pixi-svelte';
	import SymbolFlipWin, { hasFlipWin, hasIdleAct } from './SymbolFlipWin.svelte';
	import SymbolCelAct, { hasCelAct } from './SymbolCelAct.svelte';
	import SackBadge, { tagFrame, tagStretch } from './SackBadge.svelte';
	import type { PointFrame, Pose, Rig } from '../game/meshWin/meshRig';
	import { collectedCellAlpha } from '../game/collectionPresentation.svelte';

	import SymbolSpine from './SymbolSpine.svelte';
	import SymbolSprite from './SymbolSprite.svelte';
	import SymbolWinAnim from './SymbolWinAnim.svelte';
	import SymbolMeshWin from './SymbolMeshWin.svelte';
	import { IDLES, MESH_LANDS, MESH_WINS } from '../game/meshWin';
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
	// The drawn acts (2026-12-05, SymbolCelAct, user: 獎圖動態用逐格、動態大一點) take
	// the win over from the Blender / mesh ones when their atlas is loaded.
	const isCelWin = $derived(isWin && hasCelAct(app.stateApp.loadedAssets, props.rawSymbol.name));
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
	// a landing, a win — takes it off the register at once. The prize cow idles
	// too: her value tag rides the mesh's tag bone (SackBadge.tagFrame).
	let idleAct = $state<{ id: number; stop?: boolean } | null>(null);
	let idleId = 0;
	const idleable = $derived(
		isSprite &&
			props.state === 'static' &&
			(props.blur ?? 0) <= 0.01 &&
			props.row !== undefined &&
			props.row >= 1 &&
			props.row <= BOARD_DIMENSIONS.y &&
			props.rawSymbol.name in IDLES,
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
		const timer = setTimeout(() => {
			if (idleable && !idleAct) idleAct = { id: ++idleId, stop: true };
		}, 40 + (props.row ?? 0) * 55);
		return () => clearTimeout(timer);
	});

	// While the cow plays through her mesh, the tag drawn over her follows it.
	let tagPose = $state<PointFrame | null>(null);
	const ontagpose = $derived(
		props.rawSymbol.prize ? (rig: Rig, pose: Pose) => (tagPose = tagFrame(rig, pose)) : undefined,
	);
	// The cow never pays, so her drawn act (the MOO) is her stop reaction instead;
	// the idle director's later picks keep the small mesh idle (a drawn loop boils).
	const celStop = $derived(!!(idleAct?.stop && idleable) && props.rawSymbol.name === 'P' && hasCelAct(app.stateApp.loadedAssets, 'P'));
	const meshOn = $derived(isMeshLand || (!!(idleAct && idleable) && !celStop) || (isMeshWin && !isCelWin));
	// a spinning reel stretches the sprite (SymbolSprite's motion blur)
	const spinBlur = $derived(props.state === 'spin' ? (props.blur ?? 1) : 0);
	const tagAt = $derived(meshOn ? tagPose : spinBlur > 0.01 && isSprite ? tagStretch(1 + 0.3 * spinBlur) : null);
</script>

{#snippet body(oncomplete: (() => void) | undefined)}
	{#if isMeshLand}
		<SymbolMeshWin
			{symbolInfo}
			symbolName={props.rawSymbol.name}
			spec={MESH_LANDS[props.rawSymbol.name]}
			showWinFrame={false}
			fixedSpeed
			x={0}
			y={0}
			{oncomplete}
			onpose={ontagpose}
		/>
	{:else if celStop && idleAct}
		{#key idleAct.id}
			<!-- her tag stays on the collar: the drawings keep it from the game art, so no hop -->
			<SymbolCelAct {symbolInfo} symbolName={props.rawSymbol.name} idle hop={0} oncomplete={() => (idleAct = null)} />
		{/key}
	{:else if idleAct && idleable && flipIdle}
		{#key idleAct.id}
			<SymbolFlipWin {symbolInfo} symbolName={props.rawSymbol.name} idle oncomplete={() => (idleAct = null)} />
		{/key}
	{:else if idleAct && idleable}
		{#if lowLetter}
			<Sprite anchor={0.5} key={symbolInfo.assetKey} width={SYMBOL_SIZE * symbolInfo.sizeRatios.width} height={SYMBOL_SIZE * symbolInfo.sizeRatios.height} />
		{/if}
		{#key idleAct.id}
			<SymbolMeshWin
				{symbolInfo}
				symbolName={props.rawSymbol.name}
				spec={IDLES[props.rawSymbol.name]}
				letter={lowLetter}
				showWinFrame={false}
				x={0}
				y={0}
				oncomplete={() => (idleAct = null)}
				onpose={ontagpose}
			/>
		{/key}
	{:else if isCelWin}
		<SymbolCelAct {symbolInfo} symbolName={props.rawSymbol.name} motionRate={stateGame.winMotionRates[`${props.reelIndex},${props.row}`]} startedAt={stateGame.winActStarts[`${props.reelIndex},${props.row}`]}
			hitAt={stateGame.winActHits[`${props.reelIndex},${props.row}`]} showWinFrame={props.rawSymbol.name !== 'S'} {oncomplete} />
	{:else if isFlipWin}
		<SymbolFlipWin {symbolInfo} symbolName={props.rawSymbol.name} motionRate={stateGame.winMotionRates[`${props.reelIndex},${props.row}`]} startedAt={stateGame.winActStarts[`${props.reelIndex},${props.row}`]}
			hitAt={stateGame.winActHits[`${props.reelIndex},${props.row}`]} showWinFrame={props.rawSymbol.name !== 'S'} {oncomplete} />
	{:else if isMeshWin}
		{#if lowLetter}
			<!-- the royal's label stays put; only its letter leaps -->
			<Sprite anchor={0.5} key={symbolInfo.assetKey} width={SYMBOL_SIZE * symbolInfo.sizeRatios.width} height={SYMBOL_SIZE * symbolInfo.sizeRatios.height} />
		{/if}
		<SymbolMeshWin
			{symbolInfo}
			symbolName={props.rawSymbol.name}
			letter={lowLetter}
			reel={props.reelIndex}
			motionRate={stateGame.winMotionRates[`${props.reelIndex},${props.row}`]}
			startedAt={stateGame.winActStarts[`${props.reelIndex},${props.row}`]}
			hitAt={stateGame.winActHits[`${props.reelIndex},${props.row}`]}
			showWinFrame={props.rawSymbol.name !== 'S'}
			x={0}
			y={0}
			{oncomplete}
			onpose={ontagpose}
		/>
	{:else if isSprite && isWin}
		<!-- Win state for sprite symbols: GB100's per-symbol win move -->
		<SymbolWinAnim {symbolInfo} symbolName={props.rawSymbol.name} letter={lowLetter} x={0} y={0} {oncomplete} />
	{:else if isSprite}
		<SymbolSprite
			{symbolInfo}
			x={0}
			y={0}
			blur={props.state === 'spin' ? (props.blur ?? 1) : 0}
			landing={props.state === 'land'}
			impact={props.impact}
			letter={lowLetter}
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
	<!-- Keep the value registered to the prize art's own blank label. -->
	<SackBadge prize={props.rawSymbol.prize} x={props.x ?? 0} y={props.y ?? 0} alpha={collectedCellAlpha(props.reelIndex,props.row)} landing={props.state === 'land'} frame={tagAt} />
{/if}
