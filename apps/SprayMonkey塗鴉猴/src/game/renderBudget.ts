import { setMaxResolution } from 'pixi-svelte';

// Bound the canvas and resolution-dependent render targets on DPR 3 phones.
setMaxResolution(2);
