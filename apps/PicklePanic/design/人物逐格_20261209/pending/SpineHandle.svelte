<script lang="ts">
	/**
	 * Hands the enclosing SpineProvider's Spine to its parent (2026-12-21, castDrawn.ts): Mascot.svelte reads the rig's
	 * own track time on every rig update to show the drawing for it. Renders nothing.
	 */
	import { getContextSpine } from 'pixi-svelte';

	const { onspine }: { onspine: (spine: ReturnType<typeof getContextSpine>) => void } = $props();
	onspine(getContextSpine());
</script>
