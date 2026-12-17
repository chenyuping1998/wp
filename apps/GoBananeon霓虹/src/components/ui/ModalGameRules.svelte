<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, LEGAL_NOTICE } from 'state-shared';


	import config from '../../game/config';
	import { getSocialTerms } from '../../game/socialTerms';
	import assets from '../../game/assets';
	import BarIcon from './BarIcon.svelte';
	import NeonInfoShell from './NeonInfoShell.svelte';
	import { GO_BANANAS_BET_MODE_META } from '../../game/betModeMeta';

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
			text: `Opens the feature menu, where Hold and Spin or any of the three Free Spins rounds can be ${T.bought} outright for the stated multiple of your ${T.bet}. The ${T.cost} is shown before you confirm.`,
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
			text: 'Faster spins and win presentations. On when the button is black with a gold bolt.',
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

	// spins/start_cuts are added to the generated config by
	// design/sync_math_config.mjs, which lifts them out of game_config.py — they
	// are not part of the SDK's exported shape, so the generated type does not
	// know about them.
	type BuyMode = { cost?: number; spins?: number; start_banked?: number };

	// The three buy tiers. Prices, spin counts and banked dynamite all come from
	// config — the last two are lifted out of game_config.py by the sync script,
	// because the SDK's exported config carries nothing about the feature.
	// `as const` on the keys, so each lookup is on a known member of config's
	// generated betModes type rather than an implicit any-index.
	const buyTiers = (['bonus100', 'bonus200', 'bonus300'] as const)
		.map((key) => {
			const mode = config.betModes[key] as BuyMode | undefined;
			// How wide the FIRST blast is, derived from the tier's banked dynamite
			// against the ladder — the rules screen must not carry a second copy of
			// the rungs, or it will drift from the maths the first time they move.
			const banked = mode?.start_banked ?? 0;
			let startReels = 1;
			for (const [level, needed] of Object.entries(config.blastLadder ?? {})) {
				if (banked >= (needed as number)) startReels = Number(level) + 1;
			}
			return { key, cost: mode?.cost, spins: mode?.spins, startReels };
		})
		.filter((t) => t.cost !== undefined && t.spins !== undefined);

	// Per-mode RTP and max win, read straight out of the maths config rather than
	// written into the prose. Certification asks for both to be clearly stated for
	// every mode available; spelling them out in one table is harder to miss than
	// leaving them scattered through the sections, and taking the numbers from
	// config means they cannot drift away from what the game actually pays.
	type BetMode = { cost?: number; rtp?: number; max_win?: number };
	const modeRows = (
		[
			['Base game', 'base', 'Every spin'],
			['Free Spins', 'bonus100', ''],
			['Super Free Spins', 'bonus200', ''],
			['Max Free Spins', 'bonus300', ''],
			['Hold and Spin', 'holdandspin', ''],
		] as const
	).map(([label, key]) => {
		const mode = config.betModes?.[key] as BetMode | undefined;
		return {
			label,
			entry:
				key === 'base'
					? `Every spin — or land 3, 4 or 5 Scatters`
					: `${entryVerb} for ${mode?.cost}× ${T.bet}`,
			rtp: mode?.rtp !== undefined ? `${(mode.rtp * 100).toFixed(2)}%` : rtpPct,
			maxWin: `${(mode?.max_win ?? maxWin).toLocaleString()}×`,
		};
	});

	// EVERY MODE DESCRIBED, WITH ITS COST (Stake review 2026-10-04, Go Bananas
	// Boat). The bought modes reuse their confirmation's description
	// (betModeMeta's dialog, already worded for social play); the base game
	// gets one line. "Cost" is restricted in social play, so its label comes
	// through the social vocabulary.
	const costLabel = T.cost.charAt(0).toUpperCase() + T.cost.slice(1);
	const modeDescriptions = (
		[
			['Base game', 'BASE'],
			['Free Spins', 'BONUS100'],
			['Super Free Spins', 'BONUS200'],
			['Max Free Spins', 'BONUS300'],
			['Hold and Spin', 'HOLDANDSPIN'],
		] as const
	).map(([name, key]) => {
		const meta = GO_BANANAS_BET_MODE_META[key];
		return {
			name,
			key,
			cost: `${meta?.costMultiplier ?? 1}× ${T.bet}`,
			text: key === 'BASE' ? `The standard game. A Neon Bomb blasts its reel into one symbol — the highest already on it — and Scatters trigger Free Spins.` : (meta?.text.dialog ?? ''),
		};
	});

	// ── pictures: the game's own symbols, nothing drawn for this page ─────────
	const src = (key: keyof typeof assets) => (assets[key] as { src?: string } | undefined)?.src ?? '';

	const chapters = [
		{ id: 'play', label: 'How to play' },
		{ id: 'controls', label: 'Controls' },
		{ id: 'modes', label: 'Modes' },
		{ id: 'bomb', label: 'Neon Bomb' },
		{ id: 'meter', label: 'Blast meter' },
		{ id: 'symbols', label: 'Wild & Scatter' },
		{ id: 'hold', label: 'Hold and Spin' },
		{ id: 'features', label: 'Free Spins rounds' },
		{ id: 'maxwin', label: 'Max Win' },
	];
