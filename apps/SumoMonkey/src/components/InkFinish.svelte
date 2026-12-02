<script lang="ts">
	import { getContextApp, getContextParent, createContextParent } from 'pixi-svelte';
	import { Container, Sprite, Mesh, UPDATE_PRIORITY } from 'pixi.js';
	import { type Snippet } from 'svelte';
	import { ART_FINISH, finishTexture, type ArtRole } from '../game/artFinish';

	const props: { role: ArtRole; children: Snippet } = $props();
	const app = getContextApp();
	const root = new Container();
	root.label = `ink finish ${props.role}`;
	getContextParent().addToParent(root);
	createContextParent(root);
	const finish = (node: Container) => {
		if (!node.visible || node.alpha === 0) return;
		if (node instanceof Sprite || node instanceof Mesh) node.texture = finishTexture(node.texture, ART_FINISH[props.role]);
		for (const child of node.children) finish(child);
	};
	$effect(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		const tick = () => finish(root);
		ticker?.add(tick, undefined, UPDATE_PRIORITY.HIGH);
		return () => ticker?.remove(tick);
	});
</script>

{@render props.children()}
