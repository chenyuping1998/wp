<script lang="ts" module>
	export type EmitterEventWin =
		| { type: 'boardNumber'; amount: number; to: number; hold: boolean }
		| { type: 'bigWinShow'; amount: number }
		| { type: 'wincapShow'; amount: number };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { stateBet } from 'state-shared';

	import CashRain from './CashRain.svelte';
	import CrewFigure from './CrewFigure.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import { heroPick } from '../game/heroPick.svelte';
	import { pixelPen } from '../game/heistFx';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { REF_TIMING } from '../game/refTiming';
	import { BIG_WIN_LEVELS, BOARD_ART_DOT } from '../game/constants';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';

	/**
	 * Wins of 10x and more, amounts in book units (100 = 1x):
	 *
	 *   boardNumber  10x-25x: the amount counts up on a plate in the middle of the board. From 25x it only counts to
	 *                25x and hands over to the big-win screen.
	 *   bigWinShow   one screen per level: BIG (to 50x), SUPER (to 100x), MEGA (to the total); the count stops on each
	 *                boundary. A tap goes straight to the last level and the total.
	 *   wincapShow   MAX WIN at the cap; the round closes after it.
	 *
	 * Each level is one of the getaway pictures, the drawn word, the amount on the drawn plate and the picked crew
	 * member. All on one whole-number pixel scale.
	 */
	const context = getContext();

	const SCENES = ['phSceneWin1', 'phSceneWin1', 'phSceneWin2', 'phSceneWin3'];
	const WORDS = ['phWordBigWin', 'phWordSuperWin', 'phWordMegaWin', 'phWordMaxWin'];
	const NOTES = [14, 22, 32, 40];

	let boardShow = $state(false);
	let boardValue = $state(0);
	let boardAt = $state(0);
	let bigShow = $state(false);
	let value = $state(0);
	/** 0 BIG, 1 SUPER, 2 MEGA, 3 MAX */
	let level = $state(0);
	let levelAt = $state(0);
	let levelSeq = $state(0);
	let closing = $state(0);
	let skip = false;
	let now = $state(0);
	onMount(() => {
		let raf = 0;
		const tick = (t: number) => {
			if (boardShow || bigShow) now = t;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const turbo = () => stateBet.isTurbo;
	const wait = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));
	const animate = (ms: number, step: (p: number) => void, skippable = true) =>
		new Promise<void>((resolve) => {
			const start = performance.now();
			const frame = (t: number) => {
				const p = skip && skippable ? 1 : Math.min(1, Math.max(0, t - start) / Math.max(1, ms));
				step(p);
				if (p < 1) requestAnimationFrame(frame);
				else resolve();
			};
			requestAnimationFrame(frame);
		});
	const STINGS = ['sfx_winlevel_big', 'sfx_winlevel_superwin', 'sfx_winlevel_mega', 'sfx_winlevel_max'] as const;
	const arrive = (next: number) => {
		level = next;
		levelAt = performance.now();
		now = levelAt;
		levelSeq += 1;
		context.eventEmitter.broadcast({ type: 'soundOnce', name: STINGS[next] });
	};

	context.eventEmitter.subscribeOnMount({
		boardNumber: async ({ to, hold }) => {
			skip = false;
			boardValue = 0;
			boardAt = performance.now();
			now = boardAt;
			boardShow = true;
			const count = (turbo() ? REF_TIMING.boardNumber.turboCount : REF_TIMING.boardNumber.count) * 1000;
			await animate(count, (p) => (boardValue = to * (1 - (1 - p) ** 3)));
			boardValue = to;
			if (hold) await wait((turbo() ? REF_TIMING.boardNumber.turboHold : REF_TIMING.boardNumber.hold) * 1000);
			boardShow = false;
		},
		bigWinShow: async ({ amount }) => {
			skip = false;
			closing = 0;
			value = BIG_WIN_LEVELS[0] * 100;
			bigShow = true;
			const levelMs = (turbo() ? REF_TIMING.bigWin.turboLevel : REF_TIMING.bigWin.level) * 1000;
			const bounds = [...BIG_WIN_LEVELS.map((x) => x * 100), Infinity];
			let last = 0;
			while (last < 2 && amount > bounds[last + 1]) last++;
			let skipped = false;
			for (let at = 0; ; at++) {
				arrive(at);
				const from = bounds[at];
				const to = Math.min(amount, bounds[at + 1]);
				await animate(levelMs, (p) => (value = from + (to - from) * p));
				value = to;
				if (at >= last) break;
				if (skip) {
					// a tap goes straight to the last level: its picture and its sting only
					arrive(last);
					skipped = true;
					break;
				}
			}
			value = amount;
			await wait(skip ? (skipped ? 700 : 400) : (turbo() ? REF_TIMING.bigWin.turboHold : REF_TIMING.bigWin.hold) * 1000);
			await animate(REF_TIMING.bigWin.close * 1000, (p) => (closing = p), false);
			bigShow = false;
		},
		wincapShow: async ({ amount }) => {
			skip = false;
			closing = 0;
			value = amount;
			bigShow = true;
			arrive(3);
			await wait(3200);
			await animate(REF_TIMING.bigWin.close * 1000, (p) => (closing = p), false);
			bigShow = false;
		},
	});

	// ── the big-win screen, in canvas px ─────────────────────────────────────
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.height > canvas.width);
	const fitTo = $derived(portrait ? Math.min(canvas.width / 1080, canvas.height / 1920) : Math.min(canvas.width / 1920, canvas.height / 1080));
	/** whole screen px per art px from 1 up; a tiny pop-out goes below one */
	const whole = (v: number) => (v >= 1 ? Math.floor(v) : v);
	const k = $derived(whole(4 * fitTo + 0.05));
	const person = $derived(whole((portrait ? 5 : 5.6) * fitTo + 0.05));
	const cover = $derived(Math.max(canvas.width / 512, canvas.height / 300));
	const age = $derived(Math.max(0, now - levelAt));
	/** the word drops in and knocks twice; art px */
	const DROP = [-60, -34, -14, 0, 4, 2, 0, -1, 0];
	const wordY = $derived(DROP[Math.min(DROP.length - 1, Math.floor(age / 40))]);
	const plateY = $derived([24, 12, 4, -3, -1, 0][Math.min(5, Math.floor(age / 40))]);
	const shake = $derived(age > 120 && age < 420 ? Math.round((1 - (age - 120) / 300) * 4) * (Math.floor(age / 40) % 2 ? 1 : -1) : 0);
	const place = $derived(
		portrait
			? { x: canvas.width / 2, word: canvas.height * 0.13, plate: canvas.height * 0.33, px: canvas.width / 2, foot: canvas.height * 0.93 }
			: { x: canvas.width * 0.62, word: canvas.height * 0.27, plate: canvas.height * 0.62, px: canvas.width * 0.2, foot: canvas.height * 0.965 },
	);
	const px = (v: number) => Math.round(v);
	const money = (v: number) => bookEventAmountToCurrencyString(Math.round(v));
	// the drawn plate is 208x108, its field (25,23) 158x61
	const FIELD = { w: 158, y: 23 + 61 / 2 - 54 };
	let amountW = $state(0);
	let boardW = $state(0);
	const style = (size: number) => ({
		fontFamily: DISPLAY_FONT,
		fontWeight: DISPLAY_FONT_WEIGHT,
		fontSize: size,
		fill: 0xfedd23,
		stroke: { color: 0x0f0212, width: size * 0.14, join: 'miter' as const },
	});

	const board = $derived(context.stateGameDerived.boardLayout());
	const dot = $derived(BOARD_ART_DOT * board.scale);
	const boardPop = $derived([10, 4, -3, -1, 0][Math.min(4, Math.floor(Math.max(0, now - boardAt) / 40))]);
	// Coins fan out behind the amount on each tier's arrival. Whole-dot steps
	// and alternating profiles keep the flip legible even on the small plate.
	const coins = (g: PixiGraphics, unit:number, elapsed:number) => {
		g.clear();
		const box=pixelPen(g,unit);
		for(let i=0;i<22;i++){
			const p=(elapsed-35*(i%7))/1150;
			if(p<0 || p>=1) continue;
			const x=(i%2?-1:1)*(55+p*(58+i*19%57));
			const y=260*p*p-(202+i*37%112)*p;
			const half=[5,4,2,1,2,4][Math.floor(p*19+i)%6];
			box(x-half-1,y-5,2*half+2,10,0x0f0212);
			box(x-half,y-4,2*half,8,0xfdab05);
			box(x-half,y-4,2*half,2,0xfedd23);
			if(half>2) {
				box(x-half,y-4,2,3,0xfee9a6);
				box(x-1,y-2,2,4,0xd76002);
			}
		}
	};
