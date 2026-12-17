<script lang="ts">
	/**
	 * The key's turn (game/kotanuki.ts, 15 drawings): half round, up on end, the cord flicks, it settles. Before and
	 * after the act it is the key's tile (ttUpKEY); during it the drawing is shown at the tile's own ink size and
	 * centre (kotanukiFrames.json key.fit / key.anchor), so the hand-overs do not move.
	 */
	import { BaseSprite, Sprite, getContextApp } from 'pixi-svelte';
	import type { Texture } from 'pixi.js';
	import { KOTANUKI, KOTANUKI_ASSET, KEY_MS, actTextures, drawingAt } from '../game/kotanuki';

	type Props = { start?: number; now: number; size: number; duration?: number };
	const props: Props = $props();
	const app = getContextApp();
	const age = $derived(props.start === undefined ? -1 : props.now - props.start);
	const d = $derived(age < 0 ? -1 : drawingAt('key', age, props.duration ?? KEY_MS));
	const frames = $derived(actTextures('key', app.stateApp.loadedAssets?.[KOTANUKI_ASSET.key] as Texture | undefined));
	const k = $derived((props.size * KOTANUKI.key.fit) / KOTANUKI.key.cell);
</script>

{#if d >= 0 && frames[d]}
	<BaseSprite texture={frames[d]} anchor={{ x: KOTANUKI.key.anchor[0], y: KOTANUKI.key.anchor[1] }} scale={k} />
{:else}
	<Sprite key="ttUpKEY" anchor={0.5} width={props.size} height={props.size} />
{/if}
