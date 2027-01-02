<script lang="ts" module>
	import type { Position } from '../game/types';
	import type { BookMech, BookMechStep } from '../game/typesBookEvent';

	export type EmitterEventMechLayer =
		/** the base game's robot came down with reel 3 (row 1 = top visible row), `delay` s from now on the music */
		| { type: 'mechLand'; cell: Position; delay: number }
		/** it walks, absorbs and grows; a cell it steps on becomes W (onCell), a growth in the free games wins a spin (onSpin) */
		| { type: 'mechGo'; steps: BookMechStep[]; free: boolean; onCell: (position: Position) => void; onSpin: () => void }
		/** the free games' robot comes down from the gantry */
		| { type: 'mechArrive'; mech: BookMech; onCell: (position: Position) => void }
		/** where the book says it stands (a free spin's reveal, a resumed round) */
		| { type: 'mechSet'; mech: BookMech | null }
		/** a free spin's reels start behind it */
		| { type: 'mechBrace' }
		/** the multiplier plate fires at a line's amount, `delay` s from now */
		| { type: 'mechShoot'; delay: number }
		/** the reels are off again: the base game's robot leaves, the free games' stays */
		| { type: 'mechSpinEnd' }
		| { type: 'mechClear' };
</script>

<script lang="ts">
	import { getContext } from '../game/context';
	import BoardContainer from './BoardContainer.svelte';
	import MechStage, { type MechStageApi } from './MechStage.svelte';

	/** Mecha Squad's robot over the symbols, under the win lines (Game.svelte). */
	const context = getContext();
	let api: MechStageApi | undefined;

	context.eventEmitter.subscribeOnMount({
		mechLand: ({ cell, delay }) => api?.land(cell, delay),
		mechGo: ({ steps, free, onCell, onSpin }) => api?.go(steps, free, onCell, onSpin),
		mechArrive: ({ mech, onCell }) => api?.arrive(mech, onCell),
		mechSet: ({ mech }) => api?.set(mech),
		mechBrace: () => api?.brace(),
		mechShoot: ({ delay }) => api?.shoot(delay),
		mechSpinEnd: () => api?.spinEnd(),
		mechClear: () => api?.clear(),
	});
</script>

<BoardContainer>
	<MechStage onready={(stage) => (api = stage)} />
</BoardContainer>
