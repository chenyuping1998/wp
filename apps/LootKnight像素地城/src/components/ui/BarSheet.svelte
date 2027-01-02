<script lang="ts">
	/**
	 * The shell of the three panels that stand on the bet bar (stake list, autoplay, menu): the same plate, title, cross and
	 * type for all of them (user 2027-01-01). A click beside it or Escape closes it. Its plates and chips are styled here;
	 * `.chips` is the grid of buttons, `.on` the chosen one (not `.selected`: ui/Modals.svelte's popup skin has that name).
	 */
	import { onMount, tick, type Snippet } from 'svelte';
	import { stateUrlDerived } from 'state-shared';
	import { zIndex } from 'constants-shared/zIndex';

	import { sheetBox, type SheetControl } from '../../game/barSheets.svelte';
	import { gameText } from '../../game/i18nText';
	import '../../game/pixelFrames';

	type Props = { title: string; control: SheetControl; onclose: () => void; children: Snippet; foot?: Snippet };
	const props: Props = $props();

	const rtl = $derived(stateUrlDerived.lang() === 'ar' ? 'rtl' : undefined);
	let panel = $state<HTMLDivElement>();
	let box = $state(sheetBox(props.control, { width: window.innerWidth, height: window.innerHeight }));
	const measure = () => (box = sheetBox(props.control, { width: window.innerWidth, height: window.innerHeight }));

	// A finger opens the panel on the control's pointerup; the browser then sends that same tap's compatibility `click`
	// ~0-300 ms later to whatever is under the finger by then: the backdrop, which closed it before it was seen (self-check
	// 2026-11-14 [194]). Clicks inside that window belong to the opening tap and are dropped.
	const GHOST_CLICK_MS = 450;
	const openedAt = performance.now();
	const dropGhostClick = (e: MouseEvent) => {
		if (performance.now() - openedAt >= GHOST_CLICK_MS) return;
		e.stopPropagation();
		e.preventDefault();
	};
	onMount(() => void tick().then(() => panel?.contains(document.activeElement) || panel?.focus({ preventScroll: true })));
	const keys = (e: KeyboardEvent) => {
		if (e.key === 'Escape') {
			e.preventDefault();
			props.onclose();
		} else if (e.key === 'Tab' && panel) {
			const stops = [...panel.querySelectorAll<HTMLElement>('button:not(:disabled), input')];
			const from = stops.indexOf(document.activeElement as HTMLElement);
			if (e.shiftKey ? from <= 0 : from === stops.length - 1) {
				e.preventDefault();
				stops.at(e.shiftKey ? -1 : 0)?.focus();
			}
		}
	};
</script>

<svelte:window onresize={() => requestAnimationFrame(measure)} onkeydown={keys} />

