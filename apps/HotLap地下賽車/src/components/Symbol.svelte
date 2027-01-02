<script lang="ts">
	import { bloomBoard } from '../game/bloomBoard.svelte';
	import { impactPose, impactDuration } from '../game/skillTiming';
	import { Container } from 'pixi-svelte';

	import SymbolSpine from './SymbolSpine.svelte';
	import SymbolSprite from './SymbolSprite.svelte';
	import SymbolWinAnim from './SymbolWinAnim.svelte';
	import { getContextApp } from 'pixi-svelte';
	import FangSymbolWin, { fangWinKey, hasFangSpineIdle } from './FangSymbolWin.svelte';
	import { getSymbolInfo } from '../game/utils';
	import type { SymbolState, RawSymbol } from '../game/types';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, isBigPrize, BIG_PRIZE_FILL, BIG_PRIZE_STROKE } from '../game/constants';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import GoldText from './GoldText.svelte';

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
		/** the padded row on its reel — the idle breath's phase needs the cell */
		row?: number;
		/** the reel is teasing: lift this symbol out of the board */
		focus?: { scale: number; bloom: number };
	};

	const props: Props = $props();
	const context = getContext();
	const symbolInfo = $derived(getSymbolInfo({ rawSymbol: props.rawSymbol, state: props.state }));
	const kick = $derived.by(() => {
		if (props.state === 'spin' || props.reelIndex == null || props.row == null) return;
		const hit = bloomBoard.impacts[`${props.reelIndex},${props.row}`];
		if (!hit) return;
		const age = (bloomBoard.impactTime - hit.at) / impactDuration(bloomBoard.skillScale);
		if (age >= 0 && age < 1) return impactPose(age, hit.nitro, props.row === 1);
	});
	const isSprite = $derived(symbolInfo.type === 'sprite');
	const isWin = $derived(props.state === 'win');
	// Wins, landings and idle acts are the symbol's own Spine rig (assets/spines/bloomWins).
	const app = getContextApp();
	const isSpineWin = $derived(isWin && !!app.stateApp.loadedAssets?.[fangWinKey(props.rawSymbol.name)]);
	const isSpineIdle = $derived(hasFangSpineIdle(app.stateApp.loadedAssets, props.rawSymbol.name));
	// Board selects a single idle act between spins.
	const idleAct = $derived.by(() => {
		const act = stateGame.idleAct;
		if (!act || props.state !== 'static' || act.reel !== props.reelIndex || act.row !== props.row) return null;
		return isSpineIdle ? act.key : null;
	});
	const endIdleAct = (key: number) => { if (stateGame.idleAct?.key === key) stateGame.idleAct = null; };
	// The landing and signature actions are baked by design/build_hotlap_symbols.py.
	const isSpineLand = $derived(
		props.state === 'land' &&
			/^(H[1-4]|L[1-5]|W)$/.test(props.rawSymbol.name) &&
			!!app.stateApp.loadedAssets?.[fangWinKey(props.rawSymbol.name)],
	);

</script>

{#snippet body(oncomplete: (() => void) | undefined)}
	{#if isSpineWin}
		<FangSymbolWin {symbolInfo} symbolName={props.rawSymbol.name} row={props.row} {oncomplete} />
	{:else if (isWin && /^(H[1-4]|L[1-5]|W|S)$/.test(props.rawSymbol.name)) || (props.state === 'land' && props.rawSymbol.name === 'S') || isSpineLand}
		<FangSymbolWin {symbolInfo} symbolName={props.rawSymbol.name} landing={props.state === 'land'}
			perform={stateGame.performOnStop && props.state === 'land' && props.rawSymbol.name !== 'S'}
			row={props.row} {oncomplete}/>
	{:else if idleAct !== null}
		{#key idleAct}
			<FangSymbolWin {symbolInfo} symbolName={props.rawSymbol.name} idle oncomplete={() => endIdleAct(idleAct)} />
		{/key}
	{:else if isSprite && isWin}
		<!-- Win state for sprite symbols: GB100's per-symbol win move -->
		<SymbolWinAnim {symbolInfo} symbolName={props.rawSymbol.name} x={0} y={0} {oncomplete} />
	{:else if isSprite}
		<SymbolSprite
			{symbolInfo}
			x={0}
			y={0}
			blur={props.state === 'spin' ? (props.blur ?? 1) : 0}
			landing={props.state === 'land'}
			impact={props.impact}
			symbolName={props.rawSymbol.name}
			cell={props.reelIndex !== undefined && props.row !== undefined ? { reel: props.reelIndex, row: props.row } : undefined}
			focus={props.focus}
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

<Container x={(props.x ?? 0) + (kick?.x ?? 0)*SYMBOL_SIZE} y={(props.y ?? 0) + (kick?.y ?? 0)*SYMBOL_SIZE}
	rotation={kick?.angle ?? 0} scale={kick ? { x: kick.sx, y: kick.sy } : 1}>
	{@render body(props.oncomplete)}
</Container>

<!-- NOTE: nothing in this game assigns a per-cell `multiplier`. Gen-3 used it to
     carry the machete's split, which is why the type still has the field and why
     the ways evaluator is still called with multiplier_strategy="symbol" — with
     no cell ever carrying one, that path is inert and every cell counts once.
     A blast changes a cell's SYMBOL, not its count. -->

{#if props.rawSymbol.prize}
	<!--
		Superspin coin value. This is the copy drawn on the reel as a coin lands;
		StickyPrizes draws the held ones. Both have to grade identically or a coin
		would change colour the instant it sticks — the previous pass only updated
		StickyPrizes, so high-value coins landed in plain gold and only turned
		amber a beat later.
	-->
	<GoldText
		x={props.x ?? 0}
		y={props.y ?? 0}
		text={bookEventAmountToCurrencyString(props.rawSymbol.prize)}
		fontSize={28}
		anchor={0.5}
		fill={isBigPrize(props.rawSymbol.prize) ? BIG_PRIZE_FILL : undefined}
		stroke={isBigPrize(props.rawSymbol.prize) ? BIG_PRIZE_STROKE : undefined}
	/>
{/if}
