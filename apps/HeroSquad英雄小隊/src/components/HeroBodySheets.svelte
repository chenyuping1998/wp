<script lang="ts">
	/**
	 * Keeps only the PICKED hero's body sheets in memory (2026-12-19, Engine: "the game repeatedly crashed during
	 * Free Spins rounds" on an iPhone 12). The three heroes' castbig sets were ~70 MB decoded together, and only one
	 * hero ever stands beside the board. This loads the picked hero's seven sheets (game/assets.ts HERO_BODY_SHEETS)
	 * into loadedAssets, where PixelFigure reads them reactively — until they arrive its tables fall back to the
	 * sheets it has (each one checks the drawing count first). On a hero change the old set leaves loadedAssets at
	 * once and is unloaded (GPU and decoded copy) a little later, so a drawing still on screen is never destroyed
	 * under it.
	 */
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';

	import { HERO_BODY_SHEETS } from '../game/assets';
	import { heroPick } from '../game/heroPick.svelte';
	import type { HeroId } from '../game/featureRules';

	const app = getContextApp();
	/** long enough for any reaction of the old hero to have finished (the longest sheet runs ~2 s) */
	const UNLOAD_AFTER_MS = 8000;

	const srcs = (hero: HeroId) => Object.values(HERO_BODY_SHEETS[hero]).map((entry) => entry.src);
	let wanted: HeroId | null = null;

	const unload = (hero: HeroId) => {
		if (hero === wanted) return;
		const assets = { ...(app.stateApp.loadedAssets ?? {}) };
		for (const key of Object.keys(HERO_BODY_SHEETS[hero])) delete assets[key];
		app.stateApp.loadedAssets = assets;
		setTimeout(() => {
			if (hero === wanted) return;
			for (const src of srcs(hero)) void PIXI.Assets.unload(src).catch(() => {});
		}, UNLOAD_AFTER_MS);
	};

	const load = async (hero: HeroId) => {
		const entries = Object.entries(HERO_BODY_SHEETS[hero]);
		const loaded = await Promise.all(
			entries.map(async ([key, { src }]) => {
				try {
					const sheet = await PIXI.Assets.load<PIXI.Spritesheet>(src);
					return [key, Object.values(sheet.textures)] as const;
				} catch (error) {
					console.error(error);
					return null;
				}
			}),
		);
		// the pick moved on while these were loading: leave them for unload()
		if (hero !== wanted) {
			unload(hero);
			return;
		}
		const assets = { ...(app.stateApp.loadedAssets ?? {}) } as Record<string, unknown>;
		for (const item of loaded) if (item) assets[item[0]] = item[1];
		app.stateApp.loadedAssets = assets as typeof app.stateApp.loadedAssets;
	};

	$effect(() => {
		const hero = heroPick.hero;
		const previous = wanted;
		wanted = hero;
		if (previous && previous !== hero) unload(previous);
		void load(hero);
	});
</script>
