/**
 * The 12-06 bet-bar kit's own measurements (static/assets/sprites/hairpinHeat/hud_1206/slices.json, cut by
 * new-games/hairpin-heat/art/2026-12-06-ui-kit/tools/cut_kit.py): nine-slice margins, the flat text field of
 * each plate, the empty face of each disc, the buy button's empty ribbon. The bar (components/ui/MummyBar.svelte,
 * mummyBarGeometry.ts) reads its plates and buttons from these numbers, never from copies, so the art and the
 * JSON can be swapped together.
 *
 * Fetched at run time, like cast43/index.json (castRig43.ts): SvelteKit serves static/ as Vite's public folder,
 * and a JS import of a file in it is refused (dev: 403 "Assets in public directory cannot be imported from
 * JavaScript"). The fetch starts when this module is first imported (uiTheme -> MummyBarGate), long before the
 * preloaded sprites are in; MummyBarGate mounts the bar once the numbers are here.
 */

export type Inset = { l: number; r: number; t: number; b: number };
/** l/r/t/b nine-slice margins, `field` the flat text area's insets, `size` the texture (all texture px) */
export type SliceEntry = Inset & { field?: Inset; size?: [number, number] };
export type HudSlices = {
	bar_console: SliceEntry;
	readout_plate: SliceEntry;
	/** face = the empty disc face's diameter / the image's width */
	round_btn: { face: number; size?: [number, number] };
	spin_btn: { face: number; size?: [number, number] };
	/** label = the empty ribbon as fractions of the image; drawsIcon = the game draws the chequered flag */
	buy_btn: { label: { x: number; y: number; w: number; h: number }; drawsIcon: boolean; size?: [number, number]; lines?: number };
	popup_frame: SliceEntry;
	option_tile: SliceEntry;
	option_tile_sel: SliceEntry;
};

const SLICES_URL = new URL('../../assets/sprites/hairpinHeat/hud_1206/slices.json', import.meta.url).href;

export const hudSlices = $state<{ data: HudSlices | null }>({ data: null });

let loading: Promise<void> | undefined;
export const loadHudSlices = () =>
	(loading ??= fetch(SLICES_URL)
		.then((response) => {
			if (!response.ok) throw new Error(`HTTP ${response.status} ${SLICES_URL}`);
			return response.json() as Promise<HudSlices>;
		})
		.then((data) => {
			hudSlices.data = data;
		})
		.catch((error) => {
			console.error('[hud_1206] slices.json did not load; the bet bar waits for it', error);
			// let a later call try again
			loading = undefined;
			setTimeout(loadHudSlices, 2000);
		}));

if (typeof window !== 'undefined') loadHudSlices();
