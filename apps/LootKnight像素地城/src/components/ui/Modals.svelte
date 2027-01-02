<script lang="ts">
	import type { Snippet } from 'svelte';
	import { stateModal, stateUrlDerived } from 'state-shared';

	// sets --pl-* (the interface's plates as border-images) on :root
	import '../../game/pixelFrames';

	// Reuse the shared modals for everything except the pay table, the game rules
	// and the feature-buy menu, which are overridden locally.
	//
	// The buy menu is the newest of the three. The shared one renders each mode as
	// a title, a description and a price — three text tiers in a list — and the
	// only free-text comment a sibling game's review left was "Bonus buy menu is
	// too simple". See ModalBuyBonus.svelte.
	// Local: the game's own connection / server error sentence and RELOAD, never
	// the raw error text the shared one prints (self-check 2026-11-14 [274]).
	import ModalError from './ModalError.svelte';

	import ModalBuyBonusConfirm from './ModalBuyBonusConfirm.svelte';
	import ModalAutoSpin from 'components-ui-html/src/components/ModalAutoSpin.svelte';
	import ModalAutoSpinMessage from 'components-ui-html/src/components/ModalAutoSpinMessage.svelte';

	import ModalBuyBonus from './ModalBuyBonus.svelte';
	// Bar v3 (2026-11-11): the stake list opens as a panel beside the BET box
	// (InlineBetMenu.svelte). The full-screen ModalBetMenu.svelte (local since
	// 2026-09-21) stays in the tree, unmounted, for the old bar.
	import InlineBetMenu from './InlineBetMenu.svelte';
	// the bar's other two panels, in the same shell (BarSheet.svelte)
	import AutoSheet from './AutoSheet.svelte';
	import MenuSheet from './MenuSheet.svelte';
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

	type Props = {
		version: Snippet;
	};

	const props: Props = $props();

	// Korean breaks lines between words, not between syllables (2026-11-24, 1123E
	// check: buy-card and rules lines split "1회전" into "1회 / 전"). html keeps
	// lang="en" for every language, so this is a class, scoped to ko only.
	$effect(() => {
		const root = document.documentElement;
		root.classList.toggle('hh-keep-all', stateUrlDerived.lang() === 'ko');
		return () => root.classList.remove('hh-keep-all');
	});
</script>

