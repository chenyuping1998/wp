<script lang="ts" module>
	import type { WinLevelData } from '../game/winLevelMap';

	export type EmitterEventWin =
		| { type: 'winShow' }
		| { type: 'winHide' }
		| { type: 'winUpdate'; amount: number; winLevelData: WinLevelData; again?: boolean };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';

	import { createBeat, type BeatClock } from '../game/animate';
	import type { CastCue } from '../game/castActs';
	import { HUD_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { HEADING_FONT_WEIGHT, headingFont } from '../game/fonts';
	import { canvasLine, gameText } from '../game/i18nText';
	import { fullPage } from '../game/fullPage';
	import { VERMILION_DEEP } from '../game/palette';
	import { showTier } from '../game/showClock';
	import { BANNER_COVERS } from '../game/showTiming';
	import { stateGame } from '../game/stateGame.svelte';
	import { countAt, countSeconds, holdSeconds, levelAt } from '../game/winLevelMap';
	import { titleAt as landingOf, titlePlates } from '../game/winTitle';
	import Figure from './Figure.svelte';
	import InkText from './InkText.svelte';
	import LeafBurst from './LeafBurst.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import WinBackdrop from './WinBackdrop.svelte';
	import WinCrowd from './WinCrowd.svelte';
	import WinPieces from './WinPieces.svelte';

	/**
	 * BIG WIN and up. One banner climbs: the title changes in the moment the amount passes 25x, 50x, 100x, 200x the bet, so
	 * title and number always say the same thing. The lead of the page stands beside them. A tap finishes the count, a second
	 * one puts the banner away.
	 */
	const context = getContext();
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
	let leadCue = $state<{ kind: CastCue; seq: number }>({ kind: 'idle', seq: 0 });
	onDestroy(() => cancelAnimationFrame(raf));

	const setTitle = (next: WinLevelData) => {
		if (title?.alias === next.alias) return;
		const before = title;
		title = next;
		titleAt = t;
		titleSound(next, before);
		leadCue = { kind: 'cheer', seq: leadCue.seq + 1 };
	};

	const { broadcast } = context.eventEmitter;
	type Step = 1 | 2 | 3 | 4;
	/** BIG is the first of the sounds and level 2 of the maths */
	const stepOf = (data: WinLevelData) => (data.level - 1) as Step;
	/** Each title has its own fanfare and its own bed; the next bed takes over in the same beat. At the cap everything else stops. */
	const titleSound = (next: WinLevelData, before?: WinLevelData) => broadcast({ type: 'soundTitle', step: next.alias === 'max' ? 'max' : stepOf(next), before: before && stepOf(before) });
	const endSound = (last: WinLevelData) => {
		broadcast({ type: 'soundLoopEnd', name: 'count_loop', fade: 0.06 });
		if (last.alias === 'max') return;
		broadcast({ type: 'soundTitleOver' });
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
				if (t > BANNER_COVERS && !stateGame.winCovers) stateGame.winCovers = true;
				raf = requestAnimationFrame(tick);
			});
		},
		winHide: () => {
			show = false;
			stateGame.winCelebrationShow = false;
			stateGame.winCovers = false;
			cancelAnimationFrame(raf);
		},
		winUpdate: async ({ amount: target, winLevelData, again }) => {
			amount = target;
			top = winLevelData;
			setTitle(levelAt(0, winLevelData));
			beat = createBeat();
			const column = again ? 2 : showTier();
			const span = countSeconds(winLevelData, column);
			await beat.animate(span * 1000, (u) => {
				counted = u < 1 ? countAt(u * span, target, winLevelData, column) : target;
				setTitle(levelAt(counted, winLevelData));
			});
			counted = target;
			setTitle(winLevelData);
			done = true;
			endSound(winLevelData);
			beat = createBeat();
			await beat.hold(holdSeconds(winLevelData, column) * 1000);
			beat = null;
			broadcast({ type: 'soundTitleOver' });
			broadcast({ type: 'soundRelease', seconds: 0.8 });
		},
	});

	const place = $derived(fullPage(context.stateLayoutDerived.canvasSizes()));
	const text = $derived(titlePlates(place, HUD_ART.title, HUD_ART.headcount));
	const up = $derived((1 - Math.min(1, Math.max(0, t - 0.16) / 0.42)) ** 3);
	const since = $derived(t - titleAt);
	/** 1 to 5: every title lands harder than the one before it */
	const power = $derived((title?.level ?? 2) - 1);
	const landing = $derived(landingOf(text, context.stateLayoutDerived.canvasSizes(), { since, power, t }));
</script>

<FadeContainer {show} duration={180}>
	{#if title && top}
		<WinBackdrop alias={title.alias} {t} {since} />
		<WinPieces count={10 + power * 10} on={!done} gilt={stateGame.scene === 'gilt'} />
		<Container x={place.lead.x} y={place.lead.y + up * place.lead.height}>
			<Figure who={stateGame.scene === 'mg' ? 'knight' : 'scribe'} height={place.lead.height} cue={leadCue} />
		</Container>
		<WinCrowd level={title.level} {t} {place} />
		<Container x={text.x + landing.shake.x} y={text.y + landing.shake.y}>
			<Container y={text.titleY}>
				<LeafBurst since={since} seconds={0.9} count={8 * power} reach={{ x: text.width * (0.5 + 0.05 * power), y: text.titleH * (0.7 + 0.12 * power) }} size={text.titleH * 0.3} leaves={stateGame.scene !== 'gilt'} />
			</Container>
			<Container x={landing.x} y={text.titleY + landing.y} scale={landing.scale}>
				<Sprite key={HUD_ART.title.key} anchor={0.5} width={text.width} height={text.titleH} />
				<InkText
					y={text.titleH * (HUD_ART.title.fieldCy - 0.5)}
					text={canvasLine(gameText(TITLE[title.alias] ?? 'winBig'))}
					fontSize={text.titleH * HUD_ART.title.fieldH * 0.76}
					maxWidth={text.width * HUD_ART.title.fieldW * 0.94}
					fill={VERMILION_DEEP}
					fontFamily={headingFont(gameText(TITLE[title.alias] ?? 'winBig'))}
					fontWeight={HEADING_FONT_WEIGHT}
				/>
			</Container>
			<Container y={text.amountY} scale={done ? 1.04 + 0.03 * Math.sin(t * 5) : 1}>
				<Sprite key={done ? 'maHeadcountPlateLit' : 'maHeadcountPlate'} anchor={0.5} width={text.amountW} height={text.amountH} />
				<InkText text={bookEventAmountToCountUpString(counted, amount)} fontSize={text.amountH * HUD_ART.headcount.fieldH * 0.84} maxWidth={text.amountW * HUD_ART.headcount.fieldW * 0.94} />
			</Container>
		</Container>
		<PressToContinue showLabel={false} onpress={() => beat?.skip()} />
	{/if}
</FadeContainer>
