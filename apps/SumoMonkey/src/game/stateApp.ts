import { createApp, setTextureMemory } from 'pixi-svelte';

import assets from './assets';

// 2026-12-06 Engine live test: crash on an iPhone 12 when the rules opened (WebKit 390x844@3x: ~1.35 GB before
// any panel). Release each image's CPU copy once it is on the GPU, and render at most 2x. design/qa/memory_1206/
setTextureMemory({ releaseUploadedImages: true, maxResolution: 2 });

export const { stateApp } = createApp({ assets });
