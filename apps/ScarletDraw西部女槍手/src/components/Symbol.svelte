<script lang="ts">
	// One symbol on the reels. Every paying symbol and the Scatter has a Spine rig with its own win, landing and idle
	// act (design/scarlet/build_symbols.py); bounty posters are PosterSymbol; a moving reel shows the still picture.
	import { Container, getContextApp } from 'pixi-svelte';

	import SymbolSprite from './SymbolSprite.svelte';
	import FangSymbolWin, { fangWinKey, hasFangSpineIdle } from './FangSymbolWin.svelte';
	import PosterSymbol from './PosterSymbol.svelte';
	import { getSymbolInfo } from '../game/utils';
	import type { SymbolState, RawSymbol } from '../game/types';
	import { stateGame } from '../game/stateGame.svelte';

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
	const app = getContextApp();
	const name = $derived(props.rawSymbol.name);
	const symbolInfo = $derived(getSymbolInfo({ rawSymbol: props.rawSymbol, state: props.state }));
	const rigged = $derived(!!app.stateApp.loadedAssets?.[fangWinKey(name)]);
	// Between spins IdleActs may hand this tile its idle act; then the tile is still again.
	const idleAct = $derived.by(() => {
		const act = stateGame.idleAct;
		return act && props.state === 'static' && act.reel === props.reelIndex && act.row === props.row ? act.key : null;
	});
	const endIdleAct = (key: number) => { if (stateGame.idleAct?.key === key) stateGame.idleAct = null; };
</script>

<Container x={props.x ?? 0} y={props.y ?? 0}>
	{#if name === 'B'}
		<PosterSymbol value={props.rawSymbol.prize ?? 0} spent={props.rawSymbol.spent} landing={props.state === 'land'} flutter={idleAct !== null}
			resting={props.state === 'static' && !(props.blur ?? 0)} focus={props.focus?.scale} oncomplete={props.oncomplete} />
	{:else if rigged && (props.state === 'win' || props.state === 'land')}
		<FangSymbolWin {symbolInfo} symbolName={name} landing={props.state === 'land'} oncomplete={props.oncomplete} />
	{:else if idleAct !== null && hasFangSpineIdle(app.stateApp.loadedAssets, name)}
		{#key idleAct}
			<FangSymbolWin {symbolInfo} symbolName={name} idle oncomplete={() => endIdleAct(idleAct)} />
		{/key}
	{:else}
		<SymbolSprite
			{symbolInfo}
			x={0}
			y={0}
			blur={props.state === 'spin' ? (props.blur ?? 1) : 0}
			landing={props.state === 'land'}
			impact={props.impact}
			symbolName={name}
			cell={props.reelIndex !== undefined && props.row !== undefined ? { reel: props.reelIndex, row: props.row } : undefined}
			focus={props.focus}
			oncomplete={props.oncomplete}
		/>
	{/if}
</Container>
