<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived, LEGAL_NOTICE } from 'state-shared';

	import { base } from '$app/paths';

	import config from '../../game/config';
	import { removedLabelAtLevel, removedLabelsAtLevel } from '../../game/chefMeter';
	import { getSocialTerms } from '../../game/socialTerms';
	import { MODE_NAMES } from '../../game/betModeMeta';

	// Shared with the pay table — the two panels describe the same game and must
	// use the same words for it. See socialTerms.ts.
	const T = getSocialTerms();
	const social = stateUrlDerived.social();

	// Controls guide. Each row shows the control as the bet bar draws it, so a
	// player matches what they read to what they see rather than decoding a
	// name. The bar is v3 (ui/MummyBar.svelte, 2026-11-10), laid out like Sumo
	// Monkey's since 12-09: the buy sign beside the board (upright: the jar tile
	// in the controls row), then one console with the menu, BALANCE, WIN, the
	// message line, − BET +, Spin, and Auto Spin over Turbo — listed in that
	// order, with the menu's own rows after the menu. Engine guideline 235 fails a guide that leaves out any
	// pressable control. Art comes from static/ (this panel is DOM): the relish
	// icons are the *_v2 files the bar loads (the guide asked for icon_<name>.png,
	// which never existed, until this rewrite).
	const ICONS = `${base}/assets/pickle`;
	type Control = {
		kind: 'tile' | 'ring' | 'spin' | 'icon' | 'readout' | 'bet' | 'steps' | 'volume';
		icon?: string;
		label?: string;
		name: string;
		text: string;
	};
	const controls: Control[] = [
		{
			kind: 'tile',
			name: T.buyBonusName,
			text: `The Pickle Jar sign hanging beside the board (on an upright screen, the jar tile at the left of the buttons above the bar). Opens the feature menu, where either Free Spins round can be ${T.bought} outright for the stated multiple of your ${T.bet}. The ${T.cost} is shown before you confirm. It is put away while Free Spins play.`,
		},
		{
			kind: 'icon',
			icon: 'menu',
			name: 'Menu',
			text: `Opens the menu above it: Info, the ${T.payTable}, Settings, and the sound effects and music volume.`,
		},
		{
			kind: 'icon',
			icon: 'info',
			name: 'Info',
			text: 'Opens these game rules.',
		},
		{
			kind: 'icon',
			icon: 'payTable',
			get name() {
				return T.payTableCaps;
			},
			text: `Lists every symbol and what it ${T.pays} for 3, 4 and 5 of a kind, and how the ${T.ways} are counted.`,
		},
		{
			kind: 'icon',
			icon: 'settings',
			name: 'Settings',
			text: 'Opens the volume controls: master volume, music and sound effects, each set separately.',
		},
		{
			kind: 'volume',
			name: 'Sound effects / music',
			text: 'The two sliders at the foot of the menu. Drag one to its left end to silence it.',
		},
		{
			kind: 'readout',
			label: 'BALANCE',
			name: 'Balance',
			text: 'Your balance. WIN beside it shows the win of the current round: 0 until a round wins, then the amount in red.',
		},
		{
			kind: 'bet',
			label: social ? 'AMOUNT' : 'BET',
			name: social ? 'Amount' : 'Bet amount',
			text: `Shows the current ${T.bet}; the line along its foot shows where it sits among the ${T.betLevels}. Tap it to open the ${T.betMenu} and choose any of them directly.`,
		},
		{
			kind: 'steps',
			name: '− / +',
			text: `Either side of the ${T.bet} (on an upright screen, either side of Spin): step it down or up through the available ${T.betLevels}, one level per press. Put away while Free Spins play.`,
		},
		{
			kind: 'spin',
			icon: 'spin',
			name: 'Spin',
			text: `Starts a round for the current ${T.bet}. The space bar does the same thing. While the reels are turning it becomes Stop, which brings them to rest early.`,
		},
		{
			kind: 'ring',
			icon: 'autoSpin',
			name: 'Auto Spin',
			text: 'Opens the rounds panel: choose how many rounds, then press Start (or Spin). While a run plays, Spin shows the rounds left; press Auto Spin or Spin to stop it early.',
		},
		{
			kind: 'ring',
			icon: 'turbo',
			name: 'Turbo',
			text: 'Shortens the spin and win presentations. A bright green button means turbo is on.',
		},
	];

	const entryVerb = T.entryVerb;
	const rtpPct = `${(config.rtp * 100).toFixed(2)}%`;
	// The fallback is only reached if the maths config is missing the field, and a
	// wrong one is worse than a crash: it would print a plausible number nobody
	// questions. 1500 was gen-2's cap and survived the change to 10,000 here.
	const maxWin = config.betModes?.base?.max_win ?? 10000;
	const reelCount = config.numReels;
	const rowCount = config.numRows?.[0] ?? 4;

	// Ways, not lines. The product of the row counts: 4x5 gives 1,024. Derived
	// rather than typed, because the board size is config-driven — this comment
	// said 3,125 for a 5x5 board right up until the board became 4x5, which is
	// the exact drift the derivation exists to prevent.
	// config.paylines does not exist in a ways game.
	const waysCount = (config.numRows ?? []).reduce((a: number, b: number) => a * b, 1);

	// Awarded spins by scatter count, straight from the maths' freespin_triggers
	// (design/sync_math_config.mjs lifts it into config). Read rather than typed
	// so the Scatter and Retriggers sections cannot drift apart, and cannot drift
	// from the game.
	const scatterSpins = Object.values(config.scatterSpins ?? { 3: 8, 4: 10, 5: 12 }).join(', ');

	// spins/start_meter and banditMeter are added to the generated config by
	// design/sync_math_config.mjs, which lifts them out of game_config.py — they
	// are not part of the SDK's exported shape.
	type BuyMode = { cost?: number; spins?: number; start_meter?: number };
	const meter = config.banditMeter as { thresholds: number[]; spinsAdded: number; mults: number[] };
	const rungs = meter.thresholds.map((at, i) => ({ at, removed: removedLabelAtLevel(i + 1) }));
	const levelAt = (count: number) => meter.thresholds.filter((t) => count >= t).length;

	const buyTiers = (['bonus', 'superbonus'] as const)
		.map((key) => {
			const mode = config.betModes[key] as BuyMode | undefined;
			const start = mode?.start_meter ?? 0;
			return { key, name: key === 'bonus' ? MODE_NAMES.BONUS : MODE_NAMES.SUPERBONUS, cost: mode?.cost, spins: mode?.spins, start, startMult: meter.mults[levelAt(start)] };
		})
		.filter((t) => t.cost !== undefined && t.spins !== undefined);

	// The most Free Spins a round can reach: its opening spins plus every meter
	// mark still above where it starts (each adds spinsAdded once). Stake asked
	// Deadwood Express (2026-10-04) to state the maximum, or say there is none.
	const maxSpinsFrom = (spins: number, start: number) =>
		spins + meter.spinsAdded * (meter.thresholds.length - levelAt(start));
	const maxScatterSpins = maxSpinsFrom(Math.max(...Object.values(config.scatterSpins ?? { 5: 15 }).map(Number)), 0);

	// Per-mode RTP and max win, read straight out of the maths config. Certification
	// asks for both to be clearly stated for every mode available.
	type BetMode = { cost?: number; rtp?: number; max_win?: number };
	const modeRows = (
		[
			['Base game', 'base'],
			[MODE_NAMES.BONUS, 'bonus'],
			[MODE_NAMES.SUPERBONUS, 'superbonus'],
		] as const
	).map(([label, key]) => {
		const mode = config.betModes?.[key] as BetMode | undefined;
		return {
			label,
			entry:
				key === 'base'
					? `Every spin — or land ${Object.keys(config.scatterSpins).join(" / ")} Scatters`
					: `${entryVerb} for ${mode?.cost}× ${T.bet}`,
			rtp: mode?.rtp !== undefined ? `${(mode.rtp * 100).toFixed(2)}%` : rtpPct,
			maxWin: `${(mode?.max_win ?? maxWin).toLocaleString()}×`,
		};
	});

