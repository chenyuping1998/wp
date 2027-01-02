<script lang="ts">
	import { base } from '$app/paths';
	import { stateModal, LEGAL_NOTICE } from 'state-shared';

	import config from '../../game/config';
	import { BUY_TIERS, buyEnhancement, type ModeMath } from '../../game/betModeMeta';
	import assets from '../../game/assets';
	import { getSocialTerms } from '../../game/socialTerms';
	import { liteUrl } from '../../game/liteTextures';
	import BarIcon from './BarIcon.svelte';
	import FangInfoShell from './FangInfoShell.svelte';

	// Shared with the pay table — the two panels describe the same game and must
	// use the same words for it. See socialTerms.ts.
	const T = getSocialTerms();

	// Controls guide, in the order the controls sit on the bet bar
	// (GlassBar.svelte). Each row shows the control as the bar draws it
	// (BarIcon.svelte), so a player matches what they read to what they see.
	type Control = { icon: 'buy' | 'menu' | 'bet' | 'step' | 'spin' | 'auto' | 'turbo'; name: string; text: string };
	const controls: Control[] = [
		{ icon: 'buy', name: T.buyBonusName, text: 'Opens the feature menu (see below). Shows ON while an activation is running; press it to switch the activation off.' },
		{ icon: 'menu', name: 'Menu', text: `Game rules, ${T.payTable}, settings, and sound and music volume. Beside it you change your artist.` },
		{ icon: 'step', name: `${T.bet === 'bet' ? 'Bet' : 'Amount'} − / +`, text: `Changes the ${T.bet} one step per press; hold to keep going.` },
		{ icon: 'bet', name: `${T.bet === 'bet' ? 'Bet' : 'Amount'}`, text: `Press the figure to pick from the full list of ${T.bet}s.` },
		{ icon: 'spin', name: 'Spin', text: 'Starts a round (or press the space bar). Press again while the reels turn to speed the round up.' },
		{ icon: 'auto', name: 'Auto Spin', text: 'Choose a number of rounds, then press START. Press Auto Spin again to stop.' },
		{ icon: 'turbo', name: 'Turbo', text: 'Faster spins and win presentations. The button lights up while it is on.' },
	];

	const entryVerb = T.entryVerb;
	const rtpPct = `${(config.rtp * 100).toFixed(2)}%`;
	const maxWin = 10000;
	const reelCount = config.numReels;
	const rowCount = config.numRows?.[0] ?? 5;
	const lineCount = Object.keys((config as unknown as { paylines?: Record<string, number[]> }).paylines ?? {}).length;

	// Awarded spins by scatter count, straight from the maths' SCATTER_SPINS
	// (design/sync_math_config.mjs lifts it into config).
	const scatterTable = (config.scatterSpins ?? { 3: 10, 4: 12, 5: 15 }) as Record<string, number>;
	const scatterSteps = Object.entries(scatterTable).map(([count, spins]) => ({ count, spins }));
	const needles = Object.keys(config.needleLength).map(Number);
	const goal = config.panels * config.panelLines;

	// 2026-12-20: every play exists once per hostess (base_sable / base_ruby ...); the table lists both.
	type BetMode = ModeMath;
	const modeOf = (key: string) => (config.betModes as Record<string, BetMode | undefined>)[key];
	const modeRows = (
		[
			['Base game', 'base'],
			...BUY_TIERS.map(({ label, kind }) => [label, kind] as const),
			['Fresh Ink Spin', 'ink5'],
			['Deep Ink Spin', 'ink10'],
			['Stencil Boost', 'boost'],
		] as const
	).flatMap(([label, key]) =>
		(['sable', 'ruby'] as const).map((h) => {
			const mode = modeOf(`${key}_${h}`);
			return {
				label: `${label} · ${h === 'sable' ? 'Sable' : 'Ruby'}`,
				entry:
					key === 'base'
						? 'Normal spin'
						: key.startsWith('bonus')
							? `${entryVerb} for ${mode?.cost}× ${T.bet}`
							: `${mode?.cost}× ${T.bet} per spin`,
				rtp: mode?.rtp !== undefined ? `${(mode.rtp * 100).toFixed(2)}%` : rtpPct,
				maxWin: `${(mode?.max_win ?? maxWin).toLocaleString()}×`,
			};
		}),
	);


	// ── pictures: the game's own art, nothing drawn for this page ────────────
	const src = (key: keyof typeof assets) => (assets[key] as { src?: string } | undefined)?.src ?? '';
	const buyArt = (name: string) => liteUrl(`${base}/assets/sprites/fangUi/buy_art_${name}.png`);

	const chapters = [
		{ id: 'play', label: 'How to play' },
		{ id: 'controls', label: 'Controls' },
		{ id: 'hostess', label: 'Artists' },
		{ id: 'moon', label: 'Respin' },
		{ id: 'freespins', label: 'Free Spins' },
		{ id: 'symbols', label: 'Wild & Scatter' },
		{ id: 'features', label: 'Features' },
		{ id: 'modes', label: 'Modes' },
		{ id: 'maxwin', label: 'Max Win' },
	];
