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
	'--swan-kit-disc': url(BAR_KIT.round.src),
	'--swan-kit-disc-lit': url(BAR_KIT.roundLit.src),
	'--swan-kit-ic-close': url(BAR_KIT.icons.menuClose?.src),
	'--swan-kit-panel': url(BAR_KIT.popPanel.src),
	/** the card's paper again, under it: a nine-sliced border image shows hairlines between its pieces on a 1x screen */
	'--swan-kit-panel-under': 'linear-gradient(#fae9c8, #fae9c8) center / calc(100% - 16px) calc(100% - 16px) no-repeat border-box',
	'--swan-kit-cta': url(BAR_KIT.popCta.src),
	'--swan-kit-cta-lit': url(BAR_KIT.popCtaLit.src),
	'--swan-kit-tile': url(BAR_KIT.popTile.src),
	'--swan-kit-tile-hover': url(BAR_KIT.popTileHover.src),
	'--swan-kit-tile-sel': url(BAR_KIT.popTileSel.src),
	'--swan-kit-slider-track': url(BAR_KIT.slider.track.src),
	'--swan-kit-slider-fill': url(BAR_KIT.slider.fill.src),
	'--swan-kit-slider-knob': url(BAR_KIT.slider.knob.src),
	'--swan-kit-panel-text': hex(C.panelText),
	'--swan-kit-panel-sub': hex(C.panelSub),
	/** the option tile's flat face (bar/tile.webp) */
	'--swan-kit-tile-face': '#204b38',
	/** the smallest running text of the panels: the root is 12 px on phones */
	'--swan-least': 'clamp(10.5px, 3.1vw, 13px)',
	'--swan-kit-tile-text': hex(C.tileText),
	'--swan-kit-tile-hover-text': hex(C.tileHoverText),
	'--swan-kit-tile-sel-text': hex(C.tileSelText),
	'--swan-kit-cta-text': hex(C.ctaText),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(HTML_KIT)) root.setProperty(name, value);
}
