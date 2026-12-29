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
/** What the pictures that are cut in nine are painted in, read off them: it lies flat under their cuts (components/ui/_nine.scss). */
const GROUND = {
	panel: { band: 0xef6044, paper: 0xfef9ef, turned: 0xeaeadb, foot: 0xd2d6c1 },
	cta: { face: 0xca452f, foot: 0x932f1f },
	'cta-lit': { face: 0xda5f49, foot: 0xb3503f },
	tile: { face: 0x4c3339 },
	'tile-hover': { face: 0x6d494a },
	'tile-sel': { face: 0xf0b640 },
	'slider-track': { face: 0x39282c, foot: 0x291b1d },
	'slider-fill': { face: 0xe85a3f, foot: 0xb53721 },
};

export const HTML_KIT: Record<string, string> = {
	'--lake-kit-disc': url(BAR_KIT.round.src),
	'--lake-kit-disc-lit': url(BAR_KIT.roundLit.src),
	'--lake-kit-ic-close': url(BAR_KIT.icons.menuClose?.src),
	'--lake-kit-panel': url(BAR_KIT.popPanel.src),
	'--lake-kit-cta': url(BAR_KIT.popCta.src),
	'--lake-kit-cta-lit': url(BAR_KIT.popCtaLit.src),
	// a pill: its two ends whole, whatever the button's height (slices: barKit.ts popCta; how large its ends are drawn: components/ui/_nine.scss)
	'--lake-kit-cta-cut': '37 40 38',
	'--lake-kit-tile': url(BAR_KIT.popTile.src),
	'--lake-kit-tile-hover': url(BAR_KIT.popTileHover.src),
	'--lake-kit-tile-sel': url(BAR_KIT.popTileSel.src),
	'--lake-kit-slider-track': url(BAR_KIT.slider.track.src),
	'--lake-kit-slider-fill': url(BAR_KIT.slider.fill.src),
	'--lake-kit-slider-knob': url(BAR_KIT.slider.knob.src),
	...Object.fromEntries(Object.entries(GROUND).flatMap(([part, colours]) => Object.entries(colours).map(([of, colour]) => [`--lake-kit-${part}-${of}`, hex(colour)]))),
	'--lake-kit-panel-text': hex(C.panelText),
	'--lake-kit-panel-sub': hex(C.panelSub),
	'--lake-kit-tile-text': hex(C.tileText),
	'--lake-kit-tile-hover-text': hex(C.tileHoverText),
	'--lake-kit-tile-sel-text': hex(C.tileSelText),
	'--lake-kit-cta-text': hex(C.ctaText),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(HTML_KIT)) root.setProperty(name, value);
}
