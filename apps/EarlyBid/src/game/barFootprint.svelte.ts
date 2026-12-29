// Where the bet bar stands, canvas px — written by ui/MummyBar.svelte (bar v3)
// from its fitted geometry (ui/mummyBarGeometry.ts barGroup), for anything that
// has to stand on or clear it. 0 = no bar has said (the shared bar).
//
//   scale       the group's fitted scale (1 = the template's size in the box)
//   consoleTop  the console's top edge
//   sideTop     the highest bar piece right of the housing
//
// The bar is fitted around the board and the figure (its top differs per screen shape), so the bar says where it is.
export const barFootprint = $state({ scale: 0, consoleTop: 0, sideTop: 0 });
