<script lang="ts">
	import type { Snippet } from 'svelte';

	// Shared modals for everything except the pay table and game rules, which are
	// this game's own content.
	import ModalError from 'components-ui-html/src/components/ModalError.svelte';
	// bar v3: the stake list opens as a panel beside the BET box (Mummy Mayhem's)
	import InlineBetMenu from './InlineBetMenu.svelte';
	import ModalBuyBonus from './ModalBuyBonus.svelte';
	import ModalBuyBonusConfirm from 'components-ui-html/src/components/ModalBuyBonusConfirm.svelte';
	import ModalAutoSpin from 'components-ui-html/src/components/ModalAutoSpin.svelte';
	import ModalAutoSpinMessage from 'components-ui-html/src/components/ModalAutoSpinMessage.svelte';
	// Plain notifications — the insufficient-balance notice the bet button raises.
	// Distinct from ModalAutoSpinMessage, which opens with "AUTO PLAY HAS STOPPED
	// DUE TO" and is only correct when a run actually stopped.
	import ModalMessage from 'components-ui-html/src/components/ModalMessage.svelte';
	import ModalSettings from 'components-ui-html/src/components/ModalSettings.svelte';

	import ModalPayTable from './ModalPayTable.svelte';
	import { installPanelKit } from '../../game/panelKit';
	// the painted panel kit's border-image variables (--hm-popup, --hm-cta …) on <html>, before any panel opens
	if (typeof document !== 'undefined') installPanelKit();
	import ModalGameRules from './ModalGameRules.svelte';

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
	   Medusa Gaze modal skin — flat sitcom cartoon, like the rest of the game:
	   marble paper, one ink colour for every outline, gold and coral accents, no
	   gradients. Targets the shared component class names:
	   - .button (components-shared/Button.svelte)
	   - .rectangle (components-ui-html/BaseIcon.svelte)
	   - .pop-up-wrap (components-shared/Popup.svelte)
	   - .close-button (components-shared/Popup.svelte)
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
		/* Rye is single-weight — a requested bold would only be synthesised */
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

	/* Button face (the rounded rectangle inside buttons): the painted red push button (game/panelKit.ts cta), its
	   own lit drawing on hover (12-09, D8) */
	:global(.rectangle) {
		background: transparent !important;
		border-style: solid !important;
		border-color: transparent !important;
		border-width: var(--hm-cta-w) !important;
		border-image: var(--hm-cta) !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		transition: transform 0.12s ease !important;
	}

	:global(.button:hover .rectangle) {
		border-image: var(--hm-ctaLit) !important;
	}

	:global(.button:active .rectangle) {
		transform: translateY(2px) scale(0.98);
	}

	/* Close button (×) */
	/* the painted round button with the painted close mark (bar kit); the system-font × is hidden */
	:global(.close-button) {
		color: transparent !important;
		font-size: 0 !important;
		width: 3rem !important;
		height: 3rem !important;
		margin: 0.35rem !important;
		background: var(--hm-close-mark) center / 58% no-repeat, var(--hm-close) center / contain no-repeat !important;
	}

	:global(.close-button:hover) {
		background: var(--hm-close-mark) center / 58% no-repeat, var(--hm-close-lit) center / contain no-repeat !important;
	}

	/* Modal backdrop */
	:global(.blur-layer) {
		background-color: rgba(18, 12, 15, 0.66) !important;
	}

	/* The buy-bonus layouts take both their children out of flow, so the content
	   wrapper would collapse to its own padding and paint an empty plate. */
	:global(.ui-popup-standard-content-wrap:has(.bonuses-wrap)) {
		background: none !important;
		border: none !important;
		box-shadow: none !important;
		padding: 0 !important;
	}

	/* Content wrapper in modals (Buy Bonus confirm, Auto Spin, Settings, messages…): the painted circus popup
	   frame (game/panelKit.ts popup, 12-09, D8), dark words on its cream field */
	:global(.ui-popup-standard-content-wrap) {
		background: transparent !important;
		color: #2a1f24 !important;
		border-style: solid !important;
		border-color: transparent !important;
		border-width: var(--hm-popup-w) !important;
		border-image: var(--hm-popup) !important;
		border-radius: 0 !important;
		padding: 0.6rem 0.9rem !important;
		box-shadow: none !important;
		filter: drop-shadow(0 8px 18px rgba(18, 12, 15, 0.5));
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
		color: #c85a4a !important;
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
		background: rgba(42, 31, 36, 0.12);
		border-radius: 3px;
	}
	:global(::-webkit-scrollbar-thumb) {
		background: #2a1f24;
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
		border-color: #e8725e !important;
		outline: none !important;
	}
</style>