</script>

{#if stateModal.modal?.name === 'gameRules'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="wp-rules" style:--paper={`url('${ICONS}/low_label.png')`}>
			<header class="gr-head"><h2>PICKLE PANIC — GAME RULES</h2></header>

			<section class="wp-card">
				<h3 style="color: #c45240 !important"><span class="wp-accent-bar"></span>How to play</h3>
				<p>
					<!-- Reels × rows ("5×4"), the order players and the industry use,
					     so it says five reels of four, not four reels of five. -->
					Pickle Panic is a {reelCount}&times;{rowCount} video slot with
					<strong>{waysCount.toLocaleString()} {T.ways}</strong>. There are no fixed lines: a
					symbol counts wherever it lands on a reel. {T.combinationDirection}. A combination
					{T.pays} when the same symbol appears on 3 or more adjacent reels starting from the
					leftmost, and the number of {T.ways} it {T.pays} is the number of that symbol on each
					of those reels multiplied together. Only the highest win per symbol is {T.paid}, and
					wins from different symbols are added together. The theoretical return to player (RTP)
					of the base game is {rtpPct}.
				</p>
			</section>

			<!-- Certification asked for a user interaction guide in the game
			     information. Kept as a definition list of the actual on-screen
			     controls, in the order they sit on the bar. -->
			<section class="wp-card">
				<h3 style="color: #c45240 !important"><span class="wp-accent-bar"></span>Controls</h3>
				<ul class="wp-controls">
					{#each controls as control (control.name)}
						<li>
							<span class="wp-control-icons" aria-hidden="true">
								{#if control.kind === 'tile'}
									<span class="wp-tile"><img src={`${ICONS}/p.webp`} alt="" /></span>
								{:else if control.kind === 'ring'}
									<span class="wp-ring" style:background-image={`url('${ICONS}/ui_button_rest.png')`}><img src={`${ICONS}/icon_${control.icon}_v2.png`} alt="" /></span>
								{:else if control.kind === 'spin'}
									<span class="wp-spin" style:background-image={`url('${ICONS}/ui_spin_rest.webp')`}><img src={`${ICONS}/icon_spin_v2.png`} alt="" /></span>
								{:else if control.kind === 'icon'}
									<img class="wp-glyph" src={`${ICONS}/icon_${control.icon}_v2.png`} alt="" />
								{:else if control.kind === 'volume'}
									<span class="wp-volume"><img class="wp-glyph" src={`${ICONS}/icon_soundOn_v2.png`} alt="" /><i></i></span>
								{:else if control.kind === 'readout'}
									<span class="wp-readout">{control.label}</span>
								{:else if control.kind === 'bet'}
									<span class="wp-betbox">{control.label}<i></i></span>
								{:else}
									<svg class="wp-steps" viewBox="-36 -18 72 36">
										{#each ['ink', 'relish'] as layer (layer)}
											<g class={layer}><path d="M-30 0 L-8 0" /><path d="M8 0 L30 0 M19 -11 L19 11" /></g>
										{/each}
									</svg>
								{/if}
							</span>
							<div>
								<span class="wp-control-name">{control.name}</span>
								<span class="wp-control-text">{control.text}</span>
							</div>
						</li>
					{/each}
				</ul>
				<p class="wp-modes-note">
					Where a win presentation is playing, tapping anywhere skips to the end of it.
				</p>
			</section>

			<section class="wp-card">
				<h3 style="color: #c45240 !important"><span class="wp-accent-bar"></span>RTP &amp; Max Win by mode</h3>
				<!--
					Scroll wrapper, and the unit lifted out of every row into the header.

					Three of this table's four columns are white-space: nowrap, so they
					cannot shrink: "Hold and Spin", "96.00%" and "10,000× amount" need
					roughly 270px between them before the "How to enter" column gets a
					single pixel. The modal is width: min(36rem, 90vw), which on a
					360px-wide phone leaves 268px inside the padding — so the table was
					already over budget on a layout this game supports, and social play
					was worse than real-money play because "amount" is longer than "bet".

					Removing the per-row unit saves the widest of the three and is a
					content improvement on its own: the note directly under the table
					already says what the multiple is of, so it was being said six times.
				-->
				<div class="wp-modes-scroll">
					<table class="wp-modes">
						<thead>
							<tr>
								<th scope="col">Mode</th>
								<th scope="col">How to enter</th>
								<th scope="col">RTP</th>
								<th scope="col">Max win<br />(&times; base {T.bet})</th>
							</tr>
						</thead>
						<tbody>
							{#each modeRows as row (row.label)}
								<tr>
									<th scope="row">{row.label}</th>
									<td>{row.entry}</td>
									<td>{row.rtp}</td>
									<td>{row.maxWin}</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
				<p class="wp-modes-note">
					Max win is a multiple of the base {T.bet}. When a round reaches the cap it ends
					immediately and the capped amount is {T.paid}.
				</p>
			</section>

			<!-- The signature mechanic gets its own section above Wild and Scatter,
			     because it is the thing the game is built around and the only rule
			     a player of other ways games will not already know. -->
			<section class="wp-card">
				<h3 style="color: #c45240 !important"><span class="wp-accent-bar"></span>Pickle Jars &amp; the Cook</h3>
				<div class="gr-art" aria-hidden="true">
					<span class="gr-sym"><img src={`${ICONS}/w.webp`} alt="" /></span>
					<span class="gr-op">+</span>
					<span class="gr-sym"><img src={`${ICONS}/p.webp`} alt="" /></span>
					<span class="gr-op">&rarr;</span>
					<span class="gr-badge">COLLECT</span>
				</div>
				<p>
					<strong>Pickle Jars</strong> are green jars with a cream number label. They land carrying a value from {config.prizeRanges.base.min}&times; to {config.prizeRanges.base.max}&times; the
					{T.bet} (up to {config.prizeRanges.free.max}&times; in Free Spins), printed on the jar. A Jar does not form combinations and does not {T.pay} on
					its own.
				</p>
				<p>Base-game jar values: {config.prizeValues.base.join('×, ')}× {T.bet}.<br />
					Free Spins jar values: {config.prizeValues.free.join('×, ')}× {T.bet}.</p>
				<p>
					The <strong>Cook</strong> is the Wild. It appears on reels 2 to 5. Whenever at least
					one Cook and at least one Jar are on the board after the reels stop,
					<strong>every Cook collects the total value of every Jar</strong>: two Cooks
					collect it twice. The collection is added to any {T.ways} win on the same spin. This
					happens in the base game as well as in Free Spins.
				</p>
			</section>

			<section class="wp-card">
				<h3 style="color: #c45240 !important"><span class="wp-accent-bar"></span>The Cook meter &mdash; Free Spins</h3>
				<p>
					In Free Spins every Cook that lands is counted, whether or not there is a Jar to
					collect. Each time the count reaches the next mark, <strong>{meter.spinsAdded} extra Free
					Spins</strong> are added and the <strong>next low symbol type is replaced by Pickle Jars</strong> for every
					later free spin:
				</p>
				<ul class="wp-tiers gr-rungs">
					{#each rungs as rung, i (rung.at)}
						<li>
							<span class="gr-rung-art" aria-hidden="true">
								<span class="gr-sym sm"><img src={`${ICONS}/${['l5_10', 'l4_j', 'l3_q'][i] ?? 'l3_q'}.png`} alt="" /></span>
								<span class="gr-op">&rarr;</span>
								<span class="gr-sym sm"><img src={`${ICONS}/p.webp`} alt="" /></span>
							</span>
							<span><strong>{rung.at} Cooks</strong> &mdash; +{meter.spinsAdded} spins, all {rung.removed} symbols become Pickle Jars</span>
						</li>
					{/each}
				</ul>
				<p>
					All collections remain at &times;1. Replacements persist for the rest of the feature
					and take effect on the next spin, across all five reels. Earlier replacements remain active.
				</p>
			</section>

			<section class="wp-card">
				<h3 style="color: #c45240 !important"><span class="wp-accent-bar"></span>Wild</h3>
				<p class="gr-with-art"><span class="gr-sym float"><img src={`${ICONS}/w.webp`} alt="" /></span>
					The Cook Wild substitutes for every symbol except the Scatter and the Pickle Jar. It
					does not {T.pay} as a symbol of its own.
				</p>
			</section>

			<section class="wp-card">
				<h3 style="color: #c45240 !important"><span class="wp-accent-bar"></span>Scatter</h3>
				<p class="gr-with-art"><span class="gr-sym float"><img src={`${ICONS}/s.png`} alt="" /></span>
					The Order Bell Scatter appears on all five reels in the base game. It does not {T.pay} on its
					own and does not need to form a combination &mdash; its only job is to open the feature.
					Landing {Object.keys(config.scatterSpins).join(", ")} Scatters in a single spin awards {scatterSpins} Free Spins
					respectively.
				</p>
			</section>

			<section class="wp-card">
				<h3 style="color: #c45240 !important"><span class="wp-accent-bar"></span>Retriggers</h3>
				<p>
					<strong>Scatters cannot retrigger Free Spins.</strong> Scatters do not appear on the
					reels during the feature. Extra spins come only from the Cook meter, as described
					above. This applies to Free Spins entered by landing Scatters and to every round
					{T.bought} from the feature menu.
				</p>
				<p>
					<strong>Maximum Free Spins.</strong> The meter has {meter.thresholds.length} marks and each
					adds spins once, so a feature can reach at most <strong>{maxScatterSpins} Free Spins</strong>
					when opened by Scatters{#each buyTiers as tier (tier.key)}, {maxSpinsFrom(tier.spins ?? 0, tier.start)}
						in {tier.name}{/each}. The feature ends when its spins run out or the
					maximum win is reached.
				</p>
			</section>

			{#if buyTiers.length}
				<section class="wp-card">
					<h3 style="color: #c45240 !important"><span class="wp-accent-bar"></span>{T.buyBonusName}</h3>
					<div class="gr-art buy" aria-hidden="true">
						<img src={`${ICONS}/buy_boss.png`} alt="" />
						<img src={`${ICONS}/buy_chef.png`} alt="" />
					</div>
					<p>
						Instead of waiting for Scatters, you can {T.buy} direct entry into Free Spins. Two
						rounds are available, both with the same number of spins:
					</p>
					<ul class="wp-tiers">
						{#each buyTiers as tier (tier.key)}
							<li>
								<strong>{tier.name}</strong>, {tier.cost}&times; {T.bet} &mdash; {tier.spins} Free Spins,
								{#if tier.start > 0}
									the Cook meter starts at {tier.start}; all {removedLabelsAtLevel(levelAt(tier.start))} symbols are already Pickle Jars
								{:else}
									the Cook meter starts empty
								{/if}
							</li>
						{/each}
					</ul>
					<p>
						Each feature has its own RTP, listed under RTP &amp; Max Win by mode. The meter keeps
						counting from there, exactly as in Free Spins won with Scatters.
					</p>
				</section>
			{/if}

			<section class="wp-card">
				<h3 style="color: #c45240 !important"><span class="wp-accent-bar"></span>Max Win</h3>
				<p>
					The maximum {T.payout} is capped at {maxWin.toLocaleString()}&times; the base {T.bet}
					in every mode. Once the cap is reached the round ends immediately and the maximum win
					is awarded.
				</p>
			</section>

			<div class="wp-divider"></div>
			<!--
				The legal notice is SHARED — state-shared/src/legal.ts — because it is
				the same paragraph in every game and the wording has already had to be
				corrected once across every app that kept its own copy. Render the
				constant; never retype the text here.
			-->
			<p class="wp-foot">{LEGAL_NOTICE}</p>
		</div>
	</Popup>
{/if}

<style lang="scss">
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

	@keyframes cardFadeIn {
		from {
			opacity: 0;
			transform: translateY(10px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	@keyframes shimmer {
		0% { background-position: -200% center; }
		100% { background-position: 200% center; }
	}

	@keyframes accentPulse {
		0%, 100% { opacity: 0.7; box-shadow: 0 0 6px rgba(255, 215, 94, 0.3); }
		50% { opacity: 1; box-shadow: 0 0 12px rgba(255, 215, 94, 0.55); }
	}

	.wp-rules {
		/* sit above the Popup's full-screen click-to-close layer (z-index 2),
		   otherwise the overlay swallows wheel/touch events and blocks scrolling */
		position: relative;
		z-index: 100;
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
		width: min(36rem, 90vw);
		max-width: 36rem;
		max-height: 80vh;
		overflow-y: auto;
		-webkit-overflow-scrolling: touch;
		overscroll-behavior: contain;
		padding: 1.5rem 1.75rem;
		color: #fff;
		text-align: left;
		animation: slideUp 0.4s cubic-bezier(0.22, 1, 0.36, 1) both;

		/* custom scrollbar */
		&::-webkit-scrollbar {
			width: 5px;
		}
		&::-webkit-scrollbar-track {
			background: rgba(255, 255, 255, 0.04);
			border-radius: 4px;
		}
		&::-webkit-scrollbar-thumb {
			background: linear-gradient(180deg, #ffd75e 0%, #ffe98a 100%);
			border-radius: 4px;
		}

		h2 {
			margin: 0 0 0.35rem;
			text-align: center;
			font-size: 1.65rem;
			font-weight: 800;
			letter-spacing: 0.08em;
			background: linear-gradient(135deg, #ffe98a 0%, #ffd75e 50%, #9ec44a 100%);
			background-size: 200% auto;
			-webkit-background-clip: text;
			-webkit-text-fill-color: transparent;
			background-clip: text;
			animation: shimmer 4s linear infinite;
			filter: drop-shadow(0 0 18px rgba(255, 215, 94, 0.4));
		}
	}

	/* Controls guide — each row pairs the button's own art with what it does, so
	   the guide can be matched against the bar by sight rather than by name. */
	.wp-controls {
		list-style: none;
		margin: 0.5rem 0 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: 0.55rem;
	}

	.wp-controls li {
		display: grid;
		/* wide enough for the two-key stepper; a single icon sits left-aligned in
		   the same column so every row's text starts on one line */
		grid-template-columns: 4.6rem 1fr;
		align-items: start;
		gap: 0.7rem;
	}

	/* the controls as the bar draws them, each in the same 4.6rem column */
	.wp-tile {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 2.3rem;
		height: 2.3rem;
		border: 2px solid #171c1a;
		border-radius: 0.4rem;
		background: #f0b838;
		box-shadow: 2px 2px 0 rgba(23, 28, 26, 0.42);
	}
	.wp-tile img {
		width: 2.15rem;
		height: 2.15rem;
		margin: 0;
	}
	.wp-ring,
	.wp-spin {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		background-size: contain;
		background-repeat: no-repeat;
		background-position: center;
	}
	.wp-ring {
		width: 2.3rem;
		height: 2.3rem;
	}
	.wp-ring img {
		width: 1.45rem;
		height: 1.45rem;
		margin: 0;
	}
	.wp-spin {
		width: 2.9rem;
		height: 2.9rem;
	}
	.wp-spin img {
		width: 1.6rem;
		height: 1.6rem;
		margin: 0.2rem 0 0;
	}
	.wp-glyph {
		width: 2.1rem;
		height: 2.1rem;
		object-fit: contain;
	}
	/* a speaker over a slider: the menu's volume rows */
	.wp-volume {
		display: inline-flex;
		align-items: center;
		gap: 0.2rem;
	}
	.wp-volume .wp-glyph {
		width: 1.6rem;
		height: 1.6rem;
	}
	.wp-volume i {
		position: relative;
		width: 2.4rem;
		height: 0.45rem;
		border: 2px solid #171c1a;
		border-radius: 0.3rem;
		background: linear-gradient(90deg, #c45240 62%, #e8d4a2 62%);
	}
	.wp-volume i::after {
		content: '';
		position: absolute;
		left: 58%;
		top: 50%;
		width: 0.7rem;
		height: 0.7rem;
		transform: translate(-50%, -50%);
		border: 2px solid #171c1a;
		border-radius: 50%;
		background: #f0b838;
	}
	/* BALANCE: the caption on the console's paper */
	.wp-readout {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 4.4rem;
		padding: 0.25rem 0.3rem;
		border: 2px solid #171c1a;
		border-radius: 0.3rem;
		background: #f5e6be;
		color: #4a4846;
		font: 400 0.62rem var(--gb-display-font, sans-serif);
		white-space: nowrap;
	}
	/* the BET box: an ink stamp, mustard caption, the level line along its foot */
	.wp-betbox {
		position: relative;
		display: inline-flex;
		align-items: flex-start;
		justify-content: center;
		width: 3.2rem;
		height: 2.1rem;
		padding-top: 0.32rem;
		box-sizing: border-box;
		border-radius: 0.3rem;
		background: #171c1a;
		color: #f0b838;
		font: 400 0.66rem var(--gb-display-font, sans-serif);
	}
	.wp-betbox i {
		position: absolute;
		left: 0.25rem;
		right: 0.25rem;
		bottom: 0.3rem;
		height: 0.22rem;
		border-radius: 0.11rem;
		background: linear-gradient(90deg, #f0b838 40%, #4a4846 40%);
	}
	/* − / +: relish green over a fat ink line */
	.wp-steps {
		width: 2.3rem;
		height: 1.2rem;
		fill: none;
		stroke-linecap: round;
		stroke-linejoin: round;
	}
	.wp-steps .ink path {
		stroke: #171c1a;
		stroke-width: 13;
	}
	.wp-steps .relish path {
		stroke: #6f9f32;
		stroke-width: 6;
	}
	.wp-control-icons {
		display: flex;
		align-items: center;
		min-height: 2.3rem;
	}

	.wp-control-name {
		display: block;
		color: #fff3bd;
		font-weight: 700;
		font-size: 0.94rem;
		line-height: 1.3;
	}

	.wp-control-text {
		display: block;
		/* 12-29: body size; it stood a step under the page's own text */
		font-size: 0.88rem;
		line-height: 1.4;
		opacity: 0.95;
	}

	/* Mode comparison table — RTP and max win per mode, as certification asks
	   these be clearly stated for every mode. Values come from the maths config
	   (see modeRows), so the table cannot drift from what the game pays. */
	/* The backstop. Even with the unit gone the four columns can run out of room
	   on the narrowest supported layout, and a table that scrolls sideways is
	   readable where a clipped one is not. */
	.wp-modes-scroll {
		overflow-x: auto;
		-webkit-overflow-scrolling: touch;
	}

	.wp-modes {
		width: 100%;
		border-collapse: collapse;
		font-size: 0.82rem;
		margin-top: 0.35rem;
	}

	.wp-modes th,
	.wp-modes td {
		padding: 0.42rem 0.5rem;
		text-align: left;
		border-bottom: 1px solid rgba(255, 255, 255, 0.07);
	}

	.wp-modes thead th {
		color: rgba(255, 215, 94, 0.9);
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		font-size: 0.72rem;
		border-bottom-color: rgba(255, 215, 94, 0.35);
	}

	.wp-modes tbody th {
		color: #fff3bd;
		font-weight: 700;
		white-space: nowrap;
	}

	/* RTP and max win are the two numbers being certified — keep them legible
	   rather than letting them sit in body-copy grey */
	.wp-modes tbody td:nth-child(3),
	.wp-modes tbody td:nth-child(4) {
		color: #ffffff;
		font-weight: 600;
		white-space: nowrap;
	}

	.wp-modes tbody tr:last-child th,
	.wp-modes tbody tr:last-child td {
		border-bottom: none;
	}

	.wp-modes-note {
		margin-top: 0.5rem;
		font-size: 0.84rem;
		opacity: 0.9;
	}

	/* The three buy tiers. A list rather than a table: each row is one short
	   sentence, and a four-column table for three rows of prose reads as
	   scaffolding around nothing. */
	.wp-tiers {
		margin: 0.6rem 0 0.6rem;
		padding-left: 1.1rem;
		display: flex;
		flex-direction: column;
		gap: 0.35rem;
	}

	.wp-tiers li {
		font-size: 0.85rem;
		line-height: 1.45;
	}

	.wp-card {
		padding: 0.85rem 1rem;
		border-radius: 0.75rem;
		background: rgba(255, 255, 255, 0.03);
		backdrop-filter: blur(6px);
		-webkit-backdrop-filter: blur(6px);
		border: 1px solid rgba(255, 255, 255, 0.05);
		transition: all 0.3s cubic-bezier(0.22, 1, 0.36, 1);
		animation: cardFadeIn 0.4s cubic-bezier(0.22, 1, 0.36, 1) both;

		&:nth-child(2) { animation-delay: 0.05s; }
		&:nth-child(3) { animation-delay: 0.1s; }
		&:nth-child(4) { animation-delay: 0.15s; }
		&:nth-child(5) { animation-delay: 0.2s; }
		&:nth-child(6) { animation-delay: 0.25s; }
		&:nth-child(7) { animation-delay: 0.3s; }
		&:nth-child(8) { animation-delay: 0.35s; }
		&:nth-child(9) { animation-delay: 0.4s; }
		&:nth-child(10) { animation-delay: 0.45s; }
		&:nth-child(11) { animation-delay: 0.5s; }

		&:hover {
			background: rgba(255, 215, 94, 0.06);
			border-color: rgba(255, 215, 94, 0.18);
			box-shadow: 0 0 16px rgba(255, 215, 94, 0.1);
		}

		h3 {
			display: flex;
			align-items: center;
			gap: 0.5rem;
			margin: 0 0 0.35rem;
			font-size: 1.05rem;
			font-weight: 700;
			color: #ffd75e;
		}

		p {
			margin: 0;
			font-size: 0.88rem;
			line-height: 1.55;
			opacity: 0.88;
			padding-left: 0.9rem;
		}
	}

	.wp-accent-bar {
		display: inline-block;
		width: 3px;
		height: 1.1em;
		border-radius: 2px;
		background: linear-gradient(180deg, #ffd75e, #9ec44a);
		flex-shrink: 0;
		animation: accentPulse 3s ease-in-out infinite;
	}

	.wp-divider {
		width: 60%;
		height: 1px;
		margin: 0.25rem auto;
		background: linear-gradient(90deg, transparent, rgba(255, 215, 94, 0.3), rgba(255, 233, 138, 0.2), transparent);
	}

	/* Screenprint modal: flat ink and paper replace the inherited metallic skin. */
	.wp-rules { background: #f5e6be; border: 5px solid #4a4846; color: #171c1a; }
	.wp-rules h2 { background: none; -webkit-text-fill-color: #4a4846; color: #4a4846; animation: none; filter: none; }
	.wp-rules::-webkit-scrollbar-thumb { background: #4a4846; }
	.wp-card, .wp-card:hover { background: #f5e6be; border: 2px solid #4a4846; box-shadow: none; backdrop-filter: none; -webkit-backdrop-filter: none; }
	.wp-card h3, .wp-modes thead th { color: #c45240; }
	.wp-accent-bar, .wp-divider { background: #c45240; animation: none; box-shadow: none; }
	.wp-control-name, .wp-modes tbody th, .wp-modes tbody td:nth-child(3), .wp-modes tbody td:nth-child(4) { color: #171c1a; }
	.wp-modes th, .wp-modes td { border-bottom-color: #4a4846; }

	.wp-foot {
		margin: 0;
		font-size: 0.82rem;
		opacity: 0.85;
		text-align: center;
		line-height: 1.45;
		letter-spacing: 0.02em;
	}

	/* ── REVIEW 2026-11-18 ("The Game Info could be more polished") ──────────
	   Wider sheet, a pickle-green title band that stays put while the rules
	   scroll, sections as inked cards with an offset print shadow, and the
	   game's own art beside the rules that describe it. */
	.wp-rules {
		width: min(60rem, 94vw) !important;
		max-width: none !important;
		max-height: 86vh !important;
		padding: 0 clamp(0.8rem, 2.4vw, 2rem) 1.6rem !important;
		background: #fff0cf !important;
		border: 4px solid #20231d !important;
		border-radius: 14px !important;
		box-shadow: 9px 10px 0 rgba(32, 35, 29, 0.85) !important;
	}
	.gr-head {
		position: sticky;
		top: 0;
		z-index: 3;
		margin: 0 calc(-1 * clamp(0.8rem, 2.4vw, 2rem)) 1rem;
		padding: 0.75rem 1rem 0.65rem;
		background: #31572c;
		border-bottom: 4px solid #20231d;
		text-align: center;
		h2 {
			margin: 0 !important;
			color: #fff0cf !important;
			-webkit-text-fill-color: #fff0cf !important;
			background: none !important;
			font-size: clamp(1.2rem, 3vw, 2rem) !important;
			letter-spacing: 0.06em !important;
			text-shadow: 3px 3px 0 #20231d, -1px -1px 0 #20231d, 1px -1px 0 #20231d, -1px 1px 0 #20231d;
		}
	}
	.wp-card {
		background: #f3e5c6 !important;
		border: 3px solid #20231d !important;
		border-radius: 12px !important;
		box-shadow: 5px 5px 0 rgba(32, 35, 29, 0.8) !important;
		padding: 0.9rem 1.1rem !important;
		margin-bottom: 0.9rem;
		p, li { font-size: clamp(0.86rem, 1.5vw, 0.98rem) !important; line-height: 1.55 !important; }
		h3 { font-size: clamp(1rem, 2vw, 1.25rem) !important; }
	}
	.gr-art {
		display: flex;
		align-items: center;
		gap: 0.6rem;
		margin: 0.2rem 0 0.6rem;
		&.buy img { height: clamp(7rem, 14vw, 9.5rem); width: auto; object-fit: contain; border: 3px solid #20231d; border-radius: 10px; box-shadow: 4px 4px 0 rgba(32, 35, 29, 0.8); background: #fff0cf; }
	}
	.gr-sym {
		display: inline-grid;
		place-items: center;
		width: clamp(4rem, 8vw, 5.5rem);
		aspect-ratio: 1;
		background: var(--paper) center / 100% 100% no-repeat;
		img { width: 86%; height: 86%; object-fit: contain; }
		&.sm { width: clamp(2.6rem, 5vw, 3.4rem); }
		&.float { float: left; margin: 0 0.8rem 0.3rem 0; }
	}
	.gr-op { font-family: var(--gb-display-font); font-size: 1.6rem; color: #20231d; }
	.gr-badge {
		padding: 0.2rem 0.7rem;
		font-family: var(--gb-display-font);
		letter-spacing: 0.08em;
		color: #fff0cf;
		background: #c84a36;
		border: 2px solid #20231d;
		border-radius: 7px;
	}
	.gr-with-art::after { content: ''; display: block; clear: both; }
	.gr-rungs li {
		display: flex;
		align-items: center;
		gap: 0.8rem;
		margin-bottom: 0.45rem;
		list-style: none;
	}
	.gr-rung-art { display: inline-flex; align-items: center; gap: 0.25rem; flex: none; }
</style>
