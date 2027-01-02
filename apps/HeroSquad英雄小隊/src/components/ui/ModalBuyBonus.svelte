<script lang="ts">
	import { heroBadgeKey } from '../../game/heroPick.svelte';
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
	import { heroPick } from '../../game/heroPick.svelte';
	import { i18nDerived } from 'components-ui-pixi';

	/**
	 * The feature-buy menu, overriding the shared one. 12-13 redesign after SprayMonkey's row of cards
	 * (cheapest first): a ×cost tab on each card's top edge, a window on the scene the buy opens (camp /
	 * crystal cave / dragon lair) with what it lands standing in it, the title, the price as the loudest
	 * thing, the one-line summary and the gold BUY button; balance and bet stepper underneath. Frames stay
	 * Loot Knight's stepped pixel plates; colour comes from the bar palette and the scene art.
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

	/** the picked hero's class light (SymbolWinAnim CLASS_LIGHT): the hero buy's tag and rim */
	const CLASS_ACCENT: Record<string, string> = { knight: '#f2c25a', mage: '#ff8a3a', archer: '#9cd84a' };
	/** cheapest first, like SprayMonkey's row */
	const entries = $derived([...buyList].sort((a, b) => a.costMultiplier - b.costMultiplier));
	const balanceLabel = $derived(i18nDerived.balance());

	/** Per-mode art, keyed by the maths mode so it cannot drift from betModeMeta. */
	type TierArt = { icon: string; corner?: string; scene: string; crop: string; accent: string; symbol: boolean; summary: string; rank: number };
	const G = $derived(gameRulesText(rulesLang(), T, stateUrlDerived.social()));
	// rulesText tiers: [0] GREEN FLAG, [1] TITLE CHASE, [2] STRAIGHT DASH buy, [3] WHEEL TO WHEEL buy
	const TIER_ART = $derived<Record<string, TierArt>>({
		// the picked hero's badge (heroPick.svelte.ts), as on the reels
		// 12-13 (照噴漆猴): each card opens a window on the scene the buy takes you to, the icon over it
		HERO_STRIKE: { icon: src(heroBadgeKey('hhCarRest')), scene: src('bbSceneMg'), crop: '10% 65%', accent: CLASS_ACCENT[heroPick.hero] ?? '#f2c25a', symbol: true, summary: G.tiers[2], rank: 1 },
		BONUS: { icon: src('bbBuyIconFg'), scene: src('bbSceneFg'), crop: '6% 55%', accent: '#7fd6e8', symbol: false, summary: G.tiers[0], rank: 1 },
		SUPER_BONUS: { icon: src('bbBuyIconSfg'), corner: src('bbBuyIconFg'), scene: src('bbSceneSfg'), crop: '92% 70%', accent: '#ff7a3a', symbol: false, summary: G.tiers[1], rank: 2 },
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
	let fit = $state<HTMLDivElement>();
	let more = $state(false);
	/**
	 * 12-13 (使用者：只差一點點就不要滾動軸，一個頁面顯示完): when the menu runs past the window by up to
	 * FIT_MIN (a fifth), the whole content is zoomed down to fit instead; only a window much shorter than
	 * that (pop-out S) still scrolls, with the cue below.
	 */
	const FIT_MIN = 0.8;
	let zoom = $state(1);
	const updateMore = () => {
		if (!root) return;
		more = root.scrollHeight - root.clientHeight - root.scrollTop > 6;
	};
	const updateFit = () => {
		if (!root || !fit) return;
		const cs = getComputedStyle(root);
		const room = root.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
		// the content's height at zoom 1 (layout scales with zoom; a little wider at a smaller zoom wraps no more)
		const natural = fit.getBoundingClientRect().height / zoom;
		const want = natural > room ? room / natural : 1;
		const next = want >= 1 ? 1 : want >= FIT_MIN ? Math.floor(want * 100) / 100 : 1;
		if (Math.abs(next - zoom) > 0.005) zoom = next;
		requestAnimationFrame(updateMore);
	};
	$effect(() => {
		if (!root || !fit) return;
		const ro = new ResizeObserver(updateFit);
		ro.observe(root);
		ro.observe(fit);
		requestAnimationFrame(updateFit);
		return () => ro.disconnect();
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
			style:--panel={`url("${src('lkFramePanel')}")`}
			style:--card={`url("${src('lkFrameCard')}")`}
			style:--card-top={`url("${src('lkFrameCardTop')}")`}
			style:--card-lit={`url("${src('lkFrameCardLit')}")`}
			style:--btn={`url("${src('lkBtnGold')}")`}
			style:--btn-lit={`url("${src('lkBtnGoldLit')}")`}
		>
			<div class="fit" bind:this={fit} style:zoom={zoom === 1 ? undefined : zoom}>
			<header>
				<h2>{L.title}</h2>
				<p class="lede">{L.lede}</p>
			</header>

			<div class="cards" style:--n={entries.length}>
				{#each entries as betMode, i (betMode.mode)}
					{@const art = TIER_ART[betMode.mode]}
					{@const cost = costOf(betMode.costMultiplier)}
					{@const canBuy = affordable(betMode.costMultiplier)}
					<section
						class="card"
						class:top={art?.rank === 2}
						class:off={!canBuy}
						style:--accent={art?.accent}
						style:animation-delay={`${i * 70}ms`}
					>
						<span class="cost-tag">{betMode.costMultiplier}×</span>
						<button
							type="button"
							class="sign"
							disabled={!canBuy}
							onclick={() => choose(betMode.mode)}
							aria-label={`${betMode.text.title} ${betMode.costMultiplier}x`}
						>
							<!-- a window on the scene this buy opens, the icon standing in it -->
							<span class="window" style:--scene={`url("${art?.scene}")`} style:--crop={art?.crop}>
								<span class="badge"><img class="icon" class:symbol={art?.symbol} src={art?.icon} alt="" /></span>
								{#if art?.corner}<img class="corner" src={art.corner} alt="" />{/if}
							</span>
							<span class="title" class:long={betMode.text.title.length > 14}>{betMode.text.title}</span>
							<!-- the price: the loudest thing on the card (memory: buy-menu-match-bar) -->
							<span class="plate"><b class="money">{numberToCurrencyString(cost)}</b></span>
						</button>
						<p class="gives">{art?.summary}</p>
						<button type="button" class="go" disabled={!canBuy} onclick={() => choose(betMode.mode)}>
							{betMode.text.button}
						</button>
						{#if !canBuy}
							<p class="short">{L.short}</p>
						{/if}
					</section>
				{/each}
			</div>

			<footer>
				<div class="balance"><span>{balanceLabel}</span><b>{numberToCurrencyString(stateBet.balanceAmount)}</b></div>
				<div class="amount"><BetStepper /></div>
			</footer>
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
	/* 12-13 改版（照噴漆猴的一排卡片）：依價格排一排、卡頂掛倍數牌、每張卡開一扇「場景窗」
	   （英雄＝營地、FREE GAME＝水晶洞、SUPER＝龍穴）圖示站在窗裡、深色價格牌最大最亮、
	   說明、金色按鈕；餘額與押注放底部置中。框仍是像素石框（design/build_loot_knight_art.py），
	   顏色只用 bar 色票，其餘交給插圖；--accent 只用在倍數牌與窗框（英雄卡＝所選職業色）。 */
	.hm-buy {
		/* above Popup's click-to-close layer; position: relative is load-bearing for z-index */
		position: relative;
		z-index: 100;
		width: min(96vw, 62rem);
		max-height: 92vh;
		overflow-x: hidden;
		overflow-y: auto;
		box-sizing: border-box;
		padding: 0.5rem 1rem 1rem;
		border: 24px solid transparent;
		border-image: var(--panel) 32 fill / 24px stretch;
		image-rendering: pixelated;
		color: var(--hs-ui-bone);
		font-family: var(--gb-body-font);
	}

	header {
		text-align: center;
		margin-bottom: 1.3rem;

		h2 {
			display: inline-block;
			margin: 0 0 0.4rem;
			padding: 0.15rem 1.2rem;
			font-family: var(--hs-type-title-font);
			font-weight: 700;
			font-size: 1.9rem;
			letter-spacing: 0.08em;
			color: var(--hs-ui-gold-light);
			text-shadow: 3px 3px 0 var(--hs-ui-ink-deep);
			background: var(--hs-ui-ink-deep);
			box-shadow:
				inset 0 0 0 3px var(--hs-ui-gold-dark),
				inset 0 0 0 6px var(--hs-ui-ink-deep),
				0 4px 0 #000;
		}

		.lede {
			margin: 0 auto;
			max-width: 36rem;
			font-size: 0.85rem;
			line-height: 1.35;
			color: var(--hs-ui-parchment);
		}
	}

	.cards {
		display: grid;
		grid-template-columns: repeat(var(--n), minmax(0, 17rem));
		justify-content: center;
		gap: 0.9rem;
		padding-top: 0.7rem;
	}

	.card {
		--accent: var(--hs-ui-gold);
		position: relative;
		display: flex;
		flex-direction: column;
		align-items: center;
		box-sizing: border-box;
		padding: 0.5rem 0.25rem 0.3rem;
		border: 18px solid transparent;
		border-image: var(--card) 32 fill / 18px stretch;
		animation: rise 0.36s steps(4) both;
		transition: transform 0.1s steps(2);

		&.top {
			border-image-source: var(--card-top);
			/* the dearest buy glows like a torch, two hard steps (no smooth pulse on pixel art) */
			animation:
				rise 0.36s steps(4) both,
				torch 1.4s steps(2) 0.5s infinite;
		}

		&:hover:not(.off),
		&:focus-within:not(.off) {
			border-image-source: var(--card-lit);
			transform: translateY(-4px);
		}

		&.off {
			filter: grayscale(0.75) brightness(0.7);
			animation: rise 0.36s steps(4) both;
		}
	}

	/* the price-multiplier tab hanging over the card's top edge */
	.cost-tag {
		position: absolute;
		top: -2rem;
		left: 50%;
		transform: translateX(-50%);
		z-index: 2;
		padding: 0.1rem 0.75rem 0.15rem;
		font-family: var(--hs-type-number-font);
		font-weight: 700;
		font-size: 1.25rem;
		line-height: 1.1;
		white-space: nowrap;
		color: var(--hs-ui-ink-deep);
		background: var(--accent);
		box-shadow:
			inset 0 -3px 0 rgba(0, 0, 0, 0.3),
			inset 0 3px 0 rgba(255, 255, 255, 0.35),
			0 0 0 3px var(--hs-ui-ink-deep),
			0 4px 0 3px #000;
	}

	.card.top .cost-tag {
		font-size: 1.45rem;
	}

	.sign {
		width: 100%;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.3rem;
		padding: 0;
		border: 0;
		background: none;
		color: inherit;
		cursor: pointer;

		&:disabled {
			cursor: not-allowed;
		}
	}

	/* the scene window: the plate the buy opens, cropped to its side band, with a stepped rim */
	.window {
		position: relative;
		width: 100%;
		aspect-ratio: 4 / 3;
		display: flex;
		align-items: center;
		justify-content: center;
		background:
			radial-gradient(ellipse at 50% 58%, transparent 30%, rgba(var(--hs-ui-ink-deep-rgb), 0.75) 100%),
			var(--scene) var(--crop) / 260% auto no-repeat,
			var(--hs-ui-ink-deep);
		image-rendering: pixelated;
		box-shadow:
			inset 0 0 0 3px var(--hs-ui-ink-deep),
			inset 0 0 0 6px color-mix(in srgb, var(--accent) 75%, #000),
			inset 0 0 0 9px rgba(0, 0, 0, 0.45);
		clip-path: polygon(
			6px 0, calc(100% - 6px) 0, calc(100% - 6px) 3px, calc(100% - 3px) 3px, calc(100% - 3px) 6px, 100% 6px,
			100% calc(100% - 6px), calc(100% - 3px) calc(100% - 6px), calc(100% - 3px) calc(100% - 3px), calc(100% - 6px) calc(100% - 3px), calc(100% - 6px) 100%,
			6px 100%, 6px calc(100% - 3px), 3px calc(100% - 3px), 3px calc(100% - 6px), 0 calc(100% - 6px),
			0 6px, 3px 6px, 3px 3px, 6px 3px
		);
	}

	/* the icon stands on a dark stepped plinth so it reads on any scene */
	.badge {
		display: grid;
		place-items: center;
		width: 58%;
		aspect-ratio: 1;
		background: radial-gradient(circle, rgba(var(--hs-ui-ink-deep-rgb), 0.7) 0 55%, transparent 72%);
	}

	.icon {
		width: 100%;
		height: 100%;
		object-fit: contain;
		image-rendering: pixelated;
		filter: drop-shadow(0 3px 0 rgba(0, 0, 0, 0.65));
		animation: bob 1.6s steps(2) infinite;
	}

	.card:hover:not(.off) .icon,
	.card:focus-within:not(.off) .icon {
		animation: hop 0.42s steps(3) 1, bob 1.6s steps(2) 0.42s infinite;
	}

	.corner {
		position: absolute;
		right: 8%;
		bottom: 8%;
		width: 26%;
		image-rendering: pixelated;
		filter: drop-shadow(0 2px 0 rgba(0, 0, 0, 0.7));
	}

	.title {
		margin-top: 0.15rem;
		font-family: var(--hs-type-title-font);
		font-weight: 700;
		font-size: clamp(0.8rem, 1.15vw, 1.05rem);
		line-height: 1.1;
		letter-spacing: 0.06em;
		text-align: center;
		color: var(--hs-ui-gold-light);
		text-shadow: 2px 2px 0 var(--hs-ui-ink-deep);
	}

	.title.long {
		font-size: clamp(0.68rem, 0.95vw, 0.88rem);
	}

	/* the price on a sunken dark plate: big and plain */
	.plate {
		width: 100%;
		box-sizing: border-box;
		padding: 0.3rem 0.2rem;
		background: rgba(0, 0, 0, 0.6);
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--hs-px-stone);
	}

	.money {
		display: block;
		font-family: var(--hs-type-number-font);
		font-weight: 700;
		font-size: clamp(1.1rem, 1.9vw, 1.6rem);
		line-height: 1.1;
		color: #fff;
		text-shadow: 2px 2px 0 var(--hs-ui-ink-deep);
	}

	.card.top .money {
		color: var(--hs-ui-gold-light);
	}

	.gives {
		margin: 0.45rem 0 0.55rem;
		padding: 0 0.2rem;
		font-size: 0.72rem;
		line-height: 1.32;
		min-height: 2.6em;
		/* takes the slack so every card's BUY button stands on one line */
		flex: 1 0 auto;
		text-align: center;
		color: var(--hs-ui-parchment);
		opacity: 0.92;
	}

	.go {
		width: 100%;
		box-sizing: border-box;
		padding: 0.2rem 0.3rem;
		border: 12px solid transparent;
		border-image: var(--btn) 32 fill / 12px stretch;
		image-rendering: pixelated;
		background: none;
		cursor: pointer;
		font-family: var(--hs-type-title-font);
		font-weight: 700;
		font-size: 1.1rem;
		letter-spacing: 0.08em;
		color: var(--hs-ui-ink-deep);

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
		color: var(--hs-ui-gold-light);
	}

	footer {
		display: flex;
		justify-content: center;
		align-items: center;
		gap: 1rem;
		flex-wrap: wrap;
		margin-top: 1.1rem;
	}

	.balance {
		display: flex;
		flex-direction: column;
		align-items: center;
		padding: 0.3rem 1.1rem;
		background: var(--hs-ui-ink-deep);
		box-shadow:
			inset 0 0 0 3px color-mix(in srgb, var(--hs-ui-gold) 60%, #000),
			0 3px 0 #000;

		span {
			font-size: 0.62rem;
			letter-spacing: 0.08em;
			opacity: 0.8;
		}
		b {
			font-family: var(--hs-type-number-font);
			font-size: 1.1rem;
			color: var(--hs-ui-bone);
		}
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
		background: linear-gradient(180deg, rgba(var(--hs-px-slate-rgb), 0), rgba(var(--hs-px-slate-rgb), 0.95) 55%);
		font-family: var(--hs-type-title-font);
		font-size: 0.7rem;
		letter-spacing: 0.08em;
		color: var(--hs-ui-gold);

		svg {
			width: 1.4rem;
			height: 0.9rem;
			fill: none;
			stroke: var(--hs-ui-gold);
			stroke-width: 3;
			stroke-linecap: square;
			stroke-linejoin: miter;
			animation: nudge 1.2s steps(2) infinite;
		}
	}

	/* narrow portrait: three slim cards, the summaries shorter */
	@media (max-width: 40rem) {
		.hm-buy {
			padding: 0.3rem 0.4rem 0.7rem;
			border-width: 15px;
			border-image-width: 15px;
		}
		header h2 {
			font-size: 1.35rem;
		}
		header .lede {
			font-size: 0.74rem;
		}
		.cards {
			grid-template-columns: repeat(var(--n), minmax(0, 1fr));
			gap: 0.4rem;
		}
		.card {
			border-width: 10px;
			border-image-width: 10px;
			padding: 0.35rem 0.05rem 0.2rem;
		}
		.cost-tag {
			top: -1.65rem;
			font-size: 0.95rem;
			padding: 0.05rem 0.45rem;
		}
		.card.top .cost-tag {
			font-size: 1.05rem;
		}
		.window {
			aspect-ratio: 1;
		}
		.money {
			font-size: 0.95rem;
		}
		.gives {
			font-size: 0.6rem;
		}
		.go {
			font-size: 0.8rem;
			border-width: 8px;
			border-image-width: 8px;
		}
	}

	/* short landscape windows (pop-out L 800x450 and below): one compact row */
	@media (max-height: 34rem) and (min-aspect-ratio: 4/3) {
		.hm-buy {
			padding: 0.2rem 0.6rem 0.5rem;
			max-height: 96vh;
			border-width: 15px;
			border-image-width: 15px;
		}
		header {
			margin-bottom: 1rem;

			h2 {
				font-size: 1.2rem;
				margin-bottom: 0.1rem;
			}
			.lede {
				font-size: 0.7rem;
			}
		}
		.cards {
			grid-template-columns: repeat(var(--n), minmax(0, 12rem));
			gap: 0.6rem;
		}
		.card {
			border-width: 12px;
			border-image-width: 12px;
		}
		.cost-tag {
			top: -1.6rem;
			font-size: 0.95rem;
		}
		.window {
			aspect-ratio: 2 / 1;
		}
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
			font-size: 0.64rem;
			min-height: 0;
			margin: 0.3rem 0 0;
		}
		footer {
			margin-top: 0.6rem;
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
			margin-bottom: 0.75rem;

			h2 {
				font-size: 0.85rem;
				margin: 0;
				padding: 0 0.6rem;
			}
			.lede {
				display: none;
			}
		}
		.cards {
			grid-template-columns: repeat(var(--n), minmax(0, 7.2rem));
			gap: 0.4rem;
		}
		.card {
			border-width: 6px;
			border-image-width: 6px;
			padding-top: 0.25rem;
		}
		.cost-tag {
			top: -1.1rem;
			font-size: 0.62rem;
			padding: 0 0.35rem;
		}
		.card.top .cost-tag {
			font-size: 0.7rem;
		}
		.window {
			aspect-ratio: 5 / 2;
		}
		.gives {
			display: none;
		}
		.go {
			margin-top: 0.15rem;
			font-size: 0.6rem;
			border-width: 6px;
			border-image-width: 6px;
		}
		.title,
		.title.long {
			font-size: 0.5rem;
			letter-spacing: 0;
		}
		.money {
			font-size: 0.62rem;
		}
		footer {
			margin-top: 0.3rem;
			gap: 0.4rem;
		}
		.balance {
			padding: 0.05rem 0.5rem;

			span {
				display: none;
			}
			b {
				font-size: 0.6rem;
			}
		}
	}

	@keyframes rise {
		from {
			opacity: 0;
			transform: translateY(18px);
		}
	}

	@keyframes torch {
		0%,
		100% {
			filter: drop-shadow(0 0 6px rgba(var(--hs-ui-gold-rgb), 0.45));
		}
		50% {
			filter: drop-shadow(0 0 12px rgba(var(--hs-ui-gold-rgb), 0.75));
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

	@keyframes hop {
		40% {
			transform: translateY(-9px) scale(1.06);
		}
		75% {
			transform: translateY(1px) scale(1.02, 0.96);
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

	@media (prefers-reduced-motion: reduce) {
		.card,
		.card.top,
		.icon,
		.card:hover .icon {
			animation: none;
		}
	}
</style>