<ModalError />
<InlineBetMenu />
<AutoSheet />
<MenuSheet />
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
	:global(html.hh-keep-all) {
		word-break: keep-all;
		overflow-wrap: break-word;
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
		/* Cinzel, the same face as the Buy Bonus card, the tier titles and the
		   Pay Table / Game Rules headings. This was Titan One, which is Hot
		   Miami's rounded display face — it left the shared panels that have no
		   bespoke skin of their own (Settings, Auto Spin, the Bet menu) in a
		   different alphabet from every panel this game actually drew. */
		font-family: var(--hm-title-font, var(--gb-display-font)) !important;
		font-weight: 700 !important;
		letter-spacing: 0.06em;
	}

	/* Every panel title in the lettering accent, as the Bet menu's and the Buy
	   Bonus heading are — the shared panels' were left white. The indent
	   balances the letter-spacing that trails the last glyph. */
	:global(.pop-up-wrap .ui-modal-title-wrap) {
		color: var(--capo-gold) !important;
		text-indent: 0.06em;
	}

	/* Button icon background (the rounded rectangle inside buttons) */
	/* Button plates of the shared panels (Auto Spin chips, START): stepped stone (pixel UI) */
	:global(.rectangle) {
		background: var(--lk-slate) !important;
		border: 3px solid var(--capo-ink-deep) !important;
		border-radius: 0 !important;
		box-shadow:
			inset 3px 3px 0 var(--lk-edge),
			inset -3px -3px 0 var(--capo-ink-deep) !important;
		transition: none !important;
	}

	:global(.button:hover .rectangle) {
		border-color: var(--capo-gold-dark) !important;
		box-shadow:
			inset 3px 3px 0 var(--capo-gold-dark),
			inset -3px -3px 0 var(--capo-ink-deep) !important;
	}

	:global(.button:active .rectangle) {
		box-shadow:
			inset 3px 3px 0 var(--capo-ink-deep),
			inset -3px -3px 0 var(--lk-edge) !important;
		transform: translateY(2px);
	}

	/* ── Shared option grids: Auto Spin rounds, its loss / win limits ──────────
	   (The Bet menu no longer comes through here — see ModalBetMenu.svelte.)

	   These chips are BaseIcon rectangles that mark the chosen option with an
	   INLINE style: a white border, and on Auto Spin a purple (#5d2396) fill. The
	   .rectangle rule above beats inline styles with !important, which is the
	   only way to — and so it also erased the selection: every option looked
	   the same. The inline border is the one reliable signal left, so the
	   selected look is keyed off it. Attribute + class outranks the plain class
	   rule, !important against !important. */
	:global(.rectangle[style*='white solid']) {
		background: var(--capo-gold) !important;
		border: 3px solid var(--capo-ink-deep) !important;
		box-shadow:
			inset 3px 3px 0 var(--capo-gold-light),
			inset -3px -3px 0 var(--capo-gold-dark) !important;
	}

	/* Chip labels: the number face, line-height 1 so the line box is the em box
	   and flex centring lands the figures in the middle. */
	:global(.base-button-content span) {
		font-family: var(--hm-number-font) !important;
		font-weight: 700;
		line-height: 1;
		color: var(--capo-bone);
	}

	:global(.base-button-content span.selected) {
		color: var(--capo-ink-deep) !important;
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

	/* Auto Spin's ADVANCED box: an inline white 2px frame from the template. */
	:global(.pop-up-wrap [style*='2px solid white']) {
		border: 3px solid var(--lk-stone) !important;
		border-radius: 0 !important;
		background: rgba(var(--capo-ink-deep-rgb), 0.5);
	}

	/* The full-width action under a panel (START AUTOPLAY): the same wine plate,
	   edge and title-face caps as the Bet menu's CONFIRM. */
	:global(.ui-modal-button-wrap .rectangle) {
		background: var(--capo-gold) !important;
		border: 3px solid var(--capo-ink-deep) !important;
		box-shadow:
			inset 3px 3px 0 var(--capo-gold-light),
			inset -3px -3px 0 var(--capo-gold-dark) !important;
	}

	:global(.ui-modal-button-wrap .base-button-content span) {
		font-family: var(--hm-title-font) !important;
		color: var(--capo-ink-deep);
		letter-spacing: 0.16em;
		/* letter-spacing trails the last glyph too; the indent balances it. */
		text-indent: 0.16em;
	}

	/* Close button (×), every panel's (components-shared/Popup.svelte): a gold plate. The text is hidden and the cross is
	   drawn about the centre, so that it cannot sit off it in any face. */
	:global(.close-button) {
		position: relative !important;
		font-size: 0 !important;
		box-sizing: border-box !important;
		width: 48px !important;
		height: 48px !important;
		margin: 10px !important;
		padding: 0 !important;
		border: solid transparent !important;
		border-width: 18px 20px !important;
		border-image: var(--pl-stone) !important;
		image-rendering: pixelated;
		background: none !important;
	}
	:global(.close-button::before) {
		content: '';
		position: absolute;
		left: 50%;
		top: 50%;
		width: 4px;
		height: 4px;
		margin: -2px;
		background: var(--capo-gold-light);
		box-shadow: 4px 4px 0 var(--capo-gold-light), 8px 8px 0 var(--capo-gold-light), -4px -4px 0 var(--capo-gold-light), -8px -8px 0 var(--capo-gold-light), 4px -4px 0 var(--capo-gold-light), 8px -8px 0 var(--capo-gold-light), -4px 4px 0 var(--capo-gold-light), -8px 8px 0 var(--capo-gold-light);
	}
	:global(.close-button:hover) {
		border-image: var(--pl-stone-lit) !important;
	}

	/* behind a panel: the game itself, dimmed. It stays as sharp as it is, and so does the panel while it comes in. */
	:global(.blur-layer) {
		background-color: rgba(var(--capo-ink-deep-rgb), 0.7) !important;
		backdrop-filter: none !important;
		-webkit-backdrop-filter: none !important;
	}
	:global(.top-layer) {
		filter: none !important;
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
		box-sizing: border-box !important;
		background: none !important;
		border: 48px solid transparent !important;
		border-image: var(--pl-panel) !important;
		image-rendering: pixelated;
		border-radius: 0 !important;
		padding: 0 !important;
		box-shadow: none !important;
	}

	/* Scrollbars */
	:global(::-webkit-scrollbar) {
		width: 8px;
	}
	:global(::-webkit-scrollbar-track) {
		background: var(--capo-ink-deep);
	}
	:global(::-webkit-scrollbar-thumb) {
		background: var(--capo-gold);
	}
	:global(::-webkit-scrollbar-thumb:hover) {
		background: var(--capo-gold-light);
	}

	/* Toggle / checkbox / select inputs in modals */
	:global(.pop-up-wrap input),
	:global(.pop-up-wrap select) {
		/* accent-color is what paints a range slider's filled track and thumb. It
		   was never set, so the Settings volume sliders rendered in the browser's
		   default blue — the one bright blue in a game with no blue in it. */
		accent-color: var(--capo-gold) !important;
		background: var(--capo-ink-deep) !important;
		border: 3px solid var(--lk-stone) !important;
		border-radius: 0 !important;
		color: var(--capo-bone) !important;
		transition: border-color 0.2s ease !important;
	}

	:global(.pop-up-wrap input:focus),
	:global(.pop-up-wrap select:focus) {
		border-color: var(--capo-gold) !important;
		outline: none !important;
		box-shadow: none !important;
	}
</style>
