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
//
// Vietnamese (12-13): Righteous, Monoton and Trebuchet MS all lack its stacked-tone capitals (Ấ Ễ Ư Ơ ...), so the
// browser took those few letters from the next face and set two typefaces inside one word ("THÁC TRÊN SÂN KH[Ấ]U").
// In Vietnamese every stack starts with Arial / Tahoma, which carry all of them (Tunnel Teller set its vi titles in
// its body face for the same reason). Other Latin languages are complete in both faces (fontTools cmap, 12-13).
// (Social play is English-only, so `social=true` never takes this branch: stateUrl.lang().)
const urlParams = typeof location === 'undefined' ? null : new URLSearchParams(location.search);
const VIETNAMESE = urlParams?.get('lang') === 'vi' && urlParams.get('social') !== 'true';
const SYSTEM_STACK = VIETNAMESE ? 'Arial, Tahoma, "Segoe UI", sans-serif' : '"Trebuchet MS", "Segoe UI", Tahoma, Arial, sans-serif';

const FACES = { title: 'Righteous', number: 'Righteous', show: 'Monoton' };
const face = (name: string) => (VIETNAMESE ? '' : `"${name}", `);

export const GAME_FONT = `${face(FACES.number)}${SYSTEM_STACK}`;
export const TITLE_FONT = `${face(FACES.title)}${SYSTEM_STACK}`;
export const SHOW_FONT = `${face(FACES.show)}${face(FACES.title)}${SYSTEM_STACK}`;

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
	// the HTML panels that set the bar's face by hand (bet menu, replay card, loader) read this one
	root.setProperty('--fn-bar-font', `${face('Righteous')}${SYSTEM_STACK}`);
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
export const BAR_FONT = `${face('Righteous')}${SYSTEM_STACK}`;

/**
 * Letter spacing for pixi Text in the player's language. Any spacing makes pixi draw a line one character at a time,
 * which unjoins and reverses Arabic (and splits Devanagari conjuncts): (Tunnel Teller 12-06; ported to Fishnet Fatale 12-13, whose press-to-continue sign was broken the same way) the 12-06 opening card read "ت ا م ا خ ل ا" for
 * "الخامات" and the press-to-continue sign was broken the same way. Those scripts get none.
 */
export const spacingFor = (lang: string, spacing: number) => (lang === 'ar' || lang === 'hi' ? 0 : spacing);

/**
 * Canvas text with Arabic (or Hebrew) letters is laid out right to left (12-06). pixi never sets the canvas `direction`, so its
 * detached text canvases lay every line out left to right: the opening sign read "×خطوط / أقصى فوز 15,000 50" (the 50 lines
 * glued to the 15,000) where an Arabic reader, and the HTML panels with dir="rtl", read "50 خطوط / أقصى فوز 15,000×".
 * Only lines that contain such letters change; textAlign 'start' becomes 'left' so pixi's x is still the left edge.
 * Latin and number-only lines (amounts, "Assay Spin 30×") draw exactly as before in every language.
 */
const RTL_LETTERS = /[\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFF]/;
type DrawText = (this: CanvasRenderingContext2D, text: string, x: number, y: number, maxWidth?: number) => void;
type TextProto = { fillText: DrawText; strokeText: DrawText; __rtlText?: boolean };
if (typeof window !== 'undefined') {
	const g = globalThis as unknown as Record<string, { prototype: unknown } | undefined>;
	for (const ctor of [g.CanvasRenderingContext2D, g.OffscreenCanvasRenderingContext2D]) {
		const proto = ctor?.prototype as TextProto | undefined;
		if (!proto || proto.__rtlText) continue;
		proto.__rtlText = true;
		for (const name of ['fillText', 'strokeText'] as const) {
			const draw = proto[name];
			const call = (ctx: CanvasRenderingContext2D, text: string, x: number, y: number, maxWidth?: number) =>
				maxWidth === undefined ? draw.call(ctx, text, x, y) : draw.call(ctx, text, x, y, maxWidth);
			proto[name] = function (this: CanvasRenderingContext2D, text: string, x: number, y: number, maxWidth?: number) {
				if (typeof text !== 'string' || !RTL_LETTERS.test(text)) return call(this, text, x, y, maxWidth);
				const { direction, textAlign } = this;
				this.direction = 'rtl';
				if (textAlign === 'start') this.textAlign = 'left';
				else if (textAlign === 'end') this.textAlign = 'right';
				call(this, text, x, y, maxWidth);
				this.direction = direction;
				this.textAlign = textAlign;
			};
		}
	}
}
