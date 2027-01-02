<script lang="ts">
	import { onMount } from 'svelte';
	import { fade } from 'svelte/transition';
	import { stateUrlDerived } from 'state-shared';
	import { stateLayout } from '../../game/stateLayout';
	import { stateApp } from '../../game/stateApp';
	import { zIndex } from 'constants-shared/zIndex';

	import config from '../../game/config';
	import assets from '../../game/assets';
	import { heroPick as koPick } from '../../game/heroPick.svelte';
	import { FIGHTER_OF_PICK } from '../../game/fightRules';
	import { FIGHTER_ONCE } from '../../game/fighterSheets';
	import { FRAME_ACTS } from '../../game/symbolFrameAct';
	import IntroCel from './IntroCel.svelte';
	import { FEATURE_NAMES, featureTextVars } from '../../game/featureRules';
	import { getSocialTerms } from '../../game/socialTerms';
	import { gameText, gameTextEn } from '../../game/i18nText';
	import { numberIn } from '../../game/rulesCommon';
	import { gameRulesText } from '../../game/rulesText';

	// The opening card: studio mark, game name, volatility, the four things the
	// game does, and the tap that starts it. Art through the asset registry
	// (bb* keys); the backdrop is the INTERIM style frame and the logo is typed
	// until the logo art arrives (design/INTERIM.md). Every number comes from
	// the maths config or game/featureRules.ts; panel texts come from game/rulesText.ts.

	type Props = { onclose?: () => void };
	const props: Props = $props();

	const T = getSocialTerms();
	// The card follows ?lang= (game/i18nText.ts, 16 locales). Social play keeps
	// the English below, which is worded through socialTerms.
	const social = stateUrlDerived.social();
	// the loading card is English in every language (wp/AGENTS.md 讀取頁); social play keeps its vetted English
	const lang = 'en' as const;
	const tx = (key: Parameters<typeof gameText>[0], en: string, vars?: Record<string, string | number>) =>
		social ? en : gameTextEn(key, vars);

	type Registry = Record<string, { src?: string } | undefined>;
	const src = (key: string) => (assets as unknown as Registry)[key]?.src ?? '';

	// grouped the player's way (20.000 in de); Latin digits, no Lingui needed
	const maxWin = lang === 'en' ? config.betModes.base.max_win.toLocaleString('en-US') : numberIn(lang, config.betModes.base.max_win);
	const lineCount = Object.keys(config.paylines).length;
	const V = featureTextVars(lang);
	const cost = (key: keyof typeof config.betModes) => config.betModes[key].cost;


	// Panel texts are the rules' own short lines (game/rulesText.ts, 16 languages; English in social play).
	const G = gameRulesText(lang, T, social);
	// The buy control's name in the player's language (i18nText `introBuyTitle`; social play reads English).
	// Not from rulesCommon's commonText: that table calls the shared catalogue, which is not active yet
	// when this card is first drawn (it threw and left a black screen in every language but English).
	const buyName = tx('introBuyTitle', T.buyBonusName.toUpperCase());
	/** 12-19: every picture is one of the game's frame animations (IntroCel): strip key, drawings, hold table */
	type Icon = { key: string; size?: 'sm' | 'lg' | 'hero'; count: number; holds: readonly number[]; first?: number; restMs?: number; delayMs?: number };
	const STRIP_OF = { master: 'Master', wrestler: 'Wrestler', robot: 'Robot' } as const;
	const picked = STRIP_OF[FIGHTER_OF_PICK[koPick.hero] as keyof typeof STRIP_OF] ?? 'Master';
	const winSmall = (who: string, delayMs: number): Icon => ({ key: `koIntro${who}WinSmall`, size: 'hero', count: 15, holds: FIGHTER_ONCE.win_small.holds, restMs: 1500, delayMs });
	type Panel = { icons: Icon[]; arrow?: boolean; plate?: string; title: string; body: string };
	const panels: Panel[] = [
		{
			// the picked fighter throws the super move
			icons: [{ key: `koIntro${picked}SuperCol`, size: 'lg', count: 16, holds: FIGHTER_ONCE.super_col.holds, restMs: 1100 }],
			title: FEATURE_NAMES.car,
			body: G.special.HERO,
		},
		{
			// KO Arcade: the fighter pick is looks only (SPEC §3)
			// the three heroes standing (people/<hero>.png, 12-11 cels): the pick is theirs to make
			// each fighter cheers in turn
			icons: [winSmall('Master', 0), winSmall('Wrestler', 600), winSmall('Robot', 1200)],
			title: G.pickTitle.toUpperCase(),
			body: tx('heroPickNote', 'THE FIGHTER CHANGES LOOKS ONLY. RESULTS AND ODDS ARE THE SAME.'),
		},
		{
			// the ring bell, struck twice (its win act; the strip's drawing 0 is the rest pose)
			icons: [{ key: 'koIntroSAct', size: 'lg', count: 15, holds: FRAME_ACTS.S.holds, first: 1, restMs: 900 }],
			title: FEATURE_NAMES.fg,
			body: G.scatter(),
		},
		{
			icons: [],
			plate: buyName,
			title: buyName,
			// each "NAME cost×" kept on one line (no-break spaces): the names are two and three words
			// long, and a break inside one read as "TITLE / CHASE 200×" (1123E)
			body: (
				[
					[FEATURE_NAMES.car, 'super_move'],
					[FEATURE_NAMES.fg, 'bonus'],
					[FEATURE_NAMES.sfg, 'super_bonus'],
					[FEATURE_NAMES.ufg, 'ultra_bonus'],
				] as const
			)
				.map(([name, key]) => `${name} ${cost(key)}×`.replace(/ /g, '\u00a0'))
				.join(' · '),
		},
	];

	// ── the backdrop behind the card: the base-game scene plate ──────────────
	type Layer = { key?: string; x?: number; y?: number; ax?: number; ay?: number; s?: number; only?: string; motion?: { type?: string; period?: number; amp?: number; phase?: number; dist?: number } };
	const PLATE_W = 1920;
	const PLATE_H = 1080;
	const plateSrc = src('bbSceneMg');
	let portrait = $state(false);
	const sceneLayers = $derived([] as (Layer & { index: number; url: string })[]);
	// natural widths, filled in as each layer loads (its drawn width is native × s)
	let natural = $state<Record<number, number>>({});
	const onLayerLoad = (index: number, e: Event) => {
		natural = { ...natural, [index]: (e.currentTarget as HTMLImageElement).naturalWidth };
	};

	let show = $state(true);

	// Fit the stage to the window. Stake review of a sibling game, Popout S:
	// the opening card ran off the top of a small popout. The stage is measured
	// at its natural size and scaled down to fit.
	let stage = $state<HTMLElement>();
	let studio = $state<HTMLElement>();
	let fit = $state(1);
	// Pop-out S (400x225) and other very short windows: the whole stage scaled to
	// ~0.35 and the panel text came out about 4 px (Engine [195], self-check
	// 2026-11-12). Under COMPACT_H the logo, the volatility row and the panels'
	// body text step aside; icons and titles stay, at a readable size.
	const COMPACT_H = 360;
	let compact = $state(false);
	// Portrait: the stage spans the width, so the studio mark in the bottom-left
	// corner sat under the TAP TO CONTINUE strip (320x568, QA 11-11 B4). The mark's
	// height is kept clear below the stage — the card's bottom padding grows by it
	// and the fit leaves it out. Landscape keeps the mark beside the centred stage.
	let studioReserve = $state(0);
	const measure = () => {
		portrait = window.innerHeight > window.innerWidth;
		compact = !portrait && window.innerHeight < COMPACT_H;
		if (!stage) return;
		const w = stage.offsetWidth;
		const h = stage.offsetHeight;
		if (!w || !h) return;
		studioReserve = portrait && studio ? Math.ceil(window.innerHeight - studio.getBoundingClientRect().top) + 4 : 0;
		// the card's own padding is clamp(0.8rem, 2.5vh, 2rem) top and bottom
		const pad = Math.min(32, Math.max(12.8, window.innerHeight * 0.025));
		const padY = pad + Math.max(pad, studioReserve);
		// 12-02 (audit qa/1202-vs-bounty: on 1920x1080 the four cards took the middle ~40 % and their text was ~12 px):
		// a large landscape window scales the stage UP too, to 1.5x at most and never past 82 % of the width (62 % gave only
		// 1.13x at 1920: the card row is already 55 % wide at 1x)
		const up = !portrait && !compact ? Math.min(1.5, (window.innerWidth * 0.82) / w) : 1;
		fit = Math.min(Math.max(1, up), (window.innerHeight - padY) / h, (window.innerWidth * 0.98) / w);
	};
	$effect(() => {
		if (!stage) return;
		measure();
		const ro = new ResizeObserver(measure);
		ro.observe(stage);
		window.addEventListener('resize', measure);
		return () => {
			ro.disconnect();
			window.removeEventListener('resize', measure);
		};
	});

	// This card is the ONLY opening screen. The pixi loading screen still runs
	// underneath it — it is what actually loads the assets — but the tap is
	// refused until loading has finished. After the timeout the tap is allowed
	// through regardless (a failed authenticate must not leave a card that
	// cannot be dismissed); whatever is behind it can then show its own error.
	// 12-05 (「press continue 之後黑畫面還是會讀取很久」): at 12 s a slow line let the tap through before the assets were
	// in, and the canvas stayed black until they arrived. Now the tap waits for the assets (the button shows how far
	// the load is); the timeout is only the escape hatch for a failed authenticate.
	const LOAD_TIMEOUT_MS = 45_000;
	let timedOut = $state(false);
	const ready = $derived(stateApp.loaded || timedOut);

	const dismiss = () => {
		show = false;
		props.onclose?.();
	};

	const close = () => {
		if (!show || !ready) return;
		// This tap hands the player straight to the board: it is also the user
		// gesture the audio autoplay policy needs, and the assets are in.
		stateLayout.showLoadingScreen = false;
		dismiss();
	};

	// Enter continues, exactly as the click does. Not Space: that is the spin key.
	const onkey = (e: KeyboardEvent) => {
		if (e.key !== 'Enter' || !show || !armed || !ready) return;
		e.preventDefault();
		close();
	};

	// A short arming delay stops a stray click from dismissing the card before
	// it has finished appearing.
	let armed = $state(false);
	onMount(() => {
		// Replay gets out of the way immediately, via `dismiss` (not `close`, which
		// is refused until the assets are loaded) and leaving `showLoadingScreen`
		// alone, so replay keeps its own loading screen.
		if (stateUrlDerived.replay()) {
			dismiss();
			return;
		}
		portrait = window.innerHeight > window.innerWidth;
		const id = setTimeout(() => (armed = true), 420);
		const bail = setTimeout(() => (timedOut = true), LOAD_TIMEOUT_MS);
		return () => {
			clearTimeout(id);
			clearTimeout(bail);
		};
	});
