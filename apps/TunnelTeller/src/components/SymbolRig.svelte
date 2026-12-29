<script lang="ts">
	/** A base-game symbol while it acts (game/symbolRig.ts): posed every rendered frame from `ms`. */
	import { untrack } from 'svelte';
	import type { Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import type { ActKind } from '../game/symbolRig';
	import { SymbolRigView } from '../game/symbolRigView';

	const props: { name: string; kind: ActKind; ms: number; size: number } = $props();
	const app = getContextApp();
	const parent = getContextParent();
	let rig: SymbolRigView | null = null;

	$effect(() => {
		const page = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.ttSymRig as Texture | undefined;
		if (!page) return;
		const mine = new SymbolRigView(page);
		rig = mine;
		untrack(() => {
			mine.pose(props.name, props.kind, props.ms, props.size);
			parent.parent.addChild(mine.view);
		});
		return () => {
			mine.destroy();
			if (rig === mine) rig = null;
		};
	});
	$effect(() => {
		const { name, kind, ms, size } = props;
		rig?.pose(name, kind, ms, size);
	});
</script>
