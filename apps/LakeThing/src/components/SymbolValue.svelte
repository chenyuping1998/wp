<script lang="ts">
	import { Container } from 'pixi-svelte';

	import { overshoot } from '../game/animate';
	import { SYMBOL_SIZE, VALUE_FIELD } from '../game/constants';
	import { sinceChange } from '../game/since.svelte';
	import InkText from './InkText.svelte';

	/** The number on a part or on a bag of screws. It pops when it changes; the picture under it does not start over. */
	const props: { name: string; value?: number; raised?: number } = $props();
	const field = $derived(VALUE_FIELD[props.name]);
	const POP = 0.28;
	const since = sinceChange(
		() => props.raised ?? 0,
		() => POP,
	);
	const land = overshoot(2.4);
	const pop = $derived(since() === Infinity ? 1 : 1.55 - 0.55 * land(since() / POP));
</script>

{#if field && props.value !== undefined}
	<Container x={(field.x ?? 0) * SYMBOL_SIZE} y={field.y * SYMBOL_SIZE} scale={pop}>
		<InkText text={props.name === 'J' ? `+${props.value}` : props.value} fontSize={field.size * SYMBOL_SIZE} maxWidth={field.width * SYMBOL_SIZE} />
	</Container>
{/if}
