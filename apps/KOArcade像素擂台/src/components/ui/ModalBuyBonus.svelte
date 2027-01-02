<script lang="ts">
	import { heroPick as koPick } from '../../game/heroPick.svelte';
	import { FIGHTER_ART, FIGHTER_OF_PICK } from '../../game/fightRules';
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
	import { gameText, gameTextEn } from '../../game/i18nText';
	import { heroPick } from '../../game/heroPick.svelte';
	import { i18nDerived } from 'components-ui-pixi';
	import { ACTIVE_MODES, activeSummary } from '../../game/betModeMeta';

	/**
	 * The feature menu, overriding the shared one. 12-18 (user: 一頁式、不要有滾輪上下): ONE page, never a
	 * scrollbar. Top: the three active modes (type 'activate', kept on spin after spin) as a strip of slim
	 * switches; middle: the five buys (30x .. 500x) in one row of cards, cheapest first (portrait: 3 + 2);
	 * bottom: balance and the bet stepper. A desktop window shows it all on one page (zoomed down a little
	 * when needed); only a small window scrolls. Frames stay the stepped
	 * pixel plates (build_ko_ui.py); colour comes from the bar palette and the scene art.
	 */
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	// Read at render time, like the other panels: social() reads the page URL.
	const T = $derived(getSocialTerms());
	const buyList = $derived(stateMetaDerived.betModeMetaList().filter((item) => item.type === 'buy'));
	const activeList = $derived(stateMetaDerived.betModeMetaList().filter((item) => item.type === 'activate'));

	// The menu's own copy: the player's language in real-money play
	// (game/i18nText.ts, 16 locales), socialTerms' vetted English in social play.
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

	// KO Arcade: each fighter's own colour (fightRules FIGHTER_COLOUR): master orange, wrestler pink, robot cyan
	const CLASS_ACCENT: Record<string, string> = { knight: '#fc8703', archer: '#f03d8a', mage: '#35f4f5' };
	/** cheapest first */
	const entries = $derived([...buyList].sort((a, b) => a.costMultiplier - b.costMultiplier));
	const actives = $derived([...activeList].sort((a, b) => a.costMultiplier - b.costMultiplier));
	const balanceLabel = $derived(i18nDerived.balance());

	/** Per-mode art, keyed by the maths mode so it cannot drift from betModeMeta. */
	type TierArt = { icon: string; corner?: string; scene: string; crop: string; accent: string; symbol: boolean; summary: string; rank: number };
	const G = $derived(gameRulesText(rulesLang(), T, stateUrlDerived.social()));
	// rulesText tiers: [0] SURVIVAL, [1] SUPER SURVIVAL, [2] SUPER MOVE spin, [3] ULTRA SURVIVAL
	const TIER_ART = $derived<Record<string, TierArt>>({
		SUPER_MOVE: { icon: src(FIGHTER_ART[FIGHTER_OF_PICK[koPick.hero]]), scene: src('bbSceneMg'), crop: '10% 65%', accent: CLASS_ACCENT[heroPick.hero] ?? '#fca912', symbol: true, summary: G.tiers[2], rank: 1 },
		BONUS: { icon: src('koBuyBell'), scene: src('bbSceneFg'), crop: '6% 55%', accent: '#35f4f5', symbol: false, summary: G.tiers[0], rank: 1 },
		SUPER_BONUS: { icon: src('bbBuyIconSfg'), corner: src('koBuyBell'), scene: src('bbSceneSfg'), crop: '92% 70%', accent: '#f965c5', symbol: false, summary: G.tiers[1], rank: 2 },
		// 12-18: the 500x buy, the fight from x8: the gold card
		ULTRA_BONUS: { icon: src('bbBuyIconSfg'), corner: src('bbBuyIconSfg'), scene: src('bbSceneSfg'), crop: '50% 60%', accent: '#fca912', symbol: false, summary: G.tiers[3], rank: 3 },
	});
	/** the active modes' icons: the ring bell (FIGHT FEVER), one glove, two gloves */
	const ACTIVE_ART: Record<string, { icons: string[]; accent: string }> = $derived({
		FIGHT_CHANCE: { icons: [src('koBuyBell')], accent: '#35f4f5' },
		SUPER_EVERY: { icons: [src('bbBuyIconFg')], accent: '#fc8703' },
		DOUBLE_SUPER: { icons: [src('bbBuyIconFg'), src('bbBuyIconFg')], accent: '#f965c5' },
	});
	const activeOf = (mode: string) => ACTIVE_MODES.find((a) => a.mode === mode);
	const isOn = (mode: string) => `${stateBet.activeBetModeKey ?? ''}`.toUpperCase() === mode;

	const costOf = (multiplier: number) => stateBet.betAmount * multiplier;
	const affordable = (multiplier: number) =>
		stateBet.betAmount > 0 && stateBet.balanceAmount >= costOf(multiplier);

	// 12-18 (user: 電腦螢幕要一頁式，小視窗才需要拖拉): on a desktop-sized window the whole menu fits on one
	// page (zoomed down a little when it runs just past the edge); a small window (pop-out, short phone
	// landscape) that would need more than FIT_MIN keeps its size and scrolls, with a cue at the bottom.
	const FIT_MIN = 0.72;
	let root = $state<HTMLDivElement>();
	let fit = $state<HTMLDivElement>();
	let zoom = $state(1);
	let more = $state(false);
	const updateMore = () => {
		if (!root) return;
		more = root.scrollHeight - root.clientHeight - root.scrollTop > 6;
	};
	const updateFit = () => {
		if (!root || !fit) return;
		const cs = getComputedStyle(root);
		const room = root.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
		const natural = fit.getBoundingClientRect().height / zoom;
		const want = natural > room ? room / natural : 1;
		// within FIT_MIN: zoom to fit (desktop); below it the window is small: full size, scroll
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

			<!-- 12-19 上機回饋 #5: every offer is an upright card — the three ACTIVE SPINS switches on the left (kept on
			     until switched off), the four buys on the right, one row on a desktop window -->
			<div class="groups">
				{#if actives.length}
					<div class="group">
						<div class="act-head"><b>{L.activeHead}</b><span>{L.activeLede}</span></div>
						<div class="cards" style:--n={actives.length}>
							{#each actives as betMode, i (betMode.mode)}
								{@const a = activeOf(betMode.mode)}
								{@const art = ACTIVE_ART[betMode.mode]}
								{@const on = isOn(betMode.mode)}
								{@const canBuy = affordable(betMode.costMultiplier)}
								<section class="card act-card" class:on class:off={!canBuy && !on} style:--accent={art?.accent} style:animation-delay={`${i * 60}ms`}>
									<span class="cost-tag">{tx('activePerSpin', { times: betMode.costMultiplier })}</span>
									<button type="button" class="sign" disabled={!canBuy && !on} aria-pressed={on} onclick={() => toggle(betMode.mode)} aria-label={betMode.text.title}>
										<span class="window" style:--scene={`url("${src('bbSceneMg')}")`} style:--crop={'12% 60%'}>
											<span class="badge" class:pair={(art?.icons.length ?? 0) > 1}>
												{#each art?.icons ?? [] as icon, k (k)}<img class="icon" src={icon} alt="" />{/each}
											</span>
										</span>
										<span class="title" class:long={betMode.text.title.length > 14}>{betMode.text.title}</span>
										<span class="plate"><b class="money">{numberToCurrencyString(costOf(betMode.costMultiplier))}</b></span>
									</button>
									<p class="gives">{a ? activeSummary(a) : ''}</p>
									<button type="button" class="go" class:lit={on} disabled={!canBuy && !on} aria-pressed={on} onclick={() => toggle(betMode.mode)}>
										{on ? L.on : betMode.text.button}
									</button>
								</section>
							{/each}
						</div>
					</div>
				{/if}

				<div class="group">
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
				</div>
			</div>
			{#if entries.some((m) => !affordable(m.costMultiplier))}
				<p class="short">{L.short}</p>
			{/if}

			<footer>
				<div class="balance"><span>{balanceLabel}</span><b>{numberToCurrencyString(stateBet.balanceAmount)}</b></div>
				<div class="amount"><BetStepper /></div>
			</footer>
			</div>
			<!-- small windows only: zero height in the flow, the cue hangs up from the visible bottom edge -->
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
	/* 12-18 一頁式（使用者：電腦螢幕要一頁式，小視窗才需要拖拉）：上排三個激活開關（細長條）、中排五張買入卡（30×～500×，
	   便宜在左；直式 3＋2）、底部餘額與押注。桌機放不下一點點就整頁 zoom 縮（0.72 以內）；更小的視窗維持原尺寸上下捲，底部有提示。
	   框仍是像素石框（design/build_ko_ui.py），顏色只用 bar 色票，--accent 只用在倍數牌、窗框與開關。 */
	.hm-buy {
		/* above Popup's click-to-close layer; position: relative is load-bearing for z-index */
		position: relative;
		z-index: 100;
		width: min(97vw, 80rem);
		max-height: 94vh;
		overflow-x: hidden;
		overflow-y: auto;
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
			color: var(--ko-neon-cyan);
			text-shadow: 2px 2px 0 var(--hs-ui-ink-deep);
		}
		span {
			font-size: 0.7rem;
			color: var(--hs-ui-parchment);
			opacity: 0.9;
		}
	}

	/* ── 12-19: the switches and the buys side by side, every one an upright card ── */
	.groups {
		display: flex;
		justify-content: center;
		align-items: flex-end;
		gap: 1.6rem;
	}
	.group {
		display: flex;
		flex-direction: column;
		align-items: stretch;
		min-width: 0;
	}
	.group .act-head {
		margin-bottom: 2.1rem;
	}
	.cards {
		display: grid;
		grid-template-columns: repeat(var(--n), minmax(0, 9.6rem));
		justify-content: center;
		gap: 0.6rem;
	}
	/* an active switch: a dashed neon rim, lit solid while it is on */
	.act-card .cost-tag {
		font-size: 0.82rem;
		padding: 0.12rem 0.5rem 0.14rem;
	}
	.act-card .badge {
		display: flex;
		align-items: center;
		justify-content: center;
	}
	.act-card .badge.pair .icon {
		width: 62%;
	}
	.act-card .badge.pair .icon + .icon {
		margin-left: -18%;
		transform: translateY(12%);
	}
	.act-card.on {
		border-image-source: var(--card-lit);
		box-shadow: 0 0 14px color-mix(in srgb, var(--accent) 70%, transparent);
	}
	.go.lit {
		border-image: none;
		border: 0;
		padding: 0.6rem 0.4rem;
		background: var(--accent);
		box-shadow:
			inset 0 -3px 0 rgba(0, 0, 0, 0.3),
			inset 0 3px 0 rgba(255, 255, 255, 0.4),
			0 0 0 3px var(--hs-ui-ink-deep);
		animation: torch 1.4s steps(2) infinite;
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

	/* the scroll cue (small windows only): pinned to the menu's bottom edge while there is more below */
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
		.groups {
			flex-direction: column;
			align-items: stretch;
			gap: 1.2rem;
		}
		.group .act-head {
			margin-bottom: 1.8rem;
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
		.group .act-head {
			margin-bottom: 1.8rem;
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
		.card:hover .icon,
		.go.lit {
			animation: none;
		}
	}
</style>
