<script lang="ts">
	/**
	 * The frame both info panels sit in (game rules and the pay table).
	 * HOT LAP (2026-12-22): asphalt panel, aluminium hairline, sodium orange; the head is the garage
	 * with a hazard block at each side.
	 *
	 * Head: the garage from the loading page, with
	 * the title set straight on it (no plate under the title). Under it an
	 * optional chapter row that scrolls the body to a section. Only the body
	 * scrolls, so the title and the chapter row stay put without `position:
	 * sticky` — which an `overflow: hidden` ancestor silently breaks.
	 *
	 * The section styles (.fi-card, .fi-cells, .fi-split ...) live here as
	 * globals scoped under .fi-shell so the two panels cannot drift apart.
	 */
	import type { Snippet } from 'svelte';
	import assets from '../../game/assets';

	type Chapter = { id: string; label: string };
	type Props = {
		title: string;
		kicker: string;
		chapters?: Chapter[];
		children: Snippet;
	};

	const props: Props = $props();

	const src = (key: keyof typeof assets) => (assets[key] as { src?: string } | undefined)?.src ?? '';
	const hall = src('hlInfoHead');

	// Popup renders its children twice (once outside the overlay), so an id
	// would exist twice in the document: look the section up from the button
	// that was pressed instead.
	const jump = (event: MouseEvent, id: string) => {
		const shell = (event.currentTarget as HTMLElement).closest('.fi-shell');
		shell?.querySelector(`[data-chapter="${id}"]`)?.scrollIntoView({ block: 'start', behavior: 'smooth' });
	};

	// 12-12 polish (user: the game info interface needs more polish): the chapter being read lights up in the row,
	// a thin wine-to-moon rule under the row shows how far down the body is, and the body fades out at the bottom
	// while there is more to read. Each instance reads its own body (Popup renders the children twice).
	let body = $state<HTMLDivElement | null>(null);
	let progress = $state(0);
	let current = $state('');
	let more = $state(false);
	const track = () => {
		if (!body) return;
		const span = body.scrollHeight - body.clientHeight;
		progress = span > 0 ? Math.min(1, body.scrollTop / span) : 1;
		more = span - body.scrollTop > 8;
		const top = body.getBoundingClientRect().top;
		let seen = props.chapters?.[0]?.id ?? '';
		for (const c of props.chapters ?? []) {
			const el = body.querySelector(`[data-chapter="${c.id}"]`);
			if (el && el.getBoundingClientRect().top - top < body.clientHeight * 0.35) seen = c.id;
		}
		current = seen;
	};
	$effect(() => {
		if (!body) return;
		track();
		const ro = new ResizeObserver(track);
		ro.observe(body);
		return () => ro.disconnect();
	});
</script>

