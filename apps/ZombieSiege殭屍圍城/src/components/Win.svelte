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
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { stateBet } from 'state-shared';

	import FilmBurn from './FilmBurn.svelte';
	import WinHorde, { FLIGHT, KILLS, SHOT_BEATS } from './WinHorde.svelte';
	import PaperRain from './PaperRain.svelte';
	import SkyFx, { type SkyCue } from './SkyFx.svelte';
	import CrewFigure from './CrewFigure.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import { heroPick } from '../game/heroPick.svelte';
	import { getContext } from '../game/context';
	import { REF_TIMING } from '../game/refTiming';
	import { musicClock, delayTo, until } from '../game/musicClock';
	import type { SfxName } from './Sound.svelte';
	import { BIG_WIN_LEVELS, BOARD_ART_DOT } from '../game/constants';
	import { makeBurn, type Burn } from '../game/filmBurn';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';

	/**
	 * Wins of 10x and more, amounts in book units (100 = 1x):
	 *
	 *   boardNumber  10x-25x: the amount counts up on a plate in the middle of the board. From 25x it only counts to
	 *                25x and hands over to the big-win screen.
	 *   bigWinShow   one screen per level: BIG (to 50x), SUPER (to 100x), MEGA (to the total); the count stops on each
	 *                boundary. Each has its own music (STING_BPM), and everything on the screen moves on it. A tap goes straight to the last level and the total.
	 *   wincapShow   MAX WIN at the cap; the round closes after it.
	 *
	 * The screen burns through the board like film in the gate (FilmBurn), and each level through the one before. On it the
	 * picked survivor holds off a horde (WinHorde): a shot on each of the first three beats, and the chord blows up the rest.
	 * Fireworks at both edges, more of them with each level; MEGA and MAX have the stage's fire as well.
	 *
	 * Each level is one of three pictures of the roof, the night a step lighter each time, the drawn word, the amount on the drawn plate and the picked
	 * survivor. All on one whole-number pixel scale.
	 */
	const context = getContext();

	const SCENES = ['zsSceneWin1', 'zsSceneWin1', 'zsSceneWin2', 'zsSceneWin3'];
	const WORDS = ['zsWordBigWin', 'zsWordSuperWin', 'zsWordMegaWin', 'zsWordMaxWin'];
	const NOTES = [14, 22, 32, 40];

	let boardShow = $state(false);
	let boardValue = $state(0);
	let boardAt = $state(0);
	let boardHits = $state<number[]>([]);
	let boardHold = $state(true);
	let bigShow = $state(false);
	let value = $state(0);
	/** 0 BIG, 1 SUPER, 2 MEGA, 3 MAX */
	let level = $state(0);
	let levelAt = $state(0);
	let levelSeq = $state(0);
	/** the level this one burns through, and when that came on; the last one of the round cheers at the end */
	let prev = $state(0);
	let prevAt = $state(0);
	let lastLevel = $state(true);
	let openAt = $state(0);
	let burn = $state.raw<Burn | null>(null);
	const BURN_MS = 760;
	/** from the plate outwards; worked out in a quiet moment before it is needed */
	const readyBurn = () => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		burn = makeBurn(width, height, 0.55, 0.5);
	};
	onMount(() => {
		const soon = setTimeout(readyBurn, 2500);
		return () => clearTimeout(soon);
	});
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
	const frame = () => new Promise<number>((resolve) => requestAnimationFrame(resolve));
	/** u 0..1 between two performance.now() moments; a tap ends it */
	const between = async (from: number, to: number, step: (u: number) => void, skippable = true) => {
		for (;;) {
			const u = skip && skippable ? 1 : Math.min(1, Math.max(0, (performance.now() - from) / Math.max(1, to - from)));
			step(u);
			if (u >= 1) return;
			await frame();
		}
	};
	const say = (at: number, name: SfxName, volume: number, rate = 1) =>
		context.eventEmitter.broadcast({ type: 'soundCue', name, volume, rate, delay: delayTo(at), act: true });
	// The level's music (win() in design/build_zombie_siege_audio.py) is its own clock: four beats of riff while the number
	// climbs, the chord on beat 4 as it stops, and the next level comes in on beat 6.
	const STINGS = ['sfx_winlevel_big', 'sfx_winlevel_superwin', 'sfx_winlevel_mega', 'sfx_winlevel_max'] as const;
	const STING_BPM = 132;
	const B = 60000 / STING_BPM;
	const CHORD = 4;
	const open = (at: number) => {
		closing = 0;
		openAt = at;
		now = performance.now();
		if (!burn || burn.w !== Math.ceil(canvas.width / burn.dot) || burn.h !== Math.ceil(canvas.height / burn.dot)) readyBurn();
		bigShow = true;
		// the number on the board stays until the fire has passed it
		setTimeout(() => (boardShow = false), BURN_MS);
		context.eventEmitter.broadcast({ type: 'soundMusicHush' });
		musicClock.solo(STING_BPM, at);
		context.eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_bigwin_coinloop' });
	};
	const close = async () => {
		const from = performance.now();
		say(from, 'burn', 0.7);
		await between(from, from + 620, (p) => (closing = p), false);
		bigShow = false;
		if (skip) context.eventEmitter.broadcast({ type: 'soundActsStop' });
		musicClock.tutti();
	};
	const arrive = (next: number, at: number, last: boolean) => {
		prev = level;
		prevAt = levelAt;
		lastLevel = last;
		level = next;
		levelAt = at;
		now = Math.max(at, performance.now());
		levelSeq += 1;
		// the last level's ring goes as the new one comes in
		context.eventEmitter.broadcast({ type: 'soundActsStop' });
		context.eventEmitter.broadcast({ type: 'soundOnce', name: STINGS[next], delay: delayTo(at), act: true });
		say(at, 'burn', 0.6);
		// the fire at the edges (sky, below), and the horde
		if (next >= 2) say(at, 'tank_fire', 0.45, 0.8);
		const hero = heroPick.hero;
		SHOT_BEATS.forEach((beat, n) => {
			say(at + beat * B, `shot_${hero}` as SfxName, 0.55);
			const hit = at + (beat + FLIGHT[hero]) * B;
			if (n === 3) return say(hit, 'tank_fire', 0.7, 0.9);
			say(hit, 'zombie_hit', 0.5, 1 + 0.05 * n);
			for (let i = 0; i < KILLS[next][n]; i++) say(hit + i * 0.06 * B, 'zombie_pop', 0.45, 2 ** ([0, 3, 5, 7, 10][n + i] / 12));
		});
	};
	/** the count is over: the till stops with the chord */
	const counted = () => context.eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_bigwin_coinloop' });

	context.eventEmitter.subscribeOnMount({
		// three stabs up the scale a beat apart while it counts (Turbo two), and the total on the next beat
		boardNumber: async ({ to, hold }) => {
			skip = false;
			boardValue = 0;
			const beat = musicClock.beatMs();
			const beats = turbo() ? 2 : 3;
			const start = musicClock.next(0, 1);
			boardAt = start;
			boardHits = Array.from({ length: beats + 1 }, (_, i) => start + i * beat);
			boardHold = hold;
			now = performance.now();
			boardShow = true;
			for (let i = 0; i < beats; i++) say(start + i * beat, 'stab', 0.62 + 0.08 * i, musicClock.stepRate(i));
			for (let i = 1; i < beats * 4; i++) if (i % 4) say(start + (i * beat) / 4, 'count_tick', 0.25 + 0.02 * i, 1 + i * 0.03);
			const end = start + beats * beat;
			if (hold) say(end, 'board_number', 0.85);
			await between(start, end, (u) => (boardValue = to * (1 - (1 - u) ** 3)));
			boardValue = to;
			if (hold) await until(end + (turbo() ? 1 : 2) * beat - 60);
			if (hold) boardShow = false;
		},
		bigWinShow: async ({ amount }) => {
			skip = false;
			value = BIG_WIN_LEVELS[0] * 100;
			level = 0;
			let at = musicClock.next(0, 1);
			open(at);
			const bounds = [...BIG_WIN_LEVELS.map((x) => x * 100), Infinity];
			let last = 0;
			while (last < 2 && amount > bounds[last + 1]) last++;
			for (let i = 0; ; i++) {
				arrive(i, at, i >= last);
				const from = bounds[i];
				const to = Math.min(amount, bounds[i + 1]);
				await between(at, at + CHORD * B, (u) => (value = from + (to - from) * u));
				value = to;
				if (i >= last) break;
				if (!skip) {
					const next = at + (turbo() ? CHORD : 6) * B;
					await between(performance.now(), next - 8, () => {});
					if (!skip) {
						at = next;
						continue;
					}
				}
				// a tap goes straight to the last level: its picture and its sting only
				at = performance.now();
				musicClock.solo(STING_BPM, at);
				arrive(last, at, true);
				break;
			}
			value = amount;
			counted();
			const now_ = performance.now();
			await between(now_, skip ? now_ + 2 * B : at + (CHORD + (turbo() ? 2 : 4)) * B, () => {}, false);
			await close();
		},
		wincapShow: async ({ amount }) => {
			skip = false;
			value = amount;
			const at = musicClock.next(0, 1);
			open(at);
			level = 3;
			arrive(3, at, true);
			await until(at + CHORD * B);
			counted();
			await until(at + 8 * B);
			await close();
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
	/** a little larger than the screen: it shakes */
	const cover = $derived(Math.max((canvas.width + 24 * k) / 512, (canvas.height + 16 * k) / 300));
	const age = $derived(Math.max(0, now - levelAt));
	/** the word drops in and knocks twice; art px */
	const DROP = [-60, -34, -14, 0, 4, 2, 0, -1, 0];
	const wordY = $derived(DROP[Math.min(DROP.length - 1, Math.floor(age / 40))]);
	/** the riff's accents, beats: the plate and the number jump two dots on each, the picture shakes on the chord */
	const ACCENTS = [1, 1.5, 2, 3, 4, 5, 6, 7];
	const since = (hits: readonly number[], t: number) => t - Math.max(-Infinity, ...hits.filter((h) => h <= t));
	const jump = (ms: number) => (ms < 40 ? -2 : ms < 80 ? -3 : ms < 120 ? -1 : 0);
	const accent = $derived(since(ACCENTS, age / B) * B);
	const plateY = $derived(age < 200 ? [24, 12, 4, -3, -1, 0][Math.min(5, Math.floor(age / 40))] : jump(accent));
	const knock = $derived(age > CHORD * B ? age - CHORD * B : age - 120);
	/** the three shots before it: one dot */
	const kick = $derived(since(SHOT_BEATS.slice(0, 3), age / B) * B);
	const shake = $derived(kick < 80 && age < CHORD * B ? (kick < 40 ? -1 : 1) : knock > 0 && knock < 300 ? Math.round((1 - knock / 300) * [3, 4, 7, 8][level]) * (Math.floor(age / 40) % 2 ? 1 : -1) : 0);
	const place = $derived(
		portrait
			? { x: canvas.width / 2, word: canvas.height * 0.13, plate: canvas.height * 0.33, px: canvas.width * 0.28, foot: canvas.height * 0.93 }
			: { x: canvas.width * 0.62, word: canvas.height * 0.17, plate: canvas.height * 0.47, px: canvas.width * 0.2, foot: canvas.height * 0.965 },
	);
	/** in shares of the screen, at the edges: the middle is the word's and the amount's */
	const sky = $derived.by((): SkyCue[] => {
		const w = canvas.width;
		const h = canvas.height;
		const rocket = (i: number, at: number): SkyCue => {
			const [x, y] = [[0.07, 0.2], [0.94, 0.16], [0.3, 0.12], [0.96, 0.5], [0.04, 0.48], [0.82, 0.08]][i];
			return { name: i % 2 ? 'rocketPink' : 'rocketGold', x: w * x, y: h * y, at, every: (level >= 2 ? 4 : 6) * B };
		};
		const count = [2, 4, 6, 6][level];
		const rockets = Array.from({ length: count }, (_, i) => rocket(i, (1 + i * (4 / count)) * B));
		if (level < 2) return rockets;
		// the stage's fire: with the picture, and again with the chord
		const fire = (x: number, at: number, flip = false): SkyCue => ({ name: 'pillar', x: w * x, y: h, at: at * B, every: 4 * B, flip });
		return [fire(0.03, 0), fire(0.97, 0, true), ...(level === 3 ? [fire(0.12, 0.5), fire(0.88, 0.5, true)] : []), ...rockets];
	});
	/** how far the burns are: the screen through the board, this level through the one before */
	const entry = $derived((now - openAt) / BURN_MS);
	const over = $derived(levelSeq > 1 && levelAt !== openAt ? (now - levelAt) / BURN_MS : 1);
	/** they shoot, and when the last of it is down they cheer */
	const cheers = $derived(lastLevel && age > 5.4 * B);
	const volley = $derived({ shots: SHOT_BEATS.length, gap: B / 1000, first: levelAt + SHOT_BEATS[0] * B });
	const horde = $derived({
		beat: B, hero: heroPick.hero, person, k: person,
		foot: { x: place.px, y: place.foot }, ground: canvas.height * (portrait ? 0.92 : 0.93), front: canvas.width * (portrait ? 0.66 : 0.5), width: canvas.width, height: canvas.height,
	});
	const px = (v: number) => Math.round(v);
	const dark = (g: PixiGraphics) => void g.clear().rect(0, 0, canvas.width, canvas.height).fill({ color: 0x1c0618, alpha: 0.38 });
	const money = (v: number) => bookEventAmountToCurrencyString(Math.round(v));
	// the drawn plate is 207x108, its field (30,16) 146x76
	const FIELD = { w: 146, y: 16 + 76 / 2 - 54 };
	let amountW = $state(0);
	let boardW = $state(0);
	const style = (size: number) => ({
		fontFamily: DISPLAY_FONT,
		fontWeight: DISPLAY_FONT_WEIGHT,
		fontSize: size,
		fill: 0xfeef6f,
		stroke: { color: 0x1c0618, width: size * 0.14, join: 'miter' as const },
	});

	const board = $derived(context.stateGameDerived.boardLayout());
	const dot = $derived(BOARD_ART_DOT * board.scale);
	/** every stab of the count strikes a corner of the plate, and the last one sets off a rocket on either side of it */
	const CORNERS = [[-98, -30], [98, -34], [-98, 40]] as const;
	const boardSparks = $derived(boardHits.slice(0, -1).map((at, i): SkyCue => ({ name: 'ching', x: CORNERS[i % 3][0] * dot, y: CORNERS[i % 3][1] * dot, at: at - boardAt, flip: i % 2 === 0 })));
	/** a rocket is this long on its way up: it bursts on the beat */
	const ROCKET_RISE_MS = 220;
	const boardSky = $derived(
		boardHold && boardHits.length ? [-1, 1].map((side): SkyCue => ({ name: side < 0 ? 'rocketGold' : 'rocketPink', x: side * 112 * dot, y: -34 * dot, at: boardHits[boardHits.length - 1] - boardAt - ROCKET_RISE_MS })) : [],
	);
	const boardPop = $derived(now - boardAt < 160 ? [10, 4, -3, -1, 0][Math.min(4, Math.floor(Math.max(0, now - boardAt) / 40))] : jump(since(boardHits, now)));
</script>

{#if boardShow}
	<MainContainer>
		<Container x={board.x} y={board.y}>
			<SkyFx cues={boardSky} age={now - boardAt} k={dot} />
		</Container>
		<Container x={board.x} y={board.y + boardPop * dot}>
			<Sprite key="zsWinPlate" anchor={0.5} scale={dot} />
			<Container y={FIELD.y * dot} scale={boardW > (FIELD.w - 8) * dot ? ((FIELD.w - 8) * dot) / boardW : 1}>
				<Text anchor={0.5} text={money(boardValue)} style={style(30 * dot)} onresize={({ width }) => (boardW = width)} />
			</Container>
			<SkyFx cues={boardSparks} age={now - boardAt} k={dot} />
		</Container>
	</MainContainer>
{/if}

{#if bigShow}
	<Container>
		<FilmBurn part="hole" {burn} u={closing > 0 ? closing : entry} outside={closing > 0} width={canvas.width} height={canvas.height} />
		<!-- the level before, until this one has burnt through it -->
		<Container alpha={over < 1 ? 1 : 0}>
			<Sprite key={SCENES[prev]} anchor={0.5} x={px(canvas.width / 2)} y={px(canvas.height / 2)} width={512 * cover} height={300 * cover} />
			<Graphics draw={dark} />
			<WinHorde {...horde} age={now - prevAt} level={prev} seq={levelSeq - 1} />
		</Container>
		<Container>
			<FilmBurn part="hole" {burn} u={over} width={canvas.width} height={canvas.height} />
			<Container x={shake * k}>
				<Sprite key={SCENES[level]} anchor={0.5} x={px(canvas.width / 2)} y={px(canvas.height / 2)} width={512 * cover} height={300 * cover} />
				<!-- the picture steps back so the word and the amount stand out -->
				<Graphics draw={dark} />
				<SkyFx cues={sky} {age} k={Math.max(1, k)} />
				<PaperRain k={Math.max(1, k)} count={NOTES[level]} />
				<WinHorde {...horde} {age} {level} seq={levelSeq} />
			</Container>
		</Container>
		<FilmBurn part="edge" {burn} u={over} seconds={BURN_MS / 1000} width={canvas.width} height={canvas.height} />
		<Container x={shake * k}>
			<CrewFigure hero={heroPick.hero} x={place.px} y={place.foot} height={person * 150} pixelScale={1} cue={cheers ? 'winBig' : 'shoot'} seq={levelSeq * 2 + (cheers ? 1 : 0)} repeat={cheers ? 0.7 : undefined} {volley} />
			<Sprite key="zsWinPlate" anchor={0.5} x={px(place.x)} y={px(place.plate) + plateY * k} scale={k} />
			<Container x={px(place.x)} y={px(place.plate) + (plateY + FIELD.y) * k} scale={amountW > (FIELD.w - 8) * k ? ((FIELD.w - 8) * k) / amountW : 1}>
				<Text anchor={0.5} text={money(value)} style={style(34 * k)} onresize={({ width }) => (amountW = width)} />
			</Container>
			<Sprite key={WORDS[level]} anchor={0.5} x={px(place.x)} y={px(place.word) + wordY * k} scale={k} />
		</Container>
	</Container>
	<FilmBurn part="edge" {burn} u={closing > 0 ? closing : entry} seconds={BURN_MS / 1000} width={canvas.width} height={canvas.height} />
	<PressToContinue showLabel={false} tone="light" onpress={() => (skip = true)} />
{/if}
