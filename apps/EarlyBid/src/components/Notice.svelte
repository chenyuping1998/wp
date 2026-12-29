<script lang="ts" module>
	export type EmitterEventNotice = {
		type: 'noticeShow';
		text: string;
		sub?: string;
		/** good: free spins added, a number leaves · going: one or two lines left · closed: the sale is over */
		kind: 'good' | 'going' | 'closed';
		ms: number;
	};
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import { createBeat, easeIn, overshoot } from '../game/animate';
	import { HUD_ART } from '../game/artMetrics';
	import { BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';
	import { POSTER_FONT, POSTER_FONT_WEIGHT } from '../game/fonts';
	import { canvasLine } from '../game/i18nText';
	import BoardContainer from './BoardContainer.svelte';
	import GoldText from './GoldText.svelte';

	/** A word from the auctioneer across the reels: in, readable, out. The handler waits for the whole of it. */
	const context = getContext();
	const IN_MS = 200;
	const OUT_MS = 150;

	let shown = $state<{ text: string; sub?: string; kind: 'good' | 'going' | 'closed' } | null>(null);
	let size = $state(0);
	let alpha = $state(0);
	let beat = createBeat();
	onDestroy(() => beat.skip());

	context.eventEmitter.subscribeOnMount({
		noticeShow: async ({ text, sub, kind, ms }) => {
			beat.skip();
			beat = createBeat();
			const own = beat;
			shown = { text: canvasLine(text), sub: sub && canvasLine(sub), kind };
			alpha = 1;
			await own.animate(IN_MS, (u) => (size = 0.5 + 0.5 * u), overshoot(1.8));
			await own.hold(Math.max(0, ms - IN_MS - OUT_MS));
			if (own !== beat) return;
			await own.animate(OUT_MS, (u) => (alpha = 1 - u), easeIn);
			shown = null;
		},
	});

	const plate = $derived(shown?.kind === 'good' ? HUD_ART.freeSpins : HUD_ART.title);
	const width = $derived(SYMBOL_SIZE * (shown?.kind === 'good' ? 4.1 : 4.7));
	const height = $derived((width * plate.h) / plate.w);
</script>

{#if shown}
	<BoardContainer>
		<Container x={BOARD_SIZES.width / 2} y={BOARD_SIZES.height * 0.46} scale={size} {alpha}>
			<Sprite key="fxGlow" anchor={0.5} width={width * 1.25} height={height * 1.9} tint={0x2b211c} alpha={0.5} />
			<Sprite key={plate.key} anchor={0.5} {width} {height} />
			<GoldText
				variant="ink"
				text={shown.text}
				y={height * (plate.fieldCy - 0.5) - (shown.sub ? height * 0.1 : 0)}
				fontSize={height * plate.fieldH * 0.62}
				maxWidth={width * plate.fieldW * 0.94}
				fill={shown.kind === 'good' ? 0x1c4236 : 0xd9482b}
				fontFamily={POSTER_FONT}
				fontWeight={POSTER_FONT_WEIGHT}
			/>
		</Container>
	</BoardContainer>
{/if}
