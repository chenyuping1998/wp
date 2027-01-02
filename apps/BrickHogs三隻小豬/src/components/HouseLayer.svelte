<script lang="ts" module>
	import type { BookHouse, BookHouseBuilt } from '../game/typesBookEvent';

	export type EmitterEventHouseLayer =
		/** the houses go up one after the other; a chimney turns the multiplier over */
		| { type: 'houseBuild'; built: BookHouseBuilt[] }
		/** the wolf's breath crosses the board from the right: `houses` is what the book says is left */
		| { type: 'houseBlow'; houses: BookHouse[]; multiplier: number }
		/** the free games' first houses */
		| { type: 'houseArrive'; houses: BookHouse[]; multiplier: number }
		/** where the book says they stand (a reveal, a resumed round) */
		| { type: 'houseSet'; houses: BookHouse[]; multiplier: number }
		| { type: 'houseClear' };
</script>

<script lang="ts">
	import { getContext } from '../game/context';
	import BoardContainer from './BoardContainer.svelte';
	import HouseStage, { type HouseStageApi } from './HouseStage.svelte';

	/** Brick Hogs's houses over the symbols, under the win lines (Game.svelte). */
	const context = getContext();
	let api: HouseStageApi | undefined;

	context.eventEmitter.subscribeOnMount({
		houseBuild: ({ built }) => api?.build(built),
		houseBlow: ({ houses, multiplier }) => api?.blow(houses, multiplier),
		houseArrive: ({ houses, multiplier }) => api?.arrive(houses, multiplier),
		houseSet: ({ houses, multiplier }) => api?.set(houses, multiplier),
		houseClear: () => api?.clear(),
		winLinesShow: ({ wins }) => api?.win(wins.flatMap((win) => win.positions)),
	});
</script>

<BoardContainer>
	<HouseStage onready={(stage) => (api = stage)} />
</BoardContainer>
