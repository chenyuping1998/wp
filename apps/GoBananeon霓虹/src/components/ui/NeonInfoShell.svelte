<script lang="ts">
	/**
	 * The frame both info panels sit in (game rules and the pay table), in
	 * the bar's graphite and gold, with the club's neon magenta as the second colour — the palette the bar and
	 * ModalBuyBonus already share, so the three read as one product.
	 *
	 * Head: the game's own street, as on the loading page, with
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
	const hall = src('gbBgBase');

	// Popup renders its children twice (once outside the overlay), so an id
	// would exist twice in the document: look the section up from the button
	// that was pressed instead.
	const jump = (event: MouseEvent, id: string) => {
		const shell = (event.currentTarget as HTMLElement).closest('.fi-shell');
		shell?.querySelector(`[data-chapter="${id}"]`)?.scrollIntoView({ block: 'start', behavior: 'smooth' });
	};
</script>

<div class="fi-shell">
	<header class="fi-head" style={hall ? `--hall: url("${hall}")` : ''}>
		<div class="fi-titles">
			<div class="fi-kicker"><span></span>{props.kicker}<span></span></div>
			<h2>{props.title}</h2>
		</div>
	</header>

	{#if props.chapters?.length}
		<nav class="fi-nav">
			{#each props.chapters as chapter (chapter.id)}
				<button type="button" onclick={(event) => jump(event, chapter.id)}>{chapter.label}</button>
			{/each}
		</nav>
	{/if}

	<div class="fi-body">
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
		/* one palette with the bar and the feature menu (ModalBuyBonus .menu) */
		--panel: #2e2f32;
		--edge: #a48747;
		--card: #232427;
		--cell: #06070a;
		--cellEdge: #474239;
		--accent: #ecc254;
		--accentHi: #f3d278;
		--theme: #e23fb8;
		--themeHi: #ff8fe2;
		--gold: #ecc254;
		--muted: #b5b5b5;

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
		border-radius: 12px;
		box-shadow: 0 16px 48px #0009;
		color: #fff;
		text-align: left;
		animation: fiIn 0.3s cubic-bezier(0.22, 1, 0.36, 1) both;
	}

	/* ── head: the game's own street, as on the loading page ── ─────────────────────────── */
	.fi-head {
		position: relative;
		flex: none;
		display: flex;
		align-items: center;
		justify-content: center;
		height: 6.4rem;
		overflow: hidden;
		background:
			linear-gradient(180deg, #06070a99 0%, #06070a33 45%, var(--panel) 100%),
			var(--hall, none) center 62% / cover no-repeat,
			var(--cell);
		/* the magenta rule: the tube that runs round the reel frame */
		border-bottom: 2px solid var(--theme);
	}

	.fi-titles {
		position: relative;
		padding: 0 1rem;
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
		text-shadow: 0 1px 3px #000c;

		span {
			width: 1.4rem;
			height: 2px;
			background: var(--theme);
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
			0 2px 0 var(--cell),
			0 4px 14px #000c !important;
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
			border-radius: 999px;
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
				color: #fff;
			}
		}
	}

	/* hover only where there is a real pointer: on touch it sticks after the tap */
	@media (hover: hover) {
		.fi-nav button:hover {
			border-color: var(--accent);
			color: #fff;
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
		border-radius: 10px;
		background: var(--card);
		border: 1px solid #ffffff1f;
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

	/* the heading's mark: a magenta lamp */
	:global(.pop-up-wrap .fi-shell .fi-card h3::before) {
		content: '';
		flex: none;
		width: 0.5rem;
		height: 0.5rem;
		transform: rotate(45deg);
		background: var(--theme);
		box-shadow: 0 0 0 1px var(--themeHi);
	}

	.fi-body :global(.fi-card p) {
		margin: 0;
		font-size: 0.88rem;
		line-height: 1.55;
		color: #ece8df;
	}

	.fi-body :global(.fi-card p + p),
	.fi-body :global(.fi-card ul + p),
	.fi-body :global(.fi-card div + p) {
		margin-top: 0.55rem;
	}

	.fi-body :global(.fi-card strong) {
		color: #fff;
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
		border-radius: 8px;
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
		color: #f5efe0;
		white-space: nowrap;
	}

	/* the one figure that matters most on a card, in the bar gold */
	.fi-body :global(.fi-cell.gold b),
	.fi-body :global(.fi-gold) {
		color: var(--gold);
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
		border-radius: 10px;
		background: radial-gradient(circle at 50% 42%, #3a1746 0%, var(--cell) 72%);
		border: 1px solid var(--cellEdge);
		/* the feature pictures are 16:9 scenes: crop to the middle */
		object-fit: cover;
		box-sizing: border-box;
	}

	/* a symbol is shown whole */
	.fi-body :global(.fi-art.sym) {
		object-fit: contain;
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
		border-radius: 999px;
		background: var(--cell);
		border: 1px solid var(--cellEdge);
		font: 800 0.8rem/1.2 'Nunito', 'Segoe UI', Arial, sans-serif;
		color: var(--accentHi);
		white-space: nowrap;
	}

	.fi-body :global(.fi-chip.theme) {
		border-color: var(--theme);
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