</script>

{#if stateModal.modal?.name === 'gameRules'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<NeonInfoShell title="GAME RULES" kicker="GO BANANEON · HOUSE RULES OF THE CLUB" {chapters}>
			<section class="fi-card" data-chapter="play">
				<h3>How to play</h3>
				<div class="fi-cells">
					<div class="fi-cell"><small>Board</small><b>{rowCount}&times;{reelCount}</b></div>
					<div class="fi-cell"><small>{T.ways}</small><b>{waysCount.toLocaleString()}</b></div>
					<div class="fi-cell"><small>RTP</small><b>{rtpPct}</b></div>
					<div class="fi-cell gold"><small>Max win</small><b>{maxWin.toLocaleString()}&times;</b></div>
				</div>
				<p>
					<!-- Written rows-first ("4x5"), which is how this board is referred
					     to in the project. config stores it the other way round, as
					     numReels and numRows, so the order is swapped here rather than
					     the config being renamed. -->
					Go Bananeon is a {rowCount}&times;{reelCount} video slot with
					<strong>{waysCount.toLocaleString()} {T.ways}</strong>. There are no fixed lines: a
					symbol counts wherever it lands on a reel. {T.combinationDirection}. A combination
					{T.pays} when the same symbol appears on 3 or more adjacent reels starting from the
					leftmost, and the number of {T.ways} it {T.pays} is the number of that symbol on each
					of those reels multiplied together. Only the highest win per symbol is {T.paid}, and
					wins from different symbols are added together. The theoretical return to player (RTP)
					is {rtpPct}.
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
				<p class="fi-note">
					Where a win presentation is playing, tapping anywhere skips to the end of it.
				</p>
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
				<p class="fi-note">
					Max win is a multiple of the {T.totalBet}. When a round reaches the cap it ends
					immediately and the capped amount is {T.paid}.
				</p>
				<dl class="modelist">
					{#each modeDescriptions as mode (mode.key)}
						<dt>{mode.name} <span class="fi-chip">{costLabel}: {mode.cost}</span></dt>
						<dd>{mode.text}</dd>
					{/each}
				</dl>
			</section>

			<!-- The signature mechanic gets its own section above Wild and Scatter,
			     because it is the thing the game is built around and the only rule
			     a player of other ways games will not already know. -->
			<section class="fi-card" data-chapter="bomb">
				<h3>Neon Bomb &mdash; blasting reels</h3>
				<div class="fi-split">
					<img class="fi-art sym" src={src('gbB')} alt="" />
					<p>
						A Neon Bomb can land on any reel, and <strong>at most one per reel</strong>. After the
						reels stop it detonates: every position on that reel becomes
						<strong>one and the same symbol</strong> &mdash; the
						<strong>highest-value symbol already standing on it</strong>. A reel of four
						matching symbols contributes 4 to the {T.ways}, and because {T.ways} multiply
						across reels, it can turn a board with no combination at all into a winning one.
					</p>
				</div>
				<p>
					The Neon Bomb is consumed by its own blast and does not {T.pay}. A Scatter caught in
					a blast is left untouched.
				</p>
			</section>

			<section class="fi-card" data-chapter="meter">
				<h3>The blast meter &mdash; Free Spins</h3>
				<!-- the meter as it is: five steps, each one reel wider -->
				<ol class="blast">
					{#each Array(reelCount) as _, i (i)}
						<li>
							<span class="blast-board">
								{#each Array(reelCount) as _, reel (reel)}
									<i class:on={reel <= i}></i>
								{/each}
							</span>
							<small>{i + 1 === reelCount ? `All ${reelCount} reels` : i === 0 ? '1 reel' : `${i + 1} reels`}</small>
						</li>
					{/each}
				</ol>
				<p>
					In Free Spins every Neon Bomb that lands is <strong>collected</strong>, and the meter
					widens the blast as it fills. The blast covers
					<strong>1 reel, then 2, 3, 4 and finally all 5</strong>. It never falls back, so a
					run only ever gets wider.
				</p>
				<p>
					<strong>Five reels showing one symbol is {waysCount.toLocaleString()} {T.ways} on a
					single spin</strong>, and it is what the meter is climbing towards.
				</p>
			</section>

			<section class="fi-card" data-chapter="symbols">
				<h3>Wild &amp; Scatter</h3>
				<div class="fi-split">
					<img class="fi-art sym" src={src('gbW')} alt="" />
					<p>
						The Neon Gorilla <strong>Wild</strong> substitutes for every symbol except the Scatter
						and the Neon Bomb. It does not {T.pay} as a symbol of its own. A Wild caught in a
						blast is replaced along with everything else on that reel.
					</p>
				</div>
				<div class="fi-split">
					<img class="fi-art sym" src={src('gbS')} alt="" />
					<p>
						The Golden Bananas <strong>Scatter</strong> appears on all five reels. It does not
						{T.pay} on its own and does not need to form a combination &mdash; its only job is to
						open the feature. Landing 3, 4 or 5 Scatters in a single spin awards {scatterSpins}
						Free Spins respectively.
					</p>
				</div>
			</section>

			<!-- Own section rather than a closing sentence inside Free Spins: the
			     statement was already there but buried at the end of a paragraph,
			     and certification asked for it to be clarified. Reviewers scan
			     headings. Verified against the maths — the freegame strip FR0 carries
			     no Scatter at all, so no book in any mode can emit a retrigger. -->
			<section class="fi-card">
				<h3>Retriggers</h3>
				<p>
					<strong>Free Spins cannot be retriggered.</strong> Scatters do not appear on the reels
					during the feature, so no additional free spins can be awarded once it starts: the
					number granted at the start is the number you play. This applies to Free Spins entered
					by landing Scatters and to every round {T.bought} from the {T.betMenu}.
				</p>
			</section>

			<section class="fi-card" data-chapter="hold">
				<h3>Hold and Spin</h3>
				<div class="fi-split">
					<img class="fi-art sym" src={src('gbP')} alt="" />
					<p>
						A separate prize board {T.bought} from the {T.betMenu} for {config.betModes?.holdandspin
							?.cost}&times; your {T.totalBet}. It does not use {T.ways} or Neon Bomb. You start
						with 3 respins. Every Coin that lands sticks to the board and resets the respins back
						to 3. When no respins remain, all stuck Coin values are added up and {T.paid} out.
						Maximum win: {config.betModes?.holdandspin?.max_win?.toLocaleString()}&times; the
						{T.totalBet}.
					</p>
				</div>
			</section>

			{#if buyTiers.length}
				<section class="fi-card" data-chapter="features">
					<h3>{T.buyBonusName}</h3>
					<p>
						Instead of waiting for Scatters, you can {T.buy} direct entry into Free Spins. Three
						rounds are available. All three play the same number of spins; what each higher tier
						adds is a <strong>blast meter that starts further along</strong>:
					</p>
					<div class="fi-cells tiers">
						{#each buyTiers as tier (tier.key)}
							<div class="fi-cell">
								<small>{tier.spins} Free Spins</small>
								<b>{tier.cost}&times; {T.bet}</b>
								<small>First blast: {tier.startReels} {tier.startReels === 1 ? 'reel' : 'reels'}</small>
							</div>
						{/each}
					</div>
					<p>
						Every round runs at the same {rtpPct} RTP as base play. The meter keeps filling from
						there, exactly as in Free Spins won with Scatters.
					</p>
				</section>
			{/if}

			<!-- The cap is PER MODE, and gen-2 was sent back by certification for
			     stating one figure as though it were the game's. It is not: Hold and
			     Spin caps lower than everything else (config.betModes.holdandspin
			     .max_win). Both numbers are read from the config so neither can
			     drift from what the game actually awards. -->
			<section class="fi-card" data-chapter="maxwin">
				<h3>Max Win</h3>
				<div class="fi-cells">
					<div class="fi-cell gold">
						<small>Base game and Free Spins</small><b>{maxWin.toLocaleString()}&times;</b>
					</div>
					<div class="fi-cell">
						<small>Hold and Spin</small><b>{config.betModes?.holdandspin?.max_win?.toLocaleString()}&times;</b>
					</div>
				</div>
				<p>
					The maximum {T.payout} is capped at {maxWin.toLocaleString()}&times; the {T.totalBet}.
					Once the cap is reached the round ends immediately and the maximum win is awarded.
					This applies to the base game and to all three Free Spins rounds.
				</p>
				<p>
					<strong>Hold and Spin is capped separately</strong>, at
					{config.betModes?.holdandspin?.max_win?.toLocaleString()}&times; the {T.totalBet}. The
					{maxWin.toLocaleString()}&times; figure above does not apply to it.
				</p>
			</section>

			<!--
				The legal notice is SHARED — state-shared/src/legal.ts — because it is
				the same paragraph in every game and the wording has already had to be
				corrected once across every app that kept its own copy. Render the
				constant; never retype the text here.
			-->
			<p class="fi-foot">{LEGAL_NOTICE}</p>
		</NeonInfoShell>
	</Popup>
{/if}

<style lang="scss">
	/* The frame, the cards and the shared pieces (.fi-*) are NeonInfoShell's.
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
		background: #06070a;
		border: 1px solid #474239;
	}

	.bar-icon {
		width: 2.3rem;
		height: 2.3rem;
		flex: none;
	}

	.control-name {
		display: block;
		color: #f3d278;
		font-weight: 700;
		font-size: 0.86rem;
		line-height: 1.3;
	}

	.control-text {
		display: block;
		margin-top: 0.1rem;
		font-size: 0.8rem;
		line-height: 1.4;
		color: #d8d4cc;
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
		background: #06070a;
		border: 1px solid #474239;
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
		border-bottom: 1px solid #474239;
	}

	.modes thead th {
		color: #b5b5b5;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		font-size: 0.68rem;
		border-bottom: 2px solid #e23fb8;
	}

	.modes tbody th {
		color: #f3d278;
		font-weight: 700;
		white-space: nowrap;
	}

	.modes tbody td {
		color: #d8d4cc;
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

	.modes-scroll + :global(.fi-note) {
		margin-top: 0.5rem;
	}

	/* what each mode is, under the table that prices it */
	.modelist {
		margin: 0.7rem 0 0;
		display: grid;
		gap: 0.45rem;
	}

	.modelist dt {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.45rem;
		color: #f3d278;
		font-weight: 700;
		font-size: 0.88rem;
	}

	.modelist dt :global(.fi-chip) {
		font-size: 0.7rem;
		padding: 0.12rem 0.45rem;
	}

	.modelist dd {
		margin: 0.15rem 0 0;
		padding-bottom: 0.45rem;
		border-bottom: 1px solid #474239;
		font-size: 0.82rem;
		line-height: 1.5;
		color: #d8d4cc;
	}

	.modelist dd:last-child {
		padding-bottom: 0;
		border-bottom: none;
	}

	/* The blast meter drawn as what it does: five little boards, each with one
	   more reel lit than the last. */
	.blast {
		list-style: none;
		margin: 0.1rem 0 0.6rem;
		padding: 0;
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(5.4rem, 1fr));
		gap: 0.45rem;
	}

	.blast li {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.35rem;
		padding: 0.55rem 0.4rem 0.45rem;
		border-radius: 8px;
		background: #06070a;
		border: 1px solid #474239;
	}

	.blast-board {
		display: grid;
		grid-auto-flow: column;
		grid-auto-columns: 0.62rem;
		gap: 3px;
		height: 2.1rem;
	}

	.blast-board i {
		border-radius: 3px;
		background: #2e2f32;
	}

	.blast-board i.on {
		background: #e23fb8;
		box-shadow: 0 0 6px #e23fb8aa;
	}

	.blast small {
		font: 800 0.64rem/1.2 'Segoe UI', Tahoma, Arial, sans-serif;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: #b5b5b5;
	}

	/* the three bought rounds: the smaller caption under the figure too */
	:global(.fi-cells.tiers .fi-cell b) {
		font-size: 1.05rem;
	}
</style>
