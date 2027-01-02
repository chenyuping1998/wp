<script lang="ts" module>
	export type EmitterEventWin =
		/** `landAt`: the beat the count ends on (bookEventHandlerMap setWin; the figure lands with it) */
		| { type: 'boardNumber'; amount: number; to: number; hold: boolean; landAt: number }
		| { type: 'bigWinShow'; amount: number }
		| { type: 'wincapShow'; amount: number };
</script>

<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { CanvasSizeRectangle, MainContainer } from 'components-layout';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { stateBet } from 'state-shared';

	import PixelText from './PixelText.svelte';
	import Plate from './Plate.svelte';
	import DisplayText from './DisplayText.svelte';
	import DisplaySlam from './DisplaySlam.svelte';
	import Hoard from './Hoard.svelte';
	import WinCoins from './WinCoins.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import CardCast from './CardCast.svelte';
	import Embers from './Embers.svelte';
	import FxBurst from './FxBurst.svelte';
	import { onMount } from 'svelte';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { boardThud } from '../game/boardThud.svelte';
	import { REF_TIMING } from '../game/refTiming';
	import { musicClock, until } from '../game/musicClock';
	import { countBeat, countStep } from '../game/countBeat';
	import { BIG_WIN_LEVELS, BOARD_ART_DOT } from '../game/constants';
	import { displaySize, displayWide } from '../game/displayText';

	/**
	 * Win presentation tiers (SPEC §2.7), amounts in book units (100 = 1x):
	 *
	 *   boardNumber  10x-25x: the number counts up in the middle of the board,
	 *                ease-out, at most 1.5 s, holds 0.7 s. For >= 25x it counts
	 *                only to 25x and hands over to the big-win screen.
	 *   bigWinShow   one level per boundary: BIG (to 50x), SUPER (to 100x), MEGA
	 *                (to the total); each level 3.0 s, the number stops exactly
	 *                on the boundary before the next level; 1.0 s hold, 0.25 s
	 *                close. A tap skips to the final amount.
	 *   wincapShow   MAX WIN banner at 20,000x; the round closes after it.
	 *
	 * Each level is its own screen (SPEC §3.1): the knight, the boss, the knight again, each leaping on its level's arrival
	 * (CardCast); MAX WIN keeps the MEGA screen. 12-26: the level's name comes down letter by letter, and the hoard at
	 * their feet (Hoard.svelte) grows with the number; it was an empty room with a few coins. Turbo: REF_TIMING values.
	 */
	const context = getContext();

	const TITLE = ['LEVEL UP', 'BOSS CLEAR', 'LEGENDARY', 'MAX WIN'];
	const TITLE_METAL = ['steel', 'ruby', 'gold', 'gold'] as const;
	const LEVEL_TEXT = ['BIG WIN', 'SUPER WIN', 'MEGA WIN', ''];
	const LEVEL_BG = ['bbWinBigBg', 'bbWinSuperBg', 'bbWinMegaBg', 'bbWinMegaBg'];
	// a big win inside the free games is the boss's on every level
	const LEVEL_WHO = ['driver', 'rival', 'driver', 'driver'] as const;
	const PERSON_ASPECT = 0.4;

	let boardShow = $state(false);
	let boardValue = $state(0);
	/** what the counts end on: their figures keep one size, the one that amount fits */
	let boardTo = $state(0);
	let bigShow = $state(false);
	let bigValue = $state(0);
	let bigTo = $state(0);
	let bigLevel = $state(0);
	let levelPunch = $state(0);
	let capShow = $state(false);
	let capValue = $state(0);
	let skip = false;

	const turbo = () => stateBet.isTurbo;
	const wait = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));
	/** `skippable` false: a tap does not jump it to its end (a level's arrival punch, the close) */
	const animate = (ms: number, step: (p: number) => void, skippable = true) =>
		new Promise<void>((resolve) => {
			const start = performance.now();
			const frame = (now: number) => {
				const p = skip && skippable ? 1 : Math.min(1, (now - start) / Math.max(1, ms));
				step(p);
				if (p < 1) requestAnimationFrame(frame);
				else resolve();
			};
			requestAnimationFrame(frame);
		});
	const easeOut = (p: number) => 1 - (1 - p) ** 3;
	/** the figure on the card leaps twice in a level, coming down on its third and fifth beat (the fanfare's accents) */
	let leaps = $state.raw<number[]>([]);
	const leapsFrom = (at: number) => [2, 4].map((beats) => at + beats * musicClock.beatMs());
	const countTicks = (landAt: number) =>
		countBeat({
			landAt,
			from: performance.now(),
			play: (at, left) => context.eventEmitter.broadcast({ type: 'soundCue', name: 'count_tick', volume: 0.3 + 0.3 / (1 + left), rate: musicClock.step(countStep(left)), fit: true, at }),
		});

	/** board centre in MainContainer units */
	const centre = $derived.by(() => {
		const b = context.stateGameDerived.boardLayout();
		return { x: b.x, y: b.y, w: b.width * b.scale, h: b.height * b.scale };
	});

	context.eventEmitter.subscribeOnMount({
		boardNumber: async ({ to, hold, landAt }) => {
			skip = false;
			boardShow = true;
			boardAt = clock;
			boardLanded = -1;
			boardValue = 0;
			boardTo = to;
			// 12-25: the count ticks up the scale on the sixteenths and ends on a beat; the number's sound is its landing
			const tick = countTicks(landAt);
			await animate(landAt - performance.now(), (p) => {
				boardValue = to * easeOut(p);
				tick(performance.now());
			});
			boardValue = to;
			boardLanded = clock;
			if (hold) {
				context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_winlevel_nice' });
				boardThud.hit();
				await until(musicClock.next((turbo() ? REF_TIMING.boardNumber.turboHold : REF_TIMING.boardNumber.hold) * 1000, 2));
			}
			boardShow = false;
		},
		bigWinShow: async ({ amount }) => {
			skip = false;
			bigShow = true;
			bigValue = BIG_WIN_LEVELS[0] * 100;
			bigTo = amount;
			// 12-25: six beats a level (five in turbo), the length of its fanfare, so the next one comes in on a beat
			const levelMs = musicClock.beatMs() * (turbo() ? 5 : 6);
			// the count on the board ended on a beat: that beat is the first of the first level
			let from0 = musicClock.next(-60);
			// boundaries: 25x -> 50x -> 100x -> total; one level per stretch
			const bounds = [...BIG_WIN_LEVELS.map((x) => x * 100), Infinity];
			// the level the total ends on (BIG 0, SUPER 1, MEGA 2)
			let last = 0;
			while (last < 2 && amount > bounds[last + 1]) last++;
			const arrive = (level: number) => {
				bigLevel = level;
				levelAt = clock;
				burstKey += 1;
				leaps = leapsFrom(from0);
				animate(380, (p) => (levelPunch = p), false);
				context.eventEmitter.broadcast({ type: 'soundOnce', name: level === 0 ? 'sfx_winlevel_big' : level === 1 ? 'sfx_winlevel_superwin' : 'sfx_winlevel_mega', at: from0 });
				// (who stands on the card says it, a beat after the fanfare has come in)
				context.eventEmitter.broadcast({ type: 'soundVoice', cue: level === 0 ? 'big' : level === 1 ? 'super' : 'mega', who: scene.who, at: from0, delay: musicClock.beatMs() * 1.5 });
			};
			// 1126K: a tap (skip) jumps straight to the last level — that level's card and sting only. It used
			// to run the remaining levels one frame each: SUPER flashed for a frame and the SUPER and MEGA
			// stings started 31 ms apart.
			let skipped = false;
			for (let level = 0; ; level++) {
				arrive(level);
				const from = bounds[level];
				const to = Math.min(amount, bounds[level + 1]);
				const end = from0 + levelMs;
				await animate(end - performance.now(), (p) => (bigValue = from + (to - from) * p));
				bigValue = to;
				if (level >= last) break;
				from0 = skip ? performance.now() : end;
				if (skip) {
					arrive(last);
					skipped = true;
					break;
				}
			}
			bigValue = amount;
			// after a skip the last card still lands (its punch runs 380 ms) before the 0.25 s close
			await wait(skip ? (skipped ? 450 : 300) : (turbo() ? REF_TIMING.bigWin.turboHold : REF_TIMING.bigWin.hold) * 1000);
			await animate(REF_TIMING.bigWin.close * 1000, (p) => (levelPunch = 1 + p), false);
			bigShow = false;
			levelPunch = 0;
		},
		wincapShow: async ({ amount }) => {
			skip = false;
			// 12-25: MAX WIN comes in on a beat and stands for its fanfare, two bars
			const at = musicClock.next();
			await until(at);
			capShow = true;
			capValue = amount;
			levelAt = clock;
			burstKey += 1;
			leaps = leapsFrom(at);
			animate(380, (p) => (levelPunch = p));
			context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_winlevel_max', at });
			context.eventEmitter.broadcast({ type: 'soundVoice', cue: 'max', who: scene.who, at, delay: musicClock.beatMs() * 2 });
			await until(at + 8 * musicClock.beatMs());
			capShow = false;
			levelPunch = 0;
		},
	});

	/** one dot of the board, in MainContainer units */
	const dot = $derived(BOARD_ART_DOT * context.stateGameDerived.boardLayout().scale);
	const money = (amount: number) => bookEventAmountToCurrencyString(Math.round(amount));
	/** An amount's plate, in dots: the figures as large as `most` within `widest`, the plate cut to them. */
	const amountPlate = (amount: number, widest: number, most: number) => {
		const size = displaySize(money(amount), widest, most, true);
		return { size, widest, width: Math.max(110, Math.min(widest, displayWide(money(amount), size, true)) + 36), height: 14 * size + 32 };
	};
	const boardPlate = $derived(amountPlate(boardTo, 250, 4));

	/** the big-win scene's geometry, for the level on screen. Landscape: the figure stands in the left third, the title and
	 *  the amount share the right two thirds. Portrait: title and amount in the upper half, the figure below them. */
	const scene = $derived.by(() => {
		const level = capShow ? 3 : bigLevel;
		const canvas = context.stateLayoutDerived.canvasSizes();
		const main = context.stateLayoutDerived.mainLayout();
		const who = stateGame.gameType === 'freegame' ? ('rival' as const) : LEVEL_WHO[level];
		const portrait = main.width < main.height;
		const high = portrait ? Math.min(main.height * 0.46, (main.width * 0.8) / PERSON_ASPECT) : Math.min(main.height * 0.92, (main.width * 0.31) / PERSON_ASPECT);
		const room = (portrait ? main.width * 0.94 : main.width * 0.62) / dot;
		const title = displaySize(TITLE[level], room, 3);
		const panel = amountPlate(capShow ? capValue : bigTo, room - 36, 4);
		const titleY = main.height * (portrait ? 0.11 : 0.17);
		const tagY = titleY + (7 * title + 22) * dot;
		return { level, canvas, cover: Math.max(canvas.width / 1920, canvas.height / 1080), main, portrait, who, high, x: portrait ? main.width / 2 : main.width / 6, y: main.height + 10, cx: portrait ? main.width / 2 : main.width * 0.655, title, titleY, tagY, panel, panelY: tagY + (20 + panel.height / 2) * dot, room };
	});
	/** how much of the hoard lies there: it is heaped up to MEGA's first boundary twice over, by eye (a root of the number) */
	const hoard = $derived(capShow ? 1 : Math.min(1, 0.12 + 0.88 * Math.sqrt(Math.max(0, bigValue / 100 - BIG_WIN_LEVELS[0]) / 175)));

	// Each level ARRIVES: a flash and a shake, the figure in from its side, the name, the amount's plate stamped.
	let clock = $state(0);
	let levelAt = $state(0);
	let burstKey = $state(0);
	onMount(() => {
		let raf = 0;
		let last = performance.now();
		const f = (now: number) => {
			clock += Math.min(0.05, (now - last) / 1000);
			last = now;
			raf = requestAnimationFrame(f);
		};
		raf = requestAnimationFrame(f);
		return () => cancelAnimationFrame(raf);
	});
	const sinceLevel = $derived(clock - levelAt);
	let boardAt = $state(0);
	/** the clock when the count came to its end; -1 while it runs */
	let boardLanded = $state(-1);
	const boardPop = $derived.by(() => {
		const t = clock - boardAt;
		if (t < 0.3) return 0.6 + 0.4 * (1 + 2.4 * (t / 0.3 - 1) ** 3 + 1.4 * (t / 0.3 - 1) ** 2);
		// it lands: one big stamp; until then it swells a little on every beat
		if (boardLanded >= 0) return 1 + 0.28 * Math.exp(-(clock - boardLanded) * 9);
		return 1 + 0.045 * (1 - musicClock.phaseMs(1) / musicClock.beatMs()) ** 3;
	});
	const levelFlash = $derived(sinceLevel < 0.05 ? 0.4 : sinceLevel < 0.1 ? 0.2 : 0);
	const levelShake = $derived(sinceLevel < 0.45 ? 1 - sinceLevel / 0.45 : 0);
	const figureIn = $derived(Math.min(1, sinceLevel / 0.45));
	const figureDx = $derived(-(1 - (1 + 2.2 * (figureIn - 1) ** 3 + 1.2 * (figureIn - 1) ** 2)) * 420);
	const panelPulse = $derived(sinceLevel < 0.35 ? 1 + 0.18 * Math.sin((sinceLevel / 0.35) * Math.PI) : 1);
	const tagPop = $derived(sinceLevel < 0.62 ? 1.25 - 0.25 * Math.max(0, (sinceLevel - 0.5) / 0.12) : 1);
	const closing = $derived(levelPunch > 1 ? levelPunch - 1 : 0);
