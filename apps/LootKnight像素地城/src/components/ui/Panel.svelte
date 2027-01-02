<script lang="ts">
	/**
	 * What every menu of the game stands in (12-26): a framed plate with its title on a ribbon, all on the page's dots
	 * (game/pageDot.svelte.ts). `book`: the adventurer's handbook of the rules and the pay table, an open book whose text
	 * runs from page to page and is turned over; on a phone or in a pop-out it is one page that scrolls.
	 */
	import { tick, type Snippet } from 'svelte';
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';

	import '../../game/pixelFrames';
	import { page } from '../../game/pageDot.svelte';
	import { popupGhost } from './popupGhost';
	import KitArt from './KitArt.svelte';

	type Props = { title: string; onclose: () => void; book?: boolean; persistent?: boolean; over?: number; wide?: number; /** dots high: it takes them all, and its content shares them out */ high?: number; dot?: number; dir?: 'rtl' | 'ltr'; children: Snippet };
	/** `over`: above the menus by this much; `persistent`: only what is in it closes it */
	const props: Props = $props();
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();

	const leaves = $derived(!!props.book && page.shape === 'land');
	let body = $state<HTMLElement>();
	let at = $state(0);
	let count = $state(1);
	const spread = (node: HTMLElement) => node.clientWidth + parseFloat(getComputedStyle(node).columnGap || '0');
	const reckon = () => {
		if (!body || !leaves) return;
		count = Math.max(1, Math.round((body.scrollWidth + parseFloat(getComputedStyle(body).columnGap || '0')) / spread(body)));
		turn(Math.min(at, count - 1), false);
	};
	const turn = (to: number, sound = true) => {
		if (!body || to < 0 || to >= count) return;
		if (sound && to !== at) eventEmitter.broadcast({ type: 'soundPressGeneral' });
		at = to;
		body.scrollLeft = to * spread(body) * (props.dir === 'rtl' ? -1 : 1);
	};
	// Popup renders its children twice: the copy off screen (popupGhost) must not take `body`
	const hold = (node: HTMLElement) => {
		if (!node.closest('.top-layer')) return;
		body = node;
		const seen = new ResizeObserver(reckon);
		seen.observe(node);
		void tick().then(reckon);
		void document.fonts?.ready.then(reckon);
		return { destroy: () => seen.disconnect() };
	};
	const onkeydown = (e: KeyboardEvent) => {
		const step = { ArrowRight: 1, PageDown: 1, ArrowLeft: -1, PageUp: -1 }[e.key];
		if (leaves && step) turn(at + step * (props.dir === 'rtl' && e.key.startsWith('Arrow') ? -1 : 1));
	};
	let wheeled = 0;
	const onwheel = (e: WheelEvent) => {
		if (!leaves || performance.now() - wheeled < 320 || Math.abs(e.deltaY) < 8) return;
		wheeled = performance.now();
		turn(at + Math.sign(e.deltaY));
	};
</script>

<svelte:window {onkeydown} />

