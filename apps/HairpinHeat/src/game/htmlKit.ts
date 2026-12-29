/**
 * 12-06 (third review: Low quality assets, Poor bet UI bar): the painted UI kit for every HTML panel and button, as CSS
 * custom properties on :root. CSS border-image nine-slices the same parts the pixi bar draws (hud_1206/, cut from the
 * Codex delivery new-games/hairpin-heat/art/2026-12-06-ui-kit by tools/cut_kit.py, margins in hud_1206/slices.json).
 * No code-drawn frames, gradients or rounded CSS borders on any panel (house-rules D8).
 *
 *   --hh-frame        popup frame (blue rail, gold pinstripe, checker corners, cream field)  — bet list, buy window, panels
 *   --hh-card         race-programme card frame (navy, gold pinstripe, cream)                  — buy cards, intro cards
 *   --hh-card-band    the card's checker band (a strip; stretch to the card's inner width, keep its aspect)
 *   --hh-card-laurel  the card's gold laurel (an ornament)
 *   --hh-opt / -on    option tile (cream on navy / red on gold)                                — bet amounts
 *   --hh-btn / -lit   red action pill                                                          — BUY, DONE, CONTINUE
 *   --hh-disc / -lit  the bar's round button (cream face / lit yellow face)                    — − and ＋
 *   --hh-buy / -lit   the bar's BUY BONUS sign (car + empty plaque; label box in --hh-buy-label-*, shape --hh-buy-aspect)
 *   --hh-ic-*         drawn icons (hud/icon_*.png, full colour)
 * Each frame has `-cut` (border-image-slice numbers, texture px), `-w` (border widths at its display scale, px) and
 * `-w-s` (the same, thinner, for phones and short windows: KIT_SCALE_S). The option tile also has `-fw` / `-fw-s`:
 * its cream field's insets, for border-width when the image is drawn at `-w` (border-image-width).
 *
 * The margins are fetched at run time with the bar's own loader (hudSlices.svelte.ts): static/ is Vite's public
 * folder and a JS import of a file in it is refused in dev (403, the whole page failed to load). The URLs go on
 * :root at once; the -cut / -w numbers follow when slices.json is in, long before any panel opens.
 *
 * The URLs live here, two folders under the app root, like assets.ts: `new URL('../../assets/…', import.meta.url)`
 * resolves inside the package both in dev and in the build. Tunnel Teller shipped every panel frameless in front
 * v10–v13 with '../../../assets' from components/ui (one folder above the package on the platform; preflight B15).
 * Static strings, not templates: Vite rewrites a templated new URL() into a glob import.
 */
import { hudSlices, loadHudSlices } from './hudSlices.svelte';

type Nine = { l: number; r: number; t: number; b: number };
type Entry = Nine & { field?: Nine; label?: { x: number; y: number; w: number; h: number }; size?: [number, number] };
const cut = (m: Nine) => `${m.t} ${m.r} ${m.b} ${m.l}`;
/** border widths (t r b l) at display scale k */
const w = (m: Nine, k: number) => `${Math.round(m.t * k)}px ${Math.round(m.r * k)}px ${Math.round(m.b * k)}px ${Math.round(m.l * k)}px`;
const u = (href: string) => `url("${href}")`;

/** display scales: the popup rail reads about 10 px at 1920x1080, a card rail about 6 px */
export const KIT_SCALE = { frame: 0.3, card: 0.3, opt: 0.3, btn: 0.28 } as const;
/**
 * 12-07: phones and short windows (max-width 500 or max-height 500 CSS px) take the frames thinner (`-w-s`): at
 * 0.3 the popup rail ate 67 px of a 225 px pop-out S and a 48 px settings toggle kept 14 px for its label.
 */
export const KIT_SCALE_S = 0.18;

const href = (h: string) => u(h);

