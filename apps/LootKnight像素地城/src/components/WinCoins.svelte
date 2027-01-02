<script lang="ts">
	import { MainContainer } from 'components-layout';

	import { getContext } from '../game/context';
	import { BOARD_ART_DOT } from '../game/constants';
	import WinCoinsLayer from './WinCoinsLayer.svelte';

	/**
	 * The win shower: the coins of the win lines (fx/line/line_cut) thrown up from under the board and falling back, at two
	 * depths (the far ones half the size, slower and in the shade). `emit` false stops new coins; those in the air finish
	 * their fall.
	 */
	type Props = { emit?: boolean };
	const props: Props = $props();
	const context = getContext();
	const board = $derived(context.stateGameDerived.boardLayout());
	const dot = $derived(BOARD_ART_DOT * board.scale);
</script>

<MainContainer>
	<WinCoinsLayer x={board.x} y={board.y} {dot} emit={props.emit ?? true} depth={0.58} size={1} rate={16} tint={0xa3937f} seed={1} />
	<WinCoinsLayer x={board.x} y={board.y} {dot} emit={props.emit ?? true} depth={1.25} size={2} rate={11} tint={0xffffff} seed={2} />
</MainContainer>
