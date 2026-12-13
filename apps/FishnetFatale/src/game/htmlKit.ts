/**
 * The bar kit's painted parts for the HTML panels, as CSS custom properties on :root (house-rules A21, 12-13; after
 * Hairpin Heat's game/htmlKit.ts). The shared popup (components-shared/Popup.svelte) closes with the system font's bare
 * "×"; components/ui/Modals.svelte hides that glyph and draws the bar's own round button with its painted close icon.
 *
 *   --fn-disc / -lit  the bar's round button (navy enamel face in a chrome rim / the lit face)
 *   --fn-ic-close     the bar's painted close icon (white chrome cross)
 *
 * The URLs are barKit.ts's: static `new URL('../../assets/…', import.meta.url)` strings two folders under the app, so
 * they resolve inside the package in dev and in the build (house-rules D9 / preflight B15).
 */
import { BAR_KIT } from './barKit';

const url = (href: string | undefined) => (href ? `url("${href}")` : 'none');

export const HTML_KIT: Record<string, string> = {
	'--fn-disc': url(BAR_KIT.round.src),
	'--fn-disc-lit': url(BAR_KIT.roundLit.src),
	'--fn-ic-close': url(BAR_KIT.icons.menuClose?.src),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(HTML_KIT)) root.setProperty(name, value);
}
