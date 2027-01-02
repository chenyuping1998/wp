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

	import PaperRain from './PaperRain.svelte';
	import SkyFx, { type SkyCue } from './SkyFx.svelte';
	import CrewFigure from './CrewFigure.svelte';
	import MechHero from './MechHero.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import { heroPick } from '../game/heroPick.svelte';
	import { getContext } from '../game/context';
	import { REF_TIMING } from '../game/refTiming';
	import { musicClock, delayTo, until } from '../game/musicClock';
	import type { SfxName } from './Sound.svelte';
	import { BIG_WIN_LEVELS, BOARD_ART_DOT, ROBOT } from '../game/constants';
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
	 * Fireworks at both edges, more of them with each level; MEGA and MAX open with a blast on either side.
	 *
	 * Each level is the hangar in another light, the drawn word, the amount on the drawn plate and the picked
	 * pilot. All on one whole-number pixel scale.
	 */
	const context = getContext();

	const SCENES = ['msSceneFg', 'msSceneFg', 'msSceneSfg', 'msSceneMfg'];
	const WORDS = ['msWordBigWin', 'msWordSuperWin', 'msWordMegaWin', 'msWordMaxWin'];
	const NOTES = [14, 22, 32, 40];

	let boardShow = $state(false);
	let boardValue = $state(0);
	let boardAt = $state(0);
	let boardHits = $state<number[]>([]);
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
	/** a beat that has just gone by (the lines hand over on one) still counts as now */
	const LATE_MS = 40;

	// The level's music (win() in design/build_mecha_squad_audio.py) is its own clock: four beats of riff while the number
	// climbs, the chord on beat 4 as it stops, and the next level comes in on beat 6.
	const STINGS = ['sfx_winlevel_big', 'sfx_winlevel_superwin', 'sfx_winlevel_mega', 'sfx_winlevel_max'] as const;
	const STING_BPM = 132;
	const B = 60000 / STING_BPM;
	const CHORD = 4;
	/** the robot's feet are on the floor on this beat */
	const LANDS = 1;
	const open = (at: number) => {
		closing = 0;
		bigShow = true;
		context.eventEmitter.broadcast({ type: 'soundMusicHush' });
		musicClock.solo(STING_BPM, at);
		context.eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_bigwin_coinloop' });
	};
	const close = async () => {
		const now = performance.now();
		await between(now, now + REF_TIMING.bigWin.close * 1000, (p) => (closing = p), false);
		bigShow = false;
		musicClock.tutti();
	};
	const arrive = (next: number, at: number) => {
		level = next;
		levelAt = at;
		now = Math.max(at, performance.now());
		levelSeq += 1;
		// the last level's ring goes as the new one comes in
		context.eventEmitter.broadcast({ type: 'soundActsStop' });
		context.eventEmitter.broadcast({ type: 'soundOnce', name: STINGS[next], delay: delayTo(at), act: true });
		// the blasts at the edges (sky, below)
		if (next >= 2) for (const late of [0, 0.5]) say(at + late * B, 'sky_blast', 0.6, 1);
		// the robot comes down beside the pilot, and the burners go up with the chord
		say(at + LANDS * B, next >= 1 ? 'titan_slam' : 'robot_slam', 0.7);
		if (next === 1 || next === 3) for (let i = 0; i < 2; i++) say(at + i * 0.25 * B, 'flyby', 0.6, 1.1 - 0.16 * i);
		if (next >= 2) say(at + CHORD * B, 'titan_beam', 0.55, 1);
		if (next < 2) say(at + CHORD * B, 'sky_blast', 0.4, 1);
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
			const start = musicClock.next(-LATE_MS, 1);
			boardAt = start;
			boardHits = Array.from({ length: beats + 1 }, (_, i) => start + i * beat);
			now = performance.now();
			boardShow = true;
			for (let i = 0; i < beats; i++) say(start + i * beat, 'stab', 0.62 + 0.08 * i, musicClock.stepRate(i));
			for (let i = 1; i < beats * 4; i++) if (i % 4) say(start + (i * beat) / 4, 'count_tick', 0.25 + 0.02 * i, 1 + i * 0.03);
			const end = start + beats * beat;
			if (hold) say(end, 'board_number', 0.85);
			await between(start, end, (u) => (boardValue = to * (1 - (1 - u) ** 3)));
			boardValue = to;
			if (hold) await until(end + (turbo() ? 1 : 2) * beat - 60);
			boardShow = false;
		},
		bigWinShow: async ({ amount }) => {
			skip = false;
			value = BIG_WIN_LEVELS[0] * 100;
			let at = musicClock.next(-LATE_MS, 1);
			open(at);
			const bounds = [...BIG_WIN_LEVELS.map((x) => x * 100), Infinity];
			let last = 0;
			while (last < 2 && amount > bounds[last + 1]) last++;
			for (let i = 0; ; i++) {
				arrive(i, at);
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
				arrive(last, at);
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
			const at = musicClock.next(-LATE_MS, 1);
			open(at);
			arrive(3, at);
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
	const cover = $derived(Math.max(canvas.width / 512, canvas.height / 300));
	const age = $derived(Math.max(0, now - levelAt));
	/** the word drops in and knocks twice; art px */
	const DROP = [-60, -34, -14, 0, 4, 2, 0, -1, 0];
	const wordY = $derived(DROP[Math.min(DROP.length - 1, Math.floor(age / 40))]);
	/** the riff's accents, beats: the plate and the number jump two dots on each, the picture shakes on the chord */
	const ACCENTS = [1, 1.5, 2, 3, 4, 5, 6, 7];
	/** the titan at the picture's own scale; a single robot one step larger, so that it holds its side of the stage */
	const mechK = $derived(Math.max(1, level >= 1 ? (portrait ? Math.floor(k * 0.75) : k) : Math.ceil(k * 1.4)));
	/** the three robots fly in and become the titan: on the first screen that has it */
	const merging = $derived(level === 1 || level === 3);
	const CHEERS = [3, 6, 9, 12].map((beat) => beat * B);
	const since = (hits: readonly number[], t: number) => t - Math.max(-Infinity, ...hits.filter((h) => h <= t));
	const jump = (ms: number) => (ms < 40 ? -2 : ms < 80 ? -3 : ms < 120 ? -1 : 0);
	const accent = $derived(since(ACCENTS, age / B) * B);
	const plateY = $derived(age < 200 ? [24, 12, 4, -3, -1, 0][Math.min(5, Math.floor(age / 40))] : jump(accent));
	const knock = $derived(age > CHORD * B ? age - CHORD * B : age - 120);
	const shake = $derived(knock > 0 && knock < 300 ? Math.round((1 - knock / 300) * [3, 4, 7, 8][level]) * (Math.floor(age / 40) % 2 ? 1 : -1) : 0);
	const place = $derived(
		portrait
			? { x: canvas.width / 2, word: canvas.height * 0.13, plate: canvas.height * 0.3, px: canvas.width * 0.66, mech: canvas.width * 0.27, foot: canvas.height * 0.93 }
			: { x: canvas.width * 0.39, word: canvas.height * 0.2, plate: canvas.height * 0.43, px: canvas.width * 0.79, mech: canvas.width * 0.26, foot: canvas.height * 0.965 },
	);
	/** in shares of the screen, at the edges: the middle is the word's and the amount's */
	const sky = $derived.by((): SkyCue[] => {
		const w = canvas.width;
		const h = canvas.height;
		const rocket = (i: number, at: number): SkyCue => {
			const [x, y] = [[0.07, 0.2], [0.94, 0.16], [0.3, 0.12], [0.96, 0.5], [0.04, 0.48], [0.82, 0.08]][i];
			return { name: i % 2 ? 'rocketTeal' : 'rocketGold', x: w * x, y: h * y, at, every: (level >= 2 ? 4 : 6) * B };
		};
		const count = [2, 4, 6, 6][level];
		const rockets = Array.from({ length: count }, (_, i) => rocket(i, (1 + i * (4 / count)) * B));
		// sparks where the word knocks home, the robot's landing, the burners at both walls with the chord
		const half = (level === 0 ? 92 : 124) * (portrait ? 0.5 : 1) * k;
		const word: SkyCue[] = [-1, 1].flatMap((side) => [0, 120].map((late) => ({ name: 'spark' as const, x: place.x + side * half, y: place.word + (late ? 10 : -12) * k, at: 120 + late, flip: side > 0 })));
		const feet: SkyCue = { name: level >= 1 ? 'slam' : 'land', x: place.mech, y: place.foot, at: LANDS * B };
		const burners: SkyCue[] = [0.025, 0.975].map((x, i) => ({ name: 'pillar' as const, x: w * x, y: h, at: CHORD * B + i * 0.5 * B, flip: i > 0, every: level >= 1 ? 8 * B : undefined }));
		const stage = [...burners, ...rockets, feet, ...word];
		if (level < 2) return stage;
		return [{ name: 'blast', x: w * 0.05, y: h, at: 0 }, { name: 'blast', x: w * 0.95, y: h, at: 0.5 * B, flip: true }, ...stage];
	});
	const px = (v: number) => Math.round(v);
	const money = (v: number) => bookEventAmountToCurrencyString(Math.round(v));
	// the drawn plate is 207x60, its field (8,7) 191x46
	const FIELD = { w: 191, y: 0 };
	let amountW = $state(0);
	let boardW = $state(0);
	const style = (size: number) => ({
		fontFamily: DISPLAY_FONT,
		fontWeight: DISPLAY_FONT_WEIGHT,
		fontSize: size,
		fill: 0xfcad13,
		stroke: { color: 0x240a0c, width: size * 0.14, join: 'miter' as const },
	});

	const board = $derived(context.stateGameDerived.boardLayout());
	const dot = $derived(BOARD_ART_DOT * board.scale);
	const boardPop = $derived(now - boardAt < 160 ? [10, 4, -3, -1, 0][Math.min(4, Math.floor(Math.max(0, now - boardAt) / 40))] : jump(since(boardHits, now)));
</script>

{#if boardShow}
	<MainContainer>
		<Container x={board.x} y={board.y + boardPop * dot}>
			<Sprite key="msWinPlate" anchor={0.5} scale={dot} />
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
		<Graphics draw={(g) => void g.clear().rect(0, 0, canvas.width, canvas.height).fill({ color: 0x240a0c, alpha: 0.38 })} />
		<SkyFx cues={sky} {age} k={Math.max(1, k)} />
		<PaperRain k={Math.max(1, k)} count={NOTES[level]} />
		<Container x={shake * k}>
			<MechHero body={level >= 1 ? 'TI' : `${ROBOT[heroPick.hero]}2`} x={place.mech} y={place.foot} k={mechK} {age} landsAt={LANDS * B} cheersAt={CHEERS} cheerMs={2 * B} merge={merging} beamAt={level >= 2 ? CHORD * B : undefined} />
			<CrewFigure hero={heroPick.hero} x={place.px} y={place.foot} height={person * 150} pixelScale={1} cue="winBig" seq={levelSeq} repeat={0.7} />
			<Sprite key="msWinPlate" anchor={0.5} x={px(place.x)} y={px(place.plate) + plateY * k} scale={k} />
			<Container x={px(place.x)} y={px(place.plate) + (plateY + FIELD.y) * k} scale={amountW > (FIELD.w - 8) * k ? ((FIELD.w - 8) * k) / amountW : 1}>
				<Text anchor={0.5} text={money(value)} style={style(34 * k)} onresize={({ width }) => (amountW = width)} />
			</Container>
			<Sprite key={WORDS[level]} anchor={0.5} x={px(place.x)} y={px(place.word) + wordY * k} scale={(portrait ? 1 : 2) * k} />
		</Container>
	</Container>
	<PressToContinue showLabel={false} tone="light" onpress={() => (skip = true)} />
{/if}
