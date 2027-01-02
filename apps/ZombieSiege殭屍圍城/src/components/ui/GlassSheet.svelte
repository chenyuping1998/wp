<script lang="ts">
	/**
	 * The one shell of everything the bet bar opens: autoplay, stake list, menu, settings, game rules, pay table. It is the
	 * bar's own glass (ui/GlassBar.svelte): a dark pane with the white hairline, leaning towards the middle of the screen
	 * like the tile under it, accent labels, white figures. Chips (`.gs-chips`), rows (`.gs-row`) and the one solid button
	 * (`.gs-go`) are styled here so no panel has its own.
	 *
	 * `place`   bet / auto stand on the spin tile, menu on the menu button, centre is a page over the dimmed game, notice a short word there
	 * `live`    the bar stays usable under it (autoplay and the menu: the bar's own backdrop closes them)
	 */
	import { onMount, tick, type Snippet } from 'svelte';
	import { stateUrlDerived } from 'state-shared';
	import { zIndex } from 'constants-shared/zIndex';

	import { sheetBox, type SheetPlace } from '../../game/barSheets.svelte';
	import { BAR_FONT } from '../../game/fonts';
	import { GLASS_BAR } from '../../game/glassBar';
	import { gameText, trackingFor } from '../../game/i18nText';

	type Props = {
		title: string;
		place: SheetPlace;
		live?: boolean;
		onclose: () => void;
		/** pages the menu opened have a way back to it */
		onback?: () => void;
		/** the value in use, over the list and never scrolled away */
		now?: Snippet;
		children: Snippet;
		foot?: Snippet;
	};
	const props: Props = $props();

	const rtl = stateUrlDerived.lang() === 'ar' ? 'rtl' : undefined;
	let view = $state({ width: window.innerWidth, height: window.innerHeight });
	const box = $derived(sheetBox(props.place, view));
	const low = $derived(view.height < 500);

	let sheet = $state<HTMLDivElement>();
	let body = $state<HTMLDivElement>();
	let size = $state({ w: 0, h: 0 });

	// ── the pane: GlassBar's leaning quad, drawn at the sheet's own size ──
	const LEAN = { bet: -1, auto: -1, menu: 1, centre: 0, notice: 0 } as const;
	const pane = $derived.by(() => {
		const { w, h } = size;
		if (!w || !h) return '';
		const lean = LEAN[props.place];
		const t = lean === 0 ? 0 : low ? 6 : 12;
		const r = low ? 14 : 20;
		const q = lean >= 0
			? [[1, 1], [w - 1, 1 + t], [w - 1, h - 1 - t * 0.45], [1, h - 1]]
			: [[1, 1 + t], [w - 1, 1], [w - 1, h - 1], [1, h - 1 - t * 0.45]];
		const cut = (c: number[], to: number[]) => {
			const L = Math.hypot(to[0] - c[0], to[1] - c[1]);
			return `${(c[0] + ((to[0] - c[0]) / L) * r).toFixed(2)} ${(c[1] + ((to[1] - c[1]) / L) * r).toFixed(2)}`;
		};
		return q.map((c, i) => `${i ? 'L' : 'M'}${cut(c, q[(i + 3) % 4])}Q${c[0]} ${c[1]} ${cut(c, q[(i + 1) % 4])}`).join('') + 'Z';
	});

	// ── more below: the list fades out at its foot until its end is reached ──
	let more = $state(false);
	const look = () => (more = !!body && body.scrollHeight - body.scrollTop - body.clientHeight > 4);
	$effect(() => {
		if (!sheet || !body) return;
		const see = new ResizeObserver(() => {
			size = { w: sheet!.offsetWidth, h: sheet!.offsetHeight };
			look();
		});
		see.observe(sheet);
		see.observe(body);
		if (body.firstElementChild) see.observe(body.firstElementChild);
		return () => see.disconnect();
	});

	// A finger opens the panel on the control's pointerup; the browser then sends that same tap's compatibility `click` to
	// whatever is under the finger by then (self-check 2026-11-14 [194]). Clicks inside that window belong to the opening tap.
	const GHOST_CLICK_MS = 350;
	const openedAt = performance.now();
	const dropGhostClick = (e: MouseEvent) => {
		// a key press on a button is a click with no pointer behind it
		if (performance.now() - openedAt >= GHOST_CLICK_MS || e.detail === 0) return;
		e.stopPropagation();
		e.preventDefault();
	};
	onMount(() => void tick().then(() => sheet?.contains(document.activeElement) || sheet?.focus({ preventScroll: true })));
	const keys = (e: KeyboardEvent) => {
		if (e.key === 'Escape') {
			e.preventDefault();
			props.onclose();
		} else if (e.key === 'Tab' && sheet) {
			const stops = [...sheet.querySelectorAll<HTMLElement>('button:not(:disabled), input')];
			const from = stops.indexOf(document.activeElement as HTMLElement);
			if (e.shiftKey ? from <= 0 : from === stops.length - 1) {
				e.preventDefault();
				stops.at(e.shiftKey ? -1 : 0)?.focus();
			}
		}
	};
