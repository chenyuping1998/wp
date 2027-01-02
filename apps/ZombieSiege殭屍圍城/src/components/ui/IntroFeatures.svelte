<script lang="ts">
	import { onMount, tick } from 'svelte';
	import { stateUrlDerived } from 'state-shared';
	import { zIndex } from 'constants-shared/zIndex';

	import config from '../../game/config';
	import assets from '../../game/assets';
	import { stateLayout } from '../../game/stateLayout';
	import { stateApp } from '../../game/stateApp';
	import { FEATURE_NAMES, ZOMBIE_RULES } from '../../game/featureRules';
	import { heroPick } from '../../game/heroPick.svelte';
	import { getSocialTerms } from '../../game/socialTerms';
	import { gameTextEn as gameText } from '../../game/i18nText';
	import { INTRO_ART, dropIntroArt, loadAtlas, loadPicture } from '../../game/introArt';
	import { gameRulesText } from '../../game/rulesText';
	import IntroScene from './IntroScene.svelte';
	import IntroStage from './IntroStage.svelte';

	/**
	 * The opening page, the only one players see while the game loads (the pixi loading screen runs underneath and does the
	 * loading). 2027-01-02, the logo on the roof, the player's survivor against a zombie either side
	 * (IntroStage), what the game does on four steel plates with a live scene each (IntroScene), and the button that starts
	 * it. Everything is a multiple of `--d`, css pixels to the dot, which `measure` takes as large as the page allows.
	 * English in every locale (workspace rule); the figures come from the maths config, the texts from game/rulesText.ts,
	 * social wording from socialTerms.ts.
	 */
	type Props = { onclose?: () => void };
	const props: Props = $props();

	const T = getSocialTerms();
	const social = stateUrlDerived.social();
	const tx = (key: Parameters<typeof gameText>[0], en: string, vars?: Record<string, string | number>) => (social ? en : gameText(key, vars));
	const G = gameRulesText('en', T, social);
	const maxWin = config.betModes.base.max_win.toLocaleString('en-US');
	const lineCount = Object.keys(config.paylines).length;
	const buyName = tx('introBuyTitle', T.buyBonusName.toUpperCase());
	/** out of five: a judgement, not a figure (Stone 2026-11-24, SPEC 1.5) */
	const VOLATILITY = 5;

	const src = (key: string) => (assets as unknown as Record<string, { src?: string } | undefined>)[key]?.src ?? '';
	const cards = [
		{ scene: 'row', title: G.symbols.SV.toUpperCase(), body: G.special.SV },
		{ scene: 'crew', title: 'TAKE YOUR PICK', body: 'Your pick changes looks only. Results, odds and RTP are the same for all three.' },
		{ scene: 'dawn', title: FEATURE_NAMES.fg, body: `${ZOMBIE_RULES.triggerScatters} or more Scatters: ${ZOMBIE_RULES.freeSpins} free spins. WILD stays, gains +1 with every shot and goes ×${ZOMBIE_RULES.dawnFactor} at dawn.` },
		{ scene: 'buy', title: buyName, body: '' },
	] as const;
	// in the order of the pictures over them (IntroScene `buy`)
	const prices = (
		[
			[FEATURE_NAMES.act1, 'alarm'],
			[FEATURE_NAMES.act2, 'rescue'],
			[FEATURE_NAMES.buy1, 'bonus'],
			[FEATURE_NAMES.buy2, 'super_bonus'],
			[FEATURE_NAMES.buy3, 'mega_bonus'],
		] as const
	).map(([name, mode]) => ({ name, cost: config.betModes[mode].cost }));
	let priced = $state(0);
	const plates = `--i-card:url("${INTRO_ART.card}") 16 fill;--i-plank:url("${INTRO_ART.plank}") 0 20 fill;--i-tag:url("${INTRO_ART.tag}") 12 fill;--i-track:url("${INTRO_ART.track}") 4 fill;--i-go:url("${INTRO_ART.go}") 9 24 fill;--i-go-lit:url("${INTRO_ART.goLit}") 9 24 fill;--i-go-down:url("${INTRO_ART.goDown}") 9 24 fill`;
	// the button is there only when all has loaded: its plates must not start loading then
	for (const art of [INTRO_ART.go, INTRO_ART.goLit, INTRO_ART.goDown]) void loadPicture(art).catch(() => {});
	// the little heads of the volatility plate, out of the page's own atlas
	let heads = $state<{ url: string; w: number; h: number; on: { x: number; y: number }; off: { x: number; y: number }; cw: number; ch: number }>();
	void loadAtlas(INTRO_ART.bits).then(
		({ img, cels }) => (heads = { url: img.src, w: img.naturalWidth, h: img.naturalHeight, on: cels.head, off: cels.head_off, cw: cels.head.w, ch: cels.head.h }),
		() => {},
	);

	// ── its size ───────────────────────────────────────────────────────────────
	let stage = $state<HTMLElement>();
	let shape = $state<'land' | 'port' | 'small'>('land');
	let d = $state(2);
	const LOGO = { w: 183, h: 110 };
	let logoDot = $state(2);
	let ph = $state(360);
	const SPAN = { land: [620, 330], port: [214, 396], small: [340, 170] } as const;
	const measure = async () => {
		const { innerWidth: w, innerHeight: h, devicePixelRatio: ratio = 1 } = window;
		// a pop-out of 400 x 225 has no room for text: the scenes, the names and the plate stay
		shape = h > w ? 'port' : h < 360 ? 'small' : 'land';
		const step = ratio > 1 ? 1 / ratio : 0.5;
		const [across, down] = SPAN[shape];
		d = Math.max(step, 0.5, Math.floor(Math.min(w / across, h / down) / step) * step);
		// the logo in whole screen pixels as well, whichever comes nearest to its share
		const room = Math.min(w * (shape === 'port' ? 0.66 : 0.33), (h * (shape === 'land' ? 0.34 : 0.24) * LOGO.w) / LOGO.h);
		logoDot = Math.max(1, Math.round((room / LOGO.w) * ratio - 0.15)) / ratio;
		// a text longer than reckoned: a step smaller until the page holds it
		for (let turn = 0; turn < 12 && d > step; turn++) {
			await tick();
			if (!stage) break;
			const parts = [...stage.children] as HTMLElement[];
			if (parts.reduce((sum, part) => sum + part.offsetHeight, (shape === 'small' ? 8 : 20) * d) <= h && Math.max(...parts.map((part) => part.offsetWidth)) <= w) break;
			d -= step;
		}
		ph = h / d;
	};

	// ── the tap that starts it ─────────────────────────────────────────────────
	// It waits for the art: a tap that got through before it was there met a black canvas (12-05). Only a load that has
	// not moved for LOAD_STUCK_MS lets it through (a failed authenticate must not leave a page that cannot be left).
	const LOAD_STUCK_MS = 45_000;
	let stuck = $state(false);
	const ready = $derived(stateApp.loaded || stuck);
	const progress = $derived(Math.min(100, Math.floor(stateApp.loadingProgress ?? 0)));
	$effect(() => {
		progress;
		const id = setTimeout(() => (stuck = true), LOAD_STUCK_MS);
		return () => clearTimeout(id);
	});

	let show = $state(true);
	/** a stray click must not dismiss the page before it has appeared */
	let armed = $state(false);
	const dismiss = () => {
		show = false;
		dropIntroArt();
		props.onclose?.();
	};
	const close = () => {
		if (!show || !armed || !ready) return;
		// also the gesture the browser's audio policy wants
		stateLayout.showLoadingScreen = false;
		dismiss();
	};
	// Enter continues as a click does. Not Space: that is the spin key.
	const onkeydown = (e: KeyboardEvent) => {
		if (e.key !== 'Enter' || !show || !armed || !ready) return;
		e.preventDefault();
		close();
	};
	onMount(() => {
		// a replay keeps its own loading screen (`showLoadingScreen` stays as it is)
		if (stateUrlDerived.replay()) {
			dismiss();
			return;
		}
		measure();
		void document.fonts?.ready.then(measure);
		const id = setTimeout(() => (armed = true), 420);
		return () => clearTimeout(id);
	});
