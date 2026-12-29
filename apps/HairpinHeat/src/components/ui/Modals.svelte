<script lang="ts">
	import { tick, type Snippet } from 'svelte';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import { boxOf, inkCentre, whenLaidOut } from '../../game/inkCentreHtml';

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
	import '../../game/htmlKit'; // the painted kit's --hh-* urls on :root (12-06)

	type Props = {
		version: Snippet;
	};

	const props: Props = $props();

	// The shared confirm dialog has no dir of its own; in Arabic its paragraph
	// (betModeMeta's localized dialog text) must lay out right to left.
	const rtl = stateUrlDerived.lang() === 'ar' ? 'rtl' : undefined;

	// Korean breaks lines between words, not between syllables (2026-11-24, 1123E
	// check: buy-card and rules lines split "1회전" into "1회 / 전"). html keeps
	// lang="en" for every language, so this is a class, scoped to ko only.
	$effect(() => {
		const root = document.documentElement;
		root.classList.toggle('hh-keep-all', stateUrlDerived.lang() === 'ko');
		return () => root.classList.remove('hh-keep-all');
	});

	// The shared confirm dialog's button label, ink-centred on the button
	// (game/inkCentreHtml.ts; self-check 2026-11-17 H12: German BESTÄTIGEN sat
	// 2 px high, its umlaut dots lifting the ink). Applied from here so the shared
	// component stays as it is.
	let confirmScope = $state<HTMLDivElement>();
	$effect(() => {
		if (stateModal.modal?.name !== 'buyBonusConfirm' || !confirmScope) return;
		const scope = confirmScope;
		let stop = () => {};
		void tick().then(() => {
			stop = whenLaidOut(() => {
				const pairs = [...scope.querySelectorAll<HTMLElement>('[data-test="confirm-button"] span')]
					.map((el) => ({ el, box: boxOf(el) }))
					.filter((p): p is { el: HTMLElement; box: HTMLElement } => !!p.box);
				inkCentre(pairs);
			});
		});
		return () => stop();
	});
</script>

<ModalError />
<InlineBetMenu />
<ModalBuyBonus />
<div class="dir-scope" dir={rtl} bind:this={confirmScope}><ModalBuyBonusConfirm /></div>
<ModalAutoSpin />
<ModalAutoSpinMessage />
<ModalMessage />
<ModalPayTable />
<ModalGameRules />
<ModalSettings />

<!-- version snippet retained for parity with the shared Modals API -->
<div style="display:none">{@render props.version()}</div>