</script>

{#if boardShow}
	<MainContainer>
		<Container x={board.x} y={board.y + boardPop * dot}>
			<Graphics draw={(g)=>coins(g,dot,now-boardAt)} />
			<Sprite key="phWinPlate" anchor={0.5} scale={dot} />
			<Container y={FIELD.y * dot} scale={boardW > (FIELD.w - 8) * dot ? ((FIELD.w - 8) * dot) / boardW : 1}>
				<Text anchor={0.5} text={money(boardValue)} style={style(30 * dot)} onresize={({ width }) => (boardW = width)} />
			</Container>
		</Container>
	</MainContainer>
{/if}

{#if bigShow}
	<Container alpha={1 - closing}>
		<Sprite key={SCENES[level]} anchor={0.5} x={px(canvas.width / 2)} y={px(canvas.height / 2)} width={512 * cover} height={300 * cover} />
		<!-- the picture steps back so the word and the amount stand out -->
		<Graphics draw={(g) => void g.clear().rect(0, 0, canvas.width, canvas.height).fill({ color: 0x0f0212, alpha: 0.38 })} />
		<CashRain k={Math.max(1, k)} count={NOTES[level]} />
		<Container x={shake * k}>
			<Graphics x={px(place.x)} y={px(place.plate)} draw={(g)=>coins(g,k,age)} />
			<CrewFigure hero={heroPick.hero} x={place.px} y={place.foot} height={person * 150} pixelScale={1} cue={level === 3 ? 'grand' : 'winBig'} seq={levelSeq} repeat={0.7} />
			<Sprite key="phWinPlate" anchor={0.5} x={px(place.x)} y={px(place.plate) + plateY * k} scale={k} />
			<Container x={px(place.x)} y={px(place.plate) + (plateY + FIELD.y) * k} scale={amountW > (FIELD.w - 8) * k ? ((FIELD.w - 8) * k) / amountW : 1}>
				<Text anchor={0.5} text={money(value)} style={style(34 * k)} onresize={({ width }) => (amountW = width)} />
			</Container>
			<Sprite key={WORDS[level]} anchor={0.5} x={px(place.x)} y={px(place.word) + wordY * k} scale={k} />
		</Container>
	</Container>
	<PressToContinue showLabel={false} tone="light" onpress={() => (skip = true)} />
{/if}
