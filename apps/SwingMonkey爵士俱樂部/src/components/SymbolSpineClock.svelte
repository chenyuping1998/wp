<script lang="ts">
	import { getContextSpine } from 'pixi-svelte';
	import { onMount } from 'svelte';

	const props: {
		clip: 'idle' | 'land' | 'win';
		connect: (seek?: (seconds: number) => void) => void;
	} = $props();
	const spine = getContextSpine();
	spine.autoUpdate = false;
	const track = spine.state.setAnimation(0, props.clip, false);
	// The editor shows the original painting for reference. In play the
	// instrument mesh draws it and the Spine track supplies the ink accents.
	if (props.clip === 'win') spine.skeleton.findSlot('subject')?.setAttachment(null);

	const seek = (seconds: number) => {
		track.trackTime = seconds;
		spine.update(0);
	};

	seek(0);
	onMount(() => {
		props.connect(seek);
		return () => props.connect();
	});
</script>
