<script lang="ts" module>
	export type EmitterEventFeatureCard =
		| { type: 'featureCardShow'; feature: 'reserve' | 'glove'; spins: number; lines: number; reserveStart: number }
		/** resolves on a tap, or after `ms` */
		| { type: 'featureCardWait'; ms: number }
		| { type: 'featureCardHide' };
</script>

<script lang="ts">
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { keyframes } from '../game/animate';
	import { PADDLE_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, GAME_FONT, GAME_FONT_WEIGHT, POSTER_FONT, POSTER_FONT_WEIGHT } from '../game/fonts';
	import { canvasLine, gameText } from '../game/i18nText';
	import { cardShare } from '../game/hostPlacement';
	import { INK } from '../game/palette';
	import { say } from '../game/say';
	import FeaturePanel from './FeaturePanel.svelte';
	import GoldText from './GoldText.svelte';
	import PressToContinue from './PressToContinue.svelte';

	/** What has been won, before it starts: the feature's name, how long it runs, the one thing that is different in it. Everything
	 *  on it arrives on the sheet's own clock `t`, all of it inside the shortest time the card stays up (FEATURE.card). */
	const context = getContext();
	type Card = { feature: 'reserve' | 'glove'; spins: number; lines: number; reserveStart: number };
	let card = $state<Card | null>(null);
	let goOn = $state<(() => void) | null>(null);

	context.eventEmitter.subscribeOnMount({
		featureCardShow: ({ type: _type, ...rest }) => (card = rest),
		featureCardWait: ({ ms }) =>
			new Promise<void>((resolve) => {
				const done = () => {
					clearTimeout(timer);
					goOn = null;
					resolve();
				};
				const timer = setTimeout(done, ms);
				goOn = done;
			}),
		featureCardHide: () => (card = null),
	});

	const sale = $derived(card?.feature === 'glove');
	/** what it is comes from the round; a grand one bought by name opens under the name it was bought by */
	const title = $derived.by(() => {
		if (!card) return '';
		const bought = stateBet.activeBetModeKey.toLowerCase();
		if (bought === 'grandreserve' && card.feature === 'reserve') return say('mode.grandreserve');
		if (bought === 'grandglove' && card.feature === 'glove') return say('mode.grandglove');
		return say(`mode.${card.feature}`);
	});
	const size = $derived(card?.spins ?? 0);
	const label = $derived(canvasLine(gameText('freeSpins')));
	/** the sale has no number of spins: it says what it runs for (totalFs is 0 and is never shown) */
	const goal = $derived(sale ? canvasLine(say('feature.glove.goal', { lines: card!.lines })) : '');
	const line = $derived(card ? canvasLine(say(`feature.${card.feature}.line`)) : '');
	const NUMBERS = [1, 2, 3, 4, 5, 6, 7, 8, 9];
	const PADDLE = { x: PADDLE_ART.cx / PADDLE_ART.w, y: PADDLE_ART.cy / PADDLE_ART.h };
</script>

{#if card}
	<FeaturePanel cue={{ kind: 'trigger', seq: 1 }}>
		{#snippet children({ t })}
			<GoldText variant="ink" text={canvasLine(title)} y={-158} fontSize={70} maxWidth={660} fill={0xc53d22} fontFamily={POSTER_FONT} fontWeight={POSTER_FONT_WEIGHT} />
			<Container>
				{#if sale}
					<!-- what it runs for, and the two paddles that are up from the start, still face down -->
					<Container y={-68} scale={keyframes(t, [[0.5, 0], [0.72, 1.06], [0.9, 1]]) * (1 + 0.02 * Math.sin(t * 3.1))}>
						<GoldText variant="ink" text={goal} fontSize={84} maxWidth={620} fill={INK} fontFamily={DISPLAY_FONT} fontWeight={DISPLAY_FONT_WEIGHT} />
					</Container>
					{#each [0, 1] as i (i)}
						{@const at = 0.9 + i * 0.28}
						{@const turn = keyframes(t, [[at, 0], [at + 0.42, 1]])}
						<Container
							x={(i - 0.5) * 158}
							y={keyframes(t, [[at, 96], [at + 0.3, 32], [at + 0.42, 46]]) + 2 * Math.sin(t * 2.3 + i)}
							rotation={keyframes(t, [[at, 0.6], [at + 0.42, 0]]) + 0.035 * Math.sin(t * 1.9 + i * 1.6)}
							scale={{ x: 0.34 * Math.max(0.06, Math.abs(Math.cos(Math.PI * 2 * turn))), y: 0.34 }}
							alpha={keyframes(t, [[at, 0], [at + 0.08, 1]])}
						>
							<Sprite key="swPaddleBack" anchor={PADDLE} width={PADDLE_ART.w} height={PADDLE_ART.h} />
						</Container>
					{/each}
				{:else}
					<!-- grows in its own place: never over the title -->
					<Container y={-62} scale={keyframes(t, [[0.5, 0], [0.7, 1.12], [0.8, 0.95], [0.92, 1]]) * (1 + 0.025 * Math.sin(t * 3.1))}>
						<GoldText variant="ink" text={size} fontSize={138} maxWidth={400} fill={INK} fontFamily={DISPLAY_FONT} fontWeight={DISPLAY_FONT_WEIGHT} />
					</Container>
					<GoldText variant="ink" text={label} y={22} fontSize={42} maxWidth={620} fill={INK} />
					<!-- the numbers of the reserve board; the ones that are out already are struck through, in red chalk -->
					{#each NUMBERS as n, i (n)}
						{@const at = 0.75 + i * 0.05}
						{@const struck = keyframes(t, [[1.4 + i * 0.35, 0], [1.66 + i * 0.35, 1]])}
						<Container x={(i - 4) * 68} y={88 + keyframes(t, [[at, -46], [at + 0.16, 5], [at + 0.26, 0]]) - (n === card!.reserveStart ? 4 * Math.abs(Math.sin(t * 2.6)) : 0)} alpha={keyframes(t, [[at, 0], [at + 0.1, 1]])}>
							<Sprite key={`swDigit${n}`} anchor={0.5} width={66} height={66} alpha={n < card!.reserveStart ? 1 - 0.55 * struck : 1} />
							<Container scale={{ x: n < card!.reserveStart ? struck : 0, y: 1 }} x={-39}>
								<Sprite key="swReserveStrike" anchor={{ x: 0, y: 0.5 }} width={78} height={22} />
							</Container>
						</Container>
					{/each}
				{/if}
			</Container>
			<Text text={line} anchor={0.5} y={164} style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: 28, fill: INK, align: 'center', wordWrap: true, wordWrapWidth: 660 }} />
		{/snippet}
	</FeaturePanel>
	{#if goOn}
		<PressToContinue tone="light" share={cardShare(context.stateLayoutDerived.canvasSizes())} onpress={() => goOn?.()} />
	{/if}
{/if}
