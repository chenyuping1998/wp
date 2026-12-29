<script lang="ts" module>
	import type { FeatureKey } from '../game/typesBookEvent';
	import type { WinLevelData } from '../game/winLevelMap';

	export type EmitterEventFeatureTotal =
		| { type: 'featureTotalShow'; feature: FeatureKey }
		/** counts up, stays readable, resolves on a tap or by itself */
		| {
				type: 'featureTotalCount';
				/** all that the round has won, as the bar has it */
				amount: number;
				/** what the feature alone has won: how the card goes about it is read from this */
				won: number;
				/** so much of it has been counted out before the player's eyes: the count goes on from there */
				from: number;
				/** what the count takes its time from; null: the amount has had its banner, it is only written down */
				winLevelData: WinLevelData | null;
				/** `won` is at least what the round has cost. A smaller one is told, not celebrated */
				covers: boolean;
				/** the spin it ended on, and how many there were to be */
				spins: number;
				of: number;
		  }
		| { type: 'featureTotalHide' };
</script>

<script lang="ts">
	import { Container } from 'pixi-svelte';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';

	import { createBeat, overshoot, type BeatClock } from '../game/animate';
	import { HUD_ART } from '../game/artMetrics';
	import type { CastCue } from '../game/castActs';
	import { getContext } from '../game/context';
	import { HEADING_FONT_WEIGHT, headingFont } from '../game/fonts';
	import { besideBoard, fullPage } from '../game/fullPage';
	import { canvasLine } from '../game/i18nText';
	import { ACTION_DEEP } from '../game/palette';
	import { say } from '../game/say';
	import { millis, seconds, showTier } from '../game/showClock';
	import { FEATURE } from '../game/showTiming';
	import { countSeconds } from '../game/winLevelMap';
	import InkCountdown from './InkCountdown.svelte';
	import InkText from './InkText.svelte';
	import PagePanel from './PagePanel.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import WinPieces from './WinPieces.svelte';

	/**
	 * What the round has come to when a feature closes: the amount the bar shows in WIN, and a replay as its total, so it has
	 * what the spin that opened the feature had won in it. Under it the spins the feature took.
	 */
	const context = getContext();
	type Total = Extract<EmitterEventFeatureTotal, { type: 'featureTotalCount' }>;

	let show = $state(false);
	/** the feature that has ended */
	let closed = $state<FeatureKey>('hold');
	let total = $state<Total | null>(null);
	/** 0 to 1 */
	let counted = $state(0);
	let beat: BeatClock | null = $state(null);
	let settledAt = $state(0);
	let now = $state(0);
	let cue = $state<{ kind: CastCue; seq: number }>({ kind: 'idle', seq: 0 });
	const tell = (kind: CastCue) => (cue = { kind, seq: cue.seq + 1 });

	const level = $derived((total?.covers && total.winLevelData?.level) || 1);
	const amount = $derived(total?.amount ?? 0);
	const shown = $derived(Math.round((total?.from ?? 0) + (amount - (total?.from ?? 0)) * counted));
	const settled = $derived(settledAt > 0);
	const stays = $derived(FEATURE.totalHold[showTier()]);

	context.eventEmitter.subscribeOnMount({
		featureTotalShow: ({ feature }) => {
			closed = feature;
			total = null;
			counted = 0;
			settledAt = 0;
			// she comes in with the card: not with what the last one ended on
			tell('idle');
			show = true;
		},
		featureTotalCount: async (what) => {
			total = what;
			const big = level > 1;
			// she looks up while it is counted: `join` goes on from there. The same whatever it comes to
			if (big) tell('cheer');
			else if (what.won > 0) tell('lean');
			// the first tap ends the count, the second one the card
			beat = createBeat();
			const time = amount <= 0 ? 0.3 : what.from > 0 ? seconds(FEATURE.totalTop) : big && what.winLevelData ? countSeconds(what.winLevelData, showTier()) : FEATURE.totalCount[showTier()];
			await beat.animate(time * 1000, (u) => (counted = u), (u) => 1 - (1 - u) ** 2);
			counted = 1;
			settledAt = performance.now();
			if (big) tell('cheerEnd');
			else if (what.won <= 0) tell('dud');
			else tell(what.covers ? 'join' : 'settle');
			context.eventEmitter.broadcast({ type: 'soundLoopEnd', name: 'count_loop', fade: 0.06 });
			const end = amount <= 0 ? null : level > 4 ? 'bigwin_end_top' : big ? 'bigwin_end' : 'count_end';
			if (end) context.eventEmitter.broadcast({ type: 'soundOnce', name: end });
			// the music of the page that comes next, softly; whoever takes the card away brings it up (handlers/features.ts)
			context.eventEmitter.broadcast({ type: 'soundMusicUnder', end, name: 'bgm_base' });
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
</script>

{#if show}
	<PagePanel art={HUD_ART.outro} head={canvasLine(say(`feature.${closed}.end`))} {cue}>
		{#snippet behind()}
			<!-- once the amount is known: pieces that were told to stay away do not come any more -->
			<Container>
				{#if total?.covers}
					<WinPieces count={12 + level * 8} past={besideBoard(context.stateLayoutDerived.canvasSizes(), context.stateGameDerived.page().frame.x)} />
				{/if}
			</Container>
		{/snippet}
		{#snippet children({ t, width, height, k })}
			{@const small = height * 0.12 * k < 11}
			<InkText text={canvasLine(say('ui.totalWin'))} y={-height * 0.37} fontSize={height * 0.15} maxWidth={width * 0.8} fill={ACTION_DEEP} edgeWidth={0} fontFamily={headingFont(say('ui.totalWin'))} fontWeight={HEADING_FONT_WEIGHT} />
			<Container y={-height * 0.09} scale={amountScale}>
				<InkText text={bookEventAmountToCountUpString(shown, amount)} fontSize={height * 0.3} maxWidth={width * 0.88} edgeWidth={0} rolls />
			</Container>
			<Container y={height * 0.2}>
				{#if total}
					<InkText text={canvasLine(total.spins === 1 ? `${say('ui.spin')} 1 / ${total.of}` : say('ui.inSpins', { n: total.spins }))} fontSize={Math.max(height * (small ? 0.13 : 0.085), 12 / k)} maxWidth={width * 0.8} edgeWidth={0} />
				{/if}
			</Container>
			<InkCountdown left={settled ? stays - since : null} of={stays} width={width * 0.6} size={Math.max(height * 0.075, 12 / k)} y={height * 0.4 + Math.sin(t) * 0.5} />
		{/snippet}
	</PagePanel>
	{#if beat}
		<PressToContinue at={fullPage(context.stateLayoutDerived.canvasSizes()).press} showLabel={settled} onpress={() => beat?.skip()} />
	{/if}
{/if}
