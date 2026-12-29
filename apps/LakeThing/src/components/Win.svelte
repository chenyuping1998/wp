<script lang="ts" module>
	import type { WinLevelData } from '../game/winLevelMap';

	export type EmitterEventWin =
		| { type: 'winShow' }
		| { type: 'winHide' }
		| { type: 'winUpdate'; amount: number; winLevelData: WinLevelData; again?: boolean; /** it has been counted out on the wall already: it is only shown */ counted?: boolean };
</script>

<script lang="ts">
	import { onDestroy, untrack } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { Container, Sprite } from 'pixi-svelte';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';

	import { createBeat, easeIn, easeOut, type BeatClock } from '../game/animate';
	import type { CastCue } from '../game/castActs';
	import { SHEET_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { emsOf } from '../game/fitText';
	import { HEADING_FONT_WEIGHT, headingFont } from '../game/fonts';
	import { canvasLine, gameText } from '../game/i18nText';
	import { fullPage } from '../game/fullPage';
	import { createPagesSound } from '../game/pagesStop';
	import { SHEET } from '../game/palette';
	import { showTier } from '../game/showClock';
	import { BANNER_COVERS, BIG_WIN, FLAT, FOLD_ALL } from '../game/showTiming';
	import { stateGame } from '../game/stateGame.svelte';
	import { countAt, countSeconds, holdSeconds, levelAt, winLevelMap } from '../game/winLevelMap';
	import { amountAt, amountSize, titleAt as landingOf, titlePlates, widestOf } from '../game/winTitle';
	import Figure from './Figure.svelte';
	import InkText from './InkText.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import WinPieces from './WinPieces.svelte';
	import WinSheet from './WinSheet.svelte';

	/**
	 * BIG WIN and up. One banner climbs: the title changes in the moment the amount passes 25x, 50x, 100x, 200x the bet, so
	 * title and number always say the same thing, and the sheet of instructions behind them is folded over with it (WinSheet), on the
	 * same clock. The lead of the page stands beside it. A tap finishes the count and all the folds that are left, together; a second
	 * one puts the banner away.
	 *
	 * An amount that has been counted out on the wall is not counted twice: it is there from the start, a fold for every title.
	 *
	 * Both are printed on the sheet: no plate, no edge. The banner is built with the page and only shown when its turn comes.
	 */
	const context = getContext();
	const TITLE: Record<string, Parameters<typeof gameText>[0]> = { big: 'winBig', superwin: 'winSuper', mega: 'winMega', epic: 'winEpic', max: 'winMax' };

	let show = $state(false);
	let amount = $state(0);
	let counted = $state(0);
	let top = $state<WinLevelData>(winLevelMap[2]);
	/** null: none has come in yet */
	let current = $state<WinLevelData | null>(null);
	const title = $derived(current ?? winLevelMap[2]);
	let done = $state(false);
	/** seconds a fold of the sheet takes now; and whether all that are left go together */
	let fold = $state<number>(BIG_WIN.fold[0]);
	let together = $state(false);
	/** the cap: how many pages have gone by, faster and faster until the last one */
	let pages = $state(0);
	const PAGES = 9;
	/** folds of the table that MEGA WIN has: they go on whatever title comes after it */
	let laid = $state(0);
	/** the whole page comes down over the table and goes up again, all of it paper: 0 = it covers the screen, 1 = it is above it */
	const away = new Tween(1, { duration: 200 });
	$effect(() => void away.set(show ? 0 : 1, { easing: show ? easeOut : easeIn }));
	const leaves = $derived(!show && away.current < 1);
	$effect(() => void (stateGame.leadOnPage = leaves));
	/** he steps off the page into the place of the one at the wall, and does what that one is told on the way: they are the same man when it is over */
	let told = 0;
	$effect(() => {
		const { kind, seq } = stateGame.castReaction;
		if (!leaves || !home || seq === told) return;
		told = seq;
		untrack(() => (leadCue = { kind, seq: leadCue.seq + 1 }));
	});
	let beat: BeatClock | null = null;

	let t = $state(0);
	/** when the title now up came in */
	let titleAt = $state(0);
	let raf = 0;
	let leadCue = $state<{ kind: CastCue; seq: number }>({ kind: 'idle', seq: 0 });
	onDestroy(() => cancelAnimationFrame(raf));

	const setTitle = (next: WinLevelData) => {
		if (current?.alias === next.alias) return;
		const before = current ?? undefined;
		current = next;
		titleAt = t;
		if (next.alias !== 'max') titleSound(next, before);
		leadCue = { kind: 'cheer', seq: leadCue.seq + 1 };
	};

	const { broadcast } = context.eventEmitter;
	type Step = 1 | 2 | 3 | 4;
	/** BIG is the first of the sounds and level 2 of the maths */
	const stepOf = (data: WinLevelData) => (data.level - 1) as Step;
	/** Each title has its own fanfare and its own bed; the next bed takes over in the same beat. */
	const titleSound = (next: WinLevelData, before?: WinLevelData) => broadcast({ type: 'soundTitle', step: stepOf(next), before: before && stepOf(before) });
	/** At the cap everything else stops, a little before it: the pages are heard as they run out, and stop with the amount */
	const pagesSound = createPagesSound((skip) => broadcast({ type: 'soundTitle', step: 'max', skip }), () => performance.now() / 1000);
	const endSound = (last: WinLevelData) => {
		broadcast({ type: 'soundLoopEnd', name: 'count_loop', fade: 0.06 });
		if (last.alias === 'max') return void broadcast({ type: 'soundMusicUnder', end: 'max_win' });
		broadcast({ type: 'soundTitleOver' });
		broadcast({ type: 'soundLoopEnd', name: `bigwin_loop_${stepOf(last)}`, fade: 0.12 });
		const end = stepOf(last) >= 4 ? 'bigwin_end_top' : 'bigwin_end';
		broadcast({ type: 'soundOnce', name: end });
		broadcast({ type: 'soundMusicUnder', end });
	};

	context.eventEmitter.subscribeOnMount({
		winShow: () => {
			counted = 0;
			done = false;
			current = null;
			together = false;
			pagesSound.reset();
			pages = 0;
			laid = 0;
			t = 0;
			titleAt = 0;
			show = true;
			stateGame.winCelebrationShow = true;
			const start = performance.now();
			cancelAnimationFrame(raf);
			raf = requestAnimationFrame(function tick(now) {
				const before = t;
				t = Math.max(0, now - start) / 1000;
				// a tap: the rest of them in the time of one
				if (laid > 0 || current?.alias === 'mega') laid += ((t - before) / fold) * (together ? 4 : 1);
				if (t > BANNER_COVERS && !stateGame.winCovers) stateGame.winCovers = true;
				raf = requestAnimationFrame(tick);
			});
		},
		winHide: () => {
			show = false;
			told = stateGame.castReaction.seq;
			// his arms are down for certain once nobody can see it, or he would stand there with them up as the next banner comes
			setTimeout(() => !show && (leadCue = { kind: 'idle', seq: leadCue.seq + 1 }), 250);
			stateGame.winCelebrationShow = false;
			stateGame.winCovers = false;
			cancelAnimationFrame(raf);
		},
		winUpdate: async ({ amount: target, winLevelData, again, counted: known = false }) => {
			amount = target;
			top = winLevelData;
			const column = again ? 2 : showTier();
			const cap = winLevelData.alias === 'max';
			fold = BIG_WIN.fold[column];
			if (known) counted = target;
			setTitle(levelAt(0, winLevelData));
			const count = createBeat();
			beat = count;
			const { steps } = winLevelData;
			const span = known ? fold * steps : countSeconds(winLevelData, column);
			/** ... the last title before the cap has come in, a share of it all */
			const last = known ? (steps - 1) / steps : 1 - BIG_WIN.upgrade[column] / span;
			await count.animate(span * 1000, (u) => {
				if (count.skipping) return;
				if (known) setTitle(winLevelMap[Math.min(winLevelData.level, 2 + Math.floor(u * steps)) as WinLevelData['level']]);
				else {
					counted = u < 1 ? countAt(u * span, target, winLevelData, column) : target;
					setTitle(levelAt(counted, winLevelData));
				}
				if (!cap) return;
				pagesSound.runOut((1 - u) * span);
				pages = PAGES * Math.max(0, (u - last) / (1 - last)) ** 2.4;
			});
			if (count.skipping) {
				// all that is left at once, the amount with the folds: never one that has come to its end over a sheet that has not
				// over an endless sheet there is nothing left to fold
				together = !(cap && current?.alias === 'epic');
				fold = FOLD_ALL;
				const [from, turned] = [counted, pages];
				if (cap) pagesSound.runOut(FOLD_ALL);
				setTitle(winLevelData);
				const rush = createBeat();
				beat = rush;
				await rush.animate(
					FOLD_ALL * 1000,
					(u) => {
						counted = Math.round(from + (target - from) * u);
						if (cap) pages = turned + (PAGES - turned) * u;
					},
					easeOut,
				);
			}
			if (cap) pages = PAGES;
			counted = target;
			setTitle(winLevelData);
			done = true;
			endSound(winLevelData);
			beat = createBeat();
			await beat.hold(holdSeconds(winLevelData, column) * 1000);
			beat = null;
			broadcast({ type: 'soundTitleOver' });
			broadcast({ type: 'soundRelease', seconds: 2.4 });
		},
	});

	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const place = $derived(fullPage(canvas));
	/** how deep the page's front edge is with the shadow it throws, px */
	const shadow = $derived(canvas.height * SHEET_ART.edge.wide);
	/** where the lead stands beside the wall; none upright: there he is behind the low wall, and the one of the page goes with it */
	const table = $derived(context.stateGameDerived.page());
	const home = $derived(table.behind ? null : table.lead);
	const text = $derived(titlePlates(place));
	/** set at its full size and drawn smaller: the figures are painted once, for every amount. A very long one has a set of its own, half as large */
	const longest = $derived(emsOf(widestOf(bookEventAmountToCountUpString(amount, amount))));
	const letters = $derived(amountSize(text, longest));
	const setAt = $derived(letters < text.amountH / 2 ? text.amountH / 2 : text.amountH);
	const up = $derived((1 - Math.min(1, Math.max(0, t - 0.16) / 0.42)) ** 3);
	/**
	 * The lead of the page comes up from the foot of the screen, not of the page that is still on its way down. As the page goes up he rides on it
	 * to the floor he stands on beside the wall, and steps off there: one man, not one that leaves and another one under him.
	 */
	const lead = $derived.by(() => {
		const { x, height } = place.lead;
		const y = place.lead.y + up * height;
		const gone = away.current * (canvas.height + shadow);
		if (show) return { x, y: y + gone, scale: 1 };
		if (!home) return { x, y, scale: 1 };
		const floor = home.y + home.height;
		const there = Math.min(1, y > floor ? gone / (y - floor) : away.current * 4);
		return { x: x + (home.foot - x) * there, y: y + (floor - y) * there + gone, scale: 1 + (home.height / height - 1) * there };
	});
	const since = $derived(t - titleAt);
	/** 1 to 5: every title lands harder than the one before it */
	const power = $derived(title.level - 1);
	/** from EPIC WIN on the page is paper from edge to edge */
	const endless = $derived(power >= 4);
	const landing = $derived(landingOf(text, context.stateLayoutDerived.canvasSizes(), { since, power, t, lands: fold * FLAT }));
	const sum = $derived(amountAt(text, { t, done, shake: landing.shake }));
</script>

<Container y={-away.current * (canvas.height + shadow)} visible={away.current < 1}>
	<WinSheet place={text} alias={title.alias} {t} {since} {fold} {together} {pages} {laid}>
		{#snippet behind()}
			{#if away.current < 1}
				<WinPieces count={10 + power * 10} on={!done && !endless} />
			{/if}
		{/snippet}
		{#snippet before()}
			{#if away.current < 1}
				<WinPieces count={place.tall ? 16 : 14} on={endless} beside={place.tall ? { under: text.paper.y + text.paper.height } : { x: text.paper.x }} />
			{/if}
		{/snippet}
	</WinSheet>
	<!-- the foot of the page while it moves -->
	<Sprite key="lkWin_edge" anchor={{ x: SHEET_ART.edge.at / SHEET_ART.edge.wide, y: 0.5 }} x={canvas.width / 2} y={canvas.height} width={shadow} height={canvas.width * 1.02} rotation={Math.PI / 2} visible={away.current > 0} />
	<Container x={lead.x} y={lead.y} scale={lead.scale}>
		<Figure who={stateGame.scene === 'mg' ? 'host' : 'neighbour'} height={place.lead.height} cue={leadCue} asleep={!show && away.current === 1} />
	</Container>
	<Container x={text.x} y={text.y}>
		<Container x={landing.shake.x + landing.x} y={landing.shake.y + text.titleY + landing.y} scale={landing.scale}>
			<InkText
				text={canvasLine(gameText(TITLE[title.alias] ?? 'winBig'))}
				fontSize={text.titleH}
				maxWidth={text.width}
				fill={SHEET.title}
				edgeWidth={0}
				fontFamily={headingFont(gameText(TITLE[title.alias] ?? 'winBig'))}
				fontWeight={HEADING_FONT_WEIGHT}
			/>
		</Container>
		<Container x={sum.x} y={sum.y} scale={(sum.scale * letters) / setAt}>
			<InkText text={bookEventAmountToCountUpString(counted, amount)} fontSize={setAt} tracking={0} edgeWidth={0} rolls />
		</Container>
	</Container>
</Container>
{#if show}
	<PressToContinue showLabel={false} onpress={() => beat?.skip()} />
{/if}
