<script lang="ts" module>
	import type { Position } from '../game/types';
	import type { DuelWinner } from '../game/duelTimeline';

	export type EmitterEventFeatureReels =
		| {
				type: 'volleyPlay';
				reel: number;
				row: number;
				multiplier: number;
				wilds: Position[];
				onHit: (position: Position) => void;
		  }
		| {
				type: 'duelPlay';
				reel: number;
				row: number;
				multiplier: number;
				winner: DuelWinner;
				loserMultiplier: number;
		  }
		| { type: 'slashPlay'; reel: number; row: number; multiplier: number; lead: number }
		| { type: 'specialReveal'; cells: { reel: number; row: number }[]; seconds: number }
		| { type: 'featureReelsClear' };
</script>

<script lang="ts">
	import { Container } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import BoardContainer from './BoardContainer.svelte';
	import VolleyReel from './VolleyReel.svelte';
	import DuelReel from './DuelReel.svelte';
	import SlashReel from './SlashReel.svelte';
	import SpecialReveal from './SpecialReveal.svelte';

	/**
	 * The expanded reels of the board on the reels: VOLLEY (fireReel), DUEL and
	 * SLASH (duelReel, expanded only). Each plays its presentation once, resolves
	 * the handler's await when its timeline is done, and then stays on the reel,
	 * covering its five WILD cells, until the next spin clears it (SPEC §2.2).
	 * Drawn over the symbols and under the win lines (Game.svelte).
	 */
	const context = getContext();

	type Entry =
		| ({ id: number; kind: 'volley'; done: () => void } & Omit<Extract<EmitterEventFeatureReels, { type: 'volleyPlay' }>, 'type'>)
		| ({ id: number; kind: 'duel'; done: () => void } & Omit<Extract<EmitterEventFeatureReels, { type: 'duelPlay' }>, 'type'>)
		| ({ id: number; kind: 'slash'; done: () => void } & Omit<Extract<EmitterEventFeatureReels, { type: 'slashPlay' }>, 'type'>)
		| ({ id: number; kind: 'reveal'; done: () => void } & Omit<Extract<EmitterEventFeatureReels, { type: 'specialReveal' }>, 'type'>);

	let entries = $state<Entry[]>([]);
	let nextId = 1;

	const add = (entry: Omit<Entry, 'id' | 'done'>) =>
		new Promise<void>((resolve) => {
			entries = [...entries, { ...entry, id: nextId++, done: resolve } as Entry];
		});

	context.eventEmitter.subscribeOnMount({
		volleyPlay: ({ type: _, ...rest }) => add({ kind: 'volley', ...rest }),
		duelPlay: ({ type: _, ...rest }) => add({ kind: 'duel', ...rest }),
		slashPlay: ({ type: _, ...rest }) => add({ kind: 'slash', ...rest }),
		// the reveal goes away when it is done (the reel presentations stay on their reels)
		specialReveal: async ({ type: _, ...rest }) => {
			const id = nextId;
			await add({ kind: 'reveal', ...rest });
			entries = entries.filter((entry) => entry.id !== id);
		},
		featureReelsClear: () => {
			// anything still playing (an interrupted round) must not leave its await hanging
			entries.forEach((entry) => entry.done());
			entries = [];
		},
	});
</script>

<BoardContainer>
	<Container zIndex={5} sortableChildren>
		{#each entries as entry (entry.id)}
			{#if entry.kind === 'volley'}
				<VolleyReel
					reel={entry.reel}
					row={entry.row}
					multiplier={entry.multiplier}
					wilds={entry.wilds}
					onHit={entry.onHit}
					ondone={entry.done}
				/>
			{:else if entry.kind === 'duel'}
				<DuelReel
					reel={entry.reel}
					row={entry.row}
					multiplier={entry.multiplier}
					winner={entry.winner}
					loserMultiplier={entry.loserMultiplier}
					ondone={entry.done}
				/>
			{:else if entry.kind === 'reveal'}
				<SpecialReveal cells={entry.cells} seconds={entry.seconds} ondone={entry.done} />
			{:else}
				<SlashReel
					reel={entry.reel}
					row={entry.row}
					multiplier={entry.multiplier}
					lead={entry.lead}
					ondone={entry.done}
				/>
			{/if}
		{/each}
	</Container>
</BoardContainer>
