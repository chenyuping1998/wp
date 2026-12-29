<script lang="ts">
	// The stake list the bet bar opens beside its BET plate. It opens where ui/MummyBar.svelte's BET plate says it stands
	// (game/inlineBetAnchor.svelte.ts). Every word in the player's language (game/i18nText.ts). The chosen chip is marked
	// with `.on`, not `.selected` (house-rules D2 item 8: `.selected` is also a global class in ui/Modals.svelte's skin).
	// Card, chips and buttons are the bar kit's painted parts (game/htmlKit.ts, house-rules A21).
	import { tick, untrack } from 'svelte';
	import { stateBet, stateBetDerived, stateConfig, stateModal, stateUrlDerived } from 'state-shared';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { i18nDerived, markBetChanged } from 'components-ui-pixi';
	import { zIndex } from 'constants-shared/zIndex';

	import { inlineBetAnchor } from '../../game/inlineBetAnchor.svelte';
	import { inlineBetLayout } from '../../game/inlineBetLayout';
	import { gameText } from '../../game/i18nText';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const open = $derived(stateModal.modal?.name === 'betAmountMenu');
	const social = $derived(stateUrlDerived.social());
	const rtl = $derived(stateUrlDerived.lang() === 'ar' ? 'rtl' : undefined);
	const amounts = $derived(
		[...new Set(stateConfig.betAmountOptions.length ? stateConfig.betAmountOptions : stateConfig.betMenuOptions)]
			.filter((v) => v > 0)
			.sort((a, b) => a - b),
	);
	const L = $derived({
		title: i18nDerived.betAmount(),
		base: social ? 'PLAY AMOUNT' : gameText('betBase'),
		total: social ? 'TOTAL PLAY AMOUNT' : gameText('betTotal'),
		scroll: gameText('betScroll'),
		done: gameText('betDone'),
		close: gameText('close'),
	});
	let panel = $state<HTMLDivElement>();
	let grid = $state<HTMLDivElement>();
	let box = $state({ left: 12, top: 12, width: 360, height: 420 });
	/** the card stands on the lower edge of its box, right over the BET plate */
	let above = $state(false);
	/** how close things stand, by the height there is; px. `edge`: the card's painted border */
	const SIZES = {
		full: { edge: 36, chip: 52, gap: 8, columns: 2 },
		tight: { edge: 28, chip: 40, gap: 6, columns: 3 },
		low: { edge: 20, chip: 34, gap: 5, columns: 3 },
	};
	const density = $derived(box.height < 300 ? 'low' : box.height < 400 ? 'tight' : 'full');
	const size = $derived(SIZES[density]);
	/** the list shows whole rows only */
	let columns = $state(2);
	let listHeight = $state(90);
	// the "scroll for more" hint: while there are rows under the last one shown
	let more = $state(false);
	const look = () => (more = !!grid && grid.scrollHeight - grid.clientHeight - grid.scrollTop > 8);
	const close = () => (stateModal.modal = null);
	// self-check [194]: the list opens on the bar's pointerup; on touch
	// the same tap's compatibility click lands ~80 ms later on the backdrop and closed it at once — a backdrop click
	// that soon is ignored
	let openedAt = 0;
	const closeFromBackdrop = () => {
		if (performance.now() - openedAt < 450) return;
		close();
	};
	const measure = () => {
		if (typeof window === 'undefined') return;
		const a = inlineBetAnchor.measure?.() ?? { left: window.innerWidth * 0.5, top: window.innerHeight - 90, width: 80, height: 60 };
		box = inlineBetLayout(a, { width: window.innerWidth, height: window.innerHeight });
		above = box.top + box.height <= a.top;
	};
	const choose = (value: number) => {
		markBetChanged();
		stateBetDerived.setBetAmount(value);
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
	// Long amounts (MX$, IDR) on narrow screens: an amount never wraps. Every chip steps down together (one size across the
	// grid); under 13 px the list gives up a column instead.
	const CHIP_FONT = 18;
	let chipFont = $state(CHIP_FONT);
	let ruler: CanvasRenderingContext2D | null = null;
	const fitChips = () => {
		const chip = grid?.querySelector<HTMLButtonElement>('button');
		ruler ??= document.createElement('canvas').getContext('2d');
		if (!grid || !chip || !ruler) return;
		ruler.font = `700 ${CHIP_FONT}px ${getComputedStyle(chip).fontFamily}`;
		const widest = Math.max(...amounts.map((a) => ruler!.measureText(numberToCurrencyString(a)).width));
		for (columns = size.columns; ; columns--) {
			const room = (grid.clientWidth - 8 - size.gap * (columns - 1)) / columns - 20;
			chipFont = Math.min(CHIP_FONT, Math.floor(((CHIP_FONT * room) / widest) * 2) / 2);
			if (chipFont >= 13 || columns === 1) return;
		}
	};
	// The stake over the list keeps to one line as well: beside its caption, down to 16 px, or else on a line of its own.
	const STAKE_FONT = 21;
	let stake = $state<HTMLElement>();
	let stakeFont = $state(STAKE_FONT);
	const fitStake = () => {
		const row = stake?.parentElement;
		if (!stake || !row || !ruler) return;
		ruler.font = `700 ${STAKE_FONT}px ${getComputedStyle(stake).fontFamily}`;
		const wide = ruler.measureText(numberToCurrencyString(stateBet.betAmount)).width * 1.02;
		const beside = (STAKE_FONT * (row.clientWidth - row.firstElementChild!.scrollWidth - 10)) / wide;
		stakeFont = Math.min(STAKE_FONT, Math.floor((beside >= 16 ? beside : (STAKE_FONT * row.clientWidth) / wide) * 2) / 2);
	};
	$effect(() => {
		void stateBet.betAmount;
		if (stake) untrack(fitStake);
	});
	const layout = async () => {
		measure();
		await tick();
		if (!panel || !grid) return;
		fitChips();
		fitStake();
		const rows = Math.ceil(amounts.length / columns);
		const pitch = size.chip + size.gap;
		const rest = panel.offsetHeight - grid.offsetHeight;
		const shown = Math.max(1, Math.min(rows, Math.floor((box.height - rest + size.gap) / pitch)));
		listHeight = shown * pitch - size.gap;
		await tick();
		const chosen = Math.floor(amounts.indexOf(stateBet.betAmount) / columns);
		if (grid) grid.scrollTop = (chosen - Math.floor((shown - 1) / 2)) * pitch;
		look();
	};
	$effect(() => {
		if (!open) return;
		openedAt = performance.now();
		void untrack(layout).then(() => (grid?.querySelector<HTMLButtonElement>('[aria-pressed="true"]') ?? panel)?.focus({ preventScroll: true }));
	});
	const keys = (e: KeyboardEvent) => {
		if (!open) return;
		if (e.key === 'Escape') {
			e.preventDefault();
			close();
			return;
		}
		if (e.key === 'Tab') {
			if (!panel) return;
			const buttons = [...panel.querySelectorAll<HTMLButtonElement>('button:not(:disabled)')];
			const first = buttons[0];
			const last = buttons.at(-1);
			if (e.shiftKey && document.activeElement === first) {
				e.preventDefault();
				last?.focus();
			} else if (!e.shiftKey && document.activeElement === last) {
				e.preventDefault();
				first?.focus();
			}
		}
	};
</script>

<svelte:window onresize={() => open && requestAnimationFrame(layout)} onkeydown={keys} />
{#if open}
	<div class="bet-layer" style:z-index={zIndex.modal} dir={rtl}>
		<button class="bet-backdrop" aria-label={L.close} onclick={closeFromBackdrop}></button>
		<div class="bet-box" class:above style:left={`${box.left}px`} style:top={`${box.top}px`} style:width={`${box.width}px`} style:height={`${box.height}px`}>
			<div
				class="bet-panel {density}"
				bind:this={panel}
				role="dialog"
				aria-modal="true"
				aria-labelledby="inline-bet-title"
				tabindex="-1"
				style:--edge={`${size.edge}px`}
			>
				<header>
					<h2 id="inline-bet-title">{L.title}</h2>
					{#if density === 'low'}<span class:gone={!more}>{L.scroll}</span>{/if}
					<button class="bet-close" aria-label={L.close} onclick={close}></button>
				</header>
				<div class="bet-current"><span>{L.base}</span> <strong bind:this={stake} style:font-size={`${stakeFont}px`}>{numberToCurrencyString(stateBet.betAmount)}</strong></div>
				{#if (stateBetDerived.activeBetMode()?.costMultiplier ?? 1) > 1}
					<div class="bet-total">{L.total}: <span>{numberToCurrencyString(stateBetDerived.betCost())}</span></div>
				{/if}
				<div
					class="bet-amount-grid"
					bind:this={grid}
					onscroll={look}
					style:height={`${listHeight}px`}
					style:gap={`${size.gap}px`}
					style:grid-template-columns={`repeat(${columns}, minmax(0, 1fr))`}
					style:grid-auto-rows={`${size.chip}px`}
				>
					{#each amounts as amount (amount)}
						<button
							type="button"
							class:on={stateBet.betAmount === amount}
							aria-pressed={stateBet.betAmount === amount}
							style:font-size={`${chipFont}px`}
							onclick={() => choose(amount)}>{numberToCurrencyString(amount)}</button
						>
					{/each}
				</div>
				<footer>
					<span class:gone={!more}>{L.scroll}</span>
					<button type="button" class="bet-done" onclick={close}>{L.done}</button>
				</footer>
			</div>
		</div>
	</div>
{/if}

<style lang="scss">
	@use './nine';

	.bet-layer {
		position: fixed;
		inset: 0;
		pointer-events: none;
		font-family: var(--lake-title-font, Arial, sans-serif);
		font-weight: 700;
		color: var(--lake-kit-panel-text);
	}
	.bet-backdrop {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		border: 0;
		background: transparent;
		pointer-events: auto;
	}
	.bet-box {
		position: fixed;
		display: flex;
		flex-direction: column;
	}
	.bet-box.above {
		justify-content: flex-end;
	}
	/* popPanel (barKit.ts), slice 125: its paper starts at 0.88 of the painted border at the top, at 0.45 on the other sides */
	.bet-panel {
		flex: none;
		display: flex;
		flex-direction: column;
		box-sizing: border-box;
		pointer-events: auto;
		border: calc(var(--edge) * 0.9) solid transparent;
		@include nine.card(var(--lake-kit-panel), var(--edge));
		outline: none;
	}
	header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
	}
	h2 {
		margin: 0;
		font: 700 20px/1.2 var(--lake-heading-font);
		letter-spacing: 0.04em;
	}
	:global([dir='rtl']) h2 {
		letter-spacing: 0;
	}
	/* the kit's round button with its painted cross, as every pop-up's (Modals.svelte .close-button) */
	.bet-close {
		position: relative;
		flex: none;
		width: 40px;
		height: 40px;
		padding: 0;
		border: 0;
		border-radius: 50%;
		background: var(--lake-kit-disc) center / contain no-repeat;
		cursor: pointer;
	}
	.bet-close::before {
		content: '';
		position: absolute;
		inset: 18.5%;
		background: var(--lake-kit-ic-close) center / contain no-repeat;
	}
	.bet-current {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		justify-content: space-between;
		column-gap: 10px;
		margin: 4px 0 8px;
		font-size: 13px;
		white-space: nowrap;
		color: var(--lake-kit-panel-sub);
	}
	.bet-current strong {
		color: var(--lake-kit-panel-text);
		font-variant-numeric: tabular-nums;
	}
	.bet-total {
		font-size: 13px;
		color: var(--lake-kit-panel-sub);
		margin: -4px 0 8px;
	}
	.bet-total span {
		white-space: nowrap;
	}
	.bet-amount-grid {
		display: grid;
		flex: none;
		overflow-y: auto;
		overscroll-behavior: contain;
		scroll-snap-type: y mandatory;
		touch-action: pan-y;
		/* the bar beside the amounts, never on them: it has a strip of its own, on the left in Arabic, also where the system lays it over the page */
		scrollbar-gutter: stable;
		padding-inline-end: 8px;
	}
	.bet-amount-grid::-webkit-scrollbar-track {
		background: transparent;
	}
	.bet-amount-grid::-webkit-scrollbar-thumb {
		border-radius: 3px;
		background: var(--lake-line);
	}
	@supports not selector(::-webkit-scrollbar) {
		.bet-amount-grid {
			scrollbar-width: thin;
			scrollbar-color: var(--lake-line) transparent;
		}
	}
	/* popTile, slice 33 */
	.bet-amount-grid button {
		box-sizing: border-box;
		min-width: 0;
		scroll-snap-align: start;
		border: 6px solid transparent;
		@include nine.tile;
		color: var(--lake-kit-tile-text);
		/* the face's figures stand high in their line: down to the middle of the painted tile. The line is as high as the figures,
		   or it would not fit the lowest tiles (34 px) and hang down */
		padding: 0.28em 0 0;
		font: 700 18px/0.72 var(--lake-number-font, Arial, sans-serif);
		font-variant-numeric: tabular-nums;
		white-space: nowrap;
		cursor: pointer;
	}
	.bet-amount-grid button:focus-visible,
	.bet-done:focus-visible,
	.bet-close:focus-visible {
		outline: 2px solid var(--lake-line-light);
		outline-offset: -3px;
	}
	footer {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 16px;
		padding-top: 10px;
	}
	header span,
	footer span {
		font-size: var(--lake-least);
		line-height: 1.15;
		letter-spacing: 0.04em;
		color: var(--lake-kit-panel-sub);
	}
	/* its place stays its own: nothing moves when the end of the list is reached */
	.gone {
		visibility: hidden;
	}
	/* popCta, slice 27 */
	.bet-done {
		box-sizing: border-box;
		height: 44px;
		padding: calc(0.22em * var(--face-drop, 1)) 14px 0;
		border: 10px solid transparent;
		@include nine.pill;
		color: var(--lake-kit-cta-text);
		font: 700 16px/1 var(--lake-title-font, Arial, sans-serif);
		white-space: nowrap;
		cursor: pointer;
	}
	/* hover lights the painted face, never a grey (house-rules D4) */
	@media (hover: hover) {
		.bet-amount-grid button:hover {
			@include nine.tile-as(hover);
			color: var(--lake-kit-tile-hover-text);
		}
		.bet-done:hover {
			@include nine.pill-lit;
		}
		.bet-close:hover {
			background-image: var(--lake-kit-disc-lit);
		}
	}
	.bet-amount-grid button.on {
		@include nine.tile-as(sel);
		color: var(--lake-kit-tile-sel-text);
	}

	.tight .bet-close {
		width: 34px;
		height: 34px;
	}
	.tight .bet-current {
		margin: 0 0 6px;
	}
	.tight footer {
		padding-top: 6px;
	}
	.tight .bet-done {
		height: 38px;
	}
	/* a very low window: title, close button, list */
	.low h2 {
		font-size: 15px;
	}
	.low .bet-close {
		width: 26px;
		height: 26px;
	}
	.low .bet-current {
		display: none;
	}
	.low .bet-total {
		margin: 0 0 4px;
		font-size: var(--lake-least);
	}
	.low .bet-amount-grid {
		margin-top: 4px;
	}
	.low footer {
		display: none;
	}
</style>
