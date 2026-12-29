/** where the bar shows WIN, canvas px: the middle of the figure, and `top`, the upper edge of the bar there. Written by the bar
 *  (components/ui/MummyBar.svelte), read by what flies there and by what is said right over it (LakeRow.svelte) */
export const barSpots = $state({ win: { x: 0, y: 0, top: 0 } });
