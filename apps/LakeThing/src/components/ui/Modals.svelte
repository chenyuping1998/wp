<script lang="ts">
	import type { Snippet } from 'svelte';
	import { stateUrlDerived } from 'state-shared';

	// Reuse the shared modals for everything except the pay table, the game rules
	// and the feature-buy menu, which are overridden locally.
	//
	// The shared buy menu renders each mode as a title, a description and a price in a list: too simple for a review.
	// See ModalBuyBonus.svelte.
	import ModalBuyBonusConfirm from 'components-ui-html/src/components/ModalBuyBonusConfirm.svelte';
	import ModalAutoSpin from 'components-ui-html/src/components/ModalAutoSpin.svelte';

	import ModalBuyBonus from './ModalBuyBonus.svelte';
	// The stake list opens as a panel beside the BET box.
	import InlineBetMenu from './InlineBetMenu.svelte';
	import ModalPayTable from './ModalPayTable.svelte';
	import ModalGameRules from './ModalGameRules.svelte';
	// The insufficient-balance / limit notice ([222]), and why autoplay has stopped; see ModalMessage.svelte.
	import ModalMessage from './ModalMessage.svelte';
	// What failed, in the player's words (the shared one prints the raw error, in English).
	import ModalError from './ModalError.svelte';
	// Local copy: translated ON / OFF on the volume toggles (shared one is English).
	import ModalSettings from './ModalSettings.svelte';

	// Side-effect import: writes the --lake-* custom properties this stylesheet and
	// the two local modals below are entirely built out of. game/uiTheme.ts imports
	// the same module for the pixi side, so in the game these are already set — but
	// a Storybook story that mounts a modal without the game would otherwise render
	// every rule against an unset var and fall back to transparent.
	import '../../game/palette';
	// Side-effect import: the bar kit's painted parts (pop-up card, option tile, START, round close button, volume
	// slider) and the words' colours on them, as --lake-kit-* custom properties on :root (house-rules A21, 12-17).
	import '../../game/htmlKit';

	type Props = {
		version: Snippet;
	};

	const props: Props = $props();

	// The shared confirm dialog has no dir of its own; in Arabic its paragraph
	// (betModeMeta's localized dialog text) must lay out right to left.
	const rtl = stateUrlDerived.lang() === 'ar' ? 'rtl' : undefined;
</script>

<ModalError />
<InlineBetMenu />
<ModalBuyBonus />
<div class="dir-scope" dir={rtl}><ModalBuyBonusConfirm /></div>
<ModalAutoSpin />
<ModalMessage />
<!--
	12-18 self-check (Engine [77]): these two build their wording once, when they mount, and they mount before
	authenticate says the jurisdiction is a social casino — in a social jurisdiction without ?social=true the rules
	still said "bet" and "BUY BONUS". They are rebuilt when the answer comes in, before either can be opened.
