import { setFontKit, setLocalFonts } from 'pixi-svelte';

export const GAME_FONT = '"Saira", "Arial Narrow", Arial, sans-serif';

export const DISPLAY_FONT = '"Zombie Siege Pixels", "Saira", "Arial Narrow", Arial, sans-serif';

// Orbitron ships as a variable font with a 400..900 weight axis, so unlike
// Titan One a real bold is available rather than a synthesised one.
// Saira is variable 300..700: 700 is its heaviest real cut.
export const DISPLAY_FONT_WEIGHT = '700' as const;

// Titan One is a single-weight family. Asking for 700 makes the browser
// synthesise a bold by smearing the outline, which on a face this heavy just
// turns counters to mud — so anything using GAME_FONT must request 400.
export const GAME_FONT_WEIGHT = '400' as const;

// Display faces are for display. The rules and paytable modals carry real
// paragraphs — the RTP disclaimer, the feature descriptions — and setting body
// copy in a heavy rounded face makes it genuinely harder to read. Two faces with
// clearly separated jobs is the normal arrangement, not a compromise.
//
// But "not a display face" was being read as "no webfont": this stack used to
// start at "Trebuchet MS" and every paragraph in the game rendered in the
// operating system's default sans. That is the same "standard fonts" finding
// recorded at the top of this file, still live — the fix that followed it only
// replaced the display face, and the body text it did not touch is the larger
// share of the words on screen.
//
// Saira is self-hosted, SIL OFL, variable 300..700, and drawn for running text.
// The system stack stays behind it as the fallback it always should have been.
// Declared in app.html; licence in static/fonts/Saira-OFL.txt.
export const BODY_FONT = '"Saira", "Trebuchet MS", "Segoe UI", Tahoma, Arial, sans-serif';

export const TITLE_FONT = '"Zombie Siege Pixels", "Saira", "Arial Narrow", Arial, sans-serif';
export const TITLE_FONT_WEIGHT = '700' as const;

export const BAR_LABEL_FONT = TITLE_FONT;
export const BAR_LABEL_FONT_WEIGHT = '700' as const;
export const BAR_VALUE_FONT = DISPLAY_FONT;
export const BAR_VALUE_FONT_WEIGHT = '700' as const;

// The rules and paytable modals are DOM, not Pixi, so they take their type from
// CSS. Mirroring both stacks into custom properties lets components/ui/Modals
// apply them without keeping a second copy of the font lists in SCSS — the
// shared components still declare the template's dead 'proxima-nova', which
// resolves to whatever sans the browser defaults to.
if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	root.setProperty('--gb-display-font', GAME_FONT);
	root.setProperty('--gb-body-font', BODY_FONT);
	root.setProperty('--zs-type-title-font', TITLE_FONT);
	root.setProperty('--zs-type-number-font', DISPLAY_FONT);
}

// Skip the template's Typekit request: nothing here needs it, and it removes
// both the 404 and the "Web font load inactive" console error.
setFontKit(null);

// Block startup until Titan One is actually resident. Pixi measures glyph
// advances when it builds a Text, so a face still downloading at that moment
// gets the first frame laid out on the fallback's metrics and never re-measured.
// Module scope, so this runs well before InitialiseApplication mounts.
// Saira is in this list for the same reason as the other two: LoadingScreen sets
// its subtitle and its rotating tips in BODY_FONT, and those are pixi Texts.
setLocalFonts([
	'700 16px "Zombie Siege Pixels"',
	'400 16px "Saira"',
	'700 16px "Saira"',
	'700 16px "Nunito"',
	'800 16px "Nunito"',
	'900 16px "Nunito"',
]);

/** the glass bet bar (bar v5) */
export const BAR_FONT = '"Nunito", "Arial Rounded MT Bold", "Segoe UI", Arial, sans-serif';
