<script lang="ts">
	import SymbolSpine from './SymbolSpine.svelte';
	import SymbolSprite from './SymbolSprite.svelte';
	import SymbolWinAnim from './SymbolWinAnim.svelte';
	import { getSymbolInfo } from '../game/utils';
	import type { SymbolState, RawSymbol } from '../game/types';
	import { getContext } from '../game/context';
	import { untrack } from 'svelte';
	import { stateBet } from 'state-shared';
	import { FRAME_ACTS, LAND_ACTS, landedRaws, actOf, actLeftMs, actPending, winActDelayMs, startAct, clearAct as clearActClock, frameActAt, frameActPop } from '../game/symbolFrameAct';
	import { liveActCells } from '../game/frameActLive.svelte';
	import { frameActIdle, registerIdleAct, idleActDone, idleActsAllowed } from '../game/frameActIdle.svelte';
	import { stateXstateDerived } from '../game/stateXstate';
	import { tumbleTiming } from '../game/animationTimeline';

	type Props = {
		x?: number;
		y?: number;
		state: SymbolState;
		cell?:{reel:number;row:number};
		idle?:boolean;
		rawSymbol: RawSymbol;
		oncomplete?: () => void;
		loop?: boolean;
		// forwarded to SymbolSprite: reel speed 0..1, and how hard this symbol
		// lands (see ReelSymbol, which knows both the reel motion and the tier)
		blur?: number;
		impact?: number;
		// the board cell (ReelSymbol's reelSymbol): the frame act's clock is keyed to it, so the act survives the
		// component swap between the masked board layer and the unmasked one (game/symbolFrameAct.ts). `cell` above
		// is a fresh {reel,row} object every render and cannot be the key.
		reelCell?: object;
		// false for the padding tiles just outside the window: drawn, but never acting
		inView?: boolean;
	};

	const props: Props = $props();
	const context = getContext();
	const symbolInfo = $derived(getSymbolInfo({ rawSymbol: props.rawSymbol, state: props.state }));
	const isSprite = $derived(symbolInfo.type === 'sprite');
	const isWin = $derived(props.state === 'win');

	// HAND-DRAWN FRAME ACT (house rule C1b, game/symbolFrameAct.ts). Started by: the settled-board scheduler
	// (frameActIdle, one cell at a time, only while no round is in progress), S landing in view, and a WIN (Stone
	// 11-20: the drawings replace SymbolWinAnim's mesh warp; a landing act still running is carried on, not
	// restarted). The clock lives outside this instance, keyed to the cell (a winning cell is drawn by another
	// instance in the unmasked layer); it is dropped when the cell spins or bursts, or the board is about to move.
	const ownCell = {};
	const actCell = $derived(props.reelCell ?? ownCell);
	const hasAct = $derived(isSprite && props.rawSymbol.watchValue === undefined && props.rawSymbol.name in FRAME_ACTS);
	let actNow = $state(performance.now());
	let actRaf = 0;
	const clearAct = (c: object) => {
		clearActClock(c);
		liveActCells.delete(c);
	};
	const tickAct = () => {
		if (actRaf) return;
		const step = () => {
			actNow = performance.now();
			if (!actOf(actCell, props.rawSymbol, actNow) && !actPending(actCell, props.rawSymbol, actNow)) {
				liveActCells.delete(actCell);
				actRaf = 0;
				return;
			}
			actRaf = requestAnimationFrame(step);
		};
		actRaf = requestAnimationFrame(step);
	};
	$effect(() => () => {
		cancelAnimationFrame(actRaf);
		actRaf = 0;
	});
	// untracked: only the state change that calls it may start an act (a turbo toggle mid-act must not)
	const begin = (kind: 'idle' | 'land' | 'win') =>
		untrack(() => {
			const now = performance.now();
			// a tumble winner's act is centred in the mark at normal speed (winActDelayMs); a Scatter's pay is its act
			const delay = kind === 'win' && props.rawSymbol.name !== 'S' ? winActDelayMs(props.rawSymbol.name, stateBet.isTurbo, tumbleTiming({ turbo: stateBet.isTurbo, turboLevel: stateBet.turboLevel }).markMs) : 0;
			if (startAct(actCell, props.rawSymbol, props.rawSymbol.name, kind, stateBet.isTurbo, now, delay)) actNow = now;
			if (actOf(actCell, props.rawSymbol, now)) liveActCells.add(actCell);
			tickAct();
		});
	// A Scatter lands once per arrival: a survivor that drops down in a tumble keeps its raw symbol and re-enters
	// 'land' in another cell (TumbleLayer), and must not replay the act; a Scatter falling in as a new symbol does.
	$effect(() => {
		const state = props.state;
		if (state === 'spin' || state === 'explosion') {
			untrack(() => clearAct(actCell));
			return;
		}
		if (!hasAct) return;
		untrack(() => {
			const raw = props.rawSymbol as object;
			if (state === 'win') begin('win');
			else if (state === 'land' && LAND_ACTS.has(props.rawSymbol.name) && (props.inView ?? true) && !landedRaws.has(raw)) {
				landedRaws.add(raw);
				begin('land');
			} else if (actOf(actCell, props.rawSymbol, performance.now()) || actPending(actCell, props.rawSymbol, performance.now())) tickAct(); // remounted mid-act (other layer)
		});
	});
	// the settled-board act: register with the scheduler, play once when picked, then hand the turn back
	const idleId = `a${Math.random().toString(36).slice(2)}`;
	const canIdleAct = $derived(hasAct && !!props.idle && (props.inView ?? true) && (props.state === 'static' || props.state === 'postWinStatic'));
	$effect(() => {
		if (canIdleAct) return registerIdleAct(idleId);
	});
	const featured = $derived(canIdleAct && frameActIdle.featured === idleId);
	$effect(() => {
		if (!featured) return;
		// only on a board at rest between rounds (Pickle 11-19: a pick in the moment after Spin was cut by the spin)
		if (!untrack(() => stateXstateDerived.isIdle() && idleActsAllowed())) {
			idleActDone(idleId);
			return;
		}
		begin('idle');
		let raf = 0;
		const watch = () => {
			if (!actOf(actCell, props.rawSymbol, performance.now())) {
				idleActDone(idleId);
				return;
			}
			raf = requestAnimationFrame(watch);
		};
		raf = requestAnimationFrame(watch);
		return () => cancelAnimationFrame(raf);
	});
	const actState = $derived(hasAct ? actOf(actCell, props.rawSymbol, actNow) : null);
	const actKey = $derived(actState ? frameActAt(actState.run.name, actState.ms, actState.run.turbo) : null);
	const actPop = $derived(actState ? frameActPop(actState.run.name, actState.ms, actState.run.turbo) : 0);
	const actSpec = $derived(hasAct ? FRAME_ACTS[props.rawSymbol.name] : undefined);
