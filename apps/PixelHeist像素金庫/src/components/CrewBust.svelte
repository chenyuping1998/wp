<script lang="ts">
	import { Rectangle, Texture } from 'pixi.js';
	import { BaseSprite, getContextApp } from 'pixi-svelte';
	import { crewStillKey } from '../game/crewSheets';
	import type { HeroId } from '../game/featureRules';

	/** a crew member's head, cut from the standing picture (the change button on the bar) */
	const props: { hero: HeroId; y?: number; size: number } = $props();
	const app = getContextApp();
	/** where each head sits in the 104x150 still, 46 px square */
	const HEAD: Record<HeroId, [number, number]> = { hacker: [27, 0], locksmith: [22, 0], demolition: [28, 0] };
	const texture = $derived.by(() => {
		const still = ((app.stateApp.loadedAssets ?? {}) as Record<string, unknown>)[crewStillKey(props.hero)];
		if (!(still instanceof Texture)) return Texture.EMPTY;
		const [x, y] = HEAD[props.hero];
		return new Texture({ source: still.source, frame: new Rectangle(still.frame.x + x, still.frame.y + y, 46, 46) });
	});
</script>

<BaseSprite {texture} y={props.y ?? 0} width={props.size} height={props.size} anchor={0.5} roundPixels />
