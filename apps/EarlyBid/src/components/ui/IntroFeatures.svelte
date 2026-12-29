<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { fade } from 'svelte/transition';
	import { stateModal, stateUrlDerived } from 'state-shared';
	import { zIndex } from 'constants-shared/zIndex';

	import assets from '../../game/assets';
	import { getContext } from '../../game/context';
	import { doors, openDoors } from '../../game/doors.svelte';
	import { featureTextVars } from '../../game/featureRules';
	import { gameText } from '../../game/i18nText';
	import { say } from '../../game/say';
	import { cardKey } from '../../game/symbolCards';
	import { stateApp } from '../../game/stateApp';
	import { stateLayout } from '../../game/stateLayout';
	import { castRigs } from '../CastRig.svelte';

	/**
	 * The opening card: the three things a player has to know (paddles read as one number, the swan sleeps on seat 1, the
	 * board moves down), then lines and max win. It stands over the loading and leaves behind the opening doors. No
	 * volatility meter (D11). Social play reads the same words: there is no betting term in them.
	 */
	type Props = { onclose?: () => void };
	const props: Props = $props();
	const context = getContext();
	const V = $derived(featureTextVars(stateUrlDerived.lang()));

	type Registry = Record<string, { src?: string } | undefined>;
	const src = (key: string) => (assets as unknown as Registry)[key]?.src ?? '';

	/** a seat in miniature: who sits there, what is on the paddle */
	type MiniSeat = { bird: string; digit?: number; dull?: boolean };
	const READ: MiniSeat[] = [
		{ bird: 'swan_raise', digit: 2 },
		{ bird: 'owl_raise', digit: 5 },
		{ bird: 'toucan_cheer1', digit: 1 },
	];
	const ASLEEP: MiniSeat[] = [
		{ bird: 'swan_sleep1' },
		{ bird: 'owl_droop', digit: 7, dull: true },
		{ bird: 'toucan_droop', digit: 3, dull: true },
	];
	const ROWS = [['swH1', 'swW', 'swH3'], ['swL1', 'swH2', 'swP'], ['swH4', 'swL2', 'swH5']];
	// $derived: the login answers after the card is up, and social play has words of its own
	const panels = $derived(([1, 2, 3] as const).map((n) => ({ n, title: say(`intro.${n}.title`), body: say(`intro.${n}.body`) })));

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
	let studioReserve = $state(0);

	const measure = () => {
		portrait = window.innerHeight > window.innerWidth;
		small = portrait && window.innerHeight < 640;
		low = !portrait && window.innerHeight < 520;
		compact = !portrait && window.innerHeight < 360;
		if (!stage?.offsetWidth || !stage.offsetHeight) return;
		studioReserve = portrait && studio ? Math.ceil(window.innerHeight - studio.getBoundingClientRect().top) + 4 : 0;
		const pad = Math.min(32, Math.max(12.8, window.innerHeight * 0.025));
		fit = Math.min(1, (window.innerHeight - pad - Math.max(pad, studioReserve)) / stage.offsetHeight, (window.innerWidth * 0.98) / stage.offsetWidth);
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
	 * answers reports itself, Authenticate.svelte.)
	 */
	const STALL_MS = 20_000;
	const ready = $derived(stateApp.loaded && castRigs.settled);
	let told = false;
	$effect(() => {
		void stateApp.assetsDone;
		if (told) untrack(() => stateModal.modal?.name === 'error' && (stateModal.modal = null));
		told = false;
		if (!stateApp.assetsTotal || ready) return;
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
		// the card fades off a pair of closed doors, and they open on the table
		doors.shut = 1;
		stateLayout.showLoadingScreen = false;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		context.eventEmitter.broadcast({ type: 'soundOnce', name: 'transition' });
		dismiss();
		void openDoors();
	};
	const onkey = (event: KeyboardEvent) => {
		// a failure notice stands over the card: its button has the keys
		if (!show || stateModal.modal?.name === 'error') return;
		event.stopImmediatePropagation();
		if (event.key !== 'Enter' || !show || !armed || !ready) return;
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

{#snippet seats(row: MiniSeat[])}
	{#each row as seat, i (i)}
		<span class="swan-seat">
			<img class="box" src={src(seat.dull ? 'swSeatBoxVoid' : seat.digit ? 'swSeatBoxLit' : 'swSeatBox')} alt="" />
			<img class="bird" class:up={!!seat.digit} src={src(`swBird_${seat.bird}`)} alt="" />
			<img class="box" src={src(seat.dull ? 'swSeatRailVoid' : seat.digit ? 'swSeatRailLit' : 'swSeatRail')} alt="" />
			{#if seat.digit}
				<img class="paddle" src={src(seat.dull ? 'swPaddleVoid' : 'swPaddleLit')} alt="" />
				<img class="digit" src={src(`swDigit${seat.digit}`)} alt="" />
			{/if}
		</span>
	{/each}
{/snippet}

{#if show}
	<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
	<div
		class="swan-intro"
		class:armed
		style:z-index={zIndex.modal + 20}
		style:--frame={`url("${src('swPanel')}")`}
		style:padding-bottom={studioReserve ? `${studioReserve}px` : undefined}
		onclick={() => armed && ready && close()}
		transition:fade={{ duration: 320 }}
	>
		<div class="swan-scene" class:tall={portrait} aria-hidden="true">
			<img class="swan-sky" src={src('swSkyDay')} alt="" />
			<img class="swan-cloud" style:top="12%" style:--period="58s" src={src('swCloud1')} alt="" />
			<img class="swan-cloud" style:top="26%" style:--period="83s" style:--delay="-40s" src={src('swCloud2')} alt="" />
			<img class="swan-plate" src={src(portrait ? 'swScene_mg_tall' : 'swScene_mg')} alt="" />
		</div>
		<div class="swan-wash"></div>

		<div class="swan-stage" class:portrait class:small class:low class:compact bind:this={stage} style:transform={fit < 1 ? `scale(${fit})` : undefined}>
			<img class="swan-logo" src={src('swLogo')} alt="SOLD TO THE SWAN" />
			<div class="swan-panels">
				{#each panels as panel, i (panel.n)}
					<section class="swan-panel" style:--delay={`${i * 90}ms`}>
						<div class="swan-panel-icons" aria-hidden="true">
							{#if panel.n === 1}
								{@render seats(READ)}
								<b class="swan-times">×251</b>
							{:else if panel.n === 2}
								{@render seats(ASLEEP)}
							{:else}
								<span class="swan-window">
									<span class="swan-strip">
										{#each [...ROWS, ROWS[0]] as row, r (r)}
											<span class="swan-row">
												{#each row as key (key)}<span class="swan-cell" style:background-image={`url("${src(cardKey(key.slice(2)) ?? '')}")`}><img src={src(key)} alt="" /></span>{/each}
											</span>
										{/each}
									</span>
								</span>
							{/if}
						</div>
						<div class="swan-panel-text">
							<h2 dir="auto">{panel.title}</h2>
							<p dir="auto">{panel.body}</p>
						</div>
					</section>
				{/each}
			</div>

			<div class="swan-foot">
				<p class="swan-stats" dir="auto">{gameText('introPaylines', V)} &nbsp;/&nbsp; {gameText('introMaxWin', V)}</p>
				<p class="swan-cta" class:waiting={!ready} dir="auto">{ready ? gameText('introTap') : pct ? gameText('loadProgress', { pct }) : gameText('introLoading')}</p>
			</div>
		</div>
		<div class="swan-studio" class:gone={compact} bind:this={studio}>
			<svg class="swan-studio-star" viewBox="0 0 100 100" role="img" aria-label="Silverstars 777">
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

	.swan-intro {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: clamp(0.8rem, 2.5vh, 2rem) clamp(1rem, 3vw, 3rem);
		box-sizing: border-box;
		cursor: pointer;
		overflow: hidden;
		color: var(--swan-ink);
		font-family: var(--gb-body-font, sans-serif);
		background: var(--swan-parchment);
		opacity: 0;
		transition: opacity 0.35s ease;
	}

	.swan-intro.armed {
		opacity: 1;
	}

	/* 16:9 box that covers the window, centred — the board's backdrop fit */
	.swan-scene {
		position: absolute;
		left: 50%;
		top: 50%;
		width: max(100vw, calc(100vh * 16 / 9));
		aspect-ratio: 16 / 9;
		transform: translate(-50%, -50%);
		pointer-events: none;
	}

	/* the upright hall, and its sky where the game hangs it (SceneLife) */
	.swan-scene.tall {
		width: max(100vw, calc(100vh * 9 / 16));
		aspect-ratio: 9 / 16;
	}

	.swan-plate {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		display: block;
	}

	/* the hall pushed back toward paper behind the type */
	.swan-wash {
		position: absolute;
		inset: 0;
		pointer-events: none;
		background: radial-gradient(
			ellipse 62% 70% at 50% 52%,
			rgba(var(--swan-bone-rgb), 0.72) 0%,
			rgba(var(--swan-bone-rgb), 0.45) 55%,
			rgba(var(--swan-bone-rgb), 0.08) 100%
		);
	}

	/* Pop-out S: three panels of rules text cannot fit 400 px across at a size
	   anyone can read, so the card shows each panel's picture and title only (the
	   full text is one tap away in the rules), plus the lines and max win and
	   TAP TO CONTINUE. The logo steps aside too. */
	.swan-stage.compact :global(.swan-logo),
	.swan-stage.compact .swan-panel p {
		display: none;
	}
	.swan-stage.compact .swan-panel h2 {
		letter-spacing: 0;
		font-size: 12px;
	}
	.swan-stage.compact .swan-panel {
		padding: 0;
		border-width: 14px;
	}
	.swan-stage.compact .swan-times {
		margin: 0 0 0 2px;
	}
	.swan-stage {
		/* sizes in one place: running text never under 13 px, and one side of a seat */
		--body: clamp(13px, min(1.2vw, 2.2vh), 26px);
		--seat: clamp(48px, min(6.5vw, 12.5vh), 170px);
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

	.swan-stage.portrait {
		--body: clamp(13px, 3.7vw, 26px);
		--seat: clamp(38px, 11.6vw, 92px);
		width: min(48rem, 100%);
	}
	/* a phone on its side: the words come before the logo */
	.swan-stage.low {
		--body: 13px;
		--seat: 46px;
		gap: 0.35rem;
	}
	.swan-stage.low .swan-logo {
		width: 34vh;
	}
	.swan-stage.compact {
		--body: 11px;
		--seat: 25px;
	}

	.swan-logo {
		width: min(28vw, 50vh);
		height: auto;
		filter: drop-shadow(0 4px 10px rgba(var(--swan-ink-deep-rgb), 0.35));
		animation: riseIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both;
	}

	.swan-stage.portrait .swan-logo {
		width: min(70vw, 32vh);
	}

	.swan-panels {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: clamp(0.5rem, 1.1vw, 0.85rem);
		width: 100%;
	}

	/* a tall screen stacks them, the picture on the left */
	.swan-stage.small {
		--seat: 34px;
		gap: 0.3rem;
	}
	.swan-stage.portrait.small .swan-logo {
		width: 38vw;
	}
	.swan-stage.portrait.small .swan-panel,
	.swan-stage.small .swan-foot {
		border-width: 11px;
		padding: 0.1rem 0.35rem;
	}
	.swan-stage.small .swan-foot p {
		font-size: var(--body);
	}
	.swan-stage.portrait .swan-panels {
		grid-template-columns: 1fr;
		gap: 0.45rem;
	}

	/* the game's own sheet, nine-sliced */
	.swan-panel {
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
		text-align: center;
		/* a box's shadow, not a filter: the third panel's strip moves inside it, and a filter is worked out again each time */
		box-shadow: 0 5px 14px rgba(var(--swan-ink-deep-rgb), 0.28);
		animation: riseIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both;
		animation-delay: var(--delay);
	}

	.swan-stage.portrait .swan-panel {
		display: grid;
		/* picture and title on one line, the words under them over the whole width */
		grid-template-columns: calc(var(--seat) * 3) 1fr;
		align-items: center;
		gap: calc(var(--body) * 0.4) calc(var(--body) * 0.8);
		padding: 0.3rem 0.35rem;
		border-width: 16px;
		text-align: start;
	}

	.swan-panel-icons {
		display: flex;
		align-items: center;
		justify-content: center;
		min-height: calc(var(--seat) * 1.2);
	}

	.swan-sky {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
	}
	.swan-scene.tall .swan-sky {
		inset: -12.5% auto auto -100%;
		width: 300%;
		height: 95%;
	}

	/* Moved by transform, never by `left`: each step of `left` laid the whole card out again and drew it, shadows and all.
	   In WebKit that took every frame of the loading, and the game was ready after 36 s instead of 6 (measured 12-25).
	   122 % of the hall, in the cloud's own widths. */
	@keyframes cross {
		from { transform: translateX(0); }
		to { transform: translateX(813.334%); }
	}
	.swan-cloud {
		position: absolute;
		left: -18%;
		width: 15%;
		animation: cross var(--period) linear infinite var(--delay, 0s);
	}

	/* the seat of components/Seats.svelte in miniature, same proportions */
	.swan-seat {
		position: relative;
		width: var(--seat);
		height: var(--seat);
		flex: none;
	}
	.swan-seat img {
		position: absolute;
		display: block;
	}
	.swan-seat .box { inset: 0; width: 100%; height: 100%; }
	/* the drawing goes on below the bust: cut where the rail covers it */
	.swan-seat .bird { left: 8%; top: 4%; width: 84%; clip-path: inset(0 0 25% 0); }
	.swan-seat .bird.up { top: -10%; clip-path: inset(0 0 13% 0); }
	.swan-seat .paddle { left: 12%; top: 23%; width: 76%; height: 95%; clip-path: inset(0 0 22.5% 0); }
	.swan-seat .digit { left: 24.7%; top: 35.3%; width: 50.6%; }

	.swan-times {
		margin-inline-start: 0.4rem;
		font-family: var(--hm-title-font, var(--gb-display-font, sans-serif));
		font-size: calc(var(--seat) * 0.42);
		line-height: 1.1;
		color: var(--swan-wine);
	}
	.swan-stage.portrait .swan-stats,
	.swan-stage.portrait .swan-cta,
	.swan-stage.compact .swan-stats {
		letter-spacing: 0.04em;
	}
	.swan-stage.portrait .swan-times { display: none; }

	@keyframes push {
		0%, 22% { transform: translateY(-25%); }
		36%, 100% { transform: translateY(0); }
	}
	.swan-window {
		--cell: calc(var(--seat) * 0.6);
		display: block;
		width: calc(var(--cell) * 3);
		height: calc(var(--cell) * 2);
		overflow: hidden;
		border-radius: 0.3rem;
		background: var(--swan-ink);
	}
	.swan-strip {
		display: flex;
		flex-direction: column;
		animation: push 2.6s cubic-bezier(0.5, 0, 0.3, 1) infinite;
	}
	.swan-row { display: flex; height: var(--cell); }
	.swan-cell { width: var(--cell); height: var(--cell); background-size: 100% 100%; }
	.swan-cell img { display: block; width: 100%; height: 100%; object-fit: contain; }

	.swan-panel-text {
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
		min-width: 0;
	}

	.swan-stage.portrait .swan-panel-text {
		display: contents;
	}
	.swan-stage.portrait .swan-panel p {
		grid-column: 1 / -1;
		text-wrap: pretty;
	}

	.swan-panel h2 {
		margin: 0;
		font-family: var(--hm-title-font, var(--gb-display-font, sans-serif));
		font-size: calc(var(--body) * 1.22);
		line-height: 1.15;
		font-weight: 700;
		letter-spacing: 0.05em;
		text-transform: uppercase;
		color: var(--swan-wine);
	}

	.swan-panel p {
		margin: 0;
		font-size: var(--body);
		line-height: 1.38;
		text-wrap: balance;
		color: var(--swan-ink);
	}

	.swan-foot {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.2rem;
		padding: 0.15rem 1.2rem;
		text-align: center;
		border-style: solid;
		border-width: 18px;
		border-image: var(--frame) 112 fill stretch;
		filter: drop-shadow(0 4px 8px rgba(var(--swan-ink-deep-rgb), 0.25));
		animation: riseIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both 0.36s;
	}

	.swan-stats {
		margin: 0;
		font-family: var(--hm-title-font, var(--gb-display-font, sans-serif));
		font-size: calc(var(--body) * 1.05);
		font-weight: 700;
		letter-spacing: 0.08em;
		color: var(--swan-ink);
	}

	.swan-cta {
		margin: 0;
		font-family: var(--hm-title-font, var(--gb-display-font, sans-serif));
		font-size: calc(var(--body) * 1.2);
		font-weight: 700;
		letter-spacing: 0.14em;
		color: var(--swan-wine);
		animation: ctaPulse 1.7s ease-in-out infinite;
	}

	/* While loading it is a status line, not an invitation. */
	.swan-cta.waiting {
		animation: none;
		opacity: 0.6;
		letter-spacing: 0.14em;
		color: var(--swan-ink);
	}

	.swan-studio {
		position: absolute;
		left: clamp(0.8rem, 2vw, 1.6rem);
		bottom: clamp(0.7rem, 2vh, 1.3rem);
		display: flex;
		align-items: center;
		gap: 0.45rem;
		/* it stands on the green seats and on the pale floor between them */
		color: rgb(var(--swan-bone-rgb));
		filter: drop-shadow(0 0 1px rgb(var(--swan-ink-deep-rgb))) drop-shadow(0 0 2px rgb(var(--swan-ink-deep-rgb)));
		font-family: var(--hm-title-font, var(--gb-display-font, sans-serif));
		font-size: clamp(0.55rem, 1vw, 0.7rem);
		font-weight: 700;
		letter-spacing: 0.14em;
	}

	.swan-studio.gone {
		display: none;
	}

	.swan-studio-star {
		width: clamp(1.1rem, 2.2vw, 1.5rem);
		height: clamp(1.1rem, 2.2vw, 1.5rem);
		flex-shrink: 0;
	}

	.swan-studio-star text {
		fill: currentColor;
		font-family: var(--hm-title-font, var(--gb-display-font, sans-serif));
		font-size: 30px;
		font-weight: 700;
	}

	/* Ambient loops are decoration: skipped under reduced motion. */
	@media (prefers-reduced-motion: reduce) {
		.swan-move,
		.swan-cta {
			animation: none !important;
		}
	}
</style>