</script>

{#if props.rawSymbol.watchValue !== undefined}
	<!-- This slot belongs to a multiplier. There is no totem underneath it. -->
{:else if props.state === 'explosion'}
	<!-- Crumble owns the stone fragments; never play the template explosion. -->
{:else if isSprite && isWin}
	<!-- Individual symbol acting, followed by shared petrification/fracture. -->
	<SymbolWinAnim
		{symbolInfo}
		name={props.rawSymbol.name}
		petrify={props.rawSymbol.name !== 'S'}
		x={props.x}
		y={props.y}
		oncomplete={props.oncomplete}
		{actKey}
		actCanvas={actSpec?.canvas}
		actFirst={actSpec?.keys[0]}
		{actPop}
		actLeft={hasAct ? () => actLeftMs(actCell, props.rawSymbol, performance.now()) : undefined}
	/>
{:else if isSprite}
	<SymbolSprite
		name={props.rawSymbol.name}
		cell={props.cell}
		idle={props.idle && (props.state==='static'||props.state==='postWinStatic')}
		{symbolInfo}
		x={props.x}
		y={props.y}
		blur={props.state === 'spin' ? (props.blur ?? 1) : 0}
		landing={props.state === 'land'}
		impact={props.impact}
		oncomplete={props.oncomplete}
		{actKey}
		actCanvas={actSpec?.canvas}
		actFirst={actSpec?.keys[0]}
		{actPop}
	/>
{:else}
	<SymbolSpine
		loop={props.loop}
		{symbolInfo}
		x={props.x}
		y={props.y}
		showWinFrame={props.state === 'win' && props.rawSymbol.name !== 'S'}
		listener={{
			complete: props.oncomplete,
			event: (_, event) => {
				if (event.data?.name === 'wildExplode') {
					context.eventEmitter?.broadcast({ type: 'soundOnce', name: 'sfx_wild_explode' });
				}
			},
		}}
	/>
{/if}

<!-- Nothing is drawn over a symbol here: the win amount sits at the group's
     centre (ScatterWins) and Medusa's multiplier lands once per spin
     (MedusaThrow). Printing anything on the symbol would compete with both. -->
