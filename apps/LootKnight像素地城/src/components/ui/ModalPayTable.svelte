<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import config from '../../game/config';
	import { popupGhost } from './popupGhost';
	import { getSocialTerms } from '../../game/socialTerms';
	import assets from '../../game/assets';
	import { commonText, numberIn, rulesLang } from '../../game/rulesCommon';
	import { gameRulesText } from '../../game/rulesText';
	import { FEATURE_RULES } from '../../game/featureRules';
	import { SYMBOL_CARD } from '../../game/constants';
	import PixelAnim from './PixelAnim.svelte';
	import { symbolAct } from '../../game/htmlActs';
	import { onMount } from 'svelte';

	type PayRow = { name: string; img: string; card: string; label: string; pays: { count: number; value: number }[] };
	/** review 2026-11-18: the paytable shows each symbol on its board card */
	const cardSrc = (name: string) => {
		const key = SYMBOL_CARD[name] as keyof typeof assets | undefined;
		const asset = key ? (assets[key] as { src?: string } | undefined) : undefined;
		return asset?.src ?? '';
	};

	const SYMBOL_ASSET: Record<string, keyof typeof assets> = {
		H1: 'bbH1', H2: 'bbH2', H3: 'bbH3', H4: 'bbH4', H5: 'bbH5',
		L1: 'bbL1', L2: 'bbL2', L3: 'bbL3', L4: 'bbL4',
		W: 'bbW', CAR: 'hhCarRest', VS: 'bbVS', KILL: 'bbKILL', S: 'bbS',
	};

	// Must match the drawn art (ART_AUDIO_BRIEF.md §2). These were still Hot Miami's
	// names — the art is a briefcase of notes and the label read "Flamingo", the
	// art is a whiskey glass and the label read "Boombox". A paytable that names
	// the symbol beside a picture of a different symbol is the single most
	// checkable thing in the panel, and it does not survive submission.
	//
	// Named from the DELIVERED ART, not from the brief — the two disagreed on
	// H5, where ART_AUDIO_BRIEF.md §2 specified a uniform number patch and the
	// art drew tally marks on a cloth patch. The paytable has to say what the
	// player is looking at.
	//
	// This whole map was still Capo Nostra's on 2026-09-14 — Signet Ring, City
	// Skyline, Briefcase, Whiskey & Cigar, Black Sedan, Vault Door, Tommy Gun —
	// shipped in the built bundle over completely different prison artwork. It is
	// the same failure the reskin skill names as its own example ("a paytable
	// naming a briefcase Flamingo"), and no guard catches it: the labels are
	// valid strings and every asset resolves.
	//
	// "Cash Case" and "Money Case" are both out: design/check_social_words.mjs
	// bans `cash` and `money` in player-facing copy.
	// The names live in game/rulesText.ts, in every language the UI ships (2026-10-13).

	// keep high -> low ordering for readability
	const ORDER = ['W', 'CAR', 'VS', 'KILL', 'S', 'H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4'];
	// rows that carry a sentence instead of pay chips. 1123E: their names grew to two or three words
	// (Racing Car, WHEEL TO WHEEL, EXTRA LAP, Trophy — Scatter) and were squeezed into a column a word
	// wide ("Trophy / — / Scatter"): the name now stays on one line, and on a narrow screen the
	// sentence goes under the symbol at full width.
	const SPECIAL_ROWS = new Set(['CAR', 'VS', 'KILL', 'S']);

	// the maths cap, from config (never typed: brief 1123E)
	const maxWin = config.betModes.base.max_win;

	const imgSrc = (name: string) => {
		const key = SYMBOL_ASSET[name];
		const asset = key ? (assets[key] as { src?: string } | undefined) : undefined;
		return asset?.src ?? '';
	};

	// Social play forbids betting terminology in player-facing copy. The words are
	// shared with ModalGameRules through one module rather than re-declared here —
	// this panel and that one describe the same game, and when each kept its own
	// copy the two drifted, which is precisely what certification flagged.
	const T = getSocialTerms();
	// Same tables as ModalGameRules (game/rulesCommon.ts + game/rulesText.ts):
	// the player's language, English built from T for English and social play.
	const lang = rulesLang();
	const C = commonText(lang, T, stateUrlDerived.social());
	const G = gameRulesText(lang, T, stateUrlDerived.social());
	// English keeps exactly the formatting it had (0.4, 20,000).
	const num = (value: number) => (lang === 'en' ? value.toLocaleString() : numberIn(lang, value));
	const payValue = (value: number) => (lang === 'en' ? String(value) : numberIn(lang, value));

	// FREE GAME's spin count, from the one module that states the feature's rules.
	const FREE_SPINS = FEATURE_RULES.freeSpins;

	// Fixed paylines, each an array of row indices (0 = top row). Rendered below
	// as mini boards with the line's cells lit, so a player can see the actual
	// shapes instead of being told a number.
	//
	// Both dimensions come from config. They were hardcoded 5x5 for this 5x4
	// game, so every payline thumbnail drew a permanently dead bottom row.
	const REELS = config.numReels;
	const ROWS = config.numRows[0];
	const paylines = Object.entries(config.paylines as Readonly<Record<string, readonly number[]>>)
		.map(([id, cells]) => ({ id: Number(id), cells }))
		.sort((a, b) => a.id - b.id);

	const isLit = (cells: readonly number[], reel: number, row: number) => cells[reel] === row;

	const rows: PayRow[] = ORDER.filter((name) => name in config.symbols).map((name) => {
		const symbol = (config.symbols as Record<string, { paytable?: readonly { readonly [k: string]: number }[] | null }>)[
			name
		];
		const pays = (symbol.paytable ?? []).map((entry) => {
			const [count, value] = Object.entries(entry)[0];
			return { count: Number(count), value: Number(value) };
		});
		return { name, img: imgSrc(name), card: cardSrc(name), label: G.symbols[name as keyof typeof G.symbols] ?? name, pays };
	});

	/* 12-12 polish: special symbols as feature cards (accent rule + drawn act in a lit well), the pay symbols as a
	   card grid, highest pay first. One symbol plays its drawn act at a time (restraint: an act, then rest). */
	const ACCENT: Record<string, string> = { W: '#ffce73', CAR: '#d34242', VS: '#9b5ad8', KILL: '#e88a3c', S: '#ed713e' };
	type Anim = Record<string, unknown>;
	const SPECIAL_ANIM: Record<string, Anim> = {
		CAR: { atlas: assets.hhCarDrive.src, fps: 14, flip: true, pauseMs: 900 },
		VS: { ...symbolAct('VS'), pauseMs: 2600, delayMs: 300 },
		KILL: { ...symbolAct('KILL'), pauseMs: 2600, delayMs: 1500 },
		S: { ...symbolAct('S'), pauseMs: 2600, delayMs: 900 },
	};
	const specials = rows.filter((r) => r.name === 'W' || SPECIAL_ROWS.has(r.name));
	const high = rows.filter((r) => r.name.startsWith('H'));
	const low = rows.filter((r) => r.name.startsWith('L'));
	const byPay = (pays: PayRow['pays']) => [...pays].sort((a, b) => b.count - a.count);
	const PLAY_ORDER = [...high, ...low].map((r) => r.name);
	let spot = $state('');
	let hover = $state('');
	onMount(() => {
		let i = 0;
		const id = setInterval(() => {
			spot = PLAY_ORDER[i % PLAY_ORDER.length];
			i += 1;
		}, 1900);
		return () => clearInterval(id);
	});
