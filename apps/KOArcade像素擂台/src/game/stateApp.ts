import { createApp } from 'pixi-svelte';
import { TextureSource, TextureStyle } from 'pixi.js';

import assets from './assets';

TextureStyle.defaultOptions.scaleMode = 'nearest';
TextureSource.defaultOptions.autoGenerateMipmaps = false;

export const { stateApp } = createApp({ assets });