</script>

<!-- an amount on its plate, its middle at 0, 0; the gold of a heap may cover the plate's lowest dots -->
{#snippet plated(plate: ReturnType<typeof amountPlate>, amount: number, heaped = false)}
	<Plate name="pl_panel" x={(-plate.width * dot) / 2} y={(-plate.height * dot) / 2} width={plate.width * dot} height={plate.height * dot} {dot} />
	<Container>
		{#if heaped}
			<Hoard kind="lkHeap" x={0} y={(boardPlate.height / 2 + 15) * dot} {dot} value={boardValue / Math.max(1, boardTo)} rain={boardLanded < 0 ? 26 : 0} from={420} />
		{/if}
	</Container>
	<DisplayText text={money(amount)} {dot} size={plate.size} even metal="ember" y={-2 * dot} maxWidth={plate.widest * dot} />
{/snippet}

<!-- 10x-25x: the number in the middle of the board -->
{#if boardShow}
	<MainContainer>
		<!-- it pops in, swells a little on every beat while it counts, and is stamped at the end, in the gold it is worth -->
		<Container x={centre.x} y={centre.y} scale={boardPop}>
			{@render plated(boardPlate, boardValue, true)}
		</Container>
	</MainContainer>
{/if}

<!-- >= 25x: the big-win screen, one scene per level -->
{#if bigShow || capShow}
	<Container alpha={1 - closing}>
		<Sprite key={LEVEL_BG[scene.level]} anchor={0.5} x={scene.canvas.width / 2} y={scene.canvas.height / 2} width={1920 * scene.cover} height={1080 * scene.cover} />
	</Container>
	<WinCoins />
	<!-- behind the figure, title and amount: they never cross a number -->
	<Embers active={bigShow || capShow} />
	<MainContainer>
		<!-- the whole scene shakes on each level's arrival -->
		<Container
			x={levelShake ? Math.round((Math.sin(clock * 95) * 16 * levelShake) / dot) * dot : 0}
			y={levelShake ? Math.round((Math.cos(clock * 81) * 12 * levelShake) / dot) * dot : 0}
			alpha={1 - closing}
		>
			<!-- the figure comes in with its level and acts on its beats (the leaps), knee deep in the hoard -->
			<!-- (the outer container keeps a figure that comes in later under the hoard) -->
			<Container>
				{#key scene.who}
				<Container x={scene.x + figureDx} y={scene.y}>
					<CardCast who={scene.who} height={scene.high} act={{ clip: 'win_big', seq: burstKey, at: leaps, quick: stateBet.isTurbo }} again={0.9}>
						{#snippet fallback()}{/snippet}
					</CardCast>
				</Container>
				{/key}
			</Container>
			<Container>
				<Hoard kind="lkHoard" x={scene.main.width / 2} y={scene.main.height + 2 * dot} {dot} value={hoard} rain={closing ? 0 : 20 + 26 * hoard} from={scene.main.height + 60} />
			</Container>
			<Container x={scene.cx} y={scene.titleY}>
				<DisplaySlam text={TITLE[scene.level]} {dot} size={scene.title} metal={TITLE_METAL[scene.level]} t={sinceLevel} maxWidth={scene.room * dot} />
				{#key burstKey}
					<FxBurst scale={1.2} />
				{/key}
			</Container>
			<Container x={scene.cx} y={scene.tagY} visible={scene.level < 3 && sinceLevel > 0.5} scale={tagPop}>
				<Plate name="pl_ribbon" x={-76 * dot} y={-12 * dot} width={152 * dot} height={24 * dot} {dot} />
				<PixelText text={LEVEL_TEXT[scene.level]} {dot} size={2} y={-3 * dot} maxWidth={104 * dot} />
			</Container>
			<Container x={scene.cx} y={scene.panelY} scale={panelPulse}>
				{@render plated(scene.panel, capShow ? capValue : bigValue)}
			</Container>
		</Container>
	</MainContainer>
	{#if levelFlash > 0}
		<CanvasSizeRectangle backgroundColor={0xfff0d2} backgroundAlpha={levelFlash} />
	{/if}
	<PressToContinue showLabel={false} onpress={() => (skip = true)} />
{/if}