</script>

<svelte:window {onkeydown} onresize={measure} />

{#if show}
	<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
	<div class="page {shape}" class:armed style={plates} style:z-index={zIndex.modal + 20} style:--d={`${d}px`} onclick={close}>
		<IntroStage dot={d} hero={heroPick.hero} figures={shape !== 'small'} foot={shape === 'port' ? Math.round(ph - 158) : 14} inset={shape === 'port' ? 22 : 46} />

		<div class="stage" bind:this={stage}>
			<h1><img src={src('zsLogo')} alt={FEATURE_NAMES.game} style:width={`${LOGO.w * logoDot}px`} /></h1>

			<div class="cards">
				{#each cards as card, i (card.scene)}
					<section style:--wait={`${0.12 + i * 0.09}s`}>
						<div class="window"><IntroScene scene={card.scene} onstep={(n) => (priced = n)} /></div>
						<div class="words">
							<h2>{card.title}</h2>
							{#if card.body}
								<p>{card.body}</p>
							{:else}
								<ul>
									{#each prices as price, n (price.name)}<li class:now={n === priced}><span>{price.name}</span><em>{price.cost}×</em></li>{/each}
								</ul>
							{/if}
						</div>
					</section>
				{/each}
			</div>

			<!-- no RTP here: it moves with a maths pass, and the rules carry it for every mode -->
			<div class="foot">
				<div class="fact" role="img" aria-label={`${tx('introVolatility', 'VOLATILITY')} ${VOLATILITY} of 5`}>
					<small>{tx('introVolatility', 'VOLATILITY')}</small>
					<span>{#each Array(5) as _, i (i)}{@const at = i < VOLATILITY ? heads?.on : heads?.off}<i class="head" style={heads && at ? `width:calc(var(--d)*${heads.cw});height:calc(var(--d)*${heads.ch});background:url("${heads.url}") calc(var(--d)*${-at.x}) calc(var(--d)*${-at.y}) / calc(var(--d)*${heads.w}) calc(var(--d)*${heads.h})` : ''}></i>{/each}</span>
				</div>
				{#if ready}
					<p class="go">{tx('introTap', 'TAP TO CONTINUE')}</p>
				{:else}
					<div class="load">
						<small>{`${tx('introLoading', 'LOADING…')} ${progress}%`}</small>
						<span class="track"><i style:width={`${Math.max(4, progress)}%`}></i></span>
					</div>
				{/if}
				<div class="fact">
					<small>{tx('introPaylines', `${lineCount} ${T.paylinesUpper}`, { lines: lineCount })}</small>
					<strong>{tx('introMaxWin', `MAX WIN ${maxWin}×`, { max: maxWin })}</strong>
				</div>
			</div>
		</div>

		<!-- the studio's mark, which stays when the platform's splash goes -->
		<div class="studio">
			<svg viewBox="0 0 100 100" role="img" aria-label="Silverstars 777">
				<polygon points="50,7 61,38 94,38 67,57 77,89 50,70 23,89 33,57 6,38 39,38" fill="none" stroke="currentColor" stroke-width="8" />
			</svg>
			<span>SILVERSTARS STUDIO</span>
		</div>
	</div>
{/if}

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}

	/* motion in a handful of poses, as everything here moves */
	@keyframes drop {
		0% { transform: translateY(dots(-90)); }
		70% { transform: translateY(dots(4)); }
		100% { transform: none; }
	}
	@keyframes rise {
		0% { transform: translateY(dots(60)); opacity: 0; }
		60% { transform: translateY(dots(-3)); opacity: 1; }
		100% { transform: none; opacity: 1; }
	}

	.page {
		position: fixed;
		inset: 0;
		overflow: hidden;
		cursor: pointer;
		background: var(--zs-ui-ink-deep);
		color: var(--zs-ui-bone);
		font-family: var(--gb-body-font, sans-serif);
		opacity: 0;
		transition: opacity 0.3s steps(4);
		image-rendering: pixelated;
		&.armed { opacity: 1; }
	}
	img { display: block; image-rendering: pixelated; }
	h1, h2, p, ul { margin: 0; padding: 0; font-weight: 400; }
	i { display: block; }

	.stage {
		position: relative;
		height: 100%;
		box-sizing: border-box;
		padding: dots(8) 0 dots(10);
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: space-between;
	}
	h1 { line-height: 0; animation: drop 0.5s cubic-bezier(0.3, 0, 0.5, 1) both; }

	/* ── the cards ── */
	.cards { display: flex; gap: dots(5); }
	section {
		position: relative;
		box-sizing: border-box;
		width: dots(104);
		border: dots(16) solid transparent;
		border-image: var(--i-card);
		padding: dots(1) 0 0;
		text-align: center;
		animation: rise 0.45s cubic-bezier(0.2, 0.9, 0.3, 1) var(--wait) both;
	}
	/* the picture reaches over the card's border */
	.window { margin: dots(-10) dots(-9) 0; }
	/* the name on its ribbon, as wide as the card and a little more */
	h2 {
		position: relative;
		box-sizing: border-box;
		height: dots(22);
		margin: dots(-5) dots(-21) dots(3);
		border: solid transparent;
		border-width: 0 dots(20);
		border-image: var(--i-plank);
		font: 700 dots(10) / #{dots(20)} var(--zs-type-title-font);
		white-space: nowrap;
		color: var(--zs-ui-bone);
		text-shadow: var(--d) var(--d) 0 #652c23;
		display: flex;
		justify-content: center;
	}
	.words { font-size: max(12px, dots(5.8)); line-height: 1.32; }
	p, ul { margin: 0 dots(-7); }
	p { font-size: max(12px, dots(7.4)); line-height: 1.26; }
	ul { list-style: none; }
	li { display: flex; justify-content: space-between; padding: dots(1.6) dots(1); border-bottom: var(--d) dotted var(--zs-px-edge); &:last-child { border: 0; } &.now { background: rgba(var(--zs-ui-gold-rgb), 0.18); span { color: var(--zs-ui-gold-light); } } }
	em { font-style: normal; font-weight: 700; color: var(--zs-ui-gold-light); }

	/* ── the foot ── */
	.foot {
		display: grid;
		grid-template-columns: 1fr auto 1fr;
		align-items: center;
		gap: dots(8);
		animation: rise 0.45s cubic-bezier(0.2, 0.9, 0.3, 1) 0.5s both;
	}
	.fact {
		box-sizing: border-box;
		height: dots(36);
		min-width: dots(112);
		border: dots(12) solid transparent;
		border-image: var(--i-tag);
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: dots(2);
		white-space: nowrap;
		span { display: flex; gap: dots(1); }
		.head { image-rendering: pixelated; }
	}
	small { font: 700 max(10px, dots(5)) / 1 var(--zs-type-title-font); color: var(--zs-ui-gold-light); }
	strong { font: 700 dots(10) / 1 var(--zs-type-title-font); }
	.go, .load { width: dots(168); text-align: center; }
	.go {
		box-sizing: border-box;
		height: dots(34);
		border: solid transparent;
		border-width: dots(9) dots(24);
		border-image: var(--i-go);
		font: 700 dots(10) / #{dots(14)} var(--zs-type-title-font);
		white-space: nowrap;
		color: var(--zs-ui-ink-deep);
		animation: go 1.2s steps(1) infinite;
	}
	@keyframes go {
		0%, 100% { border-image: var(--i-go); }
		50% { border-image: var(--i-go-lit); }
	}
	.page:active .go { border-image: var(--i-go-down); animation: none; }
	.load { display: flex; flex-direction: column; align-items: center; gap: dots(3); small { font-size: max(10px, dots(6.667)); } }
	.track { width: 100%; box-sizing: border-box; border: dots(4) solid transparent; border-image: var(--i-track); }
	/* hazard tape pulled across the slot */
	.track i { height: dots(6); margin: dots(-2); background: repeating-linear-gradient(135deg, var(--zs-ui-gold) 0 dots(4), var(--zs-ui-ink-deep) dots(4) dots(8)); }

	.studio {
		position: absolute;
		left: dots(6);
		bottom: dots(4);
		display: flex;
		align-items: center;
		gap: 5px;
		font: 700 10px / 1 var(--zs-type-title-font);
		color: var(--zs-ui-bone);
		svg { width: 16px; height: 16px; }
	}

	/* ── portrait: the figures look over the logo's shoulders, the cards lie across ── */
	.port {
		.stage { padding: dots(6) 0 dots(18); }
		.cards { flex-direction: column; gap: dots(5); }
		section { width: dots(208); display: flex; gap: dots(5); padding: 0; text-align: start; }
		.window { flex: none; margin: dots(-10) 0 dots(-10) dots(-10); }
		.words p { font-size: max(12px, dots(5.334)); }
		.words { flex: 1; margin: dots(-9) dots(-9) dots(-9) 0; }
		p, ul { margin: 0; }
		h2 { height: auto; margin: 0 0 dots(3); border: 0; line-height: 1; justify-content: start; color: var(--zs-ui-gold-light); text-shadow: var(--d) var(--d) 0 var(--zs-ui-ink-deep); }
		.foot { grid-template-columns: 1fr 1fr; gap: dots(4); .go, .load { grid-area: 1 / 1 / 2 / 3; justify-self: center; } }
		.fact { min-width: dots(102); }
	}

	/* ── a pop-out ── */
	.small {
		.stage { padding: dots(3) 0 dots(4); }
		.cards { gap: dots(2); }
		section { width: dots(82); border-width: dots(8); }
		.window { margin: dots(-6); --cut: 7; }
		.words p, ul, .fact, .studio { display: none; }
		h2 { height: auto; margin: dots(9) dots(-8) dots(-3); border: 0; font: 700 10px / 1 var(--zs-type-title-font); letter-spacing: -0.5px; color: var(--zs-ui-gold-light); }
		.foot { display: block; }
		.go { height: dots(24); border-width: dots(9) dots(20); line-height: dots(5); }
	}

	@media (prefers-reduced-motion: reduce) {
		*, .go { animation: none !important; }
	}
</style>
