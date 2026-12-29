<script lang="ts">
	import { noteCue } from '../game/castLog';
	import { createActs, type CastCue, type CastWho } from '../game/castActs';
	import type { RigFigure } from '../game/castSpine43';
	import { showPace } from '../game/showClock';
	import type { Stride } from '../game/castStride';
	import type { Travel } from '../game/pageLayout';
	import { stateGame } from '../game/stateGame.svelte';
	import RigView from './RigView.svelte';

	/** One of the two leads: it stands on (0, 0) of its parent, `scale` px to the unit. */
	const props: { who: CastWho; scale: number; travel?: Travel; stride?: Stride | null; /** cues of its own instead of the show's */ cue?: { kind: CastCue; seq: number }; asleep?: boolean } = $props();

	let acts = $state.raw<ReturnType<typeof createActs> | null>(null);
	const raise = (rig: RigFigure) => {
		// upstairs it is the middle of the night: between two cues he is asleep on his feet
		const own = createActs(rig.state, props.who, () => (props.who === 'neighbour' && !props.cue && stateGame.scene === 'hold' ? 'doze' : 'idle'));
		acts = own;
		return own.tick;
	};

	// a figure with cues of its own starts on the one it is given
	let heard = props.cue ? -1 : stateGame.castReaction.seq;
	$effect(() => {
		const cue = props.cue ?? stateGame.castReaction;
		if (!acts || cue.seq === heard) return;
		heard = cue.seq;
		noteCue(props.who, cue.kind, `${acts.now()}@${acts.time().toFixed(2)}`);
		acts.cue(cue.kind, showPace());
	});
</script>

<RigView who={props.who} scale={props.scale} travel={props.travel} stride={props.stride} asleep={props.asleep} {raise} />
