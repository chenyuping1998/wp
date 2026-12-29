<script lang="ts">
	import { Sprite } from 'pixi-svelte';

	import type { CastCue, CastWho } from '../game/castActs';
	import { CAST_RIGS } from '../game/castRigs';
	import { noteCue } from '../game/castLog';
	import type { Stride } from '../game/castStride';
	import type { Travel } from '../game/pageLayout';
	import { stateGame } from '../game/stateGame.svelte';
	import CastRig from './CastRig.svelte';

	/** A lead on (0, 0) between its feet, facing right as drawn. `height`: px of the man of the house as he stands, for either of them: the
	 *  neighbour is lower. Both have a rig (castRigs.ts); without one it would be a picture of it that does not move. */
	const props: { who: CastWho; height: number; /** of the page it stands on; left out: all of it */ travel?: Travel; /** it walks */ stride?: Stride | null; cue?: { kind: CastCue; seq: number }; /** nobody can see it now: it does not move */ asleep?: boolean } = $props();
	const rig = $derived(CAST_RIGS[props.who]);
	// the cues it would be given are written down (game/castLog.ts)
	let heard = props.cue ? -1 : stateGame.castReaction.seq;
	$effect(() => {
		const cue = props.cue ?? stateGame.castReaction;
		if (rig || cue.seq === heard) return;
		heard = cue.seq;
		noteCue(props.who, cue.kind, 'no rig');
	});
</script>

{#if rig}
	<CastRig who={props.who} scale={props.height / rig.height} travel={props.travel} stride={props.stride} cue={props.cue} asleep={props.asleep} />
{:else}
	<Sprite key={`lkCast_${props.who}`} anchor={{ x: 0.5, y: 1 }} width={props.height * 0.5} height={props.height} />
{/if}
