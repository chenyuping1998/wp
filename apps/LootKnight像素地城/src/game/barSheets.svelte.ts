/**
 * The three panels that stand on the bet bar (stake, autoplay, menu) are one DOM shell, ui/BarSheet.svelte. The bar
 * (ui/MummyBar.svelte) tells it where its controls are and what START does.
 */
export type SheetControl = 'bet' | 'auto' | 'menu';
/** a control's left and right edge and the console's upper edge, css pixels */
export type SheetAnchor = { left: number; right: number; top: number };

export const barSheets = $state({
	/** the autoplay panel is open (the menu's own flag is state-shared's `stateUi.menuOpen`, the stake list's the modal) */
	auto: false,
	startAuto: null as null | (() => void),
	anchor: null as null | ((control: SheetControl) => SheetAnchor),
});

/** on the console, flush with its control: the menu by the left edge, the others by the right */
export const sheetBox = (control: SheetControl, view: { width: number; height: number }) => {
	const at = barSheets.anchor?.(control) ?? { left: 12, right: view.width - 12, top: view.height - 90 };
	const width = Math.min(control === 'menu' && view.height > 420 ? 340 : 408, view.width - 24);
	const left = Math.max(12, Math.min(view.width - width - 12, control === 'menu' ? at.left : at.right - width));
	// a window too low for it over the console: it may cover the console
	const room = at.top - 20;
	const over = room >= 300;
	return { left, width, bottom: over ? view.height - at.top + 8 : 12, height: Math.min(470, over ? room : view.height - 24) };
};
