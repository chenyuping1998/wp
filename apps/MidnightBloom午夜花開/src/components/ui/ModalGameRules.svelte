<script lang="ts">
	import { Popup } from 'components-shared';
	import { base } from '$app/paths';
	import { zIndex } from 'constants-shared/zIndex';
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
	const maxWin = 10000;
	const reelCount = config.numReels;
	const rowCount = config.numRows?.[0] ?? 5;
	const lineCount = Object.keys((config as unknown as { paylines?: Record<string, number[]> }).paylines ?? {}).length;

	// Awarded spins by scatter count, straight from the maths' SCATTER_SPINS
	// (design/sync_math_config.mjs lifts it into config).
	const scatterTable = (config.scatterSpins ?? { 3: 10, 4: 12, 5: 15 }) as Record<string, number>;
	const scatterSteps = Object.entries(scatterTable).map(([count, spins]) => ({ count, spins }));
	const potionValues = (config.potionValues ?? [2, 3, 5]) as number[];
	const potionList = potionValues.map((v) => `${v}×`).join(', ');

	// 2026-12-20: every play exists once per hostess (base_vesper / base_isolde ...); the table lists both.
	type BetMode = ModeMath;
	const modeOf = (key: string) => (config.betModes as Record<string, BetMode | undefined>)[key];
	const modeRows = (
		[
			['Base game', 'base'],
			...BUY_TIERS.map(({ label, kind }) => [label, kind] as const),
			['Hostess Spin', 'hostess5'],
			['Hostess Sure Win', 'hostess10'],
			['Moon Boost', 'boost'],
		] as const
	).flatMap(([label, key]) =>
		(['vesper', 'isolde'] as const).map((h) => {
			const mode = modeOf(`${key}_${h}`);
			return {
				label: `${label} · ${h === 'vesper' ? 'Vesper' : 'Isolde'}`,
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
		{ id: 'hostess', label: 'Hostesses' },
		{ id: 'moon', label: 'Moon Respin' },
		{ id: 'freespins', label: 'Free Spins' },
		{ id: 'symbols', label: 'Wild & Scatter' },
		{ id: 'features', label: 'Features' },
		{ id: 'modes', label: 'Modes' },
		{ id: 'maxwin', label: 'Max Win' },
	];
</script>

{#if stateModal.modal?.name === 'gameRules'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<FangInfoShell title="GAME RULES" kicker="MIDNIGHT BLOOM · HOUSE RULES OF THE GLASSHOUSE" {chapters}>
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

			<section class="fi-card" data-chapter="hostess">
				<h3>Choose your hostess</h3>
				<p>
					Before you play you choose <strong>Vesper</strong> or <strong>Isolde</strong>. The hostess decides
					what happens in the base game and how the Free Spins play. You can change hostess between rounds
					with CHANGE HOSTESS in the feature menu; the change applies from the next round.
					<strong>Both hostesses play at the same RTP</strong>; the table under Modes lists every mode for each.
				</p>
				<div class="fi-split">
					<img class="fi-art" src={src('gbW')} alt="" />
					<p>
						<strong>Vesper &middot; Vines.</strong> On a base game spin Vesper may grow 1 or 2 vines. A vine
						climbs a reel from its bottom row, 2 to 5 cells high, and <strong>every cell it reaches turns
						Wild</strong> before wins are counted. A Scatter in its way stays a Scatter.
					</p>
				</div>
				<div class="fi-split">
					<img class="fi-art" src={src('gbWIsolde')} alt="" />
					<p>
						<strong>Isolde &middot; Potions.</strong> On a base game spin Isolde may splash 2 to 4 Potions of
						{potionList} onto cells (never on a Scatter). A Potion does not change its symbol. For each
						winning {T.payline}, the Potions on the symbols that make up that win are
						<strong>added together</strong> and the {T.payline} win is multiplied by the total; a win with no
						Potion on it {T.pays} as normal.
					</p>
				</div>
				<p class="fi-note">The hostess acts about once every 13 base game spins (every spin with Hostess Spin or Hostess Sure Win).</p>
			</section>

			<section class="fi-card" data-chapter="moon">
				<h3>Moon Respin</h3>
				<p>
					When a base game spin lands <strong>exactly 2 Scatters</strong>, the reels holding them stay in
					moonlight and every other reel spins once more. If the respin brings the third Scatter (or more),
					Free Spins start. Wins are counted on the board after the respin. At most one Moon Respin per spin;
					there is none in Free Spins.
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
					These awards apply to Scatters that land in the base game or after a Moon Respin, for either hostess.
					Feature menu entries have their own fixed spin awards. During Free Spins there are no base-game hostess
					actions or Moon Respins. Sticky Wilds and Potions are cleared when the feature ends.
				</p>
				<div class="fi-split">
					<img class="fi-art" src={buyArt('bonus')} alt="" />
					<p>
						<strong>Vesper &middot; Creeping Vines.</strong> Every Wild that lands
						<strong>sticks</strong> until the feature ends. In the regular feature, before each spin from the second on, every
						sticky Wild grows a vine into one neighbouring cell (up, down, left or right) that is not a
						sticky Wild yet, and that cell becomes a sticky Wild too. At most {config.stickyLimit} sticky
						Wilds; after that no more grow or stick. For Grand and Royal Free Spins, see the feature menu rules below. Wins {T.pay} as normal.
					</p>
				</div>
				<div class="fi-split">
					<img class="fi-art" src={buyArt('holdandspin')} alt="" />
					<p>
						<strong>Isolde &middot; Poison Brew.</strong> Each spin 0 to 3 Potions of {potionList} may land
						on any cells. Potions <strong>stay</strong> until the feature ends, and a Potion landing on a cell
						that already holds one <strong>adds to it</strong> (up to {config.potionLimit}&times; a cell). Each
						winning {T.payline} is multiplied by the total of the Potions on its winning symbols.
					</p>
				</div>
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
						the top symbol. Its medallion shows your hostess.
					</p>
				</div>
				<div class="fi-split">
					<img class="fi-art" src={src('gbS')} alt="" />
					<p>
						<strong>Scatter</strong> appears in the base game only, anywhere on the reels. It doesn't
						{T.pay} by itself &mdash; 2 bring the Moon Respin and 3 or more open Free Spins.
					</p>
				</div>
			</section>

			<section class="fi-card" data-chapter="features">
				<h3>Feature menu</h3>
				<p>
					Open with {T.buyBonusName}. Each Free Spins option starts directly with the fixed number of spins listed
					below for your chosen hostess. No Scatters are required. The {T.cost} is shown before you confirm.
				</p>
				<ul class="features">
					{#each BUY_TIERS as tier (tier.key)}
						{@const vesper = modeOf(`${tier.kind}_vesper`)}
						{@const isolde = modeOf(`${tier.kind}_isolde`)}
						<li>
							<img class="fi-art" src={buyArt('bonus')} alt="" />
							<div>
								<span class="feature-name">{tier.label} <span class="fi-chip">{vesper?.cost}&times;</span></span>
								<span class="feature-text">Vesper gets {vesper?.spins} spins of Creeping Vines. {buyEnhancement(vesper)}
									Isolde gets {isolde?.spins} spins of Poison Brew. {buyEnhancement(isolde)}</span>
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
							<span class="feature-name">Hostess Spin <span class="fi-chip">{modeOf('hostess5_vesper')?.cost}&times;</span></span>
							<span class="feature-text">Your hostess acts on every base game spin (vines or Potions).</span>
						</div>
					</li>
					<li>
						<img class="fi-art" src={buyArt('scarab10')} alt="" />
						<div>
							<span class="feature-name"
								>Hostess Sure Win <span class="fi-chip">{modeOf('hostess10_vesper')?.cost}&times;</span></span
							>
							<span class="feature-text">Your hostess acts on every spin, and every spin lands at least one {T.payline} win.</span>
						</div>
					</li>
					<li>
						<img class="fi-art" src={buyArt('sunboost')} alt="" />
						<div>
							<span class="feature-name">Moon Boost <span class="fi-chip">{modeOf('boost_vesper')?.cost}&times;</span></span>
							<span class="feature-text">Scatters land more often, so the Moon Respin and Free Spins come about twice as often.</span>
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
					<strong>{maxWin.toLocaleString()}&times;</strong> the {T.totalBet} in every mode, with either
					hostess. Reaching the cap ends the round and {T.pays} the capped amount.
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
		background: #f4ebf3;
		border: 1px solid #e3d2e2;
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
		color: #4b2654;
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
		color: #3f2c46;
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
		background: #f4ebf3;
		border: 1px solid #e3d2e2;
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
		border-bottom: 1px solid #e3d2e2;
	}

	.modes thead th {
		color: #7f6c86;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		font-size: 0.68rem;
		border-bottom: 2px solid #c4679a;
	}

	.modes tbody th {
		color: #4b2654;
		font-weight: 700;
		white-space: nowrap;
	}

	.modes tbody td {
		color: #3f2c46;
	}

	/* RTP and max win are the two numbers being certified — keep them legible
	   rather than letting them sit in body-copy grey */
	.modes tbody td:nth-child(3),
	.modes tbody td:nth-child(4) {
		color: #4b2654;
		font-weight: 700;
		white-space: nowrap;
	}

	.modes tbody tr:last-child th,
	.modes tbody tr:last-child td {
		border-bottom: none;
	}

	/* The Moonflower Wheel's four levels, new moon to full: the wheel's own discs. */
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
		background: #f4ebf3;
		border: 1px solid #e3d2e2;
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
		color: #7f6c86;
	}

	.moons b {
		font: 400 1.02rem/1.2 var(--gb-display-font);
		color: #a57a22;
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
		background: #f4ebf3;
		border: 1px solid #e3d2e2;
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
