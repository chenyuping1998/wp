<script lang="ts">
	// The stake list bar v3 opens beside its BET box (Mummy Mayhem's inline menu,
	// via Hypno Monkey / Pickle Panic / Dragon Tide), in place of the full-screen
	// bet menu (ui/ModalBetMenu.svelte, still in the tree, no longer mounted).
	//
	// Wild Alchemy (2026-11-11): the manuscript dress — a sepia panel with an
	// ochre rule, amounts on sepia chips edged in verdigris, the chosen amount on
	// ochre; Saira (the game's face); every word in the player's language
	// (game/i18nText.ts), socialTerms-safe English in social play. The chosen chip
	// is marked with `.on`, not `.selected` (house-rules D2 item 8: `.selected`
	// is also a global class in ui/Modals.svelte's popup skin).
	import { tick } from 'svelte';
	import { stateBet, stateBetDerived, stateConfig, stateModal, stateUrlDerived } from 'state-shared';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { i18nDerived, markBetChanged } from 'components-ui-pixi';
	import { zIndex } from 'constants-shared/zIndex';

	import { inlineBetAnchor } from '../../game/inlineBetAnchor.svelte';
	import { inlineBetLayout } from '../../game/inlineBetLayout';
	import { gameText } from '../../game/i18nText';
	import { inkCentreGroup, whenLaidOut } from '../../game/inkCentreHtml';
	import '../../game/htmlKit'; // the painted kit's --hh-* urls on :root (12-06)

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
	// the "scroll for more" hint only when the list really runs past the panel
	let overflows = $state(false);
	const close = () => (stateModal.modal = null);
	// A finger opens this list on the BET box's pointerup; the browser then
	// sends that same tap's compatibility `click` ~0-300 ms later to whatever
	// is under the finger by then: this layer's backdrop, which closed the list
	// before it was seen (self-check 2026-11-14 [194]: touch tap did nothing).
	// Clicks inside that window belong to the opening tap and are dropped.
	const GHOST_CLICK_MS = 450;
	let openedAt = 0;
	const dropGhostClick = (e: MouseEvent) => {
		if (performance.now() - openedAt < GHOST_CLICK_MS) {
			e.stopPropagation();
			e.preventDefault();
		}
	};
	const measure = () => {
		if (typeof window === 'undefined') return;
		const a = inlineBetAnchor.measure?.() ?? { left: window.innerWidth * 0.5, top: window.innerHeight - 90, width: 80, height: 60 };
		box = inlineBetLayout(a, { width: window.innerWidth, height: window.innerHeight });
	};
	const choose = (value: number) => {
		markBetChanged();
		stateBetDerived.setBetAmount(value);
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
	$effect(() => {
		if (!open) return;
		openedAt = performance.now();
		measure();
		void tick().then(() => {
			overflows = !!grid && grid.scrollHeight > grid.clientHeight + 2;
			const selected = grid?.querySelector<HTMLButtonElement>('[aria-pressed="true"]');
			if (selected && grid) {
				grid.scrollTop = selected.offsetTop - grid.clientHeight * 0.5 + selected.clientHeight * 0.5;
				selected.focus({ preventScroll: true });
			} else panel?.focus();
		});
	});
	// 1126L (QA 1126K, Engine [219]): an amount never breaks inside its number (at 400x225
	// "MX$1,000,000.00" wrapped to "…000.0" / "0" under `overflow-wrap: anywhere`). Every chip keeps one
	// line; when the widest amount does not fit its chip, the whole list's type shrinks together (one
	// size for every chip, never below AMT_MIN_PX).
	const AMT_PX = 18;
	const AMT_MIN_PX = 11;
	const fitAmounts = (list: HTMLElement) => {
		list.style.removeProperty('--amt-size');
		let scale = 1;
		for (const el of list.querySelectorAll<HTMLElement>('button > .amt')) {
			const chip = el.parentElement as HTMLElement;
			const cs = getComputedStyle(chip);
			const room = chip.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
			const need = el.getBoundingClientRect().width;
			if (need > room && room > 0) scale = Math.min(scale, room / need);
		}
		if (scale < 1) list.style.setProperty('--amt-size', `${Math.max(AMT_MIN_PX, Math.floor(AMT_PX * scale * 10) / 10)}px`);
	};
	// the amounts' ink on their chips' centres, one shared offset for the whole
	// list (self-check 2026-11-17 H12: from 1,000.00 up the comma's tail put the
	// ink 1.3 px low); re-run when the list, the language's font or the size changes.
	// The type is fitted first (1126L): the ink is measured at the size it is drawn.
	$effect(() => {
		if (!open || !grid) return;
		void amounts.length;
		const list = grid;
		return whenLaidOut(() => {
			fitAmounts(list);
			inkCentreGroup(
				[...list.querySelectorAll<HTMLElement>('button > .amt')].map((el) => ({ el, box: el.parentElement as HTMLElement })),
			);
		});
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

<svelte:window onresize={() => requestAnimationFrame(measure)} onkeydown={keys} />
{#if open}
	<div class="bet-layer" style:z-index={zIndex.modal} dir={rtl} onclickcapture={dropGhostClick}>
		<button class="bet-backdrop" aria-label={L.close} onclick={close}></button>
		<div
			class="bet-panel"
			bind:this={panel}
			role="dialog"
			aria-modal="true"
			aria-labelledby="inline-bet-title"
			tabindex="-1"
			style:left={`${box.left}px`}
			style:top={`${box.top}px`}
			style:width={`${box.width}px`}
			style:max-height={`${box.height}px`}
		>
			<header>
				<h2 id="inline-bet-title">{L.title}</h2>
				<button class="bet-close" aria-label={L.close} onclick={close}>
					<svg viewBox="-10 -10 20 20" aria-hidden="true"><path d="M-6 -6 L6 6 M6 -6 L-6 6" /></svg>
				</button>
			</header>
			<div class="bet-current">{L.base} <strong>{numberToCurrencyString(stateBet.betAmount)}</strong></div>
			{#if (stateBetDerived.activeBetMode()?.costMultiplier ?? 1) > 1}
				<div class="bet-total">{L.total}: {numberToCurrencyString(stateBetDerived.betCost())}</div>
			{/if}
			<div class="bet-amount-grid" bind:this={grid}>
				{#each amounts as amount (amount)}
					<button
						type="button"
						class:on={stateBet.betAmount === amount}
						aria-pressed={stateBet.betAmount === amount}
						onclick={() => choose(amount)}><span class="amt">{numberToCurrencyString(amount)}</span></button
					>
				{/each}
			</div>
			<footer>
				<span>{overflows ? L.scroll : ''}</span>
				<button type="button" class="bet-done" onclick={close}>{L.done}</button>
			</footer>
		</div>
	</div>
{/if}

<style>
	.bet-layer {
		position: fixed;
		inset: 0;
		pointer-events: none;
		font-family: var(--hm-title-font, 'Saira', 'Arial Narrow', Arial, sans-serif);
		color: var(--capo-ink);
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
	.bet-panel {
		position: fixed;
		display: flex;
		flex-direction: column;
		box-sizing: border-box;
		pointer-events: auto;
		/* 12-06: the painted popup frame (hud_1206/popup_frame.png: blue rail, gold pinstripe, checker corners, cream
		   field), nine-sliced; opaque, no board showing through (house-rules D3); an ink offset shadow, no blur glow */
		padding: 2px 4px 4px;
		border: solid transparent;
		border-width: var(--hh-frame-w);
		border-image: var(--hh-frame) var(--hh-frame-cut) fill / var(--hh-frame-w) stretch;
		border-radius: 0;
		background: none;
		box-shadow: none;
		filter: drop-shadow(0 6px 0 rgba(var(--capo-ink-deep-rgb), 0.35));
		overflow: hidden;
	}
	header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
	}
	h2 {
		margin: 0;
		font: 800 22px/1.2 var(--hm-title-font, 'Saira', Arial, sans-serif);
		color: var(--capo-wine);
		letter-spacing: 0.04em;
	}
	:global([dir='rtl']) h2 {
		letter-spacing: 0;
	}
	.bet-close {
		display: grid;
		place-items: center;
		border: 0;
		background: transparent;
		cursor: pointer;
		min-width: 40px;
		min-height: 40px;
		padding: 0;
		/* the drawn close icon (hud/icon_menuExit.png) instead of a stroked svg */
		background: var(--hh-ic-close) center / 28px no-repeat;
		transition: transform 0.12s ease-out;
	}
	.bet-close svg {
		display: none;
	}
	.bet-close:hover {
		transform: scale(1.12);
	}
	.bet-current {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
		margin: 6px 0 10px;
		font-size: 15px;
		font-weight: 700;
		color: var(--capo-ink);
	}
	.bet-current strong {
		font-size: 22px;
		color: var(--capo-wine);
		font-variant-numeric: tabular-nums;
	}
	.bet-total {
		font-size: 14px;
		color: var(--capo-ink);
		margin: -4px 0 10px;
	}
	.bet-amount-grid {
		position: relative;
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 8px;
		overflow-y: auto;
		min-height: 90px;
		max-height: 312px;
		overscroll-behavior: contain;
		touch-action: pan-y;
		scrollbar-width: thin;
		scrollbar-color: var(--capo-wine) rgba(var(--capo-ink-rgb), 0.12);
		padding: 2px 6px 2px 2px;
	}
	/* 12-06: the painted option tiles (cream on navy; the chosen one red on gold) */
	.bet-amount-grid button {
		border: solid transparent;
		/* the content box on the cream field (-fw), the painted tile drawn at its own width (-w) */
		border-width: var(--hh-opt-fw);
		border-image: var(--hh-opt) var(--hh-opt-cut) fill / var(--hh-opt-w) stretch;
		border-radius: 0;
		background: none;
		color: var(--capo-ink);
		min-height: 54px;
		padding: 2px 2px 0;
		transition: transform 0.1s ease-out;
		font: 700 var(--amt-size, 18px) / 1.2 var(--hm-number-font, 'Saira', Arial, sans-serif);
		font-variant-numeric: tabular-nums;
		/* one line, never broken inside the number (1126L; was overflow-wrap: anywhere): the script
		   shrinks the list's type when the widest amount does not fit (fitAmounts) */
		white-space: nowrap;
		cursor: pointer;
	}
	.bet-amount-grid button.on {
		border-image-source: var(--hh-opt-on);
		color: var(--capo-bone);
	}
	.bet-amount-grid button:focus-visible,
	.bet-done:focus-visible,
	.bet-close:focus-visible {
		outline: 2px solid var(--capo-gold-light);
		outline-offset: -3px;
	}
	/* hover: the tile itself lifts and its type turns racing blue; never a grey box (house-rules D4) */
	@media (hover: hover) {
		.bet-amount-grid button:hover {
			transform: translateY(-2px);
			color: var(--capo-wine);
		}
		.bet-amount-grid button.on:hover {
			color: var(--capo-bone);
		}
		.bet-done:hover {
			border-image-source: var(--hh-btn-lit);
		}
	}
	footer {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 16px;
		padding-top: 12px;
		flex-shrink: 0;
	}
	footer span {
		font-size: 12px;
		font-weight: 700;
		letter-spacing: 0.04em;
		color: var(--capo-ink);
	}
	/* the painted red pill (hud_1206/cta_btn.png; cta_btn_lit on hover) */
	.bet-done {
		border: solid transparent;
		border-width: var(--hh-btn-w);
		border-image: var(--hh-btn) var(--hh-btn-cut) fill / var(--hh-btn-w) stretch;
		border-radius: 0;
		padding: 0 14px;
		background: none;
		color: var(--capo-bone);
		font: 800 17px var(--hm-title-font, 'Saira', Arial, sans-serif);
		letter-spacing: 0.05em;
		min-height: 48px;
		cursor: pointer;
	}
	/* 12-07: phones and short windows: the thinner frame and tiles (htmlKit KIT_SCALE_S) */
	@media (max-width: 500px), (max-height: 500px) {
		.bet-panel {
			border-width: var(--hh-frame-w-s);
			border-image-width: var(--hh-frame-w-s);
		}
		.bet-amount-grid button {
			border-width: var(--hh-opt-fw-s);
			border-image-width: var(--hh-opt-w-s);
			min-height: 40px;
		}
		.bet-done {
			border-width: var(--hh-btn-w-s);
			border-image-width: var(--hh-btn-w-s);
		}
	}
	/* pop-out S (225 px tall): the heading rows step down so the list keeps room */
	@media (max-height: 300px) {
		h2,
		.bet-current strong {
			font-size: 15px;
		}
		.bet-current {
			margin: 0 0 4px;
			font-size: 12px;
		}
		.bet-close {
			min-width: 28px;
			min-height: 28px;
			background-size: 20px;
		}
		.bet-amount-grid {
			min-height: 44px;
			gap: 5px;
		}
		.bet-amount-grid button {
			min-height: 32px;
		}
		footer {
			padding-top: 4px;
		}
		.bet-done {
			min-height: 0;
			padding: 0 12px;
			font-size: 13px;
		}
	}
</style>
