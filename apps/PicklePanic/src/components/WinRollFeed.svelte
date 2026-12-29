<script lang="ts">
	// hands the plaque's running figure to the bar's WIN (game/winRoll.svelte.ts); draws nothing
	import { winRoll } from '../game/winRoll.svelte';

	const props: { value: number; done: boolean } = $props();

	$effect(() => {
		if (!winRoll.rolling) return;
		winRoll.amount = props.value;
		if (props.done) winRoll.rolling = false;
	});
</script>
