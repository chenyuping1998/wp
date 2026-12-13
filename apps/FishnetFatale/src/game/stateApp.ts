import { createApp, setTextureMemory } from 'pixi-svelte';

import assets from './assets';

// phone memory (house-rules G10, preflight B16): close each image's decoded copy once it is on the GPU, and render a
// 3x phone at 2x. Nothing in this app reads an image's pixels on the CPU (no getImageData / drawImage / extract).
setTextureMemory({ releaseUploadedImages: true, maxResolution: 2 });

export const { stateApp } = createApp({ assets });