<style lang="scss">
	/* carries dir only; takes no box, so the dialog positions as before */
	.dir-scope {
		display: contents;
	}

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

	/* ══════════════════════════════════════════════════════
	   Capo Nostra — modal skin.
	   Warm near-black canvas, gold trim: the same palette as
	   the reel housing (BoardFrame), the free-spin plaques and the bet bar
	   (game/uiTheme.ts), so Buy Bonus and every other modal read as one game.

	   EVERY COLOUR IN THIS FILE IS A --capo-* CUSTOM PROPERTY, and there are no
	   raw hex or rgb literals left except pure black shadows. They come from
	   game/palette.ts, which is ART_AUDIO_BRIEF.md §0's 色票 table and nothing else.

	   Why: this block was already "warm near-black and gold" and had been since
	   the reskin, and it was still wrong. The golds in it were GoBananas' banana
	   ramp — #ffd75e / #ffe98a / #a87a1e / #d8a334 — one step brighter and more
	   yellow than this game's #C9A227 / #E8D48B / #8A6D1F, close enough that
	   nobody looking at a screenshot would call it, and far enough that the
	   modals and the board were not the same gold. A palette that lives only in
	   a markdown table gets approximated by eye; one that lives in a module gets
	   imported.

	   ⚠ Do not add #C1272D, in any notation. §0 reserves the signal red for the
	   Tommy Gun wild so that red on screen means that mechanic. It is not in
	   game/palette.ts on purpose.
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
		color: var(--capo-wine) !important;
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

	/* Button icon background (the rounded rectangle inside buttons) */
	/* 12-06 (third review: Low quality assets): the painted option tile (hud_1206/option_tile.png), nine-sliced; no
	   gradient, CSS border or glow */
	:global(.rectangle) {
		background: none !important;
		border: solid transparent !important;
		border-width: var(--hh-opt-w) !important;
		border-image: var(--hh-opt) var(--hh-opt-cut) fill / var(--hh-opt-w) stretch !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		transition: transform 0.12s ease !important;
	}

	:global(.button:hover .rectangle) {
		transform: translateY(-2px);
	}

	:global(.button:active .rectangle) {
		transform: scale(0.97);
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
		border-image-source: var(--hh-opt-on) !important;
	}

	/* Chip labels: the number face, line-height 1 so the line box is the em box
	   and flex centring lands the figures in the middle. */
	:global(.base-button-content span) {
		font-family: var(--hm-number-font) !important;
		font-weight: 700;
		line-height: 1;
		color: var(--capo-ink);
	}

	/* the chosen option sits on the red tile: cream type */
	:global(.base-button-content span.selected) {
		color: var(--capo-bone) !important;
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
		border: 2px solid var(--capo-ink) !important;
		background: rgba(var(--capo-ink-rgb), 0.05);
	}

	/* The full-width action under a panel (START AUTOPLAY): the same wine plate,
	   edge and title-face caps as the Bet menu's CONFIRM. */
	/* the painted red pill (hud_1206/cta_btn.png; lit on hover) */
	:global(.ui-modal-button-wrap .rectangle) {
		border-width: var(--hh-btn-w) !important;
		border-image: var(--hh-btn) var(--hh-btn-cut) fill / var(--hh-btn-w) stretch !important;
	}

	:global(.ui-modal-button-wrap .button:hover .rectangle) {
		border-image-source: var(--hh-btn-lit) !important;
		transform: none;
	}

	:global(.ui-modal-button-wrap .base-button-content span) {
		font-family: var(--hm-title-font) !important;
		color: var(--capo-bone);
		letter-spacing: 0.16em;
		/* letter-spacing trails the last glyph too; the indent balances it. */
		text-indent: 0.16em;
	}

	/* Close button (×) — every panel's, from components-shared/Popup.svelte.
	   Popup draws it as the TEXT "×" at 3rem with line-height 0, so where the
	   cross lands depends on the glyph's ink inside whatever face loads: measured
	   3.9px below the button's centre. The glyph is hidden (font-size 0) and the
	   cross drawn as two bars about the centre instead, in the same gold ring as
	   the bet stepper's − and +, so it cannot sit off-centre in any font. */
	:global(.close-button) {
		position: relative !important;
		font-size: 0 !important;
		width: 2.75rem !important;
		height: 2.75rem !important;
		margin: 0.6rem !important;
		padding: 0 !important;
		border: 0 !important;
		border-radius: 50% !important;
		/* 12-06: the bar's painted round button with the drawn close icon (no CSS ring, gradient or glow) */
		background: var(--hh-disc) center / contain no-repeat !important;
		box-shadow: none !important;
		filter: drop-shadow(0 3px 0 rgba(var(--capo-ink-deep-rgb), 0.3));
		transition: transform 0.12s ease !important;
	}

	:global(.close-button::before) {
		content: '';
		position: absolute;
		inset: 24%;
		background: var(--hh-ic-close) center / contain no-repeat;
	}

	:global(.close-button::after) {
		content: none;
	}

	:global(.close-button:hover) {
		background-image: var(--hh-disc-lit) !important;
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
		box-shadow: none !important;
		padding: 0 !important;
	}

	/* 12-06 (third review: Low quality assets): every shared panel (Settings, Auto Spin, the buy confirm, messages) in
	   the painted popup frame, cream paper, the palette turned for it (cream type → ink, gold accents → racing blue) */
	:global(.ui-popup-standard-content-wrap) {
		--capo-bone: #1c1c22;
		--capo-bone-rgb: 28, 28, 34;
		--capo-gold: #24457d;
		--capo-gold-rgb: 36, 69, 125;
		--capo-gold-light: #24457d;
		--capo-gold-light-rgb: 36, 69, 125;
		background: none !important;
		border: solid transparent !important;
		border-width: var(--hh-frame-w) !important;
		border-image: var(--hh-frame) var(--hh-frame-cut) fill / var(--hh-frame-w) stretch !important;
		border-radius: 0 !important;
		padding: 0.6rem 1rem 1rem !important;
		/* 12-07 phone memory (house-rules G10): box-shadow, not a filter layer, under the panel */
		box-shadow: 0 8px 0 rgba(var(--capo-ink-deep-rgb), 0.35) !important;
		color: var(--capo-ink) !important;
	}

	/* 12-07: phones and short windows: the thinner frame, tiles and pill (htmlKit KIT_SCALE_S); at 0.3 the frame took
	   67 px of a 225 px pop-out S and the buy confirm lost its text under CONFIRM */
	@media (max-width: 500px), (max-height: 500px) {
		:global(.ui-popup-standard-content-wrap) {
			border-width: var(--hh-frame-w-s) !important;
			border-image-width: var(--hh-frame-w-s) !important;
			padding: 0.3rem 0.6rem 0.5rem !important;
		}
		:global(.rectangle) {
			border-width: var(--hh-opt-w-s) !important;
			border-image-width: var(--hh-opt-w-s) !important;
		}
		:global(.ui-modal-button-wrap .rectangle) {
			border-width: var(--hh-btn-w-s) !important;
			border-image-width: var(--hh-btn-w-s) !important;
		}
	}

	/* the turned palette's selected / button type stays cream on the red tiles */
	:global(.ui-popup-standard-content-wrap .base-button-content span.selected),
	:global(.ui-popup-standard-content-wrap .ui-modal-button-wrap .base-button-content span) {
		color: #f4ead2 !important;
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
		background: var(--capo-wine);
		border-radius: 3px;
	}
	:global(::-webkit-scrollbar-thumb:hover) {
		background: var(--capo-wine-deep);
	}

	/* Toggle / checkbox / select inputs in modals */
	:global(.pop-up-wrap input),
	:global(.pop-up-wrap select) {
		/* accent-color is what paints a range slider's filled track and thumb. It
		   was never set, so the Settings volume sliders rendered in the browser's
		   default blue — the one bright blue in a game with no blue in it. */
		accent-color: var(--capo-wine) !important;
		background: rgba(var(--capo-ink-rgb), 0.06) !important;
		border: 2px solid var(--capo-ink) !important;
		border-radius: 6px !important;
		color: var(--capo-ink) !important;
		transition: border-color 0.2s ease !important;
	}

	:global(.pop-up-wrap input:focus),
	:global(.pop-up-wrap select:focus) {
		border-color: var(--capo-wine) !important;
		outline: none !important;
		box-shadow: none !important;
	}
</style>
