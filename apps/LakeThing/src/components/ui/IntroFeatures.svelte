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
	import { phrased, phrases } from '../../game/twoLines';
	import { stateApp } from '../../game/stateApp';
	import { GAME_NAME } from '../../game/gameName';
	import { openCover, sceneCover } from '../../game/sceneCover.svelte';
	import { stateLayout } from '../../game/stateLayout';
	import { castRigs } from '../../game/castRigLoad.svelte';

	/**
	 * The opening card: the three things a player has to know (bread opens a reel, open reels side by side multiply, the lake
	 * moves), then the ways and max win. It stands over the loading and leaves behind the cover. No volatility meter (D11).
	 */
	type Props = { onclose?: () => void };
	const props: Props = $props();
	const context = getContext();
	const V = $derived(featureTextVars(stateUrlDerived.lang()));

	type Registry = Record<string, { src?: string } | undefined>;
	const src = (key: string) => (assets as unknown as Registry)[key]?.src ?? '';

	// $derived: the login answers after the card is up, and social play has words of its own
	const panels = $derived(([1, 2, 3] as const).map((n) => ({ n, title: phrases(say(`intro.${n}.title`)), body: phrased(say(`intro.${n}.body`, V)) })));

	let show = $state(true);
	let stage = $state<HTMLElement>();
	let studio = $state<HTMLElement>();
	let portrait = $state(false);
	/** a very low window (400 x 225): titles and pictures, and what opens the features; the full text is one tap away in the rules */
	let compact = $state(false);
	/** a tall screen that is short all the same (320 x 568, 360 x 640, 375 x 667) */
	let small = $state(false);
	/** a phone on its side */
	let low = $state(false);
	let studioRoom = $state(0);

	const measure = () => {
		portrait = window.innerHeight > window.innerWidth;
		small = portrait && window.innerHeight < 700;
		low = !portrait && window.innerHeight < 520;
		compact = !portrait && window.innerHeight < 360;
		if (!stage?.offsetWidth || !stage.offsetHeight) return;
		studioRoom = portrait && studio ? Math.ceil(window.innerHeight - studio.getBoundingClientRect().top) + 4 : 0;
		const pad = Math.min(32, Math.max(12.8, window.innerHeight * 0.025));
		const [wide, high] = [window.innerWidth * 0.98, window.innerHeight - pad - Math.max(pad, studioRoom)];
		// Larger pictures where the words leave the room; then pictures, logo, frames and gaps smaller until it goes in, and the words only after
		// that. Set in sizes, not by scaling the card: a frame cut in nine that is scaled shows its cuts, and a line set smaller holds more words.
		for (let step = 0; step <= 34; step++) {
			stage.style.setProperty('--more', String(Math.max(0, 1 - step / 4)));
			stage.style.setProperty('--k', String(Math.max(0.76, Math.min(1, 1 - (step - 4) * 0.02))));
			stage.style.setProperty('--w', String(Math.min(1, 1 - (step - 16) * 0.02)));
			if (stage.offsetHeight <= high && stage.offsetWidth <= wide) break;
		}
	};
	$effect(() => {
		if (!stage) return;
		measure();
		// in the next frame: it changes the size of what is observed, and Safari reports an error ("Script error.", no more) when that happens in the callback
		let due = 0;
		const observer = new ResizeObserver(() => {
			cancelAnimationFrame(due);
			due = requestAnimationFrame(measure);
		});
		observer.observe(stage);
		window.addEventListener('resize', measure);
		void document.fonts?.ready.then(measure);
		return () => {
			observer.disconnect();
			cancelAnimationFrame(due);
			window.removeEventListener('resize', measure);
		};
	});

	/**
	 * The card never gives way to an empty table: when nothing at all has arrived for this long (a dead line), it says so
	 * and offers to load again. If the line comes back the notice goes and the loading runs on. (A sign-in nobody
	 * answers reports itself, Authenticate.svelte.)
	 */
	const STALL_MS = 20_000;
	const ready = $derived(stateApp.loaded && castRigs.settled);
	let told = false;
	$effect(() => {
		// the list of pictures counts as well: a line that dies before the loader has begun leaves it empty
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
		// the card fades off the closed cover, and the cover opens on the lake
		sceneCover.shut = 1;
		stateLayout.showLoadingScreen = false;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		context.eventEmitter.broadcast({ type: 'soundOnce', name: 'cover_shut' });
		dismiss();
		void openCover();
	};
	const onkey = (event: KeyboardEvent) => {
		// a failure notice stands over the card: its button has the keys
		if (!show || stateModal.modal?.name === 'error') return;
		event.stopImmediatePropagation();
		// a held key is one press: its repeats close nothing, and go nowhere (the cover that opens takes them, SceneCover.svelte)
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
		class="lake-intro"
		class:armed
		class:small
		style:z-index={zIndex.modal + 20}
		style:--frame={`url("${src('lkPanel')}")`}
		style:padding-bottom={studioRoom ? `${studioRoom}px` : undefined}
		onclick={() => armed && ready && close()}
		transition:fade={{ duration: 320 }}
	>
		<div class="lake-scene" class:tall={portrait} aria-hidden="true">
			<img class="lake-plate" src={src(portrait ? 'lkBg_mg_tall' : 'lkBg_mg_wide')} alt="" />
		</div>
		<div class="lake-wash"></div>

		<div class="lake-stage" class:portrait class:small class:low class:compact bind:this={stage}>
			<img class="lake-logo" src={src('lkLogo')} alt={GAME_NAME} />
			<div class="lake-panels">
				{#each panels as panel, i (panel.n)}
					<section class="lake-panel" style:--delay={`${i * 90}ms`}>
						<div class="lake-panel-icons" aria-hidden="true">
							<img class="lake-picture" src={src(`lkRule_intro_${panel.n}`)} alt="" />
						</div>
						<div class="lake-panel-text">
							<h2 dir="auto">{panel.title}</h2>
							<p dir="auto">{panel.body}</p>
						</div>
					</section>
				{/each}
			</div>

			<div class="lake-foot">
				{#if compact}
					<!-- where the third panel's last sentence stands in a larger window -->
					<p class="lake-stats lake-opens" dir="auto"><span>{V.hold} {say('sym.S')} <b>{say('mode.holdstill')}</b></span><span>{V.big} {say('sym.S')} <b>{say('mode.thisbig')}</b></span></p>
				{/if}
				<p class="lake-stats" dir="auto"><span>{say('ui.ways', { n: V.ways })}</span><i aria-hidden="true">/</i><span>{gameText('introMaxWin', V)}</span></p>
				<p class="lake-cta" class:waiting={!ready} dir="auto">{ready ? gameText('introTap') : pct ? gameText('loadProgress', { pct }) : gameText('introLoading')}</p>
			</div>
		</div>
		<div class="lake-studio" class:low class:gone={compact} bind:this={studio}>
			<svg class="lake-studio-star" viewBox="0 0 100 100" role="img" aria-label="Silverstars 777">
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
	@use './nine';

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
			opacity: 0.72;
		}
		50% {
			opacity: 1;
		}
	}

	.lake-intro {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: clamp(0.8rem, 2.5vh, 2rem) clamp(1rem, 3vw, 3rem);
		box-sizing: border-box;
		cursor: pointer;
		overflow: hidden;
		color: var(--lake-ink);
		font-family: var(--gb-body-font, sans-serif);
		/* the weight the face is drawn in, for the words it does not have too (Modals.svelte) */
		font-weight: 600;
		background: var(--lake-page);
		opacity: 0;
		transition: opacity 0.35s ease;
	}

	.lake-intro.armed {
		opacity: 1;
	}

	/* 320 x 568 to 375 x 667: every px of width is a line of words less, and the card is scaled down to its height */
	.lake-intro.small {
		padding-inline: 0.45rem;
	}

	/* 16:9 box that covers the window, centred — the board's backdrop fit */
	.lake-scene {
		position: absolute;
		left: 50%;
		top: 50%;
		width: max(100vw, calc(100vh * 16 / 9));
		aspect-ratio: 16 / 9;
		transform: translate(-50%, -50%);
		pointer-events: none;
	}

	/* the upright page */
	.lake-scene.tall {
		width: max(100vw, calc(100vh * 9 / 16));
		aspect-ratio: 9 / 16;
	}

	.lake-plate {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		display: block;
	}

	/* the page pushed back toward plain paper behind the type */
	.lake-wash {
		position: absolute;
		inset: 0;
		pointer-events: none;
		background: radial-gradient(
			ellipse 62% 70% at 50% 52%,
			rgba(var(--lake-paper-rgb), 0.72) 0%,
			rgba(var(--lake-paper-rgb), 0.45) 55%,
			rgba(var(--lake-paper-rgb), 0.08) 100%
		);
	}

	/* Pop-out S: three panels of rules text cannot fit 400 px across at a size
	   anyone can read, so the card shows each panel's picture and title only (the
	   full text is one tap away in the rules), plus the lines and max win and
	   TAP TO CONTINUE. The logo steps aside too. */
	.lake-stage.compact :global(.lake-logo),
	.lake-stage.compact .lake-panel p {
		display: none;
	}
	.lake-stage.compact .lake-panel h2 {
		letter-spacing: 0;
		font-size: 12px;
	}
	.lake-stage.compact .lake-panel {
		padding: 0;
		--cut: 14px;
	}
	.lake-stage {
		/* sizes in one place: running text never under 13 px, and one side of a picture */
		--body: clamp(13px, min(1.2vw, 2.2vh), 26px);
		--pic: clamp(48px, min(6.5vw, 12.5vh), 170px);
		/* measured (measure): how much larger the pictures are than they have to be, everything but the words, the words */
		--more: 0;
		--k: 1;
		--w: 1;
		position: relative;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: clamp(0.45rem, 1.3vh, 0.9rem);
		width: 100%;
		margin: 0 auto;
		flex-shrink: 0;
	}

	.lake-stage.portrait {
		--body: clamp(13px, 3.7vw, 26px);
		--pic: calc(clamp(38px, 11.6vw, 92px) + var(--more) * 20px);
		width: min(48rem, 100%);
	}
	/* a phone on its side: the words come before the logo */
	.lake-stage.low {
		--body: 13px;
		--pic: calc(40px + var(--more) * 24px);
		gap: 0.3rem;
	}
	.lake-stage.low .lake-logo {
		width: calc(34vh * var(--k));
	}
	/* what can be won and the tap stand on one line there: the pictures get the other */
	.lake-stage.low .lake-foot {
		flex-flow: row wrap;
		justify-content: center;
		gap: 0 1rem;
		padding: 0 0.4rem;
		--cut: 14px;
	}
	.lake-stage.low .lake-foot p {
		letter-spacing: 0.04em;
	}
	.lake-stage.compact {
		--body: 11px;
		--pic: 25px;
	}

	.lake-logo {
		width: calc(min(33vw, 58vh) * var(--k));
		height: auto;
		animation: riseIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both;
	}

	.lake-stage.portrait .lake-logo {
		width: calc(min(70vw, 32vh) * var(--k));
	}

	.lake-panels {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: clamp(0.5rem, 1.1vw, 0.85rem);
		width: 100%;
	}

	/* a tall screen stacks them, the picture on the left */
	.lake-stage.small {
		--pic: calc(34px + var(--more) * 16px);
		gap: 0.2rem;
	}
	.lake-stage.portrait.small .lake-logo {
		width: calc(34vw * var(--k));
	}
	.lake-stage.portrait.small .lake-panel,
	.lake-stage.small .lake-foot {
		--cut: 11px;
		padding: 0.1rem 0.35rem;
	}
	.lake-stage.small .lake-foot p {
		font-size: calc(var(--body) * var(--w));
	}
	.lake-stage.portrait .lake-panels {
		grid-template-columns: 1fr;
		gap: 0.45rem;
	}
	.lake-stage.portrait.small .lake-panels {
		gap: 0.3rem;
	}

	/* the game's own sheet, nine-sliced */
	.lake-panel {
		position: relative;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: calc(var(--body) * var(--k) * 0.6);
		padding: calc(var(--body) * var(--k) * 0.5) calc(var(--body) * var(--k) * 0.3);
		box-sizing: border-box;
		border-style: solid;
		@include nine.card(var(--frame), calc(clamp(16px, 1.7vw, 34px) * var(--k)), 112);
		border-width: var(--cut);
		text-align: center;
		animation: riseIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both;
		animation-delay: var(--delay);
	}

	.lake-stage.low .lake-panel {
		gap: 0.25rem;
		padding: 0;
	}

	.lake-stage.portrait .lake-panel {
		display: grid;
		/* picture and title on one line, the words under them over the whole width */
		grid-template-columns: calc(var(--pic) * var(--k) * 2.1) 1fr;
		align-items: center;
		gap: calc(var(--body) * var(--k) * 0.4) calc(var(--body) * var(--k) * 0.8);
		padding: 0.3rem 0.35rem;
		--cut: 16px;
		text-align: start;
	}

	.lake-panel-icons {
		display: flex;
		align-items: center;
		justify-content: center;
		min-height: calc(var(--pic) * var(--k) * 1.2);
	}

	.lake-picture {
		display: block;
		height: calc(var(--pic) * var(--k) * 1.2);
		width: auto;
	}

	/* On a phone the picture is a window on the wall alone, down to the feet, so that the figures on the tags can be read: --tall px of the
	   picture's 400 from --from on. The board under it says the same numbers again */
	.lake-stage.low .lake-panel-icons,
	.lake-stage.portrait .lake-panel-icons {
		--high: calc(var(--pic) * var(--k) * 1.2);
		--tall: 232;
		--from: 24;
		box-sizing: border-box;
		width: calc(var(--high) * 2.65);
		max-width: 100%;
		height: var(--high);
		min-height: 0;
		align-items: flex-start;
		overflow: hidden;
	}
	.lake-stage.low .lake-panel {
		container-type: inline-size;
	}
	/* never wider than its card: a tag at either end would lose its edge */
	.lake-stage.low .lake-panel-icons {
		--high: min(calc(var(--pic) * var(--k) * 1.2), calc(100cqi / 2.65));
	}
	.lake-stage.low .lake-panel:nth-child(odd) .lake-panel-icons {
		--tall: 166;
		--from: 90;
	}
	/* the picture stands beside the title: less wide, so more of its height */
	.lake-stage.portrait .lake-panel-icons {
		--tall: 272;
		--from: 0;
		width: 100%;
	}
	.lake-stage.portrait .lake-panel:nth-child(1) .lake-panel-icons {
		--tall: 300;
		--from: 98;
	}
	.lake-stage.portrait .lake-panel:nth-child(3) .lake-panel-icons {
		--tall: 252;
		--from: 5;
	}
	.lake-stage.low .lake-picture,
	.lake-stage.portrait .lake-picture {
		flex: none;
		height: calc(var(--high) * 400 / var(--tall));
		margin-top: calc(var(--high) * -1 * var(--from) / var(--tall));
	}

	/* a slash at the end of a line says nothing: on a phone the two stand under one another */
	.lake-stage.portrait .lake-stats {
		flex-direction: column;
		align-items: center;
	}

	.lake-stage.portrait .lake-stats i {
		display: none;
	}

	.lake-stats i {
		font-style: normal;
	}
	.lake-stage.compact .lake-opens {
		/* a row of its own at the foot */
		flex: 0 0 100%;
		flex-direction: column;
		align-items: center;
		letter-spacing: 0.02em;
		text-transform: uppercase;

		b {
			color: var(--lake-action-deep);
		}
	}

	.lake-stage.portrait .lake-stats,
	.lake-stage.portrait .lake-cta,
	.lake-stage.compact .lake-stats {
		letter-spacing: 0.04em;
	}


	.lake-panel-text {
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
		min-width: 0;
	}

	.lake-stage.portrait .lake-panel-text {
		display: contents;
	}
	.lake-stage.portrait .lake-panel p {
		grid-column: 1 / -1;
		text-wrap: pretty;
	}

	.lake-panel h2 {
		margin: 0;
		font-family: var(--lake-heading-font);
		font-size: calc(var(--body) * var(--w) * 1.22);
		line-height: 1.15;
		font-weight: 700;
		letter-spacing: 0.05em;
		text-transform: uppercase;
		text-wrap: balance;
		/* no line ends inside a word (twoLines.ts phrases), unless one is wider than the card */
		word-break: keep-all;
		overflow-wrap: break-word;
		color: var(--lake-action-deep);
	}

	.lake-panel p {
		margin: 0;
		font-size: calc(var(--body) * var(--w));
		line-height: 1.38;
		text-wrap: balance;
		overflow-wrap: break-word;

		&:lang(ja) {
			word-break: keep-all;
		}
		color: var(--lake-ink);
	}
	.lake-stage.portrait.small .lake-panel h2 {
		font-size: calc(var(--body) * var(--w) * 1.14);
		line-height: 1.1;
		letter-spacing: 0.02em;
	}
	.lake-stage.portrait.small .lake-panel p {
		line-height: 1.25;
	}

	.lake-foot {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.2rem;
		padding: 0.15rem 1.2rem;
		text-align: center;
		border-style: solid;
		@include nine.card(var(--frame), 18px, 112);
		border-width: var(--cut);
		animation: riseIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both 0.36s;
	}

	.lake-stats {
		display: flex;
		flex-wrap: wrap;
		justify-content: center;
		column-gap: 0.7em;
		margin: 0;
		font-family: var(--lake-title-font, var(--gb-display-font, sans-serif));
		font-size: calc(var(--body) * var(--w) * 1.05);
		font-weight: 700;
		letter-spacing: 0.08em;
		/* two lines on a phone: the marks under one (Ụ) and over the next (Ắ) */
		line-height: 1.35;
		color: var(--lake-ink);
	}

	.lake-cta {
		margin: 0;
		font-family: var(--lake-title-font, var(--gb-display-font, sans-serif));
		font-size: calc(var(--body) * var(--w) * 1.2);
		font-weight: 700;
		letter-spacing: 0.14em;
		color: var(--lake-action-deep);
		animation: ctaPulse 1.7s ease-in-out infinite;
	}

	/* While loading it is a status line, not an invitation. */
	.lake-cta.waiting {
		animation: none;
		opacity: 0.6;
		letter-spacing: 0.14em;
		color: var(--lake-ink);
	}

	.lake-studio {
		position: absolute;
		left: clamp(0.8rem, 2vw, 1.6rem);
		bottom: clamp(0.7rem, 2vh, 1.3rem);
		display: flex;
		align-items: center;
		gap: 0.45rem;
		/* it stands on the painted page */
		color: var(--lake-ink);
		filter: drop-shadow(0 0 1px rgb(var(--lake-paper-rgb))) drop-shadow(0 0 2px rgb(var(--lake-paper-rgb)));
		font-family: var(--lake-title-font, var(--gb-display-font, sans-serif));
		font-size: var(--lake-least);
		line-height: 1;
		font-weight: 700;
		letter-spacing: 0.14em;
	}

	/* a phone on its side: the line at the foot has the whole width in some languages, the corner over the first card is free in all of them */
	.lake-studio.low {
		top: clamp(0.7rem, 2vh, 1.3rem);
		bottom: auto;
	}

	.lake-studio.gone {
		display: none;
	}

	.lake-studio-star {
		width: clamp(1.1rem, 2.2vw, 1.5rem);
		height: clamp(1.1rem, 2.2vw, 1.5rem);
		flex-shrink: 0;
	}

	.lake-studio-star text {
		fill: currentColor;
		font-family: var(--lake-title-font, var(--gb-display-font, sans-serif));
		font-size: 30px;
		font-weight: 700;
	}

	/* Ambient loops are decoration: skipped under reduced motion. */
	@media (prefers-reduced-motion: reduce) {
		.lake-cta {
			animation: none !important;
		}
	}
</style>
