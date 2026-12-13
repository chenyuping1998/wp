<script lang="ts">
	import type { Snippet } from 'svelte';

	// Shared modals for everything except the pay table and game rules, which are
	// this game's own content.
	import ModalError from 'components-ui-html/src/components/ModalError.svelte';
	// bar v3: the stake list opens as a panel beside the BET box
	import InlineBetMenu from './InlineBetMenu.svelte';
	import ModalBuyBonus from './ModalBuyBonus.svelte';
	import ModalBuyBonusConfirm from 'components-ui-html/src/components/ModalBuyBonusConfirm.svelte';
	import ModalAutoSpin from 'components-ui-html/src/components/ModalAutoSpin.svelte';
	import ModalAutoSpinMessage from 'components-ui-html/src/components/ModalAutoSpinMessage.svelte';
	// Plain notifications — the insufficient-balance notice the bet button raises.
	// Distinct from ModalAutoSpinMessage, which opens with "AUTO PLAY HAS STOPPED
	// DUE TO" and is only correct when a run actually stopped.
	import ModalMessage from 'components-ui-html/src/components/ModalMessage.svelte';
	// the game's own copy: the painted volume meter and translated ON / OFF (12-13, check_code_drawn WARN range)
	import ModalSettings from './ModalSettings.svelte';

	import ModalPayTable from './ModalPayTable.svelte';
	import ModalGameRules from './ModalGameRules.svelte';
	import '../../game/htmlKit'; // the bar kit's painted --fn-* urls on :root (A21, 12-13)

	type Props = {
		version: Snippet;
	};

	const props: Props = $props();
</script>

<ModalError />
<InlineBetMenu />
<ModalBuyBonus />
<ModalBuyBonusConfirm />
<ModalAutoSpin />
<ModalAutoSpinMessage />
<ModalMessage />
<ModalPayTable />
<ModalGameRules />
<ModalSettings />

<!-- version snippet retained for parity with the shared Modals API -->
<div style="display:none">{@render props.version()}</div>

