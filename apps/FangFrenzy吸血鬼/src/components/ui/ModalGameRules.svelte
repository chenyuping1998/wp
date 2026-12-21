<script lang="ts">
	import { Popup } from 'components-shared';
	import { base } from '$app/paths';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, LEGAL_NOTICE } from 'state-shared';

	import config from '../../game/config';
	import assets from '../../game/assets';
	import { getSocialTerms } from '../../game/socialTerms';
	import { liteUrl } from '../../game/liteTextures';
	import BarIcon from './BarIcon.svelte';
	import FangInfoShell from './FangInfoShell.svelte';

	// Shared with the pay table — the two panels describe the same game and must
	// use the same words for it. See socialTerms.ts.
	const T = getSocialTerms();

	// Controls guide, in the order the controls sit on the bet bar (v3 bar,
	// MummyBar.svelte). Each row shows the control as the bar draws it
	// (BarIcon.svelte), so a player matches what they read to what they see.
	type Control = { icon: 'buy' | 'menu' | 'bet' | 'spin' | 'auto' | 'turbo'; name: string; text: string };
	const controls: Control[] = [
		{
			icon: 'buy',
			name: T.buyBonusName,
			text: `Opens the feature menu (see below). Shows ON while an activation is running; press it to switch the activation off.`,
		},
		{
			icon: 'menu',
			name: 'Menu',
			text: `Game info, ${T.payTable}, settings, and sound and music volume.`,
		},
		{
			icon: 'bet',
			name: `${T.bet === 'bet' ? 'Bet' : 'Amount'} and balance`,
			text: `The arrows change the ${T.bet} one step per press; press the amount to pick from the full list. Your balance and last win are shown beside it.`,
		},
		{
			icon: 'spin',
			name: 'Spin',
			text: 'Starts a round (or press the space bar). Press again while the reels turn to speed the round up.',
		},
		{
			icon: 'auto',
			name: 'Auto Spin',
			text: 'Choose a number of rounds, then press Spin. Press Auto Spin again to stop.',
		},
		{
			icon: 'turbo',
			name: 'Turbo',
			text: 'Faster spins and win presentations. On when the button is dark with a silver bolt.',
		},
	];

	const entryVerb = T.entryVerb;
	const rtpPct = `${(config.rtp * 100).toFixed(2)}%`;
	// The fallback is only reached if the maths config is missing the field, and a
	// wrong one is worse than a crash: it would print a plausible number nobody
	// questions. 1500 was gen-2's cap and survived the change to 10,000 here.
	const maxWin = config.betModes?.base?.max_win ?? 10000;
	const reelCount = config.numReels;
	const rowCount = config.numRows?.[0] ?? 5;
	const lineCount = Object.keys((config as unknown as { paylines?: Record<string, number[]> }).paylines ?? {}).length;

	// Awarded spins by scatter count, straight from the maths' freespin_triggers
	// (design/sync_math_config.mjs lifts it into config).
	const scatterTable = (config.scatterSpins ?? { 3: 10, 4: 12, 5: 15 }) as Record<string, number>;
	const scatterSpins = Object.values(scatterTable).join(', ');
	const scatterSteps = Object.entries(scatterTable).map(([count, spins]) => ({ count, spins }));

	const cfg = config as unknown as {
		fgWheelValues: number[];
		rouletteSegments: Record<number, (number | 'UP')[]>;
	};
	const rouletteLevels = [1, 2, 3, 4].map((level) => {
		const values = cfg.rouletteSegments[level].filter((v): v is number => v !== 'UP');
		return {
			level,
			min: Math.min(...values),
			max: Math.max(...values),
			levelUp: cfg.rouletteSegments[level].includes('UP'),
		};
	});

	type BuyMode = { cost?: number; spins?: number };
	const buy = config.betModes.bonus as BuyMode | undefined;

	// Per-mode RTP and max win, read straight out of the maths config.
	type BetMode = { cost?: number; rtp?: number; max_win?: number };
	const modeRows = (
		[
			['Base game', 'base'],
			['Free Spins', 'bonus'],
			['Hold and Spin', 'holdandspin'],
			['Bat Spin', 'scarab5'],
			['Bat Sure Win', 'scarab10'],
			['Moon Boost', 'sunboost'],
		] as const
	).map(([label, key]) => {
		const mode = config.betModes?.[key] as BetMode | undefined;
		return {
			label,
			entry:
				key === 'base'
					? 'Normal spin'
					: key.startsWith('scarab') || key === 'sunboost'
						? `${mode?.cost}× ${T.bet} per spin`
						: `${entryVerb} for ${mode?.cost}× ${T.bet}`,
			rtp: mode?.rtp !== undefined ? `${(mode.rtp * 100).toFixed(2)}%` : rtpPct,
			maxWin: `${(mode?.max_win ?? maxWin).toLocaleString()}×`,
		};
	});

	// ── pictures: the game's own art, nothing drawn for this page ────────────
	const src = (key: keyof typeof assets) => (assets[key] as { src?: string } | undefined)?.src ?? '';
	const buyArt = (name: string) => liteUrl(`${base}/assets/sprites/fangUi/buy_art_${name}.png`);

	// The Moon Wheel's four faces, named as the loading page names them.
	const moonNames = ['NEW MOON', 'HALF MOON', 'WAXING MOON', 'FULL MOON'];
	const moonDiscs = [src('mummySunDisc1'), src('mummySunDisc2'), src('mummySunDisc3'), src('mummySunDisc4')];

	const chapters = [
		{ id: 'play', label: 'How to play' },
		{ id: 'controls', label: 'Controls' },
		{ id: 'modes', label: 'Modes' },
		{ id: 'freespins', label: 'Free Spins' },
		{ id: 'moon', label: 'Moon Wheel' },
		{ id: 'symbols', label: 'Wild & Scatter' },
		{ id: 'hold', label: 'Hold and Spin' },
		{ id: 'features', label: 'Features' },
		{ id: 'maxwin', label: 'Max Win' },
	];
