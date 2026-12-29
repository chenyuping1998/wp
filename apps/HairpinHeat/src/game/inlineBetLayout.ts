// Where the inline stake list (ui/InlineBetMenu.svelte, bar v3) opens: right-
// aligned to the BET box, above it when there is room, else below, else pinned
// to the top; never wider than the screen.
export type BetAnchor = { left: number; top: number; width: number; height: number };

export function inlineBetLayout(a: BetAnchor, view: { width: number; height: number }) {
	const width = Math.min(408, Math.max(200, view.width - 24));
	const left = Math.max(12, Math.min(view.width - width - 12, a.left + a.width - width));
	const above = a.top - 20;
	const below = view.height - a.top - a.height - 20;
	// 12-09 (ported from Starboard Sweetheart 12-07 via Tunnel Teller 12-08): 560 (was 460) so a desktop screen shows
	// more of the ladder before it has to scroll; the SCROLL FOR MORE hint already shows only when the list runs past it.
	const height = Math.min(560, view.height - 24, Math.max(260, Math.max(above, below)));
	const top = above >= 260 ? Math.max(12, a.top - height - 8) : below >= 260 ? a.top + a.height + 8 : 12;
	return { left, top: Math.min(top, view.height - height - 12), width, height };
}
