// Where the bet bar stands, canvas px, written by ui/GlassBar.svelte for anything that has to stand on or clear it.
// 0 = no bar has said yet.
//
//   scale       the bar's standard-box scale
//   top         the top edge of the two big tiles
//   consoleTop, sideTop  the same line (kept for shared readers)
//   left        the inner edge of the left tile, right  the inner edge of the right tile
//   winX, winY  the middle of the WIN amount, where money flies to
//   leftWithBuy the bar's left edge, edge its right one, menuTop the menu button's upper edge
export const barFootprint = $state({ scale: 0, consoleTop: 0, sideTop: 0, right: 0, left: 0, leftWithBuy: 0, top: 0, edge: 0, menuTop: 0, winX: 0, winY: 0 });
