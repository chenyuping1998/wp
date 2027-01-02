<script lang="ts">
	// Calls onstep(value) whenever `value` changes after the first one (Win.svelte: the big-win plaque climbing a tier
	// as the count passes it). Renders nothing.
	const props: { value: string; onstep: (value: string) => void } = $props();
	let last: string | null = null;
	$effect(() => {
		const v = props.value;
		if (last !== null && v !== last) props.onstep(v);
		last = v;
	});
</script>
