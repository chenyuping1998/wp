<script lang="ts" module>
	import type { WinLevelData } from '../game/winLevelMap';

	export type EmitterEventFreeSpinOutro =
		| { type: 'freeSpinOutroShow' }
		| { type: 'freeSpinOutroHide' }
		| { type: 'freeSpinOutroCountUp'; amount: number; winLevelData: WinLevelData };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { FadeContainer } from 'components-pixi';
	import { Container } from 'pixi-svelte';
	import { stateBet } from 'state-shared';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';
	import { waitForResolve } from 'utils-shared/wait';
	import { CanvasSizeRectangle } from 'components-layout';

	import { getContext } from '../game/context';
	import { gameText } from '../game/i18nText';
	import { musicClock } from '../game/musicClock';
	import { musicBeatMs } from '../game/stateGame.svelte';
	import { jolt } from '../game/recoil.svelte';
	import { SIGN_LAND_MS } from '../game/meshWin/fsSign';
	import FreeSpinAnimation from './FreeSpinAnimation.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import WinCoins from './WinCoins.svelte';
	import GoldCount from './GoldCount.svelte';
	import GoldText from './GoldText.svelte';

	const context = getContext();

	let show = $state(true);
	let amount = $state(0);
	let winLevelData = $state<WinLevelData>();
	let oncomplete = () => {};
	let now = $state(0), from = $state(0), endAt = $state(Infinity);
	let raf = 0;
	let timers: ReturnType<typeof setTimeout>[] = [];

	// The total counts from the moment the sign hangs to a beat of the music, and THAT is where the fanfare is: the
	// player hears how much it was when the figure stands, not before. The screen then waits for a press.
	const settled = $derived(now >= endAt);
	// it goes up in blows, one on every beat, the last of them the total itself
	let beat = $state(500), blows = $state(1);
	const stroke = $derived(Math.min(blows, Math.floor((now - endAt) / beat + blows + 1e-6)));
	const sinceStroke = $derived(stroke < 0 ? Infinity : now - (endAt - (blows - stroke) * beat));
	const sum = (i: number) => (i < 0 ? 0 : ((i + 1) / (blows + 1)) ** 1.3);
	const shown = $derived(settled ? amount : stroke < 0 ? 0 : amount * (sum(stroke - 1) + (sum(stroke) - sum(stroke - 1)) * (1 - (1 - Math.min(1, sinceStroke / (beat * 0.55))) ** 3)));
	const knock = $derived(amount > 0 && sinceStroke < 900 ? Math.exp(-sinceStroke / 95) * (stroke === blows ? 1.8 : 1) : 0);
	const big = $derived(winLevelData?.type === 'big');
	const at = (moment: number, run: () => void) => { timers.push(setTimeout(run, Math.max(0, moment - performance.now()))); };
	const clear = () => { timers.forEach(clearTimeout); timers = []; };
	const tick = () => { now = performance.now(); raf = requestAnimationFrame(tick); };
	const stop = () => { clear(); cancelAnimationFrame(raf); };
	onDestroy(stop);
	const crown = (moment: number) => {
		if (big) {
			context.eventEmitter.broadcast({ type: 'soundBigWinBlast', at: moment });
			context.eventEmitter.broadcast({ type: 'soundWinTier', tier: winLevelData!.alias, at: moment });
		} else if (amount > 0) context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'countEnd', at: moment });
		jolt(big ? 12 : 5, 0, 1, moment);
	};
	const close = () => context.eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_bigwin_coinloop' });
	const press = () => {
		const t = performance.now();
		if (t >= endAt) { oncomplete(); return; }
		clear();
		context.eventEmitter.broadcast({ type: 'soundWinCut' });
		endAt = t + 60;
		crown(endAt);
		at(endAt, close);
	};

	const title = gameText('totalWin');

	context.eventEmitter.subscribeOnMount({
		freeSpinOutroShow: () => (show = true),
		freeSpinOutroHide: async () => { show = false; stop(); },
		freeSpinOutroCountUp: async (emitterEvent) => {
			amount = emitterEvent.amount;
			winLevelData = emitterEvent.winLevelData;
			stop();
			beat = musicBeatMs() ?? (stateBet.isTurbo ? 300 : 500);
			now = performance.now();
			from = now + SIGN_LAND_MS;
			endAt = musicClock.nextAt(1, from + (amount <= 0 ? 0 : big ? 11.5 : 5.5) * beat);
			if (big) {
				context.eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_bigwin_coinloop', at: from });
				at(endAt - 2.4 * beat, () => context.eventEmitter.broadcast({ type: 'soundWinRiser', at: endAt }));
			}
			blows = amount <= 0 ? 0 : Math.max(1, Math.floor((endAt - from) / beat));
			// a coin for each, climbing in fours; her gun joins in for the last bar of a big one
			for (let i = 0; i < blows; i++) {
				const moment = endAt - (blows - i) * beat, left = blows - i;
				at(moment - 120, () => {
					context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'coinIn', n: i % 4, at: moment });
					if (big && left <= 3) context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'plateShot', at: moment });
				});
				jolt(big && left <= 3 ? 3.5 : 1.4, 0, 1, moment);
			}
			at(endAt - 1.1 * beat, () => crown(endAt));
			at(endAt, close);
			raf = requestAnimationFrame(tick);
			await waitForResolve((resolve) => (oncomplete = resolve));
		},
	});
</script>

<FadeContainer {show}>
	{#if winLevelData}
		<CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={0.5} />

		<!-- behind the board: a coin never covers the total -->
		<WinCoins emit={show && !settled && now >= from} levelAlias={winLevelData?.alias} />

		<FreeSpinAnimation {knock} side={stroke % 2 ? 1 : -1}>
			{#snippet children({ sizes })}
				<GoldText y={-sizes.height * .24} text={title}
					fontSize={sizes.height * .29} maxWidth={sizes.width} maxHeight={sizes.height * .33} fill={0xffe9bf} />
				<Container y={sizes.height * .17} scale={1 + .07 * knock}>
					<GoldCount fontSize={sizes.height * .49}
						text={bookEventAmountToCountUpString(shown, amount)}
						maxWidth={sizes.width} maxHeight={sizes.height * .52} />
				</Container>
			{/snippet}
		</FreeSpinAnimation>

		<PressToContinue
			position="betweenBoardAndBottom"
			onpress={press}
		/>
	{/if}
</FadeContainer>
