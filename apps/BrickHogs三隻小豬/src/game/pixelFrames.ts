/**
 * The pixel frames of the DOM panels (rules, pay table, settings, messages, replay): 24 art px plates exported at 4x
 * (design/cels/build_heist_ui.py), so `border-image: var(--bh-px-frame-panel) 32 fill / 24px stretch` keeps the whole
 * corner. Written once as root custom properties; imported by components/ui/Modals.svelte (always mounted).
 */
import assets from './assets';

const registry = assets as unknown as Record<string, { src?: string } | undefined>;
const url = (key: string) => `url("${registry[key]?.src ?? ''}")`;

export const PIXEL_FRAME_VARS: Record<string, string> = {
	'--bh-px-frame-panel': url('bhFramePanel'),
	'--bh-px-frame-card': url('bhFrameCard'),
	'--bh-px-frame-card-top': url('bhFrameCardTop'),
	'--bh-px-frame-card-lit': url('bhFrameCardLit'),
	'--bh-px-btn-main': url('bhBtnMain'),
	'--bh-px-btn-main-lit': url('bhBtnMainLit'),
	'--bh-px-btn-steel': url('bhBtnSteel'),
	'--bh-px-btn-steel-lit': url('bhBtnSteelLit'),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PIXEL_FRAME_VARS)) root.setProperty(name, value);
}
