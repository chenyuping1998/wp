<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import type { WinLevelAlias } from '../game/winLevelMap';

	/** The backdrop of a big win: one painting per title, the next one opens over the last as the count climbs. */
	const props: { alias: WinLevelAlias; t: number; since: number } = $props();
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const scale = $derived(Math.max(canvas.width / 1920, canvas.height / 1080));

	const KEYS: Record<WinLevelAlias, string> = { zero: 'swWinBg_big', big: 'swWinBg_big', superwin: 'swWinBg_super', mega: 'swWinBg_mega', epic: 'swWinBg_epic', max: 'swWinBg_epic' };
	/**
	 * Lying down, the figure stands over the right end of the painting: columns, windows, crates, in its own cream and yellow.
	 * That end goes down into a deeper shade of the painting's own colour (as the halls do, Background.svelte). Upright it
	 * stands before the plain middle and needs none.
	 */
	const SHADE: Record<WinLevelAlias, { tint: number; alpha: number }> = {
		zero: { tint: 0x5d4220, alpha: 0.5 }, big: { tint: 0x5d4220, alpha: 0.5 }, superwin: { tint: 0x35604f, alpha: 0.52 },
		mega: { tint: 0x5e1c16, alpha: 0.46 }, epic: { tint: 0x17393b, alpha: 0.46 }, max: { tint: 0x17393b, alpha: 0.46 },
	};
	const ORDER: WinLevelAlias[] = ['big', 'superwin', 'mega', 'epic'];
	const below = $derived(ORDER[Math.max(0, ORDER.indexOf(props.alias === 'max' ? 'epic' : props.alias) - 1)]);
	const opened = $derived(Math.min(1, props.since / 0.35));
	const breathe = $derived(1.02 + 0.012 * Math.sin(props.t * 0.9));
</script>

<Container x={canvas.width / 2} y={canvas.height / 2} alpha={Math.min(1, props.t / 0.2)}>
	<Container>
		{#if opened < 1 && props.alias !== 'big'}
			<Sprite key={KEYS[below]} anchor={0.5} width={1920 * scale * breathe} height={1080 * scale * breathe} />
		{/if}
	</Container>
	<Sprite key={KEYS[props.alias]} anchor={0.5} width={1920 * scale * (breathe + 0.12 * (1 - opened))} height={1080 * scale * (breathe + 0.12 * (1 - opened))} alpha={props.alias === 'big' ? 1 : opened} />
	<Container>
		{#if canvas.width >= canvas.height}
			<Sprite key="fxCalm" anchor={0.5} width={canvas.width} height={canvas.height} {...SHADE[props.alias]} />
		{/if}
	</Container>
	<Sprite key="swWinBurst" anchor={0.5} width={1500 * scale} height={1500 * scale} rotation={props.t * 0.16} alpha={0.28 + 0.1 * Math.sin(props.t * 2.4)} />
</Container>
