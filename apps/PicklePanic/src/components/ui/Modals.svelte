<script lang="ts">
	import type { Snippet } from 'svelte';
	import { base } from '$app/paths';

	// Reuse the shared modals for everything except the pay table / game rules,
	// which we override locally with WildParty-specific content.
	// 12-29: plain words and a way on, instead of the raw error in a box that cannot be closed (local copy)
	import ModalError from './ModalError.svelte';
	// bar v3: the amount list opens as a panel beside the BET box (Mummy Mayhem's)
	import InlineBetMenu from './InlineBetMenu.svelte';
	import ModalAutoSpin from 'components-ui-html/src/components/ModalAutoSpin.svelte';
	import ModalAutoSpinMessage from 'components-ui-html/src/components/ModalAutoSpinMessage.svelte';
	// Plain notifications — the insufficient-balance notice the bet button
	// raises. Distinct from ModalAutoSpinMessage above, which opens with "AUTO
	// PLAY HAS STOPPED DUE TO" and is only correct when a run actually stopped.
	import ModalMessage from 'components-ui-html/src/components/ModalMessage.svelte';
	import ModalSettings from 'components-ui-html/src/components/ModalSettings.svelte';

	// the feature-buy menu is this game's own (DeadwoodExpress's layout): scene,
	// hero, price and button per card — see ModalBuyBonus.svelte
	import ModalBuyBonus from './ModalBuyBonus.svelte';
	import ModalBuyBonusConfirm from './ModalBuyBonusConfirm.svelte';
	import ModalPayTable from './ModalPayTable.svelte';
	import ModalGameRules from './ModalGameRules.svelte';

	type Props = {
		version: Snippet;
	};

	const props: Props = $props();

	// 2026-12-09 (Stone 「面板＋背景都改」, Sumo Monkey's painted panels): every HTML panel hangs in the reel housing's
	// tin (static/assets/pickle/ui/panel_frame.webp, design/build_panel_frame_1209.py). Handed to the CSS below as a
	// custom property with an ABSOLUTE URL: a relative url() in a custom property can resolve against the external
	// stylesheet under _app/ and 404 on the platform's deep sub-path (house-rules D9, Tunnel Teller 12-06). Fetched at
	// start, so a panel opened in the first seconds is not drawn without its frame.
	if (typeof document !== 'undefined') {
		const url = new URL(`${base}/assets/pickle/ui/panel_frame.webp`, document.baseURI).href;
		new Image().src = url;
		document.documentElement.style.setProperty('--pp-frame', `url('${url}')`);
		// 12-29: the panels' buttons wear the bar's own drawn pieces: the ring, its cross, − and +
		for (const [name, file] of [
			['close', 'icon_menuExit_v2.png'],
			['plus', 'icon_increase_v2.png'],
			['minus', 'icon_decrease_v2.png'],
			['ring', 'ui_button_rest.png'],
			['ring-hover', 'ui_button_hover.png'],
			['ring-press', 'ui_button_press.png'],
		]) {
			const src = new URL(`${base}/assets/pickle/${file}`, document.baseURI).href;
			new Image().src = src;
			document.documentElement.style.setProperty(`--pp-${name}`, `url('${src}')`);
		}
	}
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
	   GoBananas — jungle-commando modal skin.
	   Deep olive canvas, brass trim, banana-gold highlights: the same palette as
	   the reel housing (BoardFrame), the free-spin plaques and the bet bar
	   (game/uiTheme.ts), so Buy Bonus and every other modal read as one game.
	   Targets the shared component class names:
	   - .button (components-shared/Button.svelte)
	   - .rectangle (components-ui-html/BaseIcon.svelte)
	   - .pop-up-wrap (components-shared/Popup.svelte)
	   - .close-button (components-shared/Popup.svelte)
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
	:global(.pop-up-wrap th) {
		font-family: var(--gb-body-font) !important;
	}

	:global(.pop-up-wrap h1),
	:global(.pop-up-wrap h2),
	:global(.pop-up-wrap h3),
	:global(.pop-up-wrap h4) {
		font-family: var(--gb-display-font) !important;
		/* Titan One is single-weight — a requested bold would only be synthesised */
		font-weight: 400 !important;
		letter-spacing: 0.02em;
	}

	/* ── Bonus buy menu sizing (GoBananas only) ──────────────────────────────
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

	/* Button icon background (the rounded rectangle inside buttons) */
	:global(.rectangle) {
		background: linear-gradient(
			160deg,
			rgba(38, 52, 18, 0.95) 0%,
			rgba(18, 26, 8, 0.98) 45%,
			rgba(30, 42, 14, 0.95) 100%
		) !important;
		border: 1px solid rgba(216, 163, 52, 0.4) !important;
		border-radius: 10px !important;
		box-shadow:
			0 2px 10px rgba(0, 0, 0, 0.45),
			inset 0 1px 0 rgba(255, 243, 189, 0.07) !important;
		transition: all 0.2s ease !important;
	}

	:global(.button:hover .rectangle) {
		border-color: rgba(210, 74, 44, 0.7) !important;
		box-shadow:
			0 4px 18px rgba(216, 163, 52, 0.28),
			inset 0 1px 0 rgba(255, 243, 189, 0.12) !important;
	}

	:global(.button:active .rectangle) {
		border-color: rgba(255, 233, 138, 0.85) !important;
		box-shadow:
			0 1px 6px rgba(216, 163, 52, 0.35),
			inset 0 2px 4px rgba(0, 0, 0, 0.5) !important;
		transform: scale(0.97);
	}

	/* Close button (×) */
	:global(.close-button) {
		color: rgba(210, 74, 44, 0.85) !important;
		transition: color 0.2s ease, text-shadow 0.2s ease !important;
	}

	:global(.close-button:hover) {
		color: #fff !important;
		text-shadow: 0 0 12px rgba(210, 74, 44, 0.85) !important;
	}

	/* Modal backdrop — deep jungle shade rather than the template's violet */
	:global(.blur-layer) {
		background-color: rgba(4, 12, 6, 0.72) !important;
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
		box-shadow: none !important;
		padding: 0 !important;
	}

	:global(.ui-popup-standard-content-wrap) {
		background: linear-gradient(
			180deg,
			rgba(26, 36, 12, 0.97) 0%,
			rgba(10, 18, 6, 0.98) 100%
		) !important;
		border: 1px solid rgba(216, 163, 52, 0.3) !important;
		border-radius: 14px !important;
		padding: 1.5rem !important;
		box-shadow:
			0 12px 40px rgba(0, 0, 0, 0.75),
			0 0 70px rgba(158, 196, 74, 0.07),
			inset 0 1px 0 rgba(255, 243, 189, 0.06) !important;
	}

	/* Buy Bonus cards (components-ui-html/BonusCard.svelte → .bonus-card-wrap):
	   the shared component paints a flat black panel, which read as unfinished
	   next to the rest of the game. Brass-edged olive plate instead. */
	:global(.bonus-card-wrap) {
		background: linear-gradient(
			165deg,
			rgba(34, 46, 16, 0.95) 0%,
			rgba(16, 24, 8, 0.97) 100%
		) !important;
		border: 1px solid rgba(216, 163, 52, 0.32) !important;
		border-radius: 12px !important;
		box-shadow:
			0 6px 18px rgba(0, 0, 0, 0.5),
			inset 0 1px 0 rgba(255, 243, 189, 0.06) !important;
		transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
	}

	:global(.bonus-card-wrap:hover) {
		border-color: rgba(210, 74, 44, 0.65) !important;
		box-shadow: 0 0 22px rgba(210, 74, 44, 0.18) !important;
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
		color: #c45240 !important;
		font-weight: 800 !important;
		letter-spacing: 0.04em !important;
	}

	:global(.bonus-card-wrap .price) {
		color: #fff7d6 !important;
		font-weight: 800 !important;
		text-shadow: 0 0 10px rgba(216, 163, 52, 0.45) !important;
	}

	:global(.bonus-card-wrap .description) {
		color: rgba(255, 247, 214, 0.72) !important;
	}

	/* Scrollbars */
	:global(::-webkit-scrollbar) {
		width: 5px;
	}
	:global(::-webkit-scrollbar-track) {
		background: rgba(8, 16, 4, 0.45);
		border-radius: 3px;
	}
	:global(::-webkit-scrollbar-thumb) {
		background: linear-gradient(180deg, rgba(216, 163, 52, 0.55), rgba(120, 88, 24, 0.5));
		border-radius: 3px;
	}
	:global(::-webkit-scrollbar-thumb:hover) {
		background: linear-gradient(180deg, rgba(210, 74, 44, 0.75), rgba(158, 196, 74, 0.6));
	}

	/* Toggle / checkbox / select inputs in modals */
	:global(.pop-up-wrap input),
	:global(.pop-up-wrap select) {
		background: rgba(24, 34, 10, 0.85) !important;
		border: 1px solid rgba(216, 163, 52, 0.3) !important;
		border-radius: 6px !important;
		color: #fff !important;
		transition: border-color 0.2s ease !important;
	}

	:global(.pop-up-wrap input:focus),
	:global(.pop-up-wrap select:focus) {
		border-color: rgba(210, 74, 44, 0.6) !important;
		outline: none !important;
		box-shadow: 0 0 8px rgba(216, 163, 52, 0.28) !important;
	}

	/* ══════════════════════════════════════════════════════
	   GoBananas — jungle-commando modal skin.
	   Deep olive canvas, brass trim, banana-gold highlights: the same palette as
	   the reel housing (BoardFrame), the free-spin plaques and the bet bar
	   (game/uiTheme.ts), so Buy Bonus and every other modal read as one game.
	   Targets the shared component class names:
	   - .button (components-shared/Button.svelte)
	   - .rectangle (components-ui-html/BaseIcon.svelte)
	   - .pop-up-wrap (components-shared/Popup.svelte)
	   - .close-button (components-shared/Popup.svelte)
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
	:global(.pop-up-wrap th) {
		font-family: var(--gb-body-font) !important;
	}

	:global(.pop-up-wrap h1),
	:global(.pop-up-wrap h2),
	:global(.pop-up-wrap h3),
	:global(.pop-up-wrap h4) {
		font-family: var(--gb-display-font) !important;
		/* Titan One is single-weight — a requested bold would only be synthesised */
		font-weight: 400 !important;
		letter-spacing: 0.02em;
	}

	/* ── Bonus buy menu sizing (GoBananas only) ──────────────────────────────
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

	/* Button icon background (the rounded rectangle inside buttons) */
	:global(.rectangle) {
		background: linear-gradient(
			160deg,
			rgba(38, 52, 18, 0.95) 0%,
			rgba(18, 26, 8, 0.98) 45%,
			rgba(30, 42, 14, 0.95) 100%
		) !important;
		border: 1px solid rgba(216, 163, 52, 0.4) !important;
		border-radius: 10px !important;
		box-shadow:
			0 2px 10px rgba(0, 0, 0, 0.45),
			inset 0 1px 0 rgba(255, 243, 189, 0.07) !important;
		transition: all 0.2s ease !important;
	}

	:global(.button:hover .rectangle) {
		border-color: rgba(210, 74, 44, 0.7) !important;
		box-shadow:
			0 4px 18px rgba(216, 163, 52, 0.28),
			inset 0 1px 0 rgba(255, 243, 189, 0.12) !important;
	}

	:global(.button:active .rectangle) {
		border-color: rgba(255, 233, 138, 0.85) !important;
		box-shadow:
			0 1px 6px rgba(216, 163, 52, 0.35),
			inset 0 2px 4px rgba(0, 0, 0, 0.5) !important;
		transform: scale(0.97);
	}

	/* Close button (×) */
	:global(.close-button) {
		color: rgba(210, 74, 44, 0.85) !important;
		transition: color 0.2s ease, text-shadow 0.2s ease !important;
	}

	:global(.close-button:hover) {
		color: #fff !important;
		text-shadow: 0 0 12px rgba(210, 74, 44, 0.85) !important;
	}

	/* Modal backdrop — deep jungle shade rather than the template's violet */
	:global(.blur-layer) {
		background-color: rgba(4, 12, 6, 0.72) !important;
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
		box-shadow: none !important;
		padding: 0 !important;
	}

	:global(.ui-popup-standard-content-wrap) {
		background: linear-gradient(
			180deg,
			rgba(26, 36, 12, 0.97) 0%,
			rgba(10, 18, 6, 0.98) 100%
		) !important;
		border: 1px solid rgba(216, 163, 52, 0.3) !important;
		border-radius: 14px !important;
		padding: 1.5rem !important;
		box-shadow:
			0 12px 40px rgba(0, 0, 0, 0.75),
			0 0 70px rgba(158, 196, 74, 0.07),
			inset 0 1px 0 rgba(255, 243, 189, 0.06) !important;
	}

	/* Buy Bonus cards (components-ui-html/BonusCard.svelte → .bonus-card-wrap):
	   the shared component paints a flat black panel, which read as unfinished
	   next to the rest of the game. Brass-edged olive plate instead. */
	/* THE CARD'S FRAME LIVES HERE, not in the art.
	   The art used to draw its own brass rect, which `object-fit: cover` then
	   cropped down to a bar on the left and right with nothing across the top or
	   bottom — see the note in design/generate_mode_cards.mjs. A border on the
	   element is four-sided by construction whatever shape the card ends up.

	   2px rather than 1: it is now the only thing separating the card art from
	   the panel behind it, and both are dark. */
	:global(.bonus-card-wrap) {
		background: linear-gradient(
			165deg,
			rgba(34, 46, 16, 0.95) 0%,
			rgba(16, 24, 8, 0.97) 100%
		) !important;
		border: 2px solid rgba(216, 163, 52, 0.55) !important;
		border-radius: 12px !important;
		box-shadow:
			0 6px 18px rgba(0, 0, 0, 0.5),
			inset 0 1px 0 rgba(255, 243, 189, 0.06) !important;
		transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
	}

	:global(.bonus-card-wrap:hover) {
		border-color: rgba(210, 74, 44, 0.65) !important;
		box-shadow: 0 0 22px rgba(210, 74, 44, 0.18) !important;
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
		color: #c45240 !important;
		font-weight: 800 !important;
		letter-spacing: 0.04em !important;
	}

	:global(.bonus-card-wrap .price) {
		color: #fff7d6 !important;
		font-weight: 800 !important;
		text-shadow: 0 0 10px rgba(216, 163, 52, 0.45) !important;
	}

	:global(.bonus-card-wrap .description) {
		color: rgba(255, 247, 214, 0.72) !important;
	}

	/* Scrollbars */
	:global(::-webkit-scrollbar) {
		width: 5px;
	}
	:global(::-webkit-scrollbar-track) {
		background: rgba(8, 16, 4, 0.45);
		border-radius: 3px;
	}
	:global(::-webkit-scrollbar-thumb) {
		background: linear-gradient(180deg, rgba(216, 163, 52, 0.55), rgba(120, 88, 24, 0.5));
		border-radius: 3px;
	}
	:global(::-webkit-scrollbar-thumb:hover) {
		background: linear-gradient(180deg, rgba(210, 74, 44, 0.75), rgba(158, 196, 74, 0.6));
	}

	/* Toggle / checkbox / select inputs in modals */
	:global(.pop-up-wrap input),
	:global(.pop-up-wrap select) {
		background: rgba(24, 34, 10, 0.85) !important;
		border: 1px solid rgba(216, 163, 52, 0.3) !important;
		border-radius: 6px !important;
		color: #fff !important;
		transition: border-color 0.2s ease !important;
	}

	:global(.pop-up-wrap input:focus),
	:global(.pop-up-wrap select:focus) {
		border-color: rgba(210, 74, 44, 0.6) !important;
		outline: none !important;
		box-shadow: 0 0 8px rgba(216, 163, 52, 0.28) !important;
	}

	/* ══════════════════════════════════════════════════════
	   PLATFORM SKIN — the DOM half of it, in THIS GAME'S MINE PALETTE.

	   game/uiTheme.ts stamps the resolved skin on <html>, so these rules apply
	   only when it resolved to 'platform'. Everything above is untouched and is
	   byte-for-byte what the 'boomana' skin shows.

	   The platform skin arrived with Hacksaw's greys and green (#2a2a2a panels,
	   #4ace4a accents). Review asked for the Bonus Buy button and menu to be
	   "consistent with the game's overall style", and grey-and-green is not this
	   game's anything. So the SHAPES stay platform-plain - flat panels, square-ish
	   corners, no brass - and the COLOURS are the mine's, sampled off the shipped
	   art rather than chosen:

	     panel     #4a4846 -> #174a3b   b.png's slate, the rock under the dynamite
	     edge      #4e2e22 #4e2e22      l1.png's rough stone border
	     text      #f5e6be #e6dcc2      l1.png's pale stone, lit and mid
	     accent    #c45240 #c45240      the fuse's spark (the Buy Bonus hover)
	     buy CTA   #c45240 -> #8e2f1b   b.png's dynamite reds

	   Amber is the accent everywhere; dynamite red is spent on ONE thing, the buy
	   buttons on the cards, because that is the only place a press costs 100x+.
	   The confirm dialog's button is amber like Auto Spin's and the bet menu's:
	   .ui-modal-button-wrap is shared by all three, and a red there would put the
	   "you are spending" colour on a bet-size change.
	   ═════════════════════════════════════════════════════ */

	/* the shade behind a modal: mine-dark, not jungle shade */
	:global(html[data-ui-skin='platform'] .blur-layer) {
		background-color: rgba(8, 8, 10, 0.74) !important;
	}

	/* the panel: slate in a stone edge, lit along its top like every object here */
	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap) {
		/* flat print, like every other plate in the game: one green ink on a
		   hard ink rim with the red pass offset behind it (no gradient — review
		   lists "gradient fills" under low-quality assets) */
		background: #4a4846 !important;
		border: 3px solid #171c1a !important;
		border-radius: 12px !important;
		box-shadow: 6px 6px 0 #c45240 !important;
	}

	/* Every button plate in a modal: the Auto Spin round chips, the settings
	   toggles, the bet-menu amounts. Dark slate in a stone edge. */
	:global(html[data-ui-skin='platform'] .rectangle) {
		background: #171c1a !important;
		border: 1px solid #4e2e22 !important;
		border-radius: 6px !important;
		box-shadow: none !important;
		transition:
			border-color 0.14s ease,
			box-shadow 0.14s ease,
			transform 0.1s ease;
	}

	/* hover is the spark catching: amber edge and a little light */
	:global(html[data-ui-skin='platform'] .button:hover .rectangle) {
		border-color: #c45240 !important;
		box-shadow: 0 0 10px rgba(210, 74, 44, 0.35) !important;
	}

	:global(html[data-ui-skin='platform'] .button:active .rectangle) {
		border-color: #c45240 !important;
		box-shadow: none !important;
		transform: scale(0.97);
	}

	/* the primary action at the foot of Auto Spin, the bet menu and the buy
	   confirmation: amber, the game's accent - see the header for why not red */
	:global(html[data-ui-skin='platform'] .ui-modal-button-wrap .rectangle) {
		background: #c45240 !important;
		border: 2px solid #171c1a !important;
		box-shadow: 3px 3px 0 #171c1a !important;
	}

	:global(html[data-ui-skin='platform'] .ui-modal-button-wrap .button:hover .rectangle) {
		background: #e0603f !important;
		box-shadow: 3px 3px 0 #171c1a !important;
	}

	/* 12-29 (house-rules B18): the kitchen's own ring button with its drawn cross, not a system font's "x". Hover turns the
	   face mustard, like every ring on the bar. */
	:global(html[data-ui-skin='platform'] .close-button) {
		position: relative !important;
		box-sizing: border-box !important;
		width: 3rem !important;
		height: 3rem !important;
		margin: 0.5rem !important;
		padding: 0 !important;
		font-size: 0 !important;
		border: 0 !important;
		border-radius: 50% !important;
		background: var(--pp-ring) center / 108% no-repeat !important;
		transition: transform 0.1s ease !important;
	}

	:global(html[data-ui-skin='platform'] .close-button::before) {
		content: '';
		position: absolute;
		inset: 20%;
		background: var(--pp-close) center / contain no-repeat;
	}

	:global(html[data-ui-skin='platform'] .close-button:hover) {
		background-image: var(--pp-ring-hover) !important;
		text-shadow: none !important;
	}

	:global(html[data-ui-skin='platform'] .close-button:active) {
		transform: scale(0.94);
	}

	:global(html[data-ui-skin='platform'] .pop-up-wrap h1),
	:global(html[data-ui-skin='platform'] .pop-up-wrap h2),
	:global(html[data-ui-skin='platform'] .pop-up-wrap h3),
	:global(html[data-ui-skin='platform'] .pop-up-wrap h4) {
		color: #f5e6be !important;
	}

	:global(html[data-ui-skin='platform'] .pop-up-wrap input),
	:global(html[data-ui-skin='platform'] .pop-up-wrap select) {
		background: #171c1a !important;
		border: 1px solid #4e2e22 !important;
		border-radius: 6px !important;
	}

	:global(html[data-ui-skin='platform'] .pop-up-wrap input:focus),
	:global(html[data-ui-skin='platform'] .pop-up-wrap select:focus) {
		border-color: #c45240 !important;
		box-shadow: 0 0 8px rgba(210, 74, 44, 0.3) !important;
	}

	:global(html[data-ui-skin='platform'] ::-webkit-scrollbar-track) {
		background: #171c1a;
	}

	:global(html[data-ui-skin='platform'] ::-webkit-scrollbar-thumb) {
		background: #4e2e22;
	}

	:global(html[data-ui-skin='platform'] ::-webkit-scrollbar-thumb:hover) {
		background: #4e2e22;
	}

	/* ── THE BUY CARDS ─────────────────────────────────────────────────────────
	   Stone-edged, and ALIVE UNDER THE CURSOR, the same promise the Buy Bonus
	   button makes: the edge catches the spark's amber, a warm light comes up
	   inside it and the cover art brightens. Nothing moves, at rest or on hover -
	   see the clipping note below for why nothing may.

	   The cover art is part of this too. It was olive jungle canvas carried over
	   from gen-3, and no frame colour could fix that; design/generate_mode_cards.mjs
	   now paints the cards on the same mine slate as this panel. */
	/* NOTHING ON HOVER MAY LEAVE THE CARD'S BOX.
	   The row is BaseScrollable type="row", which carries the global .scrollX —
	   `overflow-x: auto` WITH `overflow-y: hidden`. So anything drawn above or
	   below a card is clipped: a first version lifted the card 4px on hover and
	   the top border was cut off by that clip, which looked like the gold frame
	   sliding away and vanishing. An outer glow is cut in half the same way.
	   The lift is gone and the glow is INSET, so the card lights up from within
	   its own edges and its geometry never moves. */
	:global(html[data-ui-skin='platform'] .bonus-card-wrap) {
		background: #171c1a !important;
		border: 2px solid #4e2e22 !important;
		border-radius: 10px !important;
		box-shadow: 0 4px 12px rgba(0, 0, 0, 0.45) !important;
		transition:
			box-shadow 0.16s ease,
			border-color 0.16s ease;
	}

	:global(html[data-ui-skin='platform'] .bonus-card-wrap:hover) {
		border-color: #c45240 !important;
		box-shadow:
			0 4px 12px rgba(0, 0, 0, 0.45),
			inset 0 0 0 1px rgba(210, 74, 44, 0.5),
			inset 0 0 20px rgba(210, 74, 44, 0.28) !important;
	}

	:global(html[data-ui-skin='platform'] .bonus-card-wrap .cover) {
		transition: filter 0.16s ease;
	}

	:global(html[data-ui-skin='platform'] .bonus-card-wrap:hover .cover) {
		filter: brightness(1.14) saturate(1.08);
	}

	:global(html[data-ui-skin='platform'] .bonus-card-wrap .title) {
		color: #f5e6be !important;
		text-shadow: 0 1px 2px rgba(0, 0, 0, 0.8) !important;
	}

	/* the price is the number the player is deciding on: the spark's amber */
	:global(html[data-ui-skin='platform'] .bonus-card-wrap .price) {
		color: #c45240 !important;
		font-weight: 700;
		text-shadow: 0 1px 2px rgba(0, 0, 0, 0.8) !important;
	}

	:global(html[data-ui-skin='platform'] .bonus-card-wrap .description) {
		color: #e6dcc2 !important;
	}

	/* The card's BUY button: dynamite red, the one place it is used. */
	:global(html[data-ui-skin='platform'] .bonus-card-wrap .rectangle) {
		background: #c45240 !important;
		border: 2px solid #171c1a !important;
		box-shadow: none !important;
	}

	:global(html[data-ui-skin='platform'] .bonus-card-wrap .button:hover .rectangle) {
		background: #e0603f !important;
		border-color: #171c1a !important;
		box-shadow: none !important;
	}

	/* A button that cannot be pressed (not enough balance) must not look lit. */
	:global(html[data-ui-skin='platform'] .bonus-card-wrap .button:disabled .rectangle),
	:global(html[data-ui-skin='platform'] .bonus-card-wrap .button[disabled] .rectangle) {
		background: #3a3434 !important;
		border-color: #4a4040 !important;
		box-shadow: none !important;
	}

	/* no fades, for players who have asked for less motion. There is no lift to
	   disable any more - see the clipping note above. */
	@media (prefers-reduced-motion: reduce) {
		:global(html[data-ui-skin='platform'] .bonus-card-wrap),
		:global(html[data-ui-skin='platform'] .bonus-card-wrap .cover),
		:global(html[data-ui-skin='platform'] .rectangle) {
			transition: none;
		}
	}

	/* ── THE SELECTED CHIP ────────────────────────────────────────────────────
	   This is a fix, not a restyle, and it applies to BOTH skins.

	   The Auto Spin panel marks the chosen round count three ways, and this file
	   was destroying two of them. AutoSpinsOptions passes BaseIcon a background
	   ('#4a4846' when selected, 'black' otherwise) and a border ('2px white
	   solid' / '2px black solid'); BaseIcon puts both on .rectangle through
	   custom properties. The .rectangle override above sets `background` and
	   `border` with !important, and an author !important declaration beats the
	   package's plain one — so every chip rendered the same plate with the same
	   brass edge, and the only thing left telling the player which one they had
	   picked was the gold colour of the number.

	   (The 2px white on '#4a4846' is the template's plum, so the chip was never
	   this game's colour in either skin. Restoring the package's own values would
	   put a purple chip in a jungle panel; the selected state is drawn in the
	   skin's own accent instead.)

	   :has() rather than a class on the button: OptionsGrid renders a plain
	   Button with no selected state of its own, and the only signal in the DOM is
	   the .selected class AutoSpinsOptions puts on the label inside it. */
	:global(.button:has(.selected) .rectangle) {
		border-color: #c45240 !important;
		background: linear-gradient(
			160deg,
			rgba(31, 92, 74, 0.95) 0%,
			rgba(23, 74, 59, 0.98) 100%
		) !important;
		box-shadow:
			0 0 14px rgba(210, 74, 44, 0.35),
			inset 0 1px 0 rgba(242, 232, 208, 0.14) !important;
	}

	:global(html[data-ui-skin='platform'] .button:has(.selected) .rectangle) {
		background: #171c1a !important;
		border: 2px solid #c45240 !important;
		box-shadow: 0 0 8px rgba(210, 74, 44, 0.3) !important;
	}

	/* the label inside the selected chip, in the spark's amber - the platform
	   skin's accent in this game, as green was in the one it was ported from */
	:global(html[data-ui-skin='platform'] .selected) {
		color: #c45240 !important;
		text-shadow: none !important;
	}

	/* ── THE SELECTED BET AMOUNT: LIT THE SAME AS THE AUTO SPIN CHIP ──────────
	   The bet menu's grid (BetMenuAmountGrid) marks its choice only through
	   BaseIcon's border prop - '2px white solid' when chosen, '2px black solid'
	   otherwise - and puts no .selected class on the label the way
	   AutoSpinsOptions does. So the :has(.selected) rules above never matched
	   it, the .rectangle override flattened its border like every other chip,
	   and a clicked stake looked exactly like the ones around it.

	   Matched here on the inline style BaseIcon writes rather than by adding the
	   class to the shared package: that package is shared by every game, and a
	   class there would change the bet menu of the ones already shipped. The
	   Auto Spin chip carries the same border when selected, so both panels land
	   on these same rules. */
	:global(.button:has(.rectangle[style*='2px white solid']) .rectangle) {
		border-color: #c45240 !important;
		background: linear-gradient(
			160deg,
			rgba(31, 92, 74, 0.95) 0%,
			rgba(23, 74, 59, 0.98) 100%
		) !important;
		box-shadow:
			0 0 14px rgba(210, 74, 44, 0.35),
			inset 0 1px 0 rgba(242, 232, 208, 0.14) !important;
	}

	:global(html[data-ui-skin='platform'] .button:has(.rectangle[style*='2px white solid']) .rectangle) {
		background: #171c1a !important;
		border: 2px solid #c45240 !important;
		box-shadow: 0 0 8px rgba(210, 74, 44, 0.3) !important;
	}

	:global(.button:has(.rectangle[style*='2px white solid']) span) {
		color: #ffd76a !important;
		font-weight: 700;
	}

	:global(html[data-ui-skin='platform'] .button:has(.rectangle[style*='2px white solid']) span) {
		color: #c45240 !important;
		text-shadow: none !important;
	}

	/* ══════════════════════════════════════════════════════
	   PICKLE PAPER for the SHARED panels (2026-11-19 self-check).

	   Settings, the insufficient-balance notice, the autoplay-stopped notice and
	   the error card are the shared components, and they were still the
	   platform's charcoal panel, white text and blue system sliders - the only
	   screens left that did not look like this game. They now wear the buy
	   confirmation's paper ticket: cream stock, ink edge, ink offset shadow,
	   dashed olive rules, red only on what you drag or press.

	   Scoped to .ui-popup-standard-content-wrap (BaseContent): in this game only
	   the shared modals use it, so the game's own paper screens (buy menu and
	   confirm, rules, pay table, bet list, replay card) are untouched. Comes last
	   so it wins over the platform block above at equal specificity.
	   ═════════════════════════════════════════════════════ */
	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap) {
		--paper: #fff0cf;
		--paper-2: #e8d4a2;
		--ink: #20231d;
		--olive: #31572c;
		--red: #c45240;
		background: var(--paper) !important;
		border: 6px solid var(--ink) !important;
		border-radius: 10px 14px 9px 16px !important;
		box-shadow: 10px 10px 0 var(--ink) !important;
		color: var(--ink) !important;
		padding: 18px 22px 20px !important;
		transform: rotate(-0.5deg);
	}

	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap *) {
		color: var(--ink);
	}

	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .ui-modal-title-wrap) {
		color: var(--olive) !important;
		font: 400 24px var(--gb-display-font, sans-serif) !important;
		letter-spacing: 2px;
		text-transform: uppercase;
		padding-bottom: 10px;
		margin-bottom: 12px;
		border-bottom: 2px dashed var(--olive);
	}

	/* the message box inside the notice: a dashed slip, not a white hairline */
	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .info-text) {
		border: 2px dashed var(--olive) !important;
		border-radius: 6px !important;
		background: rgba(232, 212, 162, 0.45);
		font: 700 15px/1.45 var(--gb-body-font, sans-serif) !important;
		/* 1px more on top: capitals sit high in the line box (centring audit) */
		padding: 17px 16px 15px !important;
		color: var(--ink) !important;
	}

	/* settings rows: Bungee caption, ink figures */
	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .col > span) {
		font: 400 14px var(--gb-display-font, sans-serif);
		letter-spacing: 1px;
		margin-bottom: 4px;
	}

	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .value span) {
		font: 400 20px 'Anton', 'OswaldCyr', sans-serif;
		font-variant-numeric: tabular-nums;
	}

	/* settings ON / OFF chip: the shared row gives it 15% of the panel - a 27px chip on a 390-wide phone, where "ON"
	   touched both edges and "OFF" (30px) could not fit (12-21 package shots; Tunnel Teller's 12-06 fix). Never narrower
	   than the chip with "OFF" in it; the slider gives way. Measured after: OFF sits 7-9px inside the chip at 390x844
	   and in the 360-high pop-out below. */
	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .row > .button-wrap) {
		min-width: 3.6rem;
		flex-shrink: 0;
	}
	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .row > .button-wrap .rectangle) {
		min-width: 3.4rem;
	}

	/* the ON / OFF chips: paper slips like the bet list's amounts */
	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .rectangle) {
		background: var(--paper-2) !important;
		border: 2px solid var(--ink) !important;
		border-radius: 8px !important;
		box-shadow: 3px 3px 0 var(--ink) !important;
	}

	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .button:hover .rectangle) {
		background: #f0b838 !important;
		border-color: var(--ink) !important;
		box-shadow: 3px 3px 0 var(--ink) !important;
	}

	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .base-button-content span) {
		color: var(--ink) !important;
		font: 400 15px var(--gb-display-font, sans-serif);
	}

	/* the primary button at the foot of a shared dialog (error retry, autoplay
	   message OK): the confirm ticket's olive slab */
	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .ui-modal-button-wrap .rectangle) {
		background: var(--olive) !important;
		border: 4px solid var(--ink) !important;
		box-shadow: 5px 5px 0 var(--ink) !important;
	}

	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .ui-modal-button-wrap .base-button-content span) {
		color: var(--paper) !important;
	}

	/* volume sliders: an ink-ruled paper groove, a red knob with an ink rim */
	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap input[type='range']) {
		-webkit-appearance: none;
		appearance: none;
		height: 12px;
		margin: auto 0;
		background: var(--paper-2) !important;
		border: 2px solid var(--ink) !important;
		border-radius: 8px !important;
		box-shadow: none !important;
		cursor: pointer;
	}

	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap input[type='range']::-webkit-slider-thumb) {
		-webkit-appearance: none;
		appearance: none;
		width: 24px;
		height: 24px;
		border-radius: 50%;
		background: var(--red);
		border: 3px solid var(--ink);
		box-shadow: 2px 2px 0 var(--ink);
	}

	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap input[type='range']::-moz-range-thumb) {
		width: 20px;
		height: 20px;
		border-radius: 50%;
		background: var(--red);
		border: 3px solid var(--ink);
	}

	:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap input[type='range']:focus-visible) {
		outline: 2px solid var(--red);
		outline-offset: 3px;
	}

	@media (max-height: 360px), (max-width: 420px) {
		:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap) {
			padding: 10px 14px 12px !important;
			border-width: 4px !important;
			box-shadow: 6px 6px 0 var(--ink) !important;
		}
		:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .ui-modal-title-wrap) {
			font-size: 17px !important;
			padding-bottom: 6px;
			margin-bottom: 6px;
		}
		:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .info-text) {
			font-size: 12px !important;
			padding: 9px 8px 8px !important;
		}
	}

	/* Pop-out S: the three volume rows must all show (the third was cut off) */
	@media (max-height: 360px) {
		:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .wrap) {
			gap: 4px !important;
		}
		:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .col > span) {
			font-size: 10px;
			margin-bottom: 1px;
		}
		:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .row > .button-wrap) {
			min-width: 40px;
		}
		:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .row > .button-wrap .rectangle) {
			min-width: 36px;
		}
		:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .button-wrap .rectangle) {
			width: 30px !important;
			height: 26px !important;
			box-shadow: 2px 2px 0 var(--ink) !important;
		}
		:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .base-button-content span) {
			font-size: 11px;
		}
		:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap .value span) {
			font-size: 15px;
		}
		:global(html[data-ui-skin='platform'] .ui-popup-standard-content-wrap input[type='range']::-webkit-slider-thumb) {
			width: 18px;
			height: 18px;
			border-width: 2px;
		}
	}
	/* ══ 12-09 PAINTED PANELS ════════════════════════════════════════════════════
	   Stone 「面板＋背景都改」: the panels were cream cards in a 6px ink rule over a near-black shade — a web form next
	   to the board. Every panel (buy menu, buy confirm, pay table, rules, the bet list and the shared settings /
	   auto spin / notices) now hangs in the reel housing itself, the same olive tin with purple hazard stripes, torn
	   tape and corner bolts (Sumo Monkey's panels hang in its housing; passed review 12-03), over the game dimmed
	   rather than blacked out. Border-image slices follow the housing's band on each side (the band is not the same
	   width all round), the edges repeat (round) so a long rules panel gets more stripes rather than stretched ones,
	   and the paper is clipped to the inside of the band. No box-shadow (the tin leans; a rectangular shadow would show
	   past its corners) and no filter (12-06: a filter on a scrolling panel crashed an iPhone 12). Each panel's own
	   paper, type and buttons are untouched. */
	:global(html .pop-up-wrap .menu),
	:global(html .pop-up-wrap .ticket),
	:global(html .pop-up-wrap .pt),
	:global(html .pop-up-wrap .wp-rules),
	:global(html .bet-layer .bet-panel),
	:global(html .pop-up-wrap .ui-popup-standard-content-wrap),
	:global(html[data-ui-skin='platform'] .pop-up-wrap .ui-popup-standard-content-wrap) {
		box-sizing: border-box !important;
		border-style: solid !important;
		border-color: transparent !important;
		border-width: 37px 40px 37px 42px !important;
		border-image: var(--pp-frame) 67 72 66 75 / 1 / 0 stretch !important; /* 12-29: `round` repeated the crooked drawn rails, each seam a step in the edge */
		border-radius: 0 !important;
		background-clip: padding-box !important;
		box-shadow: none !important;
		filter: none !important;
		transform: none !important;
	}
	/* the buy menu's empty wrapper stays undrawn (see "Content wrapper in modals" above) */
	:global(html .pop-up-wrap .ui-popup-standard-content-wrap:has(.bonuses-wrap)) {
		border-width: 0 !important;
		border-image: none !important;
	}
	/* the bet list is a small slip beside BET: a narrower band */
	:global(html .bet-layer .bet-panel) {
		border-width: 24px 26px 24px 27px !important;
	}
	@media (max-width: 520px), (max-height: 520px) {
		:global(html .pop-up-wrap .menu),
		:global(html .pop-up-wrap .ticket),
		:global(html .pop-up-wrap .pt),
		:global(html .pop-up-wrap .wp-rules),
		:global(html .pop-up-wrap .ui-popup-standard-content-wrap),
		:global(html[data-ui-skin='platform'] .pop-up-wrap .ui-popup-standard-content-wrap) {
			border-width: 24px 26px 24px 27px !important;
		}
		:global(html .bet-layer .bet-panel) {
			border-width: 17px 18px 17px 19px !important;
		}
		/* the buy menu fits a 452px-high page (Stake's inner frame) with both BUY buttons above the fold: the tin
		   takes the room its own padding gave up */
		:global(html .pop-up-wrap .menu) {
			padding: 6px 12px 8px !important;
		}
	}
	/* short screens (pop-out S, landscape phones): height-bound panels keep their room; the tin shrinks to a rim */
	@media (max-height: 420px) {
		:global(html .pop-up-wrap .menu),
		:global(html .pop-up-wrap .ticket),
		:global(html .pop-up-wrap .pt),
		:global(html .pop-up-wrap .wp-rules),
		:global(html .bet-layer .bet-panel),
		:global(html .pop-up-wrap .ui-popup-standard-content-wrap),
		:global(html[data-ui-skin='platform'] .pop-up-wrap .ui-popup-standard-content-wrap) {
			border-width: 10px 11px 10px 11px !important;
		}
	}
	/* the game stays in view behind a panel, dimmed, instead of a near-black sheet */
	:global(html .blur-layer),
	:global(html[data-ui-skin='platform'] .blur-layer) {
		background-color: rgba(24, 22, 36, 0.58) !important;
	}
</style>
