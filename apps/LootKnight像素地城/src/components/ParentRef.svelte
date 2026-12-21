<script lang="ts">
	// Hands the pixi Container this component sits in to `onref` (pixi-svelte's Container keeps its instance private).
	import type { Container } from 'pixi.js';
	import { getContextParent } from 'pixi-svelte';

	const props: { onref: (container: Container) => void } = $props();
	props.onref(getContextParent().parent);
</script>
