/**
 * The pixel frames of the DOM panels (rules, pay table, settings, messages, replay): 24 art px plates exported at 4x
 * (design/cels/build_heist_ui.py), so `border-image: var(--zs-px-frame-panel) 32 fill / 24px stretch` keeps the whole
 * corner. Written once as root custom properties; imported by components/ui/Modals.svelte (always mounted).
 */
import assets from './assets';

const registry = assets as unknown as Record<string, { src?: string } | undefined>;
const url = (key: string) => `url("${registry[key]?.src ?? ''}")`;

export const PIXEL_FRAME_VARS: Record<string, string> = {
	'--zs-px-frame-panel': url('zsFramePanel'),
	'--zs-px-frame-card': url('zsFrameCard'),
	'--zs-px-frame-card-top': url('zsFrameCardTop'),
	'--zs-px-frame-card-lit': url('zsFrameCardLit'),
	'--zs-px-btn-main': url('zsBtnMain'),
	'--zs-px-btn-main-lit': url('zsBtnMainLit'),
	'--zs-px-btn-steel': url('zsBtnSteel'),
	'--zs-px-btn-steel-lit': url('zsBtnSteelLit'),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PIXEL_FRAME_VARS)) root.setProperty(name, value);
}
