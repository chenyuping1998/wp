<script lang="ts">
	// The amount list bar v3 opens beside its BET box (Mummy Mayhem's inline
	// menu, via Hypno Monkey), in place of the shared full-screen bet menu.
	// Dressed as the game's printed slips — paper, ink edge, hard ink offset,
	// Josefin Sans captions and Nunito Black figures (fonts.ts), the selected
	// amount in the game's accent.
	import { tick } from 'svelte';
	import { stateBet, stateBetDerived, stateConfig, stateModal, stateUrlDerived } from 'state-shared';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { i18nDerived } from 'components-ui-pixi';
	import { markBetChanged } from 'components-ui-pixi/src/platformUx.svelte';
	import { zIndex } from 'constants-shared/zIndex';

	import { inlineBetAnchor } from '../../game/inlineBetAnchor.svelte';
	import { inlineBetLayout } from '../../game/inlineBetLayout';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const open = $derived(stateModal.modal?.name === 'betAmountMenu');
	const social = $derived(stateUrlDerived.social());
	const amounts = $derived(
		[...new Set(stateConfig.betAmountOptions.length ? stateConfig.betAmountOptions : stateConfig.betMenuOptions)]
			.filter((v) => v > 0)
			.sort((a, b) => a - b),
	);
	let panel = $state<HTMLDivElement>();
	let grid = $state<HTMLDivElement>();
	let box = $state({ left: 12, top: 12, width: 360, height: 420 });
	// SCROLL FOR MORE only when the list really runs past its box (12-07: a desktop screen now shows all ten)
	let scrollable = $state(false);
	const checkScroll = () => (scrollable = !!grid && grid.scrollHeight > grid.clientHeight + 2);
	// every amount on ONE line (12-26, as Tunnel Teller v42): MX$120,000.00 broke inside its last figure, and in the pop-out
	// the second line was cut off. The longest amount sets one size for the whole list.
	const fitAmounts = () => {
		if (!grid) return;
		grid.style.removeProperty('--amt');
		const buttons = [...grid.querySelectorAll<HTMLButtonElement>('button')];
		if (!buttons.length) return;
		const base = parseFloat(getComputedStyle(buttons[0]).fontSize);
		const k = Math.min(1, ...buttons.map((b) => (b.clientWidth - 4) / Math.max(1, b.querySelector('span')!.offsetWidth)));
		if (k < 1) grid.style.setProperty('--amt', `${Math.floor(base * k * 10) / 10}px`);
	};
	const close = () => (stateModal.modal = null);
	// Self-check 2026-11-14 [194] (ported from Static Shift): the list opens on the
	// bar's pointerup, and on a touch screen the same tap's compatibility click
	// lands ~80 ms later on this backdrop and closed the list at once. A backdrop
	// click that soon is ignored.
	let openedAt = 0;
	const closeFromBackdrop = () => {
		if (performance.now() - openedAt < 450) return;
		close();
	};
	const measure = () => {
		if (typeof window === 'undefined') return;
		const a = inlineBetAnchor.measure?.() ?? { left: window.innerWidth * 0.5, top: window.innerHeight - 90, width: 80, height: 60 };
		box = inlineBetLayout(a, { width: window.innerWidth, height: window.innerHeight });
		void tick().then(() => {
			fitAmounts();
			checkScroll();
		});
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
			const selected = grid?.querySelector<HTMLButtonElement>('[aria-pressed="true"]');
			if (selected && grid) {
				grid.scrollTop = selected.offsetTop - grid.clientHeight * 0.5 + selected.clientHeight * 0.5;
				selected.focus({ preventScroll: true });
			} else panel?.focus();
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
	<div class="bet-layer" style:z-index={zIndex.modal}>
		<button class="bet-backdrop" aria-label="Close amount menu" onclick={closeFromBackdrop}></button>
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
				<h2 id="inline-bet-title">{i18nDerived.betAmount()}</h2>
				<button class="bet-close" aria-label="Close" onclick={close}><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M5 5 L19 19 M19 5 L5 19" stroke="currentColor" stroke-width="4" stroke-linecap="round" /></svg></button>
			</header>
			<div class="bet-current">{social ? 'PLAY AMOUNT' : 'BASE BET'} <strong>{numberToCurrencyString(stateBet.betAmount)}</strong></div>
			{#if (stateBetDerived.activeBetMode()?.costMultiplier ?? 1) > 1}
				<div class="bet-total">{social ? 'TOTAL PLAY AMOUNT' : 'TOTAL PER SPIN'}: {numberToCurrencyString(stateBetDerived.betCost())}</div>
			{/if}
			<div class="bet-amount-grid" bind:this={grid}>
				{#each amounts as amount (amount)}
					<button
						type="button"
						class:on={stateBet.betAmount === amount}
						aria-pressed={stateBet.betAmount === amount}
						onclick={() => choose(amount)}><span>{numberToCurrencyString(amount)}</span></button
					>
				{/each}
			</div>
			<footer><span style:visibility={scrollable ? 'visible' : 'hidden'}>SCROLL FOR MORE</span><button type="button" class="bet-done" onclick={close}>DONE</button></footer>
		</div>
	</div>
{/if}

<style>
	.bet-layer {
		position: fixed;
		inset: 0;
		pointer-events: none;
		font-family: var(--gb-display-font);
		color: #1d2f4f;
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
		padding: 16px;
		border: 3px solid #1d2f4f;
		border-radius: 12px;
		background: #fbf8f0;
		box-shadow: 6px 6px 0 rgba(26, 26, 26, 0.45);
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
		font: 400 21px/1.2 var(--gb-display-font);
		color: #1d2f4f;
	}
	.bet-close {
		border: 0;
		color: #1d2f4f;
		background: transparent;
		/* drawn cross, not a font glyph: the system face here was flagged as a standard font */
		display: inline-grid;
		place-items: center;
		cursor: pointer;
		min-width: 36px;
		min-height: 36px;
	}
	.bet-close:hover {
		color: #1f8a8c;
	}
	.bet-current {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
		margin: 8px 0 12px;
		font-size: 12px;
		color: #34507a;
	}
	.bet-current strong {
		font: 400 24px/1.1 'Nunito Black', 'Nunito', sans-serif;
		color: #1f8a8c;
		font-variant-numeric: tabular-nums;
	}
	.bet-total {
		font-size: 12px;
		color: #34507a;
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
		scrollbar-color: #1f8a8c #f2dcb0;
		padding: 2px 6px 4px 2px;
	}
	.bet-amount-grid button {
		border: 2px solid #1d2f4f;
		border-radius: 8px;
		background: #f2dcb0;
		color: #1d2f4f;
		min-height: 52px;
		padding: 10px 6px 8px;
		font: 400 22px/1.2 'Nunito Black', 'Nunito', sans-serif;
		font-variant-numeric: tabular-nums;
		white-space: nowrap;
		cursor: pointer;
	}
	.bet-amount-grid button span {
		display: inline-block;
		font-size: var(--amt, inherit);
	}
	.bet-amount-grid button.on {
		background: #1f8a8c;
		color: #fbf8f0;
	}
	.bet-amount-grid button:focus-visible,
	.bet-done:focus-visible {
		outline: 2px solid #1d2f4f;
		outline-offset: 2px;
	}
	@media (hover: hover) {
		.bet-amount-grid button:hover {
			background: #f2dcb0;
		}
		.bet-amount-grid button.on:hover {
			background: #2a9fa1;
			color: #fbf8f0;
		}
		.bet-done:hover {
			background: #2a9fa1;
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
		font-size: 10px;
		letter-spacing: 0.5px;
		color: #34507a;
	}
	.bet-done {
		border: 2px solid #1d2f4f;
		border-radius: 8px;
		padding: 12px 24px 8px; /* 12-07 self-check: Josefin Sans caps sit ~2 px above a box centre, so the box pads 2 px more on top */ 
		background: #1f8a8c;
		color: #fbf8f0;
		font: 400 16px var(--gb-display-font);
		min-height: 44px;
		cursor: pointer;
	}
	/* Pop-out S (400×225) and other short frames, self-check 2026-11-19 [195]:
	   the panel gets ~200 px and the full layout needs ~260, so DONE was cut off
	   below the list and only two amounts showed at a time. Here the list is the
	   part that gives (flex, no floor), the chrome tightens, four amounts share a
	   row, and the footer always stays in view. */
	@media (max-height: 360px) {
		.bet-panel {
			padding: 8px 10px;
			border-width: 2px;
			box-shadow: 4px 4px 0 rgba(26, 26, 26, 0.45);
		}
		h2 {
			font-size: 15px;
		}
		.bet-close {
			min-width: 28px;
			min-height: 28px;
		}
		.bet-close svg {
			width: 16px;
			height: 16px;
		}
		.bet-current {
			margin: 2px 0 6px;
			font-size: 10px;
		}
		.bet-current strong {
			font-size: 17px;
		}
		.bet-total {
			font-size: 10px;
			margin: -2px 0 4px;
		}
		.bet-amount-grid {
			flex: 1 1 auto;
			min-height: 0;
			/* four across at pop-out S; fewer if the panel is narrower, so a
			   million-level amount never wraps */
			grid-template-columns: repeat(auto-fill, minmax(80px, 1fr));
			gap: 5px;
		}
		.bet-amount-grid button {
			min-height: 32px;
			padding: 4px 2px;
			font-size: 14px;
			border-radius: 6px;
		}
		footer {
			padding-top: 6px;
			gap: 8px;
		}
		footer span {
			font-size: 9px;
		}
		.bet-done {
			min-height: 30px;
			padding: 6px 16px 2px;
			font-size: 13px;
		}
	}

	/* painted kit (12-03): the timber frame, cream ticket, red pill and option plates (Modals.svelte sets the --tt-* urls) */
	.bet-panel {
		border: 30px solid transparent !important;
		border-image: var(--tt-frame) 99 fill / 30px stretch !important;
		background: none !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		filter: drop-shadow(6px 8px 0 rgba(28, 26, 24, 0.35));
	}
	/* a pop-out has no room for the full frame: a thinner one leaves the list a whole row (as Tunnel Teller v42) */
	@media (max-height: 360px) {
		.bet-panel {
			border-width: 17px !important;
			border-image-width: 17px !important;
			padding: 2px 6px !important;
		}
	}
	.bet-amount-grid button {
		border: 7px solid transparent !important;
		border-width: 6px 10px !important;
		border-image: var(--tt-opt) 52 fill / 6px 10px stretch !important;
		padding: 0 !important;
		line-height: 1 !important;
		background: none !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		color: #1d2f4f !important;
	}
	.bet-amount-grid button:hover {
		border-image-source: var(--tt-opt-hover) !important;
	}
	.bet-amount-grid button.on {
		border-image-source: var(--tt-opt-on) !important;
	}
	.bet-done {
		border: 10px solid transparent !important;
		border-width: 10px 22px !important;
		border-image: var(--tt-btn) 81 110 fill / 12px 22px stretch !important;
		background: none !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		color: #fbf8f0 !important;
	}
	.bet-done:hover {
		border-image-source: var(--tt-btn-hover) !important;
		filter: none !important;
	}
</style>
