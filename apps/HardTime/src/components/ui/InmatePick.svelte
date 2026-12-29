<script lang="ts">
	import { onMount } from 'svelte';
	import { fade } from 'svelte/transition';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateUrlDerived } from 'state-shared';

	import { getContext } from '../../game/context';
	import { gameText } from '../../game/i18nText';
	import { INMATE_SPECS, inmateNumbers, type InmateSpec } from '../../game/inmates';
	import { chooseInmate, closeInmatePick, fetchInmate, heldPictures, PICK_ART, PICK_FADE_MS, stateInmatePick, stateSheet } from '../../game/inmatePick.svelte';
	import { getSocialTerms } from '../../game/socialTerms';
	import { stateGame, type Inmate } from '../../game/stateGame.svelte';

	/**
	 * CHOOSE YOUR INMATE (SPEC 選角 #10, layout A approved 2026-12-20): three
	 * cards side by side, stacked on an upright phone, one START button.
	 *
	 * A card only selects; START decides. The chosen inmate then makes his
	 * entrance beside the board (stateInmatePick.arrival, read by the cast).
	 *
	 * Every number is the maths' own (config.betModes). A mode that is not built
	 * yet shows a dash; the screen is not reachable by players until all are.
	 */
	const context = getContext();
	const T = getSocialTerms();
	const social = stateUrlDerived.social();
	const tx = (key: Parameters<typeof gameText>[0], en: string) => (social ? en : gameText(key));

	// the opening card waited for these and they are held since (game/inmatePick), so the cells are never empty
	for (const [src, image] of heldPictures) if (!image.complete) console.warn('pick screen: still loading', src);

	const LEVEL = {
		1: tx('pickLow', 'LOW'),
		2: tx('pickMedium', 'MEDIUM'),
		3: tx('pickHigh', 'HIGH'),
	};
	const BEAMS = {
		1: tx('pickBeamsLow', 'Searchlights often, smaller multipliers'),
		2: tx('pickBeamsMedium', 'Balanced searchlights and multipliers'),
		3: tx('pickBeamsHigh', 'Searchlights rare, bigger multipliers'),
	};
	const rtp = (spec: InmateSpec) => {
		const numbers = inmateNumbers(spec);
		return numbers ? `${(numbers.rtp * 100).toFixed(2)}%` : '—';
	};
	const maxWin = (spec: InmateSpec) => {
		const numbers = inmateNumbers(spec);
		return numbers ? `${numbers.max_win.toLocaleString('en-US')}×` : '—';
	};

	let selected = $state<Inmate>(stateGame.inmate);
	let leaving = $state(false);
	/** START is pressed and this inmate's sheet is still coming in; another card takes it back */
	let waiting = $state<Inmate | null>(null);

	const press = () => context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
	// The tap that opened this screen (the bar's button, the figure) is still
	// under way when it appears: its click lands on whatever is drawn there now.
	let armed = false;
	const select = (id: Inmate) => {
		if (!armed || leaving || selected === id) return;
		selected = id;
		waiting = null;
		void fetchInmate(id);
		press();
	};
	const start = async () => {
		if (!armed || leaving || waiting) return;
		const id = selected;
		press();
		waiting = id;
		await fetchInmate(id);
		if (waiting !== id || leaving || !stateInmatePick.open) return;
		leaving = true;
		chooseInmate(id);
	};
	// the same words as the opening card: a percentage once bytes are coming in
	const waitingPct = $derived(waiting && !leaving ? (stateSheet[waiting] ?? 100) : 100);
	const startLabel = $derived.by(() => {
		const pct = waitingPct;
		if (pct >= 100) return tx('pickStart', 'START');
		if (!pct) return tx('introLoading', 'LOADING…');
		return social ? `LOADING ${pct}%` : gameText('loadProgress', { pct });
	});
	const close = () => {
		if (!armed || leaving || stateInmatePick.first) return;
		waiting = null;
		press();
		closeInmatePick();
	};

	// Drawn at a fixed size per layout and scaled to the window, like the opening
	// card: a small popout gets the same picture, never a cut-off one. Its own
	// layout keeps the words readable where the whole window is a few cm high.
	let innerWidth = $state(1280);
	let innerHeight = $state(720);
	const layout = $derived(innerWidth / innerHeight < 0.95 ? 'tall' : innerHeight < 330 ? 'small' : 'wide');
	const SIZE = { wide: [1280, 760], small: [900, 500], tall: [420, 846] } as const;
	const fit = $derived(Math.min(innerWidth / SIZE[layout][0], innerHeight / SIZE[layout][1], layout === 'wide' ? 1.35 : 2));

	// a long title (German, Russian) is set smaller instead of running under the X
	const title = tx('pickTitle', 'CHOOSE YOUR INMATE');
	const TITLE = { wide: [46, 26], small: [42, 24], tall: [26, 19] } as const;
	const titleSize = $derived(TITLE[layout][0] * Math.min(1, TITLE[layout][1] / title.length));

	// Sixteen languages in one card: a row whose label and value do not fit side by
	// side (Russian), or a last line that runs into the frame (German), is set
	// smaller until it does.
	const fitWords = (words: HTMLElement) => {
		const run = () => {
			const face = words.parentElement;
			if (!face) return;
			for (const row of words.querySelectorAll<HTMLElement>('.row')) {
				row.style.fontSize = '';
				const ratio = row.clientWidth / row.scrollWidth;
				if (ratio < 1) row.style.fontSize = `${parseFloat(getComputedStyle(row).fontSize) * ratio * 0.98}px`;
			}
			const last = words.querySelector<HTMLElement>('.beams');
			if (!last) return;
			last.style.fontSize = '';
			const room = () => face.offsetTop + face.offsetHeight - (last.offsetTop + last.offsetHeight);
			for (let size = parseFloat(getComputedStyle(last).fontSize); room() < 6 && size > 12; ) last.style.fontSize = `${(size *= 0.94)}px`;
		};
		const watch = new ResizeObserver(run);
		watch.observe(words);
		void document.fonts?.ready.then(run);
		return { destroy: () => watch.disconnect() };
	};

	let cards = $state<HTMLElement>();
	const focusCard = (id: Inmate) => cards?.querySelector<HTMLElement>(`[data-inmate="${id}"]`)?.focus({ preventScroll: true });
	const onkey = (e: KeyboardEvent) => {
		const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
		if (step) {
			e.preventDefault();
			const at = INMATE_SPECS.findIndex((spec) => spec.id === selected);
			select(INMATE_SPECS[(at + step + INMATE_SPECS.length) % INMATE_SPECS.length].id);
			focusCard(selected);
		} else if (e.key === 'Enter') {
			e.preventDefault();
			if (!e.repeat) start();
		} else if (e.key === 'Escape') close();
	};

	onMount(() => {
		focusCard(selected);
		const id = setTimeout(() => (armed = true), 300);
		return () => clearTimeout(id);
	});
