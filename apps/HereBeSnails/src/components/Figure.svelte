<script lang="ts">
	import type { CastCue, CastWho } from '../game/castActs';
	import { CAST_RIGS } from '../game/castRigs';
	import CastRig from './CastRig.svelte';

	/** A lead, `height` px high as it stands, on (0, 0) between its feet, facing right as drawn. */
	const props: { who: CastWho; height: number; cue?: { kind: CastCue; seq: number } } = $props();
	const scale = $derived(props.height / -CAST_RIGS[props.who].box[1]);
</script>

<CastRig who={props.who} {scale} cue={props.cue} />
