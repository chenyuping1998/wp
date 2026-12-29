import { createApp, setTextureMemory } from 'pixi-svelte';

import assets from './assets';

// 2026-12-09 (Sumo Monkey front v51 port, house-rules G10): release each image's CPU copy once it is on the GPU and
// render at most 2x, so the hand-drawn cast frames added in this round fit an iPhone 12. No code here reads image
// pixels on the CPU (checked 12-09); anything that ever does must call isReleased/rehydrate (see SumoMonkey artFinish.ts).
setTextureMemory({ releaseUploadedImages: true, maxResolution: 2 });

export const { stateApp } = createApp({ assets });
