<script lang="ts">
	import type { Container } from 'pixi.js';
	import { getContextParent } from 'pixi-svelte';

	/** a node that something else fills (a rig's figure), put on the stage where this stands */
	const props: { node: Container } = $props();
	getContextParent().addToParent(props.node);
</script>
