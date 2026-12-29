<script lang="ts">
	import BroadcastHeading from './BroadcastHeading.svelte';
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, LEGAL_NOTICE } from 'state-shared';

	import { base } from '$app/paths';

	import config from '../../game/config';
	import { getSocialTerms } from '../../game/socialTerms';

	// Shared with the pay table — the two panels describe the same game and must
	// use the same words for it. See socialTerms.ts.
	const T = getSocialTerms();
 let tab = $state('overview');
 const tabs = [{id:'overview',label:'THE BASICS'}, {id:'signals',label:'SIGNALS'}, {id:'free',label:'FREE SPINS'}, {id:'controls',label:'CONTROLS'}, {id:'details',label:'DETAILS'}];
	const fmtValues = (v: number[]) => v.map((x) => `${x}×`).join(', ');

	// Controls guide. Each row shows the actual button art from the bet bar, so a
	// player matches what they read to what they see rather than decoding a name.
	// Icons come from static/, not the pixi asset pipeline — this panel is DOM.
	const ICONS = `${base}/assets/sprites/staticShiftIcons`;
	// `icons` is a list because a control can be a pair — the stepper is two keys,
	// and showing only one of them would misrepresent it. Rewritten 2026-11-10
	// for bar v3 (ui/MummyBar.svelte); 12-09 laid out like Sumo Monkey's: the stake
	// steps on − / + knobs either side of BET (drawn here as the bar draws them),
	// the BET box opens the list, Buy Bonus is the recorder sign beside the board,
	// Auto Spin is a rounds panel (no stop conditions), volume lives in the menu.
	const controls = [
		{
			icons: ['spin'],
			name: 'Spin',
			text: `Starts a round for the current ${T.bet}. The space bar does the same thing. While the reels are turning it becomes Stop, which brings them to rest early.`,
		},
		{
			icons: ['chevDown', 'chevUp'],
			name: '− / + knobs',
			text: `Either side of the ${T.bet} box (on an upright screen, either side of Spin): step the ${T.bet} down or up through the available ${T.betLevels}, one level per press. Put away while Free Spins play.`,
		},
		// the BET box is pressable too, so it gets its own line (engine self-check [235], 12-07 Starboard / Tunnel)
		{
			icons: ['betChip'],
			name: `${T.bet.toUpperCase()} box`,
			text: `Shows the ${T.bet} for each round. Press it to choose any level from the full list.`,
		},
		{
			icons: ['buyTile'],
			name: T.buyBonusName,
			text: `The recorder sign on the wall beside the board (on an upright screen, the recorder tile at the left of the buttons above the bar). Opens the feature menu, where either Free Spins round can be ${T.bought} outright for the stated multiple of your ${T.bet}. The − / + in that menu change the ${T.bet} the multiple is taken of. The ${T.cost} is shown before you confirm.`,
		},
		{
			icons: ['autoSpin'],
			name: 'Auto Spin',
			text: 'Plays a chosen number of rounds automatically. Open it, pick the number of rounds, then press START or Spin. Press it again to stop early.',
		},
		{
			icons: ['turbo'],
			name: 'Turbo',
			text: 'Shortens the spin and win presentations. Lit means turbo is on.',
		},
		{
			icons: ['menu'],
			name: 'Menu',
			text: `Opens these rules, the ${T.payTable}, the settings, and the two volume sliders.`,
		},
		{
			icons: ['payTable'],
			get name() { return T.payTableCaps; },
			text: `Lists every symbol and what it ${T.pays} for 3, 4 and 5 of a kind, and how the ${T.ways} are counted.`,
		},
		{
			icons: ['soundOn'],
			name: 'Volume',
			text: 'The two sliders in the menu set the sound effects volume and the music volume. Slide either one fully left to mute it.',
		},
		{
			icons: ['settings'],
			name: 'Settings',
			text: 'Opens the master, music and sound effects volume sliders. Use the close button to return to the game.',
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
	const rungs = meter.thresholds.map((at, i) => ({ at, mult: meter.mults[i + 1] }));
	const levelAt = (count: number) => meter.thresholds.filter((t) => count >= t).length;

	const buyTiers = (['bonus', 'superbonus'] as const)
		.map((key) => {
			const mode = config.betModes[key] as BuyMode | undefined;
			const start = mode?.start_meter ?? 0;
			return { key, cost: mode?.cost, spins: mode?.spins, start, startMult: meter.mults[levelAt(start)] };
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
			['Free Spins', 'bonus'],
			['Super Free Spins', 'superbonus'],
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
			maxWin: `${(mode?.max_win ?? maxWin).toLocaleString('en-US')}×`,
		};
	});

</script>

{#if stateModal.modal?.name === 'gameRules'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="wp-rules">
			<BroadcastHeading title="GAME GUIDE" channel="MANUAL" />
            <div class="guide-stats"><div><b>{waysCount.toLocaleString('en-US')}</b><span>WAYS</span></div><div><b>{maxWin.toLocaleString('en-US')}×</b><span>MAX WIN</span></div><div><b>{rtpPct}</b><span>BASE RTP</span></div></div>
            <nav class="guide-tabs" aria-label="Guide sections">{#each tabs as item}<button type="button" class:active={tab === item.id} aria-pressed={tab === item.id} onclick={() => tab = item.id}>{item.label}</button>{/each}</nav>
            <div class="guide-content">
            {#if tab === 'overview'}<div class="quick-guide"><div><img src={`${base}/assets/sprites/staticShiftSymbols1113/h1.png`} alt="" /><b>01 / MATCH</b><span>Match 3 or more reels, starting on the left.</span></div><div><img src={`${base}/assets/sprites/staticShiftSymbols1113/w.png`} alt="" /><b>02 / COLLECT</b><span>Every Relay collects every Signal Pack.</span></div><div><img src={`${base}/assets/sprites/staticShiftSymbols1113/s.png`} alt="" /><b>03 / GO LIVE</b><span>3 or more Scatters start Free Spins.</span></div></div>{/if}
            {#if tab === 'signals'}<div class="signal-equation"><img src={`${base}/assets/sprites/staticShiftSymbols1113/w.png`} alt="Relay" /><span>+</span><img src={`${base}/assets/sprites/staticShiftSymbols1113/p.png`} alt="Signal Pack" /><strong>COLLECT<br /><small>every Pack, once per Relay</small></strong></div>{/if}

			<section class="wp-card" hidden={tab !== 'overview'}>
				<h3 style="color: #8a5a14 !important"><span class="wp-accent-bar"></span>How to play</h3>
				<p>
					<!-- Written rows-first ("4x5"), which is how this board is referred
					     to in the project. config stores it the other way round, as
					     numReels and numRows, so the order is swapped here rather than
					     the config being renamed. -->
					Static Shift is a {rowCount}&times;{reelCount} video slot with
					<strong>{waysCount.toLocaleString('en-US')} {T.ways}</strong>. There are no fixed lines: a
					symbol counts wherever it lands on a reel. {T.combinationDirection}. A combination
					{T.pays} when the same symbol appears on 3 or more adjacent reels starting from the
					leftmost, and the number of {T.ways} it {T.pays} is the number of that symbol on each
					of those reels multiplied together. Only the highest win per symbol is {T.paid}, and
					wins from different symbols are added together. The theoretical return to player (RTP)
					of the base game is {rtpPct}; each feature's figure is listed under RTP &amp; Max Win by mode.
				</p>
			</section>

			<!-- Certification asked for a user interaction guide in the game
			     information. Kept as a definition list of the actual on-screen
			     controls, in the order they sit on the bar. -->
			<section class="wp-card" hidden={tab !== 'controls'}>
				<h3 style="color: #8a5a14 !important"><span class="wp-accent-bar"></span>Controls</h3>
				<ul class="wp-controls">
					{#each controls as control (control.name)}
						<li class:no-icon={control.icons.length === 0}>
							{#if control.icons.length}
								<span class="wp-control-icons">
									{#each control.icons as name (name)}
										{#if name === 'chevUp' || name === 'chevDown'}
											<!-- 12-09: the bar's − / + knobs (paper disc, ink rim, ink stroke) -->
											<svg class="wp-chev" viewBox="0 0 48 48" aria-hidden="true"><circle cx="26" cy="27" r="20" fill="#15191f" opacity="0.5" /><circle cx="24" cy="24" r="20" fill="#e5e2d6" stroke="#15191f" stroke-width="3.5" /><path d={name === 'chevUp' ? 'M15 24 L33 24 M24 15 L24 33' : 'M15 24 L33 24'} fill="none" stroke="#15191f" stroke-width="5" stroke-linecap="round" /></svg>
										{:else if name === 'betChip'}
											<span class="wp-bet-chip" aria-hidden="true">{T.bet.toUpperCase()}</span>
										{:else if name === 'buyTile'}
											<img class="wp-buy-tile" src={`${base}/assets/sprites/staticShiftSymbols1113/s_icon.png`} alt="" aria-hidden="true" />
										{:else}
										<img src={`${ICONS}/${name}.png`} alt="" aria-hidden="true" />
										{/if}
									{/each}
								</span>
							{/if}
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

			<section class="wp-card" hidden={tab !== 'details'}>
				<h3 style="color: #8a5a14 !important"><span class="wp-accent-bar"></span>RTP &amp; Max Win by mode</h3>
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
				<p class="wp-modes-note">
					Max win is a multiple of the {T.totalBet}. When a round reaches the cap it ends
					immediately and the capped amount is {T.paid}.
				</p>
			</section>

			<!-- The signature mechanic gets its own section above Wild and Scatter,
			     because it is the thing the game is built around and the only rule
			     a player of other ways games will not already know. -->
			<section class="wp-card" hidden={tab !== 'signals'}>
				<h3 style="color: #8a5a14 !important"><span class="wp-accent-bar"></span>Signal Packs &amp; the Relay</h3>
				<p>
					<strong>Signal Packs</strong> land carrying a value, stamped on the round badge on the pack
					as a multiple of the {T.bet}. A Pack does not form combinations and does not {T.pay} on
					its own. Every value a Pack can carry:
				</p>
				<!-- Every value, not only the range (house rule after a sibling game's
				     10-20 review). Read from the maths via config.prizeValues. -->
				<ul class="wp-tiers">
					<li><strong>Base game:</strong> {fmtValues(config.prizeValues.base)}</li>
					<li>
						<strong>Free Spins</strong> (every way in):
						{fmtValues(config.prizeValues.freegame)}
					</li>
				</ul>
				<p>
					The badge colour marks the size: yellow up to 5&times;, orange 10&times; to 50&times;,
					black {config.prizeValues.freegame.filter((v) => v >= 100).map((v) => `${v}×`).join(' and ')}.
				</p>
				<p>
					The <strong>Relay</strong> is the Wild. It appears on reels 2 to 5. Whenever at least
					one Relay and at least one Pack are on the board after the reels stop,
					<strong>every Relay collects the total value of every Pack</strong>: two Relays
					collect it twice. The collection is added to any {T.ways} win on the same spin. This
					happens in the base game as well as in Free Spins.
				</p>
			</section>

			<section class="wp-card" hidden={tab !== 'free'}>
				<h3 style="color: #8a5a14 !important"><span class="wp-accent-bar"></span>The Relay meter &mdash; Free Spins</h3>
				<p>
					In Free Spins every Relay that lands is counted, whether or not there is a Pack to
					collect. Each time the count reaches the next mark, <strong>{meter.spinsAdded} extra Free
					Spins</strong> are added and the <strong>collect multiplier rises</strong> for every
					later collection:
				</p>
				<ul class="wp-tiers">
					{#each rungs as rung (rung.at)}
						<li><strong>{rung.at} Relays</strong> &mdash; +{meter.spinsAdded} spins, collections &times;{rung.mult}</li>
					{/each}
				</ul>
				<p>
					The multiplier applies to Pack collections only, not to {T.ways} wins, and it never
					falls back during the feature. A new level takes effect from the next collection.
				</p>
			</section>

			<section class="wp-card" hidden={tab !== 'signals'}>
				<h3 style="color: #8a5a14 !important"><span class="wp-accent-bar"></span>Wild</h3>
				<p>
					The Relay Wild substitutes for every symbol except the Scatter and the Signal Pack. It
					does not {T.pay} as a symbol of its own.
				</p>
			</section>

			<section class="wp-card" hidden={tab !== 'free'}>
				<h3 style="color: #8a5a14 !important"><span class="wp-accent-bar"></span>Scatter</h3>
				<p>
					The Tape Deck Scatter appears on all five reels in the base game. It does not {T.pay} on its
					own and does not need to form a combination &mdash; its only job is to open the feature.
					Landing 3, 4 or 5 Scatters in a single spin awards {scatterSpins} Free Spins
					respectively.
				</p>
			</section>

			<section class="wp-card" hidden={tab !== 'free'}>
				<h3 style="color: #8a5a14 !important"><span class="wp-accent-bar"></span>Retriggers</h3>
				<p>
					<strong>Scatters cannot retrigger Free Spins.</strong> Scatters do not appear on the
					reels during the feature. Extra spins come only from the Relay meter, as described
					above. This applies to Free Spins entered by landing Scatters and to every round
					{T.bought} from the {T.betMenu}.
				</p>
				<p>
					<strong>Maximum Free Spins.</strong> The meter has {meter.thresholds.length} marks and each
					adds spins once, so a feature can reach at most <strong>{maxScatterSpins} Free Spins</strong>
					when opened by Scatters{#each buyTiers as tier (tier.key)}, {maxSpinsFrom(tier.spins ?? 0, tier.start)}
						in the {tier.cost}&times; round{/each}. The feature ends when its spins run out or the
					maximum win is reached.
				</p>
			</section>

			{#if buyTiers.length}
				<section class="wp-card" hidden={tab !== 'free'}>
					<h3 style="color: #8a5a14 !important"><span class="wp-accent-bar"></span>{T.buyBonusName}</h3>
					<p>
						Instead of waiting for Scatters, you can {T.buy} direct entry into Free Spins. Two
						rounds are available, both with the same number of spins:
					</p>
					<ul class="wp-tiers">
						{#each buyTiers as tier (tier.key)}
							<li>
								<strong>{tier.cost}&times; {T.bet}</strong> &mdash; {tier.spins} Free Spins,
								{#if tier.start > 0}
									the Relay meter starts at {tier.start} and collections start at &times;{tier.startMult}
								{:else}
									the Relay meter starts empty
								{/if}
							</li>
						{/each}
					</ul>
					<p>
						Each feature has its own RTP, listed under RTP &amp; Max Win by mode. The meter keeps counting from
						there, exactly as in Free Spins won with Scatters.
					</p>
				</section>
			{/if}

			<section class="wp-card" hidden={tab !== 'details'}>
				<h3 style="color: #8a5a14 !important"><span class="wp-accent-bar"></span>Max Win</h3>
				<p>
					The maximum {T.payout} is capped at {maxWin.toLocaleString('en-US')}&times; the {T.totalBet}
					in every mode. Once the cap is reached the round ends immediately and the maximum win
					is awarded.
				</p>
			</section>

			<div class="wp-divider" hidden={tab !== 'details'}></div>
			<!--
				The legal notice is SHARED — state-shared/src/legal.ts — because it is
				the same paragraph in every game and the wording has already had to be
				corrected once across every app that kept its own copy. Render the
				constant; never retype the text here.
			-->
			<p class="wp-foot" hidden={tab !== 'details'}>{LEGAL_NOTICE}</p>
            </div>
		</div>
	</Popup>
{/if}

<style>
 .wp-rules {position:relative;z-index:100;box-sizing:border-box;display:flex;flex-direction:column;width:min(860px,calc(100vw - 24px));max-height:calc(100dvh - 32px);overflow:auto;overscroll-behavior:contain;background:#eee8d8;color:#242735;border:3px solid #15191f;border-radius:8px;box-shadow:8px 10px 0 #10121a70;font-family:var(--gb-body-font),sans-serif;text-align:left;scrollbar-color:#535e88 #eee8d8;}
 .guide-stats {display:grid;grid-template-columns:repeat(3,1fr);background:#e0dccc;border-bottom:1px solid #b6b3a5;}
 .guide-stats>div {padding:14px;text-align:center;border-right:1px solid #b6b3a5;}
 .guide-stats>div:last-child {border:0;}
 .guide-stats b {display:block;font:400 27px/1.2 var(--gb-display-font,sans-serif);color:#242735;}
 .guide-stats span {display:block;font-size:9px;font-weight:900;letter-spacing:1.6px;margin-top:3px;color:#41495f;}
 .guide-tabs {position:sticky;top:0;z-index:2;display:flex;background:#eee8d8;border-bottom:2px solid #242735;padding:0 14px;overflow-x:auto;flex-shrink:0;}
 .guide-tabs button {flex:1;min-height:47px;white-space:nowrap;padding:12px 9px;background:transparent;border:0;border-bottom:4px solid transparent;color:#41495f;font-size:10px;letter-spacing:.8px;font-family:inherit;font-weight:900;cursor:pointer;}
 .guide-tabs button.active {border-bottom-color:#242735;color:#15191f;background:#bacb8540;}
 .guide-tabs button:hover {background:#d8ddc5;}
 .guide-tabs button:focus-visible {outline:2px solid #535e88;outline-offset:-4px;}
 .guide-content {padding:20px 24px;}
 .quick-guide {display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:22px;}
 .quick-guide>div {display:flex;flex-direction:column;align-items:center;text-align:center;padding:12px 10px;border:1px solid #b6b3a5;border-radius:4px;background:#f7f1e1;}
 .quick-guide img {height:96px;width:96px;object-fit:contain;}
 .quick-guide b {font-size:10px;letter-spacing:1.2px;margin:10px 0 5px;}
 .quick-guide span {font-size:12px;line-height:1.5;color:#41495f;}
 .wp-card {padding:0 0 20px;margin:0 0 18px;border-bottom:1px dashed #aaa99c;}
 .wp-card:last-of-type {margin-bottom:0;}
 .wp-card[hidden], .wp-foot[hidden], .wp-divider[hidden] {display:none;}
 .wp-card h3 {margin:0 0 10px;font:400 20px/1.25 var(--gb-display-font,sans-serif);color:#242735 !important;}
 .wp-card p,.wp-card li {font-size:13px;line-height:1.75;}
 .wp-card p {margin:8px 0;}
 .wp-accent-bar {display:inline-block;width:5px;height:18px;background:#535e88;margin-right:9px;vertical-align:middle;}
 .wp-tiers {padding:12px 14px 12px 29px;background:#e0dccc;border-left:3px solid #535e88;}
 .wp-controls {margin:0;padding:0;list-style:none;}
 .wp-controls li {display:grid;grid-template-columns:62px 1fr;gap:16px;padding:12px 0;border-bottom:1px solid #cfccbd;}
 .wp-control-icons {display:flex;align-items:center;justify-content:center;gap:3px;}
 .wp-controls img {width:34px;height:34px;object-fit:contain;}
 .wp-bet-chip {display:inline-flex;align-items:center;justify-content:center;min-width:38px;height:26px;padding:0 6px;border-radius:4px;border:2px solid #15191f;background:#e5e2d6;color:#15191f;font-size:12px;font-weight:800;letter-spacing:0.04em;}
 .wp-controls img.wp-buy-tile {width:54px;height:54px;}
 .wp-chev {width:24px;height:24px;}
 .wp-control-name {display:block;font-weight:800;font-size:13px;}
 .wp-control-text {display:block;font-size:12px;line-height:1.6;color:#41495f;}
 .wp-modes-scroll {overflow-x:auto;}
 .wp-modes {width:100%;border-collapse:collapse;font-size:12px;}
 .wp-modes th,.wp-modes td {padding:12px 8px;border-bottom:1px solid #b6b3a5;text-align:left;line-height:1.5;}
 .wp-modes thead th {background:#e0dccc;color:#242735;}
 .wp-modes tbody td:nth-child(3),.wp-modes tbody td:nth-child(4) {white-space:nowrap;font-weight:800;}
 .wp-modes-note {color:#41495f;font-size:11px !important;}
 .wp-foot {font-size:11px;line-height:1.65;color:#41495f;}
 .signal-equation {display:flex;align-items:center;justify-content:center;gap:15px;padding:4px 0 22px;}
 .signal-equation img {width:92px;height:92px;object-fit:contain;}
 .signal-equation>span {font-size:24px;}
 .signal-equation strong {font:400 22px var(--gb-display-font,sans-serif);}
 .signal-equation small {font:700 11px var(--gb-body-font,sans-serif);}
 @media(max-width:520px) {.wp-rules {width:calc(100vw - 18px);max-height:calc(100dvh - 22px);}.guide-content {padding:16px 14px;}.guide-tabs {padding:0 3px;}.guide-tabs button {padding:11px 6px;font-size:9px;letter-spacing:0;}.guide-stats>div {padding:11px 5px;}.guide-stats b {font-size:23px;}.quick-guide {gap:6px;}.quick-guide>div {padding:9px 5px;}.quick-guide img {width:65px;height:65px;}.quick-guide b {font-size:8px;letter-spacing:.5px;}.quick-guide span {font-size:11px;}.signal-equation {gap:8px;}.signal-equation img {width:70px;height:70px;}.signal-equation strong {font-size:18px;}}
</style>
