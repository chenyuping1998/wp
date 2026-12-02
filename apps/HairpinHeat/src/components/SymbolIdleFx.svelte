<script lang="ts">
	// Extra light on a symbol during its idle act. Only the koban stack and the WILD sign's gold
	// frame take it (an additive copy of their own art); nothing is drawn for the others.
	import { Sprite } from 'pixi-svelte';
	import type { IdleFrame } from '../game/symbolIdleMotion';
	type Props = { name: string; frame: IdleFrame; assetKey: string; width: number; height: number };
	const props: Props = $props();
	const GLINT: Record<string, { tint: number; alpha: number }> = {
		H5: { tint: 0xffe9b0, alpha: 0.32 },
		W: { tint: 0xffe2c4, alpha: 0.22 },
	};
	const glint = $derived(GLINT[props.name]);
</script>

{#if glint && props.frame.act > 0.01}
	<Sprite
		key={props.assetKey}
		anchor={0.5}
		width={props.width}
		height={props.height}
		tint={glint.tint}
		alpha={props.frame.act * glint.alpha}
		blendMode="add"
	/>
{/if}