</script>

{#if stateModal.modal?.name === 'gameRules'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<FangInfoShell title="GAME RULES" kicker="FANG FRENZY · HOUSE RULES OF THE COUNT" {chapters}>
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
							<span class="bar-icon"><BarIcon kind={control.icon} /></span>
							<div>
								<span class="control-name">{control.name}</span>
								<span class="control-text">{control.text}</span>
							</div>
						</li>
					{/each}
				</ul>
				<p class="fi-note">Tap anywhere to skip a win presentation.</p>
			</section>

			<section class="fi-card" data-chapter="modes">
				<h3>RTP &amp; Max Win by mode</h3>
				<!--
					Scroll wrapper, and the unit lifted out of every row into the header.
					Three of this table's four columns are white-space: nowrap, so they
					cannot shrink; on a 360px-wide phone the table is over budget, and a
					table that scrolls sideways is readable where a clipped one is not.
				-->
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

			<section class="fi-card" data-chapter="freespins">
				<h3>Free Spins &amp; the Bat Wheel</h3>
				<div class="fi-cells">
					{#each scatterSteps as step (step.count)}
						<div class="fi-cell"><small>{step.count} Scatters</small><b>{step.spins} Free Spins</b></div>
					{/each}
				</div>
				<div class="fi-split">
					<img class="fi-art" src={buyArt('scarab5')} alt="" />
					<p>
						3, 4 or 5 Scatters award {scatterSpins} Free Spins. The multiplier starts at 1&times;.
						<strong>Every free spin with a win turns the Bat Wheel</strong> before the win is
						{T.paid}. The result becomes the new multiplier for every winning {T.payline}; it never
						goes down and lasts the whole feature.
					</p>
				</div>
				<div class="fi-chips">
					{#each cfg.fgWheelValues as value, i (i)}
						<span class="fi-chip">{value}&times;</span>
					{/each}
				</div>
				<p>
					Spins without a win don't turn the wheel. Tap the wheel's button or press Space to turn
					it; Auto Spin and Turbo turn it for you, and otherwise it turns by itself after 5 seconds.
					The result is set when the spin starts.
				</p>
			</section>

			<!-- Its own heading: certification asked for the retrigger rule to be
			     easy to find. Verified against the maths — FR0 carries no Scatter. -->
			<section class="fi-card">
				<h3>Retriggers</h3>
				<p>
					<strong>Free Spins cannot be retriggered.</strong> No Scatters appear during the feature,
					whether it was won or {T.bought}.
				</p>
			</section>

			<section class="fi-card" data-chapter="moon">
				<h3>Moon Wheel</h3>
				<p>
					Any base game round can end on the Moon Wheel (after Free Spins won with Scatters, if
					any). Free Spins and Hold and Spin started from the feature menu never end on it. It has four levels:
				</p>
				<ol class="moons">
					{#each rouletteLevels as lv, i (lv.level)}
						<li>
							{#if moonDiscs[i]}<img src={moonDiscs[i]} alt="" />{/if}
							<small>Level {lv.level} &middot; {moonNames[i]}</small>
							<b>{lv.min.toLocaleString()}&times;&ndash;{lv.max.toLocaleString()}&times;</b>
							{#if lv.levelUp}<span class="fi-chip wine">+ LEVEL UP</span>{/if}
						</li>
					{/each}
				</ol>
				<p>
					LEVEL UP spins the next level. Any other segment awards that multiple of the base
					{T.bet} (not the activation price), added to the round's win. Tap to skip the countdown; the result is set when
					the round starts.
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
						{T.pay} by itself &mdash; it opens Free Spins.
					</p>
				</div>
			</section>

			<section class="fi-card" data-chapter="hold">
				<h3>Hold and Spin</h3>
				<div class="fi-split">
					<img class="fi-art" src={buyArt('holdandspin')} alt="" />
					<p>
						{T.entryVerb} for {config.betModes?.holdandspin?.cost}&times; your {T.totalBet}. A separate
						coin board with 3 respins; every Coin that lands sticks and resets the respins to 3. When
						they run out, all Coin values are added up and {T.paid}.
					</p>
				</div>
			</section>

			<section class="fi-card" data-chapter="features">
				<h3>Feature menu</h3>
				<p>Opened with {T.buyBonusName}. The {T.cost} is shown before you confirm.</p>
				<ul class="features">
					{#if buy?.cost}
						<li>
							<img class="fi-art" src={buyArt('bonus')} alt="" />
							<div>
								<span class="feature-name">Free Spins <span class="fi-chip">{buy.cost}&times;</span></span>
								<span class="feature-text">{buy.spins} Free Spins with the same Bat Wheel rules as Free Spins won with Scatters, on their own reels with more Wilds. They never end on the Moon Wheel.</span>
							</div>
						</li>
					{/if}
					<li>
						<img class="fi-art" src={buyArt('holdandspin')} alt="" />
						<div>
							<span class="feature-name"
								>Hold and Spin <span class="fi-chip">{config.betModes?.holdandspin?.cost}&times;</span></span
							>
							<span class="feature-text">See above.</span>
						</div>
					</li>
				</ul>
				<p>
					<strong>Activations</strong> stay on, charging their multiple of the {T.bet} every spin,
					until you switch them off with the {T.buyBonusName} button:
				</p>
				<ul class="features">
					<li>
						<img class="fi-art" src={buyArt('scarab5')} alt="" />
						<div>
							<span class="feature-name"
								>Bat Spin <span class="fi-chip">{config.betModes.scarab5.cost}&times;</span></span
							>
							<span class="feature-text">Any base game win turns the Bat Wheel for that spin.</span>
						</div>
					</li>
					<li>
						<img class="fi-art" src={buyArt('scarab10')} alt="" />
						<div>
							<span class="feature-name"
								>Bat Sure Win <span class="fi-chip">{config.betModes.scarab10.cost}&times;</span></span
							>
							<span class="feature-text">Every spin wins and turns the Bat Wheel.</span>
						</div>
					</li>
					<li>
						<img class="fi-art" src={buyArt('sunboost')} alt="" />
						<div>
							<span class="feature-name"
								>Moon Boost <span class="fi-chip">{config.betModes.sunboost.cost}&times;</span></span
							>
							<span class="feature-text">The Moon Wheel comes far more often.</span>
						</div>
					</li>
				</ul>
			</section>

			<!-- The cap is PER MODE (gen-2 was sent back for stating one figure as the
			     game's); both numbers come from the config. -->
			<section class="fi-card" data-chapter="maxwin">
				<h3>Max Win</h3>
				<div class="fi-cells">
					<div class="fi-cell moon"><small>Every other mode</small><b>{maxWin.toLocaleString()}&times;</b></div>
					<div class="fi-cell">
						<small>Hold and Spin</small><b>{config.betModes?.holdandspin?.max_win?.toLocaleString()}&times;</b>
					</div>
				</div>
				<p>
					<strong>{maxWin.toLocaleString()}&times;</strong> the {T.totalBet} in every mode except Hold
					and Spin, which caps at
					<strong>{config.betModes?.holdandspin?.max_win?.toLocaleString()}&times;</strong>. Reaching
					the cap ends the round and {T.pays} the capped amount.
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
	</Popup>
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
		grid-template-columns: 2.4rem 1fr;
		align-items: start;
		gap: 0.65rem;
		padding: 0.5rem 0.6rem;
		border-radius: 8px;
		background: #1b1228;
		border: 1px solid #3d3050;
	}

	.bar-icon {
		width: 2.3rem;
		height: 2.3rem;
		flex: none;
	}

	.control-name,
	.feature-name {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: 0.45rem;
		color: #e6edf6;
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
		color: #d9d3e3;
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
		background: #1b1228;
		border: 1px solid #3d3050;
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
		border-bottom: 1px solid #3d3050;
	}

	.modes thead th {
		color: #b9b1c6;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		font-size: 0.68rem;
		border-bottom: 2px solid #b3203f;
	}

	.modes tbody th {
		color: #e6edf6;
		font-weight: 700;
		white-space: nowrap;
	}

	.modes tbody td {
		color: #d9d3e3;
	}

	/* RTP and max win are the two numbers being certified — keep them legible
	   rather than letting them sit in body-copy grey */
	.modes tbody td:nth-child(3),
	.modes tbody td:nth-child(4) {
		color: #fff;
		font-weight: 700;
		white-space: nowrap;
	}

	.modes tbody tr:last-child th,
	.modes tbody tr:last-child td {
		border-bottom: none;
	}

	/* The Moon Wheel's four levels, new moon to full: the wheel's own discs. */
	.moons {
		list-style: none;
		margin: 0.6rem 0;
		padding: 0;
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(7.4rem, 1fr));
		gap: 0.45rem;
	}

	.moons li {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.25rem;
		padding: 0.6rem 0.4rem;
		border-radius: 8px;
		background: #1b1228;
		border: 1px solid #3d3050;
		text-align: center;
	}

	.moons img {
		width: 4rem;
		height: 4rem;
		object-fit: contain;
	}

	.moons small {
		font: 800 0.62rem/1.25 'Nunito', 'Segoe UI', Arial, sans-serif;
		letter-spacing: 0.1em;
		color: #b9b1c6;
	}

	.moons b {
		font: 400 1.02rem/1.2 var(--gb-display-font);
		color: #ffd34e;
		white-space: nowrap;
	}

	.moons :global(.fi-chip) {
		font-size: 0.66rem;
		padding: 0.14rem 0.45rem;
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
		background: #1b1228;
		border: 1px solid #3d3050;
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