</script>

<svelte:window onkeydown={onkey} bind:innerWidth bind:innerHeight />

<div
	class="pick {layout}"
	role="dialog"
	aria-modal="true"
	aria-label={title}
	style:z-index={zIndex.modal + 10}
	style:--wall={`url("${PICK_ART.wall}")`}
	style:--card-plate={`url("${PICK_ART.cardPlate}")`}
	style:--button-plate={`url("${PICK_ART.buttonPlate}")`}
	transition:fade={{ duration: PICK_FADE_MS }}
>
	<div class="stage" style:width={`${SIZE[layout][0]}px`} style:height={`${SIZE[layout][1]}px`} style:transform={`scale(${fit})`}>
		<h2 dir="auto" class:beside={!stateInmatePick.first} style:font-size={`${titleSize}px`}>{title}</h2>

		<div class="cards" role="radiogroup" bind:this={cards}>
			{#each INMATE_SPECS as spec, i (spec.id)}
				<button
					type="button"
					role="radio"
					aria-checked={selected === spec.id}
					tabindex={selected === spec.id ? 0 : -1}
					data-inmate={spec.id}
					class="card {spec.id}"
					class:on={selected === spec.id}
					class:off={leaving && selected !== spec.id}
					style:--delay={`${i * 70}ms`}
					onclick={() => select(spec.id)}
				>
					<span class="face">
						<span class="cell">
							<span class="beam"></span>
							<span class="ground"></span>
							<img src={PICK_ART.figure[spec.id]} alt="" fetchpriority="high" draggable="false" />
						</span>
						<span class="words" use:fitWords>
							<strong>{spec.name}</strong>
							<span class="row level l{spec.volatility}">
								<span class="k" dir="auto">{tx('introVolatility', 'VOLATILITY')}</span>
								<span class="v" dir="auto">
									<span class="dots" aria-hidden="true">
										{#each [1, 2, 3] as n (n)}<i class:lit={n <= spec.volatility}></i>{/each}
									</span>
									{LEVEL[spec.volatility]}
								</span>
							</span>
							<span class="row"><span class="k">{tx('pickRtp', 'RTP')}</span><span class="v">{rtp(spec)}</span></span>
							<span class="row"><span class="k" dir="auto">{tx('pickMaxWin', 'MAX WIN')}</span><span class="v">{maxWin(spec)}</span></span>
							<span class="beams" dir="auto">{BEAMS[spec.volatility]}</span>
						</span>
					</span>
				</button>
			{/each}
		</div>

		<footer>
			<p dir="auto">{social ? `The same ${T.bet} with every inmate. You can switch between spins.` : gameText('pickFoot')}</p>
			<button type="button" class="start" aria-busy={waiting !== null} onclick={start}><span dir="auto"><b class:loading={waitingPct < 100}>{startLabel}</b></span></button>
		</footer>

		{#if !stateInmatePick.first}
			<button type="button" class="x" aria-label="Close" onclick={close}>
				<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 5 19 19M19 5 5 19" /></svg>
			</button>
		{/if}
	</div>
</div>

<style lang="scss">
	@keyframes rise {
		from {
			opacity: 0;
			transform: translateY(34px);
		}
	}
	@keyframes sweep {
		0%,
		100% {
			transform: translateX(-50%) rotate(-5deg);
		}
		50% {
			transform: translateX(-50%) rotate(5deg);
		}
	}
	@keyframes breathe {
		0%,
		100% {
			transform: scale(1);
		}
		45% {
			transform: scale(1.004, 1.009);
		}
	}

	.pick {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		overflow: hidden;
		user-select: none;
		-webkit-tap-highlight-color: transparent;
		color: #e6e3dc;
		font-family: var(--gb-body-font, sans-serif);
		background:
			radial-gradient(ellipse at 50% 45%, rgba(20, 17, 14, 0.72) 0%, rgba(14, 12, 10, 0.94) 85%),
			var(--wall) center / cover no-repeat,
			#14110e;
	}

	.stage {
		position: relative;
		flex: none;
		display: flex;
		flex-direction: column;
		align-items: center;
	}

	h2 {
		margin: 0;
		font-family: var(--hm-title-font, sans-serif);
		font-weight: 700;
		line-height: 1;
		letter-spacing: 0.05em;
		color: #e6e3dc;
		text-shadow: 0 3px 0 #14100d;
		white-space: nowrap;
	}

	.cards {
		display: flex;
		align-items: stretch;
	}

	button {
		all: unset;
		box-sizing: border-box;
		cursor: pointer;
	}

	/* the card is the game's own painted steel plate, cut in nine */
	.card {
		position: relative;
		border-style: solid;
		border-color: transparent;
		border-image: var(--card-plate) 62 fill stretch;
		animation: rise 0.42s cubic-bezier(0.22, 1, 0.36, 1) var(--delay) backwards;
		transition:
			transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
			opacity 0.2s,
			filter 0.2s;

		/* the light round the card: amber when chosen, a faint one under the cursor */
		&::after {
			content: '';
			position: absolute;
			inset: calc(var(--edge) * -1 + 2px);
			border-radius: 26px;
			box-shadow:
				0 0 0 4px #e0a63a,
				0 0 26px 4px rgba(224, 166, 58, 0.5);
			opacity: 0;
			transition: opacity 0.18s;
			pointer-events: none;
		}
		&:hover::after,
		&:focus-visible::after {
			opacity: 0.45;
		}
		&.on {
			transform: translateY(-4px) scale(1.018);
			&::after {
				opacity: 1;
			}
		}
		&.off {
			opacity: 0.25;
		}
	}

	.face {
		display: flex;
		width: 100%;
		height: 100%;
	}

	/* his cell: a piece of the game's own cell block, held back so he stands off it */
	.cell {
		position: relative;
		overflow: hidden;
		flex: none;
		border-radius: 10px;
		background:
			linear-gradient(180deg, transparent 72%, rgba(20, 17, 14, 0.55)),
			linear-gradient(rgba(150, 140, 122, 0.2), rgba(150, 140, 122, 0.2)),
			var(--wall) 50% 62% / 300% auto no-repeat;

		img {
			position: absolute;
			left: 50%;
			bottom: 4%;
			height: calc(91% * var(--tall, 1));
			margin-left: var(--shift, 0);
			translate: -50% 0;
			transform-origin: 50% 100%;
			animation: breathe 3.6s ease-in-out infinite;
			filter: brightness(0.93);
			transition: filter 0.25s;
		}
	}
	.card.digger img {
		animation-duration: 4.3s;
	}
	.card.bruiser {
		--tall: 0.9;
		img {
			animation-duration: 2.9s;
		}
	}
	.card.on img,
	.card:hover img {
		filter: brightness(1.06);
	}

	/* the searchlight finds the chosen one */
	.beam {
		position: absolute;
		left: 50%;
		top: -12%;
		width: 92%;
		height: 118%;
		transform-origin: 50% 0;
		transform: translateX(-50%);
		filter: blur(9px);
		opacity: 0;
		transition: opacity 0.25s;
		animation: sweep 5.2s ease-in-out infinite;
	}
	.beam::before {
		content: '';
		position: absolute;
		inset: 0;
		clip-path: polygon(41% 0, 59% 0, 96% 100%, 4% 100%);
		background: linear-gradient(180deg, rgba(220, 232, 240, 0.66), rgba(143, 180, 200, 0.34) 60%, rgba(143, 180, 200, 0.2));
	}
	.card.on .beam {
		opacity: 1;
	}
	.ground {
		position: absolute;
		left: 50%;
		bottom: 1.5%;
		width: 62%;
		height: 7%;
		translate: -50% 0;
		border-radius: 50%;
		background: radial-gradient(closest-side, rgba(0, 0, 0, 0.75), transparent);
	}

	.words {
		display: flex;
		flex-direction: column;
		min-width: 0;
		flex: 1;
	}

	strong {
		font-family: var(--hm-title-font, sans-serif);
		font-weight: 700;
		line-height: 1;
		letter-spacing: 0.03em;
		color: #e6e3dc;
		white-space: nowrap;
	}
	.card.on strong {
		color: #f0c257;
	}

	.row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.4em;
		line-height: 1.15;

		.k {
			color: #a9a294;
			letter-spacing: 0.03em;
			white-space: nowrap; /* or MAX. GEWINN folds out of the card's foot at 400x225 instead of being set smaller (12-24) */
		}
		.v {
			display: inline-flex;
			align-items: center;
			gap: 0.4em;
			font-weight: 700;
			white-space: nowrap;
		}
	}

	.level {
		--lamp: #8fb4c8; /* the searchlight's cold blue: the game has no green (check_ui_palette) */
		&.l2 {
			--lamp: #e0a63a;
		}
		&.l3 {
			--lamp: #dc5a45;
		}
		.v {
			color: var(--lamp);
		}
	}
	.dots {
		display: inline-flex;
		gap: 0.24em;

		i {
			width: 0.62em;
			height: 0.62em;
			border-radius: 50%;
			background: #3a3835;
			box-shadow: inset 0 0 0 1.5px #5d5a54;
			&.lit {
				background: var(--lamp);
				box-shadow: 0 0 0.5em var(--lamp);
			}
		}
	}

	.beams {
		color: #cfc8b8;
		line-height: 1.22;
	}

	footer {
		display: flex;
		align-items: center;
		p {
			margin: 0;
			color: #cfc8b8;
			line-height: 1.25;
		}
	}

	/* red enamel in the bar's own steel rim */
	.start {
		position: relative;
		flex: none;
		display: grid;
		place-items: center;
		text-align: center;
		border-style: solid;
		border-image: var(--button-plate) 52 stretch;
		background: radial-gradient(ellipse at 50% 30%, #cf4636, #96241b 75%);
		background-clip: padding-box;
		box-shadow: 0 6px 18px rgba(0, 0, 0, 0.55);
		transition:
			filter 0.15s,
			scale 0.1s;

		span {
			font-family: var(--hm-title-font, sans-serif);
			font-weight: 700;
			letter-spacing: 0.08em;
			line-height: 1;
			color: #fff4e2;
			text-shadow: 0 2px 0 rgba(60, 8, 4, 0.8);
			white-space: nowrap;
		}
		b {
			font-weight: inherit;
			&.loading {
				font-size: 0.66em;
				letter-spacing: 0.03em;
			}
		}
		&:hover,
		&:focus-visible {
			filter: brightness(1.16);
			box-shadow:
				0 0 22px rgba(224, 90, 58, 0.55),
				0 6px 18px rgba(0, 0, 0, 0.55);
		}
		&:active {
			scale: 0.96;
		}
	}

	.x {
		position: absolute;
		display: grid;
		place-items: center;
		border-style: solid;
		border-image: var(--button-plate) 52 fill stretch;
		svg {
			width: 100%;
			height: 100%;
		}
		path {
			fill: none;
			stroke: #c9c2b0;
			stroke-width: 3;
			stroke-linecap: round;
		}
		&:hover path,
		&:focus-visible path {
			stroke: #f0c257;
		}
	}

	/* ── wide: three columns ──────────────────────────────────────────────── */
	.wide {
		h2 {
			margin-top: 34px;
		}
		.cards {
			gap: 30px;
			margin-top: 28px;
		}
		.card {
			--edge: 26px;
			width: 352px;
			height: 540px;
			border-width: 26px;
		}
		.face {
			flex-direction: column;
		}
		.cell {
			width: 100%;
			height: 284px;
		}
		.words {
			margin-top: 13px;
			padding: 0 9px;
		}
		strong {
			font-size: 32px;
			margin-bottom: 9px;
		}
		.row {
			font-size: 21.5px;
			margin-bottom: 4px;
		}
		.beams {
			margin-top: 5px;
			font-size: 19.5px;
		}
		footer {
			width: 1116px;
			margin-top: 22px;
			justify-content: space-between;
			gap: 40px;
			p {
				font-size: 21px;
			}
		}
		.start {
			min-width: 300px;
			height: 74px;
			border-width: 13px;
			padding: 0 26px;
			span {
				font-size: 32px;
			}
		}
		.x {
			top: 24px;
			right: 82px;
			width: 58px;
			height: 58px;
			border-width: 12px;
		}
	}

	/* ── small: a popout a few cm high. Fewer words, all of them large ─────── */
	.small {
		h2 {
			margin-top: 16px;
		}
		.cards {
			gap: 14px;
			margin-top: 18px;
		}
		.card {
			--edge: 16px;
			width: 284px;
			height: 322px;
			border-width: 16px;
		}
		.face {
			flex-direction: column;
		}
		.cell {
			width: 100%;
			height: 158px;
			img {
				height: calc(215% * var(--tall, 1));
				bottom: auto;
				top: 6%;
			}
			.ground {
				display: none;
			}
		}
		.words {
			margin-top: 8px;
			padding: 0 7px;
		}
		strong {
			font-size: 32px;
			margin-bottom: 5px;
		}
		.row {
			font-size: 25px;
		}
		.level .k,
		.beams,
		footer p {
			display: none;
		}
		.level .v {
			font-size: 27px;
		}
		footer {
			margin-top: 16px;
		}
		.start {
			min-width: 300px;
			height: 70px;
			border-width: 12px;
			padding: 0 26px;
			span {
				font-size: 36px;
			}
		}
		.x {
			top: 8px;
			right: 10px;
			width: 60px;
			height: 60px;
			border-width: 12px;
		}
	}

	/* ── tall: a phone held upright, three rows ──────────────────────────── */
	.tall {
		h2 {
			margin-top: 22px;
			/* clear of the X */
			&.beside {
				margin-right: 52px;
			}
		}
		.cards {
			flex-direction: column;
			gap: 10px;
			margin-top: 16px;
		}
		.card {
			--edge: 14px;
			width: 396px;
			height: 212px;
			border-width: 14px;
			&.on {
				transform: scale(1.012);
			}
		}
		.cell {
			width: 122px;
			height: 100%;
			img {
				height: calc(93% * var(--tall, 1));
				bottom: 3%;
			}
		}
		.words {
			justify-content: center;
			padding: 0 10px 0 14px;
		}
		strong {
			font-size: 24px;
			margin-bottom: 9px;
		}
		.row {
			font-size: 15.5px;
			margin-bottom: 6px;
		}
		.beams {
			margin-top: 2px;
			font-size: 14.5px;
		}
		footer {
			flex-direction: column;
			gap: 9px;
			width: 390px;
			margin-top: 12px;
			p {
				font-size: 13.5px;
				text-align: center;
			}
		}
		.start {
			min-width: 230px;
			height: 52px;
			border-width: 9px;
			padding: 0 18px;
			span {
				font-size: 23px;
			}
		}
		.x {
			top: 12px;
			right: 12px;
			width: 42px;
			height: 42px;
			border-width: 8px;
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.card,
		.cell img,
		.beam {
			animation: none;
		}
	}
</style>
