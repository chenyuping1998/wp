<script lang="ts">
	import { MainContainer } from 'components-layout';

	import { getContext } from '../game/context';
	import type { WinLevelAlias } from '../game/winLevelMap';
	import WinCoinsLayer from './WinCoinsLayer.svelte';

	/**
	 * The win shower: this game's koban (symbols/H5.png, scaled down) thrown
	 * up from under the board and falling back, at two depths (the far layer
	 * smaller, slower and fainter). Replaces the source game's coin sheet.
	 * `emit` false stops new koban; those in the air finish their fall.
	 */
	type Props = { emit?: boolean; levelAlias?: WinLevelAlias };
	const props: Props = $props();
	const context = getContext();
	const board = $derived(context.stateGameDerived.boardLayout());
</script>

<MainContainer>
	<WinCoinsLayer x={board.x} y={board.y} emit={props.emit ?? true} depth={0.58} alpha={0.7} seed={1} />
	<WinCoinsLayer x={board.x} y={board.y} emit={props.emit ?? true} depth={1.25} alpha={1} seed={2} />
</MainContainer>