/** the image URLs: known at load */
export const HTML_KIT: Record<string, string> = {
	'--hh-frame': href(new URL('../../assets/sprites/hairpinHeat/hud_1206/popup_frame.webp', import.meta.url).href),
	'--hh-card': href(new URL('../../assets/sprites/hairpinHeat/hud_1206/feature_card.webp', import.meta.url).href),
	'--hh-card-band': href(new URL('../../assets/sprites/hairpinHeat/hud_1206/feature_band.webp', import.meta.url).href),
	'--hh-card-laurel': href(new URL('../../assets/sprites/hairpinHeat/hud_1206/feature_laurel.webp', import.meta.url).href),
	'--hh-opt': href(new URL('../../assets/sprites/hairpinHeat/hud_1206/option_tile.webp', import.meta.url).href),
	'--hh-opt-on': href(new URL('../../assets/sprites/hairpinHeat/hud_1206/option_tile_sel.webp', import.meta.url).href),
	'--hh-btn': href(new URL('../../assets/sprites/hairpinHeat/hud_1206/cta_btn.webp', import.meta.url).href),
	'--hh-btn-lit': href(new URL('../../assets/sprites/hairpinHeat/hud_1206/cta_btn_lit.webp', import.meta.url).href),
	'--hh-disc': href(new URL('../../assets/sprites/hairpinHeat/hud_1206/round_btn.webp', import.meta.url).href),
	'--hh-disc-lit': href(new URL('../../assets/sprites/hairpinHeat/hud_1206/round_btn_lit.webp', import.meta.url).href),
	'--hh-buy': href(new URL('../../assets/sprites/hairpinHeat/hud_1206/buy_btn.webp', import.meta.url).href),
	'--hh-buy-lit': href(new URL('../../assets/sprites/hairpinHeat/hud_1206/buy_btn_lit.webp', import.meta.url).href),
	'--hh-ic-decrease': href(new URL('../../assets/sprites/hairpinHeat/hud/icon_decrease.webp', import.meta.url).href),
	'--hh-ic-increase': href(new URL('../../assets/sprites/hairpinHeat/hud/icon_increase.webp', import.meta.url).href),
	'--hh-ic-close': href(new URL('../../assets/sprites/hairpinHeat/hud/icon_menuExit.webp', import.meta.url).href),
	// 12-11 (preflight A21 follow-up): the settings panel's volume sliders are the EXTRA LAP meter's painted holder and pips
	'--hh-meter': href(new URL('../../assets/sprites/hairpinHeat/hud/meter_holder.webp', import.meta.url).href),
	'--hh-pip-lit': href(new URL('../../assets/sprites/hairpinHeat/hud/meter_pip_lit.webp', import.meta.url).href),
	'--hh-pip-unlit': href(new URL('../../assets/sprites/hairpinHeat/hud/meter_pip_unlit.webp', import.meta.url).href),
};

/** the measured numbers (slices.json): border-image slices and display widths, the buy ribbon box */
const measured = (S: Record<string, Entry>): Record<string, string> => {
	const label = S.buy_btn?.label ?? { x: 0.5, y: 0.73, w: 0.67, h: 0.14 };
	return {
		'--hh-frame-cut': cut(S.popup_frame),
		'--hh-frame-w': w(S.popup_frame, KIT_SCALE.frame),
		'--hh-frame-w-s': w(S.popup_frame, KIT_SCALE_S),
		'--hh-card-cut': cut(S.feature_card),
		'--hh-card-w': w(S.feature_card, KIT_SCALE.card),
		'--hh-card-w-s': w(S.feature_card, KIT_SCALE_S),
		'--hh-opt-cut': cut(S.option_tile),
		'--hh-opt-w': w(S.option_tile, KIT_SCALE.opt),
		'--hh-opt-w-s': w(S.option_tile, KIT_SCALE_S),
		// the tile's cream field (slices field, inside the nine-slice margins): a border this wide keeps the content
		// box on the field, with the image still drawn at -w (border-image-width), so text is measured and centred
		// on the cream and never on the rim (12-07: the bet list's amounts sat 5.2 px outside the -w content box)
		'--hh-opt-fw': w(S.option_tile.field ?? S.option_tile, KIT_SCALE.opt),
		'--hh-opt-fw-s': w(S.option_tile.field ?? S.option_tile, KIT_SCALE_S),
		'--hh-btn-cut': cut(S.cta_btn),
		'--hh-btn-w': w(S.cta_btn, KIT_SCALE.btn),
		'--hh-btn-w-s': w(S.cta_btn, KIT_SCALE_S),
		'--hh-buy-label-x': `${label.x * 100}%`,
		'--hh-buy-label-y': `${label.y * 100}%`,
		'--hh-buy-label-w': `${label.w * 100}%`,
		'--hh-buy-label-h': `${label.h * 100}%`,
		// the sign's own proportion (12-07 upright sign 642x839)
		'--hh-buy-aspect': S.buy_btn?.size ? `${S.buy_btn.size[0]} / ${S.buy_btn.size[1]}` : '642 / 839',
	};
};

// on :root, like palette.ts: every DOM panel reads the same names
if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(HTML_KIT)) root.setProperty(name, value);
	const install = () => {
		const data = hudSlices.data as unknown as Record<string, Entry> | null;
		if (!data) {
			setTimeout(install, 300);
			return;
		}
		for (const [name, value] of Object.entries(measured(data))) root.setProperty(name, value);
	};
	loadHudSlices();
	install();
}
