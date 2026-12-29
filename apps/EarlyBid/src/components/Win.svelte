<script lang="ts" module>
	import type { WinLevelData } from '../game/winLevelMap';

	export type EmitterEventWin =
		| { type: 'winShow' }
		| { type: 'winHide' }
		| { type: 'winUpdate'; amount: number; winLevelData: WinLevelData };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';

	import { createBeat, overshoot, type BeatClock } from '../game/animate';
	import type { CastCue, CastWho } from '../game/castActs';
	import { HUD_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, POSTER_FONT, POSTER_FONT_WEIGHT } from '../game/fonts';
	import { canvasLine, gameText } from '../game/i18nText';
	import { hostBelow, hostBeside } from '../game/hostPlacement';
	import { INK } from '../game/palette';
	import { millis, showTier } from '../game/showClock';
	import { BIG_WIN } from '../game/showTiming';
	import { stateGame } from '../game/stateGame.svelte';
	import { countSeconds, levelAt } from '../game/winLevelMap';
	import BigWinFx from './BigWinFx.svelte';
	import GoldText from './GoldText.svelte';
	import Host from './Host.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import WinPieces from './WinPieces.svelte';

	/**
	 * BIG WIN and up. One banner climbs: the title changes in the moment the amount passes 25x, 50x, 100x, 200x the bet, so
	 * title and number always say the same thing. The host stands beside the plates and cheers again at every title. A tap finishes the count, a second one puts the banner away.
	 */
	const context = getContext();
	/** seconds until the backdrop is opaque (BigWinFx, the fade) */
	const COVERED = 0.25;
	const TITLE: Record<string, Parameters<typeof gameText>[0]> = { big: 'winBig', superwin: 'winSuper', mega: 'winMega', epic: 'winEpic', max: 'winMax' };

	let show = $state(false);
	let amount = $state(0);
	let counted = $state(0);
	let top = $state<WinLevelData>();
	let title = $state<WinLevelData>();
	let done = $state(false);
	let beat: BeatClock | null = null;

	let t = $state(0);
	/** when the title now up came in */
	let titleAt = $state(0);
	let raf = 0;
	let hostCue = $state<{ kind: CastCue; seq: number }>({ kind: 'idle', seq: 0 });
	onDestroy(() => cancelAnimationFrame(raf));

	const setTitle = (next: WinLevelData) => {
		if (title?.alias === next.alias) return;
		const before = title;
		title = next;
		titleAt = t;
		titleSound(next, before);
		// up with the wings, and at every other title the blow first
		hostCue = { kind: before && stepOf(next) % 2 === 0 ? 'cheerStrike' : 'cheer', seq: hostCue.seq + 1 };
	};

	const { broadcast } = context.eventEmitter;
	type Step = 1 | 2 | 3 | 4;
	/** BIG is the first of the sounds and level 2 of the maths */
	const stepOf = (data: WinLevelData) => (data.level - 1) as Step;
	/** Each title has its own fanfare and its own bed; the next bed takes over in the same beat. At the cap everything else stops. */
	const titleSound = (next: WinLevelData, before?: WinLevelData) => {
		if (next.alias === 'max') {
			broadcast({ type: 'soundSilence' });
			broadcast({ type: 'soundOnce', name: 'max_win' });
			return;
		}
		if (!before) broadcast({ type: 'soundDuck', db: -80, inS: 0.3 });
		broadcast({ type: 'soundOnce', name: `bigwin_start_${stepOf(next)}` });
		broadcast({ type: 'soundLoop', name: `bigwin_loop_${stepOf(next)}`, fade: 0.12, after: before && `bigwin_loop_${stepOf(before)}` });
	};
	const endSound = (last: WinLevelData) => {
		broadcast({ type: 'soundLoopEnd', name: 'count_loop', fade: 0.06 });
		if (last.alias === 'max') return;
		broadcast({ type: 'soundLoopEnd', name: `bigwin_loop_${stepOf(last)}`, fade: 0.12 });
		broadcast({ type: 'soundOnce', name: stepOf(last) >= 4 ? 'bigwin_end_top' : 'bigwin_end' });
	};

	context.eventEmitter.subscribeOnMount({
		winShow: () => {
			counted = 0;
			done = false;
			title = undefined;
			t = 0;
			titleAt = 0;
			show = true;
			stateGame.winCelebrationShow = true;
			const start = performance.now();
			cancelAnimationFrame(raf);
			raf = requestAnimationFrame(function tick(now) {
				t = Math.max(0, now - start) / 1000;
				if (t > COVERED && !stateGame.winCovers) stateGame.winCovers = true;
				raf = requestAnimationFrame(tick);
			});
		},
		winHide: () => {
			show = false;
			stateGame.winCelebrationShow = false;
			stateGame.winCovers = false;
			cancelAnimationFrame(raf);
		},
		winUpdate: async ({ amount: target, winLevelData }) => {
			amount = target;
			top = winLevelData;
			setTitle(levelAt(0, winLevelData));
			beat = createBeat();
			// slow at first, so BIG WIN has its moment before the next title comes
			const span = countSeconds(winLevelData, showTier()) * 1000;
			await beat.animate(span, (u) => {
				counted = Math.round(target * u);
				setTitle(levelAt(counted, winLevelData));
			}, (u) => u ** 1.6);
			counted = target;
			setTitle(winLevelData);
			done = true;
			hostCue = { kind: 'cheerEnd', seq: hostCue.seq + 1 };
			endSound(winLevelData);
			beat = createBeat();
			await beat.hold(millis(BIG_WIN.hold) + 600);
			beat = null;
			broadcast({ type: 'soundRelease', seconds: 0.8 });
		},
	});

	const text = $derived.by(() => {
		const canvas = context.stateLayoutDerived.canvasSizes();
		const tall = canvas.height > canvas.width;
		const host = tall ? hostBelow(who, canvas) : hostBeside(who, canvas);
		// what the host leaves for the words
		const free = tall ? canvas.width : 'left' in host ? host.left : canvas.width;
		const width = Math.min(free * 0.95, canvas.height * (tall ? 0.62 : 1.25), 1150);
		const titleH = (width * HUD_ART.title.h) / HUD_ART.title.w;
		const amountW = width * 0.78;
		const amountH = (amountW * HUD_ART.number.h) / HUD_ART.number.w;
		return { host, x: free / 2, y: canvas.height * (tall ? 0.33 : 0.48), width, titleH, amountW, amountH, titleY: -amountH * 0.52, amountY: titleH * 0.5 };
	});
	const who = $derived<CastWho>(stateGame.scene === 'mg' ? 'auctioneer' : 'swan');
	/** the host comes up from below once the painting stands: faded in, one would see the painting through the figure */
	const up = $derived((1 - Math.min(1, Math.max(0, t - 0.16) / 0.42)) ** 3);
	const since = $derived(t - titleAt);
	const slam = overshoot(2);
	const titleScale = $derived(since < 0.4 ? 1.35 - 0.35 * slam(Math.max(0, since) / 0.4) : 1 + 0.018 * Math.sin(t * 3.2));
	const shake = $derived(since < 0.45 ? { x: Math.sin(since * 90) * 9 * (1 - since / 0.45) ** 2, y: Math.cos(since * 73) * 9 * (1 - since / 0.45) ** 2 } : { x: 0, y: 0 });