<style lang="scss">
	:global(html) {
		font-size: 16px;
		/*
		 * Never drop the root to 50% on small screens: every rem-based size in the
		 * modals halves with it, and certification reports 6px buy-menu text as
		 * unreadable on Mobile S. 75% (12px) buys back the space a narrow layout
		 * needs while keeping body text legible; the cards below set their own
		 * floor on top of that.
		 */
		@media screen and (max-width: 500px) {
			font-size: 75%;
		}
	}

	/* ══════════════════════════════════════════════════════
	   Fishnet Fatale modal skin (12-13, house-rules A21): the shared HTML cards wear the bar kit's painted parts
	   (game/htmlKit.ts --fn-* urls) — the pop-ups' window frame as a nine-sliced border-image round a navy field,
	   the coral START button, the navy option tile, the round close disc. Words are light on the navy field and
	   navy on coral. Targets the shared component class names:
	   - .button (components-shared/Button.svelte)
	   - .rectangle (components-ui-html/BaseIcon.svelte)
	   - .ui-popup-standard-content-wrap (components-ui-html/BaseContent.svelte)
	   - .ui-modal-title-wrap / .ui-modal-button-wrap (BaseTitle / BaseButtonWrap)
	   - .pop-up-wrap / .close-button (components-shared/Popup.svelte)
	   ═════════════════════════════════════════════════════ */

	/* ── typography: headings in the display face, paragraphs in a plain sans,
	   because these panels carry real paragraphs. Stacks come from game/fonts.ts
	   via custom properties; the shared components still declare the template's
	   'proxima-nova', which never loads. */
	:global(.pop-up-wrap),
	:global(.pop-up-wrap p),
	:global(.pop-up-wrap li),
	:global(.pop-up-wrap td),
	:global(.pop-up-wrap th) {
		font-family: var(--gb-body-font) !important;
	}

	:global(.pop-up-wrap h1),
	:global(.pop-up-wrap h2),
	:global(.pop-up-wrap h3),
	:global(.pop-up-wrap h4) {
		font-family: var(--gb-title-font) !important;
		/* Righteous is single-weight — a requested bold would only be synthesised */
		font-weight: 400 !important;
		letter-spacing: 0.02em;
	}

	/* ── Bonus buy menu sizing ───────────────────────────────────────────────
	   Certification has flagged buy menus as unreadable on Mobile S and hard to
	   trigger in Popout S: text scaled with the root size, and two fixed-width
	   cards side by side are too narrow on a phone. Scoped under
	   .bonus-card-wrap because .title/.description/.price are generic names.
	   clamp() floors the text in px whatever the root size does. */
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
		/* a fixed min-height pushed the buy button out of reach in Popout S */
		min-height: 0 !important;
	}

	:global(.bonus-card-wrap .price) {
		font-size: clamp(14px, 1.05rem, 20px) !important;
		font-weight: 700 !important;
	}

	/* Narrow screens: stack the cards, one full-width card per row. */
	@media screen and (max-width: 560px) {
		:global(.ui-popup-standard-content-wrap .content.row) {
			flex-direction: column !important;
			align-items: stretch !important;
			width: 100% !important;
		}

		/* border-box: with padding and border on top of 100% the card spilled
		   20px past the scroll row and its right edge was cut off */
		:global(.bonus-card-wrap) {
			width: 100% !important;
			box-sizing: border-box !important;
		}
	}

	/* Short viewports (Popout S): name, price and button only, so the cards and
	   the stepper stay on screen together (Stake review 2026-10-04). */
	@media screen and (max-height: 420px) {
		:global(.bonus-card-wrap) {
			padding: 0.5rem !important;
			gap: 0.4rem !important;
		}

		:global(.bonus-card-wrap .description) {
			display: none !important;
		}
	}

	/* Button faces (BaseIcon's .rectangle inside a shared Button). House-rules A21 (12-13): painted, never a flat
	   navy box. A card's own button row (CONFIRM) is the kit's coral START button; any other button (the settings
	   ON / OFF) the kit's navy option tile. Nine-sliced with the kit's numbers (barKit.ts popCta / popTile; CSS
	   order top right bottom left). Hover lights the painted face (lit coral / the turquoise tile), never a grey box. */
	:global(.rectangle) {
		box-sizing: border-box !important;
		background: none !important;
		border-style: solid !important;
		border-color: transparent !important;
		border-width: 9px !important;
		border-radius: 0 !important;
		border-image: var(--fn-tile) 14 14 15 14 fill / 9px stretch !important;
		box-shadow: none !important;
		filter: drop-shadow(0 3px 0 rgba(11, 16, 32, 0.35));
		transition: transform 0.12s ease !important;
	}

	/* the picked option (autoplay rounds and limits mark it with a .selected label) and hover: the turquoise tile */
	:global(.button:hover .rectangle),
	:global(.button:has(.selected) .rectangle) {
		border-image-source: var(--fn-tile-sel) !important;
	}

	:global(.button:active .rectangle) {
		transform: translateY(2px) scale(0.98);
	}

	:global(.ui-modal-button-wrap .rectangle) {
		border-width: 10px !important;
		border-image: var(--fn-cta) 15 16 16 15 fill / 10px stretch !important;
	}

	:global(.ui-modal-button-wrap .button:hover .rectangle) {
		border-image-source: var(--fn-cta-lit) !important;
	}

	/* words on the painted buttons: cream on the navy tile; navy on coral and on the lit (turquoise) tile */
	:global(.base-button-content) {
		color: #f8f6f2 !important;
		font-family: var(--gb-display-font) !important;
		letter-spacing: 0.04em;
	}

	:global(.button:hover .base-button-content),
	:global(.ui-modal-button-wrap .base-button-content) {
		color: #1b2546 !important;
	}

	:global(.button .base-button-content .selected) {
		color: #1b2546 !important;
		text-shadow: none !important;
	}

	/* Close button (×) — every panel's, from components-shared/Popup.svelte, which draws it as the TEXT "×".
	   House-rules A21 (12-13): the glyph is hidden (font-size 0) and the bar's own painted round button carries the
	   kit's painted close icon (game/htmlKit.ts), as Hairpin Heat 12-06. Hover lights the painted face, never a grey box. */
	:global(.close-button) {
		position: relative !important;
		font-size: 0 !important;
		width: 2.75rem !important;
		height: 2.75rem !important;
		margin: 0.6rem !important;
		padding: 0 !important;
		border: 0 !important;
		border-radius: 50% !important;
		background: var(--fn-disc) center / contain no-repeat !important;
		box-shadow: none !important;
		filter: drop-shadow(0 3px 0 rgba(11, 16, 32, 0.35));
		transition: transform 0.12s ease !important;
	}

	:global(.close-button::before) {
		content: '';
		position: absolute;
		inset: 26%;
		background: var(--fn-ic-close) center / contain no-repeat;
	}

	:global(.close-button:hover) {
		background-image: var(--fn-disc-lit) !important;
		transform: scale(1.06);
	}

	/* Modal backdrop: the show's darkest navy */
	:global(.blur-layer) {
		background-color: rgba(11, 16, 32, 0.66) !important;
	}

	/* The buy-bonus layouts take both their children out of flow, so the content
	   wrapper would collapse to its own padding and paint an empty plate. */
	:global(.ui-popup-standard-content-wrap:has(.bonuses-wrap)) {
		background: none !important;
		border: none !important;
		border-image: none !important;
		filter: none !important;
		box-shadow: none !important;
		padding: 0 !important;
	}

	/* The shared cards (the FRONT ROW / buy CONFIRM card, the notice, the autoplay notice, settings, error).
	   House-rules A21 (12-13): the pop-ups' painted window frame (popup.png: chrome band, turquoise sequin trim,
	   chrome starbursts on the corners, a navy field) nine-sliced round the card at 54 / 92 of its texture: corners
	   whole, the sequin edges stretched as the bar menu's pixi nine-slice does (repeated tiles left a notch in the
	   chrome band at every seam on the wide notice card). The border widths are the frame's band at that
	   scale (its field insets 41 / 46 / 48 texture px), so every word sits on the plain navy field. It was a flat
	   cream card with an ink outline. */
	:global(.ui-popup-standard-content-wrap) {
		box-sizing: border-box !important;
		background: none !important;
		color: #f8f6f2 !important;
		border-style: solid !important;
		border-color: transparent !important;
		border-width: 28px 26px 29px !important;
		border-radius: 0 !important;
		border-image: var(--fn-panel) 92 fill / 54px stretch !important;
		padding: 0.7rem 1.2rem 0.9rem !important;
		box-shadow: none !important;
		filter: drop-shadow(0 6px 0 rgba(11, 16, 32, 0.45));
	}

	:global(.ui-popup-standard-content-wrap .ui-modal-title-wrap) {
		color: #e6cf9a !important;
		font-family: var(--gb-title-font) !important;
		font-size: 1.2rem;
		letter-spacing: 0.06em;
	}

	/* autoplay ADVANCED: the shared code-drawn white outline box round the limits is dropped (inline style) */
	:global(.ui-popup-standard-content-wrap [style*='border: 2px solid white']) {
		border: none !important;
	}

	/* the notices' message box: the shared 1 px white (error: red) outline is dropped; the words sit on the field */
	:global(.ui-popup-standard-content-wrap .info-text),
	:global(.ui-popup-standard-content-wrap .error-text) {
		border: none !important;
		border-radius: 0 !important;
		padding: 0.25rem 0.5rem !important;
		color: #f8f6f2 !important;
	}

	/* Buy Bonus cards: marble plate, ink outline, gold title */
	:global(.bonus-card-wrap) {
		background: #efe8d8 !important;
		border: 3px solid #2a1f24 !important;
		border-radius: 16px !important;
		box-shadow: 0 5px 0 #2a1f24 !important;
		transition: transform 0.15s ease !important;
	}

	:global(.bonus-card-wrap:hover) {
		transform: translateY(-2px);
	}

	/* Buy Bonus cards enlarged 60%. The card's children carry no font-size of
	   their own, so one on the wrap scales them all by the same factor. */
	:global(.bonus-card-wrap) {
		min-width: 248px !important;
		max-width: 288px !important;
		padding: 0.8rem !important;
		gap: 0.8rem !important;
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

	:global(.bonus-card-wrap .title) {
		color: #1c2d4b !important;
		font-family: var(--gb-title-font) !important;
		font-weight: 400 !important;
		letter-spacing: 0.04em !important;
	}

	:global(.bonus-card-wrap .price) {
		color: #2a1f24 !important;
		font-family: var(--gb-display-font) !important;
		font-weight: 400 !important;
	}

	:global(.bonus-card-wrap .description) {
		color: rgba(42, 31, 36, 0.8) !important;
	}

	/* Scrollbars */
	:global(::-webkit-scrollbar) {
		width: 6px;
	}
	:global(::-webkit-scrollbar-track) {
		background: rgba(11, 16, 32, 0.35);
		border-radius: 3px;
	}
	:global(::-webkit-scrollbar-thumb) {
		background: #8a98b0;
		border-radius: 3px;
	}

	/* Inputs in modals */
	:global(.pop-up-wrap input),
	:global(.pop-up-wrap select) {
		background: #fffaf0 !important;
		border: 2px solid #2a1f24 !important;
		border-radius: 6px !important;
		color: #2a1f24 !important;
	}

	:global(.pop-up-wrap input:focus),
	:global(.pop-up-wrap select:focus) {
		border-color: #d39a2c !important;
		outline: none !important;
	}
</style>
