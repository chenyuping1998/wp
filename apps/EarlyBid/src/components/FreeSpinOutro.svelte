<script lang="ts" module>
	import type { WinLevelData } from '../game/winLevelMap';

	export type EmitterEventFeatureTotal =
		| { type: 'featureTotalShow' }
		/** counts up, stays readable, resolves on a tap or by itself */
		| { type: 'featureTotalCount'; amount: number; winLevelData: WinLevelData; feature: 'reserve' | 'glove'; spins: number; lines: number }
		| { type: 'featureTotalHide' };
</script>

<script lang="ts">
	import { Container } from 'pixi-svelte';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';

	import { createBeat, type BeatClock } from '../game/animate';
	import type { CastCue } from '../game/castActs';
	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, POSTER_FONT, POSTER_FONT_WEIGHT } from '../game/fonts';
	import { canvasLine, gameText } from '../game/i18nText';
	import { cardShare } from '../game/hostPlacement';
	import { INK } from '../game/palette';
	import { say } from '../game/say';
	import { showTier } from '../game/showClock';
	import { countSeconds } from '../game/winLevelMap';
	import FeaturePanel from './FeaturePanel.svelte';
	import GoldText from './GoldText.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import WinPieces from './WinPieces.svelte';

	/** What the feature paid. The amount is freeSpinEnd's: the feature alone, without what the first spin had won. */
	const context = getContext();
	const HOLD_MS = 3200;
	const SMALL_SECONDS = 1.1;

	let show = $state(false);
	let amount = $state(0);
	let counted = $state(0);
	let subline = $state('');
	let level = $state(1);
	let beat: BeatClock | null = $state(null);
	let settled = $state(false);
	/** the swan: wings up for as long as a big one counts, else the blow when it is done */
	let cue = $state<{ kind: CastCue; seq: number }>({ kind: 'idle', seq: 0 });
	const tell = (kind: CastCue) => (cue = { kind, seq: cue.seq + 1 });

	const press = () => beat?.skip();

	context.eventEmitter.subscribeOnMount({
		featureTotalShow: () => {
			counted = 0;
			amount = 0;
			subline = '';
			settled = false;
			show = true;
		},
		featureTotalCount: async (total) => {
			amount = total.amount;
			level = total.winLevelData.level;
			if (level > 1) tell('cheer');
			subline = canvasLine(total.feature === 'glove' ? `${total.lines} ${say('ui.winningLines')}` : gameText('inFreeSpins', { n: total.spins }));
			// the first tap ends the count, the second one the card
			beat = createBeat();
			const seconds = amount <= 0 ? 0.3 : level > 1 ? countSeconds(total.winLevelData, showTier()) : SMALL_SECONDS;
			await beat.animate(seconds * 1000, (u) => (counted = Math.round(amount * u)), (u) => 1 - (1 - u) ** 2);
			counted = amount;
			settled = true;
			tell(amount <= 0 ? 'dud' : level > 1 ? 'cheerEnd' : 'gavel');
			context.eventEmitter.broadcast({ type: 'soundLoopEnd', name: 'count_loop', fade: 0.06 });
			if (amount > 0) context.eventEmitter.broadcast({ type: 'soundOnce', name: level > 4 ? 'bigwin_end_top' : level > 1 ? 'bigwin_end' : 'count_end' });
			beat = createBeat();
			await beat.hold(HOLD_MS);
			beat = null;
		},
		featureTotalHide: () => (show = false),
	});
</script>

{#if show}
	<FeaturePanel {cue}>
		{#snippet behind()}
			<WinPieces count={12 + level * 8} on={amount > 0} />
		{/snippet}
		{#snippet children({ t })}
			<GoldText variant="ink" text={canvasLine(say('ui.totalWin'))} y={-160} fontSize={78} maxWidth={640} fill={0xc53d22} fontFamily={POSTER_FONT} fontWeight={POSTER_FONT_WEIGHT} />
			<Container y={6} scale={settled ? 1.03 + 0.035 * Math.sin(t * 3.4) : 0.96}>
				<GoldText variant="ink" text={bookEventAmountToCountUpString(counted, amount)} fontSize={126} maxWidth={680} fill={INK} fontFamily={DISPLAY_FONT} fontWeight={DISPLAY_FONT_WEIGHT} />
			</Container>
			{#if subline}
				<GoldText variant="ink" text={subline} y={140} fontSize={36} maxWidth={620} fill={INK} />
			{/if}
		{/snippet}
	</FeaturePanel>
	{#if beat}
		<PressToContinue tone="light" share={cardShare(context.stateLayoutDerived.canvasSizes())} showLabel={settled} onpress={press} />
	{/if}
{/if}
