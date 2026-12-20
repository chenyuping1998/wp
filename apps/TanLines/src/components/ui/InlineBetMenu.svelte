<script lang="ts">
	// The stake list the bet bar opens beside its BET plate (Mummy Mayhem's inline menu, via Hypno Monkey /
	// Pickle Panic / Dragon Tide / Fishnet Fatale), in place of the full-screen bet menu (ui/ModalBetMenu.svelte,
	// still in the tree, no longer mounted). It opens where ui/MummyBar.svelte's BET plate says it stands
	// (game/inlineBetAnchor.svelte.ts).
	//
	// Tan Lines (12-17): the bar kit's colours — a navy panel in cream piping with a sea-glass inner line, amounts
	// on navy chips edged in teal, the chosen amount on sunflower, DONE on coral; Titan One (single weight: every
	// rule asks for 400). Every word in the player's language (game/i18nText.ts), socialTerms-safe English in
	// social play. The chosen chip is marked with `.on`, not `.selected` (house-rules D2 item 8: `.selected` is
	// also a global class in ui/Modals.svelte's popup skin).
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
	// self-check 2026-11-14 [194] (from Static Shift, via Fishnet): the list opens on the bar's pointerup; on touch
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
	};
	const choose = (value: number) => {
		markBetChanged();
		stateBetDerived.setBetAmount(value);
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
	// 12-18 self-check (long MX$ / CA$ ladders): Titan One is wide, so MX$1,000,000.00 broke over two lines in its
	// chip at 425×812 and 1440×900, and every MX$ amount from MX$100.00 did at 320×568. An amount never wraps: when
	// the widest one does not fit its chip, every chip steps down together (one size across the grid), never below 11.
	const CHIP_FONT = 18;
	let chipFont = $state(CHIP_FONT);
	let ruler: CanvasRenderingContext2D | null = null;
	const fitChips = () => {
		const chip = grid?.querySelector<HTMLButtonElement>('button');
		if (!chip) return;
		const cs = getComputedStyle(chip);
		const room = chip.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - 4;
		ruler ??= document.createElement('canvas').getContext('2d');
		if (!ruler || room <= 0) return;
		ruler.font = `400 ${CHIP_FONT}px ${cs.fontFamily}`;
		const widest = Math.max(...amounts.map((a) => ruler!.measureText(numberToCurrencyString(a)).width));
		chipFont = widest > room ? Math.max(11, Math.floor(((CHIP_FONT * room) / widest) * 2) / 2) : CHIP_FONT;
	};
	const relayout = () => {
		measure();
		void tick().then(fitChips);
	};
	$effect(() => {
		if (!open) return;
		openedAt = performance.now();
		measure();
		void tick().then(() => {
			fitChips();
			overflows = !!grid && grid.scrollHeight > grid.clientHeight + 2;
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

<svelte:window onresize={() => requestAnimationFrame(relayout)} onkeydown={keys} />
{#if open}
	<div class="bet-layer" style:z-index={zIndex.modal} dir={rtl}>
		<button class="bet-backdrop" aria-label={L.close} onclick={closeFromBackdrop}></button>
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
						style:font-size={`${chipFont}px`}
						onclick={() => choose(amount)}>{numberToCurrencyString(amount)}</button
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
	/* the bar kit's colours (game/barKit.ts): navy #1d2b4a, sea-glass teal #2fb3a8, coral #f0604d, cream #faf7f0,
	   sunflower #f6c445. Literal here: game/palette.ts (the --capo-* properties) still carries the inherited sepia. */
	.bet-layer {
		position: fixed;
		inset: 0;
		pointer-events: none;
		font-family: var(--hm-title-font, 'Titan One', 'Sandbar Ext', 'Arial Rounded MT Bold', Arial, sans-serif);
		font-weight: 400;
		color: #faf7f0;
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
		border: 3px solid #faf7f0;
		border-radius: 14px;
		/* opaque: no board showing through (house-rules D3) */
		background: #1d2b4a;
		box-shadow:
			inset 0 0 0 4px #1d2b4a,
			inset 0 0 0 6px rgba(47, 179, 168, 0.85),
			0 12px 40px rgba(17, 27, 51, 0.55);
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
		font: 400 21px/1.2 var(--hm-title-font, 'Titan One', 'Sandbar Ext', Arial, sans-serif);
		color: #f6c445;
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
	}
	.bet-close svg {
		width: 18px;
		height: 18px;
		stroke: #faf7f0;
		stroke-width: 2.6;
		stroke-linecap: round;
		fill: none;
	}
	.bet-close:hover svg {
		stroke: #f6c445;
	}
	.bet-current {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
		margin: 8px 0 12px;
		font-size: 13px;
		font-weight: 400;
		color: #9fdcd5;
	}
	.bet-current strong {
		font-size: 21px;
		font-weight: 400;
		color: #f6c445;
		font-variant-numeric: tabular-nums;
	}
	.bet-total {
		font-size: 13px;
		color: #9fdcd5;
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
		scrollbar-color: #2fb3a8 #111b33;
		padding: 2px 6px 2px 2px;
	}
	.bet-amount-grid button {
		border: 2px solid #2fb3a8;
		border-radius: 10px;
		background: #111b33;
		color: #faf7f0;
		min-height: 52px;
		padding: 13px 6px 11px;
		font: 400 18px/1.2 var(--hm-number-font, 'Titan One', 'Sandbar Ext', Arial, sans-serif);
		font-variant-numeric: tabular-nums;
		white-space: nowrap;
		cursor: pointer;
	}
	.bet-amount-grid button.on {
		background: #f6c445;
		border-color: #faf7f0;
		color: #1d2b4a;
	}
	.bet-amount-grid button:focus-visible,
	.bet-done:focus-visible,
	.bet-close:focus-visible {
		outline: 2px solid #f6c445;
		outline-offset: -3px;
	}
	/* hover lights a chip in the kit's own colours, never a grey (house-rules D4) */
	@media (hover: hover) {
		.bet-amount-grid button:hover {
			border-color: #f6c445;
			background: #2a4170;
		}
		.bet-amount-grid button.on:hover {
			background: #ffd76a;
			color: #1d2b4a;
		}
		.bet-done:hover {
			background: #ff7a66;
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
		font-size: 11px;
		letter-spacing: 0.04em;
		color: #9fdcd5;
	}
	.bet-done {
		border: 2px solid #faf7f0;
		border-radius: 10px;
		padding: 10px 24px;
		background: #f0604d;
		color: #1d2b4a;
		font: 400 16px var(--hm-title-font, 'Titan One', 'Sandbar Ext', Arial, sans-serif);
		min-height: 44px;
		cursor: pointer;
	}
</style>
