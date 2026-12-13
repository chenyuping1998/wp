import { setFontKit, setLocalFonts } from 'pixi-svelte';

// Fishnet Fatale (Stone 12-13 picked D): two Google Fonts faces, both SIL OFL and self-hosted
// (static/fonts/Righteous-OFL.txt, Monoton-OFL.txt):
//
//   GAME_FONT / TITLE_FONT  Righteous - a 1960s rounded geometric sign face. Every number (win amounts, the
//               chip values, the spin counter, the bar readouts) and every title and plaque: its digits are
//               open and wide at bar size.
//   SHOW_FONT   Monoton - neon-tube lettering, for the big show titles only (win tiers, FREE SPINS cards,
//               mode names on the cards) at 28 px cap height or more (ART_BRIEF 字型); below that it fills in.
//
// The fallbacks matter: the game ships many locales, and browsers resolve a font stack per character. Scripts
// neither face covers (CJK, Thai, Cyrillic, Greek...) drop through to the system faces behind them - never tofu.
const SYSTEM_STACK = '"Trebuchet MS", "Segoe UI", Tahoma, Arial, sans-serif';

const FACES = { title: 'Righteous', number: 'Righteous', show: 'Monoton' };

export const GAME_FONT = `"${FACES.number}", ${SYSTEM_STACK}`;
export const TITLE_FONT = `"${FACES.title}", ${SYSTEM_STACK}`;
export const SHOW_FONT = `"${FACES.show}", "${FACES.title}", ${SYSTEM_STACK}`;

// The primary number face, for code that has to ask document.fonts whether the
// face is resident before caching a measurement.
export const NUMBER_FACE_NAME = FACES.number;

// Both faces are single-weight. Asking for 700 makes the browser synthesise a
// bold by smearing the outline, which on faces this heavy turns counters to
// mud — so anything using GAME_FONT or TITLE_FONT must request 400.
export const GAME_FONT_WEIGHT = '400' as const;

// The rules and paytable modals carry real paragraphs, and a wood-type face is
// measurably harder to read at paragraph length, so body copy keeps a plain
// humanist stack.
export const BODY_FONT = SYSTEM_STACK;

// The modals are DOM, not Pixi, so they take their type from CSS. Mirroring the
// stacks into custom properties lets components/ui/Modals apply them without a
// second copy of the font lists in SCSS.
if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	root.setProperty('--gb-display-font', GAME_FONT);
	root.setProperty('--gb-title-font', TITLE_FONT);
	root.setProperty('--gb-body-font', BODY_FONT);
}

// Skip the template's Typekit request: nothing here needs it.
setFontKit(null);

// Block startup until both faces are resident. Pixi measures glyph advances when
// it builds a Text, so a face still downloading at that moment lays the first
// frame out on the fallback's metrics and never re-measures.
setLocalFonts([
	`${GAME_FONT_WEIGHT} 16px "${FACES.number}"`,
	`${GAME_FONT_WEIGHT} 16px "${FACES.show}"`,
]);

// The bet bar and the HTML panels (Fishnet 12-13, Stone's font D: numbers, small words and buttons in Righteous).
// Righteous is single-weight: the bar draws it at 400 (MummyBar `text`), and app.html turns font synthesis off so a
// panel's `font-weight: 800` cannot smear it into a faux bold.
export const BAR_FONT = `"Righteous", ${SYSTEM_STACK}`;