</script>

{#if stateModal.modal?.name === 'gameRules'}
		<FangInfoShell title="GAME RULES" {chapters}>
			<section class="fi-card" data-chapter="play">
				<h3>How to play</h3>
				<div class="fi-cells">
					<div class="fi-cell"><small>Reels</small><b>{reelCount}&times;{rowCount}</b></div>
					<div class="fi-cell"><small>{T.paylines}</small><b>{lineCount}</b></div>
					<div class="fi-cell"><small>RTP</small><b>{rtpPct}</b></div>
					<div class="fi-cell moon"><small>Max win</small><b>{maxWin.toLocaleString()}&times;</b></div>
				</div>
				<p>
					{reelCount}&times;{rowCount} reels, <strong>{lineCount} fixed {T.paylines}</strong>.
					{T.combinationDirection}; 3 or more of a kind wins. Each {T.payline} {T.pays} its highest
					win only, and all {T.paylines} add up. RTP {rtpPct}.
				</p>
			</section>

			<!-- Certification asked for a user interaction guide in the game
			     information. Kept as a definition list of the actual on-screen
			     controls, in the order they sit on the bar. -->
			<section class="fi-card" data-chapter="controls">
				<h3>Controls</h3>
				<ul class="controls">
					{#each controls as control (control.name)}
						<li>
							<span class="bar-icon"><BarIcon kind={control.icon} label={T.bet.toUpperCase()} /></span>
							<div>
								<span class="control-name">{control.name}</span>
								<span class="control-text">{control.text}</span>
							</div>
						</li>
					{/each}
				</ul>
				<p class="fi-note">Tap anywhere to skip a win presentation.</p>
			</section>

			<section class="fi-card" data-chapter="hostess">
				<h3>Choose your artist</h3>
				<p>
					Before you play you choose <strong>Sable</strong> or <strong>Ruby</strong>. She is the Wild, and she decides
					which move is made, in the base game and in Free Spins. You can change artist between rounds with CHANGE
					ARTIST in the feature menu; the change applies from the next round.
					<strong>Both play at the same RTP</strong>; the table under Modes lists every mode for each.
				</p>
				<div class="fi-split">
					<img class="fi-art" src={src('gbW')} alt="" />
					<p>
						<strong>Sable &middot; One Line.</strong> She draws one unbroken line through {needles[0]} to
						{needles[needles.length - 1]} neighbouring cells (left, right, up or down). Every cell it crosses turns
						<strong>Wild</strong>. The line never crosses a Scatter.
					</p>
				</div>
				<div class="fi-split">
					<img class="fi-art" src={src('gbWRuby')} alt="" />
					<p>
						<strong>Ruby &middot; Full Color.</strong> She picks 1 or 2 of the low symbols (A, K, Q, J, 10) in view and
						one high symbol. Every copy of the picked low symbols becomes that high symbol.
					</p>
				</div>
				<p>
					In the base game your artist makes her move at random, about once every {config.hostessDenominator} spins.
					It comes after any Second Pass Respin and before the {T.paylines} are counted.
				</p>
			</section>

			<section class="fi-card" data-chapter="moon">
				<h3>Second Pass Respin</h3>
				<p>
					When a base game spin lands <strong>exactly 2 Scatters</strong>, the reels holding them stay and every
					other reel spins once more. If the respin brings the third Scatter (or more), Free Spins start. Wins are
					counted on the board after the respin. At most one Second Pass Respin per spin; there is none in Free Spins.
				</p>
			</section>

			<section class="fi-card" data-chapter="freespins">
				<h3>Free Spins from Scatters</h3>
				<div class="fi-cells">
					{#each scatterSteps as step (step.count)}
						<div class="fi-cell"><small>{step.count} Scatters</small><b>{step.spins} Free Spins</b></div>
					{/each}
				</div>
				<p>
					<strong>The back piece.</strong> Every winning line in Free Spins inks one segment.
					{config.panelLines} segments finish a panel, and there are {config.panels} panels ({goal} segments). Progress
					never drops during the feature and is used from the next spin on.
				</p>
				<p>
					<strong>Masterpiece.</strong> When all {config.panels} panels are finished, every line win on the following
					spins is multiplied by {config.masterpiece}&times;.
				</p>
				<p>
					<strong>Sable</strong> draws her Wild line on every free spin. Its length is set by the number of finished
					panels:
				</p>
				<div class="fi-cells">
					{#each config.freeNeedleLength as length, panels (panels)}
						<div class="fi-cell"><small>{panels} {panels === 1 ? 'panel' : 'panels'}</small><b>{length} cells</b></div>
					{/each}
				</div>
				<p>
					<strong>Ruby</strong> recolors one low symbol in view into a random high symbol on every free spin. Each
					finished panel also recolors one low symbol into a high symbol for the rest of the feature: 10 first, then J,
					Q, K and A.
				</p>
				<p>Free Spins won from Scatters start with an empty back piece. Feature menu entries have their own spins and starting panels.</p>
			</section>

			<!-- Its own heading: certification asked for the retrigger rule to be easy to find. -->
			<section class="fi-card">
				<h3>Retriggers</h3>
				<p>
					<strong>Free Spins cannot be retriggered.</strong> No Scatters appear during the feature,
					whether it was won or {T.bought}.
				</p>
			</section>

			<section class="fi-card" data-chapter="symbols">
				<h3>Wild &amp; Scatter</h3>
				<div class="fi-split">
					<img class="fi-art" src={src('gbW')} alt="" />
					<p>
						<strong>Wild</strong> replaces every symbol except the Scatter; 5 Wilds {T.pay} like 5 of
						the top symbol.
					</p>
				</div>
				<div class="fi-split">
					<img class="fi-art" src={src('gbS')} alt="" />
					<p>
						<strong>Scatter</strong> appears in the base game only, anywhere on the reels. It doesn't
						{T.pay} by itself &mdash; 2 bring the Second Pass Respin and 3 or more open Free Spins.
					</p>
				</div>
			</section>

			<section class="fi-card" data-chapter="features">
				<h3>Feature menu</h3>
				<p>
					Open with {T.buyBonusName}. Each Free Spins option starts directly with the fixed number of spins listed
					below. No Scatters are required. The {T.cost} is shown before you confirm.
				</p>
				<ul class="features">
					{#each BUY_TIERS as tier (tier.key)}
						{@const sable = modeOf(`${tier.kind}_sable`)}
						{@const ruby = modeOf(`${tier.kind}_ruby`)}
						<li>
							<img class="fi-art" src={buyArt('bonus')} alt="" />
							<div>
								<span class="feature-name">{tier.label} <span class="fi-chip">{sable?.cost}&times;</span></span>
								<span class="feature-text">
									Sable: {sable?.spins} Free Spins. Ruby: {ruby?.spins} Free Spins. Starts with {sable?.startPanels} of
									{config.panels} panels finished.
								</span>
							</div>
						</li>
					{/each}
				</ul>
				<p>
					<strong>Activations</strong> stay on, charging their multiple of the {T.bet} every spin,
					until you switch them off with the {T.buyBonusName} button:
				</p>
				<ul class="features">
					<li>
						<img class="fi-art" src={buyArt('scarab5')} alt="" />
						<div>
							<span class="feature-name">Fresh Ink Spin <span class="fi-chip">{modeOf('ink5_sable')?.cost}&times;</span></span>
							<span class="feature-text">Your artist makes her move on every base game spin.</span>
						</div>
					</li>
					<li>
						<img class="fi-art" src={buyArt('scarab10')} alt="" />
						<div>
							<span class="feature-name"
								>Deep Ink Spin <span class="fi-chip">{modeOf('ink10_sable')?.cost}&times;</span></span
							>
							<span class="feature-text">Your artist makes her move on every base game spin, and every spin has at least one winning {T.payline}.</span>
						</div>
					</li>
					<li>
						<img class="fi-art" src={buyArt('sunboost')} alt="" />
						<div>
							<span class="feature-name">Stencil Boost <span class="fi-chip">{modeOf('boost_sable')?.cost}&times;</span></span>
							<span class="feature-text">Scatters land more often, so the Second Pass Respin and Free Spins come about twice as often.</span>
						</div>
					</li>
				</ul>
			</section>

			<section class="fi-card" data-chapter="modes">
				<h3>RTP &amp; Max Win by mode</h3>
				<div class="modes-scroll">
					<table class="modes">
						<thead>
							<tr>
								<th scope="col">Mode</th>
								<th scope="col">How to enter</th>
								<th scope="col">RTP</th>
								<th scope="col">Max win<br />(&times; {T.totalBet})</th>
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
			</section>

			<section class="fi-card" data-chapter="maxwin">
				<h3>Max Win</h3>
				<p>
					<strong>{maxWin.toLocaleString()}&times;</strong> the {T.totalBet} in every mode, with either artist. Reaching the cap ends the round and {T.pays} the capped amount.
				</p>
			</section>

			<!--
				The legal notice is SHARED — state-shared/src/legal.ts — because it is
				the same paragraph in every game and the wording has already had to be
				corrected once across every app that kept its own copy. Render the
				constant; never retype the text here.
			-->
			<p class="fi-foot">{LEGAL_NOTICE}</p>
		</FangInfoShell>
{/if}

<style lang="scss">
	/* The frame, the cards and the shared pieces (.fi-*) are FangInfoShell's.
	   Only what this page alone draws is here. */

	/* Controls guide — each row pairs the button's own art with what it does, so
	   the guide can be matched against the bar by sight rather than by name. */
	.controls {
		list-style: none;
		margin: 0;
		padding: 0;
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr));
		gap: 0.45rem;
	}

	.controls li {
		display: grid;
		grid-template-columns: 2.9rem 1fr;
		align-items: start;
		gap: 0.65rem;
		padding: 0.5rem 0.6rem;
		border-radius: 8px;
		background: var(--cell);
		border: 1px solid var(--cellEdge);
	}

	.bar-icon {
		width: 2.8rem;
		height: 2.4rem;
		flex: none;
	}

	.control-name,
	.feature-name {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: 0.45rem;
		color: var(--accentHi);
		font-weight: 700;
		font-size: 0.86rem;
		line-height: 1.3;
	}

	.control-text,
	.feature-text {
		display: block;
		margin-top: 0.1rem;
		font-size: 0.8rem;
		line-height: 1.4;
		color: var(--ink);
	}

	.controls + :global(.fi-note) {
		margin-top: 0.55rem;
	}

	/* Mode comparison table — RTP and max win per mode, as certification asks
	   these be clearly stated for every mode. Values come from the maths config
	   (see modeRows), so the table cannot drift from what the game awards. */
	.modes-scroll {
		overflow-x: auto;
		-webkit-overflow-scrolling: touch;
		border-radius: 8px;
		background: var(--cell);
		border: 1px solid var(--cellEdge);
	}

	.modes {
		width: 100%;
		border-collapse: collapse;
		font-size: 0.82rem;
	}

	.modes th,
	.modes td {
		padding: 0.48rem 0.6rem;
		text-align: left;
		border-bottom: 1px solid var(--cellEdge);
	}

	.modes thead th {
		color: var(--muted);
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		font-size: 0.68rem;
		border-bottom: 2px solid var(--wine);
	}

	.modes tbody th {
		color: var(--accentHi);
		font-weight: 700;
		white-space: nowrap;
	}

	.modes tbody td {
		color: var(--ink);
	}

	/* RTP and max win are the two numbers being certified — keep them legible
	   rather than letting them sit in body-copy grey */
	.modes tbody td:nth-child(3),
	.modes tbody td:nth-child(4) {
		color: var(--accentHi);
		font-weight: 700;
		white-space: nowrap;
	}

	.modes tbody tr:last-child th,
	.modes tbody tr:last-child td {
		border-bottom: none;
	}

	/* The feature menu's entries, each beside the picture its card carries. */
	.features {
		list-style: none;
		margin: 0.55rem 0;
		padding: 0;
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr));
		gap: 0.45rem;
	}

	.features li {
		display: grid;
		grid-template-columns: 3.4rem 1fr;
		align-items: center;
		gap: 0.65rem;
		padding: 0.45rem 0.6rem;
		border-radius: 8px;
		background: var(--cell);
		border: 1px solid var(--cellEdge);
	}

	.features :global(.fi-art) {
		width: 3.4rem;
		height: 3.4rem;
		border: none;
	}

	.features :global(.fi-chip) {
		font-size: 0.72rem;
		padding: 0.12rem 0.45rem;
	}
</style>
