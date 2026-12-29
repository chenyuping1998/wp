<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { fade } from 'svelte/transition';
	import { stateModal, stateUrlDerived } from 'state-shared';
	import { zIndex } from 'constants-shared/zIndex';

	import assets from '../../game/assets';
	import { getContext } from '../../game/context';
	import { featureTextVars } from '../../game/featureRules';
	import { gameText } from '../../game/i18nText';
	import { say } from '../../game/say';
	import { stateApp } from '../../game/stateApp';
	import { openPage, pageTurn } from '../../game/pageTurn.svelte';
	import { stateLayout } from '../../game/stateLayout';
	import { castRigs } from '../../game/castRigLoad.svelte';

	/**
	 * The opening card: the three things a player has to know (clusters, every beast fears one symbol, the snail opens the
	 * features), then the cluster size and max win. It stands over the loading and leaves behind the turning page. No
	 * volatility meter (D11).
	 */
	type Props = { onclose?: () => void };
	const props: Props = $props();
	const context = getContext();
	const V = $derived(featureTextVars(stateUrlDerived.lang()));

	type Registry = Record<string, { src?: string } | undefined>;
	const src = (key: string) => (assets as unknown as Registry)[key]?.src ?? '';

	/** a corner of the board: five of a kind that touch, and what lies round them */
	const PATCH = [['M1', 'L2', 'H1'], ['L2', 'L2', 'L2'], ['H2', 'L2', 'L1']];
	const CLUSTER = 'L2';
	/** who fears what */
	const PAIRS = [['L1', 'hare'], ['M2', 'cat'], ['M1', 'snail']] as const;
	// $derived: the login answers after the card is up, and social play has words of its own
	const panels = $derived(([1, 2, 3] as const).map((n) => ({ n, title: say(`intro.${n}.title`), body: say(`intro.${n}.body`, V) })));

	let show = $state(true);
	let stage = $state<HTMLElement>();
	let studio = $state<HTMLElement>();
	let fit = $state(1);
	let portrait = $state(false);
	/** a very low window (400 x 225): titles and pictures only, the full text is one tap away in the rules */
	let compact = $state(false);
	/** a tall screen that is short all the same (320 x 568) */
	let small = $state(false);
	/** a phone on its side */
	let low = $state(false);
	let studioRoom = $state(0);

	const measure = () => {
		portrait = window.innerHeight > window.innerWidth;
		small = portrait && window.innerHeight < 640;
		low = !portrait && window.innerHeight < 520;
		compact = !portrait && window.innerHeight < 360;
		if (!stage?.offsetWidth || !stage.offsetHeight) return;
		studioRoom = portrait && studio ? Math.ceil(window.innerHeight - studio.getBoundingClientRect().top) + 4 : 0;
		const pad = Math.min(32, Math.max(12.8, window.innerHeight * 0.025));
		fit = Math.min(1, (window.innerHeight - pad - Math.max(pad, studioRoom)) / stage.offsetHeight, (window.innerWidth * 0.98) / stage.offsetWidth);
	};
	$effect(() => {
		if (!stage) return;
		measure();
		const observer = new ResizeObserver(measure);
		observer.observe(stage);
		window.addEventListener('resize', measure);
		void document.fonts?.ready.then(measure);
		return () => {
			observer.disconnect();
			window.removeEventListener('resize', measure);
		};
	});

	/**
	 * The card never gives way to an empty table: when nothing at all has arrived for this long (a dead line), it says so
	 * and offers to load again. If the line comes back the notice goes and the loading runs on. (A sign-in nobody
	 * answers reports itself, Authenticate.svelte.) It counts from the card on: the loader has no pictures to count yet
	 * while the letters are on their way, and a line that died there left LOADING… standing for good.
	 */
	const STALL_MS = 20_000;
	const ready = $derived(stateApp.loaded && castRigs.settled);
	let told = false;
	$effect(() => {
		void [stateApp.assetsDone, stateApp.assetsTotal];
		if (told) untrack(() => stateModal.modal?.name === 'error' && (stateModal.modal = null));
		told = false;
		if (ready) return;
		const bail = setTimeout(() => {
			if (stateModal.modal) return;
			told = true;
			stateModal.modal = { name: 'error', error: new Error('the pictures stopped arriving') };
		}, STALL_MS);
		return () => clearTimeout(bail);
	});
	let armed = $state(false);
	const pct = $derived(stateApp.assetsTotal ? Math.min(99, Math.floor((stateApp.assetsDone / stateApp.assetsTotal) * 100)) : 0);
	const dismiss = () => {
		show = false;
		props.onclose?.();
	};
	const close = () => {
		if (!show || !ready || stateModal.modal?.name === 'error') return;
		// the card fades off the turned leaf, and the leaf opens on the page
		pageTurn.cover = 1;
		stateLayout.showLoadingScreen = false;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		context.eventEmitter.broadcast({ type: 'soundOnce', name: 'page_turn' });
		dismiss();
		void openPage();
	};
	const onkey = (event: KeyboardEvent) => {
		// a failure notice stands over the card: its button has the keys
		if (!show || stateModal.modal?.name === 'error') return;
		event.stopImmediatePropagation();
		// a held key is one press: its repeats close nothing, and go nowhere (the leaf that turns takes them, PageTurn.svelte)
		if (![' ', 'Enter'].includes(event.key) || event.repeat || !armed || !ready) return;
		event.preventDefault();
		close();
	};
	onMount(() => {
		if (stateUrlDerived.replay()) {
			dismiss();
			return;
		}
		portrait = window.innerHeight > window.innerWidth;
		const arm = setTimeout(() => (armed = true), 420);
		return () => clearTimeout(arm);
	});
