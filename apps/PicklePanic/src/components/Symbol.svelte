<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import SackBadge from './SackBadge.svelte';

	import SymbolSpine from './SymbolSpine.svelte';
	import SymbolSprite from './SymbolSprite.svelte';
	import LayeredSymbol from './LayeredSymbol.svelte';
	import SymbolMeshWin from './SymbolMeshWin.svelte';
	import WinCellFrame from './WinCellFrame.svelte';
	import { MESH_LANDS } from '../game/meshWin';
	import { getSymbolInfo } from '../game/utils';
	import type { SymbolState, RawSymbol } from '../game/types';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, PLATE_SCALE, JAR_LABEL_Y } from '../game/constants';
	import { idleLife, registerIdle, fidgetDone, FIDGET_NAMES } from '../game/idleLife.svelte';
	import { everyFrame } from '../game/frameLoop';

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
		// false for the padding tiles just outside the window: SymbolWrap draws them
		// (so a half-entered tile is not a hole) but they must not take an idle fidget
		inView?: boolean;
	};

	const props: Props = $props();
	const context = getContext();
	const symbolInfo = $derived(getSymbolInfo({ rawSymbol: props.rawSymbol, state: props.state }));
	const isSprite = $derived(symbolInfo.type === 'sprite');
	const isWin = $derived(props.state === 'win');
	// Symbols whose win is a deforming mesh (game/meshWin/*), the GoBananubis
	// method. The rest keep GB100's win moves (SymbolWinAnim) until they get one.
	// The inherited mesh wins contain miner-specific layers. Flat ink symbols
	// use the shared motion until their own print-style win rigs are authored.
	const isMeshWin = $derived(false);
	// The dynamite's landing is a mesh too (meshWin/landB.ts): the bundle hits
	// and squashes, the fuse whips and fizzes. SymbolMeshWin plays any spec;
	// this one reports the land complete instead of a win.
	const isMeshLand = $derived(props.state === 'land' && props.rawSymbol.name in MESH_LANDS);

	// Settled-board fidget (idleLife.svelte.ts): premiums and specials at rest put
	// themselves forward; the shared scheduler picks one at a time.
	const idleId = `s${Math.random().toString(36).slice(2)}`;
	const canFidget = $derived(
		(props.state === 'static' || props.state === 'postWinStatic') && isSprite && (props.inView ?? true) && FIDGET_NAMES.has(props.rawSymbol.name),
	);
	$effect(() => {
		if (canFidget) return registerIdle(idleId);
	});
	const fidgeting = $derived(canFidget && idleLife.featured === idleId);

	// WHOLE-CARD WIN POP (review 2026-11-18, 4.3/9 "symbol win animations could
	// be improved"). Filmed at 110 ms a frame, a win was a mustard ring plus the
	// scrim on the losers: the paper card never moved and the letter inside grew
	// a few percent, so the royals read as "lit", not as "won". The card now
	// pops out with the symbol — a dip, an overshoot to 1.2, a proud hold that
	// rocks, and a settle — with a flash on the paper as it lands. The frame is
	// inside the same container, so it rides along.
	let winMs = $state(-1);
	$effect(() => {
		if (!isWin) {
			winMs = -1;
			return;
		}
		const start = performance.now();
		winMs = 0;
		return everyFrame(() => {
			winMs = performance.now() - start;
		});
	});
	const cardPop = $derived.by(() => {
		const t = winMs;
		if (t < 0) return { s: 1, r: 0, flash: 0 };
		const ease = (p: number) => 1 - (1 - p) ** 3;
		let s = 1;
		if (t < 80) s = 1 - 0.05 * (t / 80);
		else if (t < 240) s = 0.95 + 0.25 * ease((t - 80) / 160);
		else if (t < 400) s = 1.2 - 0.08 * ((t - 240) / 160);
		else if (t < 1050) s = 1.12 + 0.018 * Math.sin(((t - 400) / 650) * Math.PI * 2);
		else if (t < 1250) s = 1.12 - 0.12 * ease((t - 1050) / 200);
		const rock = t >= 240 && t < 1150 ? 0.045 * Math.sin(((t - 240) / 455) * Math.PI) * Math.max(0, 1 - (t - 240) / 910) : 0;
		const flash = t >= 150 && t < 400 ? 0.32 * (1 - (t - 150) / 250) : 0;
		return { s, r: rock, flash };
	});
	const cardKey = $derived(props.rawSymbol.name==='H1'?'v8BackH1':props.rawSymbol.name==='H2'?'v8BackH2':props.rawSymbol.name==='S'?'v8BackS':'gbSymbolPaper');

</script>

{#snippet body(oncomplete: (() => void) | undefined)}
	{#if isMeshLand}
		<SymbolMeshWin
			{symbolInfo}
			symbolName={props.rawSymbol.name}
			spec={MESH_LANDS[props.rawSymbol.name]}
			showWinFrame={false}
			x={0}
			y={0}
			{oncomplete}
		/>
	{:else if isMeshWin}
		<SymbolMeshWin
			{symbolInfo}
			symbolName={props.rawSymbol.name}
			reel={props.reelIndex}
			showWinFrame={props.rawSymbol.name !== 'S'}
			x={0}
			y={0}
			{oncomplete}
		/>
	{:else if isSprite && isWin}
		<!-- Win state for sprite symbols: GB100's per-symbol win move -->
		<LayeredSymbol {symbolInfo} symbolName={props.rawSymbol.name} mode="win" {oncomplete}/>
	{:else if isSprite && props.state === 'land'}
		<LayeredSymbol {symbolInfo} symbolName={props.rawSymbol.name} mode="land" impact={props.impact} {oncomplete}/>
	{:else if fidgeting}
		{#key idleId}
			<LayeredSymbol {symbolInfo} symbolName={props.rawSymbol.name} mode="idle" oncomplete={() => fidgetDone(idleId)} />
		{/key}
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

<Container x={props.x ?? 0} y={props.y ?? 0} scale={cardPop.s} rotation={cardPop.r}>
		<!-- Shared menu-slip frame remains present in spin/land/win/static states. -->
		<Sprite key={cardKey} anchor={0.5} width={SYMBOL_SIZE * PLATE_SCALE} height={SYMBOL_SIZE * PLATE_SCALE} />
		<!-- always mounted: a conditionally mounted sprite is appended last in pixi
		     and would wash over the symbol instead of lighting the paper under it -->
		<Sprite key={cardKey} anchor={0.5} width={SYMBOL_SIZE * PLATE_SCALE} height={SYMBOL_SIZE * PLATE_SCALE} alpha={cardPop.flash} visible={cardPop.flash > 0} blendMode="add" />
	{@render body(props.oncomplete)}
	{#if isWin}
		<WinCellFrame size={SYMBOL_SIZE * 0.9} />
	{/if}
</Container>

{#if props.rawSymbol.prize}
	<!-- Pickle Jar value, in BET MULTIPLES as the maths sends it (5 = 5x bet).
	     The user asked for it to read at a glance (袋子的倍數太不明顯), so it is a
	     stamp, not loose type — see SackBadge. -->
	<SackBadge prize={props.rawSymbol.prize} x={props.x ?? 0} y={(props.y ?? 0) + SYMBOL_SIZE * JAR_LABEL_Y} />
{/if}
