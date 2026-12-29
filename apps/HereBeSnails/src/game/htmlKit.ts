/**
 * The bar kit's painted parts for the HTML panels, as CSS custom properties on :root (house-rules A21): the round button
 * and its close icon, the pop-ups' paper card, the red START button, the option tiles, the volume slider, and the colours of
 * the words on each (BAR_KIT.colors: the pixi pop-ups read the same table, so the two cannot drift apart).
 *
 * The URLs are barKit.ts's: static `new URL('../../assets/...', import.meta.url)` strings, two folders under the app, so
 * they resolve inside the package in dev and in the build (house-rules D9 / preflight B15).
 */
import { BAR_KIT } from './barKit';

const url = (href: string | undefined) => (href ? `url("${href}")` : 'none');
const hex = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
const C = BAR_KIT.colors;

export const HTML_KIT: Record<string, string> = {
	'--marg-kit-disc': url(BAR_KIT.round.src),
	'--marg-kit-disc-lit': url(BAR_KIT.roundLit.src),
	'--marg-kit-ic-close': url(BAR_KIT.icons.menuClose?.src),
	'--marg-kit-panel': url(BAR_KIT.popPanel.src),
	/* Plain paper under the nine-slice, its edge hidden behind the wooden frame: at one device pixel per CSS pixel the nine
	   pieces do not quite meet, and the dark hall showed through as hairlines across the page (seen 12-26). */
	'--marg-kit-panel-under': 'linear-gradient(#f2ddb4, #f2ddb4) center / calc(100% - 16px) calc(100% - 16px) no-repeat border-box',
	'--marg-kit-cta': url(BAR_KIT.popCta.src),
	'--marg-kit-cta-lit': url(BAR_KIT.popCtaLit.src),
	'--marg-kit-tile': url(BAR_KIT.popTile.src),
	'--marg-kit-tile-hover': url(BAR_KIT.popTileHover.src),
	'--marg-kit-tile-sel': url(BAR_KIT.popTileSel.src),
	'--marg-kit-slider-track': url(BAR_KIT.slider.track.src),
	'--marg-kit-slider-fill': url(BAR_KIT.slider.fill.src),
	'--marg-kit-slider-knob': url(BAR_KIT.slider.knob.src),
	'--marg-kit-panel-text': hex(C.panelText),
	'--marg-kit-panel-sub': hex(C.panelSub),
	'--marg-kit-tile-text': hex(C.tileText),
	'--marg-kit-tile-hover-text': hex(C.tileHoverText),
	'--marg-kit-tile-sel-text': hex(C.tileSelText),
	'--marg-kit-cta-text': hex(C.ctaText),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(HTML_KIT)) root.setProperty(name, value);
}