</script>

{#snippet payCard(row: PayRow, big: boolean)}
	<div
		class="lk-sym"
		class:big
		role="group"
		aria-label={row.label}
		onpointerenter={() => (hover = row.name)}
		onpointerleave={() => (hover = '')}
	>
		<div class="lk-sym-well" style={row.card ? `background-image: url(${row.card})` : ''}>
			<PixelAnim class="lk-sym-anim" {...symbolAct(row.name)} active={hover === row.name || (!hover && spot === row.name)} label={row.label} />
		</div>
		<span class="lk-sym-name">{row.label}</span>
		<ol class="lk-sym-pays">
			{#each byPay(row.pays) as pay, k (pay.count)}
				<li class:top={k === 0}><b>{pay.count}</b><em>{payValue(pay.value)}</em></li>
			{/each}
		</ol>
	</div>
{/snippet}

{#if stateModal.modal?.name === 'payTable'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="wp-paytable" use:popupGhost dir={C.dir}>
			<h2>{C.payTableTitle}</h2>
			<p class="wp-note">{C.ptNote(Object.keys(config.paylines).length)}</p>

			<div class="lk-specials">
				{#each specials as row, i (row.name)}
					<div class="lk-spec" style:--accent={ACCENT[row.name]} style="animation-delay: {i * 50}ms">
						<div class="lk-spec-well" class:car={row.name === 'CAR'}>
							{#if SPECIAL_ANIM[row.name]}
								<PixelAnim class="lk-spec-anim" {...SPECIAL_ANIM[row.name]} label={row.label} />
							{:else if row.img}
								<span class="lk-spec-card" style={row.card ? `background-image: url(${row.card})` : ''}><img src={row.img} alt={row.label} /></span>
							{/if}
						</div>
						<div class="lk-spec-body">
							<strong>{row.label}</strong>
							{#if row.name === 'S'}
								<p>{G.scatter(FREE_SPINS)}</p>
							{:else if row.name === 'CAR' || row.name === 'VS' || row.name === 'KILL'}
								<p>{G.special[row.name]}</p>
							{:else if row.pays.length}
								<span class="lk-spec-pays">
									{#each byPay(row.pays) as pay (pay.count)}
										<span class="wp-pay-chip"><b>{pay.count}</b> &times; <em>{payValue(pay.value)}</em></span>
									{/each}
								</span>
							{/if}
						</div>
					</div>
				{/each}
			</div>

			<div class="lk-divider" aria-hidden="true"><i></i></div>
			<div class="lk-syms high">
				{#each high as row (row.name)}{@render payCard(row, true)}{/each}
			</div>
			<div class="lk-syms low">
				{#each low as row (row.name)}{@render payCard(row, false)}{/each}
			</div>

			<div class="lk-divider" aria-hidden="true"><i></i></div>
			<h3 class="wp-lines-title">{C.ptLinesTitle(paylines.length)}</h3>
			<p class="wp-note">{C.ptLinesNote(paylines.length)}</p>

			<div class="wp-lines">
				{#each paylines as line (line.id)}
					<div class="wp-line">
						<div class="wp-line-grid" style:--reels={REELS}>
							{#each Array(ROWS) as _, row (row)}
								{#each Array(REELS) as _, reel (reel)}
									<span class="wp-cell" class:lit={isLit(line.cells, reel, row)}></span>
								{/each}
							{/each}
						</div>
						<!-- numbered 1–50 for the player; config keys are 0-based -->
						<span class="wp-line-id">{line.id + 1}</span>
					</div>
				{/each}
			</div>

			<p class="wp-note">{G.ptFoot(num(maxWin))}</p>
		</div>
	</Popup>
{/if}

<style lang="scss">
	/* ─── entrance animation ─── */
	@keyframes slideUp {
		from {
			opacity: 0;
			transform: translateY(18px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	@keyframes rowSlideIn {
		from {
			opacity: 0;
			transform: translateX(-12px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}

	@keyframes shimmer {
		0% { background-position: -200% center; }
		100% { background-position: 200% center; }
	}

	.wp-paytable {
		/* sit above the Popup's full-screen click-to-close layer (z-index 2),
		   otherwise the overlay swallows wheel/touch events and blocks scrolling */
		position: relative;
		z-index: 100;
		display: flex;
		flex-direction: column;
		gap: 0.85rem;
		width: min(46rem, 92vw);
		max-width: 46rem;
		max-height: 86vh;
		overflow-y: auto;
		-webkit-overflow-scrolling: touch;
		overscroll-behavior: contain;
		padding: 0.6rem 0.9rem;
		/* Loot Knight 12-05: the panel is a stepped slate plate (ui/frame_panel.png, game/pixelFrames.ts) */
		box-sizing: border-box;
		border: 24px solid transparent;
		border-image: var(--lk-frame-panel) 32 fill / 24px stretch;
		image-rendering: pixelated;
		color: var(--capo-bone);
		text-align: center;
		/* Body copy in Saira.

		   These two panels are NOT rendered inside .pop-up-wrap — verified in the
		   running game, the parent chain is div > div > body — so every
		   :global(.pop-up-wrap p) rule in Modals.svelte misses them and they
		   inherited the font from <body>, which the shared template still sets to
		   'proxima-nova'. That is a domain-locked Adobe Typekit face this app never
		   loads, so it resolved to the browser's default sans and these panels ran
		   in the operating system's UI font: the exact "standard fonts" finding
		   game/fonts.ts records certification raising once already. Confirmed live
		   with getComputedStyle before the fix, which reported proxima-nova on the
		   paragraph under the PAY TABLE heading. */
		font-family: var(--gb-body-font);
		animation: slideUp 0.4s cubic-bezier(0.22, 1, 0.36, 1) both;

		/* custom scrollbar */
		/* square gold scrollbar on an ink track (pixel UI) */
		&::-webkit-scrollbar {
			width: 6px;
		}


		&::-webkit-scrollbar-track {
			background: rgba(var(--capo-bone-rgb), 0.04);
			border-radius: 4px;
		}
		&::-webkit-scrollbar-thumb {
			background: linear-gradient(180deg, var(--capo-gold) 0%, var(--capo-gold-light) 100%);
			border-radius: 4px;
		}

		h2 {
			margin: 0 0 0.25rem;
			text-align: center;
			font-size: 1.75rem;
			font-weight: 700;
			letter-spacing: 0.1em;
			font-family: var(--hm-title-font);
			color: var(--capo-gold-light);
			text-shadow: 3px 3px 0 var(--capo-ink-deep);
			display: flex;
			align-items: center;
			justify-content: center;
			gap: 0.8rem;
			&::before,
			&::after {
				content: '';
				width: 3.5rem;
				height: 4px;
				background: linear-gradient(90deg, transparent 0 25%, var(--capo-gold) 25% 50%, transparent 50% 62%, var(--capo-gold) 62%);
				box-shadow: 2px 2px 0 var(--capo-ink-deep);
			}
			&::after { transform: scaleX(-1); }
		}
	}

	.wp-note {
		margin: 0;
		font-size: 0.82rem;
		opacity: 0.7;
		line-height: 1.5;
		letter-spacing: 0.02em;
	}

	/* ─── payline diagrams: one mini board per payline, lit cells in reel gold.
	   Count and dimensions are derived from config (REELS/ROWS above), so no
	   number belongs in this comment — it used to say "15 mini 5x5 boards" for
	   a 14-payline 5x4 game. ─── */
	.wp-lines-title {
		margin: 0.5rem 0 0;
		font-size: 1.05rem;
		font-family: var(--hm-title-font);
		font-weight: 700;
		letter-spacing: 0.14em;
		color: var(--capo-gold);
	}

	.wp-lines {
		display: grid;
		/* auto-fit keeps the sheet readable from phone to desktop without
		   hard-coding a column count */
		grid-template-columns: repeat(auto-fit, minmax(4.6rem, 1fr));
		gap: 0.55rem;
	}

	.wp-line {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.28rem;
		padding: 0.5rem 0.35rem 0.4rem;
		background: var(--capo-ink-deep);
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--lk-stone);

		&:hover {
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--capo-gold-dark);
		}
	}

	.wp-line-grid {
		display: grid;
		/* one column per reel, from config (this was a fixed 5 on a 6-reel grid) */
		grid-template-columns: repeat(var(--reels), 1fr);
		gap: 2px;
		width: 100%;
		max-width: 4.2rem;
	}

	.wp-cell {
		aspect-ratio: 1;
		background: var(--lk-slate);

		&.lit {
			background: var(--capo-gold);
			box-shadow: inset -2px -2px 0 var(--capo-gold-dark);
		}
	}

	.wp-line-id {
		font-size: 0.7rem;
		font-weight: 700;
		font-family: var(--hm-number-font);
		letter-spacing: 0.06em;
		color: var(--capo-gold);
	}

	/* each pay is a small stepped stone chip; numbers in the pixel face, tabular */
	.wp-pay-chip {
		display: inline-flex;
		align-items: center;
		gap: 0.25rem;
		padding: 0 0.15rem;
		border: 9px solid transparent;
		border-image: var(--lk-btn-stone) 32 fill / 9px stretch;
		image-rendering: pixelated;
		font-family: var(--hm-number-font);
		font-variant-numeric: tabular-nums;
		color: var(--capo-parchment);

		b {
			color: var(--capo-gold-light);
			font-weight: 700;
		}

		em {
			font-style: normal;
			font-weight: 700;
			color: var(--capo-gold-light);
		}
	}




	/* ─── 12-12 polish ─── */
	@keyframes cardIn {
		from { opacity: 0; transform: translateY(8px); }
		to { opacity: 1; transform: translateY(0); }
	}

	/* special symbols: two-up feature cards, an accent rule on top, the drawn act in a lit well */
	.lk-specials {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 8px;
		text-align: start;
	}
	.lk-spec {
		display: flex;
		align-items: center;
		gap: 0.7rem;
		padding: 8px 10px 8px 8px;
		background: var(--capo-ink-deep);
		box-shadow: inset 3px 3px 0 #000, inset -3px -3px 0 var(--lk-stone);
		border-top: 4px solid var(--accent);
		animation: cardIn 0.3s steps(3) both;
	}
	.lk-spec:last-child:nth-child(odd) { grid-column: 1 / -1; }
	.lk-spec-well {
		flex: 0 0 5.2rem;
		height: 4.4rem;
		display: flex;
		align-items: center;
		justify-content: center;
		background: radial-gradient(ellipse 50% 58% at 50% 62%, color-mix(in srgb, var(--accent) 42%, transparent) 0%, transparent 74%);
	}
	.lk-spec-well :global(.lk-spec-anim) { height: 100%; width: auto; max-width: 100%; }
	/* the dash sheet has room for the run on its canvas: drawn larger so the knight matches the other acts */
	.lk-spec-well.car :global(.lk-spec-anim) { height: 150%; max-width: 150%; }
	.lk-spec-well { overflow: visible; }
	.lk-spec-card {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 5rem;
		height: 3.3rem;
		background-size: 100% 100%;
		image-rendering: pixelated;
		img { width: 2.9rem; height: 2.9rem; object-fit: contain; image-rendering: pixelated; }
	}
	.lk-spec-body {
		min-width: 0;
		strong {
			display: block;
			font-family: var(--hm-title-font);
			font-size: 1rem;
			letter-spacing: 0.06em;
			color: var(--capo-gold-light);
			text-shadow: 2px 2px 0 #000;
		}
		p {
			margin: 3px 0 0;
			font-size: 0.82rem;
			line-height: 1.35;
			color: var(--capo-parchment);
			overflow-wrap: anywhere;
		}
	}
	.lk-spec-pays { display: flex; flex-wrap: wrap; gap: 0.35rem; margin-top: 4px; font-size: 0.9rem; }

	/* a stepped gold rule with a gem in the middle between the sections */
	.lk-divider {
		display: flex;
		align-items: center;
		gap: 8px;
		margin: 0.1rem 0;
		&::before,
		&::after {
			content: '';
			flex: 1;
			height: 3px;
			background: linear-gradient(90deg, transparent, var(--capo-gold-dark) 30%, var(--capo-gold-dark) 70%, transparent);
		}
		i {
			width: 10px;
			height: 10px;
			background: var(--capo-gold);
			box-shadow: inset -2px -2px 0 var(--capo-gold-dark), 2px 2px 0 #000;
			transform: rotate(45deg);
		}
	}

	/* pay symbols: one card each, highest pay on top in gold */
	.lk-syms {
		display: grid;
		gap: 8px;
		&.high { grid-template-columns: repeat(5, minmax(0, 1fr)); }
		&.low { grid-template-columns: repeat(4, minmax(0, 1fr)); padding-inline: 6%; }
	}
	.lk-sym {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 4px;
		padding: 8px 6px 7px;
		background: linear-gradient(180deg, #2c3148 0%, var(--capo-ink-deep) 70%);
		box-shadow: inset 3px 3px 0 var(--lk-stone), inset -3px -3px 0 #000;
		animation: cardIn 0.3s steps(3) both;
		transition: transform 0.12s steps(2);
		&:hover {
			transform: translateY(-2px);
			box-shadow: inset 3px 3px 0 var(--capo-gold-dark), inset -3px -3px 0 #000;
		}
	}
	.lk-sym-well {
		position: relative;
		width: 100%;
		max-width: 6.2rem;
		aspect-ratio: 46 / 31;
		display: flex;
		align-items: center;
		justify-content: center;
		background-size: 100% 100%;
		background-repeat: no-repeat;
		image-rendering: pixelated;
	}
	/* the act canvas is 70 px with the resting art 42 px in its middle: drawn at 70/42 of the art's size so the
	   resting frame sits where the card's own symbol would, and the act's reach can leave the card */
	.lk-sym-well :global(.lk-sym-anim) {
		position: absolute;
		left: 50%;
		top: 50%;
		width: 118%;
		height: auto;
		transform: translate(-50%, -50%);
		pointer-events: none;
	}
	.lk-sym:not(.big) .lk-sym-well { max-width: 5.2rem; }
	.lk-sym-well { margin-bottom: 2px; }
	.lk-sym-name {
		font-family: var(--hm-title-font);
		font-size: 0.78rem;
		letter-spacing: 0.05em;
		line-height: 1.15;
		min-height: 2.3em;
		display: flex;
		align-items: center;
		color: var(--capo-parchment);
	}
	.lk-sym-pays {
		list-style: none;
		margin: 0;
		padding: 0;
		width: 100%;
		display: grid;
		gap: 2px;
		font-family: var(--hm-number-font);
		font-variant-numeric: tabular-nums;
		li {
			display: flex;
			justify-content: space-between;
			padding: 1px 6px;
			background: rgba(0, 0, 0, 0.28);
			font-size: 0.85rem;
			color: var(--capo-parchment);
		}
		b { font-weight: 700; opacity: 0.75; }
		b::after { content: '×'; margin-inline-start: 1px; }
		em { font-style: normal; font-weight: 700; color: var(--capo-gold-light); }
		li.top {
			background: color-mix(in srgb, var(--capo-gold-dark) 45%, #000);
			box-shadow: inset 0 -2px 0 var(--capo-gold-dark);
			em { color: #fff3c4; text-shadow: 1px 1px 0 #000; }
		}
	}

	@media (max-width: 620px) {
		.lk-specials { grid-template-columns: 1fr; }
		.lk-syms.high { grid-template-columns: repeat(3, minmax(0, 1fr)); }
		.lk-syms.low { grid-template-columns: repeat(2, minmax(0, 1fr)); padding-inline: 0; }
	}
</style>
