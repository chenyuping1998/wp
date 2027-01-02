<script lang="ts">
	/**
	 * The game rules and the pay table, as pages of the bar's glass shell (GlassSheet.svelte). The chapter row stays over
	 * the list and lights the chapter being read. The section styles (.fi-card, .fi-cells, .fi-split ...) live here so the
	 * two pages cannot drift apart.
	 */
	import type { Snippet } from 'svelte';
	import { stateModal, stateUi } from 'state-shared';
	import GlassSheet from './GlassSheet.svelte';

	type Chapter = { id: string; label: string };
	type Props = { title: string; chapters?: Chapter[]; children: Snippet };
	const props: Props = $props();

	let page = $state<HTMLDivElement>();
	let current = $state('');
	const jump = (id: string) => page?.querySelector(`[data-chapter="${id}"]`)?.scrollIntoView({ block: 'start', behavior: 'smooth' });
	$effect(() => {
		const list = page?.closest('.body');
		if (!page || !list) return;
		const track = () => {
			const line = list.getBoundingClientRect().top + list.clientHeight * 0.15;
			let seen = props.chapters?.[0]?.id ?? '';
			for (const c of props.chapters ?? []) {
				const el = page!.querySelector(`[data-chapter="${c.id}"]`);
				if (el && el.getBoundingClientRect().top < line) seen = c.id;
			}
			current = seen;
		};
		track();
		list.addEventListener('scroll', track, { passive: true });
		return () => list.removeEventListener('scroll', track);
	});
	const close = () => (stateModal.modal = null);
	const back = () => {
		close();
		stateUi.menuOpen = true;
	};
</script>

<GlassSheet title={props.title} place="centre" onclose={close} onback={back}>
	{#snippet now()}
		{#if props.chapters?.length}
			<nav class="fi-nav">
				{#each props.chapters as chapter (chapter.id)}
					<button type="button" class:active={current === chapter.id} aria-current={current === chapter.id ? 'true' : undefined} onclick={() => jump(chapter.id)}>{chapter.label}</button>
				{/each}
			</nav>
		{/if}
	{/snippet}
	<div class="fi-shell" bind:this={page}>
		{@render props.children()}
	</div>
</GlassSheet>

<style lang="scss">
	/* the page inside ui/GlassSheet.svelte: the bar's accent, white on glass */
	.fi-shell,
	.fi-nav {
		--edge: color-mix(in srgb, var(--gs-accent) 55%, transparent);
		--card: #ffffff0d;
		--cell: #04070b5c;
		--cellEdge: #ffffff26;
		--accent: #ffffffc4;
		--accentHi: var(--gs-accent);
		--wine: #d8323a;
		--wineHi: #ff7a5c;
		--moon: #ffd889;
		--muted: #ffffffa6;
		--ink: #fff;
	}
	.fi-shell {
		display: flex;
		flex-direction: column;
		gap: 0.7rem;
		font-weight: 600;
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
		padding: 0 0 0.7rem;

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
		background: var(--wine);
		color: #fff;
	}
	.fi-nav button:focus-visible {
		outline: 2px solid var(--accentHi);
		outline-offset: 2px;
	}

	/* ── shared section pieces ──────────────────────────────────────────────── */
	.fi-shell :global(.fi-card) {
		flex: none;
		padding: 0.85rem 1rem 0.95rem;
		border-radius: 10px;
		background: var(--card);
		border: 1px solid var(--cellEdge);
		box-shadow: 0 2px 8px transparent;
		scroll-margin-top: 0.4rem;
	}

	:global(.fi-shell .fi-card h3) {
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

	/* the heading's mark: a wine gem, the one on the amulet */
	:global(.fi-shell .fi-card h3::before) {
		content: '';
		flex: none;
		width: 0.5rem;
		height: 0.5rem;
		transform: rotate(45deg);
		background: var(--wine);
		box-shadow: 0 0 0 1px var(--edge);
	}

	.fi-shell :global(.fi-card p) {
		margin: 0;
		font-size: 0.88rem;
		line-height: 1.55;
		color: var(--ink);
	}

	.fi-shell :global(.fi-card p + p),
	.fi-shell :global(.fi-card ul + p),
	.fi-shell :global(.fi-card div + p) {
		margin-top: 0.55rem;
	}

	.fi-shell :global(.fi-card strong) {
		color: var(--accentHi);
	}

	.fi-shell :global(.fi-note) {
		font-size: 0.78rem !important;
		color: var(--muted) !important;
	}

	/* a row of dark cells with a big figure in each, as on the feature menu */
	.fi-shell :global(.fi-cells) {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(6.2rem, 1fr));
		gap: 0.45rem;
		margin: 0.1rem 0 0.6rem;
	}

	.fi-shell :global(.fi-cell) {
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

	.fi-shell :global(.fi-cell small) {
		font: 800 0.62rem/1.2 'Nunito', 'Segoe UI', Arial, sans-serif;
		letter-spacing: 0.14em;
		text-transform: uppercase;
		color: var(--muted);
	}

	.fi-shell :global(.fi-cell b) {
		font: 400 1.25rem/1.15 var(--gb-display-font);
		color: var(--accentHi);
		white-space: nowrap;
	}

	/* the moon's gold is spent on the moon only */
	.fi-shell :global(.fi-cell.moon b),
	.fi-shell :global(.fi-moon) {
		color: var(--moon);
	}

	/* a picture beside its paragraph */
	.fi-shell :global(.fi-split) {
		display: grid;
		grid-template-columns: 5.2rem 1fr;
		align-items: center;
		gap: 0.85rem;
	}

	.fi-shell :global(.fi-split + .fi-split) {
		margin-top: 0.6rem;
		padding-top: 0.6rem;
		border-top: 1px solid var(--cellEdge);
	}

	.fi-shell :global(.fi-art) {
		width: 5.2rem;
		height: 5.2rem;
		border-radius: 10px;
		background: radial-gradient(circle at 50% 42%, #ffffff24 0%, var(--cell) 72%);
		border: 1px solid var(--cellEdge);
		object-fit: contain;
		box-sizing: border-box;
	}

	/* small pills: wheel values, prices */
	.fi-shell :global(.fi-chips) {
		display: flex;
		flex-wrap: wrap;
		gap: 0.35rem;
		margin-top: 0.55rem;
	}

	.fi-shell :global(.fi-chip) {
		padding: 0.22rem 0.6rem;
		border-radius: 999px;
		background: var(--cell);
		border: 1px solid var(--cellEdge);
		font: 800 0.8rem/1.2 'Nunito', 'Segoe UI', Arial, sans-serif;
		color: var(--accentHi);
		white-space: nowrap;
	}

	.fi-shell :global(.fi-chip.wine) {
		border-color: var(--wine);
		background: var(--wine);
		color: #fff;
	}

	.fi-shell :global(.fi-foot) {
		flex: none;
		margin: 0.2rem 0 0;
		padding-top: 0.7rem;
		border-top: 1px solid var(--cellEdge);
		font-size: 0.72rem;
		line-height: 1.5;
		text-align: center;
		color: var(--muted);
	}

	@media (max-height: 460px) {
		.fi-nav {
			display: none;
		}
	}
</style>
