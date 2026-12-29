import { createApp, setTextureMemory } from 'pixi-svelte';

import assets from './assets';

// 2026-12-11 (house-rules G10): the 12-11 art round (new background/wells/cell art, blast-wipe cloud, BONUS card
// art, stamp ring) took the locked-screen idle reading from 1094 to 1136 MB against the 1150 budget. Release each
// image's CPU copy once it is on the GPU, as Pickle Panic / Static Shift / Sumo Monkey do. Resolution is NOT capped
// here (3x phones keep 3x). No code here reads image pixels on the CPU (checked 12-11); anything that ever does must
// call isReleased/rehydrate (see SumoMonkey artFinish.ts).
setTextureMemory({ releaseUploadedImages: true });

export const { stateApp } = createApp({ assets });
