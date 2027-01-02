<script lang="ts">
	import { getContextSpine } from 'pixi-svelte';
	import { untrack } from 'svelte';

	const props: { animation: string; time: number; mix?: number; onpose?: (spine: ReturnType<typeof getContextSpine>) => void } = $props();
	import { filterRig } from '../game/artFiltering';
	const spine = getContextSpine();
	if (untrack(() => props.animation) !== 'cast') filterRig(spine.skeleton.slots);
	const track = spine.state.setAnimation(0, untrack(() => props.animation), false);
	// Track 0 applies with MixBlend.first, so alpha < 1 blends the clip toward the setup (rest) pose: the same
	// motion, scaled down, still starting and ending exactly on the reel art.
	track.alpha = untrack(() => props.mix ?? 1);

	// The same clock drives the pose and its blend with the resting symbol.
	// Apply immediately so the shared Spine ticker cannot play an older pose.
	$effect(() => {
		track.trackTime = props.time;
		spine.update(0);
		untrack(() => props.onpose?.(spine));
	});
</script>
