<script lang="ts" module>
	import type { WinLevelData } from '../game/winLevelMap';

	export type EmitterEventFeatureTotal =
		| { type: 'featureTotalShow' }
		/** counts up, stays readable, resolves on a tap or by itself */
		| {
				type: 'featureTotalCount';
				/** all that the round has won, as the bar has it */
				amount: number;
				/** what the feature alone has won: how the card goes about it is read from this */
				won: number;
				/** what the count takes its time from; null: the amount has had its banner, it is only written down */
				winLevelData: WinLevelData | null;
				/** `won` is at least what the round has cost. A smaller one is told, not celebrated */
				covers: boolean;
				/** the spin it ended on, and how many there were to be */
				spins: number;
				of: number;
				/** HEAD COUNT: how many beasts fell; GILT TRIP: 0 */
				heads: number;
				/** the multiplier it ended with */
				mult: number;
		  }
		| { type: 'featureTotalHide' };
</script>

<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';

	import { createBeat, overshoot, type BeatClock } from '../game/animate';
	import { HUD_ART } from '../game/artMetrics';
	import type { CastCue } from '../game/castActs';
	import { getContext } from '../game/context';
	import { HEADING_FONT_WEIGHT, headingFont } from '../game/fonts';
	import { fullPage } from '../game/fullPage';
	import { canvasLine } from '../game/i18nText';
	import { VERMILION_DEEP } from '../game/palette';
	import { say } from '../game/say';
	import { millis, showTier } from '../game/showClock';
	import { FEATURE } from '../game/showTiming';
	import { countSeconds } from '../game/winLevelMap';
	import InkCountdown from './InkCountdown.svelte';
	import InkText from './InkText.svelte';
	import PagePanel from './PagePanel.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import StruckBeast from './StruckBeast.svelte';
	import WinPieces from './WinPieces.svelte';

	/**
	 * What the round has come to when a feature closes: the amount the bar shows in WIN, and a replay as its total, so it has
	 * what the spin that opened the feature had won in it. Under it the spins the feature took; in GILT TRIP how far the multiplier got beside them; in HEAD COUNT the heads on a line of their
	 * own, five strokes to a bundle, behind a beast that is crossed out: nobody takes them for the number of spins.
	 */
	const context = getContext();
	type Total = Extract<EmitterEventFeatureTotal, { type: 'featureTotalCount' }>;

	let show = $state(false);
	let total = $state<Total | null>(null);
	let gilt = $state(false);
	/** 0 to 1 */
	let counted = $state(0);
	let beat: BeatClock | null = $state(null);
	let settledAt = $state(0);
	let now = $state(0);
	let cue = $state<{ kind: CastCue; seq: number }>({ kind: 'idle', seq: 0 });
	const tell = (kind: CastCue) => (cue = { kind, seq: cue.seq + 1 });

	const level = $derived((total?.covers && total.winLevelData?.level) || 1);
	const amount = $derived(total?.amount ?? 0);
	const settled = $derived(settledAt > 0);
	const stays = $derived(FEATURE.totalHold[showTier()]);

	context.eventEmitter.subscribeOnMount({
		featureTotalShow: () => {
			gilt = context.stateGame.scene === 'gilt';
			total = null;
			counted = 0;
			settledAt = 0;
			show = true;
		},
		featureTotalCount: async (what) => {
			total = what;
			const big = level > 1;
			if (big) tell('cheer');
			// the first tap ends the count, the second one the card
			beat = createBeat();
			const time = amount <= 0 ? 0.3 : big && what.winLevelData ? countSeconds(what.winLevelData, showTier()) : FEATURE.totalCount[showTier()];
			await beat.animate(time * 1000, (u) => (counted = u), (u) => 1 - (1 - u) ** 2);
			counted = 1;
			settledAt = performance.now();
			if (big) tell('cheerEnd');
			else if (what.won <= 0) tell('dud');
			else if (what.covers) tell('fallen');
			context.eventEmitter.broadcast({ type: 'soundLoopEnd', name: 'count_loop', fade: 0.06 });
			if (amount > 0) context.eventEmitter.broadcast({ type: 'soundOnce', name: level > 4 ? 'bigwin_end_top' : big ? 'bigwin_end' : 'count_end' });
			beat = createBeat();
			await beat.hold(millis(FEATURE.totalHold));
			beat = null;
		},
		featureTotalHide: () => (show = false),
	});
	$effect(() => {
		if (!settled) return;
		let raf = requestAnimationFrame(function tick(time) {
			now = time;
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
	const since = $derived(settled ? Math.max(0, now - settledAt) / 1000 : 0);
	const land = overshoot(2.4);
	const amountScale = $derived(!settled ? 0.94 + 0.04 * counted : since < 0.35 ? 1.2 - 0.17 * land(since / 0.35) : 1.03 + 0.02 * Math.sin((since - 0.35) * 3.4));

	/** the strokes come one by one while the amount counts; a full five has its own picture */
	const strokes = $derived(Math.round((total?.heads ?? 0) * counted));
	const bundles = $derived(Math.ceil((total?.heads ?? 0) / 5));
	const TALLY = { w: 400, h: 250 };
	/** px of the picture: the beast at the head of the line, no taller on its feet than leaves the words over it alone, and the bundles behind it, in two rows when there are very many */
	const headLine = (width: number, height: number) => {
		const lines = bundles > 12 ? 2 : 1;
		const inLine = Math.ceil(bundles / lines);
		const beast = height * 0.24;
		const wide = beast * 0.78;
		const gap = height * 0.05;
		const h = Math.min((height * 0.135) / (lines === 2 ? 1.3 : 1), ((width * 0.9 - wide - gap) / inLine / 1.12) * (TALLY.h / TALLY.w));
		const w = (h * TALLY.w) / TALLY.h;
		/** the last bundle is as wide as its strokes */
		const last = ((total?.heads ?? 0) % 5 || 5) / 5;
		const run = w * 1.12 * (inLine - 1) + w * (lines === 1 ? 0.2 + 0.8 * last : 1);
		const left = -(wide + gap + run) / 2;
		return { beast, beastX: left + wide / 2, w, h, at: (i: number) => ({ x: left + wide + gap + w * (0.5 + 1.12 * (i % inLine)), y: (Math.floor(i / inLine) - (lines - 1) / 2) * h * 1.15 }) };
	};
</script>

{#if show}
	<PagePanel art={HUD_ART.outro} {cue}>
		{#snippet behind()}
			<!-- once the amount is known: pieces that were told to stay away do not come any more -->
			<Container>
				{#if total?.covers}
					<WinPieces count={12 + level * 8} {gilt} />
				{/if}
			</Container>
		{/snippet}
		{#snippet children({ t, width, height, k })}
			{@const small = height * 0.12 * k < 11}
			{@const heads = !gilt && bundles > 0}
			{@const unit = gilt ? 'ui.page' : 'ui.spin'}
			<InkText text={canvasLine(say('ui.totalWin'))} y={-height * (heads ? 0.385 : 0.36)} fontSize={height * (heads ? 0.14 : 0.15)} maxWidth={width * 0.8} fill={VERMILION_DEEP} fontFamily={headingFont(say('ui.totalWin'))} fontWeight={HEADING_FONT_WEIGHT} />
			<Container y={-height * (heads ? 0.14 : 0.07)} scale={amountScale}>
				<InkText text={bookEventAmountToCountUpString(Math.round(amount * counted), amount)} fontSize={height * (heads ? 0.27 : 0.3)} maxWidth={width * 0.88} />
			</Container>
			<Container y={height * (heads ? 0.075 : 0.2)}>
				{#if total}
					<InkText x={gilt && !small ? -width * 0.24 : 0} text={canvasLine(total.spins === 1 ? `${say(unit)} 1 / ${total.of}` : say(gilt ? 'ui.inPages' : 'ui.inSpins', { n: total.spins }))} fontSize={height * (small ? 0.13 : 0.085)} maxWidth={width * (gilt && !small ? 0.42 : 0.8)} />
					{#if !small && gilt}
						{@const h = height * 0.17}
						<Container x={width * 0.24}>
							<Sprite key={HUD_ART.gilt.key} anchor={0.5} width={(h * HUD_ART.gilt.w) / HUD_ART.gilt.h} height={h} />
							<InkText text={`×${total.mult.toLocaleString('en-US')}`} fontSize={h * 0.5} maxWidth={h * 2.5} fill={VERMILION_DEEP} />
						</Container>
					{/if}
				{/if}
			</Container>
			<Container y={height * 0.255}>
				{#if heads}
					{@const line = headLine(width, height)}
					<Container x={line.beastX} y={line.beast * 0.3}>
						<StruckBeast s={line.beast} />
					</Container>
					{#each { length: bundles } as _, i (i)}
						{@const n = Math.min(5, Math.max(0, strokes - i * 5))}
						<Container {...line.at(i)}>
							{#if n === 5}
								<Sprite key="maHeadcountTally" anchor={0.5} width={line.w} height={line.h} />
							{:else}
								{#each { length: n } as _, j (j)}
									<Sprite key="maHeadcountTick" anchor={0.5} x={line.w * (-0.31 + 0.2 * j)} width={line.h * 0.3} height={line.h * 0.9} />
								{/each}
							{/if}
						</Container>
					{/each}
				{/if}
			</Container>
			<InkCountdown left={settled ? stays - since : null} of={stays} width={width * 0.6} size={Math.max(height * 0.075, 11 / k)} y={height * (heads ? 0.42 : 0.4) + Math.sin(t) * 0.5} />
		{/snippet}
	</PagePanel>
	{#if beat}
		<PressToContinue tone="light" at={fullPage(context.stateLayoutDerived.canvasSizes()).press} showLabel={settled} onpress={() => beat?.skip()} />
	{/if}
{/if}