</script>

<svelte:window onresize={() => (view = { width: window.innerWidth, height: window.innerHeight })} onkeydown={keys} />

<div
	class="layer"
	class:page={props.place === 'centre' || props.place === 'notice'}
	class:low
	style:z-index={zIndex.modal}
	style:zoom={box.zoom}
	style:--gs-accent={GLASS_BAR.accent}
	style:--gs-panel={GLASS_BAR.panel}
	style:--gs-font={BAR_FONT}
	style:--gs-track={`${trackingFor(1.2)}px`}
	dir={rtl}
	role="presentation"
	onclickcapture={dropGhostClick}
>
	{#if !props.live}
		<button type="button" class="beside" tabindex="-1" aria-label={gameText('close')} onclick={props.onclose}></button>
	{/if}
	<div
		class="sheet"
		bind:this={sheet}
		role="dialog"
		aria-modal={!props.live}
		aria-label={props.title}
		tabindex="-1"
		style:left={`${box.left}px`}
		style:width={`${box.width}px`}
		style:bottom={box.bottom === null ? undefined : `${box.bottom}px`}
		style:max-height={`${box.height}px`}
	>
		<svg class="pane" width={size.w} height={size.h} aria-hidden="true">
			<defs>
				<linearGradient id={`gs-sheen-${props.place}`} x1="0" y1="0" x2="0" y2="1">
					<stop offset="0" stop-color="#fff" stop-opacity="0.11" /><stop offset="0.3" stop-color="#fff" stop-opacity="0" />
				</linearGradient>
			</defs>
			<path d={pane} fill={GLASS_BAR.panel} fill-opacity="0.975" />
			<path d={pane} fill={`url(#gs-sheen-${props.place})`} />
			<path d={pane} fill="none" stroke="#000" stroke-opacity="0.28" stroke-width="4.6" />
			<path d={pane} fill="none" stroke="#fff" stroke-opacity="0.72" stroke-width="1.8" />
		</svg>
		<header>
			{#if props.onback}
				<button type="button" class="key" aria-label={gameText('back')} onclick={props.onback}>
					<svg viewBox="-20 -20 40 40" aria-hidden="true"><path d="M6 -12 L-6 0 L6 12" /></svg>
				</button>
			{/if}
			<h2>{props.title}</h2>
			<button type="button" class="key" aria-label={gameText('close')} onclick={props.onclose}>
				<svg viewBox="-20 -20 40 40" aria-hidden="true"><path d="M-10 -10 L10 10 M10 -10 L-10 10" /></svg>
			</button>
		</header>
		{#if props.now}<div class="now">{@render props.now()}</div>{/if}
		<div class="body" class:more bind:this={body} onscroll={look}><div class="content">{@render props.children()}</div></div>
		{#if props.foot}<footer>{@render props.foot()}</footer>{/if}
	</div>
</div>

<style lang="scss">
	@keyframes sheet-in {
		from { opacity: 0; }
	}
	.layer { position: fixed; inset: 0; pointer-events: none; font-family: var(--gs-font); font-weight: 700; color: #fff; text-align: start; }
	.beside { position: absolute; inset: 0; width: 100%; height: 100%; padding: 0; border: 0; background: transparent; pointer-events: auto; }
	.page { display: flex; align-items: center; }
	.page .beside { background: rgba(4, 7, 11, 0.62); }
	.sheet {
		position: absolute;
		display: flex;
		flex-direction: column;
		box-sizing: border-box;
		padding: 18px 18px 18px;
		pointer-events: auto;
		outline: none;
		isolation: isolate;
		user-select: none;
		-webkit-user-select: none;
		/* as the bar's own feedback: a fade, nothing slides or scales */
		animation: sheet-in 0.09s ease-out;
	}
	.pane { position: absolute; inset: 0; z-index: -1; overflow: visible; }

	header { display: flex; align-items: center; gap: 10px; min-height: 36px; margin-bottom: 12px; flex: none; }
	h2 {
		flex: 1;
		min-width: 0;
		margin: 0;
		font: 800 18px/1.2 var(--gs-font);
		letter-spacing: var(--gs-track);
		text-transform: uppercase;
		color: var(--gs-accent);
	}
	/* the bar's small square button */
	.key {
		flex: none;
		display: grid;
		place-items: center;
		width: 36px;
		height: 36px;
		padding: 0;
		position: relative;
		border: 1.6px solid #ffffffb8;
		border-radius: 10px;
		background: #04070b42;
		color: #fff;
		cursor: pointer;
	}
	/* a finger gets 44 px */
	.key::after { content: ''; position: absolute; inset: -6px; }
	.key svg { width: 22px; height: 22px; }
	.key path { fill: none; stroke: currentColor; stroke-width: 4.4; stroke-linecap: round; stroke-linejoin: round; }
	:global([dir='rtl']) .key:first-child svg { transform: scaleX(-1); }

	.body { min-height: 0; overflow-y: auto; overscroll-behavior: contain; -webkit-overflow-scrolling: touch; touch-action: pan-y; scrollbar-width: none; margin: 0 -4px; padding: 2px 4px; }
	.body::-webkit-scrollbar { display: none; }
	.body.more { -webkit-mask-image: linear-gradient(#000 calc(100% - 44px), #0000); mask-image: linear-gradient(#000 calc(100% - 44px), #0000); }
	.page .body { scrollbar-width: thin; scrollbar-color: var(--gs-accent) #ffffff1a; margin-inline-end: -12px; padding-inline-end: 12px; }
	.page .body::-webkit-scrollbar { display: block; width: 6px; }
	.page .body::-webkit-scrollbar-track { background: #ffffff1a; border-radius: 3px; }
	.page .body::-webkit-scrollbar-thumb { background: var(--gs-accent); border-radius: 3px; }
	footer { flex: none; padding-top: 14px; }
	.now { flex: none; }

	/* what is set now: a label and its figure, as BET on the bar */
	.sheet :global(.gs-now) { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; margin: 0 0 12px; font-size: 13px; line-height: 1.2; letter-spacing: 0.02em; color: #ffffffb8; }
	.sheet :global(.gs-now strong) { font-size: 28px; line-height: 1; font-weight: 900; letter-spacing: 0; color: #fff; font-variant-numeric: tabular-nums; }

	.sheet :global(.gs-chips) { display: grid; grid-template-columns: repeat(var(--cols, 4), minmax(0, 1fr)); gap: 8px; }
	.sheet :global(.gs-chips button),
	.sheet :global(.gs-row) {
		box-sizing: border-box;
		min-height: 46px;
		margin: 0;
		padding: 0 4px;
		border: 1.6px solid #ffffff5c;
		border-radius: 12px;
		background: #04070b42;
		color: #fff;
		font: 800 17px/1.1 var(--gs-font);
		font-variant-numeric: tabular-nums;
		cursor: pointer;
	}
	/* a row: glyph, name, where it leads */
	.sheet :global(.gs-row) { display: flex; align-items: center; gap: 14px; width: 100%; min-height: 50px; padding: 0 14px; text-align: start; }
	.sheet :global(.gs-row > i) { width: 30px; height: 30px; flex: none; }
	.sheet :global(.gs-row > span) { flex: 1; min-width: 0; }
	.sheet :global(.gs-row > svg) { width: 16px; height: 16px; flex: none; fill: none; stroke: currentColor; stroke-width: 5; stroke-linecap: round; stroke-linejoin: round; opacity: 0.6; }
	:global([dir='rtl'] .gs-row > svg) { transform: scaleX(-1); }
	.sheet :global(.gs-rows) { display: grid; gap: 8px; }

	.sheet :global(.gs-chips button.on) { border-color: var(--gs-accent); background: color-mix(in srgb, var(--gs-accent) 18%, #04070b); color: var(--gs-accent); }
	.sheet :global(.gs-go) {
		display: block;
		width: 100%;
		height: 50px;
		padding: 0 12px;
		border: 0;
		border-radius: 14px;
		background: var(--gs-accent);
		color: #0a0d12;
		font: 900 18px/1 var(--gs-font);
		letter-spacing: var(--gs-track);
		cursor: pointer;
	}
	.sheet :global(button:focus-visible) { outline: 2px solid #fff; outline-offset: 2px; }
	.sheet :global(.gs-line) { height: 1px; margin: 14px 0 10px; background: #ffffff2e; }

	/* the bar's feedback: colour only */
	@media (hover: hover) {
		.key:hover,
		.sheet :global(.gs-chips button:hover),
		.sheet :global(.gs-row:hover) { border-color: var(--gs-accent); color: var(--gs-accent); }
		.sheet :global(.gs-go:hover) { background: #fff; }
	}
	.key:active,
	.sheet :global(.gs-chips button:active),
	.sheet :global(.gs-row:active) { color: #9aa3ab; background: #04070ba8; }
	.sheet :global(.gs-go:active) { background: color-mix(in srgb, var(--gs-accent) 70%, #000); }

	/* pop-outs and phones held sideways */
	.low {
		.sheet { padding: 12px 14px 12px; }
		header { min-height: 30px; margin-bottom: 8px; }
		h2 { font-size: 15px; }
		.key { width: 30px; height: 30px; border-radius: 8px; }
		.key svg { width: 18px; height: 18px; }
		footer { padding-top: 8px; }
		.sheet :global(.gs-now) { margin-bottom: 8px; font-size: 12px; }
		.sheet :global(.gs-now strong) { font-size: 20px; }
		.sheet :global(.gs-chips) { gap: 6px; }
		.sheet :global(.gs-rows) { gap: 6px; }
		.sheet :global(.gs-chips button) { min-height: 36px; font-size: 15px; border-radius: 10px; }
		.sheet :global(.gs-row) { min-height: 38px; font-size: 15px; border-radius: 10px; }
		.sheet :global(.gs-row > i) { width: 24px; height: 24px; }
		.sheet :global(.gs-go) { height: 38px; font-size: 15px; border-radius: 11px; }
		.sheet :global(.gs-line) { margin: 8px 0 4px; }
	}
	/* Stake's 400x225 pop-out: everything in view, the lit chip says what is set */
	@media (max-height: 300px) {
		.low {
			.sheet { padding: 8px 12px 9px; }
			header { min-height: 28px; margin-bottom: 5px; }
			.key { width: 28px; height: 28px; }
			.now { display: none; }
			footer { padding-top: 6px; }
			.sheet :global(.gs-chips) { gap: 5px; }
			.sheet :global(.gs-rows) { gap: 5px; }
			.sheet :global(.gs-chips button) { min-height: 32px; }
			.sheet :global(.gs-row) { min-height: 34px; }
			.sheet :global(.gs-go) { height: 34px; }
			.sheet :global(.gs-line) { margin: 5px 0 0; background: none; }
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.sheet { animation: none; }
	}
</style>