</script>

<FadeContainer {show} duration={180}>
	{#if title && top}
		<BigWinFx alias={title.alias} {t} {since} />
		<WinPieces count={14 + title.level * 9} on={!done} />
		<!-- behind the plates and in front of what falls -->
		<Container y={up * context.stateLayoutDerived.canvasSizes().height}><Host {who} stand={text.host} cue={hostCue} /></Container>
		<Container x={text.x + shake.x} y={text.y + shake.y}>
			<Container y={text.titleY} scale={titleScale}>
				<Sprite key={HUD_ART.title.key} anchor={0.5} width={text.width} height={text.titleH} />
				<GoldText
					variant="ink"
					y={text.titleH * (HUD_ART.title.fieldCy - 0.5)}
					text={canvasLine(gameText(TITLE[title.alias] ?? 'winBig'))}
					fontSize={text.titleH * 0.34}
					maxWidth={text.width * HUD_ART.title.fieldW * 0.94}
					fill={0xc53d22}
					fontFamily={POSTER_FONT}
					fontWeight={POSTER_FONT_WEIGHT}
				/>
			</Container>
			<Container y={text.amountY} scale={done ? 1.04 + 0.03 * Math.sin(t * 5) : 1}>
				<Sprite key={done ? 'swNumberPlateLit' : HUD_ART.number.key} anchor={0.5} width={text.amountW} height={text.amountH} />
				<GoldText
					variant="ink"
					text={bookEventAmountToCountUpString(counted, amount)}
					fontSize={text.amountH * 0.5}
					maxWidth={text.amountW * HUD_ART.number.fieldW * 0.94}
					fill={INK}
					fontFamily={DISPLAY_FONT}
					fontWeight={DISPLAY_FONT_WEIGHT}
				/>
			</Container>
		</Container>
		<PressToContinue showLabel={false} onpress={() => beat?.skip()} />
	{/if}
</FadeContainer>
