<script lang="ts" module>
	import type { Position } from '../game/types';
	import type { BookShot, BookStickyWild } from '../game/typesBookEvent';

	export type EmitterEventZombieLayer =
		/** the survivors on reel 1 fire along their rows; a target cell becomes W on contact (onCell) */
		| { type: 'zombieShoot'; shots: BookShot[]; sticky: BookStickyWild[]; free: boolean; onCell: (position: Position) => void }
		/** the last free spin: every sticky W doubles */
		| { type: 'zombieDawn'; sticky: BookStickyWild[] }
		/** the sticky W as they stand (a new free spin's reveal, the trigger's seeded W, a resumed round) */
		| { type: 'zombieSticky'; sticky: BookStickyWild[] }
		/** a new board: the base game's one-spin W plates go, sticky ones stay */
		| { type: 'zombieSpinEnd' }
		| { type: 'zombieClear' }
		/** the helicopter or the tank brings the sticky W a richer feature starts with */
		| { type: 'zombieArrive'; by: 'heli' | 'tank'; sticky: BookStickyWild[]; onCell: (position: Position) => void }
		/** a zombie standing in the way of a line shrugs */
		| { type: 'zombieBlock'; cell: Position };
</script>

<script lang="ts">
	import { getContext } from '../game/context';
	import BoardContainer from './BoardContainer.svelte';
	import ZombieStage, { type ZombieStageApi } from './ZombieStage.svelte';

	/** Zombie Siege's shots, sticky W and dawn over the symbols, under the win lines (Game.svelte). */
	const context = getContext();
	let api: ZombieStageApi | undefined;

	context.eventEmitter.subscribeOnMount({
		zombieShoot: ({ shots, sticky, free, onCell }) => api?.shoot(shots, sticky, free, onCell),
		zombieDawn: ({ sticky }) => api?.dawn(sticky),
		zombieSticky: ({ sticky }) => api?.setSticky(sticky),
		zombieSpinEnd: () => api?.spinEnd(),
		zombieClear: () => api?.clear(),
		zombieArrive: ({ by, sticky, onCell }) => api?.arrive(by, sticky, onCell),
		zombieBlock: ({ cell }) => void api?.block(cell),
	});
</script>

<BoardContainer>
	<ZombieStage onready={(stage) => (api = stage)} />
</BoardContainer>
