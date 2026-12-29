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
	import { SYMBOL_SIZE, PLATE_SCALE, JAR_LABEL_Y, jarPresentationTier } from '../game/constants';
	import { idleLife, registerIdle, fidgetDone, FIDGET_NAMES } from '../game/idleLife.svelte';
	import { everyFrame } from '../game/frameLoop';
	import { stateBet } from 'state-shared';
	import { untrack } from 'svelte';
	import { FRAME_ACTS, LAND_ACTS, actOf, startAct, clearAct as clearActClock, frameActAt, frameActPop, frameActMs, WIN_ONLY_ACTS } from '../game/symbolFrameAct';
	import { winReplay } from '../game/winReplayClock';
	import { liveActCells } from '../game/frameActLive.svelte';
	import { stateXstateDerived } from '../game/stateXstate';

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
		// the board cell (ReelSymbol's reelSymbol): the frame act's clock is keyed to it, so it survives the
		// component swap between the board layer and the win layer (game/symbolFrameAct.ts)
		cell?: object;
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
	// HAND-DRAWN FRAME ACT (house rule C1b, game/symbolFrameAct.ts). Started by: the settled-board fidget (the
	// idleLife scheduler picks one cell at a time, as before, and the act replaces the part-layer fidget), a win
	// (unless an act is already running on the cell: a Scatter that landed and wins at once is not restarted), and
	// S / W / P landing in view. The clock lives outside this instance, keyed to the cell; it is dropped when the
	// reel spins again. While it runs, SymbolSprite / LayeredSymbol draw the drawing INSTEAD of the resting art.
	const ownCell = {};
	const cell = $derived(props.cell ?? ownCell);
	const hasAct = $derived(isSprite && props.rawSymbol.name in FRAME_ACTS);
	const hasIdleAct = $derived(hasAct && !WIN_ONLY_ACTS.has(props.rawSymbol.name));
	// S / W / P play the act as they land. Not P in the free game: there the Cooks collect the jars right after the
	// reels stop, the collection lifts a copy of each jar off the board (banditCollect, below) and 46 of 133 jar
	// landing acts filmed in a bonus on 11-19 were cut mid-lid by it. Those jars keep the part-layer landing squash.
	const landsWithAct = $derived(
		hasAct && LAND_ACTS.has(props.rawSymbol.name) && !(props.rawSymbol.name === 'P' && stateGame.gameType === 'freegame'),
	);
	let actNow = $state(performance.now());
	let actTick: (() => void) | undefined;
	const clearAct = (c: object) => {
		clearActClock(c);
		liveActCells.delete(c);
	};
	const tickAct = () => {
		if (actTick) return;
		actTick = everyFrame(() => {
			actNow = performance.now();
			if (!actOf(cell, props.rawSymbol, actNow)) {
				liveActCells.delete(cell);
				actTick?.();
				actTick = undefined;
			}
		});
	};
	$effect(() => () => actTick?.());
	// untracked: only the state change that calls it may start an act (a turbo toggle mid-win must not)
	const begin = (kind: 'idle' | 'land' | 'win') =>
		untrack(() => {
			const now = performance.now();
			if (startAct(cell, props.rawSymbol, props.rawSymbol.name, kind, stateBet.isTurbo, now)) actNow = now;
			if (actOf(cell, props.rawSymbol, now)) liveActCells.add(cell);
			tickAct();
		});
	$effect(() => {
		const state = props.state;
		if (state === 'spin') {
			clearAct(cell);
			return;
		}
		if (!hasAct) return;
		if (state === 'land' && landsWithAct && (props.inView ?? true)) begin('land');
		else if (state === 'win') begin('win');
		else if (actOf(cell, props.rawSymbol, performance.now())) tickAct(); // remounted mid-act (win layer -> board layer)
	});
	// the fidget: play the act once, then hand the turn back to the scheduler
	$effect(() => {
		if (!(fidgeting && hasIdleAct)) return;
		// only on a board at rest between rounds: the scheduler can pick a cell in the moment after Spin is pressed,
		// while the reel winds up with its symbols still 'static' (filmed 11-19: drawing 2 cut by the spin)
		// and only when it can finish before the idle win-line replay next lights the board (game/winReplayClock.ts,
		// ported from Static Shift 12-06): the replay re-wins the cells every 2.7 s and cut acts mid-drawing
		if (!stateXstateDerived.isIdle() || untrack(() => performance.now() + frameActMs(props.rawSymbol.name, stateBet.isTurbo) + 34 > winReplay.nextShowAt)) {
			fidgetDone(idleId);
			return;
		}
		begin('idle');
		const stop = everyFrame(() => {
			if (!actOf(cell, props.rawSymbol, performance.now())) {
				stop();
				fidgetDone(idleId);
			}
		});
		return stop;
	});
	// The Cook's collection (BanditCollect) lifts a COPY of every jar off the board, drawn as the resting jar right
	// over this cell: a jar still mid-landing-act under it would show two jars for a frame (filmed 11-19, book
	// 36007). The copy covers the cell, so the act simply ends there.
	context.eventEmitter?.subscribeOnMount({
		banditCollect: () => {
			if (props.rawSymbol.name === 'P') clearAct(cell);
		},
		// a new round: drop the act before the reel's wind-up slide, so a cell lifted out of the mask for its act
		// (ReelSymbol) is back in the masked layer before it moves (Board does the same for 'win' cells)
		boardWinAnimCancel: () => clearAct(cell),
		// every reveal, one line before the reels are released (bookEventHandlerMap reveal): free spins never fire
		// boardWinAnimCancel, and a cell still lifted for its act would slide down with the strip outside the mask
		banditCollectClear: () => clearAct(cell),
	});
	const actState = $derived(hasAct ? actOf(cell, props.rawSymbol, actNow) : null);
	const actKey = $derived(actState ? frameActAt(actState.run.name, actState.ms, actState.run.turbo) : null);
	const actPop = $derived(actState ? frameActPop(actState.run.name, actState.ms, actState.run.turbo) : 0);
	const actSpec = $derived(hasAct ? FRAME_ACTS[props.rawSymbol.name] : undefined);

	const cardKey = $derived(props.rawSymbol.name==='H1'?'v8BackH1':props.rawSymbol.name==='H2'?'v8BackH2':props.rawSymbol.name==='S'?'v8BackS':'gbSymbolPaper');
	const cardTint = $derived.by(() => {
		const name = props.rawSymbol.name;
		if (name === 'W') return 0xffcb96;
		if (name === 'P') return [0xe2efb8, 0xffdc95, 0xffa88e][jarPresentationTier(props.rawSymbol.prize ?? 0)];
		return name.startsWith('L') ? 0xe3dbe8 : 0xffffff;
	});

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
		<LayeredSymbol {symbolInfo} symbolName={props.rawSymbol.name} mode="win" {oncomplete} flat={hasAct} {actKey} {actPop}/>
	{:else if isSprite && props.state === 'land' && !landsWithAct}
		<LayeredSymbol {symbolInfo} symbolName={props.rawSymbol.name} mode="land" impact={props.impact} {oncomplete}/>
	{:else if fidgeting && !hasIdleAct}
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
			{actKey}
			actCanvas={actSpec?.canvas}
			actFirst={actSpec?.keys[0]}
			{actPop}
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
		<Sprite key={cardKey} tint={cardTint} anchor={0.5} width={SYMBOL_SIZE * PLATE_SCALE} height={SYMBOL_SIZE * PLATE_SCALE} />
		<!-- always mounted: a conditionally mounted sprite is appended last in pixi
		     and would wash over the symbol instead of lighting the paper under it -->
		<Sprite key={cardKey} tint={cardTint} anchor={0.5} width={SYMBOL_SIZE * PLATE_SCALE} height={SYMBOL_SIZE * PLATE_SCALE} alpha={cardPop.flash} visible={cardPop.flash > 0} blendMode="add" />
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
