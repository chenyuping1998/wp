<script lang="ts">
	import type { Snippet } from 'svelte';
	import { stateUrlDerived } from 'state-shared';

	// Reuse the shared modals for everything except the pay table, the game rules
	// and the feature-buy menu, which are overridden locally.
	//
	// The buy menu is the newest of the three. The shared one renders each mode as
	// a title, a description and a price — three text tiers in a list — and the
	// only free-text comment a sibling game's review left was "Bonus buy menu is
	// too simple". See ModalBuyBonus.svelte.
	import ModalError from 'components-ui-html/src/components/ModalError.svelte';

	import ModalBuyBonusConfirm from 'components-ui-html/src/components/ModalBuyBonusConfirm.svelte';
	import ModalAutoSpin from 'components-ui-html/src/components/ModalAutoSpin.svelte';
	import ModalAutoSpinMessage from 'components-ui-html/src/components/ModalAutoSpinMessage.svelte';

	import ModalBuyBonus from './ModalBuyBonus.svelte';
	// Bar v3 (2026-11-11): the stake list opens as a panel beside the BET box
	// (InlineBetMenu.svelte). The full-screen ModalBetMenu.svelte (local since
	// 2026-09-21) stays in the tree, unmounted, for the old bar.
	import InlineBetMenu from './InlineBetMenu.svelte';
	import ModalPayTable from './ModalPayTable.svelte';
	import ModalGameRules from './ModalGameRules.svelte';
	// The insufficient-balance / limit notice ([222]); see ModalMessage.svelte.
	import ModalMessage from './ModalMessage.svelte';
	// Local copy: translated ON / OFF on the volume toggles (shared one is English).
	import ModalSettings from './ModalSettings.svelte';

	// Side-effect import: writes the --capo-* custom properties this stylesheet and
	// the two local modals below are entirely built out of. game/uiTheme.ts imports
	// the same module for the pixi side, so in the game these are already set — but
	// a Storybook story that mounts a modal without the game would otherwise render
	// every rule against an unset var and fall back to transparent.
	import '../../game/palette';
	// Side-effect import: the bar kit's painted parts (pop-up card, option tile, START, round close button, volume
	// slider) and the words' colours on them, as --tl-* custom properties on :root (house-rules A21, 12-17).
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
<ModalAutoSpinMessage />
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
	/* carries dir only; takes no box, so the dialog positions as before */
	.dir-scope {
		display: contents;
	}

	:global(html) {
		font-size: 16px;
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
	   Tan Lines — modal skin.
	   The shared HTML cards wear the bet bar's painted kit (house-rules A21,
	   12-17, ported from Fishnet Fatale): the pop-up card (white poles, teal
	   band, coral corner flaps, a light SAND field) nine-sliced round each card,
	   the navy option tile, the coral START button, the round close button with
	   its painted cross. The same parts the bar's own pixi pop-ups draw
	   (MummyBar), so the HTML panels and the bar read as one game.

	   No colour is typed here: the painted parts and the words on them are the
	   --tl-* custom properties (game/htmlKit.ts, read off game/barKit.ts's
	   BAR_KIT and its colour table: navy words on the sand field and on START,
	   cream on the navy tile, sunflower on the hovered tile, navy on the teal
	   selected one), and everything else is a --capo-* property (game/palette.ts,
	   the brief's colour table; the names are inherited, the values are this
	   game's). No CSS gradient or stroke stands in for a painted part on the
	   cards, their buttons or the close button. (The .bonus-card-wrap rules
	   further down still draw the shared buy cards in CSS; this game never
	   mounts them — its buy menu is the local ModalBuyBonus.)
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

	/* .ui-modal-title-wrap is the shared BaseTitle, and it is a <div>, not a
	   heading — so the h1-h4 rule below missed the title of every shared panel
	   (Settings, Auto Spin, the Bet menu) and left them in the body face while
	   the panels this game drew itself were in Cinzel. */
	:global(.pop-up-wrap h1),
	:global(.pop-up-wrap h2),
	:global(.pop-up-wrap h3),
	:global(.pop-up-wrap h4),
	:global(.pop-up-wrap .ui-modal-title-wrap) {
		/* The game's title face (game/fonts.ts: Titan One, single-weight), the same as the Buy Bonus card, the tier
		   titles and the Pay Table / Game Rules headings, in every panel. Weight 400 and no synthesis: a forced 700
		   on a single-weight face is a browser-thickened fake bold that closes the counters (house rule: bold type
		   keeps its counters open). */
		font-family: var(--hm-title-font, var(--gb-display-font)) !important;
		font-weight: 400 !important;
		font-synthesis: none;
		letter-spacing: 0.06em;
	}

	/* Every shared card's title (BaseTitle) sits on the painted card's light
	   sand field: navy, as the bar's own pop-ups title theirs (BAR_KIT.colors
	   panelText). Titan One is single-weight (game/fonts.ts): 400, never a
	   synthesised bold. The indent balances the letter-spacing that trails the
	   last glyph. */
	:global(.pop-up-wrap .ui-modal-title-wrap) {
		color: var(--tl-panel-text) !important;
		font-weight: 400 !important;
		font-size: 1.35rem;
		text-indent: 0.06em;
	}

	/* ── Bonus buy menu sizing (Hot Miami only) ─────────────────────────────
	   Certification flagged the buy menu as unreadable on Mobile S and hard to
	   read/trigger in Popout S. Two separate causes:

	     · text scaled with the root font size, so a small screen shrank it past
	       legibility (root floor raised above)
	     · two fixed-width cards side by side leave each one too narrow to read on
	       a phone, and too small to hit comfortably

	   These overrides live here rather than in the shared BonusCards component so
	   only this game is affected. Everything is scoped under .bonus-card-wrap,
	   which is the card container — .title/.description/.price are generic class
	   names used elsewhere and must not be restyled globally.

	   clamp() sets an absolute floor in px: whatever the root size does, the text
	   cannot go below a readable size, and it still scales up on a large screen. */
	:global(.bonus-card-wrap) {
		min-width: 0 !important;
		max-width: none !important;
		padding: 0.75rem !important;
		gap: 0.6rem !important;
	}

	:global(.bonus-card-wrap .title) {
		font-size: clamp(13px, 1.05rem, 20px) !important;
		line-height: 1.25 !important;
	}

	:global(.bonus-card-wrap .description) {
		font-size: clamp(11px, 0.8rem, 15px) !important;
		line-height: 1.35 !important;
		/* the fixed 4rem min-height wasted vertical space on short viewports and
		   pushed the buy button out of reach in Popout S */
		min-height: 0 !important;
	}

	:global(.bonus-card-wrap .price) {
		font-size: clamp(14px, 1.05rem, 20px) !important;
		font-weight: 700 !important;
	}

	/* Narrow screens: stack the cards instead of splitting the width between
	   them. One full-width card per row is readable and gives a large tap target. */
	@media screen and (max-width: 560px) {
		:global(.ui-popup-standard-content-wrap .content.row) {
			flex-direction: column !important;
			align-items: stretch !important;
			width: 100% !important;
		}

		:global(.bonus-card-wrap) {
			width: 100% !important;
		}
	}

	/* Short viewports (Popout S): trim the vertical padding so both cards and the
	   bet stepper stay on screen together. */
	@media screen and (max-height: 420px) {
		:global(.bonus-card-wrap) {
			padding: 0.5rem !important;
			gap: 0.4rem !important;
		}

		:global(.bonus-card-wrap .description) {
			font-size: clamp(10px, 0.72rem, 13px) !important;
		}
	}

	/* Button faces (BaseIcon's .rectangle inside a shared Button: the settings
	   ON / OFF, the confirm card's CONFIRM). House-rules A21: painted, never a
	   gradient box. Any button is the kit's navy option tile, nine-sliced with
	   barKit.ts's numbers (popTile: 240x103, slice 33) at 12 px corners; a card's
	   own button row (CONFIRM) is the coral START button (below). Hover lights
	   the painted face (the lighter tile / lit coral), never a grey box. */
	:global(.rectangle) {
		box-sizing: border-box !important;
		background: none !important;
		border-style: solid !important;
		border-color: transparent !important;
		border-width: 12px !important;
		border-radius: 0 !important;
		border-image: var(--tl-tile) 33 fill / 12px stretch !important;
		box-shadow: none !important;
		filter: drop-shadow(0 3px 0 rgba(var(--capo-ink-deep-rgb), 0.35));
		transition: transform 0.12s ease !important;
	}

	:global(.button:hover .rectangle) {
		border-image-source: var(--tl-tile-hover) !important;
	}

	:global(.button:active .rectangle) {
		transform: translateY(2px) scale(0.98);
	}

	/* ── Shared option grids: Auto Spin rounds, its loss / win limits ──────────
	   (The Bet menu no longer comes through here — see ModalBetMenu.svelte; the
	   shared Auto Spin panel is rerouted to the bar's own by MummyBar.)

	   These chips are BaseIcon rectangles that mark the chosen option with an
	   inline --border-value of '2px white solid'. The .rectangle rule above
	   replaces every border, so the selection is keyed off that attribute: the
	   kit's teal selected tile, hovered or not. Only the image source changes,
	   so the slice and width above stay. */
	:global(.rectangle[style*='white solid']),
	:global(.button:hover .rectangle[style*='white solid']) {
		border-image-source: var(--tl-tile-sel) !important;
	}

	/* Chip labels: the number face (Titan One, single weight: 400), line-height 1
	   so the line box is the em box and flex centring lands the figures in the
	   middle. Cream on the navy tile, sunflower on the hovered one, navy on the
	   teal selected one (BAR_KIT.colors). */
	:global(.base-button-content span) {
		font-family: var(--hm-number-font) !important;
		font-weight: 400;
		line-height: 1;
		color: var(--tl-tile-text);
	}

	:global(.button:hover .base-button-content span) {
		color: var(--tl-tile-hover-text);
	}

	:global(.base-button-content span.selected) {
		color: var(--tl-tile-sel-text) !important;
		text-shadow: none !important;
	}

	/* AutoSpinsOptions pushes ∞ DOWN 0.3rem with a margin, to compensate for a
	   glyph in the template's face. In ours it just sat low. */
	:global(.base-button-content .infinity) {
		margin-top: 0 !important;
		line-height: 1 !important;
		/* Orbitron has no ∞, so it falls back to a face where it is tiny. */
		font-family: var(--gb-body-font) !important;
		font-size: 1.5rem !important;
	}

	/* Auto Spin's ADVANCED box: the template's inline white 2px outline is
	   dropped; the limits sit on the card's sand field like everything else. */
	:global(.pop-up-wrap [style*='2px solid white']) {
		border: none !important;
		background: none !important;
	}

	/* The full-width action under a card (CONFIRM, START AUTOPLAY): the kit's
	   coral START button (popCta: 320x76, slice 27) at 15 px corners, the lit
	   drawing under the pointer; navy words on coral (BAR_KIT.colors ctaText). */
	:global(.ui-modal-button-wrap .rectangle) {
		border-width: 15px !important;
		border-image: var(--tl-cta) 27 fill / 15px stretch !important;
	}

	:global(.ui-modal-button-wrap .button:hover .rectangle) {
		border-image-source: var(--tl-cta-lit) !important;
	}

	:global(.ui-modal-button-wrap .base-button-content span),
	:global(.ui-modal-button-wrap .button:hover .base-button-content span) {
		font-family: var(--hm-title-font) !important;
		color: var(--tl-cta-text);
		letter-spacing: 0.16em;
		/* letter-spacing trails the last glyph too; the indent balances it. */
		text-indent: 0.16em;
	}

	/* Close button (×) — every panel's, from components-shared/Popup.svelte,
	   which draws it as the TEXT "×" (house-rules A21: the system font's bare
	   glyph). The glyph is hidden (font-size 0) and the bar's own round button
	   carries the kit's painted cross (game/htmlKit.ts), as the bar's menu
	   button does when its pop-up is open. The cross is drawn across 0.78 of
	   the face, and the face is 0.852 of the disc (BAR_KIT.round.face; MummyBar's
	   faceIcon): 0.66 of the button, so 17 % in from each side. Hover lights the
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
		background: var(--tl-disc) center / contain no-repeat !important;
		box-shadow: none !important;
		filter: drop-shadow(0 3px 0 rgba(var(--capo-ink-deep-rgb), 0.35));
		transition: transform 0.12s ease !important;
	}

	:global(.close-button::before) {
		content: '';
		position: absolute;
		inset: 17%;
		background: var(--tl-ic-close) center / contain no-repeat;
	}

	:global(.close-button:hover) {
		background-image: var(--tl-disc-lit) !important;
		transform: scale(1.06);
	}

	/* Modal backdrop — warm near-black. Was a jungle shade carried over from
	   GoBananas, which tinted every panel's surround green. */
	:global(.blur-layer) {
		background-color: rgba(var(--capo-ink-deep-rgb), 0.78) !important;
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
	   error). House-rules A21 (12-17): the pop-ups' painted card (panel.png
	   1060x639: white poles, teal band, coral corner flaps, a SAND field),
	   nine-sliced at barKit.ts's slice 125 so the corner pieces (117 px) stay
	   whole, drawn at k = 0.4 (corners 50 px). The border widths are the card's
	   field insets at that k (popPanel.field l 84 / r 88 / t 87 / b 86 × 0.4),
	   so every word sits on the plain sand: navy words (BAR_KIT.colors
	   panelText). It was a code-drawn navy gradient card with a gold hairline.
	   Phones (the root is 12 px there) draw it at k = 0.3, so the settings card
	   (its meters' floor is min(300px, 76vw)) still clears a 390 px screen. */
	:global(.ui-popup-standard-content-wrap) {
		box-sizing: border-box !important;
		background: none !important;
		color: var(--tl-panel-text) !important;
		border-style: solid !important;
		border-color: transparent !important;
		border-width: 35px 36px 35px 34px !important;
		border-radius: 0 !important;
		border-image: var(--tl-panel) 125 fill / 50px stretch !important;
		/* BaseContent's own max-width (100% / 500px), kept 8 px clear of the screen's sides: a long confirm text
		   on a 390 px phone ran the card's outer poles into both edges */
		max-width: min(var(--maxWidth, 100%), calc(100vw - 16px)) !important;
		padding: 0.6rem 1.1rem 0.8rem !important;
		box-shadow: none !important;
		filter: drop-shadow(0 6px 0 rgba(var(--capo-ink-deep-rgb), 0.45));
	}

	@media screen and (max-width: 500px) {
		:global(.ui-popup-standard-content-wrap) {
			border-width: 27px 27px 26px 26px !important;
			border-image-width: 37.5px !important;
			padding: 0.5rem 0.6rem 0.6rem !important;
		}
	}

	/* the notices' message box: the shared 1 px white (error: red) outline is
	   dropped; the words sit on the sand field in navy */
	:global(.ui-popup-standard-content-wrap .info-text),
	:global(.ui-popup-standard-content-wrap .error-text) {
		border: none !important;
		border-radius: 0 !important;
		padding: 0.25rem 0.5rem !important;
		color: var(--tl-panel-text) !important;
	}

	/* Buy Bonus cards (components-ui-html/BonusCard.svelte → .bonus-card-wrap):
	   the shared component paints a flat black panel, which read as unfinished
	   next to the rest of the game. Gold-edged dark plate instead. */
	:global(.bonus-card-wrap) {
		background: linear-gradient(
			165deg,
			rgba(var(--capo-ink-rgb), 0.95) 0%,
			rgba(var(--capo-ink-deep-rgb), 0.97) 100%
		) !important;
		border: 18px solid transparent !important;
		border-radius: 12px !important;
		box-shadow:
			0 6px 18px rgba(0, 0, 0, 0.5),
			inset 0 1px 0 rgba(var(--capo-bone-rgb), 0.06) !important;
		transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
	}

	:global(.bonus-card-wrap:hover) {
		filter: brightness(1.12) !important;
		box-shadow: 0 0 22px rgba(var(--capo-gold-rgb), 0.18) !important;
	}

	/* Buy Bonus cards enlarged 60%. The card's children (.title/.description/
	   .price) carry no font-size of their own, so setting one on the wrap scales
	   all of them by exactly the same factor and the original proportions are
	   preserved. Dimensions and spacing are multiplied to match; the button's
	   height rides a CSS variable and its label has an inline font-size, so both
	   need naming explicitly. */
	:global(.bonus-card-wrap) {
		min-width: 248px !important;   /* 155 x 1.6 */
		max-width: 288px !important;   /* 180 x 1.6 */
		padding: 0.8rem !important;
		gap: 0.8rem !important;
		border-radius: 16px !important;
		font-size: 1.6rem !important;
	}

	:global(.bonus-card-wrap .info) {
		gap: 0.8em !important;
	}

	:global(.bonus-card-wrap .rectangle) {
		--height-value: 3.2rem !important;
	}

	:global(.bonus-card-wrap span) {
		font-size: 1.6rem !important;
	}

	/* card copy: title in banana gold, price in the brass used on the bet bar */
	:global(.bonus-card-wrap .title) {
		color: var(--capo-gold) !important;
		font-weight: 800 !important;
		letter-spacing: 0.04em !important;
	}

	:global(.bonus-card-wrap .price) {
		color: var(--capo-bone) !important;
		font-weight: 800 !important;
		text-shadow: 0 0 10px rgba(var(--capo-gold-rgb), 0.45) !important;
	}

	:global(.bonus-card-wrap .description) {
		color: rgba(var(--capo-bone-rgb), 0.72) !important;
	}

	/* Scrollbars */
	:global(::-webkit-scrollbar) {
		width: 5px;
	}
	:global(::-webkit-scrollbar-track) {
		background: rgba(var(--capo-ink-deep-rgb), 0.5);
		border-radius: 3px;
	}
	:global(::-webkit-scrollbar-thumb) {
		background: linear-gradient(180deg, rgba(var(--capo-gold-rgb), 0.55), rgba(var(--capo-gold-dark-rgb), 0.5));
		border-radius: 3px;
	}
	:global(::-webkit-scrollbar-thumb:hover) {
		background: linear-gradient(180deg, rgba(var(--capo-gold-rgb), 0.75), rgba(var(--capo-gold-dark-rgb), 0.7));
	}

	/* Toggle / checkbox / select inputs in modals */
	:global(.pop-up-wrap input),
	:global(.pop-up-wrap select) {
		/* accent-color paints a native checkbox / range in the game's colour. The
		   Settings volume range no longer shows (12-17: ModalSettingsSound draws
		   the kit's painted meter and keeps the input invisible for the keyboard),
		   so this only reaches any other native control a shared panel brings. */
		accent-color: var(--capo-gold) !important;
		background: rgba(var(--capo-ink-rgb), 0.85) !important;
		border: 1px solid rgba(var(--capo-gold-rgb), 0.3) !important;
		border-radius: 6px !important;
		color: var(--capo-bone) !important;
		transition: border-color 0.2s ease !important;
	}

	:global(.pop-up-wrap input:focus),
	:global(.pop-up-wrap select:focus) {
		border-color: rgba(var(--capo-gold-rgb), 0.6) !important;
		outline: none !important;
		box-shadow: 0 0 8px rgba(var(--capo-gold-rgb), 0.28) !important;
	}
</style>
