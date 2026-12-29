<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import type { WinLevelAlias } from '../game/winLevelMap';

	/** The page behind a big win: one painting per title, the next one opens over the last as the count climbs. */
	const props: { alias: WinLevelAlias; t: number; since: number } = $props();
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const scale = $derived(Math.max(canvas.width / 1920, canvas.height / 1080));

	const ORDER = ['big', 'super', 'mega', 'epic', 'max'] as const;
	const STEP: Record<WinLevelAlias, number> = { zero: 0, big: 0, superwin: 1, mega: 2, epic: 3, max: 4 };
	const step = $derived(STEP[props.alias]);
	const opened = $derived(Math.min(1, props.since / 0.35));
	const breathe = $derived(1.02 + 0.012 * Math.sin(props.t * 0.9));
</script>

<Container x={canvas.width / 2} y={canvas.height / 2} alpha={Math.min(1, props.t / 0.2)}>
	<Container>
		{#if opened < 1 && step > 0}
			<Sprite key={`maWinBg_${ORDER[step - 1]}`} anchor={0.5} width={1920 * scale * breathe} height={1080 * scale * breathe} />
		{/if}
	</Container>
	<Sprite key={`maWinBg_${ORDER[step]}`} anchor={0.5} width={1920 * scale * (breathe + 0.12 * (1 - opened))} height={1080 * scale * (breathe + 0.12 * (1 - opened))} alpha={step ? opened : 1} />
</Container>
