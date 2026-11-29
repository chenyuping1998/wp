import { getContextApp } from 'pixi-svelte';
export const dimensions = $state({ width: 1422, height: 800 });
export const stateUrlDerived = { lang: () => 'en' };
export const getContext = () => ({ ...getContextApp(), stateLayoutDerived: {
 mainLayout: () => dimensions, canvasSizes: () => dimensions,
}, stateGameDerived: { boardLayout: () => ({ y:0, height:0 }) } });
