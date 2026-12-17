/**
 * The bar kit's painted parts for the HTML panels, as CSS custom properties on :root (house-rules A21; ported from
 * Fishnet Fatale's game/htmlKit.ts 12-17). The shared popup (components-shared/Popup.svelte) closes with the system
 * font's bare "×"; components/ui/Modals.svelte hides that glyph and draws the bar's own round button with its painted
 * close icon.
 *
 *   --tl-disc / -lit     the bar's round button (a teal face in cream piping / the brighter lit face)
 *   --tl-ic-close        the bar's painted close icon (cream cross in coral and navy)
 *   --tl-panel           the pop-ups' card (white poles, a teal band, coral corner flaps, a light SAND field): the shared
 *                        cards (confirm, autoplay notice, settings, error) wear it as a border-image (Modals.svelte)
 *   --tl-cta / -lit      the coral START button / lit: the cards' CONFIRM
 *   --tl-tile / -hover / -sel  an option tile (navy field, cream rim) / under the pointer (lighter blue) / the selected
 *                        one (teal field): the cards' other buttons (the settings ON / OFF)
 *   --tl-slider-track / -fill / -knob  the bar menu's volume slider (navy groove, teal fill, volleyball knob): the
 *                        settings panel's volume meters (components/ui/ModalSettingsSound.svelte)
 *   --tl-*-text          the words drawn on each of those, BAR_KIT.colors: the sand field and START take navy, the navy
 *                        tile cream, the hovered tile sunflower, the teal selected tile navy (the pixi pop-ups use the
 *                        same table, so the HTML cards and the bar's own pop-ups cannot drift apart)
 *
 * The URLs are barKit.ts's: static `new URL('../../assets/…', import.meta.url)` strings two folders under the app, so
 * they resolve inside the package in dev and in the build (house-rules D9 / preflight B15).
 */
import { BAR_KIT } from './barKit';

const url = (href: string | undefined) => (href ? `url("${href}")` : 'none');
const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const C = BAR_KIT.colors;

export const HTML_KIT: Record<string, string> = {
	'--tl-disc': url(BAR_KIT.round.src),
	'--tl-disc-lit': url(BAR_KIT.roundLit.src),
	'--tl-ic-close': url(BAR_KIT.icons.menuClose?.src),
	'--tl-panel': url(BAR_KIT.popPanel.src),
	'--tl-cta': url(BAR_KIT.popCta.src),
	'--tl-cta-lit': url(BAR_KIT.popCtaLit.src),
	'--tl-tile': url(BAR_KIT.popTile.src),
	'--tl-tile-hover': url(BAR_KIT.popTileHover.src),
	'--tl-tile-sel': url(BAR_KIT.popTileSel.src),
	'--tl-slider-track': url(BAR_KIT.slider.track.src),
	'--tl-slider-fill': url(BAR_KIT.slider.fill.src),
	'--tl-slider-knob': url(BAR_KIT.slider.knob.src),
	'--tl-panel-text': hex(C.panelText),
	'--tl-panel-sub': hex(C.panelSub),
	'--tl-tile-text': hex(C.tileText),
	'--tl-tile-hover-text': hex(C.tileHoverText),
	'--tl-tile-sel-text': hex(C.tileSelText),
	'--tl-cta-text': hex(C.ctaText),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(HTML_KIT)) root.setProperty(name, value);
}
