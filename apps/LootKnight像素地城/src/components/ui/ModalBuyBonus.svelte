<script lang="ts">
	import PixelAnim from './PixelAnim.svelte';
	import { symbolAct } from '../../game/htmlActs';
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateMetaDerived, stateBet } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { stateBonus } from 'components-ui-html/src/stateBonus.svelte';
	import type { EmitterEventModal } from 'components-ui-html/src/types';

	import assets from '../../game/assets';
	import { popupGhost } from './popupGhost';
	import BetStepper from './BetStepper.svelte';
	import { gameRulesText } from '../../game/rulesText';
	import { rulesLang } from '../../game/rulesCommon';
	import { stateUrlDerived } from 'state-shared';
	import { getSocialTerms } from '../../game/socialTerms';
	import { gameText } from '../../game/i18nText';

	/**
	 * The feature-buy menu, overriding the shared one (Loot Knight 12-05: pixel stone frames,
	 * see the stylesheet header): one CARD per buy mode
	 * (STRAIGHT DASH, WHEEL TO WHEEL, GREEN FLAG, TITLE CHASE; titles from
	 * featureRules FEATURE_NAMES via betModeMeta, costs from config). Each card is
	 * the hanging sign hud/buy_plate.png (buy_plate_lit on
	 * hover / focus: the plate itself lights, never a white box): what the buy
	 * lands drawn on the sign's paper (the racing car / VS symbol for the two spin
	 * buys, buy_icon_fg / buy_icon_sfg for the free games), the title and the
	 * price on the paper (numbers on clean paper, never on the picture); the
	 * one-line summary (rulesText tiers) and the button under the sign.
	 */
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	// Read at render time, like the other panels: social() reads the page URL.
	const T = $derived(getSocialTerms());
	const buyList = $derived(
		stateMetaDerived.betModeMetaList().filter((item) => item.type === 'buy'),
	);

	// The menu's own copy: the player's language in real-money play
	// (game/i18nText.ts, 16 locales), socialTerms' vetted English in social play.
	const social = $derived(stateUrlDerived.social());
	const L = $derived({
		title: social ? T.featureMenuTitle : gameText('buyMenuTitle'),
		lede: social ? T.featureMenuLede : gameText('buyMenuLede', { n: buyList.length }),
		short: social ? T.insufficientForMode : gameText('buyShort'),
	});
	const rtl = $derived(rulesLang() === 'ar' ? 'rtl' : undefined);

	const src = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	// 12-12 polish: each card plays its feature's own drawings in a well lit in the feature's colour
	type Anim = { atlas?: string; names?: string[]; holds?: number[]; fps?: number; pauseMs?: number; flip?: boolean };

	/** Per-mode art, keyed by the maths mode so it cannot drift from betModeMeta. */
	type TierArt = { icon: string; symbol: boolean; summary: string; rank: number; accent: string; anim?: Anim };
	const G = $derived(gameRulesText(rulesLang(), T, stateUrlDerived.social()));
	// rulesText tiers: [0] GREEN FLAG, [1] TITLE CHASE, [2] STRAIGHT DASH buy, [3] WHEEL TO WHEEL buy
	const TIER_ART = $derived<Record<string, TierArt>>({
		BUY_CAR: { icon: src('hhCarRest'), symbol: true, summary: G.tiers[2], rank: 1, accent: '#d34242', anim: { atlas: src('hhCarDrive'), fps: 14, flip: true } },
		BUY_VS: { icon: src('bbVS'), symbol: true, summary: G.tiers[3], rank: 1, accent: '#9b5ad8', anim: { ...symbolAct('VS'), pauseMs: 900 } },
		BONUS: { icon: src('bbBuyIconFg'), symbol: false, summary: G.tiers[0], rank: 1, accent: '#ed713e' },
		SUPER_BONUS: { icon: src('bbBuyIconSfg'), symbol: false, summary: G.tiers[1], rank: 2, accent: '#ffce73' },
	});

	const costOf = (multiplier: number) => stateBet.betAmount * multiplier;
	const affordable = (multiplier: number) =>
		stateBet.betAmount > 0 && stateBet.balanceAmount >= costOf(multiplier);

	// A short window cannot show every card at once (pop-out S 400x225): the
	// cards then sit four in a row at a smaller size (styles below) and, when
	// the menu still runs past the bottom, a "scroll for more" cue with a
	// chevron stays at the bottom edge until the end is reached (self-check
	// 2026-11-14 [195]: only two of four cards were visible, with no cue).
	let root = $state<HTMLDivElement>();
	let more = $state(false);
	const updateMore = () => {
		if (!root) return;
		more = root.scrollHeight - root.clientHeight - root.scrollTop > 6;
	};
	$effect(() => {
		if (!root) return;
		const node = root;
		const ro = new ResizeObserver(updateMore);
		ro.observe(node);
		requestAnimationFrame(updateMore);
		return () => ro.disconnect();
	});

	// 12-18 使用者：「電腦螢幕的要一頁式，如果是小視窗才需要拖拉」. On a computer-sized window the menu never
	// scrolls: it is laid out at its natural size and the whole panel is scaled down to fit. Small windows (the
	// pop-outs, phones) keep the scroll and its cue above.
	const DESKTOP = { width: 1000, height: 560 };
	let fit = $state(1);
	let desktop = $state(false);
	const updateFit = () => {
		desktop = window.innerWidth >= DESKTOP.width && window.innerHeight >= DESKTOP.height;
		if (!root || !desktop) {
			fit = 1;
			return;
		}
		const w = root.offsetWidth;
		const h = root.offsetHeight;
		if (!w || !h) return;
		fit = Math.min(1, (window.innerWidth * 0.97) / w, (window.innerHeight * 0.95) / h);
	};
	$effect(() => {
		if (!root) return;
		const node = root;
		const ro = new ResizeObserver(() => {
			updateFit();
			updateMore();
		});
		ro.observe(node);
		window.addEventListener('resize', updateFit);
		requestAnimationFrame(updateFit);
		return () => {
			ro.disconnect();
			window.removeEventListener('resize', updateFit);
		};
	});

	const choose = (mode: string) => {
		stateBonus.selectedBetModeKey = mode;
		eventEmitter.broadcast({ type: 'buyBonusConfirm' });
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
</script>

{#if stateModal.modal?.name === 'buyBonus'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div
			class="hm-buy"
			use:popupGhost
			dir={rtl}
			bind:this={root}
			onscroll={updateMore}
			class:one-page={desktop}
			style:transform={desktop && fit < 1 ? `scale(${fit})` : undefined}
			style:--panel={`url("${src('lkFramePanel')}")`}
			style:--card={`url("${src('lkFrameCard')}")`}
			style:--card-top={`url("${src('lkFrameCardTop')}")`}
			style:--card-lit={`url("${src('lkFrameCardLit')}")`}
			style:--btn={`url("${src('lkBtnGold')}")`}
			style:--btn-lit={`url("${src('lkBtnGoldLit')}")`}
			style:--btn-stone={`url("${src('lkBtnStone')}")`}
			style:--btn-stone-lit={`url("${src('lkBtnStoneLit')}")`}
			style:--scene={`url("${src('bbSceneMg')}")`}
		>
			<header>
				<h2>{L.title}</h2>
				<p class="lede">{L.lede}</p>
				<div class="amount"><BetStepper /></div>
			</header>

			<div class="cards">
				{#each buyList as betMode (betMode.mode)}
					{@const art = TIER_ART[betMode.mode]}
					{@const cost = costOf(betMode.costMultiplier)}
					{@const canBuy = affordable(betMode.costMultiplier)}
					<section class="card" class:top={art?.rank === 2} class:off={!canBuy} style:--accent={art?.accent}>
						<div class="sign">
							<!-- what the buy lands, in a sunken well on the dungeon wall, lit in the feature's colour -->
							<span class="well">
								{#if art?.rank === 2}
									<!-- the top tier's crown, drawn (no words: every locale) -->
									<svg class="crown" viewBox="0 0 11 7" aria-hidden="true"><path d="M0 1h1v1h1v1h1v-2h1v-1h1v1h1v-1h1v1h1v2h1v-1h1v-1h1v6h-11z" /></svg>
								{/if}
								{#if art?.anim}
									<PixelAnim class="icon anim" {...art.anim} />
								{:else}
									<img class="icon" class:symbol={art?.symbol} src={art?.icon} alt="" />
								{/if}
							</span>
							<span class="title" class:long={betMode.text.title.length > 14}>{betMode.text.title}</span>
							<span class="mult">{betMode.costMultiplier}×</span>
						</div>
						<p class="gives" title={art?.summary}>{art?.summary}</p>
						<button type="button" class="go" disabled={!canBuy} onclick={() => choose(betMode.mode)}>
							<span>{betMode.text.button}</span>
							<strong class="pay-now">{numberToCurrencyString(cost)}</strong>
						</button>
						{#if !canBuy}
							<p class="short">{L.short}</p>
						{/if}
					</section>
				{/each}
			</div>
			<!-- zero height in the flow (it must not itself make the menu scroll);
			     the cue hangs up from the menu's visible bottom edge -->
			<div class="more" class:show={more} aria-hidden="true">
				<div class="cue">
					<span>{gameText('betScroll')}</span>
					<svg viewBox="-12 -8 24 16"><path d="M-9 -4 L0 4 L9 -4" /></svg>
				</div>
			</div>
		</div>
	</Popup>
{/if}

<style lang="scss">
	.go .pay-now { display: block; margin-block-start: 3px; font-size: 1.16em; }

	/* Loot Knight pixel menu (2026-12-05): one palette with the bar (slate, ink, torch
	   gold), every frame a stepped pixel plate drawn by design/build_loot_knight_art.py
	   (ui/*.png, 24 px at 4x: 32 px corners shown at 24 CSS px = 3 px per art pixel).
	   Colour comes from the card art; the recommended card only swaps its rim to gold. */
	.hm-buy {
		/* above Popup's click-to-close layer; position: relative is load-bearing for z-index */
		position: relative;
		z-index: 100;
		width: min(96vw, 66rem);
		max-height: 90vh;
		overflow-x: hidden;
		overflow-y: auto;
		box-sizing: border-box;
		padding: 0.6rem 1rem 1.1rem;
		border: 24px solid transparent;
		border-image: var(--panel) 32 fill / 24px stretch;
		image-rendering: pixelated;
		color: var(--capo-bone);
		font-family: var(--gb-body-font);
	}

	/* computer screens: one page, no scroll, scaled to fit by updateFit() */
	.hm-buy.one-page {
		max-height: none;
		overflow: hidden;
		transform-origin: center center;
		flex-shrink: 0;

		.more {
			display: none;
		}
	}

	header {
		text-align: center;
		margin-bottom: 0.9rem;

		h2 {
			font-family: var(--hm-title-font);
			font-weight: 700;
			font-size: 1.9rem;
			letter-spacing: 0.08em;
			margin: 0 0 0.35rem;
			color: var(--capo-gold-light);
			text-shadow: 3px 3px 0 var(--capo-ink-deep);
			display: flex;
			align-items: center;
			justify-content: center;
			gap: 0.8rem;

			/* stepped gold rules either side of the title */
			&::before,
			&::after {
				content: '';
				width: 3.5rem;
				height: 4px;
				background: linear-gradient(90deg, transparent 0 25%, var(--capo-gold) 25% 50%, transparent 50% 62%, var(--capo-gold) 62%);
				box-shadow: 2px 2px 0 var(--capo-ink-deep);
			}
			&::after {
				transform: scaleX(-1);
			}
		}

		.lede {
			margin: 0 auto 0.75rem;
			max-width: 36rem;
			font-size: 0.85rem;
			line-height: 1.35;
			color: var(--capo-parchment);
		}

		.amount {
			display: flex;
			justify-content: center;
		}
	}

	.cards {
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 14.5rem));
		justify-content: center;
		gap: 0.75rem;

		@media (max-width: 62rem) {
			grid-template-columns: repeat(2, minmax(0, 15rem));
		}
		@media (max-width: 30rem) {
			grid-template-columns: repeat(2, minmax(0, 1fr));
			gap: 0.45rem;
		}
	}

	.card {
		display: flex;
		flex-direction: column;
		align-items: center;
		box-sizing: border-box;
		padding: 0.15rem 0.2rem 0.3rem;
		border: 18px solid transparent;
		border-image: var(--card) 32 fill / 18px stretch;
		transition: transform 0.1s steps(2);

		&.top {
			border-image-source: var(--card-top);
		}

		&:hover:not(.off),
		&:focus-within:not(.off) {
			border-image-source: var(--card-lit);
			transform: translateY(-3px);
		}

		&.off {
			filter: grayscale(0.75) brightness(0.7);
		}
	}

	.sign {
		width: 100%;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.15rem;
		padding: 0;
		border: 0;
		background: none;
		color: inherit;
		cursor: pointer;

		&:disabled {
			cursor: not-allowed;
		}
	}

	/* the picture sits in a sunken ink well, one stepped pixel rim */
	.well {
		position: relative;
		width: 100%;
		aspect-ratio: 16 / 10;
		display: flex;
		align-items: center;
		justify-content: center;
		/* 12-12: a slice of the dungeon wall behind it, darkened, and a pool of the feature's colour under the drawing */
		background:
			radial-gradient(ellipse 55% 60% at 50% 70%, color-mix(in srgb, var(--accent) 45%, transparent) 0%, transparent 70%),
			linear-gradient(rgba(var(--capo-ink-deep-rgb), 0.62), rgba(var(--capo-ink-deep-rgb), 0.82)),
			var(--scene) 50% 40% / 260% auto,
			var(--capo-ink-deep);
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--lk-stone);
		clip-path: polygon(
			6px 0, calc(100% - 6px) 0, calc(100% - 6px) 3px, calc(100% - 3px) 3px, calc(100% - 3px) 6px, 100% 6px,
			100% calc(100% - 6px), calc(100% - 3px) calc(100% - 6px), calc(100% - 3px) calc(100% - 3px), calc(100% - 6px) calc(100% - 3px), calc(100% - 6px) 100%,
			6px 100%, 6px calc(100% - 3px), 3px calc(100% - 3px), 3px calc(100% - 6px), 0 calc(100% - 6px),
			0 6px, 3px 6px, 3px 3px, 6px 3px
		);
	}

	.well :global(.icon.anim) {
		height: 100%;
		width: auto;
		max-width: 100%;
		object-fit: contain;
	}

	.crown {
		position: absolute;
		top: 6px;
		right: 9px;
		width: 1.7rem;
		fill: var(--capo-gold-light);
		filter: drop-shadow(2px 2px 0 var(--capo-ink-deep));
		animation: bob 1.6s steps(2) infinite;
	}

	/* the feature's colour as a pixel rule across the card's top; the top tier breathes a gold glow */
	.card {
		position: relative;
	}
	.card::before {
		content: '';
		position: absolute;
		left: 14%;
		right: 14%;
		top: -10px;
		height: 4px;
		background: var(--accent);
		box-shadow: 0 3px 0 rgba(0, 0, 0, 0.45);
	}
	.card.top {
		animation: topGlow 2.4s steps(6) infinite;
	}
	@keyframes topGlow {
		0%, 100% { filter: drop-shadow(0 0 0 rgba(255, 206, 115, 0)); }
		50% { filter: drop-shadow(0 0 10px rgba(255, 206, 115, 0.45)); }
	}
	.card.top.off {
		animation: none;
	}
	@media (prefers-reduced-motion: reduce) {
		.card.top, .crown { animation: none; }
	}

	.icon {
		height: 82%;
		aspect-ratio: 1;
		object-fit: contain;
		image-rendering: pixelated;
		animation: bob 1.6s steps(2) infinite;
	}

	.title {
		margin-top: 0.35rem;
		font-family: var(--hm-title-font);
		font-weight: 700;
		font-size: clamp(0.72rem, 1vw, 0.95rem);
		line-height: 1.1;
		letter-spacing: 0.06em;
		text-align: center;
		color: var(--capo-parchment);
	}

	.title.long {
		font-size: clamp(0.62rem, 0.85vw, 0.8rem);
	}

	.mult {
		font-family: var(--hm-number-font);
		font-weight: 700;
		font-size: clamp(1.5rem, 2.6vw, 2.2rem);
		line-height: 1;
		color: var(--capo-gold-light);
		text-shadow: 3px 3px 0 var(--capo-ink-deep);
	}

	.card.top .mult {
		font-size: clamp(1.7rem, 3vw, 2.5rem);
	}

	.gives {
		margin: 0.45rem 0 0.55rem;
		padding: 0 0.2rem;
		font-size: 0.72rem;
		line-height: 1.32;
		min-height: 2.6em;
		/* takes the slack so every card's BUY button stands on one line */
		flex: 1 0 auto;
		/* 12-12: four lines at most, so all four cards fit a 720 px window without scrolling (full text on hover
		   and in the rules) */
		display: -webkit-box;
		-webkit-box-orient: vertical;
		-webkit-line-clamp: 4;
		line-clamp: 4;
		overflow: hidden;
		text-align: center;
		color: var(--capo-parchment);
		opacity: 0.9;
	}

	.go {
		width: 100%;
		box-sizing: border-box;
		padding: 0.15rem 0.3rem;
		border: 12px solid transparent;
		border-image: var(--btn) 32 fill / 12px stretch;
		image-rendering: pixelated;
		background: none;
		cursor: pointer;
		font-family: var(--hm-title-font);
		font-weight: 700;
		font-size: 1rem;
		letter-spacing: 0.08em;
		color: var(--capo-ink-deep);

		&:hover:not(:disabled),
		&:focus-visible {
			border-image-source: var(--btn-lit);
		}

		&:active:not(:disabled) {
			transform: translateY(2px);
		}

		&:disabled {
			cursor: not-allowed;
		}
	}

	.short {
		margin: 0.3rem 0 0;
		font-size: 0.68rem;
		text-align: center;
		color: var(--capo-gold-light);
	}

	/* the scroll cue: pinned to the menu's bottom edge while there is more below */
	.more {
		position: sticky;
		bottom: 0;
		height: 0;
		pointer-events: none;
		opacity: 0;
		transition: opacity 0.2s;

		&.show {
			opacity: 1;
		}
	}

	.cue {
		position: absolute;
		left: -1rem;
		right: -1rem;
		bottom: 0;
		padding: 1rem 0 0.25rem;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.1rem;
		background: linear-gradient(180deg, rgba(var(--lk-slate-rgb), 0), rgba(var(--lk-slate-rgb), 0.95) 55%);
		font-family: var(--hm-title-font);
		font-size: 0.7rem;
		letter-spacing: 0.08em;
		color: var(--capo-gold);

		svg {
			width: 1.4rem;
			height: 0.9rem;
			fill: none;
			stroke: var(--capo-gold);
			stroke-width: 3;
			stroke-linecap: square;
			stroke-linejoin: miter;
			animation: nudge 1.2s steps(2) infinite;
		}
	}

	@keyframes nudge {
		0%,
		100% {
			transform: translateY(0);
		}
		50% {
			transform: translateY(0.18rem);
		}
	}

	/* short landscape windows (pop-out L 800x450 and below): four cards in one row */
	@media (max-height: 34rem) and (min-aspect-ratio: 4/3) {
		.hm-buy {
			padding: 0.2rem 0.6rem 0.6rem;
			max-height: 96vh;
			border-width: 15px;
			border-image-width: 15px;
		}
		header {
			margin-bottom: 0.4rem;

			h2 {
				font-size: 1.3rem;
				margin-bottom: 0.15rem;
			}
			.lede {
				font-size: 0.72rem;
				margin-bottom: 0.35rem;
			}
		}
		.cards {
			grid-template-columns: repeat(4, minmax(0, 11rem));
			gap: 0.5rem;
		}
		.card {
			border-width: 12px;
			border-image-width: 12px;
		}
		.well {
			aspect-ratio: 2 / 1;
		}
		/* the button straight under its card head, so every BUY is on the first screen */
		.go {
			order: 1;
			margin-top: 0.3rem;
			font-size: 0.85rem;
			border-width: 9px;
			border-image-width: 9px;
		}
		.short {
			order: 2;
		}
		.gives {
			order: 3;
			font-size: 0.66rem;
			min-height: 0;
			margin: 0.3rem 0 0;
		}
	}

	/* pop-out S (400x225): the summaries give way (the confirm card carries the same text) */
	@media (max-height: 17rem) and (min-aspect-ratio: 4/3) {
		.hm-buy {
			padding: 0 0.3rem 0.2rem;
			border-width: 9px;
			border-image-width: 9px;
		}
		header {
			margin-bottom: 0.2rem;

			h2 {
				font-size: 0.95rem;
				margin: 0;
			}
			.lede {
				display: none;
			}
		}
		.cards {
			grid-template-columns: repeat(4, minmax(0, 5.9rem));
			gap: 0.4rem;
		}
		.card {
			border-width: 6px;
			border-image-width: 6px;
		}
		.gives {
			display: none;
		}
		.go {
			margin-top: 0.2rem;
			font-size: 0.66rem;
			border-width: 6px;
			border-image-width: 6px;
		}
		.title,
		.title.long {
			font-size: 0.5rem;
			letter-spacing: 0;
		}
		.mult,
		.card.top .mult {
			font-size: 0.95rem;
		}
	}

	@keyframes bob {
		0%,
		100% {
			transform: translateY(0);
		}
		50% {
			transform: translateY(-3px);
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.icon {
			animation: none;
		}
	}
</style>
