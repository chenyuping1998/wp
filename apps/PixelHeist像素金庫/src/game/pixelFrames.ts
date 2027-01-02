/**
 * The pixel frames of the DOM panels (rules, pay table, settings, messages, replay): 24 art px plates exported at 4x
 * (design/cels/build_heist_ui.py), so `border-image: var(--ph-px-frame-panel) 32 fill / 24px stretch` keeps the whole
 * corner. Written once as root custom properties; imported by components/ui/Modals.svelte (always mounted).
 */
import assets from './assets';

const registry = assets as unknown as Record<string, { src?: string } | undefined>;
const url = (key: string) => `url("${registry[key]?.src ?? ''}")`;

export const PIXEL_FRAME_VARS: Record<string, string> = {
	'--ph-px-frame-panel': url('phFramePanel'),
	'--ph-px-frame-card': url('phFrameCard'),
	'--ph-px-frame-card-top': url('phFrameCardTop'),
	'--ph-px-frame-card-lit': url('phFrameCardLit'),
	'--ph-px-btn-gold': url('phBtnGold'),
	'--ph-px-btn-gold-lit': url('phBtnGoldLit'),
	'--ph-px-btn-steel': url('phBtnSteel'),
	'--ph-px-btn-steel-lit': url('phBtnSteelLit'),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PIXEL_FRAME_VARS)) root.setProperty(name, value);
}
