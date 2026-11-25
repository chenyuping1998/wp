<script lang="ts">
	import { Container } from 'pixi-svelte';
	import SackBadge from './SackBadge.svelte';

	import SymbolSpine from './SymbolSpine.svelte';
	import SymbolSprite from './SymbolSprite.svelte';
	import SymbolWinAnim from './SymbolWinAnim.svelte';
	import SymbolMeshWin from './SymbolMeshWin.svelte';
	import { MESH_LANDS } from '../game/meshWin';
	import { getSymbolInfo } from '../game/utils';
	import type { SymbolState, RawSymbol } from '../game/types';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { stateBet } from 'state-shared';
	import { untrack } from 'svelte';
	import { everyFrame } from '../game/frameLoop';
	import { FRAME_ACTS, LAND_ACTS, actOf, startAct, clearAct as clearActClock, frameActAt, frameActPop, frameActMs, badgePose, idleSlotTaken } from '../game/symbolFrameAct';
	import { liveActCells } from '../game/frameActLive.svelte';
	import { stateXstateDerived } from '../game/stateXstate';
	import { idleClock, useIdleClock } from '../game/idleClock.svelte';
	import { idleSlotElapsed, SLOT_MS } from '../game/symbolIdleMotion';
	import { winReplay } from '../game/winReplayClock';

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
		/** board cell, for the settled-board idle act */
		rowIndex?: number;
		// the board cell (ReelSymbol's reelSymbol): the frame act's clock is keyed to it, so it survives the
		// component swap between the board layer and the unmasked layer (game/symbolFrameAct.ts). Omitted by the
		// expansion preview's static copies, which never act.
		reelCell?: object;
		// the cell is in the window (not a padding tile): only those land, win or idle with a drawn act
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

	// HAND-DRAWN FRAME ACT (house rule C1b, game/symbolFrameAct.ts). Started by: the cell's turn on the settled-board
	// slot clock (symbolIdleMotion.ts; the drawings replace the code act for these seven), a fresh win (unless an act
	// is already running on the cell: a Rikishi that landed and wins at once is not restarted), and S / W / P landing
	// in view. The clock lives outside this instance, keyed to the cell; it is dropped when the reel spins again.
	// While it runs, SymbolSprite / SymbolWinAnim draw the drawing INSTEAD of the resting art.
	const cell = $derived(props.reelCell);
	const hasAct = $derived(isSprite && !!cell && (props.inView ?? false) && props.rawSymbol.name in FRAME_ACTS);
	// S / W / P play the act as they land. Not P in the free game (Stone 11-20, the Pickle Panic way): there the
	// Rikishi collect the plates right after the reels stop and the collection is the beat; those plates keep the
	// landing squash (SymbolSprite), and the free-game collect does not wait for them.
	const landsWithAct = $derived(
		hasAct && LAND_ACTS.has(props.rawSymbol.name) && !(props.rawSymbol.name === 'P' && stateGame.gameType === 'freegame'),
	);
	let actNow = $state(performance.now());
	let actTick: (() => void) | undefined;
	const clearAct = (c: object | undefined) => {
		if (!c) return;
		clearActClock(c);
		liveActCells.delete(c);
	};
	const tickAct = () => {
		if (actTick || !cell) return;
		const c = cell;
		actTick = everyFrame(() => {
			actNow = performance.now();
			if (!actOf(c, props.rawSymbol, actNow)) {
				liveActCells.delete(c);
				actTick?.();
				actTick = undefined;
			}
		});
	};
	$effect(() => () => actTick?.());
	// untracked: only the state change (or the slot) that calls it may start an act (a turbo toggle mid-win must not)
	const begin = (kind: 'idle' | 'land' | 'win') =>
		untrack(() => {
			if (!cell) return;
			const now = performance.now();
			if (startAct(cell, props.rawSymbol, props.rawSymbol.name, kind, stateBet.isTurbo, now)) actNow = now;
			if (actOf(cell, props.rawSymbol, now)) liveActCells.add(cell);
			tickAct();
		});
	$effect(() => {
		const state = props.state;
		if (state === 'spin') {
			untrack(() => clearAct(cell));
			return;
		}
		if (!hasAct) return;
		if (state === 'land' && landsWithAct) begin('land');
		// a fresh win only: the idle replay of last round's lines (machine idle) re-wins the cells every few seconds,
		// and the drawings would play as a loop on a resting board
		else if (state === 'win' && !untrack(() => stateXstateDerived.isIdle())) begin('win');
		else if (cell && actOf(cell, props.rawSymbol, performance.now())) tickAct(); // remounted mid-act (layer swap)
	});
	// The settled-board act: this cell's turn on the shared slot clock (one cell at a time on the base board), only
	// while no round is in progress, the tab is shown, no win is lit, and if it ends before the idle win-line replay
	// next lights the board (winReplayClock.ts; on Bounty Blade the replay cut 6 of 24 acts) and before the next
	// cell's slot.
	const idleEligible = $derived(
		hasAct && (props.state === 'static' || props.state === 'postWinStatic') && props.reelIndex !== undefined &&
			props.rowIndex !== undefined && !stateGame.winLitCells,
	);
	$effect(() => {
		if (idleEligible) return useIdleClock();
	});
	$effect(() => {
		if (!idleEligible) return;
		const t = idleClock.t;
		untrack(() => {
			const elapsed = idleSlotElapsed(t, props.reelIndex ?? 0, props.rowIndex ?? 0);
			if (elapsed < 0) return;
			const now = performance.now();
			const slotStart = now - elapsed;
			// this slot already had its act: kept per CELL, not per instance (an H1 lifted out of the mask for its act
			// comes back as a new instance mid-slot and must not start a second act)
			if (!cell || Math.abs(slotStart - (idleSlotTaken.get(cell) ?? -1e9)) < SLOT_MS / 2) return;
			const ms = frameActMs(props.rawSymbol.name, stateBet.isTurbo);
			if (elapsed + ms > SLOT_MS) return; // too late in the slot: it would run into the next cell's
			if (typeof document !== 'undefined' && document.hidden) return;
			if (!stateXstateDerived.isIdle()) return;
			if (now + ms + 34 > winReplay.nextShowAt) return;
			idleSlotTaken.set(cell, slotStart);
			begin('idle');
		});
	});
	context.eventEmitter?.subscribeOnMount({
		// The collection (BanditCollect) lifts a COPY of every Prize Medallion off the board, drawn as the resting
		// plate right over this cell: the collect handler waits for landing acts first (bookEventHandlerMap), so this
		// only drops an act that has no business still running there.
		banditCollect: () => {
			if (props.rawSymbol.name === 'P') clearAct(cell);
		},
		// a new round: drop the act before the reel's wind-up slide, so a cell lifted out of the mask for its act
		// (ReelSymbol) is back in the masked layer before it moves
		boardWinAnimCancel: () => clearAct(cell),
		// every reveal, one line before the reels are released (bookEventHandlerMap reveal): free spins never fire
		// boardWinAnimCancel, and a lifted cell would slide down with the strip outside the mask
		banditCollectClear: () => clearAct(cell),
	});
	const actState = $derived(hasAct && cell ? actOf(cell, props.rawSymbol, actNow) : null);
	const actKey = $derived(actState ? frameActAt(actState.run.name, actState.ms, actState.run.turbo) : null);
	const actPop = $derived(actState ? frameActPop(actState.run.name, actState.ms, actState.run.turbo) : 0);
	const actSpec = $derived(hasAct ? FRAME_ACTS[props.rawSymbol.name] : undefined);
	// P's value card follows the plate while it wobbles (symbolFrameAct.ts P_BADGE), and the act's pop
	const badge = $derived(badgePose(props.rawSymbol.name === 'P' ? actKey : null));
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
		<SymbolWinAnim
			{symbolInfo}
			symbolName={props.rawSymbol.name}
			x={0}
			y={0}
			{oncomplete}
			{actKey}
			actCanvas={actSpec?.canvas}
			actFirst={actSpec?.keys[0]}
			{actPop}
		/>
	{:else if isSprite}
		<SymbolSprite
			{symbolInfo}
			x={0}
			y={0}
			blur={props.state === 'spin' ? (props.blur ?? 1) : 0}
			landing={props.state === 'land'}
			impact={props.impact}
			symbolName={props.rawSymbol.name}
			cell={props.reelIndex !== undefined && props.rowIndex !== undefined ? { reel: props.reelIndex, row: props.rowIndex } : undefined}
			idle={props.state === 'static' || props.state === 'postWinStatic'}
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

<Container x={props.x ?? 0} y={props.y ?? 0}>
	<!-- High and special symbols are independent manga cutouts. Only rank labels carry paper. -->
	{@render body(props.oncomplete)}
</Container>

{#if props.rawSymbol.prize}
	<!-- Prize Medallion value, in BET MULTIPLES as the maths sends it (5 = 5x bet).
	     The user asked for it to read at a glance (袋子的倍數太不明顯), so it is a
	     stamp, not loose type — see SackBadge. -->
	<!-- On a frame act's drawings the card rides the plate: its centre, tilt and squash (symbolFrameAct.ts P_BADGE),
	     scaled with the act's pop about the cell centre; at rest the pose is the identity. -->
	<Container
		x={(props.x ?? 0) + SYMBOL_SIZE * badge.dx * (1 + actPop)}
		y={(props.y ?? 0) + SYMBOL_SIZE * (0.14 + badge.dy) * (1 + actPop)}
		rotation={badge.rot}
		scale={{ x: badge.sx * (1 + actPop), y: badge.sy * (1 + actPop) }}
	>
		<SackBadge prize={props.rawSymbol.prize} />
	</Container>
{/if}
