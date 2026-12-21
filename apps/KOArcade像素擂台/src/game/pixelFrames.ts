/**
 * Loot Knight's pixel frames for the DOM panels (rules, paytable, settings, error,
 * message, replay, popups). The art is drawn by design/build_loot_knight_art.py
 * ui_plates(): 24-pixel stepped stone plates exported at 4x, so a border-image
 * slice of 32 keeps the whole corner (rivets included) and a 24 px border shows
 * it at 3 CSS px per art pixel. Written once as root custom properties so every
 * stylesheet uses `border-image: var(--hs-px-frame-panel) 32 fill / 24px stretch`.
 * Imported by components/ui/Modals.svelte (always mounted).
 */
import assets from './assets';

const registry = assets as unknown as Record<string, { src?: string } | undefined>;
const url = (key: string) => `url("${registry[key]?.src ?? ''}")`;

export const PIXEL_FRAME_VARS: Record<string, string> = {
	'--hs-px-frame-panel': url('lkFramePanel'),
	'--hs-px-frame-card': url('lkFrameCard'),
	'--hs-px-frame-card-top': url('lkFrameCardTop'),
	'--hs-px-frame-card-lit': url('lkFrameCardLit'),
	'--hs-px-btn-gold': url('lkBtnGold'),
	'--hs-px-btn-gold-lit': url('lkBtnGoldLit'),
	'--hs-px-btn-stone': url('lkBtnStone'),
	'--hs-px-btn-stone-lit': url('lkBtnStoneLit'),
};

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	for (const [name, value] of Object.entries(PIXEL_FRAME_VARS)) root.setProperty(name, value);
}
