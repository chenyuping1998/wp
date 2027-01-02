/**
 * The pixel frames of the DOM panels (rules, pay table, settings, messages, replay): 24 art px plates exported at 4x
 * (design/cels/build_heist_ui.py), so `border-image: var(--ms-px-frame-panel) 32 fill / 24px stretch` keeps the whole
 * corner. Written once as root custom properties; imported by components/ui/Modals.svelte (always mounted).
 */
import assets from './assets';

const registry = assets as unknown as Record<string, { src?: string } | undefined>;
const url = (key: string) => `url("${registry[key]?.src ?? ''}")`;

export const PIXEL_FRAME_VARS: Record<string, string> = {
	'--ms-px-frame-panel': url('msFramePanel'),
	'--ms-px-frame-card': url('msFrameCard'),
	'--ms-px-frame-card-top': url('msFrameCardTop'),
	'--ms-px-frame-card-lit': url('msFrameCardLit'),
	'--ms-px-btn-main': url('msBtnMain'),
	'--ms-px-btn-main-lit': url('msBtnMainLit'),
	'--ms-px-btn-steel': url('msBtnSteel'),
	'--ms-px-btn-steel-lit': url('msBtnSteelLit'),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PIXEL_FRAME_VARS)) root.setProperty(name, value);
}
