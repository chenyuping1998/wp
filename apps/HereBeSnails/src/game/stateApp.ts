import { createApp, setTextureMemory } from 'pixi-svelte';

import assets from './assets';

// Phone memory (house-rules G10 / preflight B16): drop the CPU copy of each image once it is on the
// GPU and draw 3x phone screens at 2x. Nothing in this game reads image pixels on the CPU.
setTextureMemory({ releaseUploadedImages: true, maxResolution: 2 });

// The buy menu's pictures are page backgrounds (components/ui/ModalBuyBonus.svelte): the stage never draws them, so it does
// not decode them either. Nor the two switches' plates, nor the beasts' pictures of the opening screen and the rules.
const PAGES_ONLY = ['maCard_', 'maBoost', 'maBeast_'];
const stageAssets = Object.fromEntries(Object.entries(assets).filter(([key]) => !PAGES_ONLY.some((start) => key.startsWith(start)))) as typeof assets;

export const { stateApp } = createApp({ assets: stageAssets });
