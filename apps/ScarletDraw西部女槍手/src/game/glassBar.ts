// Bet bar v5 (ui/GlassBar.svelte): the only colours this game sets. Everything on the bar is white on dark glass except
// the accent: labels, hover, "on" states and the win figure. Its panels, the info pages and the buy menu read the same two.
export const GLASS_BAR = {
	/** low sun, bright enough for 20 px text on the scene */
	accent: '#ffb35c',
	/** dark leather: pop-up panels, the bet list and the buy menu */
	panel: '#1b0e0b',
	/** corner shading under the bar */
	scrim: 0.62,
};