<Popup zIndex={zIndex.modal + (props.over ?? 0)} persistent={props.persistent} onclose={props.onclose}>
	<div class="panel" class:book={props.book} class:leaves class:fill={!!props.high} use:popupGhost dir={props.dir} style:--d={`${props.dot ?? page.dot}px`} style:--high={props.high} style:--wide={props.wide ?? 420} {onwheel}>
		<h2><span>{props.title}</span></h2>
		{#if leaves}<i class="leaf"></i><i class="leaf"></i>{/if}
		<!-- svelte-ignore a11y_no_noninteractive_tabindex (a scrolling region has to take the keyboard) -->
		<div class="body" use:hold tabindex={props.book ? 0 : undefined}>{@render props.children()}</div>
		{#if leaves && count > 1}
			<nav>
				<button type="button" aria-label="‹" disabled={at === 0} onclick={() => turn(at - 1)}><KitArt name={at === 0 ? 'ic_left_off' : 'ic_left'} /></button>
				<span>{at + 1} / {count}</span>
				<button type="button" aria-label="›" disabled={at === count - 1} onclick={() => turn(at + 1)}><KitArt name={at === count - 1 ? 'ic_right_off' : 'ic_right'} /></button>
			</nav>
		{/if}
	</div>
</Popup>

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	@keyframes arrive {
		0% { transform: translateY(dots(26)); opacity: 0; }
		55% { transform: translateY(dots(-3)); opacity: 1; }
		100% { transform: none; }
	}
	.panel {
		/* over Popup's click-to-close layer */
		position: relative;
		z-index: 100;
		box-sizing: border-box;
		width: min(100vw, calc(var(--d) * var(--wide)));
		max-height: 100vh;
		display: flex;
		flex-direction: column;
		border: dots(24) solid transparent;
		border-image: var(--pl-panel);
		image-rendering: pixelated;
		color: var(--capo-bone);
		font: 400 max(12px, dots(5.334)) / 1.36 var(--gb-body-font);
		animation: arrive 0.26s cubic-bezier(0.2, 0.9, 0.3, 1) both;
	}
	/* the title's ribbon lies over the frame's upper edge */
	h2 {
		flex: none;
		align-self: center;
		box-sizing: border-box;
		min-width: dots(150);
		max-width: 100%;
		height: dots(24);
		margin: dots(-21) 0 dots(5);
		border: solid transparent;
		border-width: 0 dots(26);
		border-image: var(--pl-ribbon);
		text-align: center;
		font: 700 dots(10) / #{dots(19)} var(--hm-title-font);
		text-transform: uppercase;
		white-space: nowrap;
		color: var(--capo-bone);
		text-shadow: var(--d) var(--d) 0 #681d36;
	}
	.body {
		min-height: 0;
		overflow: hidden auto;
		overscroll-behavior: contain;
		outline: none;
		margin: 0 dots(-12) dots(-12);
	}

	.fill { height: min(100vh, calc(var(--d) * var(--high))); .body { flex: 1; } }

	/* ── the handbook ── */
	.book .body {
		box-sizing: border-box;
		width: auto;
		padding: dots(4) dots(2);
		border: dots(12) solid transparent;
		border-image: var(--pl-paper);
		border-image-width: dots(20);
		color: var(--capo-ink-deep);
	}
	.book { width: min(100vw, dots(212)); height: 96vh; }
	.leaves {
		width: dots(500);
		height: dots(322);
		.leaf {
			position: absolute;
			top: dots(4);
			bottom: dots(6);
			width: 50%;
			box-sizing: border-box;
			border: dots(20) solid transparent;
			border-image: var(--pl-paper);
			left: dots(-10);
			& + .leaf { left: auto; right: dots(-10); }
		}
		h2 { position: relative; z-index: 1; }
		.body {
			position: relative;
			/* (columns break only at a height that is told) */
			flex: none;
			height: dots(240);
			overflow: hidden;
			margin: dots(8) dots(4) dots(18);
			padding: 0;
			border: 0;
			columns: 2;
			column-gap: dots(48);
			column-fill: auto;
		}
		nav {
			position: absolute;
			left: 50%;
			bottom: dots(-19);
			transform: translateX(-50%);
			display: flex;
			align-items: center;
			gap: dots(6);
			height: dots(22);
			box-sizing: border-box;
			border: dots(4) solid transparent;
			border-width: 0 dots(12);
			border-image: var(--pl-stone);
			border-image-width: dots(9) dots(10);
			font: 700 dots(6.667) / 1 var(--hm-title-font);
			white-space: nowrap;
		}
		nav button { display: flex; padding: dots(5) dots(6); border: 0; background: none; cursor: pointer; &:disabled { cursor: default; } &:focus-visible { outline: var(--d) solid var(--capo-gold-light); } }
	}
	@media (prefers-reduced-motion: reduce) {
		.panel { animation: none; }
	}
</style>
