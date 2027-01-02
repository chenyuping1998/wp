// Where the bet bar stands, canvas px — written by ui/MummyBar.svelte (bar v3)
// from its fitted geometry (ui/mummyBarGeometry.ts barGroup), for anything that
// has to stand on or clear it. 0 = no bar has said (the shared bar).
//
//   scale       the group's fitted scale (1 = the template's size in the box)
//   consoleTop  the console's top edge
//   sideTop     the highest bar piece right of the housing — the floor line the
//               side figure would stand on if it read the bar instead of
//               uiTheme.barHeight + its DIAL_RISE (CastAlchemy.svelte)
//
// Why (2026-11-11): the old bar was a strip along the bottom whose spin dial
// stood under the figure's feet, so CastAlchemy put the soles DIAL_RISE above
// uiTheme.barHeight. Bar v3 is fitted around the board and the figure instead
// (its top differs per screen shape), so the bar says where it is.
//   right       the bar's rightmost edge (Cast.svelte keeps the side figure clear of it)
//   left        the console's left edge (the buy tile, left of it, hides in the free games)
//   leftWithBuy the bar's leftmost edge with the buy tile
//   top         the bar's highest point (the spin dial or the console)
export const barFootprint = $state({ scale: 0, consoleTop: 0, sideTop: 0, right: 0, left: 0, leftWithBuy: 0, top: 0, winX: 0, winY: 0 });
