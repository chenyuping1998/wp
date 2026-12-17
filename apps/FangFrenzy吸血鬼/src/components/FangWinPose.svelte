<script lang="ts">
	import { getContextSpine } from 'pixi-svelte';
	import { untrack } from 'svelte';

	const props: { animation: string; time: number } = $props();
	const spine = getContextSpine();
	const track = spine.state.setAnimation(0, untrack(() => props.animation), false);

	// The same clock drives the pose and its blend with the resting symbol.
	// Apply immediately so the shared Spine ticker cannot play an older pose.
	$effect(() => {
		track.trackTime = props.time;
		spine.update(0);
	});
</script>