<div class="fi-shell">
	<header class="fi-head" style={hall ? `--hall: url("${hall}")` : ''}>
		<span class="fi-hazard left"></span>
		<span class="fi-hazard right"></span>
		<div class="fi-titles">
			<div class="fi-kicker"><span></span>{props.kicker}<span></span></div>
			<h2>{props.title}</h2>
		</div>
	</header>

	{#if props.chapters?.length}
		<nav class="fi-nav">
			{#each props.chapters as chapter (chapter.id)}
				<button type="button" class:active={current === chapter.id} aria-current={current === chapter.id ? 'true' : undefined} onclick={(event) => jump(event, chapter.id)}>{chapter.label}</button>
			{/each}
		</nav>
	{/if}
	<div class="fi-progress" aria-hidden="true"><span style:transform={`scaleX(${progress})`}></span></div>

	<div class="fi-body" class:more bind:this={body} onscroll={track}>
		{@render props.children()}
	</div>
</div>

<style lang="scss">
	@keyframes fiIn {
		from {
			opacity: 0;
			transform: translateY(12px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	.fi-shell {
		/* asphalt, aluminium and sodium orange (names kept from the base build) */
		--panel: #17191d;
		--edge: #6d747d;
		--card: #202329;
		--cell: #2a2e35;
		--cellEdge: #3c424b;
		--accent: #ffb066;
		--accentHi: #fff4e6;
		--wine: #d9480f;
		--wineHi: #ff8a26;
		--moon: #ffcf4a;
		--muted: #a4abb4;
		--ink: #dfe3e7;

		/* above the Popup's full-screen click-to-close layer (z-index 2), or the
		   overlay swallows wheel/touch events and the body cannot scroll */
		position: relative;
		z-index: 100;
		display: flex;
		flex-direction: column;
		width: min(42rem, calc(100dvw - 16px));
		max-height: min(86dvh, 54rem);
		overflow: clip;
		box-sizing: border-box;
		background: var(--panel);
		border: 1px solid var(--edge);
		border-radius: 4px;
		box-shadow:
			0 16px 48px #000a,
			0 0 0 4px #0b0c0e,
			0 0 0 5px #ff7a1a66;
		color: var(--ink);
		text-align: left;
		animation: fiIn 0.3s cubic-bezier(0.22, 1, 0.36, 1) both;
	}

	/* ── head: the castle hall between its curtains ─────────────────────────── */
	.fi-head {
		position: relative;
		flex: none;
		display: flex;
		align-items: center;
		justify-content: center;
		height: 6.4rem;
		overflow: hidden;
		background:
			linear-gradient(180deg, #17191d33 0%, #17191d88 45%, var(--panel) 100%),
			var(--hall, none) center 30% / cover no-repeat,
			var(--cell);
		/* the wine rule every panel in this game carries (free_spins_sign) */
		border-bottom: 2px solid var(--wine);
	}

	.fi-hazard {
		position: absolute;
		bottom: 0;
		width: 5.4rem;
		height: 0.7rem;
		background: repeating-linear-gradient(-55deg, #ff8a26 0 0.55rem, #17191d 0.55rem 1.1rem);

		&.left {
			left: 0;
		}
		&.right {
			right: 0;
			transform: scaleX(-1);
		}
	}

	.fi-titles {
		position: relative;
		padding: 0 4.6rem;
		text-align: center;
	}

	.fi-kicker {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.6rem;
		font: 800 0.68rem/1.2 'Nunito', 'Segoe UI', Arial, sans-serif;
		letter-spacing: 0.26em;
		color: var(--accent);
		text-shadow: 0 0 6px #0b0c0e, 0 0 2px #0b0c0e;

		span {
			width: 1.4rem;
			height: 2px;
			background: var(--wine);
		}
	}

	/* `:global(.pop-up-wrap ...)` + !important: the platform skin in
	   Modals.svelte paints every popup heading cream with !important, and its
	   selector outranks a plain scoped one. */
	:global(.pop-up-wrap .fi-shell .fi-titles h2) {
		margin: 0.25rem 0 0;
		font-size: 1.85rem;
		line-height: 1.1;
		letter-spacing: 0.04em !important;
		color: var(--accentHi) !important;
		text-shadow:
			0 0 3px #0b0c0e,
			0 0 14px #0b0c0e,
			0 2px 0 #d9480f !important;
	}

	/* ── chapter row ────────────────────────────────────────────────────────── */
	/* WRAPS, never scrolls sideways (2026-11-16, user: the chips past the right
	   edge could not be reached). It was one row with overflow-x and a hidden
	   scrollbar: a mouse wheel scrolls vertically, so on desktop the last chips
	   were simply gone. Every chip is on screen now, in as many rows as it takes. */
	.fi-nav {
		flex: none;
		display: flex;
		flex-wrap: wrap;
		justify-content: center;
		gap: 0.35rem;
		padding: 0.5rem 0.9rem;
		background: var(--cell);
		border-bottom: 1px solid var(--cellEdge);

		button {
			flex: none;
			min-height: 1.8rem;
			padding: 0 0.7rem;
			border: 1px solid var(--cellEdge);
			border-radius: 3px;
			background: var(--card);
			color: var(--accent);
			font: 800 0.7rem/1 'Nunito', 'Segoe UI', Arial, sans-serif;
			letter-spacing: 0.06em;
			text-transform: uppercase;
			white-space: nowrap;
			cursor: pointer;
			transition:
				border-color 0.15s ease,
				color 0.15s ease;

			&:active {
				border-color: var(--accent);
				color: var(--accentHi);
			}
		}
	}

	/* hover only where there is a real pointer: on touch it sticks after the tap */
	@media (hover: hover) {
		.fi-nav button:hover {
			border-color: var(--edge);
			color: var(--accentHi);
		}
	}
	/* the chapter being read (12-12): wine fill, moon-silver text */
	.fi-nav button.active {
		border-color: var(--wineHi);
		background: color-mix(in srgb, var(--wine) 85%, #fff);
		color: #fff;
	}
	.fi-nav button:focus-visible {
		outline: 2px solid var(--accentHi);
		outline-offset: 2px;
	}

	/* how far down the body is (12-12) */
	.fi-progress {
		flex: none;
		height: 2px;
		background: var(--cell);
		span {
			display: block;
			height: 100%;
			background: linear-gradient(90deg, var(--wineHi), var(--wine) 55%, var(--edge));
			transform-origin: left center;
			transition: transform 0.12s linear;
		}
	}

	/* more to read below: the last lines fade into the panel */
	.fi-body.more {
		mask-image: linear-gradient(180deg, #000 calc(100% - 2.6rem), transparent);
		-webkit-mask-image: linear-gradient(180deg, #000 calc(100% - 2.6rem), transparent);
	}

	/* the sections rise in one after another when the panel opens (12-12) */
	.fi-body :global(.fi-card) {
		animation: fiIn 0.38s cubic-bezier(0.22, 1, 0.36, 1) backwards;
	}
	.fi-body :global(.fi-card:nth-child(2)) { animation-delay: 0.05s; }
	.fi-body :global(.fi-card:nth-child(3)) { animation-delay: 0.1s; }
	.fi-body :global(.fi-card:nth-child(4)) { animation-delay: 0.15s; }
	.fi-body :global(.fi-card:nth-child(n + 5)) { animation-delay: 0.2s; }
	@media (prefers-reduced-motion: reduce) {
		.fi-shell,
		.fi-body :global(.fi-card) {
			animation: none;
		}
		.fi-progress span {
			transition: none;
		}
	}

	/* ── body ───────────────────────────────────────────────────────────────── */
	.fi-body {
		flex: 1 1 auto;
		min-height: 0;
		display: flex;
		flex-direction: column;
		gap: 0.7rem;
		padding: 0.9rem 1rem 1.1rem;
		overflow-y: auto;
		-webkit-overflow-scrolling: touch;
		overscroll-behavior: contain;
		scrollbar-color: var(--edge) var(--cell);

		&::-webkit-scrollbar {
			width: 6px;
		}
		&::-webkit-scrollbar-track {
			background: var(--cell);
		}
		&::-webkit-scrollbar-thumb {
			background: var(--edge);
			border-radius: 3px;
		}
	}

	/* ── shared section pieces ──────────────────────────────────────────────── */
	.fi-body :global(.fi-card) {
		flex: none;
		padding: 0.85rem 1rem 0.95rem;
		border-radius: 4px;
		background: var(--card);
		border: 1px solid var(--cellEdge);
		box-shadow: 0 2px 8px #0004;
		scroll-margin-top: 0.4rem;
	}

	:global(.pop-up-wrap .fi-shell .fi-card h3) {
		display: flex;
		align-items: center;
		gap: 0.55rem;
		margin: 0 0 0.5rem;
		font-size: 1.08rem;
		line-height: 1.2;
		letter-spacing: 0.04em !important;
		color: var(--accentHi) !important;
		text-shadow: none !important;
	}

	/* the heading's mark: a slanted lane dash */
	:global(.pop-up-wrap .fi-shell .fi-card h3::before) {
		content: '';
		flex: none;
		width: 0.42rem;
		height: 0.95rem;
		transform: skewX(-18deg);
		background: var(--wine);
		box-shadow: 0 0 0 1px var(--edge);
	}

	.fi-body :global(.fi-card p) {
		margin: 0;
		font-size: 0.88rem;
		line-height: 1.55;
		color: var(--ink);
	}

	.fi-body :global(.fi-card p + p),
	.fi-body :global(.fi-card ul + p),
	.fi-body :global(.fi-card div + p) {
		margin-top: 0.55rem;
	}

	.fi-body :global(.fi-card strong) {
		color: var(--accentHi);
	}

	.fi-body :global(.fi-note) {
		font-size: 0.78rem !important;
		color: var(--muted) !important;
	}

	/* a row of dark cells with a big figure in each, as on the feature menu */
	.fi-body :global(.fi-cells) {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(6.2rem, 1fr));
		gap: 0.45rem;
		margin: 0.1rem 0 0.6rem;
	}

	.fi-body :global(.fi-cell) {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.15rem;
		min-width: 0;
		padding: 0.5rem 0.4rem;
		border-radius: 3px;
		background: var(--cell);
		border: 1px solid var(--cellEdge);
		text-align: center;
	}

	.fi-body :global(.fi-cell small) {
		font: 800 0.62rem/1.2 'Nunito', 'Segoe UI', Arial, sans-serif;
		letter-spacing: 0.14em;
		text-transform: uppercase;
		color: var(--muted);
	}

	.fi-body :global(.fi-cell b) {
		font: 400 1.25rem/1.15 var(--gb-display-font);
		color: var(--accentHi);
		white-space: nowrap;
	}

	/* the moon's gold is spent on the moon only */
	.fi-body :global(.fi-cell.moon b),
	.fi-body :global(.fi-moon) {
		color: var(--moon);
	}

	/* a picture beside its paragraph */
	.fi-body :global(.fi-split) {
		display: grid;
		grid-template-columns: 5.2rem 1fr;
		align-items: center;
		gap: 0.85rem;
	}

	.fi-body :global(.fi-split + .fi-split) {
		margin-top: 0.6rem;
		padding-top: 0.6rem;
		border-top: 1px solid var(--cellEdge);
	}

	.fi-body :global(.fi-art) {
		width: 5.2rem;
		height: 5.2rem;
		border-radius: 4px;
		background: radial-gradient(circle at 50% 42%, #3a4048 0%, var(--cell) 72%);
		border: 1px solid var(--cellEdge);
		object-fit: contain;
		box-sizing: border-box;
	}

	/* small pills: wheel values, prices */
	.fi-body :global(.fi-chips) {
		display: flex;
		flex-wrap: wrap;
		gap: 0.35rem;
		margin-top: 0.55rem;
	}

	.fi-body :global(.fi-chip) {
		padding: 0.22rem 0.6rem;
		border-radius: 3px;
		background: var(--cell);
		border: 1px solid var(--cellEdge);
		font: 800 0.8rem/1.2 'Nunito', 'Segoe UI', Arial, sans-serif;
		color: var(--accentHi);
		white-space: nowrap;
	}

	.fi-body :global(.fi-chip.wine) {
		border-color: var(--wine);
		background: var(--wine);
		color: #fff;
	}

	.fi-body :global(.fi-foot) {
		flex: none;
		margin: 0.2rem 0 0;
		padding-top: 0.7rem;
		border-top: 1px solid var(--cellEdge);
		font-size: 0.72rem;
		line-height: 1.5;
		text-align: center;
		color: var(--muted);
	}

	/* Popout S and landscape phones: the hall is decoration, the text is not */
	@media (max-height: 460px) {
		.fi-shell {
			max-height: calc(100dvh - 12px);
		}
		.fi-head {
			height: 3.4rem;
		}
		.fi-kicker {
			display: none;
		}
		.fi-nav {
			display: none;
		}
		:global(.pop-up-wrap .fi-shell .fi-titles h2) {
			margin: 0;
			font-size: 1.35rem;
		}
	}

	@media (max-width: 500px) {
		.fi-hazard {
			width: 3.4rem;
		}
		.fi-titles {
			padding: 0 3.4rem;
		}
		.fi-body {
			padding: 0.8rem 0.7rem 1rem;
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.fi-shell {
			animation: none;
		}
	}
</style>
