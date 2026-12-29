<script lang="ts" module>
	import type { Position } from '../game/types';
	import type { DuelWinner } from '../game/duelTimeline';

	export type EmitterEventFeatureReels =
		| {
				type: 'carPlay';
				reel: number;
				/** landing row (1 = top visible row) */
				row: number;
				multiplier: number;
				/** landing cell to the bottom cell, the order the car drives them */
				cells: Position[];
				/** the board's second car: shorter omen and launch (carTimeline.ts CAR_SECOND) */
				second: boolean;
				/** a cell the car drove becomes W on the board */
				onCell: (position: Position) => void;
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
		| { type: 'featureReelsClear' }
		/** 12-09 B4: these reels' car plates (10x and up, no paying line used the road) go grey until the next clear */
		| { type: 'carPlateDim'; reels: number[] }
		/** the chequered flag over the housing (FlagWave.svelte): waves `seconds` of the caller's clock at `speed` */
		| { type: 'flagWave'; seconds: number; speed: number }
		/** CarRun's beats, broadcast for QA capture and anything that wants to follow the car (no-op otherwise) */
		| {
				type: 'carBeat';
				beat: 'takeover' | 'omen' | 'launch' | 'slam' | 'step' | 'cruise' | 'cell' | 'plate';
				reel: number;
				/** 'step': launch step 0..8; 'cell': the cell's index on the strip */
				index?: number;
				/** 'step': the launch drawing shown (car_launch_NN) */
				drawing?: number;
		  };
</script>

<script lang="ts">
	import { Container } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import BoardContainer from './BoardContainer.svelte';
	import CarRun from './CarRun.svelte';
	import DuelReel from './DuelReel.svelte';
	import SlashReel from './SlashReel.svelte';
	import SpecialReveal from './SpecialReveal.svelte';

	/**
	 * The reel presentations of the board on the reels: STRAIGHT DASH (carReel), DUEL and
	 * SLASH (duelReel, expanded only). Each plays its presentation once, resolves
	 * the handler's await when its timeline is done, and then stays on the reel
	 * (a car's road tiles and plate, an expanded reel over its five WILD cells)
	 * until the next spin clears it (SPEC §2.2).
	 * Drawn over the symbols and under the win lines (Game.svelte).
	 */
	const context = getContext();

	type Entry =
		| ({ id: number; kind: 'car'; done: () => void } & Omit<Extract<EmitterEventFeatureReels, { type: 'carPlay' }>, 'type'>)
		| ({ id: number; kind: 'duel'; done: () => void } & Omit<Extract<EmitterEventFeatureReels, { type: 'duelPlay' }>, 'type'>)
		| ({ id: number; kind: 'slash'; done: () => void } & Omit<Extract<EmitterEventFeatureReels, { type: 'slashPlay' }>, 'type'>)
		| ({ id: number; kind: 'reveal'; done: () => void } & Omit<Extract<EmitterEventFeatureReels, { type: 'specialReveal' }>, 'type'>);

	let entries = $state<Entry[]>([]);
	let nextId = 1;
	/** reels whose car plate went grey this board (carPlateDim) */
	let dimmedReels = $state<number[]>([]);

	const add = (entry: Omit<Entry, 'id' | 'done'>) =>
		new Promise<void>((resolve) => {
			entries = [...entries, { ...entry, id: nextId++, done: resolve } as Entry];
		});

	context.eventEmitter.subscribeOnMount({
		carPlay: ({ type: _, ...rest }) => add({ kind: 'car', ...rest }),
		duelPlay: ({ type: _, ...rest }) => add({ kind: 'duel', ...rest }),
		slashPlay: ({ type: _, ...rest }) => add({ kind: 'slash', ...rest }),
		// the reveal goes away when it is done (the reel presentations stay on their reels)
		specialReveal: async ({ type: _, ...rest }) => {
			const id = nextId;
			await add({ kind: 'reveal', ...rest });
			entries = entries.filter((entry) => entry.id !== id);
		},
		carPlateDim: ({ reels }) => (dimmedReels = [...dimmedReels, ...reels]),
		featureReelsClear: () => {
			// anything still playing (an interrupted round) must not leave its await hanging
			entries.forEach((entry) => entry.done());
			entries = [];
			dimmedReels = [];
			// the cells CarRun drew itself go back to the reels
			context.stateGame.carCells = [];
		},
	});
</script>

<BoardContainer>
	<Container zIndex={5} sortableChildren>
		{#each entries as entry (entry.id)}
			{#if entry.kind === 'car'}
				<CarRun
					reel={entry.reel}
					row={entry.row}
					multiplier={entry.multiplier}
					cells={entry.cells}
					second={entry.second}
					onCell={entry.onCell}
					ondone={entry.done}
					dimmed={dimmedReels.includes(entry.reel)}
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
