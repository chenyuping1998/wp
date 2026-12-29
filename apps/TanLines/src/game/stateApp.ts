import { createApp, setTextureMemory } from 'pixi-svelte';

import assets from './assets';

// Phone memory (house-rules G10 / preflight B16; Sumo Monkey 12-06): drop the CPU copy of each image once it is on the
// GPU and draw 3x phone screens at 2x. Nothing in this game reads image pixels on the CPU.
setTextureMemory({ releaseUploadedImages: true, maxResolution: 2 });

export const { stateApp } = createApp({ assets });
