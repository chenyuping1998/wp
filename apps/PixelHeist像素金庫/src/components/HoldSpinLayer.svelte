<script lang="ts" module>
	import type { BookHoldCell, BookRespin, BookHoldEnd } from '../game/typesBookEvent';

	export type HoldKind = 'HS' | 'SHS' | 'MHS';

	export type EmitterEventHoldSpin =
		/** the trigger's vaults lock and the Hold & Spin board takes over the reels */
		| { type: 'holdSpinStart'; kind: HoldKind; vaults: BookHoldCell[]; respins: number }
		/** one respin as the book tells it: landings, dynamite, keys, reset */
		| { type: 'holdSpinRespin'; respin: BookRespin }
		/** the round is over: every cell is counted into the total (+ GRAND when full) */
		| { type: 'holdSpinFinish'; end: BookHoldEnd }
		/** a resumed round: the board as it stood */
		| { type: 'holdSpinRestore'; kind: HoldKind; cells: BookHoldCell[]; respinsLeft: number }
		| { type: 'holdSpinClear' };
</script>

<script lang="ts">
	import { getContext } from '../game/context';
	import BoardContainer from './BoardContainer.svelte';
	import HoldSpinStage, { type HoldSpinStageApi } from './HoldSpinStage.svelte';

	/** Pixel Heist's Hold & Spin board over the reels (Game.svelte). HoldSpinStage does the drawing. */
	const context = getContext();
	let api: HoldSpinStageApi | undefined;

	context.eventEmitter.subscribeOnMount({
		holdSpinStart: ({ kind, vaults, respins }) => api?.start(kind, vaults, respins),
		holdSpinRespin: ({ respin }) => api?.respin(respin),
		holdSpinFinish: ({ end }) => api?.finish(end),
		holdSpinRestore: ({ kind, cells, respinsLeft }) => api?.restore(kind, cells, respinsLeft),
		holdSpinClear: () => api?.clear(),
	});
</script>

<BoardContainer>
	<HoldSpinStage onready={(stage) => (api = stage)} />
</BoardContainer>
