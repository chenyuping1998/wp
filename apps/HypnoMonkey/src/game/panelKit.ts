import { base } from '$app/paths';

/**
 * THE PAINTED PANEL KIT for the HTML panels (12-09 overhaul, house-rules D8): the circus popup frame, option tiles,
 * call-to-action button and the buy window's feature card, cut by design/art-1209/install/build_panel_kit.py
 * (batch1 popup-frame-a / option-tiles-a / cta-button-a / feature-card-a), which prints the slices below.
 *
 * installPanelKit() sets, on <html>, one CSS custom property per part, ready for `border-image`:
 *   --hm-<part>     url(...) <slice> fill / <widths> <repeat>
 *   --hm-<part>-w   the border widths (pair with `border-style: solid; border-color: transparent`)
 * so a panel is themed with `border: solid transparent; border-width: var(--hm-popup-w); border-image: var(--hm-popup)`.
 * The URLs are `${base}/assets/…`, like ModalBuyBonus's art(): they resolve at any deploy depth (house-rules D9 /
 * preflight B15). Every face is cream except tileSel / cta / ctaLit (red): words on them are dark / cream.
 */
type Part = { file: string; slice: [number, number, number, number]; width: [number, number, number, number]; repeat?: string };

export const PANEL_KIT = {
	/** 640x409: red-and-gold rails, candy knobs on the corners (inside the 90 px slice) */
	popup: { file: 'popup.png', slice: [90, 90, 90, 90], width: [26, 26, 26, 26] },
	/** 240x92: cream option tile in a red rim / the selected one, red face in a gold rim */
	tile: { file: 'tile.png', slice: [22, 24, 22, 22], width: [10, 10, 10, 10] },
	tileSel: { file: 'tile_sel.png', slice: [23, 23, 24, 25], width: [10, 10, 10, 10] },
	/** 320x110: red push button in a gold rim / lit (orange face, bright rim): same box, texel for texel */
	cta: { file: 'cta.png', slice: [32, 34, 36, 34], width: [12, 13, 14, 13] },
	ctaLit: { file: 'cta_lit.png', slice: [32, 34, 36, 34], width: [12, 13, 14, 13] },
	/** 400x624: the buy window's feature card; a candy-striped header band, repeated (round) so the stripes keep their slant */
	card: { file: 'card.png', slice: [76, 35, 37, 35], width: [30, 14, 15, 14], repeat: 'round' },
} satisfies Record<string, Part>;

export const panelKitUrl = (file: string) => `${base}/assets/sprites/hypnoUi/panel_kit/${file}`;

const barKitUrl = (file: string) => `${base}/assets/sprites/hypnoUi/bar_kit/${file}`;

export function installPanelKit(root: HTMLElement = document.documentElement) {
	// the pop-ups' close button: the bar's painted round button and close mark
	root.style.setProperty('--hm-close', `url('${barKitUrl('round.png')}')`);
	root.style.setProperty('--hm-close-lit', `url('${barKitUrl('round_lit.png')}')`);
	root.style.setProperty('--hm-close-mark', `url('${barKitUrl('icon_close.png')}')`);
	for (const [name, part] of Object.entries(PANEL_KIT) as [string, Part][]) {
		const widths = part.width.map((v) => `${v}px`).join(' ');
		root.style.setProperty(`--hm-${name}`, `url('${panelKitUrl(part.file)}') ${part.slice.join(' ')} fill / ${widths} ${part.repeat ?? 'stretch'}`);
		root.style.setProperty(`--hm-${name}-w`, widths);
	}
}
