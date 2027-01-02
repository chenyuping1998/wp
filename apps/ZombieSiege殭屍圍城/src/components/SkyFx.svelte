<script lang="ts" module>
	import type { SiegeFx } from '../game/siegeFx';
	/** an effect at x, y (canvas px), `at` ms after the start; `every`: again after that many ms; `rate`: how much faster */
	export type SkyCue = { name: SiegeFx; x: number; y: number; at: number; flip?: boolean; every?: number; rate?: number };
</script>

<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { Container, Sprite, getContextApp } from 'pixi-svelte';
	import { SIEGE_FX } from '../game/siegeFx';

	/** Rendered effects (design/build_siege_fx.mjs) on their own timetable: behind a full screen, or over the board. `age` ms on the cues' clock, `k` parent units per art px. */
	type Props = { cues: readonly SkyCue[]; age: number; k: number };
	const props: Props = $props();
	const app = getContextApp();

	// every cue keeps its sprite from the start: one mounted late would come up over the word and the amount
	const shown = $derived(
		props.cues.map((cue) => {
			const { frames, seconds } = SIEGE_FX[cue.name];
			const since = props.age - cue.at;
			const t = since < 0 ? -1 : (cue.every ? since % cue.every : since) * (cue.rate ?? 1);
			const on = t >= 0 && t < seconds * 1000;
			const key = `zsFx_${cue.name}${on ? Math.min(frames - 1, Math.floor((t / 1000 / seconds) * frames)) : 0}`;
			const found = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[key];
			const anchor = (found instanceof PIXI.Texture && found.defaultAnchor) || { x: 0.5, y: 0.5 };
			return { ...cue, key, on, anchor: { x: anchor.x, y: anchor.y } };
		}),
	);
</script>

<Container>
	{#each shown as s, i (i)}
		<Sprite key={s.key} anchor={s.anchor} x={Math.round(s.x)} y={Math.round(s.y)} scale={{ x: s.flip ? -props.k : props.k, y: props.k }} alpha={s.on ? 1 : 0} />
	{/each}
</Container>
