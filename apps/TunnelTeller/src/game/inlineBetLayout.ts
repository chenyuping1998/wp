// Where the inline bet list (components/ui/InlineBetMenu.svelte) opens: beside
// the BET box it was opened from, above it when there is room, kept on screen.
// From Mummy Mayhem's bar v3 (via Hypno Monkey), unchanged.
export type BetAnchor = { left: number; top: number; width: number; height: number };
export function inlineBetLayout(a: BetAnchor, view: { width: number; height: number }) {
	const width = Math.min(408, Math.max(200, view.width - 24));
	const left = Math.max(12, Math.min(view.width - width - 12, a.left + a.width - width));
	const above = a.top - 20;
	const below = view.height - a.top - a.height - 20;
	// 12-08 (ported from Starboard Sweetheart 12-07): 560 (was 460) so a desktop screen shows all ten amounts without
	// scrolling; a short screen still gets what fits and the list scrolls (InlineBetMenu shows SCROLL FOR MORE only then)
	const height = Math.min(560, view.height - 24, Math.max(260, Math.max(above, below)));
	const top = above >= 260 ? Math.max(12, a.top - height - 8) : below >= 260 ? a.top + a.height + 8 : 12;
	return { left, top: Math.min(top, view.height - height - 12), width, height };
}
