<script lang="ts">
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
	import { rulesLang } from '../../game/rulesCommon';
	import { stateUrlDerived } from 'state-shared';
	import { getSocialTerms } from '../../game/socialTerms';
	import { gameText, gameTextEn } from '../../game/i18nText';
	import { i18nDerived } from 'components-ui-pixi';
	import { ACTIVE_MODES, activeSummary, buySummary } from '../../game/betModeMeta';

	/**
	 * The feature menu, overriding the shared one (Zombie Siege; KO Arcade's one-page menu, 12-18 user:
	 * 一頁式、不要有滾輪上下). ONE page, never a scrollbar. Top: the active modes (type 'activate', kept on
	 * spin after spin) as slim switches; middle: the buys in one row of cards, cheapest first; bottom:
	 * balance and the bet stepper. When the window is too short the page is zoomed down to fit, down to
	 * ZOOM_FLOOR; a window smaller than that (phone, shrunken browser) scrolls instead.
	 */
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const T = $derived(getSocialTerms());
	const buyList = $derived(stateMetaDerived.betModeMetaList().filter((item) => item.type === 'buy'));
	const activeList = $derived(stateMetaDerived.betModeMetaList().filter((item) => item.type === 'activate'));

	const social = $derived(stateUrlDerived.social());
	const tx = (key: Parameters<typeof gameText>[0], v?: Record<string, string | number>) => (social ? gameTextEn(key, v) : gameText(key, v));
	const L = $derived({
		title: social ? T.featureMenuTitle : gameText('buyMenuTitle'),
		lede: social ? T.featureMenuLede : gameText('buyMenuLede', { n: buyList.length }),
		short: social ? T.insufficientForMode : gameText('buyShort'),
		activeHead: tx('activeHead'),
		activeLede: tx('activeLede'),
		on: tx('activeOn'),
	});
	const rtl = $derived(rulesLang() === 'ar' ? 'rtl' : undefined);

	const src = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';

	/** cheapest first */
	const entries = $derived([...buyList].sort((a, b) => a.costMultiplier - b.costMultiplier));
	const actives = $derived([...activeList].sort((a, b) => a.costMultiplier - b.costMultiplier));
	const balanceLabel = $derived(i18nDerived.balance());

	/** Per-mode art, keyed by the maths mode so it cannot drift from betModeMeta. */
	type TierArt = { icon: string; corner?: string; scene: string; crop: string; accent: string; symbol: boolean; summary: string; rank: number };
	// Zombie Siege: price-ordered buys; colour from the bar palette, the window shows the scene the buy opens
	const TIER_ART = $derived<Record<string, TierArt>>({
		BONUS: { icon: src('bbBuyIconFg'), scene: src('bbSceneFg'), crop: '6% 55%', accent: '#8be04a', symbol: false, summary: buySummary('BONUS'), rank: 1 },
		SUPER_BONUS: { icon: src('bbBuyIconSfg'), corner: src('bbBuyIconFg'), scene: src('bbSceneSfg'), crop: '92% 70%', accent: '#ff8a3a', symbol: false, summary: buySummary('SUPER_BONUS'), rank: 2 },
		MEGA_BONUS: { icon: src('bbBuyIconSfg'), corner: src('bbBuyIconSfg'), scene: src('bbSceneSfg'), crop: '50% 60%', accent: '#fca912', symbol: false, summary: buySummary('MEGA_BONUS'), rank: 3 },
	});
	/** the active modes' icons (placeholders until the art lands: Scatter flare, survivor) */
	const ACTIVE_ART: Record<string, { icons: string[]; accent: string }> = $derived({
		ALARM: { icons: [src('bbBuyIconFg')], accent: '#ff4a3a' },
		RESCUE: { icons: [src('bbBuyIconSfg'), src('bbBuyIconSfg')], accent: '#8be04a' },
	});
	const activeOf = (mode: string) => ACTIVE_MODES.find((a) => a.mode === mode);
	const isOn = (mode: string) => `${stateBet.activeBetModeKey ?? ''}`.toUpperCase() === mode;

	const costOf = (multiplier: number) => stateBet.betAmount * multiplier;
	const affordable = (multiplier: number) =>
		stateBet.betAmount > 0 && stateBet.balanceAmount >= costOf(multiplier);

	// One page, never a scrollbar: the content is measured at zoom 1 and zoomed down to the room there is.
	let root = $state<HTMLDivElement>();
	let fit = $state<HTMLDivElement>();
	let zoom = $state(1);
	let scroll = $state(false);
	const ZOOM_FLOOR = 0.8;
	const updateFit = () => {
		if (!root || !fit) return;
		const cs = getComputedStyle(root);
		const room = root.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
		const natural = fit.getBoundingClientRect().height / zoom;
		const want = natural > room ? Math.floor((room / natural) * 100) / 100 : 1;
		// 12-18 user: one page on a computer screen; only a small window may scroll. Zoom down to
		// ZOOM_FLOOR at most; past that the panel scrolls (scroll = true) instead of shrinking further.
		const next = Math.max(want, ZOOM_FLOOR);
		scroll = want < ZOOM_FLOOR;
		if (Math.abs(next - zoom) > 0.005) zoom = next;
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
	/** an active mode's switch: on goes through the shared confirm dialog, off is immediate */
	const toggle = (mode: string) => {
		if (isOn(mode)) {
			stateBet.activeBetModeKey = 'BASE';
			eventEmitter.broadcast({ type: 'soundPressGeneral' });
		} else choose(mode);
	};
</script>

{#if stateModal.modal?.name === 'buyBonus'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div
			class="hm-buy"
			use:popupGhost
			dir={rtl}
			bind:this={root}
			class:scroll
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

			<!-- the active modes: a strip of slim switches, kept on until switched off -->
			{#if actives.length}
				<div class="act-head"><b>{L.activeHead}</b><span>{L.activeLede}</span></div>
				<div class="actives" style:--n={actives.length}>
					{#each actives as betMode (betMode.mode)}
						{@const a = activeOf(betMode.mode)}
						{@const art = ACTIVE_ART[betMode.mode]}
						{@const on = isOn(betMode.mode)}
						{@const canBuy = affordable(betMode.costMultiplier)}
						<section class="act" class:on class:off={!canBuy && !on} style:--accent={art?.accent}>
							<span class="act-icons">
								{#each art?.icons ?? [] as icon, k (k)}<img src={icon} alt="" />{/each}
							</span>
							<span class="act-text">
								<span class="act-title"><b>{betMode.text.title}</b><i>{tx('activePerSpin', { times: betMode.costMultiplier })}</i></span>
								<span class="act-gives">{a ? activeSummary(a) : ''}</span>
								<span class="act-money">{numberToCurrencyString(costOf(betMode.costMultiplier))}</span>
							</span>
							<button
								type="button"
								class="act-go"
								class:on
								disabled={!canBuy && !on}
								aria-pressed={on}
								onclick={() => toggle(betMode.mode)}
							>
								{on ? L.on : betMode.text.button}
							</button>
						</section>
					{/each}
				</div>
			{/if}

			<div class="cards" style:--n={entries.length}>
				{#each entries as betMode, i (betMode.mode)}
					{@const art = TIER_ART[betMode.mode]}
					{@const cost = costOf(betMode.costMultiplier)}
					{@const canBuy = affordable(betMode.costMultiplier)}
					<section
						class="card"
						class:top={(art?.rank ?? 1) >= 2}
						class:gold={art?.rank === 3}
						class:off={!canBuy}
						style:--accent={art?.accent}
						style:animation-delay={`${i * 60}ms`}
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
					</section>
				{/each}
			</div>
			{#if entries.some((m) => !affordable(m.costMultiplier))}
				<p class="short">{L.short}</p>
			{/if}

			<footer>
				<div class="balance"><span>{balanceLabel}</span><b>{numberToCurrencyString(stateBet.balanceAmount)}</b></div>
				<div class="amount"><BetStepper /></div>
			</footer>
			</div>
		</div>
	</Popup>
{/if}

<style lang="scss">
	/* 12-18 一頁式（使用者：不要有滾輪上下）：上排兩個激活開關（細長條）、中排三張買入卡（100×～500×，
	   便宜在左）、底部餘額與押注。內容放不下時整頁 zoom 縮到剛好，永遠不出捲軸。
	   框仍是像素石框（英雄小隊的像素框，待換本款 UI），顏色只用 bar 色票，--accent 只用在倍數牌、窗框與開關。 */
	.hm-buy {
		/* above Popup's click-to-close layer; position: relative is load-bearing for z-index */
		position: relative;
		z-index: 100;
		width: min(97vw, 66rem);
		max-height: 94vh;
		overflow: hidden;

		/* only a small window: past the zoom floor the panel scrolls instead of shrinking */
		&.scroll {
			overflow-y: auto;
			overscroll-behavior: contain;
		}
		box-sizing: border-box;
		padding: 0.4rem 0.9rem 0.8rem;
		border: 24px solid transparent;
		border-image: var(--panel) 32 fill / 24px stretch;
		image-rendering: pixelated;
		color: var(--hs-ui-bone);
		font-family: var(--gb-body-font);
	}

	header {
		text-align: center;
		margin-bottom: 0.6rem;

		h2 {
			display: inline-block;
			margin: 0 0 0.3rem;
			padding: 0.1rem 1.2rem;
			font-family: var(--hs-type-title-font);
			font-weight: 700;
			font-size: 1.7rem;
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
			max-width: 40rem;
			font-size: 0.8rem;
			line-height: 1.3;
			color: var(--hs-ui-parchment);
		}
	}

	/* ── the active modes: slim switches ── */
	.act-head {
		display: flex;
		align-items: baseline;
		justify-content: center;
		gap: 0.6rem;
		flex-wrap: wrap;
		margin-bottom: 0.35rem;

		b {
			font-family: var(--hs-type-title-font);
			font-size: 0.95rem;
			letter-spacing: 0.08em;
			color: #8be04a;
			text-shadow: 2px 2px 0 var(--hs-ui-ink-deep);
		}
		span {
			font-size: 0.7rem;
			color: var(--hs-ui-parchment);
			opacity: 0.9;
		}
	}

	.actives {
		display: grid;
		grid-template-columns: repeat(var(--n), minmax(0, 1fr));
		gap: 0.5rem;
		margin-bottom: 1.6rem;
	}

	.act {
		--accent: #8be04a;
		display: grid;
		grid-template-columns: auto minmax(0, 1fr) auto;
		align-items: center;
		gap: 0.45rem;
		padding: 0.35rem 0.45rem;
		background: rgba(0, 0, 0, 0.5);
		box-shadow:
			inset 0 0 0 3px var(--hs-ui-ink-deep),
			inset 0 0 0 5px color-mix(in srgb, var(--accent) 55%, #000),
			0 3px 0 #000;
		transition: box-shadow 0.1s steps(2);

		&.on {
			background: color-mix(in srgb, var(--accent) 22%, rgba(0, 0, 0, 0.6));
			box-shadow:
				inset 0 0 0 3px var(--hs-ui-ink-deep),
				inset 0 0 0 5px var(--accent),
				0 0 10px color-mix(in srgb, var(--accent) 60%, transparent),
				0 3px 0 #000;
		}

		&.off {
			filter: grayscale(0.75) brightness(0.7);
		}
	}

	.act-icons {
		display: flex;
		width: 2.6rem;
		height: 2.6rem;
		align-items: center;
		justify-content: center;

		img {
			width: 2.3rem;
			height: 2.3rem;
			object-fit: contain;
			image-rendering: pixelated;
			filter: drop-shadow(0 2px 0 rgba(0, 0, 0, 0.7));
		}
		img + img {
			margin-left: -1.6rem;
			transform: translate(0.3rem, 0.3rem);
		}
	}

	.act-text {
		display: flex;
		flex-direction: column;
		min-width: 0;
		gap: 0.08rem;
	}

	.act-title {
		display: flex;
		align-items: baseline;
		gap: 0.4rem;
		flex-wrap: wrap;

		b {
			font-family: var(--hs-type-title-font);
			font-size: 0.85rem;
			letter-spacing: 0.05em;
			color: var(--hs-ui-gold-light);
			text-shadow: 2px 2px 0 var(--hs-ui-ink-deep);
		}
		i {
			font-style: normal;
			font-family: var(--hs-type-number-font);
			font-weight: 700;
			font-size: 0.72rem;
			padding: 0 0.3rem;
			color: var(--hs-ui-ink-deep);
			background: var(--accent);
		}
	}

	.act-gives {
		font-size: 0.64rem;
		line-height: 1.25;
		color: var(--hs-ui-parchment);
	}

	.act-money {
		font-family: var(--hs-type-number-font);
		font-weight: 700;
		font-size: 0.9rem;
		color: #fff;
		text-shadow: 2px 2px 0 var(--hs-ui-ink-deep);
	}

	.act-go {
		min-width: 5.2rem;
		padding: 0.15rem 0.3rem;
		border: 10px solid transparent;
		border-image: var(--btn) 32 fill / 10px stretch;
		image-rendering: pixelated;
		background: none;
		cursor: pointer;
		font-family: var(--hs-type-title-font);
		font-weight: 700;
		font-size: 0.78rem;
		letter-spacing: 0.06em;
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
		/* on: a lit neon switch; a tap switches it off */
		&.on {
			border-image: none;
			border: 0;
			padding: 0.55rem 0.5rem;
			background: var(--accent);
			box-shadow:
				inset 0 -3px 0 rgba(0, 0, 0, 0.3),
				inset 0 3px 0 rgba(255, 255, 255, 0.4),
				0 0 0 3px var(--hs-ui-ink-deep);
			animation: torch 1.4s steps(2) infinite;
		}
	}

	/* ── the buys: one row of cards ── */
	.cards {
		display: grid;
		grid-template-columns: repeat(var(--n), minmax(0, 12rem));
		justify-content: center;
		gap: 0.7rem;
	}

	.card {
		--accent: var(--hs-ui-gold);
		position: relative;
		display: flex;
		flex-direction: column;
		align-items: center;
		box-sizing: border-box;
		padding: 0.45rem 0.2rem 0.25rem;
		border: 16px solid transparent;
		border-image: var(--card) 32 fill / 16px stretch;
		animation: rise 0.36s steps(4) both;
		transition: transform 0.1s steps(2);

		&.top {
			border-image-source: var(--card-top);
			/* the dearer buys glow, two hard steps (no smooth pulse on pixel art) */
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
		top: -1.8rem;
		left: 50%;
		transform: translateX(-50%);
		z-index: 2;
		padding: 0.05rem 0.65rem 0.1rem;
		font-family: var(--hs-type-number-font);
		font-weight: 700;
		font-size: 1.15rem;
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
		font-size: 1.3rem;
	}

	.sign {
		width: 100%;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.25rem;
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

	/* ULTRA: the second glove sits on the left, mirrored, so the card reads as a pair */
	.card.gold .corner {
		right: auto;
		left: 8%;
		transform: scaleX(-1);
	}

	.title {
		margin-top: 0.1rem;
		font-family: var(--hs-type-title-font);
		font-weight: 700;
		font-size: clamp(0.72rem, 1.05vw, 0.95rem);
		line-height: 1.1;
		letter-spacing: 0.05em;
		text-align: center;
		color: var(--hs-ui-gold-light);
		text-shadow: 2px 2px 0 var(--hs-ui-ink-deep);
	}

	.title.long {
		font-size: clamp(0.62rem, 0.9vw, 0.8rem);
	}

	/* the price on a sunken dark plate: big and plain */
	.plate {
		width: 100%;
		box-sizing: border-box;
		padding: 0.25rem 0.2rem;
		background: rgba(0, 0, 0, 0.6);
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--hs-px-stone);
	}

	.money {
		display: block;
		font-family: var(--hs-type-number-font);
		font-weight: 700;
		font-size: clamp(1rem, 1.7vw, 1.45rem);
		line-height: 1.1;
		color: #fff;
		text-shadow: 2px 2px 0 var(--hs-ui-ink-deep);
	}

	.card.top .money {
		color: var(--hs-ui-gold-light);
	}

	.gives {
		margin: 0.35rem 0 0.45rem;
		padding: 0 0.15rem;
		font-size: 0.66rem;
		line-height: 1.28;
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
		padding: 0.15rem 0.3rem;
		border: 11px solid transparent;
		border-image: var(--btn) 32 fill / 11px stretch;
		image-rendering: pixelated;
		background: none;
		cursor: pointer;
		font-family: var(--hs-type-title-font);
		font-weight: 700;
		font-size: 0.95rem;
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
		margin: 0.45rem 0 0;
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
		margin-top: 0.8rem;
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

	/* narrow portrait: the switches stack, the buys go 3 + 2 */
	@media (max-width: 40rem) {
		.hm-buy {
			padding: 0.3rem 0.4rem 0.6rem;
			border-width: 15px;
			border-image-width: 15px;
		}
		header h2 {
			font-size: 1.3rem;
		}
		header .lede {
			font-size: 0.7rem;
		}
		.actives {
			grid-template-columns: minmax(0, 1fr);
			gap: 0.35rem;
			margin-bottom: 1.5rem;
		}
		.cards {
			display: flex;
			flex-wrap: wrap;
			justify-content: center;
			row-gap: 1.7rem;
			column-gap: 0.4rem;
		}
		.card {
			flex: 0 0 calc((100% - 0.8rem) / 3);
			border-width: 10px;
			border-image-width: 10px;
			padding: 0.35rem 0.05rem 0.2rem;
		}
		.cost-tag {
			top: -1.55rem;
			font-size: 0.9rem;
			padding: 0.05rem 0.45rem;
		}
		.card.top .cost-tag {
			font-size: 1rem;
		}
		.window {
			aspect-ratio: 3 / 2;
		}
		.money {
			font-size: 0.9rem;
		}
		.gives {
			font-size: 0.58rem;
		}
		.go {
			font-size: 0.76rem;
			border-width: 8px;
			border-image-width: 8px;
		}
	}

	/* short landscape windows (pop-out L 800x450 and below): flatter windows, the summaries under the button */
	@media (max-height: 34rem) and (min-aspect-ratio: 4/3) {
		.hm-buy {
			padding: 0.2rem 0.6rem 0.4rem;
			max-height: 97vh;
			border-width: 14px;
			border-image-width: 14px;
		}
		header {
			margin-bottom: 0.35rem;

			h2 {
				font-size: 1.15rem;
				margin-bottom: 0;
			}
			.lede {
				display: none;
			}
		}
		.actives {
			margin-bottom: 1.4rem;
		}
		.act-gives {
			display: none;
		}
		.window {
			aspect-ratio: 2 / 1;
		}
		.gives {
			display: none;
		}
		.go {
			margin-top: 0.25rem;
			font-size: 0.8rem;
			border-width: 8px;
			border-image-width: 8px;
		}
		footer {
			margin-top: 0.45rem;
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

	@media (prefers-reduced-motion: reduce) {
		.card,
		.card.top,
		.icon,
		.card:hover .icon,
		.act-go.on {
			animation: none;
		}
	}
</style>
