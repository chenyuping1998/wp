<script lang="ts">
	import { Container } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import BoardContainer from './BoardContainer.svelte';
	import FlagRun from './FlagRun.svelte';

	/**
	 * The chequered flag over the housing's top-right rim (brief 1123D §3), waved by the DUEL (the moment
	 * the race is decided) and the finish-line reel (the car crossing). Fire-and-forget: nothing awaits it,
	 * so it can never hold a round. Mounted in Game.svelte UNDER BoardFrame: the housing hides the flag
	 * art's cut arm. A second wave while one is up restarts it.
	 */
	const context = getContext();
	let runs = $state<{ id: number; seconds: number; speed: number }[]>([]);
	let nextId = 1;
	context.eventEmitter.subscribeOnMount({
		flagWave: ({ seconds, speed }) => {
			runs = [{ id: nextId++, seconds, speed }];
		},
		featureReelsClear: () => {
			runs = [];
		},
	});
</script>

<BoardContainer>
	<Container>
		{#each runs as run (run.id)}
			<FlagRun seconds={run.seconds} speed={run.speed} ondone={() => (runs = runs.filter((r) => r.id !== run.id))} />
		{/each}
	</Container>
</BoardContainer>
