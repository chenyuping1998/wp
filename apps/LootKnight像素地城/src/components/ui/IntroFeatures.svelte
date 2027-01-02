<script lang="ts">
	import { onMount, tick } from 'svelte';
	import { stateUrlDerived } from 'state-shared';
	import { zIndex } from 'constants-shared/zIndex';

	import '../../game/pixelFrames';
	import config from '../../game/config';
	import sceneLife from '../../game/sceneLife.json';
	import sceneStir from '../../game/sceneStir.json';
	import { stateLayout } from '../../game/stateLayout';
	import { stateApp } from '../../game/stateApp';
	import { FEATURE_NAMES } from '../../game/featureRules';
	import { getSocialTerms } from '../../game/socialTerms';
	import { gameTextEn as gameText } from '../../game/i18nText';
	import { gameRulesText } from '../../game/rulesText';
	import { assetSrc, figureIdle } from '../../game/htmlActs';
	import PixelAnim from './PixelAnim.svelte';
	import KitArt from './KitArt.svelte';
	import FeatureScene from './FeatureScene.svelte';

	/**
	 * The opening page, the only one players see while the game loads (the pixi loading screen runs underneath and does the
	 * loading): the logo, the knight and the boss either side, what the game does in four cards with a live scene each,
	 * and the plate that starts it. 12-26: one page of dots. Everything on it is a multiple of `--d`, css pixels to the dot,
	 * which `measure` takes as large as the page allows. English in every locale (workspace rule); the figures come from the
	 * maths config, the texts from game/rulesText.ts, social wording from socialTerms.ts.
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

	const cards = [
		{ scene: 'dash', title: FEATURE_NAMES.car, body: G.special.CAR },
		{ scene: 'duel', title: FEATURE_NAMES.duel, body: G.special.VS },
		{ scene: 'gate', title: FEATURE_NAMES.fg, body: G.scatter() },
		{ scene: 'chest', title: buyName, body: '' },
	] as const;
	const prices = (
		[
			[FEATURE_NAMES.car, 'buy_car'],
			[FEATURE_NAMES.duel, 'buy_vs'],
			[FEATURE_NAMES.fg, 'bonus'],
			[FEATURE_NAMES.sfg, 'super_bonus'],
		] as const
	).map(([name, mode]) => ({ name, cost: config.betModes[mode].cost }));

	// the backdrop's own life: its torches, chains and drips, where the game has them (sceneLife.json, a 512 x 288 plate)
	const PLATE = { w: 512, h: 288 };
	type Alive = { x: number; y: number; fps?: number; atlas: string; names: string[] };
	const life: Alive[] = [
		...(sceneLife.mg_land.items as { type: string; x: number; y: number; fps?: number }[])
			.filter((item) => item.type === 'loop')
			.map((item, i) => ({ ...item, atlas: 'lkLifeMgLand', names: Array.from({ length: 12 }, (_, k) => `lk_mg_life_land_loop${i}_${k}`) })),
		// the light on the stones first, its fire over it
		...(sceneStir.mg as { name: string; x: number; y: number; fps?: number; frames: number[] }[])
			.filter((item) => item.name === 'light' || item.name === 'fire')
			.map((item) => ({ ...item, atlas: 'lkStirMg', names: item.frames.slice(0, 12).map((k) => `stir_mg_${String(k).padStart(3, '0')}`) })),
	];

	// ── its size ───────────────────────────────────────────────────────────────
	let stage = $state<HTMLElement>();
	let shape = $state<'land' | 'port' | 'small'>('land');
	let d = $state(2);
	let logo = $state({ big: true, dot: 2 });
	const SPAN = { land: [600, 330], port: [214, 380], small: [312, 170] } as const;
	const measure = async () => {
		const { innerWidth: w, innerHeight: h, devicePixelRatio: ratio = 1 } = window;
		// a pop-out of 400 x 225 has no room for text: the scenes, the names and the plate stay
		shape = h > w ? 'port' : h < 360 ? 'small' : 'land';
		const step = ratio > 1 ? 1 / ratio : 0.5;
		const [across, down] = SPAN[shape];
		d = Math.max(step, 0.5, Math.floor(Math.min(w / across, h / down) / step) * step);
		// the logo in whole screen pixels as well: the small one or the big one, whichever comes nearest to its share
		const room = Math.min(w * (shape === 'port' ? 0.62 : 0.31), (h * (shape === 'land' ? 0.33 : 0.24) * 124) / 82);
		const small = Math.max(1, Math.floor((room / 124) * ratio)) / ratio;
		const big = Math.floor((room / 248) * ratio) / ratio;
		logo = big * 2 >= small && big > 0 ? { big: true, dot: big } : { big: false, dot: small };
		// a text longer than reckoned: a step smaller until the page holds it
		for (let turn = 0; turn < 12 && d > step; turn++) {
			await tick();
			if (!stage) break;
			const parts = [...stage.children] as HTMLElement[];
			if (parts.reduce((sum, part) => sum + part.offsetHeight, 20 * d) <= h && Math.max(...parts.map((part) => part.offsetWidth)) <= w) break;
			d -= step;
		}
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
	<div class="page {shape}" class:armed style:z-index={zIndex.modal + 20} style:--d={`${d}px`} onclick={close}>
		<div class="scene" aria-hidden="true">
			<img src={assetSrc('bbSceneMg')} alt="" />
			{#each life as item, i (i)}
				<div class="life" style:left={`${(item.x / PLATE.w) * 100}%`} style:top={`${(item.y / PLATE.h) * 100}%`}>
					<PixelAnim class="plate-dots" atlas={assetSrc(item.atlas)} names={item.names} fps={item.fps ?? 8} />
				</div>
			{/each}
		</div>

		{#if shape !== 'small'}
			<div class="figure knight" aria-hidden="true"><i class="ground"></i><PixelAnim {...figureIdle('driver')} flip /></div>
			<div class="figure boss" aria-hidden="true"><i class="ground"></i><PixelAnim {...figureIdle('rival')} delayMs={700} /></div>
		{/if}

		<div class="stage" bind:this={stage}>
			<h1>
				<img src={assetSrc(logo.big ? 'lkLogoBig' : 'bbLogo')} alt={FEATURE_NAMES.game} style:width={`${(logo.big ? 248 : 124) * logo.dot}px`} />
			</h1>

			<div class="cards">
				{#each cards as card, i (card.scene)}
					<section style:--wait={`${0.12 + i * 0.09}s`}>
						<div class="window"><FeatureScene scene={card.scene} dot={d} /></div>
						<div class="words">
							<h2>{card.title}</h2>
							{#if card.body}
								<p>{card.body}</p>
							{:else}
								<ul>
									{#each prices as price (price.name)}<li><span>{price.name}</span><em>{price.cost}×</em></li>{/each}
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
					<span>{#each Array(5) as _, i (i)}<KitArt name={i < VOLATILITY ? 'ic_skull' : 'ic_skull_off'} />{/each}</span>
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
		background: var(--capo-ink-deep);
		color: var(--capo-bone);
		font-family: var(--gb-body-font, sans-serif);
		opacity: 0;
		transition: opacity 0.3s steps(4);
		image-rendering: pixelated;
		&.armed { opacity: 1; }
	}
	img { display: block; image-rendering: pixelated; }
	h1, h2, p, ul { margin: 0; padding: 0; font-weight: 400; }
	i { display: block; }

	/* the dungeon, fitted over the window as the game fits it; a shade darker, the page stands in front */
	.scene {
		position: absolute;
		left: 50%;
		top: 50%;
		width: max(100vw, calc(100vh * 16 / 9));
		aspect-ratio: 16 / 9;
		transform: translate(-50%, -50%);
		container-type: inline-size;
		filter: brightness(0.72);
		> img { width: 100%; height: 100%; }
		.life { position: absolute; }
		:global(.plate-dots) { width: calc(100cqw * var(--drawn) / 512); height: auto; }
	}

	/* ── the knight and the boss ── */
	.figure {
		position: absolute;
		bottom: dots(16);
		animation: rise 0.55s cubic-bezier(0.2, 0.9, 0.3, 1) 0.1s both;
		.ground {
			position: absolute;
			left: 22%;
			right: 22%;
			bottom: dots(-3);
			height: dots(6);
			background: rgba(var(--capo-ink-deep-rgb), 0.6);
			box-shadow: dots(4) 0 0 dots(-1) rgba(var(--capo-ink-deep-rgb), 0.6), dots(-4) 0 0 dots(-1) rgba(var(--capo-ink-deep-rgb), 0.6);
		}
		:global(canvas) { position: relative; height: auto; }
	}
	.knight { left: calc(50% - var(--d) * 372); :global(canvas) { width: dots(200); } }
	.boss { right: calc(50% - var(--d) * 352); :global(canvas) { width: dots(160); } }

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
		width: dots(102);
		border: dots(16) solid transparent;
		border-image: var(--pl-card);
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
		height: dots(24);
		margin: dots(-9) dots(-21) dots(3);
		border: solid transparent;
		border-width: 0 dots(26);
		border-image: var(--pl-ribbon);
		font: 700 dots(10) / #{dots(19)} var(--hm-title-font);
		white-space: nowrap;
		color: var(--capo-bone);
		text-shadow: var(--d) var(--d) 0 #681d36;
		display: flex;
		justify-content: center;
	}
	.words { font-size: max(12px, dots(5.334)); line-height: 1.32; }
	p, ul { margin: 0 dots(-7); }
	ul { list-style: none; }
	li { display: flex; justify-content: space-between; padding: dots(1.4) dots(1); border-bottom: var(--d) dotted var(--lk-edge); &:last-child { border: 0; } }
	em { font-style: normal; font-weight: 700; color: var(--capo-gold-light); }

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
		border-image: var(--pl-tag);
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: dots(2);
		white-space: nowrap;
		span { display: flex; gap: dots(1); }
	}
	small { font: 700 max(10px, dots(5)) / 1 var(--hm-title-font); color: var(--capo-gold-light); }
	strong { font: 700 dots(10) / 1 var(--hm-title-font); }
	.go, .load { width: dots(168); text-align: center; }
	.go {
		box-sizing: border-box;
		height: dots(34);
		border: solid transparent;
		border-width: dots(9) dots(10);
		border-image: var(--pl-gold);
		font: 700 dots(10) / #{dots(14)} var(--hm-title-font);
		white-space: nowrap;
		color: var(--capo-ink-deep);
		animation: go 1.2s steps(1) infinite;
	}
	@keyframes go {
		0%, 100% { border-image: var(--pl-gold); }
		50% { border-image: var(--pl-gold-lit); }
	}
	.page:active .go { border-image: var(--pl-gold-down); animation: none; }
	.load { display: flex; flex-direction: column; align-items: center; gap: dots(3); small { font-size: max(10px, dots(6.667)); } }
	.track { width: 100%; box-sizing: border-box; border: dots(4) solid transparent; border-image: var(--pl-track); }
	.track i { height: dots(4); margin: dots(-2) 0; background: var(--capo-gold); box-shadow: inset 0 var(--d) 0 var(--capo-gold-light), inset 0 dots(-1) 0 var(--capo-gold-dark); }

	.studio {
		position: absolute;
		left: dots(6);
		bottom: dots(4);
		display: flex;
		align-items: center;
		gap: 5px;
		font: 700 10px / 1 var(--hm-title-font);
		color: var(--capo-parchment);
		svg { width: 16px; height: 16px; }
	}

	/* ── portrait: the figures look over the logo's shoulders, the cards lie across ── */
	.port {
		.figure { bottom: auto; top: dots(4); }
		.knight { left: dots(-78); }
		.boss { right: dots(-62); }
		.stage { padding: dots(6) 0 dots(18); }
		.cards { flex-direction: column; gap: dots(5); }
		section { width: dots(208); display: flex; gap: dots(5); padding: 0; text-align: start; }
		.window { flex: none; margin: dots(-10) 0 dots(-10) dots(-10); }
		.words { flex: 1; margin: dots(-9) dots(-9) dots(-9) 0; }
		p, ul { margin: 0; }
		h2 { height: auto; margin: 0 0 dots(3); border: 0; line-height: 1; justify-content: start; color: var(--capo-gold-light); text-shadow: var(--d) var(--d) 0 var(--capo-ink-deep); }
		.foot { grid-template-columns: 1fr 1fr; gap: dots(4); .go, .load { grid-area: 1 / 1 / 2 / 3; justify-self: center; } }
		.fact { min-width: dots(102); }
	}

	/* ── a pop-out ── */
	.small {
		.stage { padding: dots(3) 0 dots(4); }
		.cards { gap: dots(2); }
		section { width: dots(76); border-width: dots(8); }
		.window { margin: dots(-6); --cut: 8; }
		.words p, ul, .fact, .studio { display: none; }
		h2 { height: auto; margin: dots(9) dots(-8) dots(-3); border: 0; font: 700 10px / 1 var(--hm-title-font); letter-spacing: -0.5px; color: var(--capo-gold-light); }
		.foot { display: block; }
	}

	@media (prefers-reduced-motion: reduce) {
		*, .go { animation: none !important; }
	}
</style>