-->
{#key stateUrlDerived.social()}
	<ModalPayTable />
	<ModalGameRules />
{/key}
<ModalSettings />

<!-- version snippet retained for parity with the shared Modals API -->
<div style="display:none">{@render props.version()}</div>

<style lang="scss">
	@use './nine';

	/* carries dir only; takes no box, so the dialog positions as before */
	.dir-scope {
		display: contents;
	}

	:global(html) {
		/* the panels grow with the window from 1440 x 900 on */
		font-size: clamp(16px, min(1.1111vw, 1.7778vh), 32px);
		/*
		 * Small screens used to drop the root to 50% — 8px — which halved every
		 * rem-based size in the modals at once. The bonus-buy descriptions are
		 * 0.75rem, so on a Mobile S screen they rendered at 6px: certification
		 * reported them as unreadable, and it was the root size doing it rather
		 * than the component.
		 *
		 * 75% (12px) still buys back the space the layout needs on a narrow
		 * screen while leaving body text legible; the smallest text in the modals
		 * then lands at 9px rather than 6px, and the cards below set their own
		 * floor on top of that.
		 */
		@media screen and (max-width: 500px) {
			font-size: 75%;
		}
	}

	/* ══════════════════════════════════════════════════════
	   Modal skin.
	   The shared HTML cards wear the bet bar's painted kit (house-rules A21):
	   the pop-up card nine-sliced round each card, the option tile, the START
	   button, the round close button. The same parts the bar's own pixi pop-ups draw
	   (MummyBar), so the HTML panels and the bar read as one game.

	   No colour is typed here: the painted parts and the words on them are the
	   --lake-kit-* custom properties (game/htmlKit.ts, read off game/barKit.ts's
	   BAR_KIT and its colour table), and everything else is a --lake-* property (game/palette.ts,
	   the brief's colour table; the names are inherited, the values are this
	   game's). No CSS gradient or stroke stands in for a painted part on the
	   cards, their buttons or the close button.
	   Targets the shared component class names:
	   - .button (components-shared/Button.svelte)
	   - .rectangle (components-ui-html/BaseIcon.svelte)
	   - .ui-popup-standard-content-wrap (components-ui-html/BaseContent.svelte)
	   - .ui-modal-title-wrap / .ui-modal-button-wrap (BaseTitle / BaseButtonWrap)
	   - .pop-up-wrap / .close-button (components-shared/Popup.svelte)
	   ═════════════════════════════════════════════════════ */

	/* ── typography ────────────────────────────────────────────────────────
	   Two faces with separated jobs. Headings take the game's display face so a
	   modal reads as part of the game; body copy does not, because these panels
	   carry real paragraphs — the feature descriptions, the RTP disclaimer — and
	   a heavy rounded face is measurably harder to read at paragraph length.
	   Stacks come from game/fonts.ts via custom properties, so there is one
	   source of truth. Overrides are needed because the shared components hard-
	   code the template's 'proxima-nova', a Typekit face that never loads. */
	:global(.pop-up-wrap),
	:global(.pop-up-wrap p),
	:global(.pop-up-wrap li),
	:global(.pop-up-wrap td),
	:global(.pop-up-wrap th),
	/* <button> does not inherit font-family — the UA sheet gives it its own — so
	   without naming it here every label inside a shared panel's buttons (Auto
	   Spin's counts, Settings' toggles) came out in the OS default sans. */
	:global(.pop-up-wrap button) {
		font-family: var(--gb-body-font) !important;
	}

	/* Running text at the weight the face is drawn in (app.html: its file for 300-600 is a semibold). What a language takes
	   from the system's face (Cyrillic, Arabic, Devanagari, CJK) stood there as a regular, and every figure and English name in
	   the line came out bolder than the words round it. */
	:global(.pop-up-wrap) {
		font-weight: 600;
	}

	/* .ui-modal-title-wrap is the shared BaseTitle, and it is a <div>, not a
	   heading — so the h1-h4 rule below missed the title of every shared panel
	   (Settings, Auto Spin, the Bet menu). */
	:global(.pop-up-wrap h1),
	:global(.pop-up-wrap h2),
	:global(.pop-up-wrap h3),
	:global(.pop-up-wrap h4),
	:global(.pop-up-wrap .ui-modal-title-wrap) {
		/* The game's title face in every panel, at a weight it really has (game/fonts.ts). */
		font-family: var(--lake-title-face, var(--lake-title-font)) !important;
		font-weight: 700 !important;
		font-synthesis: none;
		letter-spacing: 0.06em;
	}

	/* A panel's own title, and a feature's name wherever it stands as one, are set in the game's lettering. */
	:global(.pop-up-wrap h1),
	:global(.pop-up-wrap h2),
	:global(.pop-up-wrap .ui-modal-title-wrap) {
		--lake-title-face: var(--lake-heading-font);
	}
	:global(.pop-up-wrap .mode-name) {
		--lake-title-face: var(--lake-name-font);
	}

	/* Every shared card's title (BaseTitle) sits on the painted card's light
	   paper, in ink, as the bar's own pop-ups title theirs (BAR_KIT.colors
	   panelText). The indent balances the letter-spacing that trails the
	   last glyph. */
	:global(.pop-up-wrap .ui-modal-title-wrap) {
		color: var(--lake-kit-panel-text) !important;
		font-weight: 700 !important;
		font-size: 1.35rem;
		text-indent: 0.06em;
	}

	/* Button faces (BaseIcon's .rectangle inside a shared Button: the settings
	   ON / OFF, the confirm card's CONFIRM). House-rules A21: painted, never a
	   gradient box. Any button is the kit's option tile, nine-sliced with
	   barKit.ts's numbers (popTile: 240x103, slice 33) at 12 px corners; a card's
	   own button row (CONFIRM) is the red START button (below). Hover lights
	   the painted face, never a grey box. */
	:global(.rectangle) {
		box-sizing: border-box !important;
		border-style: solid !important;
		border-color: transparent !important;
		border-width: 12px !important;
		border-radius: 0 !important;
		@include nine.tile($now: !important);
		box-shadow: none !important;
		transition: transform 0.12s ease !important;
	}

	:global(.button:hover .rectangle) {
		@include nine.tile-as(hover, !important);
	}

	:global(.button:active .rectangle) {
		transform: translateY(2px) scale(0.98);
	}

	/* ── Shared option grids: Auto Spin rounds, its loss / win limits ──────────
	   (The Bet menu does not come through here; the
	   shared Auto Spin panel is rerouted to the bar's own by MummyBar.)

	   These chips are BaseIcon rectangles that mark the chosen option with an
	   inline --border-value of '2px white solid'. The .rectangle rule above
	   replaces every border, so the selection is keyed off that attribute: the
	   kit's selected tile, hovered or not. Only the image source changes,
	   so the slice and width above stay. */
	:global(.rectangle[style*='white solid']),
	:global(.button:hover .rectangle[style*='white solid']) {
		@include nine.tile-as(sel, !important);
	}

	/* Chip labels: line-height 1 so the line box is the em box and flex centring
	   lands the figures in the middle; colours from BAR_KIT.colors. */
	:global(.base-button-content span) {
		font-family: var(--lake-number-font) !important;
		font-weight: 700;
		line-height: 1;
		/* our face's capitals and figures stand high in the em box: down to the middle of the plate */
		padding-top: calc(0.2em * var(--face-drop, 1));
		color: var(--lake-kit-tile-text);
	}

	:global(.button:hover .base-button-content span) {
		color: var(--lake-kit-tile-hover-text);
	}

	:global(.base-button-content span.selected) {
		color: var(--lake-kit-tile-sel-text) !important;
		text-shadow: none !important;
	}

	/* AutoSpinsOptions pushes ∞ DOWN 0.3rem with a margin, to compensate for a
	   glyph in the template's face. In ours it just sat low. */
	:global(.base-button-content .infinity) {
		margin-top: 0 !important;
		line-height: 1 !important;
		font-family: var(--gb-body-font) !important;
		font-size: 1.5rem !important;
	}

	/* Auto Spin's ADVANCED box: the template's inline white 2px outline is
	   dropped; the limits sit on the card's paper like everything else. */
	:global(.pop-up-wrap [style*='2px solid white']) {
		border: none !important;
		background: none !important;
	}

	/* The full-width action under a card (CONFIRM, START AUTOPLAY): the kit's
	   red START button (popCta: 320x76, slice 27) at 15 px corners, the lit
	   drawing under the pointer (BAR_KIT.colors ctaText). */
	:global(.ui-modal-button-wrap .rectangle) {
		border-width: 15px !important;
		@include nine.pill(!important);
	}

	:global(.ui-modal-button-wrap .button:hover .rectangle) {
		@include nine.pill-lit(!important);
	}

	:global(.ui-modal-button-wrap .base-button-content span),
	:global(.ui-modal-button-wrap .button:hover .base-button-content span) {
		font-family: var(--lake-title-font) !important;
		color: var(--lake-kit-cta-text);
		letter-spacing: 0.16em;
		/* letter-spacing trails the last glyph too; the indent balances it. */
		text-indent: 0.16em;
	}

	/* Close button (×) — every panel's, from components-shared/Popup.svelte,
	   which draws it as the TEXT "×" (house-rules A21: the system font's bare
	   glyph). The glyph is hidden (font-size 0) and the bar's own round button
	   carries the kit's painted cross (game/htmlKit.ts), as the bar's menu
	   button does when its pop-up is open. The cross is drawn across 0.78 of
	   the face, and the face is 0.809 of the disc (BAR_KIT.round.face; MummyBar's
	   faceIcon): 0.63 of the button, so 18.5 % in from each side. Hover lights the
	   painted face, never a grey box. */
	:global(.close-button) {
		position: relative !important;
		font-size: 0 !important;
		width: 2.75rem !important;
		height: 2.75rem !important;
		margin: 0.6rem !important;
		padding: 0 !important;
		border: 0 !important;
		border-radius: 50% !important;
		background: var(--lake-kit-disc) center / contain no-repeat !important;
		box-shadow: none !important;
		transition: transform 0.12s ease !important;
	}

	:global(.close-button::before) {
		content: '';
		position: absolute;
		inset: 18.5%;
		background: var(--lake-kit-ic-close) center / contain no-repeat;
	}

	:global(.close-button:hover) {
		background-image: var(--lake-kit-disc-lit) !important;
		transform: scale(1.06);
	}

	/* Behind every panel. Nearly solid: phones get no blur (memory), and the rules are long text over a busy board. */
	:global(.blur-layer) {
		background-color: rgba(var(--lake-ink-deep-rgb), 0.93) !important;
	}

	/* A small card (a notice, the confirm card, autoplay, settings) has its own paper: the hall stays in sight behind it. */
	:global(.blur-layer:has(+ .top-layer :is(.ui-popup-standard-content-wrap, .lake-msg, .lake-error))) {
		background-color: rgba(var(--lake-ink-deep-rgb), 0.74) !important;
	}

	/* Content wrapper in modals (Buy Bonus, Bet Menu, Auto Spin, Settings…) */
	/* The buy-bonus layouts position BOTH of their children out of flow
	   (.bonuses-wrap is absolute, .badge-amount-wrap is fixed), so the content
	   wrapper has nothing left in normal flow and collapses to just its own
	   padding — which the panel styling below then painted as a small empty
	   plate floating between the cards and the stepper. Nothing should be drawn
	   for a container with no in-flow content. */
	:global(.ui-popup-standard-content-wrap:has(.bonuses-wrap)) {
		background: none !important;
		border: none !important;
		border-image: none !important;
		filter: none !important;
		box-shadow: none !important;
		padding: 0 !important;
	}

	/* The shared cards (the buy CONFIRM card, the autoplay notice, settings,
	   error): the pop-ups' painted card (house-rules A21), nine-sliced at
	   barKit.ts's slice 125 so the corners stay whole, drawn at k = 0.4. The
	   border widths are the card's field insets at that k (popPanel.field), so
	   every word sits on the plain paper: under the painted band, over the other sheet at the foot.
	   Phones (the root is 12 px there) draw it at k = 0.3, so the settings card
	   (its meters' floor is min(300px, 76vw)) still clears a 390 px screen. */
	:global(.ui-popup-standard-content-wrap) {
		box-sizing: border-box !important;
		color: var(--lake-kit-panel-text) !important;
		border-style: solid !important;
		border-color: transparent !important;
		border-width: 46px 34px 30px !important;
		border-radius: 0 !important;
		@include nine.card(var(--lake-kit-panel), $now: !important);
		/* BaseContent's own max-width (100% / 500px), kept 8 px clear of the screen's sides: a long confirm text
		   on a 390 px phone ran the card's outer poles into both edges */
		max-width: min(var(--maxWidth, 100%), calc(100vw - 16px)) !important;
		padding: 0.6rem 1.1rem 0.8rem !important;
		box-shadow: none !important;
	}

	/* INFO and PAYTABLE: the same painted card as SETTINGS (house-rules D15).
	   The frame and the title stay where they are and what is under them scrolls, so no line runs over the painted border.
	   .lake-book carries .ui-popup-standard-content-wrap as well: border, phone sizes and the dimmed hall behind are that
	   rule's, and cannot drift from the other cards'. */
	:global(.lake-book) {
		/* above the Popup's full-screen click-to-close layer (z-index 2), which would swallow the wheel and touches */
		position: relative;
		z-index: 100;
		display: flex;
		flex-direction: column;
		gap: 0.6rem;
		width: 47rem;
		max-height: 84vh;
		/* a drop shadow is painted again with every line that scrolls; the card's own shape is close to a box */
		filter: none !important;
		box-shadow: 0 8px 0 -2px rgba(var(--lake-ink-deep-rgb), 0.45) !important;
		/* named here for the spans and tables, which .pop-up-wrap's own font rules do not list */
		font-family: var(--gb-body-font);
	}
	:global(.lake-book .ui-modal-title-wrap) {
		flex: none;
		margin: 0;
		/* room for the marks over a capital (Ä, Ậ) */
		padding-top: 0.2em;
		text-align: center;
		line-height: 1.2;
	}
	:global(.lake-book-scroll) {
		min-height: 0;
		overflow-y: auto;
		-webkit-overflow-scrolling: touch;
		overscroll-behavior: contain;
		padding-inline: 0.5rem;
	}
	/* where it can be drawn it always shows: with these two set, a bar of the system's own takes its place and hides until it is used */
	@supports not selector(::-webkit-scrollbar) {
		:global(.lake-book-scroll) {
			scrollbar-width: thin;
			scrollbar-color: var(--lake-action) rgba(var(--lake-ink-rgb), 0.16);
		}
	}
	:global(.lake-book-scroll::-webkit-scrollbar) {
		width: 7px;
	}
	:global(.lake-book-scroll::-webkit-scrollbar-track) {
		background: rgba(var(--lake-ink-rgb), 0.16);
	}
	:global(.lake-book-scroll::-webkit-scrollbar-thumb),
	:global(.lake-book-scroll::-webkit-scrollbar-thumb:hover) {
		background: var(--lake-action);
	}
	/* the bar stands 8 px out in the paper's margin, where there is one: beside the words it touched the longest lines */
	@media (min-width: 501px) {
		:global(.lake-book-scroll) {
			margin-inline-end: -8px;
			padding-inline-end: calc(0.5rem + 8px);
		}
	}
	/* a low window: all of its height, and the close button (2.75rem and its margins) keeps the right-hand side to itself */
	@media (max-height: 500px) {
		:global(.lake-book) {
			max-height: calc(100vh - 12px);
		}
	}
	@media (max-height: 500px) and (max-width: 860px) {
		:global(.lake-book) {
			margin-right: 4rem;
			max-width: calc(100vw - 4rem - 8px) !important;
		}
	}
	/* a phone's bar lies over what scrolls: 6 px for it, out of the paper's margin */
	@media (max-width: 500px) {
		:global(.lake-book-scroll) {
			margin-inline-end: -6px;
			padding-inline: 0.15rem 6px;
		}
	}

	/* the confirm card's paragraph */
	:global(.ui-popup-standard-content-wrap .content.column) {
		line-height: 1.35;
		text-wrap: balance;
		/* it scrolls when it must, and what scrolls cuts off the marks over its first line (Hindi, Arabic) */
		padding-top: 0.2em;
	}

	/* a phone on its side: the longest confirm text needs the paper's margin, the narrow phones' frame, and more of the window's width: nothing
	   says that a card can be scrolled, so all of it has to be there as it opens (design/qa_tools/opens_whole.mjs). It stays clear of the close
	   button where the window lets it */
	@media screen and (max-height: 420px) {
		:global(.ui-popup-standard-content-wrap) {
			border-width: 35px 25px 23px !important;
			--cut: 37.5px;
			padding: 0.2rem 1.1rem 0.4rem !important;
		}
		:global(.ui-popup-standard-content-wrap[style*='500px']) {
			max-width: min(38rem, max(calc(100vw - 8.4rem), min(500px, calc(100vw - 16px)))) !important;
			gap: 0.7rem !important;
		}
	}
	@media screen and (max-height: 380px) {
		:global(.ui-popup-standard-content-wrap .content.column) {
			font-size: 15px;
			line-height: 1.28;
		}
	}

	/* 568 x 320, the lowest phone there is */
	@media screen and (max-height: 340px) {
		:global(.ui-popup-standard-content-wrap .content.column) {
			font-size: 13.5px;
			line-height: 1.24;
		}
	}

	@media screen and (max-width: 500px) {
		:global(.ui-popup-standard-content-wrap) {
			border-width: 35px 25px 23px !important;
			--cut: 37.5px;
			padding: 0.5rem 0.6rem 0.6rem !important;
		}
	}

	/* the smallest phones: the tables need the paper's whole width (after the rule above, whose padding it takes back) */
	@media (max-width: 22rem) {
		:global(.lake-book) {
			/* the 6 px of the scroll bar come out of the border: it is plain paper there */
			border-inline-end-width: 19px !important;
			padding-inline: 0 6px !important;
		}
		:global(.lake-book-scroll) {
			padding-inline: 0 6px;
		}
	}

	/* a pop-out S window (400x225): the longest confirm text lost its last lines under the button. It is narrow as well,
	   so this stands after the rule for narrow screens */
	@media screen and (max-height: 300px) {
		:global(.ui-popup-standard-content-wrap) {
			border-width: 21px 16px 13px !important;
			--cut: 22px;
			padding: 0.1rem 0.5rem 0.2rem !important;
			gap: 0.4rem !important;
		}
		:global(.ui-popup-standard-content-wrap .content.column) {
			font-size: 11.5px;
			line-height: 1.22 !important;
		}
		:global(.pop-up-wrap .ui-modal-title-wrap) {
			font-size: 1.05rem !important;
		}
	}

	/* the notices' message box: the shared 1 px white (error: red) outline is
	   dropped; the words sit on the paper */
	:global(.ui-popup-standard-content-wrap .info-text),
	:global(.ui-popup-standard-content-wrap .error-text) {
		border: none !important;
		border-radius: 0 !important;
		padding: 0.25rem 0.5rem !important;
		color: var(--lake-kit-panel-text) !important;
	}

	/* Scrollbars */
	:global(::-webkit-scrollbar) {
		width: 5px;
	}
	:global(::-webkit-scrollbar-track) {
		background: rgba(var(--lake-ink-deep-rgb), 0.5);
		border-radius: 3px;
	}
	:global(::-webkit-scrollbar-thumb) {
		background: linear-gradient(180deg, rgba(var(--lake-line-rgb), 0.55), rgba(var(--lake-line-dark-rgb), 0.5));
		border-radius: 3px;
	}
	:global(::-webkit-scrollbar-thumb:hover) {
		background: linear-gradient(180deg, rgba(var(--lake-line-rgb), 0.75), rgba(var(--lake-line-dark-rgb), 0.7));
	}

	/* Toggle / checkbox / select inputs in modals */
	:global(.pop-up-wrap input),
	:global(.pop-up-wrap select) {
		/* accent-color paints a native checkbox / range in the game's colour. The
		   Settings volume range no longer shows (12-17: ModalSettingsSound draws
		   the kit's painted meter and keeps the input invisible for the keyboard),
		   so this only reaches any other native control a shared panel brings. */
		accent-color: var(--lake-line) !important;
		background: rgba(var(--lake-ink-rgb), 0.85) !important;
		border: 1px solid rgba(var(--lake-line-rgb), 0.3) !important;
		border-radius: 6px !important;
		color: var(--lake-paper) !important;
		transition: border-color 0.2s ease !important;
	}

	:global(.pop-up-wrap input:focus),
	:global(.pop-up-wrap select:focus) {
		border-color: rgba(var(--lake-line-rgb), 0.6) !important;
		outline: none !important;
		box-shadow: 0 0 8px rgba(var(--lake-line-rgb), 0.28) !important;
	}
</style>
