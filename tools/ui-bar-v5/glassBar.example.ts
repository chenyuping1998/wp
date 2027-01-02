// Bet bar v5 (ui/GlassBar.svelte): the only colours a game sets. Copy to
// src/game/glassBar.ts. Everything on the bar is white on dark glass except the
// one accent: labels, hover, "on" states, and the win figure.
export const GLASS_BAR = {
	/** bright enough to read as 20 px text on the scene; never a dark colour */
	accent: '#6fe8ff',
	/** pop-up panels, the bet list and the buy menu's bet pill: a near-black in the game's hue */
	panel: '#0d141b',
	/** corner shading under the bar: 0.5 for dark scenes, 0.62 for bright, busy ones */
	scrim: 0.5,
};