<div class="layer" style:z-index={zIndex.modal} dir={rtl} onclickcapture={dropGhostClick} role="presentation">
	<button type="button" class="beside" tabindex="-1" aria-label={gameText('close')} onclick={props.onclose}></button>
	<div
		class="sheet"
		bind:this={panel}
		role="dialog"
		aria-modal="true"
		aria-label={props.title}
		tabindex="-1"
		style:left={`${box.left}px`}
		style:bottom={`${box.bottom}px`}
		style:width={`${box.width}px`}
		style:max-height={`${box.height}px`}
	>
		<header>
			<h2>{props.title}</h2>
			<button type="button" class="cross" aria-label={gameText('close')} onclick={props.onclose}><i aria-hidden="true"></i></button>
		</header>
		{@render props.children()}
		{#if props.foot}<footer>{@render props.foot()}</footer>{/if}
	</div>
</div>

<style lang="scss">
	@keyframes rise {
		from { transform: translateY(8px); opacity: 0; }
	}
	.layer { --d: 2px; position: fixed; inset: 0; pointer-events: none; font-family: var(--hm-title-font); color: var(--capo-bone); }
	.beside { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; background: transparent; pointer-events: auto; }
	.sheet {
		position: fixed;
		display: flex;
		flex-direction: column;
		box-sizing: border-box;
		pointer-events: auto;
		padding: 0;
		/* opaque stepped stone plate: no board showing through (house-rules D3) */
		border: 24px solid transparent;
		border-image: var(--pl-card);
		border-image-width: 32px;
		image-rendering: pixelated;
		overflow: hidden;
		outline: none;
		animation: rise 0.09s ease-out;
	}
	header { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: -2px 0 8px; flex: none; }
	h2 {
		margin: 0;
		font: 700 20px/1.2 var(--hm-title-font);
		color: var(--capo-gold-light);
		letter-spacing: 0.08em;
		text-shadow: 2px 2px 0 var(--capo-ink-deep);
	}
	:global([dir='rtl']) h2 { letter-spacing: 0; }
	.cross { display: grid; place-items: center; border: 0; background: transparent; cursor: pointer; min-width: 40px; min-height: 40px; margin: 0 -10px 0 0; padding: 0; }
	/* a cross of nine dots */
	.cross i {
		width: 4px;
		height: 4px;
		background: var(--capo-gold-light);
		box-shadow: 4px 4px 0 var(--capo-gold-light), 8px 8px 0 var(--capo-gold-light), -4px -4px 0 var(--capo-gold-light), -8px -8px 0 var(--capo-gold-light), 4px -4px 0 var(--capo-gold-light), 8px -8px 0 var(--capo-gold-light), -4px 4px 0 var(--capo-gold-light), -8px 8px 0 var(--capo-gold-light);
	}
	footer { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding-top: 12px; flex: none; }
	footer :global(span) { font-size: 10px; letter-spacing: 0.04em; color: var(--capo-sand, #d4c4a9); }

	/* what is chosen now, under the title */
	.sheet :global(.now) { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 12px; font-size: 20px; line-height: 1.2; color: var(--capo-parchment); flex: none; }
	.sheet :global(.now strong) { font-size: 30px; line-height: 1; text-shadow: 2px 2px 0 var(--capo-ink-deep); color: var(--capo-gold-light); font-variant-numeric: tabular-nums; }

	.sheet :global(.chips) { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
	.sheet :global(.chips button), .sheet :global(.go) {
		box-sizing: border-box;
		border: solid transparent;
		border-width: 18px 20px;
		border-image: var(--pl-stone);
		image-rendering: pixelated;
		background: none;
		color: var(--capo-bone);
		height: 52px;
		margin: 0;
		padding: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		font: 700 20px/1 var(--hm-title-font);
		white-space: nowrap;
		cursor: pointer;
	}
	.sheet :global(.chips button.on), .sheet :global(.go) { border-image: var(--pl-gold); color: var(--capo-ink-deep); }
	.sheet :global(.go) { height: 44px; padding: 0 8px; letter-spacing: 0.08em; margin-inline-start: auto; }
	.sheet :global(button:focus-visible) { outline: 2px solid var(--capo-gold-light); outline-offset: -3px; }
	/* hover warms a chip toward ochre, never a grey (house-rules D4) */
	@media (hover: hover) {
		.sheet :global(.chips button:hover) { border-image: var(--pl-stone-lit); color: var(--capo-gold-light); }
		.sheet :global(.chips button.on:hover), .sheet :global(.go:hover) { border-image: var(--pl-gold-lit); color: var(--capo-ink-deep); }
	}
	/* the smallest pop-out: the plate's rim lies over its own margin, and the list has the room */
	@media (max-height: 300px) {
		.sheet { border-width: 14px 18px; }
		header { height: 28px; margin: 0 0 4px; }
		.sheet :global(.now) { display: none; }
		.sheet :global(.chips button) { height: 40px; }
		.sheet :global(.go) { height: 38px; }
		footer { padding-top: 6px; }
	}
	@media (prefers-reduced-motion: reduce) {
		.sheet { animation: none; }
	}
</style>
