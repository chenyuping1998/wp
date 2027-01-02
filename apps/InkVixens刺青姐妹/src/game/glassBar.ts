// Bet bar v5 (ui/GlassBar.svelte): the only colours this game sets. Everything on the bar is white on dark glass except
// the accent: labels, hover, "on" states and the win figure. Its panels, the info pages and the buy menu read the same two.
export const GLASS_BAR = {
	/** stencil ink, the green-blue of a fresh transfer; bright enough for 20 px text on the scene */
	accent: '#6fe0cf',
	/** black ink: pop-up panels, the bet list and the buy menu */
	panel: '#0c1417',
	/** corner shading under the bar */
	scrim: 0.62,
};