</script>

<svelte:window onkeydown={onkey} />

{#if show}
	<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
	<div
		class="wa-intro"
		class:armed
		style:z-index={zIndex.modal + 20}
		style:--card={`url("${src('lkFramePanel')}")`}
		style:padding-bottom={studioReserve ? `${studioReserve}px` : undefined}
		onclick={() => armed && ready && close()}
		transition:fade={{ duration: 160 }}
	>
		<!-- the laboratory, cover-fitted like the board's own backdrop -->
		<div class="wa-scene" aria-hidden="true">
			{#if plateSrc}
				<img class="wa-plate" src={plateSrc} alt="" />
			{/if}
			{#each sceneLayers as layer (layer.index)}
				{@const m = layer.motion ?? {}}
				<div
					class="wa-layer"
					style:left={`${((layer.x ?? 0) / PLATE_W) * 100}%`}
					style:top={`${((layer.y ?? 0) / PLATE_H) * 100}%`}
					style:width={natural[layer.index] ? `${((natural[layer.index] * (layer.s ?? 1)) / PLATE_W) * 100}%` : undefined}
					style:transform={`translate(${-(layer.ax ?? 0.5) * 100}%, ${-(layer.ay ?? 0.5) * 100}%)`}
					style:visibility={natural[layer.index] ? 'visible' : 'hidden'}
				>
					<img
						class={`wa-move wa-${m.type ?? 'still'}`}
						src={layer.url}
						alt=""
						style:transform-origin={`${(layer.ax ?? 0.5) * 100}% ${(layer.ay ?? 0.5) * 100}%`}
						style:--period={`${m.period ?? 2}s`}
						style:--amp={`${m.amp ?? 2}deg`}
						style:--delay={`${-(m.phase ?? 0)}s`}
						style:--rise={`${-(m.dist ?? 50) * 0.5}%`}
						onload={(e) => onLayerLoad(layer.index, e)}
					/>
				</div>
			{/each}
		</div>
		<!-- paper wash: the plate pushed back toward paper behind the type (house
		     rule: lighten the backdrop, never a dark scrim) -->
		<div class="wa-wash"></div>

		<div class="wa-stage" class:portrait class:compact bind:this={stage} style:transform={fit !== 1 ? `scale(${fit})` : undefined}>
			<!-- 12-19: no volatility row; the logo's glove (cut out, koLogoGlove) punches toward the player while it loads -->
			<h1 class="wa-logo-h">
				<img class="wa-logo" src={src('bbLogo')} alt={FEATURE_NAMES.game} />
				<img class="wa-glove" src={src('koLogoGlove')} alt="" aria-hidden="true" />
			</h1>

			<div class="wa-panels">
				{#each panels as panel, i (i)}
					<section class="wa-panel" style:--delay={`${i * 90}ms`}>
						<div class="wa-panel-icons">
							{#each panel.icons as icon, k (k)}
								{#if panel.arrow && k > 0}
									<svg class="wa-arrow" viewBox="0 0 24 16" aria-hidden="true">
										<path d="M1 8h17M13 2l7 6-7 6" />
									</svg>
								{/if}
								<IntroCel class={`wa-icon ${icon.size ?? ''}`} src={src(icon.key)} count={icon.count} holds={icon.holds} first={icon.first} restMs={icon.restMs} delayMs={icon.delayMs} />
							{/each}
							{#if panel.plate}
								<!-- 12-19: the bar's own BUY BONUS tile as it is in the game — the gold plate (ui/buy_plate.png), the glove
								     (ui/buy_fist.png) punching, the caption under it -->
								<span class="wa-buy-plate" role="img" aria-label={panel.plate} style:--plate={`url("${src('hsBuyPlate')}")`}>
									<img class="wa-buy-glove" src={src('bbBuyIconFg')} alt="" />
									<span class="wa-buy-word">{panel.plate}</span>
								</span>
							{/if}
						</div>
						<div class="wa-panel-text">
							<h2 dir="auto">{panel.title}</h2>
							<p dir="auto">{panel.body}</p>
						</div>
					</section>
				{/each}
			</div>

			<!--
				No RTP here: it moves with a maths pass, and a stale figure on the first
				screen is worse than none. The rules panel carries RTP per mode, read
				live from the maths config. The line count and the cap sit on their own
				parchment strip — numbers never sit on the illustration.
			-->
			<div class="wa-foot">
				<p class="wa-stats" dir="auto">
					{tx('introPaylines', `${lineCount} ${T.paylinesUpper}`, { lines: lineCount })} &nbsp;/&nbsp; {tx('introMaxWin', `MAX WIN ${maxWin}×`, { max: maxWin })}
				</p>
				<p class="wa-cta" class:waiting={!ready} dir="auto">
					{ready ? tx('introTap', 'TAP TO CONTINUE') : `${tx('introLoading', 'LOADING…')} ${Math.floor(stateApp.loadingProgress ?? 0)}%`}
				</p>
			</div>
		</div>

		<!-- The studio mark. It stays while the platform splash goes. -->
		<div class="wa-studio" bind:this={studio}>
			<svg class="wa-studio-star" viewBox="0 0 100 100" role="img" aria-label="Silverstars 777">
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

	/* backdrop motions, after SceneLife.svelte's kinds */
	@keyframes swing {
		0%,
		100% {
			transform: rotate(calc(var(--amp) * -1));
		}
		50% {
			transform: rotate(var(--amp));
		}
	}

	@keyframes flicker {
		0%,
		100% {
			transform: scale(1, 1);
			opacity: 1;
		}
		23% {
			transform: scale(0.96, 1.06);
			opacity: 0.92;
		}
		51% {
			transform: scale(1.03, 0.95);
			opacity: 1;
		}
		77% {
			transform: scale(0.98, 1.04);
			opacity: 0.88;
		}
	}

	@keyframes glow {
		0%,
		100% {
			opacity: 0.82;
		}
		50% {
			opacity: 1;
		}
	}

	@keyframes rise {
		0% {
			transform: translateY(0) scale(0.92);
			opacity: 0;
		}
		25% {
			opacity: 0.8;
		}
		100% {
			transform: translateY(var(--rise)) scale(1.08);
			opacity: 0;
		}
	}

	.wa-intro {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: clamp(0.8rem, 2.5vh, 2rem) clamp(1rem, 3vw, 3rem);
		box-sizing: border-box;
		cursor: pointer;
		overflow: hidden;
		color: var(--hs-ui-ink);
		font-family: var(--gb-body-font, sans-serif);
		background: var(--hs-ui-parchment);
		opacity: 0;
		transition: opacity 0.35s ease;
	}

	.wa-intro.armed {
		opacity: 1;
	}

	/* 16:9 box that covers the window, centred — the board's backdrop fit */
	.wa-scene {
		position: absolute;
		left: 50%;
		top: 50%;
		width: max(100vw, calc(100vh * 16 / 9));
		aspect-ratio: 16 / 9;
		transform: translate(-50%, -50%);
		pointer-events: none;
	}

	.wa-plate {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		display: block;
	}

	.wa-layer {
		position: absolute;
	}

	.wa-move {
		display: block;
		width: 100%;
		height: auto;
	}

	.wa-swing,
	.wa-flutter {
		animation: swing var(--period) ease-in-out infinite var(--delay);
	}

	.wa-flicker {
		animation: flicker 1s ease-in-out infinite var(--delay);
	}

	.wa-glow,
	.wa-twinkle {
		animation: glow var(--period) ease-in-out infinite var(--delay);
	}

	.wa-rise {
		animation: rise var(--period) ease-out infinite var(--delay);
	}

	/* The plate pushed back toward paper behind the type; the edges keep the
	   scene. Paper, not a dark scrim: this backdrop is parchment. */
	.wa-wash {
		position: absolute;
		inset: 0;
		pointer-events: none;
		background: radial-gradient(
			ellipse 62% 70% at 50% 52%,
			rgba(var(--hs-ui-bone-rgb), 0.72) 0%,
			rgba(var(--hs-ui-bone-rgb), 0.45) 55%,
			rgba(var(--hs-ui-bone-rgb), 0.08) 100%
		);
	}

	/* Pop-out S: four panels of rules text cannot fit 400 px across at a size
	   anyone can read, so the card shows each panel's icons and title only (the
	   full text is one tap away in the rules), plus the lines and max win and
	   TAP TO CONTINUE. Logo and volatility step aside too. */
	.wa-stage.compact :global(.wa-logo),
	.wa-stage.compact .wa-panel p {
		display: none;
	}
	.wa-stage.compact {
		gap: 0.3rem;
	}
	/* "CONVERSION" touched the frame at 400 px */
	.wa-stage.compact .wa-panel h2 {
		letter-spacing: 0;
		font-size: 0.78rem;
	}
	.wa-stage {
		position: relative;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: clamp(0.45rem, 1.3vh, 0.9rem);
		width: min(66rem, 100%);
		margin: 0 auto;
		flex-shrink: 0;
		transform-origin: 50% 50%;
	}

	.wa-stage.portrait {
		width: min(30rem, 100%);
	}

	.wa-logo {
		width: clamp(13rem, 28vw, 24rem);
		height: auto;
		image-rendering: pixelated; /* 12-19 the KO logo is 200x110 pixel art */
		filter: drop-shadow(0 4px 10px rgba(var(--hs-ui-ink-deep-rgb), 0.35));
	}

	.wa-logo-h {
		position: relative;
		margin: 0;
		line-height: 0;
		animation: riseIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both;
	}
	/* the glove sits exactly over its own pixels in the logo (134,16 – 200,68 of 200x110) and punches out at the
	   player from its bracket: wind (a nudge back), the jab (big), a recoil, settle — hard steps, pixel art. It only
	   ever grows from 1, so the original under it is always covered. */
	.wa-glove {
		position: absolute;
		left: 67%;
		top: 14.545%;
		width: 33%;
		height: 47.273%;
		image-rendering: pixelated;
		transform-origin: 4% 62%;
		pointer-events: none;
		animation: ko-glove-punch 1.7s infinite;
		animation-timing-function: steps(1, end);
	}
	@keyframes ko-glove-punch {
		0% { transform: none; }
		55% { transform: translate(2%, 2%) scale(1.04); }
		61% { transform: translate(-2%, 1%) scale(1.02); }
		64% { transform: translate(6%, -6%) scale(1.42); }
		68% { transform: translate(5%, -5%) scale(1.36); }
		73% { transform: translate(3%, -3%) scale(1.2); }
		78% { transform: translate(1%, -1%) scale(1.08); }
		83% { transform: translate(3%, -2%) scale(1.16); }
		88%, 100% { transform: none; }
	}
	.wa-stage.compact .wa-glove {
		display: none;
	}

	.wa-stage.portrait .wa-logo {
		width: min(80vw, 22rem);
	}

	.wa-panels {
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		gap: clamp(0.5rem, 1.1vw, 0.85rem);
		width: 100%;
	}

	/* Narrow landscape (a small popout) keeps four columns; narrow portrait
	   stacks them as rows with the icon on the left. */
	.wa-stage.portrait .wa-panels {
		grid-template-columns: 1fr;
		gap: 0.45rem;
	}

	/* The feature cards: cream paper (--hs-ui-bone) with the old-gold rule and ink
	   edge of the HUD panels (hud/panel.png). */
	.wa-panel {
		position: relative;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.35rem;
		padding: 0.35rem 0.4rem 0.45rem;
		box-sizing: border-box;
		/* Loot Knight 12-05: a stepped slate plate (ui/frame_panel.png), light text on it */
		border: 18px solid transparent;
		border-image: var(--card) 32 fill / 18px stretch;
		image-rendering: pixelated;
		color: var(--hs-ui-parchment);
		text-align: center;
		filter: drop-shadow(0 5px 0 rgba(var(--hs-ui-ink-deep-rgb), 0.5));
		animation: riseIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both;
		animation-delay: var(--delay);
	}

	.wa-stage.portrait .wa-panel {
		display: grid;
		grid-template-columns: 5.6rem 1fr;
		align-items: center;
		gap: 0.55rem;
		padding: 0.15rem 0.3rem;
		border-width: 12px;
		border-image-width: 12px;
		text-align: start;
	}

	.wa-panel-icons {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.25rem;
		min-height: 3.6rem;
	}

	.wa-panel-icons :global(.wa-icon) {
		width: 3.3rem;
		height: 3.3rem;
		object-fit: contain;
		filter: drop-shadow(0 2px 4px rgba(var(--hs-ui-ink-deep-rgb), 0.35));
	}

	.wa-panel-icons :global(.wa-icon.sm) {
		width: 2rem;
		height: 2rem;
		align-self: flex-end;
	}

	.wa-panel-icons :global(.wa-icon.lg) {
		width: 3.6rem;
		height: 3.6rem;
	}

	/* the three standing heroes (112 x 160 art px each), crisp pixels, a little overlap */
	.wa-panel-icons :global(.wa-icon.hero) {
		width: 3.9rem;
		height: 3.9rem;
		margin: 0 -0.9rem;
		image-rendering: pixelated;
	}

	.wa-stage.portrait .wa-panel-icons {
		min-height: 2.6rem;
		gap: 0.1rem;
	}

	.wa-stage.portrait .wa-panel-icons :global(.wa-icon) {
		width: 2.1rem;
		height: 2.1rem;
	}

	.wa-stage.portrait .wa-arrow {
		width: 0.8rem;
	}

	.wa-stage.portrait .wa-panel-icons :global(.wa-icon.sm) {
		width: 1.4rem;
		height: 1.4rem;
	}

	.wa-stage.portrait .wa-panel-icons :global(.wa-icon.lg) {
		width: 2.6rem;
		height: 2.6rem;
	}

	.wa-arrow {
		width: 1.1rem;
		height: auto;
		flex-shrink: 0;
	}

	.wa-arrow path {
		fill: none;
		stroke: var(--hs-ui-wine);
		stroke-width: 2.6;
		stroke-linecap: round;
		stroke-linejoin: round;
	}

	/* the bar's own Buy button in miniature (pixel art: no smoothing) */
	.wa-buy-plate {
		position: relative;
		display: block;
		width: 4.6rem;
		aspect-ratio: 1;
		image-rendering: pixelated;
		background: var(--plate) center / 100% 100% no-repeat;
	}
	/* as on the bar (MummyBar): the glove between the top rivets, the caption above the bottom ones */
	.wa-buy-glove {
		position: absolute;
		left: 27%;
		top: 17%;
		width: 46%;
		height: 46%;
		image-rendering: pixelated;
	}
	.wa-buy-word {
		position: absolute;
		left: 15%;
		right: 15%;
		top: 63%;
		font-family: var(--hs-type-title-font);
		font-weight: 700;
		font-size: 0.56rem;
		line-height: 1.1;
		text-align: center;
		white-space: nowrap;
		color: var(--hs-ui-ink-deep);
	}
	.wa-stage.portrait .wa-buy-word {
		font-size: 0.42rem;
	}

	.wa-stage.portrait .wa-buy-plate {
		width: 3.4rem;
	}

	.wa-panel-text {
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
		min-width: 0;
	}

	.wa-panel h2 {
		margin: 0;
		font-family: var(--hs-type-title-font, var(--gb-display-font, sans-serif));
		font-size: clamp(0.82rem, 1.5vw, 1.02rem);
		font-weight: 800;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--hs-ui-gold-light);
		text-shadow: 2px 2px 0 var(--hs-ui-ink-deep);
	}

	.wa-panel p {
		margin: 0;
		font-size: clamp(0.7rem, 1.1vw, 0.8rem);
		line-height: 1.42;
		color: var(--hs-ui-parchment);
	}

	.wa-stage.portrait .wa-panel h2 {
		font-size: 0.84rem;
	}

	.wa-stage.portrait .wa-panel p {
		font-size: 0.72rem;
		line-height: 1.35;
	}

	.wa-foot {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.2rem;
		padding: 0 1rem;
		border: 15px solid transparent;
		border-image: var(--card) 32 fill / 15px stretch;
		image-rendering: pixelated;
		color: var(--hs-ui-parchment);
		filter: drop-shadow(0 4px 0 rgba(var(--hs-ui-ink-deep-rgb), 0.5));
		animation: riseIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both 0.36s;
	}

	.wa-stats {
		margin: 0;
		font-family: var(--hs-type-title-font, var(--gb-display-font, sans-serif));
		font-size: clamp(0.72rem, 1.4vw, 0.92rem);
		font-weight: 700;
		letter-spacing: 0.12em;
		color: var(--hs-ui-parchment);
	}

	.wa-cta {
		margin: 0;
		font-family: var(--hs-type-title-font, var(--gb-display-font, sans-serif));
		font-size: clamp(0.8rem, 1.6vw, 1rem);
		font-weight: 800;
		letter-spacing: 0.22em;
		color: var(--hs-ui-gold-light);
		animation: ctaPulse 1.7s ease-in-out infinite;
	}

	/* While loading it is a status line, not an invitation. */
	.wa-cta.waiting {
		animation: none;
		opacity: 0.6;
		letter-spacing: 0.14em;
		color: var(--hs-ui-parchment);
	}

	.wa-studio {
		position: absolute;
		left: clamp(0.8rem, 2vw, 1.6rem);
		bottom: clamp(0.7rem, 2vh, 1.3rem);
		display: flex;
		align-items: center;
		gap: 0.45rem;
		color: var(--hs-ui-ink);
		font-family: var(--hs-type-title-font, var(--gb-display-font, sans-serif));
		font-size: clamp(0.55rem, 1vw, 0.7rem);
		font-weight: 700;
		letter-spacing: 0.14em;
	}

	.wa-studio-star {
		width: clamp(1.1rem, 2.2vw, 1.5rem);
		height: clamp(1.1rem, 2.2vw, 1.5rem);
		flex-shrink: 0;
	}

	.wa-studio-star text {
		fill: currentColor;
		font-family: var(--hs-type-title-font, var(--gb-display-font, sans-serif));
		font-size: 30px;
		font-weight: 700;
	}

	/* Ambient loops are decoration: skipped under reduced motion. */
	@media (prefers-reduced-motion: reduce) {
		.wa-glove {
			animation: none;
		}
		.wa-move,
		.wa-cta {
			animation: none !important;
		}
	}

	/* 12-02: the cards' pictures keep moving while the card waits (a static opening card read as a still) */
	/* 12-19: the pictures act (IntroCel plays the game's own drawings); the buy tile's glove punches */
	.wa-buy-glove {
		animation: ko-buy-punch 1.6s infinite steps(1, end);
	}
	@keyframes ko-buy-punch {
		0%, 50% { transform: none; }
		56% { transform: translateX(-6%); }
		62% { transform: translateX(12%) scale(1.14); }
		70% { transform: translateX(8%) scale(1.08); }
		78% { transform: translateX(3%); }
		86%, 100% { transform: none; }
	}
	@media (prefers-reduced-motion: reduce) {
		.wa-buy-glove { animation: none; }
	}
</style>
