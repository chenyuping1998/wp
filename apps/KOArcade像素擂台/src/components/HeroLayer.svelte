<script lang="ts" module>
	import type { Position } from '../game/types';
	import type { BookHero } from '../game/typesBookEvent';
	import type { HeroId } from '../game/featureRules';

	export type EmitterEventHeroLayer =
		| {
				type: 'heroPlay';
				hero: BookHero;
				/** who plays it: the pick in the base game, the shape's owner in the free games */
				performer: HeroId;
				/** the cell the HERO landed in (a level-up's landing cell, not the anchor) */
				landed: Position;
				levelUp: boolean;
				/** a cell the hero covers becomes W on the board */
				onCell: (position: Position) => void;
		  }
		| { type: 'heroMove'; heroes: (BookHero & { from: Position; left: boolean })[] }
		/** KO Arcade: a fist shadow along a winning line's cells (damage), out at the opponent */
		| { type: 'koJab'; cells: Position[]; colour: number; strong: boolean; fast: boolean }
		/** KO Arcade: the finisher's blast through the middle row (ko) */
		| { type: 'koFinisher'; colour: number }
		| { type: 'heroBanner'; performer: HeroId | 'all' }
		| { type: 'heroShowcase'; performer: HeroId; startedAt: number }
		/** a new board: base-game heroes go, sticky heroes stay */
		| { type: 'heroLayerSpinEnd' }
		| { type: 'heroLayerClear' }
		/** a resumed free game: the sticky heroes as they stood */
		| { type: 'heroLayerRestore'; heroes: BookHero[] };
</script>

<script lang="ts">
	import { getContext } from '../game/context';
	import { heroPickUi } from '../game/heroPick.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import HeroStage, { type HeroStageApi } from './HeroStage.svelte';

	/** Hero Squad's heroes over the symbols, under the win lines (Game.svelte). HeroStage does the drawing. */
	const context = getContext();
	let api: HeroStageApi | undefined;
	$effect(() => {
		if (heroPickUi.open) api?.stopShowcase();
	});

	context.eventEmitter.subscribeOnMount({
		heroPlay: ({ hero, performer, landed, levelUp, onCell }) => api?.play(hero, performer, landed, levelUp, onCell),
		heroMove: ({ heroes }) => api?.move(heroes),
		koJab: ({ cells, colour, strong, fast }) => api?.jab(cells, { colour, strong, fast }),
		koFinisher: ({ colour }) => api?.finisher(colour),
		heroBanner: ({ performer }) => api?.banner(performer),
		heroShowcase: ({ performer, startedAt }) => { void api?.showcase(performer, startedAt); },
		featureReelsClear: () => api?.stopShowcase(),
		heroLayerSpinEnd: () => api?.spinEnd(),
		heroLayerClear: () => api?.clear(),
		heroLayerRestore: ({ heroes }) => api?.restore(heroes),
	});
</script>

<BoardContainer>
	<HeroStage onready={(stage) => (api = stage)} />
</BoardContainer>
