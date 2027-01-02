<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { Graphics, Sprite, getContextApp } from 'pixi-svelte';

	import { BOARD_ART_DOT as U } from '../game/constants';
	import { bitsAt, effectAt } from '../game/symbolBits';

	/** What a symbol throws while it acts (game/symbolBits.ts), on the art-pixel grid round the cell's centre. */
	type Props = { name: string; phase: 'win' | 'land'; t: number };
	const props: Props = $props();
	const app = getContextApp();
	/** the rendered effect of its act, kept mounted so that it never comes up over its neighbours */
	const shown = $derived.by(() => {
		if (props.phase !== 'win') return [];
		return effectAt(props.name, props.t).map((e) => {
			const found = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[e.key];
			const anchor = (found instanceof PIXI.Texture && found.defaultAnchor) || { x: 0.5, y: 0.5 };
			return { ...e, anchor: { x: anchor.x, y: anchor.y } };
		});
	});
	const dots = $derived(bitsAt(props.name, props.phase, props.t));
</script>

{#each shown as e, i (i)}
	<Sprite key={e.key} anchor={e.anchor} x={e.x * U} y={e.y * U} scale={{ x: e.flip ? -U : U, y: U }} alpha={e.on ? 1 : 0} />
{/each}
{#if dots.length}
	<Graphics
		draw={(g) => {
			g.clear();
			for (const [x, y, color, alpha] of dots) g.rect(x * U, y * U, U, U).fill({ color, alpha });
		}}
	/>
{/if}
