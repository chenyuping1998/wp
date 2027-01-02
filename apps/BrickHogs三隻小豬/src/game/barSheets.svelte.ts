/**
 * The panels that belong to the bet bar (autoplay, stake list, menu and the three pages the menu opens) are one DOM shell,
 * ui/GlassSheet.svelte. This file says which bar panel is open and where the shell stands; the bar's own edges come from
 * barFootprint (written by ui/GlassBar.svelte).
 */
import { barFootprint } from './barFootprint.svelte';

export type SheetPlace = 'bet' | 'auto' | 'menu' | 'centre' | 'notice';

export const barSheets = $state({
	/** the autoplay panel is open (the menu's flag is state-shared's `stateUi.menuOpen`, every other panel is a modal) */
	auto: false,
	/** START: the bar's own rules for beginning a run */
	startAuto: null as null | (() => void),
});

const WIDTH: Record<SheetPlace, number> = { bet: 384, auto: 384, menu: 332, centre: 760, notice: 420 };
const EDGE = 12;
/** under this the panel lies over the bar instead of on it (Stake's 400x225 pop-out) */
const ROOM = 236;

/**
 * left, bottom (null = centred), width and the height it may take, in the shell's own px: `zoom` makes it grow with the
 * bar on screens larger than 1600x900.
 */
export const sheetBox = (place: SheetPlace, view: { width: number; height: number }) => {
	const zoom = Math.max(1, Math.min(1.6, view.width / 1600, view.height / 900));
	const w = view.width / zoom;
	const h = view.height / zoom;
	const width = Math.min(WIDTH[place], w - EDGE * 2);
	if (place === 'centre' || place === 'notice') return { zoom, left: (w - width) / 2, bottom: null, width, height: Math.min(860, h - EDGE * 2) };
	const f = barFootprint;
	const wanted = place === 'menu' ? f.leftWithBuy / zoom : (f.edge || view.width - EDGE) / zoom - width;
	const left = Math.max(EDGE, Math.min(w - width - EDGE, wanted));
	// on a narrow screen a panel reaches across to the menu button and stands above that
	const top = (place === 'menu' || left < 60 ? f.menuTop : f.top) / zoom - 12;
	const over = top - EDGE < ROOM;
	const rim = h < 300 ? 6 : EDGE;
	return { zoom, left, width, bottom: over ? rim : h - top, height: over ? h - rim * 2 : Math.min(560, top - EDGE) };
};
