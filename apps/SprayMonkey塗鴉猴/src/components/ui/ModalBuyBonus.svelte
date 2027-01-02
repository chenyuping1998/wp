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
	import { gameRulesText } from '../../game/rulesText';
	import { commonText, numberIn, rulesLang } from '../../game/rulesCommon';
	import { stateUrlDerived } from 'state-shared';
	import { getSocialTerms } from '../../game/socialTerms';
	import { gameText, gameTextEn } from '../../game/i18nText';
	import { FEATURE_RULES } from '../../game/featureRules';
	import { ACTIVE_MODES, activeSummary } from '../../game/betModeMeta';
	import { i18nDerived } from 'components-ui-pixi';

	/**
	 * The feature-buy menu, overriding the shared one: one CARD per buy mode
	 * (FREE GAME 100×, SUPER FREE GAME 250×) — the feature scene behind it, the
	 * Scatter count that opens it and the WILD card it plays for drawn rather
	 * than described, and the price. The card wears the parchment frame
	 * (waPanel) over a sepia field; colours come from game/palette.ts.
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

	/** Per-tier art, keyed by the maths mode so it cannot drift from betModeMeta. */
	const G = $derived(gameRulesText(rulesLang(), T, stateUrlDerived.social()));
	const TIER_ART = $derived<Record<string, { backdrop: string; crop: string; accent: string; glow: string; lights: number; givesLabel: string; scatters: number; rank: number }>>({
		BONUS: { backdrop: new URL('../../../assets/sprites/wildAlchemyScene/fg/00_base.jpg', import.meta.url).href, crop: '50% 0%', accent: '#c8973a', glow: 'rgba(200,151,58,.55)', lights: 1, givesLabel: G.tiers[0], scatters: FEATURE_RULES.triggerCells, rank: 1 },
		SUPER_BONUS: { backdrop: src('waWinSuperBg'), crop: '50% 45%', accent: '#ead2a0', glow: 'rgba(63,138,110,.6)', lights: 2, givesLabel: G.tiers[1], scatters: 0, rank: 2 },
	});

	// each mode's own maximum win on its card (2026-12-22, user: must be clearly marked)
	const maxLabel = $derived(commonText(rulesLang(), T, social).modesHead[3]);

	const costOf = (multiplier: number) => stateBet.betAmount * multiplier;
	const affordable = (multiplier: number) =>
		stateBet.betAmount > 0 && stateBet.balanceAmount >= costOf(multiplier);

	// 2026-11-30 (user): the four active modes, under the two buys. Each is switched on here and
	// stays on (type 'activate'; the shared confirm dialog sets it, the bar's tile switches it off).
	const activeList = $derived(stateMetaDerived.betModeMetaList().filter((item) => item.type === 'activate'));
	const activeOf = (mode: string) => ACTIVE_MODES.find((a) => a.mode === mode);
	const isOn = (mode: string) => `${stateBet.activeBetModeKey ?? ''}`.toUpperCase() === mode;

	// 12-11（照 Benthic Bounty）：買入與啟用放在同一排、依價格由低到高，一眼看完不用捲動。
	type Entry = { meta: (typeof buyList)[number]; kind: 'buy' | 'active' };
	const entries = $derived<Entry[]>(
		[
			...buyList.map((meta) => ({ meta, kind: 'buy' as const })),
			...activeList.map((meta) => ({ meta, kind: 'active' as const })),
		].sort((a, b) => a.meta.costMultiplier - b.meta.costMultiplier),
	);
	const legend = (k: 'legendOnce' | 'legendStays') => (social ? gameTextEn(k) : gameText(k));
	const buyWord = $derived(buyList[0]?.text.button ?? 'BUY');
	const activeWord = $derived(activeList[0]?.text.button ?? 'ACTIVATE');
	const balanceLabel = $derived(i18nDerived.balance());

	const choose = (mode: string) => {
		stateBonus.selectedBetModeKey = mode;
		eventEmitter.broadcast({ type: 'buyBonusConfirm' });
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
</script>

{#if stateModal.modal?.name === 'buyBonus'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="hm-buy" use:popupGhost dir={rtl}>
			<header>
				<h2>{L.title}</h2>
				<ul class="legend">
					{#if buyList.length}<li><span class="pill buy">{buyWord}</span>{legend('legendOnce')}</li>{/if}
					{#if activeList.length}<li><span class="pill act">{activeWord}</span>{legend('legendStays')}</li>{/if}
				</ul>
			</header>

			<div class="row" style:--n={entries.length}>
				{#each entries as entry, i (entry.meta.mode)}
					{@const betMode = entry.meta}
					{@const kind = entry.kind}
					{@const art = TIER_ART[betMode.mode]}
					{@const a = activeOf(betMode.mode)}
					{@const cost = costOf(betMode.costMultiplier)}
					{@const canBuy = affordable(betMode.costMultiplier)}
					{@const on = kind === 'active' && isOn(betMode.mode)}
					<section class="card {kind}" class:top={art?.rank === 2} class:gold={a?.pays} class:on style:animation-delay={`${i * 45}ms`}>
						<span class="cost-tag">×{betMode.costMultiplier}</span>
						<div class="roundel">
							{#if kind === 'buy'}
								<img src={src(art?.rank === 2 ? 'hmW' : 'hmS')} alt="" />
								{#if art?.rank === 2}<img class="corner" src={src('hmS')} alt="" />{/if}
							{:else}
								<img class:big={a?.big} src={src('hmW')} alt="" />
								{#if a?.big}<span class="tag">2×2+</span>{/if}
								{#if a?.pays}<span class="tag pays">WINS</span>{/if}
							{/if}
						</div>
						<h3>{betMode.text.title}</h3>
						<div class="plate">
							<b>{numberToCurrencyString(cost)}</b>
						</div>
						<p class="desc">{kind === 'buy' ? art?.givesLabel : a ? activeSummary(a) : ''}</p>
						<p class="max">{maxLabel} <b>{numberIn(rulesLang(), betMode.maxWin ?? 0)}×</b></p>
						<button type="button" disabled={!canBuy || on} onclick={() => choose(betMode.mode)}>
							{on ? (social ? gameTextEn('activeOn') : gameText('activeOn')) : betMode.text.button}
						</button>
						{#if !canBuy}<p class="short">{L.short}</p>{/if}
					</section>
				{/each}
			</div>

			<footer>
				<div class="balance"><span>{balanceLabel}</span><b>{numberToCurrencyString(stateBet.balanceAmount)}</b></div>
				<div class="amount"><BetStepper /></div>
			</footer>
		</div>
	</Popup>
{/if}

<!-- 12-11：照博物館的一排卡片版型（Benthic 式）；噴漆猴的常駐模式維持原本的青色 -->
<style lang="scss">
	/* 12-11 改版（Benthic Bounty 式）：一排同尺寸的直式卡、頂端價格標籤、圓形圖章、深色價格牌、
	   兩三行說明、底部按鈕（買入＝金、啟用＝綠）；餘額與押注在下方置中。顏色只用 bar 的色票。 */
	.hm-buy {
		/* above Popup's click-to-close layer (z-index 2 in the same context) — position is load-bearing */
		position: relative;
		z-index: 100;
		width: min(96vw, 74rem);
		max-height: 92vh;
		overflow-y: auto;
		padding: 0.6rem 0.8rem 0.9rem;
		color: var(--capo-bone);
		font-family: var(--gb-body-font);
	}

	header {
		display: flex;
		align-items: center;
		gap: 1.2rem;
		flex-wrap: wrap;
		margin: 0 3rem 0.9rem 0;

		h2 {
			margin: 0;
			padding: 0.3rem 1.1rem;
			border: 2px solid var(--capo-gold);
			border-radius: 0.7rem;
			background: rgba(var(--capo-ink-deep-rgb), 0.85);
			box-shadow: inset 0 0 0 2px rgba(0, 0, 0, 0.45);
			font-family: var(--hm-title-font);
			font-size: 1.35rem;
			letter-spacing: 0.06em;
			color: var(--capo-gold-light);
		}
	}

	.legend {
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
		margin: 0;
		padding: 0;
		list-style: none;
		font-size: 0.72rem;
		opacity: 0.92;

		li {
			display: flex;
			align-items: center;
			gap: 0.45rem;
		}
	}

	.pill {
		padding: 0.05rem 0.45rem;
		border-radius: 0.35rem;
		font-family: var(--hm-title-font);
		font-size: 0.66rem;
		letter-spacing: 0.04em;
		color: var(--capo-ink-deep);

		&.buy {
			background: var(--capo-gold);
		}
		&.act {
			background: #67dcec;
		}
	}

	.row {
		display: grid;
		grid-template-columns: repeat(var(--n), minmax(0, 1fr));
		gap: 0.6rem;
		align-items: stretch;
		padding-top: 0.8rem;

		@media (max-width: 60rem) {
			grid-template-columns: repeat(3, minmax(0, 1fr));
			row-gap: 1.3rem;
		}
		@media (max-width: 34rem) {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
	}

	.card {
		--accent: #67dcec;
		--accent-deep: #2a8fa6;
		position: relative;
		display: flex;
		flex-direction: column;
		align-items: center;
		min-height: 17.5rem;
		padding: 1.2rem 0.55rem 0.6rem;
		border: 2px solid color-mix(in srgb, var(--accent) 70%, #000);
		border-radius: 0.8rem;
		background: linear-gradient(180deg, rgba(var(--capo-ink-rgb), 0.97), rgba(var(--capo-ink-deep-rgb), 0.99));
		box-shadow:
			inset 0 0 0 3px rgba(0, 0, 0, 0.35),
			0 6px 16px rgba(0, 0, 0, 0.45);
		text-align: center;
		animation: rise 0.32s cubic-bezier(0.2, 0.9, 0.3, 1.25) both;
		transition: transform 0.15s, box-shadow 0.15s;

		&:hover {
			transform: translateY(-4px);
			box-shadow:
				inset 0 0 0 3px rgba(0, 0, 0, 0.35),
				0 0 18px color-mix(in srgb, var(--accent) 45%, transparent),
				0 10px 20px rgba(0, 0, 0, 0.5);
		}

		/* a one-time buy wears the gold and a lit head band, like the competitor's red BUY cards */
		&.buy {
			--accent: var(--capo-gold);
			--accent-deep: #8a6420;
			background:
				linear-gradient(180deg, color-mix(in srgb, var(--capo-gold) 38%, transparent) 0, transparent 7.2rem),
				linear-gradient(180deg, rgba(var(--capo-ink-rgb), 0.97), rgba(var(--capo-ink-deep-rgb), 0.99));
		}
		&.top {
			box-shadow:
				inset 0 0 0 3px rgba(0, 0, 0, 0.35),
				0 0 22px rgba(214, 174, 85, 0.45),
				0 6px 16px rgba(0, 0, 0, 0.45);
		}
		&.gold {
			--accent: #e3c27a;
		}
		&.on {
			box-shadow:
				0 0 0 2px var(--accent),
				0 0 16px color-mix(in srgb, var(--accent) 55%, transparent);
		}
	}

	.cost-tag {
		position: absolute;
		top: -0.75rem;
		left: 50%;
		transform: translateX(-50%);
		padding: 0.1rem 0.6rem;
		border: 2px solid color-mix(in srgb, var(--accent) 70%, #000);
		border-radius: 0.5rem;
		background: rgba(var(--capo-ink-deep-rgb), 1);
		font-family: var(--hm-title-font);
		font-size: 0.78rem;
		color: var(--accent);
		white-space: nowrap;
	}

	.roundel {
		position: relative;
		display: grid;
		place-items: center;
		width: 4.6rem;
		height: 4.6rem;
		margin-bottom: 0.45rem;
		border-radius: 50%;
		background: radial-gradient(circle at 50% 35%, rgba(255, 255, 255, 0.16), rgba(0, 0, 0, 0.5) 72%);
		box-shadow:
			0 0 0 3px var(--accent),
			0 0 0 6px rgba(0, 0, 0, 0.55),
			0 4px 10px rgba(0, 0, 0, 0.5);

		img {
			width: 3.3rem;
			height: 3.3rem;
			object-fit: contain;
			filter: drop-shadow(0 2px 3px rgba(0, 0, 0, 0.6));

			&.big {
				width: 3.9rem;
				height: 3.9rem;
			}
			&.corner {
				position: absolute;
				right: -0.5rem;
				bottom: -0.3rem;
				width: 2rem;
				height: 2rem;
			}
		}
	}

	.card:hover .roundel img:not(.corner) {
		animation: wobble 0.5s ease-out;
	}

	.tag {
		position: absolute;
		top: -0.2rem;
		right: -0.7rem;
		padding: 0.05rem 0.3rem;
		border-radius: 0.3rem;
		font-size: 0.56rem;
		font-weight: 700;
		color: var(--capo-ink-deep);
		background: var(--accent);

		&.pays {
			top: auto;
			bottom: -0.2rem;
			left: -0.7rem;
			right: auto;
		}
	}

	h3 {
		margin: 0.1rem 0 0.4rem;
		min-height: 2.3em;
		display: flex;
		align-items: center;
		font-family: var(--hm-title-font);
		font-size: 0.84rem;
		line-height: 1.15;
		letter-spacing: 0.04em;
		color: #fff;
	}

	/* the price: big and plain, on a dark plate (memory: the amount must be the loudest thing on the card) */
	.plate {
		width: 100%;
		padding: 0.35rem 0.2rem;
		border-radius: 0.5rem;
		background: rgba(0, 0, 0, 0.55);
		box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);

		b {
			display: block;
			font-family: var(--hm-title-font);
			font-size: 1.15rem;
			line-height: 1.1;
			color: #fff;
		}
	}

	.desc {
		flex: 1;
		margin: 0.45rem 0 0.5rem;
		font-size: 0.68rem;
		line-height: 1.35;
		opacity: 0.88;
		display: -webkit-box;
		-webkit-line-clamp: 5;
		line-clamp: 5;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}

	/* the mode's own maximum win: 20,000x, or 1,000x for the SPRAY modes */
	.max {
		width: 100%;
		margin: 0 0 0.5rem;
		padding: 0.2rem 0.15rem;
		border-top: 1px solid color-mix(in srgb, var(--accent) 45%, transparent);
		font-size: 0.66rem;
		line-height: 1.25;

		b {
			display: inline-block;
			font-family: var(--hm-title-font);
			font-size: 0.86rem;
			color: var(--accent);
		}
	}

	button {
		width: 100%;
		padding: 0.45rem 0.3rem;
		border: 0;
		border-radius: 0.5rem;
		cursor: pointer;
		font-family: var(--hm-title-font);
		font-size: 0.82rem;
		letter-spacing: 0.05em;
		color: var(--capo-ink-deep);
		background: linear-gradient(180deg, var(--accent), var(--accent-deep));
		box-shadow:
			inset 0 1px 0 rgba(255, 255, 255, 0.35),
			0 3px 0 rgba(0, 0, 0, 0.5);
		transition: transform 0.08s;

		&:active:not(:disabled) {
			transform: translateY(2px);
			box-shadow: 0 1px 0 rgba(0, 0, 0, 0.5);
		}
		&:disabled {
			cursor: not-allowed;
			filter: grayscale(0.8) brightness(0.7);
		}
	}

	.short {
		margin: 0.3rem 0 0;
		font-size: 0.62rem;
		color: var(--capo-gold-light);
	}

	footer {
		display: flex;
		justify-content: center;
		align-items: center;
		gap: 0.8rem;
		margin-top: 1rem;
		flex-wrap: wrap;
	}

	.balance {
		display: flex;
		flex-direction: column;
		align-items: center;
		padding: 0.3rem 1rem;
		border: 2px solid color-mix(in srgb, var(--capo-gold) 60%, transparent);
		border-radius: 0.7rem;
		background: rgba(0, 0, 0, 0.45);

		span {
			font-size: 0.6rem;
			letter-spacing: 0.08em;
			opacity: 0.8;
		}
		b {
			font-family: var(--hm-title-font);
			font-size: 1rem;
		}
	}

	@keyframes rise {
		from {
			opacity: 0;
			transform: translateY(14px) scale(0.96);
		}
	}

	@keyframes wobble {
		30% {
			transform: rotate(-8deg) scale(1.08);
		}
		65% {
			transform: rotate(5deg) scale(1.03);
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.card,
		.card:hover .roundel img {
			animation: none;
		}
	}
</style>
