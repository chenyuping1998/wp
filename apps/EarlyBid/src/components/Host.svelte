<script lang="ts">
	import { Container } from 'pixi-svelte';

	import type { CastCue, CastWho } from '../game/castActs';
	import { CAST_RIGS } from '../game/castRigs';
	import type { HostStand } from '../game/hostPlacement';
	import CastRig from './CastRig.svelte';

	/**
	 * The host of a full-screen moment: the same rig as at the board's side, bigger, with cues of its own. The one at the
	 * side is off the stage meanwhile (Cast.svelte), so one figure moves at a time.
	 */
	const props: { who: CastWho; stand: HostStand; cue: { kind: CastCue; seq: number } } = $props();
	const files = $derived(CAST_RIGS[props.who]);
</script>

<Container x={props.stand.x} y={props.stand.y}>
	{#if files}
		<CastRig who={props.who} {files} scale={props.stand.scale} room={props.stand.room} cue={props.cue} />
	{/if}
</Container>
