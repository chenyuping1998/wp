/**
 * The painted UI kit as CSS custom properties for every HTML panel and button (12-03, Stone 「都換 我要專業專案的水準」):
 * CSS border-image nine-slices the same timber frame, ticket, option plates and red button the pixi bar uses (uiParts.ts).
 *
 * These URLs live here, two folders under the app root, on purpose. `new URL('../../assets/…', import.meta.url)` resolves to
 * the site's static assets both in dev (/src/game/htmlKit.ts) and in the build (/_app/immutable/bundle.js), like assets.ts.
 * Until 12-06 they sat in components/ui/Modals.svelte as '../../../assets/…': right in dev, and right on localhost because the
 * browser stops "../" at the site root, but one folder ABOVE the package on the platform, which serves the game several folders
 * deep. Every HTML panel shipped without its frame in front v10–v13 (Stone 12-06). preflight B15 now resolves every relative URL
 * in the staged bundle.
 */
// static strings, not a template: Vite rewrites a templated new URL() into a glob import
export const HTML_KIT: Record<string, string> = {
	'--tt-frame': `url(${new URL('../../assets/yacht/ui/ypUiFrame.webp', import.meta.url).href})`,
	'--tt-ticket': `url(${new URL('../../assets/yacht/ui/ypUiTicket.webp', import.meta.url).href})`,
	'--tt-opt': `url(${new URL('../../assets/yacht/ui/ypUiOpt.webp', import.meta.url).href})`,
	'--tt-opt-hover': `url(${new URL('../../assets/yacht/ui/ypUiOptHover.webp', import.meta.url).href})`,
	'--tt-opt-on': `url(${new URL('../../assets/yacht/ui/ypUiOptOn.webp', import.meta.url).href})`,
	'--tt-lamp': `url(${new URL('../../assets/yacht/ui/ypUiLampOn.webp', import.meta.url).href})`,
	'--tt-trough': `url(${new URL('../../assets/yacht/ui/ypUiTrough.webp', import.meta.url).href})`,
	'--tt-trough-fill': `url(${new URL('../../assets/yacht/ui/ypUiTroughFill.webp', import.meta.url).href})`,
	'--tt-btn': `url(${new URL('../../assets/yacht/ypPanelButton.png', import.meta.url).href})`,
	'--tt-x': `url(${new URL('../../assets/yacht/ypGlyphMuteX.webp', import.meta.url).href})`,
	'--tt-btn-hover': `url(${new URL('../../assets/yacht/ypPanelButtonHover.png', import.meta.url).href})`,
};
