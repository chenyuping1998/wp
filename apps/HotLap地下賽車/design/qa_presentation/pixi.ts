// Narrow re-exports avoid booting the unrelated gameplay/Spine/audio stack.
export { default as Container } from '../../../../packages/pixi-svelte/src/lib/components/Container.svelte';
export { default as Graphics } from '../../../../packages/pixi-svelte/src/lib/components/Graphics.svelte';
export { default as Sprite } from '../../../../packages/pixi-svelte/src/lib/components/Sprite.svelte';
export { default as BaseSprite } from '../../../../packages/pixi-svelte/src/lib/components/BaseSprite.svelte';
export { default as Text } from '../../../../packages/pixi-svelte/src/lib/components/Text.svelte';
export { getContextApp, setContextApp, getContextParent, createContextParent } from '../../../../packages/pixi-svelte/src/lib/context.svelte';
export const setFontKit = () => {};
export const setLocalFonts = () => {};

export {default as SpineProvider} from '../../../../packages/pixi-svelte/src/lib/components/SpineProvider.svelte';
export {default as SpineTrack} from '../../../../packages/pixi-svelte/src/lib/components/SpineTrack.svelte';
export {getContextSpine} from '../../../../packages/pixi-svelte/src/lib/context.svelte';