</script>

<!-- in the capture phase: while the card is up no key reaches the bar or the table under it (a Space there placed a bet nobody saw) -->
<svelte:window onkeydowncapture={onkey} />

{#if show}
	<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
	<div
		class="marg-intro"
		class:armed
		style:z-index={zIndex.modal + 20}
		style:--frame={`url("${src('maPanel')}")`}
		style:padding-bottom={studioRoom ? `${studioRoom}px` : undefined}
		onclick={() => armed && ready && close()}
		transition:fade={{ duration: 320 }}
	>
		<div class="marg-scene" class:tall={portrait} aria-hidden="true">
			<img class="marg-plate" src={src(portrait ? 'maScene_mg_tall' : 'maScene_mg')} alt="" />
		</div>
		<div class="marg-wash"></div>

		<div class="marg-stage" class:portrait class:small class:low class:compact bind:this={stage} style:transform={fit < 1 ? `scale(${fit})` : undefined}>
			<img class="marg-logo" src={src('maLogo')} alt="HERE BE SNAILS" />
			<div class="marg-panels">
				{#each panels as panel, i (panel.n)}
					<section class="marg-panel" style:--delay={`${i * 90}ms`}>
						<div class="marg-panel-icons" aria-hidden="true">
							{#if panel.n === 1}
								<span class="marg-patch">
									{#each PATCH.flat() as name, i (i)}
										<span class="marg-cell" class:out={name === CLUSTER} style:background-image={`url("${src(`maCell_${name.toLowerCase()}`)}")`}><img src={src(`ma${name}`)} alt="" /></span>
									{/each}
								</span>
							{:else if panel.n === 2}
								{#each PAIRS as [symbol, beast], i (beast)}
									<span class="marg-pair" style:--turn={`${i * 0.7}s`}>
										<img class="beast" src={src(`maBeast_${beast}_idle`)} alt="" />
										<img class="thrown" src={src(`ma${symbol}`)} alt="" />
									</span>
								{/each}
							{:else}
								<img class="marg-badge" src={src('maBadgeHeadcount')} alt="" />
								<img class="marg-foe" src={src('maBeast_snail_idle')} alt="" />
								<img class="marg-badge" src={src('maBadgeGilt')} alt="" />
							{/if}
						</div>
						<div class="marg-panel-text">
							<h2 dir="auto">{panel.title}</h2>
							<p dir="auto">{panel.body}</p>
						</div>
					</section>
				{/each}
			</div>

			<div class="marg-foot">
				<p class="marg-stats" dir="auto"><span>{say('ui.clusters', V)}</span><i aria-hidden="true">/</i><span>{gameText('introMaxWin', V)}</span></p>
				<p class="marg-cta" class:waiting={!ready} dir="auto">{ready ? gameText('introTap') : pct ? gameText('loadProgress', { pct }) : gameText('introLoading')}</p>
			</div>
		</div>
		<div class="marg-studio" class:low class:gone={compact} bind:this={studio}>
			<svg class="marg-studio-star" viewBox="0 0 100 100" role="img" aria-label="Silverstars 777">
				<polygon
					points="50,7 61,38 94,38 67,57 77,89 50,70 23,89 33,57 6,38 39,38"
					fill="none"
					stroke="currentColor"
					stroke-width="6"
					stroke-linejoin="round"
				/>
				<text x="50" y="57" text-anchor="middle" dominant-baseline="middle">777</text>
			</svg>
			<span>SILVERSTARS STUDIO</span>
		</div>
	</div>
{/if}

<style lang="scss">
	@keyframes riseIn {
		from {
			opacity: 0;
			transform: translateY(22px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	@keyframes ctaPulse {
		0%,
		100% {
			opacity: 0.55;
		}
		50% {
			opacity: 1;
		}
	}

	.marg-intro {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: clamp(0.8rem, 2.5vh, 2rem) clamp(1rem, 3vw, 3rem);
		box-sizing: border-box;
		cursor: pointer;
		overflow: hidden;
		color: var(--marg-ink);
		font-family: var(--gb-body-font, sans-serif);
		/* the weight the face is drawn in, for the words it does not have too (Modals.svelte) */
		font-weight: 600;
		background: var(--marg-parchment);
		opacity: 0;
		transition: opacity 0.35s ease;
	}

	.marg-intro.armed {
		opacity: 1;
	}

	/* 16:9 box that covers the window, centred — the board's backdrop fit */
	.marg-scene {
		position: absolute;
		left: 50%;
		top: 50%;
		width: max(100vw, calc(100vh * 16 / 9));
		aspect-ratio: 16 / 9;
		transform: translate(-50%, -50%);
		pointer-events: none;
	}

	/* the upright page */
	.marg-scene.tall {
		width: max(100vw, calc(100vh * 9 / 16));
		aspect-ratio: 9 / 16;
	}

	.marg-plate {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		display: block;
	}

	/* the garden, a little paler behind the type: the cards have paper of their own */
	.marg-wash {
		position: absolute;
		inset: 0;
		pointer-events: none;
		background: radial-gradient(
			ellipse 62% 70% at 50% 52%,
			rgba(var(--marg-vellum-rgb), 0.34) 0%,
			rgba(var(--marg-vellum-rgb), 0.2) 55%,
			rgba(var(--marg-vellum-rgb), 0) 100%
		);
	}

	/* Pop-out S: three panels of rules text cannot fit 400 px across at a size
	   anyone can read, so the card shows each panel's picture and title only (the
	   full text is one tap away in the rules), plus the lines and max win and
	   TAP TO CONTINUE. The logo steps aside too. */
	.marg-stage.compact :global(.marg-logo),
	.marg-stage.compact .marg-panel p {
		display: none;
	}
	.marg-stage.compact .marg-panel h2 {
		letter-spacing: 0;
		font-size: 12px;
	}
	.marg-stage.compact .marg-panel {
		padding: 0;
		border-width: 14px;
	}
	.marg-stage {
		/* sizes in one place: running text never under 13 px, and one side of a picture */
		--body: clamp(13px, min(1.2vw, 2.2vh), 26px);
		--pic: clamp(48px, min(6.5vw, 12.5vh), 170px);
		position: relative;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: clamp(0.45rem, 1.3vh, 0.9rem);
		width: 100%;
		margin: 0 auto;
		flex-shrink: 0;
		transform-origin: 50% 50%;
	}

	.marg-stage.portrait {
		--body: clamp(13px, 3.7vw, 26px);
		--pic: clamp(38px, 11.6vw, 92px);
		width: min(48rem, 100%);
	}
	/* a phone on its side: the words come before the logo */
	.marg-stage.low {
		--body: 13px;
		--pic: 40px;
		gap: 0.35rem;
	}
	.marg-stage.low .marg-logo {
		width: 38vh;
	}
	.marg-stage.compact {
		--body: 11px;
		--pic: 25px;
	}

	.marg-logo {
		width: min(33vw, 58vh);
		height: auto;
		filter: drop-shadow(0 4px 10px rgba(var(--marg-ink-deep-rgb), 0.35));
		animation: riseIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both;
	}

	.marg-stage.portrait .marg-logo {
		width: min(70vw, 32vh);
	}

	.marg-panels {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: clamp(0.5rem, 1.1vw, 0.85rem);
		width: 100%;
	}

	/* a tall screen stacks them, the picture on the left */
	.marg-stage.small {
		--pic: 34px;
		gap: 0.3rem;
	}
	.marg-stage.portrait.small .marg-logo {
		width: 40vw;
	}
	.marg-stage.portrait.small .marg-panel,
	.marg-stage.small .marg-foot {
		border-width: 11px;
		padding: 0.1rem 0.35rem;
	}
	.marg-stage.small .marg-foot p {
		font-size: var(--body);
	}
	.marg-stage.portrait .marg-panels {
		grid-template-columns: 1fr;
		gap: 0.45rem;
	}

	/* the game's own sheet, nine-sliced */
	.marg-panel {
		position: relative;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: calc(var(--body) * 0.6);
		padding: calc(var(--body) * 0.5) calc(var(--body) * 0.3);
		box-sizing: border-box;
		border-style: solid;
		border-width: clamp(16px, 1.7vw, 34px);
		border-image: var(--frame) 112 fill stretch;
		background: var(--marg-kit-panel-under);
		text-align: center;
		filter: drop-shadow(0 5px 10px rgba(var(--marg-ink-deep-rgb), 0.28));
		animation: riseIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both;
		animation-delay: var(--delay);
	}

	.marg-stage.low .marg-panel {
		gap: 0.25rem;
		padding: 0;
	}

	.marg-stage.portrait .marg-panel {
		display: grid;
		/* picture and title on one line, the words under them over the whole width */
		grid-template-columns: calc(var(--pic) * 3) 1fr;
		align-items: center;
		gap: calc(var(--body) * 0.4) calc(var(--body) * 0.8);
		padding: 0.3rem 0.35rem;
		border-width: 16px;
		text-align: start;
	}

	.marg-panel-icons {
		display: flex;
		align-items: center;
		justify-content: center;
		min-height: calc(var(--pic) * 1.2);
	}

	.marg-patch {
		--cell: calc(var(--pic) * 0.44);
		display: grid;
		grid-template-columns: repeat(3, var(--cell));
	}
	.marg-cell {
		width: var(--cell);
		height: var(--cell);
		background-size: 100% 100%;
	}
	.marg-cell img {
		display: block;
		width: 100%;
		height: 100%;
		object-fit: contain;
	}
	/* the five that touch swell together, go, and the next ones are there at once: v2 left five empty squares standing for most of a second */
	@keyframes leave {
		0%, 52% { transform: scale(1); opacity: 1; }
		62% { transform: scale(1.22); opacity: 1; }
		68% { transform: scale(0.2); opacity: 0; }
		74% { transform: translateY(-46%) scale(1); opacity: 0; }
		84%, 100% { transform: none; opacity: 1; }
	}
	.marg-cell.out img { animation: leave 2.8s ease-in-out infinite; }

	.marg-pair {
		position: relative;
		width: var(--pic);
		height: calc(var(--pic) * 1.2);
		flex: none;
	}
	.marg-pair img { position: absolute; display: block; }
	.marg-pair .beast { left: 0; bottom: 0; width: 100%; }
	@keyframes throw {
		0%, 30% { transform: translate(0, 0) rotate(0); opacity: 1; }
		55% { transform: translate(60%, 70%) rotate(200deg); opacity: 1; }
		56%, 90% { transform: translate(0, 0); opacity: 0; }
		100% { transform: translate(0, 0); opacity: 1; }
	}
	.marg-pair .thrown { left: -4%; top: 0; width: 46%; animation: throw 2.8s ease-in infinite var(--turn); }

	.marg-badge { width: calc(var(--pic) * 0.86); }
	.marg-foe { width: calc(var(--pic) * 1.15); }

	/* a slash at the end of a line says nothing: on a phone the two stand under one another */
	.marg-stage.portrait .marg-stats {
		flex-direction: column;
		align-items: center;
	}

	.marg-stage.portrait .marg-stats i {
		display: none;
	}

	.marg-stats i {
		font-style: normal;
	}

	.marg-stage.portrait .marg-stats,
	.marg-stage.portrait .marg-cta,
	.marg-stage.compact .marg-stats {
		letter-spacing: 0.04em;
	}


	.marg-panel-text {
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
		min-width: 0;
	}

	.marg-stage.portrait .marg-panel-text {
		display: contents;
	}
	.marg-stage.portrait .marg-panel p {
		grid-column: 1 / -1;
		text-wrap: pretty;
	}

	.marg-panel h2 {
		margin: 0;
		font-family: var(--marg-heading-font);
		font-size: calc(var(--body) * 1.22);
		line-height: 1.15;
		font-weight: 700;
		letter-spacing: 0.05em;
		text-transform: uppercase;
		text-wrap: balance;
		/* Japanese: between words, not in the middle of カタツムリ; nothing changes for the other languages */
		word-break: auto-phrase;
		color: var(--marg-vermilion);
	}

	.marg-panel p {
		margin: 0;
		font-size: var(--body);
		line-height: 1.38;
		text-wrap: balance;
		word-break: auto-phrase;
		color: var(--marg-ink);
	}

	.marg-foot {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.2rem;
		padding: 0.15rem 1.2rem;
		text-align: center;
		border-style: solid;
		border-width: 18px;
		border-image: var(--frame) 112 fill stretch;
		background: var(--marg-kit-panel-under);
		filter: drop-shadow(0 4px 8px rgba(var(--marg-ink-deep-rgb), 0.25));
		animation: riseIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both 0.36s;
	}

	.marg-stats {
		display: flex;
		flex-wrap: wrap;
		justify-content: center;
		column-gap: 0.7em;
		margin: 0;
		font-family: var(--hm-title-font, var(--gb-display-font, sans-serif));
		font-size: calc(var(--body) * 1.05);
		font-weight: 700;
		letter-spacing: 0.08em;
		/* two lines on a phone: the marks under one (Ụ) and over the next (Ắ) */
		line-height: 1.35;
		color: var(--marg-ink);
	}

	.marg-cta {
		margin: 0;
		font-family: var(--hm-title-font, var(--gb-display-font, sans-serif));
		font-size: calc(var(--body) * 1.2);
		font-weight: 700;
		letter-spacing: 0.14em;
		color: var(--marg-vermilion);
		animation: ctaPulse 1.7s ease-in-out infinite;
	}

	/* While loading it is a status line, not an invitation. */
	.marg-cta.waiting {
		animation: none;
		opacity: 0.6;
		letter-spacing: 0.14em;
		color: var(--marg-ink);
	}

	.marg-studio {
		position: absolute;
		left: clamp(0.8rem, 2vw, 1.6rem);
		bottom: clamp(0.7rem, 2vh, 1.3rem);
		display: flex;
		align-items: center;
		gap: 0.45rem;
		/* a label of its own, as the ones over the crowns: bare letters ran along the page's red line (28 Dec 2026) */
		padding: 0.3rem 0.6rem 0.28rem 0.45rem;
		background: rgb(var(--marg-vellum-rgb));
		border: 1.5px solid var(--marg-ink);
		border-radius: 3px;
		color: var(--marg-ink);
		font-family: var(--hm-title-font, var(--gb-display-font, sans-serif));
		font-size: var(--marg-least);
		line-height: 1;
		font-weight: 700;
		letter-spacing: 0.14em;
	}

	/* a phone on its side: the line at the foot has the whole width in some languages, the corner over the first card is free in all of them */
	.marg-studio.low {
		top: clamp(0.7rem, 2vh, 1.3rem);
		bottom: auto;
	}

	.marg-studio.gone {
		display: none;
	}

	.marg-studio-star {
		width: clamp(1.1rem, 2.2vw, 1.5rem);
		height: clamp(1.1rem, 2.2vw, 1.5rem);
		flex-shrink: 0;
	}

	.marg-studio-star text {
		fill: currentColor;
		font-family: var(--hm-title-font, var(--gb-display-font, sans-serif));
		font-size: 30px;
		font-weight: 700;
	}

	/* Ambient loops are decoration: skipped under reduced motion. */
	@media (prefers-reduced-motion: reduce) {
		.marg-cell.out img,
		.marg-pair .thrown,
		.marg-cta {
			animation: none !important;
		}
	}
</style>
